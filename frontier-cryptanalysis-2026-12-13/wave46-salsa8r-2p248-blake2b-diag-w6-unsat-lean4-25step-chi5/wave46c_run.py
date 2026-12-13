#!/usr/bin/env python3
import time, sys
sys.path.insert(0, "/home/devon/overnight_bt")
from wave36cd_standalone import solve_blake_wff

print("=== WAVE 46C: EXACT 0.5r Diag FEED-FORWARD-INVARIANT W_ff CLOSURE (BLAKE2b vs BLAKE3) ===", flush=True)
for name, w, rots in [("BLAKE3 (32-bit)", 32, (16,12,8,7)), ("BLAKE2b (64-bit)", 64, (32,24,16,63))]:
    for cap in [5, 6, 7]:
        t0 = time.time()
        res = solve_blake_wff(w, rots, ["diag"], cap, timeout_s=30)
        print(f"  {name:16s} 0.5r Diag W_ff<={cap}: {res} ({time.time()-t0:.2f}s)", flush=True)
