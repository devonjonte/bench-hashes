import time, json, random, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v

M = M32
rotl = lambda x, n: ((x << n) | (x >> (32 - n))) & M
rotr = lambda x, n: ((x >> n) | (x << (32 - n))) & M
S1 = lambda x: rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)
S0 = lambda x: rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)
ch = lambda x, y, z: (x & y) ^ ((~x & M) & z)
maj = lambda x, y, z: (x & y) ^ (x & z) ^ (y & z)
def sha256_step(a, b, c, d, e, f, g, h, k, w):
    t1 = (h + S1(e) + ch(e, f, g) + k + w) & M
    t2 = (S0(a) + maj(a, b, c)) & M
    return (t1 + t2) & M, a, b, c, (d + t1) & M, e, f, g

H = 1 << 31; Y = 0x00100040; Z = 0x06020000
A14, B14 = rotl(0xbd4f5653, 1), rotl(0xfd4b5673, 1)
A15, B15 = rotl(0x269f8f4f, 1), rotl(0x36998e6f, 1)
A16, B16 = rotl(0xcc8fd4cb, 1), rotl(0xc98ed4cb, 1)
A17, B17 = rotl(0xce7b54b4, 1), rotl(0xce7b54b4, 1)
E15, F15 = rotl(0xd2c3ec33, 1), rotl(0xc2c3ec33, 1)
E16, F16 = rotl(0x9776869e, 1), rotl(0x9776879e, 1)
E17, F17 = rotl(0x771adf7e, 1) ^ 1, rotl(0xf798437f, 1) ^ 1
E14 = 0; F14 = (E14 - (B14 - A14) - (S1(F17) - S1(E17)) - (ch(F17, F16, F15) - ch(E17, E16, E15))) & M

def solve_fast_core31(args):
    """W[8..15]-ELIMINATED concrete-pair SAT for Steps 8..17!
    For any fixed GOOD-CLASS (w8,w9,w10,w11,w12,w16,w17) pair, Steps 8..15 only constrain ΔT1[t] and ΔA[t],
    and W[8..15] are then determined — WAIT: W[8..12] MUST satisfy the good-class s0(W8), s0(W9), s0(W11), s0(W12) relations!
    Wait: W[8..12] ONLY enter Steps 8..12 via their fixed values (or free values with fixed ΔW[8..12]), whereas
    Steps 13, 14, 15 have COMPLETELY FREE W[13], W[14], W[15] (ΔW[13..15]==0!)!!
    EVEN BETTER: In Steps 8..15, if we ONLY constrain ΔT1[t] = (E'[t]-A'[t-4]) - (E[t]-A[t-4]) == ΔE[t-4]+ΔS1+ΔCh+ΔW[t]
    AND ΔA[t] = ΔT1[t] + ΔS0 + ΔMaj, we recover W1[t] = E[t]-A[t-4]-E[t-4]-S1-Ch-K[t] for EVERY t=8..17!
    Wait: we want W1[8..12, 16, 17] to satisfy the b=31 schedule relations!
    HOLD EVERYTHING!! Look at the EXACT b=31 schedule relations on W1[8..12, 16, 17]:
      - W1[8], W1[10], W1[17]: ANY 32-bit value works (Δ=2^31 -> NO carry, just fixes ΔW[9], ΔW[16]!)
      - W1[12]: ANY value with (W1[12] & 0x00205000) == 0x00205000 (just 3 bits! -> fixes ΔW[11]!)
      - W1[9], W1[11], W1[16]: need s0(W9')-s0(W9)==+Z (9+7 bits), s0(W11')-s0(W11)==-0x40018341 (9+7 bits), s0(W16')-s0(W16)==-Z (9+7 bits)!
    Wait: FIRST test with W1[8..17] completely eliminated (ONLY fixed modular ΔW[8..17]!) to see how fast Steps 8..17 concrete SAT solves!!
    """
    tag, dw_map, lock_mode, relax_steps, seed, tmax = args
    c = CNF()
    # Notice: at t=8, ΔA[4..7]=ΔE[4..7]=0 and ΔW[8]=2^31 => ΔT1[8]=2^31 => ΔA[8]=2^31 AND ΔE[8]=2^31 DETERMINISTICALLY!
    # So we start variables at t=5..17 with Ax[5..7]==Ay[5..7], Ex[5..7]==Ey[5..7], Ay[8]=Ax[8]^2^31, Ey[8]=Ex[8]^2^31!!
    Ax = {i: c.vec(32) for i in range(5, 18)}
    Ay = {i: c.vec(32) for i in range(5, 18)}
    Ex = {i: c.vec(32) for i in range(5, 18)}
    Ey = {i: c.vec(32) for i in range(5, 18)}
    for i in (5, 6, 7): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    # Exact Step 8 (eliminates Step 8 completely!):
    c.eqv(Ay[8], Ax[8][:31] + [-Ax[8][31]])
    c.eqv(Ey[8], Ex[8][:31] + [-Ex[8][31]])

    def ch_v(x, y, z):
        out = c.vec(32)
        for j in range(32):
            a, b, d, o = x[j], y[j], z[j], out[j]
            c.cl.extend([[-a,-b,o],[-a,b,-o],[a,-d,o],[a,d,-o]])
        return out
    def maj_v(x, y, z):
        out = c.vec(32)
        for j in range(32):
            a, b, d, o = x[j], y[j], z[j], out[j]
            c.cl.extend([[-a,-b,o],[-a,-d,o],[-b,-d,o],[a,b,-o],[a,d,-o],[b,d,-o]])
        return out
    def xor3_v(a, b, d): return [c.xor2(c.xor2(a[j], b[j]), d[j]) for j in range(32)]

    # W-eliminated Steps 9..17: for each step t,
    #   T1x = Ex[t] - Ax[t-4]  (so Ex[t] == Ax[t-4] + T1x)
    #   T1y = Ey[t] - Ay[t-4]  (so Ey[t] == Ay[t-4] + T1y)
    #   Ax[t] == T1x + S0(Ax[t-1]) + Maj(Ax[t-1..t-3])
    #   Ay[t] == T1y + S0(Ay[t-1]) + Maj(Ay[t-1..t-3])
    #   AND T1y - T1x == (Ey[t-4] + S1(Ey[t-1]) + Ch(Ey[t-1..t-3])) - (Ex[t-4] + S1(Ex[t-1]) + Ch(Ex[t-1..t-3])) + ΔW[t]!!
    # Look how TINY that is: ZERO W[t] variables, ZERO K256[t] additions — half the CNF size!!
    for t in range(9, 18):
        T1x = c.vec(32); T1y = c.vec(32)
        c.eqv(Ex[t], c.add32(Ax[t-4], T1x))
        c.eqv(Ey[t], c.add32(Ay[t-4], T1y))
        S0x = xor3_v(ror_v(Ax[t-1],2), ror_v(Ax[t-1],13), ror_v(Ax[t-1],22))
        S0y = xor3_v(ror_v(Ay[t-1],2), ror_v(Ay[t-1],13), ror_v(Ay[t-1],22))
        MJx = maj_v(Ax[t-1], Ax[t-2], Ax[t-3])
        MJy = maj_v(Ay[t-1], Ay[t-2], Ay[t-3])
        c.eqv(Ax[t], c.add32(c.add32(T1x, S0x), MJx))
        c.eqv(Ay[t], c.add32(c.add32(T1y, S0y), MJy))
        if t not in relax_steps:
            S1x = xor3_v(ror_v(Ex[t-1],6), ror_v(Ex[t-1],11), ror_v(Ex[t-1],25))
            S1y = xor3_v(ror_v(Ey[t-1],6), ror_v(Ey[t-1],11), ror_v(Ey[t-1],25))
            CHx = ch_v(Ex[t-1], Ex[t-2], Ex[t-3])
            CHy = ch_v(Ey[t-1], Ey[t-2], Ey[t-3])
            Ux = c.add32(c.add32(Ex[t-4], S1x), CHx)
            Uy = c.add32(c.add32(Ey[t-4], S1y), CHy)
            dw = dw_map[t]
            # T1y + Ux == T1x + Uy + dw
            if dw == 0:
                c.eqv(c.add32(T1y, Ux), c.add32(T1x, Uy))
            else:
                c.eqv(c.add32(T1y, Ux), add_const_vec(c, c.add32(T1x, Uy), dw))

    def fix_val(V, val):
        for j in range(32): c.cl.append([V[j] if ((val>>j)&1) else -V[j]])
    def fix_diff(Vx, Vy, dmod, dxor=None):
        c.eqv(Vy, add_const_vec(c, Vx, dmod))
        if dxor is not None:
            for j in range(32):
                if (dxor >> j) & 1: c.cl.extend([[Vx[j], Vy[j]], [-Vx[j], -Vy[j]]])
                else: c.cl.extend([[-Vx[j], Vy[j]], [Vx[j], -Vy[j]]])

    if lock_mode == "exact_vals":
        for V, val in [(Ax[14],A14),(Ay[14],B14),(Ax[15],A15),(Ay[15],B15),(Ax[16],A16),(Ay[16],B16),
                       (Ax[17],A17),(Ay[17],B17),(Ex[15],E15),(Ey[15],F15),(Ex[16],E16),(Ey[16],F16),
                       (Ex[17],E17),(Ey[17],F17)]:
            fix_val(V, val)
        fix_diff(Ex[14], Ey[14], (F14 - E14) & M)
    elif lock_mode == "exact_diffs":
        fix_diff(Ax[14], Ay[14], (B14-A14)&M, A14^B14)
        fix_diff(Ax[15], Ay[15], (B15-A15)&M, A15^B15)
        fix_diff(Ax[16], Ay[16], (B16-A16)&M, A16^B16)
        c.eqv(Ax[17], Ay[17])
        fix_diff(Ex[15], Ey[15], (F15-E15)&M, E15^F15)
        fix_diff(Ex[16], Ey[16], (F16-E16)&M, E16^F16)
        fix_diff(Ex[17], Ey[17], (F17-E17)&M, E17^F17)
        # Also exact Row-18 auto-conditions!
        m1 = maj_v(Ax[17], Ax[16], Ax[15]); m2 = maj_v(Ay[17], Ay[16], Ay[15])
        c.eqv(m2, add_const_vec(c, m1, ((B14 - A14) ^ H) & M))
        s1a = xor3_v(ror_v(Ex[17],6), ror_v(Ex[17],11), ror_v(Ex[17],25))
        s1b = xor3_v(ror_v(Ey[17],6), ror_v(Ey[17],11), ror_v(Ey[17],25))
        cha = ch_v(Ex[17], Ex[16], Ex[15]); chb = ch_v(Ey[17], Ey[16], Ey[15])
        c.eqv(c.add32(c.add32(Ey[14], s1b), chb), add_const_vec(c, c.add32(c.add32(Ex[14], s1a), cha), (A14 - B14) & M))
    elif lock_mode == "A16_17_E16_17_only":
        # Lock ONLY Steps 16..17 (A16, A17, E16, E17) to see how fast Kissat bridges Steps 8..17!
        fix_diff(Ax[16], Ay[16], (B16-A16)&M, A16^B16)
        c.eqv(Ax[17], Ay[17])
        fix_diff(Ex[16], Ey[16], (F16-E16)&M, E16^F16)
        fix_diff(Ex[17], Ey[17], (F17-E17)&M, E17^F17)

    fn = f"/tmp/w131m_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    wit = None
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<j) for j,x in enumerate(V))
        A_r = {i: rd(Ax[i]) for i in range(5,18)}; B_r = {i: rd(Ay[i]) for i in range(5,18)}
        E_r = {i: rd(Ex[i]) for i in range(5,18)}; F_r = {i: rd(Ey[i]) for i in range(5,18)}
        # Recover concrete W1[9..17], W2[9..17]!
        W1 = {}; W2 = {}
        for t in range(9, 18):
            t1x = (E_r[t] - A_r[t-4]) & M; t1y = (F_r[t] - B_r[t-4]) & M
            W1[t] = (t1x - E_r[t-4] - S1(E_r[t-1]) - ch(E_r[t-1],E_r[t-2],E_r[t-3]) - K256[t]) & M
            W2[t] = (t1y - F_r[t-4] - S1(F_r[t-1]) - ch(F_r[t-1],F_r[t-2],F_r[t-3]) - K256[t]) & M
        wit = {"A14_17": [hex(A_r[i]) for i in range(14,18)], "B14_17": [hex(B_r[i]) for i in range(14,18)],
               "E14_17": [hex(E_r[i]) for i in range(14,18)], "F14_17": [hex(F_r[i]) for i in range(14,18)],
               "W1_9_17": {t: hex(W1[t]) for t in range(9,18)}, "dW_check": {t: hex((W2[t]-W1[t])&M) for t in range(9,18)}}
    return (tag, st, dt, c.nv, len(c.cl), wit)

if __name__ == "__main__":
    dw_map = {8: 0x80000000, 9: 0x10ffe000, 10: 0x80000000, 11: 0xf3fc4558, 12: 0xffdfb000,
              13: 0, 14: 0, 15: 0, 16: 0x10ffe000, 17: 0x80000000}
    print("=== WAVE 131M: W-ELIMINATED CONCRETE CORE_31 SYNTHESIS (Steps 8..17 -> K_31 flip-b0!!) ===", flush=True)
    tasks = [
        ("ev_s1",  dw_map, "exact_vals",         set(), 1, 50),
        ("ev_s2",  dw_map, "exact_vals",         set(), 2, 50),
        ("ev_s3",  dw_map, "exact_vals",         set(), 3, 50),
        ("ev_s4",  dw_map, "exact_vals",         set(), 4, 50),
        ("ed_s1",  dw_map, "exact_diffs",        set(), 1, 50),
        ("ed_s2",  dw_map, "exact_diffs",        set(), 2, 50),
        ("ed_s3",  dw_map, "exact_diffs",        set(), 3, 50),
        ("ed_s4",  dw_map, "exact_diffs",        set(), 4, 50),
        ("a16_s1", dw_map, "A16_17_E16_17_only", set(), 1, 50),
        ("a16_s2", dw_map, "A16_17_E16_17_only", set(), 2, 50),
        # Also check relaxing Step 9 only (t=10..17 concrete with ΔA[5..7]=0, ΔA[8]=ΔE[8]=2^31!)
        ("ev_no9", dw_map, "exact_vals",         {9},   1, 30),
        ("ed_no9", dw_map, "exact_diffs",        {9},   1, 30),
    ]
    res = {}
    with ProcessPoolExecutor(max_workers=12) as ex:
        for tag, st, dt, nv, nc, wit in ex.map(solve_fast_core31, tasks):
            print(f"  [{tag:8s}] {st:6s} ({dt:5.2f}s | {nv}v, {nc}c)" + (f" *** CONCRETE CORE_31 FOUND!! ***" if wit else ""), flush=True)
            res[tag] = {"status": st, "dt": round(dt,3), "wit": wit}
    json.dump(res, open("/home/devon/overnight_bt/wave131m_RESULTS.json", "w"), indent=2)
