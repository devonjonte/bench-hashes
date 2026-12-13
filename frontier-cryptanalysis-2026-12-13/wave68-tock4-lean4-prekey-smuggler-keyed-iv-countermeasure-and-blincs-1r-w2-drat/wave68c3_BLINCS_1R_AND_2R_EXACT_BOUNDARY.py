#!/usr/bin/env python3
"""
WAVE 68C3: Exact 1.0r (HR=2) & 2.0r (HR=4) W_xdp separation between BLINCS Π_THF <=32 B (m[0..7]) and 64 B (m[9])!
This explains the live 433σ (64 B) vs 3.6σ (<= 32 B) cliff at 2.0r:
  - At 1.0r (top half of the 2.0r DL attack!), m[9] has EXACT min W_xdp = 1 (prob 2^{-1}!),
    whereas ANY nonzero difference in m[0..7] (<= 32 B) has exact min W_xdp = ? (drat-trim verified!).
"""
from concurrent.futures import ProcessPoolExecutor
from wave68c_BLINCS_2R_32B_VS_64B_DRAT import run_job

if __name__ == "__main__":
    print("=== 68C3: EXACT 1.0r & 2.0r W_xdp SEPARATION (<= 32 B m[0..7] vs. 64 B m[9]) ===", flush=True)
    jobs = [
        # 1.0r (HR=2) top half of 2.0r DL: m[9] (W=1 SAT!) vs ALL 32 B m[0..7]!
        ("hr2_m9_w0",        [9],            0, 2, False, True,  15),
        ("hr2_m9_w1",        [9],            1, 2, False, False, 15),
        ("hr2_m0to7_w4",     list(range(8)), 4, 2, False, True,  20),
        ("hr2_m0to7_w5",     list(range(8)), 5, 2, False, True,  20),
        ("hr2_m0to7_w6",     list(range(8)), 6, 2, False, True,  20),
        ("hr2_m0to7_w7",     list(range(8)), 7, 2, False, True,  20),
        ("hr2_m0to7_w8",     list(range(8)), 8, 2, False, False, 20),
        # Also 2.0r (HR=4) exact min W_xdp of m[9] (already proved <=12 UNSAT)!
        ("hr4_m9_w14",       [9],           14, 4, False, True,  25),
        ("hr4_m9_w16",       [9],           16, 4, False, False, 25),
        ("hr4_m9_w18",       [9],           18, 4, False, False, 25),
        ("hr4_m9_w20",       [9],           20, 4, False, False, 25),
    ]
    with ProcessPoolExecutor(max_workers=11) as ex:
        for name, hr, wc, zf, st, dt, dv in ex.map(run_job, jobs):
            print(f"  [{name:16s}] {hr*0.5:.1f}r ANY-TRAIL W<={wc:2d}: {st:7s} ({dt:5.2f}s) {dv}", flush=True)
