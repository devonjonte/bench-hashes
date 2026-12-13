#!/usr/bin/env python3
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave6c_keccak_chi_ddt_scaling as D
import wave7c_keccak_lat_and_r4_diff as L

if __name__ == "__main__":
    print("=== WAVE 8C: EXACT `R = 4` `DDT` vs `LAT` DUALITY ON `Keccak-f[25]` (w=1) & `Keccak-f[50]` (w=2) ===", flush=True)
    ddt_jobs = [(1, 4, c, 20) for c in (19, 20, 21, 22)] + [(2, 4, 28, 25)]
    lat_jobs = [(1, 4, c, 20) for c in (20, 21, 22, 23, 24)] + [(2, 4, c, 25) for c in (24, 26, 28, 30)]
    with ProcessPoolExecutor(max_workers=14) as ex:
        f1 = [ex.submit(D.solve_keccak_diff, j) for j in ddt_jobs]
        f2 = [ex.submit(L.solve_keccak_lat, j) for j in lat_jobs]
        for f in f1: print("  DDT " + f.result().strip(), flush=True)
        for f in f2: print("  " + f.result().strip(), flush=True)
