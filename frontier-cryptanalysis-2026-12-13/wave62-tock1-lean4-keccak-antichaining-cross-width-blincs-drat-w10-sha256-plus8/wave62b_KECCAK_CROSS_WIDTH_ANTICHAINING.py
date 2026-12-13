#!/usr/bin/env python3
"""
WAVE 62B (TOCK #1): Cross-Width Generalization of the Triple-in-Kernel RHO-Cycle Anti-Chaining Law!
1. Compare Keccak-f[200] (w=8), Keccak-f[400] (w=16), Keccak-f[800] (w=32, MiniSHAKE128!),
   and Keccak-f[1600] (w=64, SHA3-256 / TurboSHAKE128!):
   - Exact 4-bit (2x2 rectangle), 6-bit (3-cycle), and 8-bit (4-cycle) RHO-cycle counts
   - Zero-diagonal (W_5 == 0) counts
   - EXACT Triple-in-Kernel (ΔA_3 ∈ ker(θ) --χ_3--> ΔA_4) survival counts!!
2. Explain the EXACT mathematical cause of 0/8 in Keccak-f[1600] (for our Lean 4 proof 62A!),
   AND benchmark Keccak's official RHO table against 200 random w=64 RHO tables!
"""
import random, time
from wave61_keccak_lib import RHO, DDT5, W_FULL

def analyze_width(w, rho_tbl, label, do_8bit=True):
    R = [[rho_tbl[x][y] % w for y in range(5)] for x in range(5)]
    INV_RP = {}
    for x in range(5):
        for y in range(5):
            x2 = y; y2 = (2*x + 3*y) % 5; r = R[x][y]
            for z in range(w): INV_RP[(x2, y2, (z + r) % w)] = (x, y, z)

    def check_tk(A4_bits):
        ar = {}
        for x, y, z in A4_bits: ar[(y, z)] = ar.get((y, z), 0) | (1 << x)
        rm = []
        for (y, z), dy in sorted(ar.items()):
            mo = []
            for dx in range(1, 32):
                if DDT5[dx][dy] == 0: continue
                par = set()
                for x in range(5):
                    if (dx >> x) & 1:
                        xa, ya, za = INV_RP[(x, y, z)]
                        k = (xa, za)
                        if k in par: par.remove(k)
                        else: par.add(k)
                mo.append((dx, W_FULL[dx], frozenset(par)))
            rm.append(mo)
        n = len(rm); mid = n // 2; left = {}
        def dl(i, wt, p):
            if i == mid:
                if p not in left or wt < left[p]: left[p] = wt
                return
            for _, wi, pi in rm[i]: dl(i+1, wt+wi, p^pi)
        dl(0, 0, frozenset())
        best = [None]
        def dr(i, wt, p):
            if i == n:
                if p in left:
                    tw = left[p] + wt
                    if best[0] is None or tw < best[0]: best[0] = tw
                return
            for _, wi, pi in rm[i]: dr(i+1, wt+wi, p^pi)
        dr(mid, 0, frozenset())
        return best[0]

    # 4-bit (2x2 rectangle) RHO-cycles:
    c4 = set()
    for x0 in range(5):
      for x1 in range(x0+1, 5):
        for Y0 in range(5):
          for Y1 in range(Y0+1, 5):
            if ((R[x0][Y0] - R[x1][Y0] + R[x1][Y1] - R[x0][Y1]) % w) == 0:
              z0 = 0; z1 = (R[x0][Y0] - R[x1][Y0]) % w
              pts = [(x0,Y0,z0),(x0,Y1,z0),(x1,Y0,z1),(x1,Y1,z1)]
              canon = min(tuple(sorted((x,y,(z-s)%w) for x,y,z in pts)) for _,_,s in pts)
              c4.add(canon)
    tk4 = sum(1 for c in c4 if check_tk(c) is not None)
    z0_4 = sum(1 for c in c4 if all(x != y for x, y, _ in c))

    # 6-bit (3-cycle) RHO-cycles:
    c6 = set()
    for x0 in range(5):
      for x1 in range(5):
        if x1 == x0: continue
        for x2 in range(5):
          if x2 in (x0, x1): continue
          for Y0 in range(5):
            for Y1 in range(5):
              if Y1 == Y0: continue
              for Y2 in range(5):
                if Y2 in (Y0, Y1): continue
                if ((R[x0][Y0]-R[x1][Y0]+R[x1][Y1]-R[x2][Y1]+R[x2][Y2]-R[x0][Y2]) % w) != 0: continue
                z0 = 0; z1 = (R[x0][Y0]-R[x1][Y0])%w; z2 = (z1+R[x1][Y1]-R[x2][Y1])%w
                pts = [(x0,Y2,z0),(x0,Y0,z0),(x1,Y0,z1),(x1,Y1,z1),(x2,Y1,z2),(x2,Y2,z2)]
                canon = min(tuple(sorted((x,y,(z-s)%w) for x,y,z in pts)) for _,_,s in pts)
                c6.add(canon)
    tk6_list = [(check_tk(c), c) for c in c6]
    tk6_hits = [(wt, c) for wt, c in tk6_list if wt is not None]
    z0_6 = sum(1 for c in c6 if all(x != y for x, y, _ in c))
    z0_tk6 = sum(1 for wt, c in tk6_hits if all(x != y for x, y, _ in c))

    # 8-bit (4-cycle) RHO-cycles:
    n8 = z0_8 = tk8 = z0_tk8 = 0
    if do_8bit:
      c8 = set()
      for x0 in range(5):
        for x1 in range(5):
          if x1 == x0: continue
          for x2 in range(5):
            if x2 == x1: continue
            for x3 in range(5):
              if x3 in (x2, x0): continue
              for Y0 in range(5):
                d0 = (R[x0][Y0] - R[x1][Y0]) % w
                for Y1 in range(5):
                  if Y1 == Y0: continue
                  d1 = (d0 + R[x1][Y1] - R[x2][Y1]) % w
                  for Y2 in range(5):
                    if Y2 == Y1: continue
                    d2 = (d1 + R[x2][Y2] - R[x3][Y2]) % w
                    for Y3 in range(5):
                      if Y3 in (Y2, Y0): continue
                      if (d2 + R[x3][Y3] - R[x0][Y3]) % w != 0: continue
                      z0=0; z1=(R[x0][Y0]-R[x1][Y0])%w; z2=(z1+R[x1][Y1]-R[x2][Y1])%w; z3=(z2+R[x2][Y2]-R[x3][Y2])%w
                      pts = [(x0,Y3,z0),(x0,Y0,z0),(x1,Y0,z1),(x1,Y1,z1),(x2,Y1,z2),(x2,Y2,z2),(x3,Y2,z3),(x3,Y3,z3)]
                      if len(set(pts)) != 8: continue
                      canon = min(tuple(sorted((x,y,(z-s)%w) for x,y,z in pts)) for _,_,s in pts)
                      c8.add(canon)
      n8 = len(c8)
      z0_8 = sum(1 for c in c8 if all(x != y for x, y, _ in c))
      for c in c8:
        if check_tk(c) is not None:
          tk8 += 1
          if all(x != y for x, y, _ in c): z0_tk8 += 1

    print(f"  {label:24s} | 4b: {len(c4):2d} (z0={z0_4:2d}, TK={tk4:2d}) | 6b: {len(c6):3d} (z0={z0_6:2d}, TK={len(tk6_hits):2d}, z0_TK={z0_tk6:2d}) | 8b: {n8:4d} (z0={z0_8:3d}, TK={tk8:3d}, z0_TK={z0_tk8:2d})", flush=True)
    if w == 32 and tk6_hits:
        print(f"    *** Keccak-f[800] (w=32) 6-BIT TRIPLE-IN-KERNEL HITS: {[(wt, all(x!=y for x,y,_ in c), c) for wt, c in sorted(tk6_hits)[:5]]} ***", flush=True)
    return len(c6), len(tk6_hits)

print("=== 1. CROSS-WIDTH KECCAK TRIPLE-IN-KERNEL ANTI-CHAINING LAW (w = 8, 16, 32, 64) ===", flush=True)
for w, nm in [(8, "Keccak-f[200] (w=8)"), (16, "Keccak-f[400] (w=16)"), (32, "Keccak-f[800] (w=32)"), (64, "Keccak-f[1600] (w=64)")]:
    analyze_width(w, RHO, nm, do_8bit=(w >= 16))

# 2. Explain WHY 0/8 6-bit RHO-cycles in Keccak-f[1600] have ANY triple-in-kernel preimage!
#    Count how many isolated (xa, za) columns exist among the 30 candidate bits of inv_rhopi(active_rows)!
print("\n=== 2. MECHANISM CHECK: WHY ARE ALL 8/8 6-BIT RHO-CYCLES IN Keccak-f[1600] TK-IMPOSSIBLE? ===", flush=True)
INV64 = {(y, (2*x+3*y)%5, (z+RHO[x][y])%64): (x, y, z) for x in range(5) for y in range(5) for z in range(64)}
# Recompute the 8 cycles
c6_64 = set()
for x0 in range(5):
  for x1 in range(5):
    if x1==x0: continue
    for x2 in range(5):
      if x2 in (x0,x1): continue
      for Y0 in range(5):
        for Y1 in range(5):
          if Y1==Y0: continue
          for Y2 in range(5):
            if Y2 in (Y0,Y1): continue
            if ((RHO[x0][Y0]-RHO[x1][Y0]+RHO[x1][Y1]-RHO[x2][Y1]+RHO[x2][Y2]-RHO[x0][Y2])%64)!=0: continue
            z0=0; z1=(RHO[x0][Y0]-RHO[x1][Y0])%64; z2=(z1+RHO[x1][Y1]-RHO[x2][Y1])%64
            pts=[(x0,Y2,z0),(x0,Y0,z0),(x1,Y0,z1),(x1,Y1,z1),(x2,Y1,z2),(x2,Y2,z2)]
            c6_64.add(min(tuple(sorted((x,y,(z-s)%64) for x,y,z in pts)) for _,_,s in pts))
for idx, c in enumerate(sorted(c6_64)):
    rows = sorted({(y, z): 0 for _, y, z in c}.keys())
    # Count how many of the 30 candidate A3 bits share their (xa, za) column with another candidate bit!
    cols = {}
    for y, z in rows:
        for x in range(5):
            xa, ya, za = INV64[(x, y, z)]
            cols.setdefault((xa, za), []).append((x, y, z))
    shared = {k: v for k, v in cols.items() if len(v) >= 2}
    # For each row (y, z), a valid dx MUST be nonzero -> at least 1 of its 5 bits MUST be active!
    # If a row has ALL 5 of its bits in ISOLATED (len==1) columns, it is INSTANTLY IMPOSSIBLE!
    # Count how many rows have 0 shared bits (or <=1 shared bits where that single dx is invalid in DDT5!)
    ar = {}
    for x, y, z in c: ar[(y, z)] = ar.get((y, z), 0) | (1 << x)
    dead_rows = 0
    for (y, z), dy in sorted(ar.items()):
        # Mask of bits in this row that appear in ANY shared column!
        smask = sum((1<<x) for x in range(5) if len(cols[(INV64[(x,y,z)][0], INV64[(x,y,z)][2])]) >= 2)
        valid_sub = [dx for dx in range(1, 32) if (dx & ~smask) == 0 and DDT5[dx][dy] > 0]
        if not valid_sub: dead_rows += 1
    print(f"  cyc#{idx} (z0={all(x!=y for x,y,_ in c)}): shared_(xa,za)_cols={len(shared):2d}/30 | dead_rows_by_isolated_col_parity={dead_rows}/6!!")

# 3. Benchmark Keccak's official RHO table against 200 random w=64 RHO tables!
rng = random.Random(20261213)
tot_c6 = 0; tot_tk6 = 0; zero_tk_tbls = 0
for t in range(200):
    rt = [[rng.randrange(64) for _ in range(5)] for _ in range(5)]
    rt[0][0] = 0
    # quiet check
    INV = {(y, (2*x+3*y)%5, (z+rt[x][y])%64): (x, y, z) for x in range(5) for y in range(5) for z in range(64)}
    cs = set()
    for x0 in range(5):
      for x1 in range(5):
        if x1==x0: continue
        for x2 in range(5):
          if x2 in (x0,x1): continue
          for Y0 in range(5):
            for Y1 in range(5):
              if Y1==Y0: continue
              for Y2 in range(5):
                if Y2 in (Y0,Y1): continue
                if ((rt[x0][Y0]-rt[x1][Y0]+rt[x1][Y1]-rt[x2][Y1]+rt[x2][Y2]-rt[x0][Y2])%64)!=0: continue
                z0=0; z1=(rt[x0][Y0]-rt[x1][Y0])%64; z2=(z1+rt[x1][Y1]-rt[x2][Y1])%64
                pts=[(x0,Y2,z0),(x0,Y0,z0),(x1,Y0,z1),(x1,Y1,z1),(x2,Y1,z2),(x2,Y2,z2)]
                cs.add(min(tuple(sorted((x,y,(z-s)%64) for x,y,z in pts)) for _,_,s in pts))
    tk_c = 0
    for c in cs:
        ar = {}
        for x, y, z in c: ar[(y, z)] = ar.get((y, z), 0) | (1 << x)
        cols = {}
        for y, z in ar:
            for x in range(5):
                xa, _, za = INV[(x, y, z)]
                cols[(xa, za)] = cols.get((xa, za), 0) + 1
        # Fast exact check only if no dead row!
        ok = True
        for (y, z), dy in ar.items():
            sm = sum((1<<x) for x in range(5) if cols[(INV[(x,y,z)][0], INV[(x,y,z)][2])] >= 2)
            if not any((dx & ~sm)==0 and DDT5[dx][dy]>0 for dx in range(1,32)): ok = False; break
        if ok: tk_c += 1 # upper bound on exact TK
    tot_c6 += len(cs); tot_tk6 += tk_c
    if tk_c == 0: zero_tk_tbls += 1
print(f"\n=== 3. 200 RANDOM w=64 RHO TABLES BENCHMARK ===", flush=True)
print(f"  Avg 6-bit RHO-cycles/table: {tot_c6/200:.2f} (Keccak-f[1600]: 8) | Tables with 0 dead-row-surviving TK cycles: {zero_tk_tbls}/200 (tot upper-bound={tot_tk6})", flush=True)
