import os, subprocess, sys, tempfile, time, json, random
sys.path.insert(0, "/home/devon/overnight_bt")
from wave85a5_5R_COLLISION_DB3_OPT_CONNECTOR import (
    w, chi5, DDT, EQS, M64, rol64, apply_L_inv_64, CYC0_PTS, OPT_DXS, dB3, dA2
)

# Wait: wave85a5 imported wave72b at top level (which took ~3s); let's check our exact dA2 min_cost breakdown!
MIN_COST = [0 if dy == 0 else min(EQS[dx][dy] for dx in range(1, 32) if DDT[dx][dy] > 0) for dy in range(32)]
c_min = sum(MIN_COST[sum((((dA2[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
n_eq2 = sum(1 for y in range(5) for z in range(64) if MIN_COST[sum((((dA2[x][y]>>z)&1)<<x) for x in range(5))] == 2)
n_eq3 = sum(1 for y in range(5) for z in range(64) if MIN_COST[sum((((dA2[x][y]>>z)&1)<<x) for x in range(5))] == 3)
print(f"dA2 breakdown: 0-rows={320-n_eq2-n_eq3}, min_cost=2 rows={n_eq2}, min_cost=3 rows={n_eq3} -> sum={c_min}!")

# Test 1: Pure 100%-affine R_0 (ALL 320 rows hw(dB0)>=2 AND EQS<=3 => eq0 == 960!) + exact min-cost R_1 (eq1 == 372 => 960+372=1332 < 1336!)
# Test 2: Allow hw(dB0)==0 (zero rows!) AND hw(dB0)>=2 with EQS<=3, plus r1_exact_min (or cap<=3)!
# Test 3: Allow hw(dB0)==1 (DDT=8, cost=2!) AND hw>=2 (DDT=4, cost=3) -> drives eq0 way down to ~700, eq0+eq1 ~ 1072 (SPARE = +264!!)
def solve_2r_precise(name, rate_lanes=21, r0_mode="all_hw2_le3", r1_mode="exact_min", tlim=25):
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
    dB0, _ = build_L(dm_v)
    cnf.cl.append([v for _, _, _, v in dm_list])

    # Precompute allowed (dx, dy) pairs for R_0!
    # Notice: instead of encoding xvs, encode (dB0_row, dA1_row) directly via allowed DDT table?
    # Wait: for 10 bits (dx, dy), there are 1024 entries — encoding xvs is only 10 clauses!
    # We just ALSO forbid disallowed dx on dB0_row AND disallow (dx, dy) with EQS[dx][dy] > 3!
    dA1_v = [[[cnf.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    for by in range(5):
        for bz in range(64):
            dvs = [dB0[bx][by][bz] for bx in range(5)]
            yvs = [dA1_v[bx][by][bz] for bx in range(5)]
            xvs = [cnf.new() for _ in range(5)]
            for i in range(5):
                d0, d1, d2 = dvs[i], dvs[(i+1)%5], dvs[(i+2)%5]
                x1, x2 = xvs[(i+1)%5], xvs[(i+2)%5]
                lhs = cnf.xor_list([d0, d2, cnf.and2(d1, d2), cnf.and2(d1, x2), cnf.and2(d2, x1)])
                cnf.eq_const(cnf.xor2(lhs, yvs[i]), 0)
            if r0_mode == "all_hw2_le3":
                # Forbid hw(dx) < 2 AND hw(dx) > 2 (wait: ONLY hw(dx)==2 has DDT==4, i.e., EQS==3! hw>=3 has DDT==2 -> EQS==4!)
                for dx in range(32):
                    if bin(dx).count("1") != 2:
                        cnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)])
            elif r0_mode == "hw0_or_hw2":
                for dx in range(32):
                    if bin(dx).count("1") not in (0, 2):
                        cnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)])
            elif r0_mode == "hw1_or_hw2":
                # hw==1 (EQS=2!) or hw==2 (EQS=3!) — ZERO EQS=4 rows!
                for dx in range(32):
                    if bin(dx).count("1") not in (1, 2):
                        cnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)])
            elif r0_mode == "hw_le2":
                # hw in {0, 1, 2} — ZERO EQS=4 rows!
                for dx in range(32):
                    if bin(dx).count("1") > 2:
                        cnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)])

    dB1, _ = build_L(dA1_v)
    for by in range(5):
        for bz in range(64):
            dy = sum((((dA2[bx][by]>>bz)&1)<<bx) for bx in range(5))
            dvs = [dB1[bx][by][bz] for bx in range(5)]
            if dy == 0:
                for v in dvs: cnf.eq_const(v, 0)
                continue
            mc = MIN_COST[dy]
            for dx in range(32):
                if r1_mode == "exact_min":
                    ok = (DDT[dx][dy] > 0 and EQS[dx][dy] == mc)
                elif r1_mode == "le3":
                    ok = (DDT[dx][dy] > 0 and EQS[dx][dy] <= 3)
                else:
                    ok = (DDT[dx][dy] > 0)
                if not ok:
                    cnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)])

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--seed=85", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    if res.returncode != 10:
        print(f"  [{name:36s}] {'UNSAT' if res.returncode==20 else f'T/O({res.returncode})'} in {dt:.2f}s (vars={cnf.nv})")
        return None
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
    hcnt = [0]*6
    eq0 = 0
    for by in range(5):
        for bz in range(64):
            dx = sum((((db0_st[bx][by]>>bz)&1)<<bx) for bx in range(5))
            dy = sum((((da1_st[bx][by]>>bz)&1)<<bx) for bx in range(5))
            hcnt[bin(dx).count("1")] += 1
            eq0 += EQS[dx][dy]
    eq1 = sum(EQS[sum((((db1_st[bx][by]>>bz)&1)<<bx) for bx in range(5))][sum((((dA2[bx][by]>>bz)&1)<<bx) for bx in range(5))]
              for by in range(5) for bz in range(64))
    free_b = rate_lanes * 64 - 8
    spare = free_b - eq0 - eq1
    print(f"  *** [{name:36s}] SAT({dt:.2f}s) | R0 hw={hcnt[:4]} | eq0={eq0:3d} + eq1={eq1:3d} = {eq0+eq1:4d} vs {free_b} (SPARE={spare:+4d}!!) ***")
    return {"name": name, "rate_lanes": rate_lanes, "r0_mode": r0_mode, "r1_mode": r1_mode,
            "hcnt": hcnt, "eq0": eq0, "eq1": eq1, "spare": spare, "dm": dm_st, "da1": da1_st, "db0": db0_st, "db1": db1_st}

if __name__ == "__main__":
    print("=== HUNTING PURE GF(2) / HIGH-SPARE 5-ROUND TURBOSHAKE128 (AND SHA3-256!) COLLISION TRAILS ===")
    results = []
    for nm, rl, r0m, r1m in [
        ("TS128 all_hw2 + r1_exact_min", 21, "all_hw2_le3", "exact_min"),
        ("TS128 hw0_or_hw2 + r1_exact_min", 21, "hw0_or_hw2", "exact_min"),
        ("TS128 hw1_or_hw2 + r1_exact_min", 21, "hw1_or_hw2", "exact_min"),
        ("TS128 hw_le2 + r1_exact_min", 21, "hw_le2", "exact_min"),
        ("TS128 hw_le2 + r1_le3", 21, "hw_le2", "le3"),
        ("SHA3-256 hw_le2 + r1_exact_min", 17, "hw_le2", "exact_min"),
        ("SHA3-256 hw_le2 + r1_le3", 17, "hw_le2", "le3"),
    ]:
        r = solve_2r_precise(nm, rl, r0m, r1m, tlim=25)
        if r: results.append(r)
    if results:
        json.dump(results, open("/home/devon/overnight_bt/wave85a6_5r_trails.json", "w"), indent=2)
