#!/usr/bin/env python3
"""
WAVE 68C2 (CAUSAL SAT + EXACT min W_xdp OF BLINCS Π_THF: 1.0r m[9] vs 2.0r m[9] vs 2.0r m[0..7] vs 2.5r m[9]!)
"""
from concurrent.futures import ProcessPoolExecutor
from wave68c_BLINCS_2R_32B_VS_64B_DRAT import run_job

if __name__ == "__main__":
    print("=== 68C2: CAUSAL SAT & EXACT min W_xdp SEPARATION ON BLINCS Π_THF ===", flush=True)
    jobs = [
        # 1. Causal SAT on 1.0r m[9] (should be exact min W = 1!)
        ("causal_hr2_m9_w1",    [9],           1, 2, False, False, 15),
        # 2. Exact min W_xdp of 2.0r m[9] (64 B — violates W2!)
        ("hr4_any_m9_w3",       [9],           3, 4, False, True,  20),
        ("hr4_any_m9_w4",       [9],           4, 4, False, True,  20),
        ("hr4_any_m9_w5",       [9],           5, 4, False, True,  20),
        ("hr4_any_m9_w6",       [9],           6, 4, False, False, 20),
        ("hr4_any_m9_w8",       [9],           8, 4, False, False, 20),
        ("hr4_any_m9_w12",      [9],          12, 4, False, False, 20),
        # 3. Exact min W_xdp of 2.0r m[0..7] (all 32 B — satisfies W2! Already proved <=14 drat-trim & <=18 UNSAT!)
        ("hr4_any_m0to7_w20",   list(range(8)), 20, 4, False, False, 45),
        ("hr4_any_m0to7_w24",   list(range(8)), 24, 4, False, False, 45),
        # 4. Exact min W_xdp of 2.5r m[9] (already proved <=12 drat-trim & <=18 UNSAT!)
        ("hr5_any_m9_w24",      [9],          24, 5, False, True,  45),
        ("hr5_any_m9_w30",      [9],          30, 5, False, False, 45),
        ("hr5_any_m9_w40",      [9],          40, 5, False, False, 45),
    ]
    with ProcessPoolExecutor(max_workers=12) as ex:
        for name, hr, wc, zf, st, dt, dv in ex.map(run_job, jobs):
            print(f"  [{name:20s}] {hr*0.5:.1f}r ANY-TRAIL W<={wc:2d}: {st:7s} ({dt:5.2f}s) {dv}", flush=True)
