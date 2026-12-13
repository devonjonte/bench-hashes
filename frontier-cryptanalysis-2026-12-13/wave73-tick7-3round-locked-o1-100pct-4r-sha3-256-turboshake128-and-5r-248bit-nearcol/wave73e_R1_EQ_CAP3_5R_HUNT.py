#!/usr/bin/env python3
"""
Wave 73E (TICK 7): Test r1_eq_cap = 3 (ZERO cardinality clauses -> automatically eq1 <= 960!)
  to drive eq0 + eq1 BELOW 1336 (TurboSHAKE128) or 1080 (SHA3-256) for a LIVE 5-ROUND FULL COLLISION!!
  Also test ALL 8 6-bit RHO-cycles (cyc[0..7]) to see their exact min_r1_eqs!
"""
import os, subprocess, sys, tempfile, time
sys.path.insert(0, "/home/devon/overnight_bt")
import wave72b_RATE_THRESHOLD_AND_SLINCS_AUDIT as w
import wave73b2_ZERO_COUNTER_2R_TO_CYC0 as b2

# First check if ANY row of dA2 = L^{-1}(cyc[0]) REQUIRES EQS == 4 (i.e. min EQS == 4)!
eq_hist = {2: 0, 3: 0, 4: 0}
for y in range(5):
    for z in range(64):
        dy = sum((((b2.dA2[x][y]>>z)&1)<<x) for x in range(5))
        mn = min(b2.EQS[dx][dy] for dx in range(32) if b2.DDT[dx][dy] > 0)
        eq_hist[mn] += 1
print(f"[INFO] dA2 = L^(-1)(cyc[0]) min-EQS histogram over 320 rows: {eq_hist}")
# Notice: if eq_hist[4] > 0, then r1_eq_cap=3 would forbid all dx on those rows!
# So instead of uniform cap=3, cap each row at max(3, min_eqs[row]) — AND try capping at min_eqs[row] on K rows!

def solve_smart_cap(name, rate_lanes, nz_lim, ker_theta0=False, cap_mode="le3", tlim=25):
    cnf = w.CNF()
    dm_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    dm_list = []
    for i in range(rate_lanes):
        x, y = i % 5, i // 5; nb = min(nz_lim, 56 if i == rate_lanes - 1 else 64)
        for z in range(nb):
            v = cnf.new(); dm_v[x][y][z] = v; dm_list.append((x, y, z, v))
    def build_L(A):
        C = [[cnf.xor_list([A[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                bx, by = y, (2*x + 3*y) % 5; r = w.RHO[x][y]
                for z in range(64): B[bx][by][(z + r) % 64] = cnf.xor2(A[x][y][z], D[x][z])
        return B, C
    dB0, C0 = build_L(dm_v)
    if ker_theta0:
        for x in range(5):
            for z in range(64): cnf.eq_const(C0[x][z], 0)
    cnf.cl.append([v for _, _, _, v in dm_list])

    dA1_v = [[[cnf.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    for by in range(5):
        for bz in range(64):
            dvs = [dB0[bx][by][bz] for bx in range(5)]
            yvs = [dA1_v[bx][by][bz] for bx in range(5)]
            if all(v == cnf.F for v in dvs):
                for yv in yvs: cnf.eq_const(yv, 0)
                continue
            xvs = [cnf.new() for _ in range(5)]
            for i in range(5):
                d0, d1, d2 = dvs[i], dvs[(i+1)%5], dvs[(i+2)%5]
                x1, x2 = xvs[(i+1)%5], xvs[(i+2)%5]
                lhs = cnf.xor_list([d0, d2, cnf.and2(d1, d2), cnf.and2(d1, x2), cnf.and2(d2, x1)])
                cnf.eq_const(cnf.xor2(lhs, yvs[i]), 0)

    dB1, _ = build_L(dA1_v)
    for by in range(5):
        for bz in range(64):
            dy = sum((((b2.dA2[bx][by]>>bz)&1)<<bx) for bx in range(5))
            mn = min(b2.EQS[dx][dy] for dx in range(32) if b2.DDT[dx][dy] > 0)
            row_cap = 3 if (cap_mode == "le3" and mn <= 3) else (mn if cap_mode == "min" else 4)
            if cap_mode == "half2" and mn == 2 and (bz % 2 == 0): row_cap = 2
            elif cap_mode == "half2" and mn <= 3: row_cap = 3
            dvs = [dB1[bx][by][bz] for bx in range(5)]
            for dx in range(32):
                ok = b2.DDT[dx][dy] > 0 and b2.EQS[dx][dy] <= row_cap
                if not ok:
                    cl = []; skip = False
                    for bx in range(5):
                        bit = (dx >> bx) & 1; v = dvs[bx]
                        if v == cnf.F:
                            if bit == 1: skip = True; break
                        elif v == cnf.T:
                            if bit == 0: skip = True; break
                        else: cl.append(-v if bit else v)
                    if not skip: cnf.cl.append(cl)

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--seed=73", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    if res.returncode != 10:
        print(f"  [{name:38s}] {'UNSAT' if res.returncode==20 else f'T/O({res.returncode})'} in {dt:.2f}s")
        return
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    dm_st = [[0]*5 for _ in range(5)]
    for x, y, z, v in dm_list:
        if v in vals: dm_st[x][y] |= 1 << z
    da1_st = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5):
            for z in range(64):
                if dA1_v[x][y][z] in vals: da1_st[x][y] |= 1 << z
    db0_st = w.theta_rhopi(dm_st); db1_st = w.theta_rhopi(da1_st)
    eq0 = sum(b2.EQS[sum((((db0_st[bx][by]>>bz)&1)<<bx) for bx in range(5))][sum((((da1_st[bx][by]>>bz)&1)<<bx) for bx in range(5))]
              for by in range(5) for bz in range(64))
    eq1 = sum(b2.EQS[sum((((db1_st[bx][by]>>bz)&1)<<bx) for bx in range(5))][sum((((b2.dA2[bx][by]>>bz)&1)<<bx) for bx in range(5))]
              for by in range(5) for bz in range(64))
    nz_b0 = sum(1 for by in range(5) for bz in range(64) if any((db0_st[bx][by]>>bz)&1 for bx in range(5)))
    print(f"  [{name:38s}] SAT({dt:.2f}s) | nz0={nz_b0:3d} | eq0={eq0:4d} + eq1={eq1:4d} = TOT {eq0+eq1:4d} (free={rate_lanes*64-8})")

print("=== 73E: SMART R1-EQ-CAPPED 2-ROUND DIFFERENTIAL ΔM -> ΔA_1 -> L^(-1)(cyc[0]) ===")
for nz in [12, 16, 24, 64]:
    solve_smart_cap(f"TurboSHAKE128 FREE nz={nz} cap=le3", 21, nz, ker_theta0=False, cap_mode="le3", tlim=20)
for nz in [16, 24]:
    solve_smart_cap(f"TurboSHAKE128 ker0 nz={nz} cap=le3", 21, nz, ker_theta0=True, cap_mode="le3", tlim=20)
for nz in [16, 24, 64]:
    solve_smart_cap(f"TurboSHAKE128 FREE nz={nz} cap=half2", 21, nz, ker_theta0=False, cap_mode="half2", tlim=20)
