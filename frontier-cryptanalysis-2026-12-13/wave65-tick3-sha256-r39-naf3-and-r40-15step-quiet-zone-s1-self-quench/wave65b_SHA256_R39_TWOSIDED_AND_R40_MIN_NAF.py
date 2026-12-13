#!/usr/bin/env python3
"""
WAVE 65B (TICK 3 — SHA256-r39 & SHA256-r40 SIGNED-MODULAR DEEP ASSAULT!):
1. Find the EXACT minimum NAF_tail of SHA256-r40 (q=14) across s = 14, 15, 16, 17, 18
   (comparing side-by-side against SHA256-r39's NAF_tail = 4!!)!
2. Find the sparsest TWO-SIDED concrete (W, W') message schedule for SHA256-r39 (minimizing BOTH
   NAF_head on [s-6..s-1] AND NAF_tail on [s+13..38] simultaneously — directly hunting for a
   lower-cost SHA256-r39 collision schedule than Mendel/Goldzweig's 2^85.33!!)!
3. Check SHA256-r39 with a 9-step LOCAL COLLISION starting right after the quiet zone
   (forcing δW[s+13] = ±2^k AND δW[s+14..s+17] compatible with Ch/Σ_1 cancellation)!
"""
from concurrent.futures import ProcessPoolExecutor
from wave65a_SHA256_R39_R40_SIGNED_MODULAR_OFFENSE import solve_job

if __name__ == "__main__":
    jobs = [
        # 1. Exact min NAF_tail of SHA256-r40 (q=14) at s=15,16,17,18:
        ("r40_s15_t16", 40, 15, 14, 16, None, 40),
        ("r40_s15_t20", 40, 15, 14, 20, None, 40),
        ("r40_s16_t10", 40, 16, 14, 10, None, 40),
        ("r40_s16_t14", 40, 16, 14, 14, None, 40),
        ("r40_s16_t18", 40, 16, 14, 18, None, 40),
        ("r40_s17_t8",  40, 17, 14,  8, None, 40),
        ("r40_s17_t12", 40, 17, 14, 12, None, 40),
        ("r40_s17_t16", 40, 17, 14, 16, None, 40),
        ("r40_s18_t6",  40, 18, 14,  6, None, 40),
        ("r40_s18_t10", 40, 18, 14, 10, None, 40),
        # 2. Exact min NAF_tail of SHA256-r39 (q=13) at s=16 (test t<=3 -> UNSAT?!) + TWO-SIDED r39!
        ("r39_s16_t3",  39, 16, 13,  3, None, 30),
        ("r39_s12_2s_10_14", 39, 12, 13, 10, 14, 45),
        ("r39_s12_2s_12_10", 39, 12, 13, 12, 10, 45),
        ("r39_s13_2s_8_12",  39, 13, 13,  8, 12, 45),
        ("r39_s14_2s_8_10",  39, 14, 13,  8, 10, 45),
        ("r39_s15_2s_6_10",  39, 15, 13,  6, 10, 45),
    ]
    print("=== WAVE 65B (TICK 3): SHA256-r40 EXACT MIN NAF_tail & SHA256-r39 TWO-SIDED HUNT ===", flush=True)
    with ProcessPoolExecutor(max_workers=16) as ex:
        for name, nr, s, ql, tc, st, dt, info in ex.map(solve_job, jobs):
            print(f"  [{name:16s}] r{nr} s={s:2d} q={ql} t<={tc:2d}: {st:7s} ({dt:5.2f}s)", flush=True)
            if info:
                tw, hw, tlist, hlist, _, _ = info
                print(f"    *** CONCRETE PAIR!! NAF_tail={tw:2d} ({len(tlist)} nz) | NAF_head_tot={hw:3d} ***", flush=True)
                print(f"        tail={tlist}", flush=True)
                print(f"        head[-6:]={hlist}", flush=True)
