#!/usr/bin/env python3
"""
Wave 73B-1 (TICK 7): THE 5-ROUND SHA3-256 / TurboSHAKE128 COLLISION ASSAULT!
  Target: ΔA_2 = L^{-1}(cyc[0]) -> ΔB_2 = cyc[0] -> R_2 + R_3 + R_4 collides at Round 5 with prob 2^{-19.68}!!
  Step 1: Find a 2-round differential ΔM (rate-only) -> χ_0 -> ΔA_1 -> L -> ΔB_1 -> χ_1 -> ΔA_2 = L^{-1}(cyc[0])
          minimizing the total R_0 + R_1 equation count (and check if ΔM in ker(θ_0) with small weight works!).
  Step 2: Check direct 2-round (M, ΔM) -> ΔA_2 = L^{-1}(cyc[0]) SAT + R_0-linearized (x_{i+1}=const) solver!
"""
import os, subprocess, sys, tempfile, time
sys.path.insert(0, "/home/devon/overnight_bt")
import wave72b_RATE_THRESHOLD_AND_SLINCS_AUDIT as w

def chi5(v):
    out = 0
    for i in range(5):
        b0=(v>>i)&1; b1=(v>>((i+1)%5))&1; b2=(v>>((i+2)%5))&1
        out |= (b0 ^ ((1^b1)&b2)) << i
    return out

DDT = [[0]*32 for _ in range(32)]
EQS = [[9]*32 for _ in range(32)]
for dx in range(32):
    for x in range(32):
        dy = chi5(x) ^ chi5(x ^ dx)
        DDT[dx][dy] += 1
for dx in range(32):
    for dy in range(32):
        if DDT[dx][dy] > 0:
            EQS[dx][dy] = 5 - (DDT[dx][dy].bit_length() - 1)

# dA2 = L^{-1}(cyc[0]) = w.dA1! (Since w.dA1 was already computed as theta_inv(pi_rho_inv(dB1=CYC0))!)
dA2 = w.dA1
nz_dA2 = sum(1 for y in range(5) for z in range(64) if any((dA2[x][y]>>z)&1 for x in range(5)))
print(f"[INFO] Target ΔA_2 = L^(-1)(cyc[0]): {nz_dA2}/320 nonzero rows, total hw = {sum(bin(dA2[x][y]).count('1') for x in range(5) for y in range(5))}")

# Check exact minimum possible sum of EQS(dB1, dA2) over ALL valid dB1 rows (ignoring L-consistency first!)
min_r1_eqs = 0
hw1_rows = 0
for y in range(5):
    for z in range(64):
        dy = sum((((dA2[x][y]>>z)&1)<<x) for x in range(5))
        mn = min(EQS[dx][dy] for dx in range(32) if DDT[dx][dy] > 0)
        min_r1_eqs += mn
        if mn == 2: hw1_rows += 1
print(f"[INFO] Unconstrained theoretical min sum EQS(dB1 -> dA2) = {min_r1_eqs} (hw=1 feasible on {hw1_rows}/320 rows!)")

def solve_2r_diff(name, rate_lanes, ker_theta0=False, max_dm_wt=None, r1_eq_cap=None, tlim=30):
    cnf = w.CNF()
    dm_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    dm_list = []
    for i in range(rate_lanes):
        x, y = i % 5, i // 5; nb = 56 if i == rate_lanes - 1 else 64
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
        # Non-trivial ΔM
        cnf.cl.append([v for _, _, _, v in dm_list])

    # dA1 variables (all 1600 bits!)
    dA1_v = [[[cnf.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    # Enforce DDT(dB0[r], dA1[r]) > 0 on every row r:
    # Exact algebraic condition for DDT(dx, dy) > 0:
    # Wait: easiest exact encoding is via auxiliary x0[0..4] (5 vars/row) with chi5(x0)^chi5(x0^dx) == dy!!
    # That's ONLY 5 vars + 5 equations per row = 1600 vars total and 100% exact!
    for by in range(5):
        for bz in range(64):
            xvs = [cnf.new() for _ in range(5)]
            dvs = [dB0[bx][by][bz] for bx in range(5)]
            yvs = [dA1_v[bx][by][bz] for bx in range(5)]
            for i in range(5):
                d0, d1, d2 = dvs[i], dvs[(i+1)%5], dvs[(i+2)%5]
                x1, x2 = xvs[(i+1)%5], xvs[(i+2)%5]
                lhs = cnf.xor_list([d0, d2, cnf.and2(d1, d2), cnf.and2(d1, x2), cnf.and2(d2, x1)])
                cnf.eq_const(cnf.xor2(lhs, yvs[i]), 0)

    dB1, _ = build_L(dA1_v)
    # Enforce DDT(dB1[r], dA2[r]) > 0 on every row r (exact forbidden-dx clauses, only <= 32 per row!):
    for by in range(5):
        for bz in range(64):
            dy = sum((((dA2[bx][by]>>bz)&1)<<bx) for bx in range(5))
            dvs = [dB1[bx][by][bz] for bx in range(5)]
            for dx in range(32):
                ok = DDT[dx][dy] > 0 and (r1_eq_cap is None or EQS[dx][dy] <= r1_eq_cap)
                if not ok:
                    cl = [-dvs[bx] if ((dx>>bx)&1) else dvs[bx] for bx in range(5)]
                    cnf.cl.append(cl)

    # Optional: bound hw(ΔM) if ker_theta0 (sequential counter)
    if max_dm_wt is not None:
        lits = [v for _, _, _, v in dm_list]
        n = len(lits); k = max_dm_wt
        s = [[cnf.new() for _ in range(k)] for _ in range(n - 1)]
        cnf.cl.append([-lits[0], s[0][0]])
        for j in range(1, k): cnf.cl.append([-s[0][j]])
        for i in range(1, n - 1):
            cnf.cl.append([-lits[i], s[i][0]])
            cnf.cl.append([-s[i-1][0], s[i][0]])
            for j in range(1, k):
                cnf.cl.append([-lits[i], -s[i-1][j-1], s[i][j]])
                cnf.cl.append([-s[i-1][j], s[i][j]])
            cnf.cl.append([-lits[i], -s[i-1][k-1]])
        cnf.cl.append([-lits[n-1], -s[n-2][k-1]])

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--seed=73", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    if res.returncode != 10:
        st = "UNSAT" if res.returncode == 20 else f"T/O({res.returncode})"
        print(f"  [{name:34s}] {st} in {dt:.2f}s")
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
    eq0 = sum(EQS[sum((((db0_st[bx][by]>>bz)&1)<<bx) for bx in range(5))][sum((((da1_st[bx][by]>>bz)&1)<<bx) for bx in range(5))]
              for by in range(5) for bz in range(64))
    eq1 = sum(EQS[sum((((db1_st[bx][by]>>bz)&1)<<bx) for bx in range(5))][sum((((dA2[bx][by]>>bz)&1)<<bx) for bx in range(5))]
              for by in range(5) for bz in range(64))
    hw_dm = sum(bin(dm_st[x][y]).count('1') for x in range(5) for y in range(5))
    nz_b0 = sum(1 for by in range(5) for bz in range(64) if any((db0_st[bx][by]>>bz)&1 for bx in range(5)))
    print(f"  [{name:34s}] SAT in {dt:.2f}s | hw(ΔM)={hw_dm:3d} | nz(ΔB0)={nz_b0:3d}/320 | eq0={eq0:4d} + eq1={eq1:4d} = TOT {eq0+eq1:4d} (rate_free={rate_lanes*64-8})")

print("=== 73B-1: 2-ROUND DIFFERENTIAL ΔM -> ΔA_1 -> ΔA_2 = L^(-1)(cyc[0]) (FOR 5-ROUND COLLISION!!) ===")
solve_2r_diff("TurboSHAKE128 (r=1344) free", 21, ker_theta0=False, tlim=20)
solve_2r_diff("TurboSHAKE128 ker(θ0) hw<=60", 21, ker_theta0=True, max_dm_wt=60, tlim=20)
solve_2r_diff("TurboSHAKE128 ker(θ0) hw<=30", 21, ker_theta0=True, max_dm_wt=30, tlim=20)
solve_2r_diff("TurboSHAKE128 ker(θ0) hw<=20", 21, ker_theta0=True, max_dm_wt=20, tlim=20)
solve_2r_diff("TurboSHAKE128 ker(θ0) hw<=12", 21, ker_theta0=True, max_dm_wt=12, tlim=20)
solve_2r_diff("SHA3-256 (r=1088) ker(θ0) hw<=60", 17, ker_theta0=True, max_dm_wt=60, tlim=20)
solve_2r_diff("SHA3-256 (r=1088) ker(θ0) hw<=30", 17, ker_theta0=True, max_dm_wt=30, tlim=20)
solve_2r_diff("SHA3-256 (r=1088) ker(θ0) hw<=20", 17, ker_theta0=True, max_dm_wt=20, tlim=20)
