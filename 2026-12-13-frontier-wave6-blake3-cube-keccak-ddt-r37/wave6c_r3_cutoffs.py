#!/usr/bin/env python3
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave6c_keccak_chi_ddt_scaling as K

if __name__ == "__main__":
    print("=== WAVE 6C-2: EXACT `R = 3` `chi`-DDT MINIMUM DIFFERENTIAL WEIGHT CUTOFFS ON `Keccak-f[50/100/200/400]` ===", flush=True)
    jobs = [
        (2, 3, 15, 15), (2, 3, 16, 15), (2, 3, 17, 15),
        (4, 3, 17, 20), (4, 3, 18, 20), (4, 3, 19, 20),
        (8, 3, 17, 25), (8, 3, 18, 25), (8, 3, 19, 25),
        (16, 3, 19, 30), (16, 3, 20, 30), (16, 3, 24, 30),
    ]
    with ProcessPoolExecutor(max_workers=12) as ex:
        for r in ex.map(K.solve_keccak_diff, jobs): print(r, flush=True)
