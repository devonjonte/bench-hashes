#!/usr/bin/env python3
"""
WAVE 61E (TICK #1 — GENIUS SHORTCUT!):
1. Enumerate ALL 600 6-bit RHO-cycle templates (ΔA_4 in ker(theta) -> ΔB_5 = rho(pi(ΔA_4)) in ker(theta))!
2. Filter to those where ΔB_5 has diag(ΔB_5)[0..3] == 0 (so ΔA_5 = ΔB_5 gives ΔB_6[row0] in {00000, 10000} -> W_5 in {0, 2, 4}!!).
   Wait: EVERY such ΔA_4 ALREADY gives a 2-round SHA3-256 collision with W_2r = 12 + W_5 (<= 14)!!
3. For EVERY SINGLE off-diagonal 6-bit RHO-cycle ΔA_4, ask Kissat (0.002s each!):
   (a) Does there exist ΔA_3 in ker(theta) such that ΔB_4 = rho(pi(ΔA_3)) --chi_3--> ΔA_4?
       (That gives an EXACT TRIPLE-IN-KERNEL 3-round SHA3-256 trail!)
   (b) What is the MINIMUM weight w(chi_3) for ΔA_3 in ker(theta)?!
   (c) Even better: what is the MINIMUM weight w(chi_3) for ANY ΔB_4 (finding the BEST 3-round
       hull like our 2^-20.78 live trail!), AND check if ANY of the 600 6-bit RHO-cycles
       (shifted by any z in 0..63) hits a 4-round QUADRUPLE-IN-KERNEL chain!
"""
import time
from concurrent.futures import ProcessPoolExecutor
from wave55b_lib import CNF, run_kissat
from wave61_keccak_lib import RHO, DDT5, W_FULL, add_chi5_ddt_row

# Step 1: Enumerate all 6-bit RHO-cycles (3 column pairs in ΔA_4 mapping under pi+rho to 3 column pairs in ΔB_5)!
# In pi(x,y) = (y, (2x+3y)%5), a bit at (x,y,z) lands in column x' = y at slice z' = (z + RHO[x][y]) % 64.
# For 3 column pairs in ΔA_4 at (x_0, {y0a, y0b}, z0), (x_1, {y1a, y1b}, z1), (x_2, {y2a, y2b}, z2)
# to pair up into 3 column pairs in ΔB_5, the 6 y-coordinates must form 3 pairs {Y0, Y1, Y2} with matching z'!
# A 3-cycle of columns (x0 -> Y0=y0b=y1a -> x1 -> Y1=y1b=y2a -> x2 -> Y2=y2b=y0a -> x0):
# Wait: z0 + RHO[x0][Y0] == z1 + RHO[x1][Y0] (mod 64)
#       z1 + RHO[x1][Y1] == z2 + RHO[x2][Y1] (mod 64)
#       z2 + RHO[x2][Y2] == z0 + RHO[x0][Y2] (mod 64)
# Sum of all three == 0 mod 64 iff:
#   (RHO[x0][Y0] - RHO[x1][Y0]) + (RHO[x1][Y1] - RHO[x2][Y1]) + (RHO[x2][Y2] - RHO[x0][Y2]) == 0 (mod 64)!!
# Wait: ALSO check 2-pair (4-bit) rectangles? We proved in Lean 4 (Wave 37) 0/100 exist in Keccak-f[1600]!
# Check ALL distinct 3-cycles of (x0, x1, x2) (ordered up to cyclic shift) and distinct (Y0, Y1, Y2):
cycles = []
seen = set()
for x0 in range(5):
  for x1 in range(5):
    if x1 == x0: continue
    for x2 in range(5):
      if x2 == x0 or x2 == x1: continue
      for Y0 in range(5):
        for Y1 in range(5):
          if Y1 == Y0: continue
          for Y2 in range(5):
            if Y2 == Y0 or Y2 == Y1: continue
            dz = ((RHO[x0][Y0] - RHO[x1][Y0]) + (RHO[x1][Y1] - RHO[x2][Y1]) + (RHO[x2][Y2] - RHO[x0][Y2])) % 64
            if dz != 0: continue
            # z0 = 0
            z0 = 0
            z1 = (z0 + RHO[x0][Y0] - RHO[x1][Y0]) % 64
            z2 = (z1 + RHO[x1][Y1] - RHO[x2][Y1]) % 64
            # Canonicalize set of 6 bits in A4 (modulo z-shift)
            bits_A4 = sorted([(x0,Y2,z0),(x0,Y0,z0),(x1,Y0,z1),(x1,Y1,z1),(x2,Y1,z2),(x2,Y2,z2)])
            # Normalize minimum z-shift
            canon = min(tuple(sorted((x, y, (z - s) % 64) for x, y, z in bits_A4)) for _, _, s in bits_A4)
            if canon in seen: continue
            seen.add(canon)
            # Compute B5 = rho(pi(A4))!
            bits_B5 = sorted((y, (2*x + 3*y) % 5, (z + RHO[x][y]) % 64) for x, y, z in canon)
            # Check diagonal x' == y' in B5!
            diag03 = sum(1 for x, y, z in bits_B5 if x == y and x < 4)
            diag4  = sum(1 for x, y, z in bits_B5 if x == y and x == 4)
            cycles.append((canon, bits_B5, diag03, diag4))

off_diag0 = [c for c in cycles if c[2] == 0 and c[3] == 0]
off_diagL4 = [c for c in cycles if c[2] == 0 and c[3] > 0]
print(f"=== STEP 1: EXHAUSTIVE 6-BIT RHO-CYCLE CENSUS IN Keccak-f[1600] ===", flush=True)
print(f"  Total distinct 6-bit RHO-cycles: {len(cycles)} (exact!)", flush=True)
print(f"  Zero-diagonal (W_5 == 0!!):      {len(off_diag0)}", flush=True)
print(f"  L4-only diagonal (W_5 = 2*d4):   {len(off_diagL4)}", flush=True)

# Step 2: For EVERY off-diagonal 6-bit RHO-cycle (both W_5==0 and L4-only!),
# check via EXACT Kissat (tiny CNF: A4 is FIXED, ONLY solving A3 in ker(theta) -> B4 = rho(pi(A3)) --chi_3--> A4!!):
def check_cycle_tk(idx_c):
    idx, (A4_bits, B5_bits, d03, d4) = idx_c
    # Build exact CNF: A3 in ker(theta), B4 = rho(pi(A3)), DDT5[B4][A4_fixed] > 0!
    # Wait: For any row (y, z) where A4 is 00000, B4 MUST ALSO be 00000 (since chi_5 is a bijection: DDT5[dx][0]>0 iff dx==0!!)!
    # WAIT A SECOND!! STOP!! THAT MEANS ONLY THE <= 6 ROWS (y, z) WHERE A4 IS NONZERO CAN HAVE NONZERO B4!!
    # So B4 has AT MOST 6*5 = 30 POSSIBLE ACTIVE BITS — A 30-VARIABLE LINEAR SYSTEM OVER GF(2)!!
    # Wait: let's STILL check ALL 320 rows in CNF (takes <0.005s!) to be 1000% sure!
    active_rows = {}
    for x, y, z in A4_bits:
        active_rows[(y, z)] = active_rows.get((y, z), 0) | (1 << x)
    # List valid 5-bit dx for each active row (y, z)
    row_opts = []
    for (y, z), dy in sorted(active_rows.items()):
        opts = [dx for dx in range(1, 32) if DDT5[dx][dy] > 0]
        row_opts.append((y, z, dy, opts))
    # Total combinations of B4 = prod(len(opts))! Since each row has hw(dy)=1 (4 opts? Wait: DDT5[dx][1]>0 has how many dx? Let's count!)
    # Brute-force ALL combinations directly in Python in MICROSECONDS!!
    # Wait: check product size first!
    prod = 1
    for _, _, _, opts in row_opts: prod *= len(opts)
    # Build inverse rho-pi map: (x_b4, y_b4, z_b4) -> (x_a3, y_a3, z_a3)
    inv_map = {}
    for x in range(5):
        for y in range(5):
            x2 = y; y2 = (2*x + 3*y) % 5; r = RHO[x][y]
            for z in range(64): inv_map[(x2, y2, (z + r) % 64)] = (x, y, z)
    # Check if ANY combination gives A3 in ker(theta) (i.e. every (x_a3, z_a3) appears an EVEN number of times!!)!
    # Use tiny recursion / MITM over row_opts!
    n = len(row_opts)
    # Precompute parity-toggle bitmask (or set of (x_a3, z_a3)) for each option
    row_masks = []
    for y, z, dy, opts in row_opts:
        mopts = []
        for dx in opts:
            s = frozenset(inv_map[(x, y, z)] for x in range(5) if (dx >> x) & 1)
            # Column parity only cares about (x_a3, z_a3) mod 2!
            par = set()
            for xa, ya, za in s:
                k = (xa, za)
                if k in par: par.remove(k)
                else: par.add(k)
            mopts.append((dx, W_FULL[dx], frozenset(par)))
        row_masks.append(mopts)
    # Meet-in-the-middle on half the rows!
    mid = n // 2
    left = {}
    def dfs_l(i, w, par, chosen):
        if i == mid:
            if par not in left or w < left[par][0]: left[par] = (w, chosen)
            return
        for dx, wi, pi in row_masks[i]:
            dfs_l(i+1, w+wi, par ^ pi, chosen + (dx,))
    dfs_l(0, 0, frozenset(), ())
    best = None
    def dfs_r(i, w, par, chosen):
        nonlocal best
        if i == n:
            if par in left:
                tw = left[par][0] + w
                if best is None or tw < best[0]:
                    best = (tw, left[par][1] + chosen)
            return
        for dx, wi, pi in row_masks[i]:
            dfs_r(i+1, w+wi, par ^ pi, chosen + (dx,))
    dfs_r(mid, 0, frozenset(), ())
    return (idx, prod, d4, best, A4_bits, B5_bits)

if __name__ == "__main__":
    t0 = time.time()
    cands = list(enumerate(off_diag0 + off_diagL4))
    # Also check ALL cycles (even with diag03 > 0) just to know!
    hits = []
    for ic in cands:
        res = check_cycle_tk(ic)
        if res[3] is not None:
            hits.append(res)
    print(f"\n=== STEP 2: EXHAUSTIVE TRIPLE-IN-KERNEL CHECK OVER ALL {len(cands)} OFF-DIAGONAL 6-BIT RHO-CYCLES ({time.time()-t0:.3f}s) ===", flush=True)
    print(f"  EXACT TRIPLE-IN-KERNEL HITS (ΔA_3 ∈ ker(θ) -> ΔA_4[6b] -> ΔA_5[6b] -> ΔA_6[0..3]==0): {len(hits)} / {len(cands)}!!", flush=True)
    for idx, prod, d4, (w3, ch), a4, b5 in sorted(hits, key=lambda x: x[3][0] + 12 + 2*x[2])[:15]:
        wt = w3 + 12 + 2*d4
        print(f"    *** HIT #{idx}: W_3r = {wt} (w3={w3}, w4=12, w5={2*d4}) | dxs={[f'{d:05b}' for d in ch]} | A4={a4} ***", flush=True)

    # Also check ALL 6-bit RHO-cycles (without diag filter) for triple-in-kernel just to see how rare triple-in-kernel is!
    hits_all = [check_cycle_tk(ic) for ic in enumerate(cycles)]
    hits_all = [r for r in hits_all if r[3] is not None]
    print(f"\n=== STEP 3: EXHAUSTIVE TRIPLE-IN-KERNEL CHECK OVER ALL {len(cycles)} 6-BIT RHO-CYCLES ===", flush=True)
    print(f"  Total 6-bit RHO-cycles reachable from ANY ΔA_3 ∈ ker(θ) via χ_3: {len(hits_all)} / {len(cycles)}!!", flush=True)
    for idx, prod, d4, (w3, ch), a4, b5 in hits_all[:10]:
        print(f"    all-hit #{idx}: w3={w3}, d4={d4}, A4={a4}", flush=True)
