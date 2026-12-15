import sys, os, time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify, read_vec
from sha2_tail_auditor import K256, M32, H, Y0, Z0, D19, S0, S1, ch, maj, sha256_step

# Exact b=31 schedule modular differences on Steps 8..17 (from K_31-NAF5 verified witness!):
# W16=0x27e0cad5, W16p=0x36e0ead5 -> dW16 = +0x0f002000 (so dW9 = dW16 = +0x0f002000 in 9-word eigen-schedule!)
# W11=0x557d8add, W11p=0x4179c075 -> dW11 = (W11p - W11) & M32 = 0xebfc3598
# W12p - W12 = -0x00205000
DW_B31 = {
    8:  H,
    9:  0x0f002000,
    10: H,
    11: (0x4179c075 - 0x557d8add) & M32,
    12: (-0x00205000) & M32,
    13: 0, 14: 0, 15: 0,
    16: 0x0f002000,
    17: H,
}

def build_and_solve(task):
    t_start, mode, seed, tlim = task
    c = CNF()
    Ax = {i: c.vec(32) for i in range(t_start - 4, 18)}
    Ex = {i: c.vec(32) for i in range(t_start - 4, 18)}
    Ay = {i: (Ax[i] if i < t_start else c.vec(32)) for i in range(t_start - 4, 18)}
    Ey = {i: (Ex[i] if i < t_start else c.vec(32)) for i in range(t_start - 4, 18)}
    Wx = {i: c.vec(32) for i in range(t_start, 18)}
    Wy = {i: c.vec(32) for i in range(t_start, 18)}

    for t in range(t_start, 18):
        dw = DW_B31[t]
        if dw == 0: c.eq_vec(Wx[t], Wy[t])
        else: c.eq_vec(Wy[t], c.add_const(Wx[t], dw))
        for Vx, Vy, Wt in [(Ax, Ex, Wx[t]), (Ay, Ey, Wy[t])]:
            S1e = c.xor3_vec(c.ror_vec(Vy[t-1],6), c.ror_vec(Vy[t-1],11), c.ror_vec(Vy[t-1],25))
            T1 = c.add_mod(c.add_mod(Vy[t-4], S1e), c.add_mod(c.ch_vec(Vy[t-1], Vy[t-2], Vy[t-3]), c.add_const(Wt, K256[t])))
            S0a = c.xor3_vec(c.ror_vec(Vx[t-1],2), c.ror_vec(Vx[t-1],13), c.ror_vec(Vx[t-1],22))
            T2 = c.add_mod(S0a, c.maj_vec(Vx[t-1], Vx[t-2], Vx[t-3]))
            c.eq_vec(Vx[t], c.add_mod(T1, T2))
            c.eq_vec(Vy[t], c.add_mod(Vx[t-4], T1))

    # DIFFERENCE-ONLY Step-17 target (>180 FREE base bits!) preserving exact K_31-NAF5 2^-67.771181 tail!
    # 1. A17 == B17
    c.eq_vec(Ax[17], Ay[17])
    # 2. B16 - A16 == -Z0 AND A16 ^ B16 == Z0  <=>  A16 has bits Z0 == 1, B16 == A16 ^ Z0!
    for j in range(32):
        if (Z0 >> j) & 1:
            c.eq_const(Ax[16][j], 1); c.eq_const(Ay[16][j], 0)
        else:
            c.eq_vec([Ax[16][j]], [Ay[16][j]])
    # 3. F17 - E17 == 0x00f7b7ff AND E17 ^ F17 == 0x01084801:
    #    E17 has bit 24 == 0, bits {0,11,14,19} == 1; F17 == E17 ^ 0x01084801!
    for j in range(32):
        if (0x01084801 >> j) & 1:
            e_val = (0x00084801 >> j) & 1
            c.eq_const(Ex[17][j], e_val); c.eq_const(Ey[17][j], 1 - e_val)
        else:
            c.eq_vec([Ex[17][j]], [Ey[17][j]])
    # 4. F16 - E16 == -0x1e00 AND E16 ^ F16 == 0x00002200:
    #    E16 has bit 13 == 1, bit 9 == 0; F16 == E16 ^ 0x00002200!
    for j in range(32):
        if (0x00002200 >> j) & 1:
            e_val = (0x00002000 >> j) & 1
            c.eq_const(Ex[16][j], e_val); c.eq_const(Ey[16][j], 1 - e_val)
        else:
            c.eq_vec([Ex[16][j]], [Ey[16][j]])
    # 5. Row-18 matching:
    #    offA = S0(A17) + maj(A17, A16, A15) - A14
    #    offB = S0(A17) + maj(A17, B16, B15) - B14
    #    Require offB - offA == H  <=>  maj(A17,B16,B15) + A14 == maj(A17,A16,A15) + B14 + H!
    mA = c.maj_vec(Ax[17], Ax[16], Ax[15])
    mB = c.maj_vec(Ay[17], Ay[16], Ay[15])
    c.eq_vec(c.add_mod(mB, Ax[14]), c.add_mod(c.add_mod(mA, Ay[14]), c.const_vec(H, 32)))
    if mode == "full_naf5_diff":
        # Also require (B15 - A15) == dB15_fixed (K_31-MAX style: d19 + S0(H) = 0x1ff40240)
        # AND (F15 - E15) == dF15_fixed so Row 18 hits 2^19 xs!
        dB15 = (D19 + S0(H)) & M32
        dF15 = (D19 - dB15 - ((0x00000200 - 0x00002000) & M32)) & M32
        c.eq_vec(Ay[15], c.add_const(Ax[15], dB15))
        c.eq_vec(Ey[15], c.add_const(Ex[15], dF15))
    elif mode == "kp_a15_diff":
        # Use K_P A15 diff (0x1ff40040?) -> exact K_31* dB15 & dF15!
        dB15 = ((0x6d331cde - 0x4d3f1e9e) & M32)
        dF15 = ((0x00044200 - 0x20000000) & M32)
        c.eq_vec(Ay[15], c.add_const(Ax[15], dB15))
        c.eq_vec(Ey[15], c.add_const(Ex[15], dF15))
    elif mode == "relaxed_e15_a15":
        # Even freer! Only constrain (B15 - A15) + (F15 - E15) == D19 - (-0x1e00) (lets Row-18 da pick ANY valid dB15!)
        sum_req = (D19 - ((0x00000200 - 0x00002000) & M32)) & M32
        c.eq_vec(c.add_mod(Ay[15], Ey[15]), c.add_mod(c.add_mod(Ax[15], Ex[15]), c.const_vec(sum_req, 32)))

    lbl = f"t={t_start}..17 {mode} seed={seed}"
    st, vals, dt = solve_and_certify(c, lbl, tlim=tlim, seed=seed, return_model=True, quiet=True)
    res = {"t_start": t_start, "mode": mode, "seed": seed, "status": st, "sec": round(dt, 3), "nv": c.nv, "ncl": len(c.cl)}
    if st == "SAT" and vals is not None:
        res["st1_17"] = [read_vec(Ax[17], vals), read_vec(Ax[16], vals), read_vec(Ax[15], vals), read_vec(Ax[14], vals),
                         read_vec(Ex[17], vals), read_vec(Ex[16], vals), read_vec(Ex[15], vals), read_vec(Ex[14], vals)]
        res["st2_17"] = [read_vec(Ay[17], vals), read_vec(Ay[16], vals), read_vec(Ay[15], vals), read_vec(Ay[14], vals),
                         read_vec(Ey[17], vals), read_vec(Ey[16], vals), read_vec(Ey[15], vals), read_vec(Ey[14], vals)]
        res["W1"] = {str(t): read_vec(Wx[t], vals) for t in range(t_start, 18)}
        res["W2"] = {str(t): read_vec(Wy[t], vals) for t in range(t_start, 18)}
        res["st_init"] = [read_vec(Ax[t_start-1], vals), read_vec(Ax[t_start-2], vals), read_vec(Ax[t_start-3], vals), read_vec(Ax[t_start-4], vals),
                          read_vec(Ex[t_start-1], vals), read_vec(Ex[t_start-2], vals), read_vec(Ex[t_start-3], vals), read_vec(Ex[t_start-4], vals)]
    print(f"  [{lbl:38s}] {st:5s} in {dt:6.2f}s ({c.nv}v, {len(c.cl)}c)", flush=True)
    return res

if __name__ == "__main__":
    tasks = [
        # Start from t=10 (sanity), then t=9, then THE BIG PRIZE t=8 (full CORE_31-NAF5 from ΔS[7]==0!!)!
        (10, "full_naf5_diff", 1, 20),
        (9,  "full_naf5_diff", 1, 60),
        (9,  "kp_a15_diff",    2, 60),
        (9,  "relaxed_e15_a15",3, 60),
        (8,  "full_naf5_diff", 1, 90),
        (8,  "full_naf5_diff", 2, 90),
        (8,  "kp_a15_diff",    1, 90),
        (8,  "kp_a15_diff",    2, 90),
        (8,  "relaxed_e15_a15",1, 90),
        (8,  "relaxed_e15_a15",2, 90),
        (8,  "relaxed_e15_a15",3, 90),
        (8,  "relaxed_e15_a15",4, 90),
    ]
    with ProcessPoolExecutor(max_workers=12) as ex:
        out = list(ex.map(build_and_solve, tasks))
    json.dump(out, open("wave141a_RESULTS.json", "w"), indent=2)
    print("WAVE141A_DONE")
