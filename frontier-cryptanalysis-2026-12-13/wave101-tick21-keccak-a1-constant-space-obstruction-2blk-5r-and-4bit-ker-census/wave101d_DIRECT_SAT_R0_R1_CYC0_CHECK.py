import time, subprocess, json
from wave99h_5R_FULL_256BIT_TURBOSHAKE_AND_253BIT_SHA3_224_QUADLIN import build_hw12_cnf_rl
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    apply_L, RC, RHO, M64, k_round, DDT, EQS, MIN_COST, fiber_affine_eqs, fiber_chi5_affine, axor, CNF
)
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import dA2_flat as CYC0_A2

def solve_concrete_r0_r1_in_sat(dm_fl, da1_fl, two_block=False, tlim=15):
    """Exact bit-level CNF for concrete S_2 satisfying BOTH R_0 (exact χ_0!) AND R_1 (372 linear eqs -> ΔA_2 == CYC0_A2)!
    NO artificial linearization of hw==1 quads! Uses actual nonlinear χ_0 on hw==1 rows!"""
    db0 = apply_L(dm_fl); db1 = apply_L(da1_fl)
    cnf = CNF()
    # S_2 variables: 25 x 64 bits (if 1-block: lanes 21..24 = 0, byte 167 = 0x9F; if 2-block: ALL 1600 bits free!)
    S2 = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    for i in range(25):
        xx, yy = i%5, i//5
        for zz in range(64):
            if not two_block and i >= 21: S2[xx][yy][zz] = cnf.F
            elif not two_block and i == 20 and zz >= 56: S2[xx][yy][zz] = cnf.T if ((0x9F >> (zz-56)) & 1) else cnf.F
            else: S2[xx][yy][zz] = cnf.new()
    def bL(A):
        C = [[cnf.xor_l([A[xx][yy][zz] for yy in range(5)]) for zz in range(64)] for xx in range(5)]
        D = [[cnf.xor2(C[(xx-1)%5][zz], C[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
        B = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for xx in range(5):
            for yy in range(5):
                bx, by = yy, (2*xx+3*yy)%5; rr = RHO[xx][yy]
                for zz in range(64): B[bx][by][(zz+rr)%64] = cnf.xor2(A[xx][yy][zz], D[xx][zz])
        return B
    B0 = bL(S2)
    # R_0 fiber equations + EXACT χ_0 (affine on hw>=2, exact 1 AND gate on hw==1!) -> A_1!
    A1 = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    for yy in range(5):
        for zz in range(64):
            dx = sum(((db0[5*yy+l]>>zz)&1)<<l for l in range(5))
            dy = sum(((da1_fl[5*yy+l]>>zz)&1)<<l for l in range(5))
            b5 = [B0[l][yy][zz] for l in range(5)]
            for fm, fr in fiber_affine_eqs(dx, dy):
                lits = [b5[l] for l in range(5) if (fm>>l)&1]
                cnf.eq_c(cnf.xor_l(lits), fr)
            rcb = ((RC[0]>>zz)&1) if (yy==0) else 0
            if bin(dx).count("1") >= 2:
                aff = fiber_chi5_affine(dx, dy)
                for j in range(5):
                    am, ac = aff[j]
                    v = cnf.xor_l([b5[l] for l in range(5) if (am>>l)&1])
                    if (ac ^ (rcb if j==0 else 0)): v = -v
                    A1[j][yy][zz] = v
            else:
                for j in range(5):
                    # Exact χ_5 bit j: b5[j] ^ ((~b5[j+1]) & b5[j+2])
                    v = cnf.xor2(b5[j], cnf.and2(-b5[(j+1)%5], b5[(j+2)%5]))
                    if (rcb if j==0 else 0): v = -v
                    A1[j][yy][zz] = v
    B1 = bL(A1)
    # R_1 fiber equations (-> ΔA_2 == CYC0_A2)!
    for yy in range(5):
        for zz in range(64):
            dy = sum(((CYC0_A2[5*yy+l]>>zz)&1)<<l for l in range(5))
            if dy == 0: continue
            dx = sum(((db1[5*yy+l]>>zz)&1)<<l for l in range(5))
            b5 = [B1[l][yy][zz] for l in range(5)]
            for fm, fr in fiber_affine_eqs(dx, dy):
                lits = [b5[l] for l in range(5) if (fm>>l)&1]
                cnf.eq_c(cnf.xor_l(lits), fr)
    fn = f"/tmp/w101d_{'2b' if two_block else '1b'}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tlim}", fn], capture_output=True, text=True)
    st = {10:"SAT", 20:"UNSAT"}.get(r.returncode, "TO")
    S2_out = None
    if st == "SAT":
        vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        S2_out = [0]*25
        for i in range(25):
            xx, yy = i%5, i//5
            for zz in range(64):
                l = S2[xx][yy][zz]
                if l == cnf.T or (l > 0 and l in vals): S2_out[i] |= (1<<zz)
        a2A = k_round(k_round(S2_out, RC[0]), RC[1])
        a2B = k_round(k_round([S2_out[i]^dm_fl[i] for i in range(25)], RC[0]), RC[1])
        assert [a2A[i]^a2B[i] for i in range(25)] == CYC0_A2
    return st, time.time()-t0, cnf.nv, len(cnf.cl), S2_out

print("=== WAVE 101D: EXACT NONLINEAR-χ_0 SAT SOLVE OF R_0 + R_1 -> ΔA_2 == CYC0_A2 (1-BLK & 2-BLK!) ===", flush=True)
# Test mh2 = 170 (seed=267888, our bad=1/4 champion!) AND mh2 = 140 AND mh2 = 200!
for mh2, sd in [(170, 267888), (195, 295811), (150, 101500), (220, 101600)]:
    fn, dm_l, dA1_v = build_hw12_cnf_rl(21, CYC0_A2, mh2, f"w101d_mh{mh2}")
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={sd}", "--time=10", fn], capture_output=True, text=True)
    if r.returncode != 10:
        print(f"  [mh2={mh2} sd={sd}] trail not SAT"); continue
    vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    dm_fl = [0]*25
    for xx,yy,zz,v in dm_l:
        if v in vals: dm_fl[xx+5*yy] |= (1<<zz)
    da1_fl = [0]*25
    for xx in range(5):
        for yy in range(5):
            for zz in range(64):
                if dA1_v[xx][yy][zz] in vals: da1_fl[xx+5*yy] |= (1<<zz)
    for tb in (False, True):
        st, dt, nv, nc, s2 = solve_concrete_r0_r1_in_sat(dm_fl, da1_fl, two_block=tb, tlim=12)
        print(f"  [mh2={mh2} sd={sd:6d} {'2-BLK(free C1)' if tb else '1-BLK(C1=0)  '}] {st:5s} in {dt:5.2f}s ({nv} vars, {nc} cls)" + (" *** CONCRETE R0+R1 WITNESS FOUND!! ***" if s2 else ""), flush=True)
