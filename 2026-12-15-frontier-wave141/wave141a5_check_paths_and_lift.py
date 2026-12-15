import sys, os, json, time
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify, read_vec
from sha2_tail_auditor import K256, M32, H

sats = json.load(open("wave141a4_SAT_PATHS.json"))
print(f"Loaded {len(sats)} SAT signed-bit Steps 8..17 paths!", flush=True)

# First check if a path is locally concrete-consistent at EACH single step t=8..17!
DW_pos = {8:H, 9:0x0f002000, 10:H, 11:(0x4179c075-0x557d8add)&M32, 12:(-0x00205000)&M32, 13:0, 14:0, 15:0, 16:0x0f002000, 17:H}
DW_neg = dict(DW_pos); DW_neg[9] = DW_neg[16] = (-0x0f002000) & M32

for idx, rec in enumerate(sats[:4]):
    mode, dw9, path = rec["mode"], rec["dw9"], rec["path"]
    dw = DW_pos if dw9 == "pos" else DW_neg
    print(f"\n--- Path #{idx}: {mode} dw9={dw9} act[9..15]={rec['tot_act']} ---", flush=True)
    # Test single-step concrete realizability for each t=8..17, then progressive windows!
    c = CNF()
    Ax = {i: c.vec(32) for i in range(4, 18)}; Ex = {i: c.vec(32) for i in range(4, 18)}
    Ay = {i: (Ax[i] if i < 8 else c.vec(32)) for i in range(4, 18)}
    Ey = {i: (Ex[i] if i < 8 else c.vec(32)) for i in range(4, 18)}
    Wx = {i: c.vec(32) for i in range(8, 18)}; Wy = {i: c.vec(32) for i in range(8, 18)}
    for t in range(8, 18):
        if dw[t] == 0: c.eq_vec(Wx[t], Wy[t])
        else: c.eq_vec(Wy[t], c.add_const(Wx[t], dw[t]))
        for Vx, Vy, Wt in [(Ax, Ex, Wx[t]), (Ay, Ey, Wy[t])]:
            S1e = c.xor3_vec(c.ror_vec(Vy[t-1],6), c.ror_vec(Vy[t-1],11), c.ror_vec(Vy[t-1],25))
            T1 = c.add_mod(c.add_mod(Vy[t-4], S1e), c.add_mod(c.ch_vec(Vy[t-1], Vy[t-2], Vy[t-3]), c.add_const(Wt, K256[t])))
            S0a = c.xor3_vec(c.ror_vec(Vx[t-1],2), c.ror_vec(Vx[t-1],13), c.ror_vec(Vx[t-1],22))
            T2 = c.add_mod(S0a, c.maj_vec(Vx[t-1], Vx[t-2], Vx[t-3]))
            c.eq_vec(Vx[t], c.add_mod(T1, T2)); c.eq_vec(Vy[t], c.add_mod(Vx[t-4], T1))
    # Fix EXACT signed diffs from the SAT path on all Steps 8..17!
    for nm, Vx, Vy in [("A", Ax, Ay), ("E", Ex, Ey)]:
        for t in range(8, 18):
            pos, neg = path[nm][str(t)]
            for j in range(32):
                if (pos >> j) & 1: c.eq_const(Vx[t][j], 0); c.eq_const(Vy[t][j], 1)
                elif (neg >> j) & 1: c.eq_const(Vx[t][j], 1); c.eq_const(Vy[t][j], 0)
                else: c.eq_vec([Vx[t][j]], [Vy[t][j]])
    st, vals, dt = solve_and_certify(c, f"EXACT LIFT #{idx} ({mode} {dw9})", tlim=12, return_model=True)
    if st == "SAT" and vals is not None:
        print("  !!!!!! HOLY GRAIL CONCRETE CORE_31-NAF5 SOLVED !!!!!!", flush=True)
        out = {
            "mode": mode, "dw9": dw9,
            "st7": [read_vec(Ax[7],vals),read_vec(Ax[6],vals),read_vec(Ax[5],vals),read_vec(Ax[4],vals),
                    read_vec(Ex[7],vals),read_vec(Ex[6],vals),read_vec(Ex[5],vals),read_vec(Ex[4],vals)],
            "st1_17": [read_vec(Ax[17],vals),read_vec(Ax[16],vals),read_vec(Ax[15],vals),read_vec(Ax[14],vals),
                       read_vec(Ex[17],vals),read_vec(Ex[16],vals),read_vec(Ex[15],vals),read_vec(Ex[14],vals)],
            "st2_17": [read_vec(Ay[17],vals),read_vec(Ay[16],vals),read_vec(Ay[15],vals),read_vec(Ay[14],vals),
                       read_vec(Ey[17],vals),read_vec(Ey[16],vals),read_vec(Ey[15],vals),read_vec(Ey[14],vals)],
            "W1": {str(t): read_vec(Wx[t],vals) for t in range(8,18)},
            "W2": {str(t): read_vec(Wy[t],vals) for t in range(8,18)},
        }
        json.dump(out, open("wave141a5_HOLY_GRAIL.json", "w"), indent=2)
        break
print("WAVE141A5_DONE", flush=True)
