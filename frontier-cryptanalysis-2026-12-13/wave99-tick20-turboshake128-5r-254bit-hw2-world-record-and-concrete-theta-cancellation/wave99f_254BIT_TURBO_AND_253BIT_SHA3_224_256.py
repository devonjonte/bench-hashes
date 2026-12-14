import time, json, subprocess, math
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    best_dB2, build_cnf, check_seed, run_sweep_and_save, apply_L, apply_L_inv,
    RC, RHO, M64, k_round, DDT, EQS, MIN_COST, fiber_affine_eqs, fiber_chi5_affine, axor, CNF
)
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import fiber_chi5_hw1, uxor
from wave81a10_FIND_FES_READY_SYM_A3 import iterative_q_elim

# PART 1: PURE GF(2) FIPS 202 SHA3-224 (143 B, rl=18, pad=0x86, 1144 free bits!) on ΔA_3=(4,0)+(4,2) (eq1=157)!
# Wait: 960 + 157 = 1117 < 1144 -> +27 PURE LINEAR SPARE BITS!
if __name__ == "__main__":
    print("=== PART 1: PURE GF(2) 5-ROUND FIPS 202 SHA3-224 (143 B) 253/256 (hw=3!!) HUNT ===", flush=True)
    eq1, c2, dxs, B2, A2_4042, nz = best_dB2(4, 0, 2)
    fn224, dm224, da1_224 = build_cnf(18, A2_4042, 0, "s3_224_4042")
    win224 = None; min_inc = 999; sat_c = 0
    with ProcessPoolExecutor(max_workers=32) as ex:
        futs = [ex.submit(check_seed, (fn224, 18, 0x86, dm224, da1_224, A2_4042, 99800 + s*19, 10)) for s in range(32)]
        for fut in as_completed(futs):
            seed, inc, dim, payload = fut.result()
            if inc >= 0: sat_c += 1
            if inc >= 0 and inc < min_inc: min_inc = inc
            if inc == 0 and win224 is None:
                win224 = (seed, dim, payload)
                print(f"  *** [SHA3-224] CONSISTENT PURE GF(2) HIT!! seed={seed}, dim={dim} (2^{dim} PAIRS!!) ***", flush=True)
                for f in futs: f.cancel()
                break
    print(f"  [SHA3-224] sat={sat_c}/32, min_incons={min_inc}", flush=True)
    if win224:
        seed, dim, (dm_fl, x0, bas) = win224
        run_sweep_and_save("sha3-224", 18, 0x86, "sha3_224_4042_253", [4,0,2], A2_4042, dm_fl, x0, bas, dim)

    # PART 2: TurboSHAKE128 254 / 256 (hw = 2!!, 2^{-241.0}!!) via ΔA_3 = (3,1)+(3,4) (eq1=302)
    # Try ALL 81 ΔB_2 preimages to see if ANY preimage with eq1<=330 has lower GF(2) dependency count -> incons == 0!!
    print("\n=== PART 2: TurboSHAKE128 254/256 (hw = 2!!) — TESTING TOP 8 ΔB_2 PREIMAGES OF ΔA_3=(3,1)+(3,4) ===", flush=True)
    dy = 1 << 3
    cands = []
    for dx1 in range(1, 32):
        if DDT[dx1][dy] == 0: continue
        for dx2 in range(1, 32):
            if DDT[dx2][dy] == 0: continue
            B2 = [0]*25
            for l in range(5):
                if (dx1>>l)&1: B2[5*1+l] |= 1
                if (dx2>>l)&1: B2[5*4+l] |= 1
            A2 = apply_L_inv(B2)
            eq1 = 0; nz = 0
            for yy in range(5):
                m = A2[5*yy]|A2[5*yy+1]|A2[5*yy+2]|A2[5*yy+3]|A2[5*yy+4]
                while m:
                    zz = (m&-m).bit_length()-1; m &= m-1; nz += 1
                    dyy = sum(((A2[5*yy+l]>>zz)&1)<<l for l in range(5))
                    eq1 += MIN_COST[dyy]
            cands.append((eq1, nz, (dx1, dx2), A2))
    cands.sort()
    for i, (eq1, nz, dxs, _) in enumerate(cands[:8]):
        print(f"  (3,1)+(3,4) preimage #{i}: eq1={eq1}, nz={nz}, dxs={dxs}", flush=True)

    # Also check ALL 5 2-bit ker(θ) ΔA_3 states that hit hw5 == 2 (254/256!!):
    # (3,1)+(3,4) [eq1=302], (4,0)+(4,3) [eq1=356], (1,0)+(1,3) [eq1=365]
    # Run 128 parallel seeds across top 4 preimages of (3,1)+(3,4)!
    tasks = []
    for idx, (eq1, nz, dxs, A2) in enumerate(cands[:4]):
        fn, dml, da1v = build_cnf(21, A2, 0, f"ts254_p{idx}")
        for s in range(64):
            tasks.append((idx, fn, dml, da1v, A2, 99900 + idx*1000 + s*13))
    win254 = None; best_inc = 999; sat254 = 0
    with ProcessPoolExecutor(max_workers=64) as ex:
        futs = {ex.submit(check_seed, (fn, 21, 0x9F, dml, da1v, A2, sd, 10)): (idx, A2)
                for idx, fn, dml, da1v, A2, sd in tasks}
        for fut in as_completed(futs):
            idx, A2 = futs[fut]
            seed, inc, dim, payload = fut.result()
            if inc >= 0: sat254 += 1
            if inc >= 0 and inc < best_inc:
                best_inc = inc
                print(f"  [254-hunt] new min_incons={best_inc} (p#{idx}, seed={seed}, dim={dim})", flush=True)
            if inc == 0 and win254 is None:
                win254 = (idx, seed, dim, A2, payload)
                print(f"  *** JACKPOT!! [TurboSHAKE128 254/256] PURE GF(2) incons=0 HIT!! p#{idx}, seed={seed}, dim={dim} (2^{dim} PAIRS!!) ***", flush=True)
                for f in futs: f.cancel()
                break
    print(f"  [254-hunt] sat={sat254}/{len(tasks)}, min_incons={best_inc}", flush=True)
    if win254:
        idx, seed, dim, A2, (dm_fl, x0, bas) = win254
        run_sweep_and_save("turboshake128", 21, 0x9F, "turboshake128_3134_254", [3,1,4], A2, dm_fl, x0, bas, dim)
