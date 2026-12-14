import time, subprocess, json, math
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave99h_5R_FULL_256BIT_TURBOSHAKE_AND_253BIT_SHA3_224_QUADLIN import build_hw12_cnf_rl
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    best_dB2, apply_L, RC, RHO, M64, k_round, DDT, EQS, MIN_COST, fiber_affine_eqs, fiber_chi5_affine, axor, CNF
)

eq1, c2, dxs, B2_4042, A2_4042, nz = best_dB2(4, 0, 2)

def test_sha3_1blk_seed(args):
    fn, dm_l, dA1_v, seed, tlim_trail, tlim_r01 = args
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tlim_trail}", fn],
                       capture_output=True, text=True)
    if r.returncode != 10: return (seed, "TRAIL_" + {20:"UNSAT"}.get(r.returncode,"TO"), 0, None)
    vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    dm_fl = [0]*25
    for xx,yy,zz,v in dm_l:
        if v in vals: dm_fl[xx+5*yy] |= (1<<zz)
    da1_fl = [0]*25
    for xx in range(5):
        for yy in range(5):
            for zz in range(64):
                if dA1_v[xx][yy][zz] in vals: da1_fl[xx+5*yy] |= (1<<zz)
    db0 = apply_L(dm_fl); db1 = apply_L(da1_fl)
    # Build EXACT nonlinear-χ_0 CNF for 1-block 135-byte FIPS 202 SHA3-256 (pad=0x86, 8 zero cap lanes)!
    cnf = CNF()
    S2 = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    for i in range(17):
        xx, yy = i%5, i//5
        for zz in range(64):
            if i == 16 and zz >= 56: S2[xx][yy][zz] = cnf.T if ((0x86 >> (zz-56)) & 1) else cnf.F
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
    A1 = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    for yy in range(5):
        for zz in range(64):
            dx = sum(((db0[5*yy+l]>>zz)&1)<<l for l in range(5))
            dy = sum(((da1_fl[5*yy+l]>>zz)&1)<<l for l in range(5))
            b5 = [B0[l][yy][zz] for l in range(5)]
            for fm, fr in fiber_affine_eqs(dx, dy):
                cnf.eq_c(cnf.xor_l([b5[l] for l in range(5) if (fm>>l)&1]), fr)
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
                    v = cnf.xor2(b5[j], cnf.and2(-b5[(j+1)%5], b5[(j+2)%5]))
                    if (rcb if j==0 else 0): v = -v
                    A1[j][yy][zz] = v
    B1 = bL(A1)
    for yy in range(5):
        for zz in range(64):
            dy = sum(((A2_4042[5*yy+l]>>zz)&1)<<l for l in range(5))
            if dy == 0: continue
            dx = sum(((db1[5*yy+l]>>zz)&1)<<l for l in range(5))
            b5 = [B1[l][yy][zz] for l in range(5)]
            for fm, fr in fiber_affine_eqs(dx, dy):
                cnf.eq_c(cnf.xor_l([b5[l] for l in range(5) if (fm>>l)&1]), fr)
    fn2 = f"/tmp/w101f_r01_{seed}.cnf"
    with open(fn2, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    r2 = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tlim_r01}", fn2], capture_output=True, text=True)
    st = {10:"SAT", 20:"UNSAT"}.get(r2.returncode, "TO")
    if st == "SAT":
        vals2 = {int(t) for ln in r2.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        M1 = [0]*25
        for i in range(17):
            xx, yy = i%5, i//5
            for zz in range(64):
                l = S2[xx][yy][zz]
                if l == cnf.T or (l > 0 and l in vals2): M1[i] |= (1<<zz)
        a2A = k_round(k_round(M1, RC[0]), RC[1])
        a2B = k_round(k_round([M1[i]^dm_fl[i] for i in range(25)], RC[0]), RC[1])
        assert [a2A[i]^a2B[i] for i in range(25)] == A2_4042
        return (seed, "SAT", time.time()-t0, (M1, dm_fl, da1_fl))
    return (seed, st, time.time()-t0, None)

if __name__ == "__main__":
    print(f"=== WAVE 101F: 1-BLOCK REAL 135-BYTE FIPS 202 SHA3-256 ΔA_3=(4,0)+(4,2) (eq1={eq1}) NONLINEAR-χ_0 SAT ===", flush=True)
    # Also test 2-bit hw==0 allowed (no hw==0 forbid -> even more free bits!) or mh2 in {220, 190, 160}!
    for mh2 in [220, 190, 160]:
        fn, dm_l, da1_v = build_hw12_cnf_rl(17, A2_4042, mh2, f"s3_1b_mh{mh2}")
        hist = {}; win = None
        with ProcessPoolExecutor(max_workers=32) as ex:
            futs = [ex.submit(test_sha3_1blk_seed, (fn, dm_l, da1_v, 101900 + mh2*100 + s*13, 12, 8)) for s in range(32)]
            for fut in as_completed(futs):
                seed, st, dt, pl = fut.result()
                hist[st] = hist.get(st, 0) + 1
                if st == "SAT" and win is None:
                    win = (seed, dt, pl)
                    print(f"  *** BOOOOOOM!! [1-BLK FIPS 202 SHA3-256 mh2={mh2}] CONCRETE R0+R1 WITNESS FOUND in {dt:.2f}s (seed={seed})!! ***", flush=True)
                    for f in futs: f.cancel()
                    break
        print(f"  [mh2={mh2}] hist={hist}", flush=True)
        if win:
            seed, dt, (M1, dm_fl, da1_fl) = win
            json.dump({"seed": seed, "mh2": mh2, "M1": [hex(v) for v in M1], "DM": [hex(v) for v in dm_fl],
                       "DA1": [hex(v) for v in da1_fl]}, open("/home/devon/overnight_bt/wave101f_SHA3_256_1BLK_R0R1_WITNESS.json", "w"), indent=2)
            break
