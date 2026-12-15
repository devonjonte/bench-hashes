import sys, os, math, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify
from sha2_tail_auditor import K256, M32, H, Y0, Z0, D19, S0, S1, ch, maj, rol, PRESETS

# 1. Check ALL Y borrow/carry fibers of d19 = 0x40 - 0x100000 on K_31-NAF5!
#    Remember: e19' = e19 + 0x40 - 0x100000.
#    - Y0 = 0x00100040 (e19.b6=0, e19.b20=1 -> no carry on b6, no borrow on b20)
#    - Y1 = 0x00300040 (e19.b6=0, e19.b20=0, e19.b21=1 -> borrow b20->b21)
#    - Y2 = 0x001000c0 (e19.b6=1, e19.b7=0, e19.b20=1 -> carry b6->b7)
#    - Y3 = 0x003000c0 (both)
core = PRESETS["k31-naf5"]
E17, F17, E16, F16 = core["E17"], core["F17"], core["E16"], core["F16"]
B16_m_A16 = (core["B16"] - core["A16"]) & M32
F16_m_E16 = (F16 - E16) & M32

print("=== K_31-NAF5 Y-CARRIER ROW-19 CHECK ===", flush=True)
y_res = []
for nm, Yk, yfmask, yfval in [
    ("Y0", 0x00100040, 0x00100040, 0x00100000),
    ("Y1", 0x00300040, 0x00300040, 0x00200000),
    ("Y2", 0x001000c0, 0x001000c0, 0x00100040),
    ("Y3", 0x003000c0, 0x003000c0, 0x00200040),
    ("Y4", 0x00700040, 0x00700040, 0x00400000),
    ("Y5", 0x001001c0, 0x001001c0, 0x001000c0),
]:
    assert ((yfval ^ ((yfval + D19) & M32)) & M32) == Yk
    yr = (rol(S1(Yk), 6) | rol(S1(Yk), 11) | rol(S1(Yk), 25) | (E17 ^ F17) | yfmask) & ~yfmask & M32
    yr_bits = [b for b in range(32) if (yr >> b) & 1]
    y_pos = [b for b in range(32) if (Yk >> b) & 1]
    tot_h = 0; by_xi = []
    for xi in range(1 << len(y_pos)):
        xY = sum((1 << y_pos[j]) for j in range(len(y_pos)) if (xi >> j) & 1)
        h = 0
        for m in range(1 << len(yr_bits)):
            y = yfval | sum((1 << yr_bits[j]) for j in range(len(yr_bits)) if (m >> j) & 1)
            if ((S1(y ^ Yk) - S1(y) + ch(y ^ Yk, xY, F17) - ch(y, xY, E17) + B16_m_A16 + F16_m_E16) & M32) == ((-Z0) & M32):
                h += 1
        by_xi.append(h); tot_h += h
    p19 = tot_h / (1 << (len(yr_bits) + len(y_pos) + yfmask.bit_count())) * 0.5
    print(f"  [{nm} Y=0x{Yk:08x}] tot_hits={tot_h} (nonzero xi={sum(1 for v in by_xi if v>0)}/{len(by_xi)}) | avg R19={'0' if tot_h==0 else f'2^{math.log2(p19):.3f}'}", flush=True)
    y_res.append({"nm": nm, "Y": f"{Yk:#010x}", "tot_hits": tot_h, "nz_xi": sum(1 for v in by_xi if v > 0)})

# 2. Test Steps 9..17 concrete SAT with SPARSITY GUIDANCE on ΔA[11..14] (hw(ΔA[12..14]) <= K)!
DW = {9: 0x0f002000, 10: H, 11: (0x4179c075-0x557d8add)&M32, 12: (-0x00205000)&M32, 13: 0, 14: 0, 15: 0, 16: 0x0f002000, 17: H}
def run_sparse_step9(task):
    hw_cap, t_lo, tlim = task
    c = CNF()
    Ax = {i: c.vec(32) for i in range(t_lo - 4, 18)}; Ex = {i: c.vec(32) for i in range(t_lo - 4, 18)}
    Ay = {i: (Ax[i] if i < 8 else c.vec(32)) for i in range(t_lo - 4, 18)}
    Ey = {i: (Ex[i] if i < 8 else c.vec(32)) for i in range(t_lo - 4, 18)}
    if t_lo == 9:
        c.eq_vec(Ay[8], c.xor_vec(Ax[8], c.const_vec(H, 32)))
        c.eq_vec(Ey[8], c.xor_vec(Ex[8], c.const_vec(H, 32)))
    Wx = {i: c.vec(32) for i in range(t_lo, 18)}; Wy = {i: c.vec(32) for i in range(t_lo, 18)}
    for t in range(t_lo, 18):
        if DW[t] == 0: c.eq_vec(Wx[t], Wy[t])
        else: c.eq_vec(Wy[t], c.add_const(Wx[t], DW[t]))
        for Vx, Vy, Wt in [(Ax, Ex, Wx[t]), (Ay, Ey, Wy[t])]:
            S1e = c.xor3_vec(c.ror_vec(Vy[t-1],6), c.ror_vec(Vy[t-1],11), c.ror_vec(Vy[t-1],25))
            T1 = c.add_mod(c.add_mod(Vy[t-4], S1e), c.add_mod(c.ch_vec(Vy[t-1], Vy[t-2], Vy[t-3]), c.add_const(Wt, K256[t])))
            S0a = c.xor3_vec(c.ror_vec(Vx[t-1],2), c.ror_vec(Vx[t-1],13), c.ror_vec(Vx[t-1],22))
            T2 = c.add_mod(S0a, c.maj_vec(Vx[t-1], Vx[t-2], Vx[t-3]))
            c.eq_vec(Vx[t], c.add_mod(T1, T2)); c.eq_vec(Vy[t], c.add_mod(Vx[t-4], T1))
    # Fix K_31-NAF5 Step 16..17 differences
    c.eq_vec(Ax[17], Ay[17])
    for j in range(32):
        if (Z0 >> j) & 1: c.eq_const(Ax[16][j], 1); c.eq_const(Ay[16][j], 0)
        else: c.eq_vec([Ax[16][j]], [Ay[16][j]])
    for j in range(32):
        if (0x01084801 >> j) & 1:
            ev = (0x00084801 >> j) & 1; c.eq_const(Ex[17][j], ev); c.eq_const(Ey[17][j], 1-ev)
        else: c.eq_vec([Ex[17][j]], [Ey[17][j]])
    for j in range(32):
        if (0x00002200 >> j) & 1:
            ev = (0x00002000 >> j) & 1; c.eq_const(Ex[16][j], ev); c.eq_const(Ey[16][j], 1-ev)
        else: c.eq_vec([Ex[16][j]], [Ey[16][j]])
    # Sparsity cap on ΔA[13..15] (or ΔA[9..11] for t_lo==10)!
    if hw_cap >= 0:
        d_bits = []
        for t in (13, 14, 15): d_bits.extend(c.xor_vec(Ax[t], Ay[t]))
        c.at_most_k(d_bits, hw_cap)
    st, _, dt = solve_and_certify(c, f"t={t_lo}..17 hw(dA13..15)<={hw_cap}", tlim=tlim, return_model=True, quiet=True)
    print(f"  [t={t_lo}..17 hw(dA13..15)<={hw_cap:2d}] {st:5s} in {dt:5.2f}s", flush=True)
    return {"t_lo": t_lo, "hw_cap": hw_cap, "status": st, "sec": round(dt, 2)}

if __name__ == "__main__":
    # Note: top-level Y-carrier check only runs once under __main__? Move Y-carrier check? Wait: Python 3.14 forkserver imports __main__!
    tasks = [(12, 10, 30), (8, 10, 30), (6, 10, 30), (16, 9, 45), (12, 9, 45), (8, 9, 45)]
    # Run sequentially or avoid forkserver re-running Y-carrier check by running sequentially? 6 jobs * 45s -> use ThreadPoolExecutor (subprocess releases GIL!!)!
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=6) as ex:
        s_res = list(ex.map(run_sparse_step9, tasks))
    json.dump({"y_carriers": y_res, "sparse_core": s_res}, open("wave145a_RESULTS.json", "w"), indent=2)
    print("WAVE145A_DONE", flush=True)
