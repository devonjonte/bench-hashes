#!/usr/bin/env python3
"""
Wave 77B (TICK 9):
  1. Find exact minimum W(R1) for 2.0r REAL FIXED-IV official BLAKE3 folded 256-bit collision (free_r0=True!)
     AND exact minimum W(R0_Diag+R1_Col) for 1.5r REAL FIXED-IV official BLAKE3 full 256-bit collision!
  2. Find exact minimum W(R1+R2_Col) for 2.5r FREE-START official BLAKE3 full 256-bit folded collision!
  3. Notice: for ANY low-W trail found, immediately test CONCRETE-PAIR (M, M') SAT / C++ sweep to produce
     a LIVE, BIT-EXACT REAL FIXED-IV FULL 256/256-BIT OFFICIAL BLAKE3 COLLISION!!
"""
import os, subprocess, sys, tempfile, time
sys.path.insert(0, "/home/devon/overnight_bt")
# Import helpers cleanly without running wave77a top-level!
src = open("/home/devon/overnight_bt/wave77a_BLAKE3_2R_2P5R_3R_NONMSB_FOLDED_HUNT.py").read()
exec(src.split('print("=== 77A-1')[0], globals())

print("=== BLAKE3 HALF-ROUND MESSAGE SCHEDULE SCHED[0..5] ===")
for hr in range(6):
    print(f"  hr={hr} (R{hr//2}_{'Col' if hr%2==0 else 'Diag'}): {SCHED[hr]}")

print("\n=== 1. 1.5r (3hr) REAL FIXED-IV OFFICIAL BLAKE3 FOLDED 256-BIT COLLISION (W(R0_Col)=0 via m[8..15]!) ===", flush=True)
# With active_m = m[8..15], R0_Col has ZERO diff -> ONLY R0_Diag + R1_Col (2 half-rounds!) are active!
for mw in [0, 2, 4, 6, 8, 12, 16]:
    r = search_blake3_trail(f"REAL-IV 1.5r m[8..15] W<={mw}", 3, mw, fixed_iv=True, active_m=set(range(8,16)), tlim=15)
    if r is not None: break

print("\n=== 2. 2.0r (4hr) REAL FIXED-IV OFFICIAL BLAKE3 FOLDED 256-BIT (free_r0=True -> W(R1) ONLY!!) ===", flush=True)
for mw in [0, 4, 8, 12, 16, 20, 24, 32]:
    r = search_blake3_trail(f"REAL-IV 2.0r free_r0 W(R1)<={mw}", 4, mw, fixed_iv=True, free_r0=True, tlim=20)
    if r is not None: break

print("\n=== 3. 2.0r (4hr) REAL FIXED-IV OFFICIAL BLAKE3 FOLDED 256-BIT (free_r0 + m[8..15]!) ===", flush=True)
for mw in [0, 4, 8, 12, 16, 20, 24, 32]:
    r = search_blake3_trail(f"REAL-IV 2.0r free_r0 m[8..15] W(R1)<={mw}", 4, mw, fixed_iv=True, free_r0=True, active_m=set(range(8,16)), tlim=20)
    if r is not None: break

print("\n=== 4. 2.5r (5hr) FREE-START (ALL 16 st free) OFFICIAL BLAKE3 FOLDED 256-BIT (W(R1+R2Col)!) ===", flush=True)
for mw in [0, 4, 8, 12, 16, 20, 24]:
    r = search_blake3_trail(f"FREE-16 2.5r free_r0 W(R1+R2C)<={mw}", 5, mw, fixed_iv=False, free_iv=False, free_r0=True, tlim=20)
    if r is not None: break
