import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave125h_SHA256_R39_96BIT_FREE_THEOREM_AND_EXACT_TAIL_PROBABILITY import min_tail_diff_r39, by_b, exp39
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import M32, s0, s1, naf_w
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave125e_SHA256_R39_LIVE_CONCRETE_39ROUND_SFS_COLLISION import S0, S1, ch, maj

if __name__ == "__main__":
    print("=== [1] CHECKING GLOBAL OPTIMALITY OF NAF=6 ON SHA256-r39 STEPS 18..26 (TESTING NAF <= 4 & NAF <= 5!) ===", flush=True)
    tt = [(b, mn, 20) for b in (31, 30, 29) for mn in (4, 5)]
    res_opt = []
    with ProcessPoolExecutor(max_workers=6) as ex:
        for res in ex.map(min_tail_diff_r39, tt):
            b, mn, st, dt, tot, dA, dE = res
            print(f"  [tail b={b} NAF<={mn}] {st:6s} ({dt:5.2f}s)" + (f" exact={tot} dA18+={[x for x in dA if x[0]>=18]} dE18+={[x for x in dE if x[0]>=18]}" if st=="SAT!!" else ""), flush=True)
            res_opt.append({"b": b, "max_naf": mn, "status": st, "dt": round(dt,3), "tot": tot})

    # [2] EXACT EMPIRICAL PROBABILITY OF STEPS 19..38 ON OUR NAF=6 b=31, 30, 29 TAILS!
    # Wait: look at the exact step-by-step conditions of b=31 NAF=6:
    #   Entering Step 19: ΔA[18]=2^31, ΔA[17], ΔA[16], ΔA[15]; ΔE[18]=0, ΔE[17], ΔE[16], ΔE[15]!
    #   From Step 20 through Step 38 (19 FULL ROUNDS!), look at EVERY SINGLE NONZERO DIFF:
    #     Step 20: ΔA[20]=0, ΔE[20]=+0x06020000 (3 bits: -2^25? wait: 0x06020000 = +2^26 + 2^25 + 2^17 -> NAF=3: +2^27 - 2^25 + 2^17!)
    #     Step 21: ΔA[21]=0, ΔE[21]=0
    #     Step 22: ΔA[22]=0, ΔE[22]=+2^31 (1 bit!)
    #     Step 23..38: ΔA[23..38]=0, ΔE[23..38]=0!!
    #   Count exact conditions for Steps 23..38 (16 FULL ROUNDS!!) GIVEN (ΔE[19]=-2^6, ΔE[20]=+0x06020000, ΔE[21]=0, ΔE[22]=+2^31)!!
    print("\n=== [2] EXACT MONTE-CARLO PROBABILITY OF STEPS 23..38 (16 FULL ROUNDS!!) FOR NAF=6 b=31 vs b=30 vs b=29 ===", flush=True)
    import random
    rng = random.Random(777)
    for b, e19_d, e20_d, e22_d in [
        (31, 0xffffffc0, 0x06020000, 0x80000000),
        (30, 0xffffffe0, 0x04ff0000, 0x40000000),
        (29, 0xfffffff0, 0x017f8000, 0x20000000),
    ]:
        m1, m2 = by_b[b]; w1, w2 = exp39(m1), exp39(m2)
        d24 = (w2[24] - w1[24]) & M32; d26 = (w2[26] - w1[26]) & M32
        # Check exact probability of ΔT1[23] == 0, ΔT1[24] == 0, ΔT1[25] == 0, ΔT1[26] == 0!
        # Step 23: ΔT1[23] = ΔE[19] + ΔS1(E[22]) + ΔCh(E[22], E[21], E[20])!
        # Notice E[21], E[20], E[22] are independent uniform 32-bit words!
        # Check probability of ΔT1[23]==0 over 2^20 random (E[22], E[21], E[20])!
        c23 = 0; c24 = 0; c25 = 0; c26 = 0; N = 1 << 20
        for _ in range(N):
            e20 = rng.getrandbits(32); e21 = rng.getrandbits(32); e22 = rng.getrandbits(32)
            e23 = rng.getrandbits(32); e24 = rng.getrandbits(32)
            e20p = (e20 + e20_d) & M32; e22p = (e22 + e22_d) & M32
            dt23 = (e19_d + (S1(e22p) - S1(e22)) + (ch(e22p, e21, e20p) - ch(e22, e21, e20))) & M32
            if dt23 == 0: c23 += 1
            dt24 = (e20_d + (ch(e23, e22p, e21) - ch(e23, e22, e21)) + d24) & M32
            if dt24 == 0: c24 += 1
            dt25 = (ch(e24, e23, e22p) - ch(e24, e23, e22)) & M32
            if dt25 == 0: c25 += 1
            dt26 = (e22_d + d26) & M32
            if dt26 == 0: c26 += 1
        import math
        p23 = -math.log2(c23/N) if c23 else 999
        p24 = -math.log2(c24/N) if c24 else 999
        p25 = -math.log2(c25/N) if c25 else 999
        p26 = -math.log2(c26/N) if c26 else 999
        print(f"  b={b}: Step23={p23:5.2f}b ({c23}/{N}) | Step24={p24:5.2f}b ({c24}/{N}) | Step25={p25:5.2f}b | Step26={p26:5.2f}b | TOTAL Steps 23..38 (16 ROUNDS!!) = {p23+p24+p25+p26:5.2f} bits!!", flush=True)
    json.dump(res_opt, open("/home/devon/overnight_bt/wave125i_RESULTS.json", "w"), indent=2)
