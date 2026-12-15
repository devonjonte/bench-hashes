import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify
from sha2_tail_auditor import K256, M32, H, Z0, D19, S0, PRESETS

# Exact b=31 schedule diffs on Steps 8..17:
# Check ALL 8 valid modular signs of dW[9]=dW[16] = -(s0(W8^H) - s0(W8)) = ±2^24 ± 2^13 ± 2^28!
DW_BASE = {8: H, 9: 0x0f002000, 10: H, 11: (0x4179c075-0x557d8add)&M32, 12: (-0x00205000)&M32, 13: 0, 14: 0, 15: 0, 16: 0x0f002000, 17: H}

def test_window(task):
    kind, t_end, dw9, tlim = task
    dw = dict(DW_BASE); dw[9] = dw[16] = dw9
    c = CNF()
    if kind == "fwd_from_8":
        # Forward from ΔS[7]==0 through Steps 8..t_end, requiring sparse ΔA[t_end] (hw<=4) OR ΔA[t_end]==0!
        Ax = {i: c.vec(32) for i in range(4, t_end+1)}; Ex = {i: c.vec(32) for i in range(4, t_end+1)}
        Ay = {i: (Ax[i] if i < 8 else c.vec(32)) for i in range(4, t_end+1)}
        Ey = {i: (Ex[i] if i < 8 else c.vec(32)) for i in range(4, t_end+1)}
        Wx = {i: c.vec(32) for i in range(8, t_end+1)}; Wy = {i: c.vec(32) for i in range(8, t_end+1)}
        for t in range(8, t_end+1):
            if dw[t] == 0: c.eq_vec(Wx[t], Wy[t])
            else: c.eq_vec(Wy[t], c.add_const(Wx[t], dw[t]))
            for Vx, Vy, Wt in [(Ax, Ex, Wx[t]), (Ay, Ey, Wy[t])]:
                S1e = c.xor3_vec(c.ror_vec(Vy[t-1],6), c.ror_vec(Vy[t-1],11), c.ror_vec(Vy[t-1],25))
                T1 = c.add_mod(c.add_mod(Vy[t-4], S1e), c.add_mod(c.ch_vec(Vy[t-1], Vy[t-2], Vy[t-3]), c.add_const(Wt, K256[t])))
                S0a = c.xor3_vec(c.ror_vec(Vx[t-1],2), c.ror_vec(Vx[t-1],13), c.ror_vec(Vx[t-1],22))
                T2 = c.add_mod(S0a, c.maj_vec(Vx[t-1], Vx[t-2], Vx[t-3]))
                c.eq_vec(Vx[t], c.add_mod(T1, T2)); c.eq_vec(Vy[t], c.add_mod(Vx[t-4], T1))
        # Require ΔA[t_end] == 0 (local quietness at Step t_end!)
        c.eq_vec(Ax[t_end], Ay[t_end])
        if t_end >= 16:
            # Also require K_31-NAF5 ΔA[16]=-Z0!
            for j in range(32):
                if (Z0 >> j) & 1: c.eq_const(Ax[16][j], 1); c.eq_const(Ay[16][j], 0)
                else: c.eq_vec([Ax[16][j]], [Ay[16][j]])
        lbl = f"FWD 8..{t_end} dw9={dw9:#010x}"
    else:
        # Backward from K_31-NAF5 exact Step 17 (t_end = t_start in {9, 10}) with ΔS[t_start-1] FREE except ΔA[t_start-1]==ΔE[t_start-1]==H for t=9!
        t_start = t_end
        core = PRESETS["k31-naf5"]
        Ax = {i: c.vec(32) for i in range(t_start-4, 18)}; Ex = {i: c.vec(32) for i in range(t_start-4, 18)}
        Ay = {i: c.vec(32) for i in range(t_start-4, 18)}; Ey = {i: c.vec(32) for i in range(t_start-4, 18)}
        Wx = {i: c.vec(32) for i in range(t_start, 18)};   Wy = {i: c.vec(32) for i in range(t_start, 18)}
        # Constrain ΔS[t_start-4..t_start-2] == 0 (for t_start=9, ΔS[5..7]==0 & ΔS[8]=(H,H)!)
        for i in range(t_start-4, t_start-1):
            c.eq_vec(Ax[i], Ay[i]); c.eq_vec(Ex[i], Ey[i])
        if t_start == 9:
            c.eq_vec(Ay[8], c.xor_vec(Ax[8], c.const_vec(H, 32)))
            c.eq_vec(Ey[8], c.xor_vec(Ex[8], c.const_vec(H, 32)))
        for t in range(t_start, 18):
            if dw[t] == 0: c.eq_vec(Wx[t], Wy[t])
            else: c.eq_vec(Wy[t], c.add_const(Wx[t], dw[t]))
            for Vx, Vy, Wt in [(Ax, Ex, Wx[t]), (Ay, Ey, Wy[t])]:
                S1e = c.xor3_vec(c.ror_vec(Vy[t-1],6), c.ror_vec(Vy[t-1],11), c.ror_vec(Vy[t-1],25))
                T1 = c.add_mod(c.add_mod(Vy[t-4], S1e), c.add_mod(c.ch_vec(Vy[t-1], Vy[t-2], Vy[t-3]), c.add_const(Wt, K256[t])))
                S0a = c.xor3_vec(c.ror_vec(Vx[t-1],2), c.ror_vec(Vx[t-1],13), c.ror_vec(Vx[t-1],22))
                T2 = c.add_mod(S0a, c.maj_vec(Vx[t-1], Vx[t-2], Vx[t-3]))
                c.eq_vec(Vx[t], c.add_mod(T1, T2)); c.eq_vec(Vy[t], c.add_mod(Vx[t-4], T1))
        for t, xv, yv in [(14,core["A14"],core["B14"]),(15,core["A15"],core["B15"]),(16,core["A16"],core["B16"]),(17,core["A17"],core["B17"])]:
            c.eq_vec(Ax[t], c.const_vec(xv, 32)); c.eq_vec(Ay[t], c.const_vec(yv, 32))
        for t, xv, yv in [(15,core["E15"],core["F15"]),(16,core["E16"],core["F16"]),(17,core["E17"],core["F17"])]:
            c.eq_vec(Ex[t], c.const_vec(xv, 32)); c.eq_vec(Ey[t], c.const_vec(yv, 32))
        lbl = f"BWD {t_start}..17 dw9={dw9:#010x}"
    t0 = time.time()
    st = solve_and_certify(c, lbl, tlim=tlim)
    return {"kind": kind, "t": t_end, "dw9": f"{dw9:#010x}", "status": st, "sec": round(time.time()-t0, 2)}

if __name__ == "__main__":
    # All 8 valid s0(W8^H) - s0(W8) signs: ±2^28 ± 2^24 ± 2^13!
    dw9_opts = [((s1*(1<<28) + s2*(1<<24) + s3*(1<<13)) & M32) for s1 in (1,-1) for s2 in (1,-1) for s3 in (1,-1)]
    tasks = (
        [("fwd_from_8", t, 0x0f002000, 45) for t in (11, 12, 13, 14, 15)]
        + [("bwd_to_17", 9, d, 45) for d in dw9_opts]
    )
    with ProcessPoolExecutor(max_workers=13) as ex:
        out = list(ex.map(test_window, tasks))
    json.dump(out, open("wave151a_RESULTS.json", "w"), indent=2)
    for r in out: print(" ", r, flush=True)
    print("WAVE151A_DONE", flush=True)
