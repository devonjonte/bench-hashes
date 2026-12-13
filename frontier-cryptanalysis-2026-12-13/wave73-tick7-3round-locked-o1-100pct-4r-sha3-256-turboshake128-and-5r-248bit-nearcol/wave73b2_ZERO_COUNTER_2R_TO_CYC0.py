#!/usr/bin/env python3
"""
Wave 73B-1b (TICK 7): ZERO-CARDINALITY-CLAUSE 2-round differential search
  ΔM (ker(θ_0), active ONLY on z in [0, nz_lim)) -> ΔA_1 -> ΔA_2 = L^{-1}(cyc[0])
  AND direct test of whether eq0 + eq1 < rate_free (1336 for TurboSHAKE128, 1080 for SHA3-256)!!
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
    for x in range(32): DDT[dx][chi5(x)^chi5(x^dx)] += 1
for dx in range(32):
    for dy in range(32):
        if DDT[dx][dy] > 0: EQS[dx][dy] = 5 - (DDT[dx][dy].bit_length() - 1)
dA2 = w.dA1

def solve_slices(name, rate_lanes, nz_lim, ker_theta0=True, r1_eq_cap=None, tlim=20):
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
            # If ALL 5 dvs are cnf.F (zero row of ΔB_0!), then yvs MUST be all 0!! (HUGE speedup!)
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
            dy = sum((((dA2[bx][by]>>bz)&1)<<bx) for bx in range(5))
            dvs = [dB1[bx][by][bz] for bx in range(5)]
            for dx in range(32):
                ok = DDT[dx][dy] > 0 and (r1_eq_cap is None or EQS[dx][dy] <= r1_eq_cap)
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
        print(f"  [{name:34s}] {'UNSAT' if res.returncode==20 else f'T/O({res.returncode})'} in {dt:.2f}s (vars={cnf.nv})")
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
    print(f"  [{name:34s}] SAT({dt:.2f}s) | hw(ΔM)={hw_dm:3d} | nz(ΔB0)={nz_b0:3d}/320 | eq0={eq0:4d} + eq1={eq1:4d} = TOT {eq0+eq1:4d} (free={rate_lanes*64-8})")

print("=== ZERO-COUNTER SLICE-RESTRICTED 2-ROUND DIFFERENTIAL ΔM -> ΔA_1 -> L^(-1)(cyc[0]) ===")
for nz in [2, 4, 6, 8, 12, 16, 24]:
    solve_slices(f"TurboSHAKE128 ker(θ0) nz={nz}", 21, nz, ker_theta0=True, tlim=15)
for nz in [4, 8, 12, 16, 24]:
    solve_slices(f"SHA3-256 ker(θ0) nz={nz}", 17, nz, ker_theta0=True, tlim=15)
for nz in [8, 12, 16]:
    solve_slices(f"TurboSHAKE128 FREE nz={nz}", 21, nz, ker_theta0=False, tlim=15)
