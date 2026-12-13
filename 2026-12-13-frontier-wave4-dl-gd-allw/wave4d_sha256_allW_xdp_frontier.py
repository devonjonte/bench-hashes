#!/usr/bin/env python3
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave3d_sha256_xdp_weighted_frontier as W

if __name__ == "__main__":
    print("=== WAVE 4D: UNCONSTRAINED `W[0..15]` (`first_nz=0`) SIGNED-MODULAR `xdp^+` FRONTIER ON SHA-256-r38/r39/r40 ===", flush=True)
    jobs = [
        ("r38_12z allW (W0..25)", 0, 25, 37, 5, 10, 20),
        ("r38_12z allW (W0..25)", 0, 25, 37, 5, 16, 20),
        ("r39_13z allW (W0..25)", 0, 25, 38, 5, 12, 20),
        ("r39_13z allW (W0..25)", 0, 25, 38, 5, 20, 20),
        ("r39_12z allW (W0..26)", 0, 26, 38, 5, 12, 20),
        ("r39_12z allW (W0..26)", 0, 26, 38, 5, 20, 20),
        ("r40_13z allW (W0..26)", 0, 26, 39, 5, 12, 20),
        ("r40_13z allW (W0..26)", 0, 26, 39, 5, 20, 20),
        ("r40_12z allW (W0..27)", 0, 27, 39, 5, 12, 20),
        ("r40_12z allW (W0..27)", 0, 27, 39, 5, 20, 20),
    ]
    with ProcessPoolExecutor(max_workers=10) as ex:
        for r in ex.map(W.solve_job, jobs): print(r, flush=True)
