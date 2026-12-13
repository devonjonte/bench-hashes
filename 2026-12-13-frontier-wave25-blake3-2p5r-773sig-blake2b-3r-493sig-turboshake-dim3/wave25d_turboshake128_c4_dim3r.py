#!/usr/bin/env python3
"""
WAVE 25D — `SHA-3` / `TurboSHAKE128` / `SHAKE128` (`c = 4` CAPACITY LANES!):
Adapting Wave 4B's proven `wave4b_sha3_dim3_shift_and_pad.py` directly to `c = 4` (`TurboSHAKE128` / `SHAKE128`)
to test whether halving capacity from `c = 8` (`SHA3-256`, `dim_3r = 2` max, `3 UNSAT`) to `c = 4` unlocks `dim_3r >= 3`!
"""
import subprocess
src = open("/home/devon/overnight_bt/wave4b_sha3_dim3_shift_and_pad.py").read()
print("=== WAVE 25D: INSPECTING wave4b_sha3_dim3_shift_and_pad.py ===")
for i, ln in enumerate(src.splitlines()[:90], 1): print(f"{i:3d}: {ln}")
