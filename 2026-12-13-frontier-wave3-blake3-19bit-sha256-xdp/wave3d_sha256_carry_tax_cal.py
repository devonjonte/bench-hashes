#!/usr/bin/env python3
"""
WAVE 3D-3 — APPLES-TO-APPLES EXACT `ms_xdpW` CARRY-TAX COMPARISON ON `SHA-256-r38`, `r39`, & `r40`!!
Pins down exact minimum `ms_xdpW` (total Lipmaa-Moriai carry cost across W[17..end]) for:
  - `r38_cal 12z` (`W7..25`, hw <= 8),
  - `r39_13z` (`W6..25`, hw <= 10),
  - `r39_12z_sh+1` (`W7..26`, hw <= 10),
  - `r40_12z` (`W8..27`, hw <= 22 & 26, no xdpW cap)!
"""
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave3d_sha256_xdp_weighted_frontier as W

if __name__ == "__main__":
    print("=== WAVE 3D-3: APPLES-TO-APPLES MODULAR CARRY-TAX (`ms_xdpW`) ON r38 vs r39 vs r40 ===", flush=True)
    jobs = [
        ("r38_cal 12z W7..25",  7, 25, 37, 8, 24, 20),
        ("r38_cal 12z W7..25",  7, 25, 37, 8, 28, 20),
        ("r38_cal 12z W7..25",  7, 25, 37, 8, 32, 20),
        ("r38_cal 12z W7..25",  7, 25, 37, 8, 36, 20),
        ("r39_13z W6..25",      6, 25, 38, 10, 42, 20),
        ("r39_13z W6..25",      6, 25, 38, 10, 48, 20),
        ("r39_12z_sh+1 W7..26", 7, 26, 38, 10, 42, 20),
        ("r39_12z_sh+1 W7..26", 7, 26, 38, 10, 48, 20),
        ("r40_12z W8..27",      8, 27, 39, 22, None, 20),
        ("r40_12z W8..27",      8, 27, 39, 26, None, 20),
        ("r40_13z W7..26",      7, 26, 39, 20, None, 20),
    ]
    with ProcessPoolExecutor(max_workers=11) as ex:
        for r in ex.map(W.solve_job, jobs): print(r, flush=True)
