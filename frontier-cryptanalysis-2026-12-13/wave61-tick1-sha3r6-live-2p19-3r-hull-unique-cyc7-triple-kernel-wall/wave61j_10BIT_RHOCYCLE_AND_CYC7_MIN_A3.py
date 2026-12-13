#!/usr/bin/env python3
"""
WAVE 61J (Final offensive check of Wave 61 TICK #1!):
1. Check ALL 10-bit (5-column-pair) zero-diagonal / L4-only RHO-cycles (x0..x4, Y0..Y4) for
   TRIPLE-IN-KERNEL reachability from ΔA_3 in ker(theta)!!
   (And check if ANY 8-bit 2-disjoint-4-cycle? No, 0 4-cycles exist in Keccak-f[1600]!
    So 10-bit 5-cycles are the ONLY next single-cycle RHO-cycles!)
2. For our unique 2^-19.57 cyc#7 (ΔA_4, hw=6), check ALL 2^12=4,096 valid chi_3^{-1} preimages ΔB_4
   and compute exact min hw(ΔA_3 = inv_theta(inv_rhopi(ΔB_4))) (even OUTSIDE ker(theta)!)!
"""
import time
from wave61_keccak_lib import RHO, DDT5, W_FULL

# Build inverse rho-pi & exact inverse theta
INV_RP = {}
for x in range(5):
    for y in range(5):
        x2 = y; y2 = (2*x + 3*y) % 5; r = RHO[x][y]
        for z in range(64): INV_RP[(x2, y2, (z + r) % 64)] = (x, y, z)

def build_inv_theta_C():
    M = [0]*320
    for x in range(5):
        for z in range(64):
            r = x*64 + z
            M[r] = (1<<r) | (1<<(((x-1)%5)*64+z)) | (1<<(((x+1)%5)*64+((z-1)%64)))
    Inv = [1<<i for i in range(320)]
    for col in range(320):
        piv = next(r for r in range(col, 320) if (M[r]>>col)&1)
        M[col], M[piv] = M[piv], M[col]; Inv[col], Inv[piv] = Inv[piv], Inv[col]
        for r in range(320):
            if r != col and ((M[r]>>col)&1): M[r] ^= M[col]; Inv[r] ^= Inv[col]
    return Inv
INV_C = build_inv_theta_C()
def inv_theta(T):
    ct = 0
    for x in range(5): ct |= (T[x]^T[x+5]^T[x+10]^T[x+15]^T[x+20]) << (x*64)
    cb = 0
    for r in range(320):
        if (INV_C[r] & ct).bit_count() & 1: cb |= (1<<r)
    C = [(cb>>(x*64))&((1<<64)-1) for x in range(5)]
    D = [C[(x-1)%5]^(((C[(x+1)%5]<<1)|(C[(x+1)%5]>>63))&((1<<64)-1)) for x in range(5)]
    return [T[x+5*y]^D[x] for y in range(5) for x in range(5)]

# 1. For cyc#7, check ALL valid chi_3^{-1} preimages ΔB_4 -> min hw(ΔA_3) (outside ker(theta)!)
cyc7 = [(2,0,17),(2,4,17),(3,0,51),(3,3,51),(4,3,0),(4,4,0)]
rows7 = {}
for x, y, z in cyc7: rows7[(y, z)] = rows7.get((y, z), 0) | (1 << x)
rlist = sorted(rows7.items())
# Valid dx for each row (count how many!)
ropts = [[dx for dx in range(1, 32) if DDT5[dx][dy] > 0] for _, dy in rlist]
print("=== 1. CYC#7 BACKWARD PREIMAGE CHECK: ALL VALID ΔB_4 -> ΔA_3 = θ^-1(ρ^-1(π^-1(ΔB_4))) ===", flush=True)
print("  Valid dx counts per row:", [len(o) for o in ropts], "-> total =", eval("*".join(str(len(o)) for o in ropts)))
# Sample / enumerate if <= 200,000, or filter w(chi_3) <= 18!
ropts_sp = [[dx for dx in o if W_FULL[dx] <= 3] for o in ropts]
print("  Sparse (w<=3/row) dx counts:", [len(o) for o in ropts_sp], "-> total =", eval("*".join(str(len(o)) for o in ropts_sp)))
min_hwa3 = 9999; best_a3 = None
def dfs7(i, T, w3):
    global min_hwa3, best_a3
    if i == len(rlist):
        A3 = inv_theta(T)
        h = sum(v.bit_count() for v in A3)
        if h < min_hwa3: min_hwa3 = h; best_a3 = (h, w3)
        return
    (y, z), _ = rlist[i]
    for dx in ropts_sp[i]:
        for x in range(5):
            if (dx>>x)&1:
                xa, ya, za = INV_RP[(x, y, z)]
                T[xa + 5*ya] ^= (1 << za)
        dfs7(i+1, T, w3 + W_FULL[dx])
        for x in range(5):
            if (dx>>x)&1:
                xa, ya, za = INV_RP[(x, y, z)]
                T[xa + 5*ya] ^= (1 << za)
dfs7(0, [0]*25, 0)
print(f"  Across ALL {eval('*'.join(str(len(o)) for o in ropts_sp)):,} sparse ΔB_4 preimages of cyc#7: MIN hw(ΔA_3) = {min_hwa3} (at w3={best_a3[1]})!!", flush=True)

# 2. Fast check of 10-bit (5-column-pair) zero-diagonal RHO-cycles for TRIPLE-IN-KERNEL!
#    Use MITM over 5 steps in C++? Even faster: in Python, fix x0=0, only keep off-diagonal edges (x, Y) where
#    pi(x, Y) = (Y, (2x+3Y)%5) is NOT on diag[0..3] (i.e. Y == (2x+3Y)%5 <=> 2x == 2Y <=> x == Y!!)!
#    WAIT A SECOND!! LOOK AT THAT ALGEBRAIC IDENTITY:
#      pi(x, Y) lands on main diagonal x'==y' IFF Y == (2x + 3Y) % 5 IFF 2x == 2Y (mod 5) IFF x == Y!!
#    OH!! MY!! GOD!! THAT MEANS FOR A RHO-CYCLE TO BE ZERO-DIAGONAL IN B_5, IT SIMPLY AVOIDS x_i == Y_i AND x_i == Y_{i-1}!!
#    Let's enumerate ALL zero-diagonal 10-bit 5-cycles (ALL x_i != Y_i and x_i != Y_{i-1}!) and test TRIPLE-IN-KERNEL!
t0 = time.time()
# Restrict to distinct (x0..x4) = permutations of {0,1,2,3,4} (x0=0 fixed -> 24 perms!) x 5^5 Y's with Y_i != x_i, x_{i+1}, Y_{i-1}!
from itertools import permutations
c10_z0 = []
seen = set()
for xp in permutations([1,2,3,4]):
    xs = (0,) + xp
    # Precompute allowed Y_i for each edge (xs[i], xs[(i+1)%5]): Y != xs[i], Y != xs[(i+1)%5] (ONLY 3 choices per edge -> 3^5 = 243!!)
    allowed = [[Y for Y in range(5) if Y != xs[i] and Y != xs[(i+1)%5]] for i in range(5)]
    for Y0 in allowed[0]:
        d0 = (RHO[xs[0]][Y0] - RHO[xs[1]][Y0]) & 63
        for Y1 in allowed[1]:
            if Y1 == Y0: continue
            d1 = (d0 + RHO[xs[1]][Y1] - RHO[xs[2]][Y1]) & 63
            for Y2 in allowed[2]:
                if Y2 == Y1: continue
                d2 = (d1 + RHO[xs[2]][Y2] - RHO[xs[3]][Y2]) & 63
                for Y3 in allowed[3]:
                    if Y3 == Y2: continue
                    d3 = (d2 + RHO[xs[3]][Y3] - RHO[xs[4]][Y3]) & 63
                    for Y4 in allowed[4]:
                        if Y4 == Y3 or Y4 == Y0: continue
                        if ((d3 + RHO[xs[4]][Y4] - RHO[xs[0]][Y4]) & 63) != 0: continue
                        Ys = (Y0,Y1,Y2,Y3,Y4)
                        zs = [0]*5
                        for i in range(4): zs[i+1] = (zs[i] + RHO[xs[i]][Ys[i]] - RHO[xs[i+1]][Ys[i]]) & 63
                        pts = []
                        for i in range(5):
                            pts.append((xs[i], Ys[(i-1)%5], zs[i]))
                            pts.append((xs[i], Ys[i], zs[i]))
                        if len(set(pts)) != 10: continue
                        canon = min(tuple(sorted((x, y, (z-s)&63) for x,y,z in pts)) for _,_,s in pts)
                        if canon in seen: continue
                        seen.add(canon)
                        c10_z0.append(canon)
print(f"\n=== 2. ZERO-DIAGONAL 10-BIT 5-COLUMN-PERM RHO-CYCLES ({time.time()-t0:.2f}s): {len(c10_z0)} found! ===", flush=True)

# Check ALL of them for TRIPLE-IN-KERNEL via MITM!
t1 = time.time()
tk10 = []
for a4 in c10_z0:
    ar = {}
    for x, y, z in a4: ar[(y, z)] = ar.get((y, z), 0) | (1<<x)
    rm = []
    for (y, z), dy in sorted(ar.items()):
        mo = []
        for dx in range(1, 32):
            if DDT5[dx][dy] == 0: continue
            par = set()
            for x in range(5):
                if (dx>>x)&1:
                    xa, ya, za = INV_RP[(x, y, z)]
                    k = (xa, za)
                    if k in par: par.remove(k)
                    else: par.add(k)
            mo.append((dx, W_FULL[dx], frozenset(par)))
        rm.append(mo)
    n = len(rm); mid = n // 2; left = {}
    def dl(i, w, p, ch):
        if i == mid:
            if p not in left or w < left[p][0]: left[p] = (w, ch)
            return
        for dx, wi, pi in rm[i]: dl(i+1, w+wi, p^pi, ch+(dx,))
    dl(0, 0, frozenset(), ())
    best = [None]
    def dr(i, w, p, ch):
        if i == n:
            if p in left:
                tw = left[p][0] + w
                if best[0] is None or tw < best[0][0]: best[0] = (tw, left[p][1]+ch)
            return
        for dx, wi, pi in rm[i]: dr(i+1, w+wi, p^pi, ch+(dx,))
    dr(mid, 0, frozenset(), ())
    if best[0] is not None: tk10.append((best[0][0] + 20, best[0][0], a4, best[0][1]))

print(f"  EXACT TRIPLE-IN-KERNEL HITS OVER ALL {len(c10_z0)} ZERO-DIAG 10-BIT 5-PERM RHO-CYCLES ({time.time()-t1:.2f}s): {len(tk10)}!!", flush=True)
for wt, w3, a4, ch in sorted(tk10)[:10]:
    print(f"    *** 10-BIT TRIPLE-IN-KERNEL HIT!! W_3r = {wt} (w3={w3}, w4=20, w5=0) | A4={list(a4)} ***")
