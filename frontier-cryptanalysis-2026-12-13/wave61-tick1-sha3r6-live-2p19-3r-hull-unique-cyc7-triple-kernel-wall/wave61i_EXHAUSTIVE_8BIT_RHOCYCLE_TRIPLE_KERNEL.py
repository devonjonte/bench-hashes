#!/usr/bin/env python3
"""
WAVE 61I (TICK #1): Exhaustive 0.5-second algebraic enumeration of ALL 8-bit RHO-cycles
(4-column-pair cycles in Keccak-f[1600] where BOTH ΔA_4 AND ΔB_5=rho(pi(ΔA_4)) are in ker(theta)!)
-> Filter to zero-diagonal / L4-only (W_5 == 0 or 2*d4!)
-> Run exact MITM chi_3^{-1} check for TRIPLE-IN-KERNEL reachability from ΔA_3 in ker(theta)!!
"""
import math, time
from wave61_keccak_lib import RHO, DDT5, W_FULL, W_DIG0

t0 = time.time()
# Build inverse rho-pi map
INV_RP = {}
for x in range(5):
    for y in range(5):
        x2 = y; y2 = (2*x + 3*y) % 5; r = RHO[x][y]
        for z in range(64): INV_RP[(x2, y2, (z + r) % 64)] = (x, y, z)

# Enumerate ALL 4-cycles (x0,Y0,x1,Y1,x2,Y2,x3,Y3) with consecutive x's distinct & consecutive Y's distinct,
# yielding 8 distinct bits in ΔA_4 (so EVERY column has even parity in A4 AND B5)!
cycles8 = []
seen = set()
# Fix x0 = min(x0,x1,x2,x3) up to cyclic rotation to cut 4x redundancy!
for x0 in range(5):
  for x1 in range(5):
    if x1 == x0: continue
    for x2 in range(5):
      if x2 == x1: continue
      for x3 in range(5):
        if x3 == x2 or x3 == x0: continue
        # Precompute allowed (Y0,Y1,Y2,Y3) with Y_{i-1} != Y_i
        for Y0 in range(5):
          d0 = (RHO[x0][Y0] - RHO[x1][Y0]) & 63
          for Y1 in range(5):
            if Y1 == Y0: continue
            d1 = (d0 + RHO[x1][Y1] - RHO[x2][Y1]) & 63
            for Y2 in range(5):
              if Y2 == Y1: continue
              d2 = (d1 + RHO[x2][Y2] - RHO[x3][Y2]) & 63
              for Y3 in range(5):
                if Y3 == Y2 or Y3 == Y0: continue
                if ((d2 + RHO[x3][Y3] - RHO[x0][Y3]) & 63) != 0: continue
                z0 = 0
                z1 = (z0 + RHO[x0][Y0] - RHO[x1][Y0]) & 63
                z2 = (z1 + RHO[x1][Y1] - RHO[x2][Y1]) & 63
                z3 = (z2 + RHO[x2][Y2] - RHO[x3][Y2]) & 63
                pts = [(x0,Y3,z0),(x0,Y0,z0),(x1,Y0,z1),(x1,Y1,z1),(x2,Y1,z2),(x2,Y2,z2),(x3,Y2,z3),(x3,Y3,z3)]
                # Must be 8 distinct bits (if duplicates cancel mod 2, hw < 8, already covered by 4b/6b!)
                if len(set(pts)) != 8: continue
                canon = min(tuple(sorted((x, y, (z - s) & 63) for x, y, z in pts)) for _, _, s in pts)
                if canon in seen: continue
                seen.add(canon)
                b5 = tuple(sorted((y, (2*x + 3*y) % 5, (z + RHO[x][y]) & 63) for x, y, z in canon))
                d03 = sum(1 for x, y, z in b5 if x == y and x < 4)
                d4  = sum(1 for x, y, z in b5 if x == y and x == 4)
                cycles8.append((canon, b5, d03, d4))

z0_c8 = [c for c in cycles8 if c[2] == 0 and c[3] == 0]
l4_c8 = [c for c in cycles8 if c[2] == 0 and c[3] > 0]
print(f"=== STEP 1: EXHAUSTIVE 8-BIT SINGLE-CYCLE RHO-CYCLE CENSUS ({time.time()-t0:.2f}s) ===", flush=True)
print(f"  Total distinct 8-bit 4-cycles:   {len(cycles8)}", flush=True)
print(f"  Zero-diagonal (W_5 == 0!!):      {len(z0_c8)}", flush=True)
print(f"  L4-only diagonal (W_5 = 2*d4):   {len(l4_c8)}", flush=True)

# Step 2: Check EVERY SINGLE zero-diagonal & L4-only 8-bit RHO-cycle for TRIPLE-IN-KERNEL reachability from ΔA_3 ∈ ker(θ)!!
def check_tk(A4_bits):
    active_rows = {}
    for x, y, z in A4_bits:
        active_rows[(y, z)] = active_rows.get((y, z), 0) | (1 << x)
    row_masks = []
    for (y, z), dy in sorted(active_rows.items()):
        mopts = []
        for dx in range(1, 32):
            if DDT5[dx][dy] == 0: continue
            par = set()
            for x in range(5):
                if (dx >> x) & 1:
                    xa, ya, za = INV_RP[(x, y, z)]
                    k = (xa, za)
                    if k in par: par.remove(k)
                    else: par.add(k)
            mopts.append((dx, W_FULL[dx], frozenset(par)))
        row_masks.append(mopts)
    n = len(row_masks); mid = n // 2
    left = {}
    def dfs_l(i, w, par, ch):
        if i == mid:
            if par not in left or w < left[par][0]: left[par] = (w, ch)
            return
        for dx, wi, pi in row_masks[i]: dfs_l(i+1, w+wi, par ^ pi, ch + (dx,))
    dfs_l(0, 0, frozenset(), ())
    best = None
    def dfs_r(i, w, par, ch):
        nonlocal best
        if i == n:
            if par in left:
                tw = left[par][0] + w
                if best is None or tw < best[0]: best = (tw, left[par][1] + ch)
            return
        for dx, wi, pi in row_masks[i]: dfs_r(i+1, w+wi, par ^ pi, ch + (dx,))
    dfs_r(mid, 0, frozenset(), ())
    return best, sorted(active_rows.keys())

t1 = time.time()
tk_hits = []
for idx, (a4, b5, d03, d4) in enumerate(z0_c8 + l4_c8):
    best, rkeys = check_tk(a4)
    if best is not None:
        w3, ch = best
        # Reconstruct A3 bits to check if A3 fits 17-lane rate!
        a3_bits = []
        for (y, z), dx in zip(rkeys, ch):
            for x in range(5):
                if (dx >> x) & 1: a3_bits.append(INV_RP[(x, y, z)])
        cap_cnt = sum(1 for x, y, z in a3_bits if (x + 5*y) >= 17)
        # w4 on B5
        b5_rows = {}
        for x, y, z in b5: b5_rows[(y, z)] = b5_rows.get((y, z), 0) | (1 << x)
        w4 = sum(W_FULL[dx] for dx in b5_rows.values())
        wt = w3 + w4 + 2*d4
        tk_hits.append((wt, w3, w4, 2*d4, len(a3_bits), cap_cnt, a3_bits, a4, b5))

print(f"\n=== STEP 2: EXHAUSTIVE TRIPLE-IN-KERNEL MITM OVER ALL {len(z0_c8)+len(l4_c8)} OFF-DIAG 8-BIT RHO-CYCLES ({time.time()-t1:.2f}s) ===", flush=True)
print(f"  EXACT TRIPLE-IN-KERNEL HITS: {len(tk_hits)} / {len(z0_c8)+len(l4_c8)}!!", flush=True)
for wt, w3, w4, w5, h3, capc, a3, a4, b5 in sorted(tk_hits)[:15]:
    print(f"    *** TRIPLE-IN-KERNEL HIT!! W_3r={wt:2d} (w3={w3}, w4={w4}, w5={w5}) | hw(A3)={h3:2d} (cap_bits={capc}) ***")
    print(f"        A3={sorted(a3)[:10]}")
    print(f"        A4={list(a4)}")

# Also check ALL cycles8 (even with diag03 > 0) for triple-in-kernel!
all_tk = 0
for a4, b5, d03, d4 in cycles8:
    if check_tk(a4)[0] is not None: all_tk += 1
print(f"\n=== STEP 3: ALL {len(cycles8)} 8-BIT RHO-CYCLES REACHABLE FROM ΔA_3 ∈ ker(θ): {all_tk} / {len(cycles8)}!! ===", flush=True)
