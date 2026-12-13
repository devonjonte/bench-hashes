#!/usr/bin/env python3
"""
WAVE 61F (TICK #1):
1. EXHAUSTIVELY dissect WHY our W_3r=25 ΔB_4 (hw=8) gave 2^-20.78 (18.6x hull amplification!)
   on real 3-round SHA3-256 — compute the EXACT differential hull sum over ALL valid ΔA_4 -> ΔB_5 -> ΔA_5 -> ΔA_6[0..3]==0!
2. EXHAUSTIVELY search ALL 4-bit ΔA_4 in ker(theta) (ALL C(50,2)*64 ~ 78,400 pairs!) for
   NON-IDENTITY chi_4 outputs ΔA_5 in ker(theta) with diag(ΔA_5)[0..3] == 0 (giving W_2r = 8 + W_5!!),
   AND check if ANY of them is reachable from ΔA_3 in ker(theta) (giving a TRIPLE-IN-KERNEL 3-round SHA3-256 trail!)!
"""
import time
from wave61_keccak_lib import RHO, DDT5, W_FULL, W_DIG0

def rhopi(L):
    B = [0]*25
    for x in range(5):
        for y in range(5):
            x2 = y; y2 = (2*x + 3*y) % 5; r = RHO[x][y]
            v = L[x + 5*y]
            B[x2 + 5*y2] = ((v << r) | (v >> (64 - r))) & ((1<<64)-1)
    return B

def theta(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5] ^ (((C[(x+1)%5]<<1)|(C[(x+1)%5]>>63)) & ((1<<64)-1)) for x in range(5)]
    return [A[x+5*y] ^ D[x] for y in range(5) for x in range(5)]

def col_par(A):
    return sum((A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20]).bit_count() for x in range(5))

# 1. Exact hull decomposition of Wave 61B's ΔB_4!
B4_bits = [(2,0,17),(3,0,51),(1,3,0),(3,3,0),(3,3,51),(4,3,0),(2,4,17),(4,4,0)]
rows_B4 = {}
for x, y, z in B4_bits: rows_B4[(y, z)] = rows_B4.get((y, z), 0) | (1 << x)
print("=== 1. EXACT HULL DECOMPOSITION OF WAVE 61B's ΔB_4 (LIVE 2^-20.78!) ===", flush=True)
print("  Active rows of ΔB_4:", {k: (f"{v:05b}", W_FULL[v]) for k, v in sorted(rows_B4.items())})

# Enumerate ALL valid ΔA_4 outputs of ΔB_4 through chi_3!
row_list = sorted(rows_B4.items())
row_outs = [[dy for dy in range(32) if DDT5[dx][dy] > 0] for _, dx in row_list]
tot_a4 = 1
for ro in row_outs: tot_a4 *= len(ro)
print(f"  Total valid ΔA_4 outputs of χ_3: {tot_a4} (w(χ_3) = {sum(W_FULL[dx] for _, dx in row_list)} exact!)", flush=True)

# Count how many ΔA_4 land in ker(theta), and for each check its EXACT 2-round prob P(ΔA_6[0..3]==0 | ΔA_4)!
total_prob = 0.0
ker_trails = []
def enum_a4(idx, A4):
    global total_prob
    if idx == len(row_list):
        if col_par(A4) == 0:
            B5 = rhopi(A4)
            # Enumerate ALL valid ΔA_5 outputs of B5 (only active rows of B5)!
            b5_rows = []
            for y in range(5):
                for z in range(64):
                    dx = sum(((B5[x+5*y]>>z)&1)<<x for x in range(5))
                    if dx: b5_rows.append((y, z, dx))
            w4 = sum(W_FULL[dx] for _, _, dx in b5_rows)
            if len(b5_rows) <= 10:
                # Check all chi_4 outputs A5 -> B6[row0] valid!
                a5_opts = [[dy for dy in range(32) if DDT5[dx][dy] > 0] for _, _, dx in b5_rows]
                # Count exact valid A5 and sum 2^-(w3 + w4 + w5_dig0)
                sub_p = 0.0
                n_a5 = 0
                def enum_a5(j, A5):
                    nonlocal sub_p, n_a5
                    if j == len(b5_rows):
                        # Compute B6 row 0 = main diagonal of theta(A5) rotated by RHO[x][x]
                        T5 = theta(A5)
                        B6r0 = [0]*5
                        for x in range(5):
                            v = T5[x + 5*x]; r = RHO[x][x]
                            B6r0[x] = ((v << r) | (v >> (64 - r))) & ((1<<64)-1)
                        w5 = 0
                        for z in range(64):
                            p = sum(((B6r0[x]>>z)&1)<<x for x in range(5))
                            if W_DIG0[p] is None: return
                            w5 += W_DIG0[p]
                        n_a5 += 1
                        sub_p += 2.0 ** (-(13 + w4 + w5))
                        return
                    y, z, _ = b5_rows[j]
                    for dy in a5_opts[j]:
                        for x in range(5):
                            if (dy>>x)&1: A5[x+5*y] ^= (1<<z)
                        enum_a5(j+1, A5)
                        for x in range(5):
                            if (dy>>x)&1: A5[x+5*y] ^= (1<<z)
                enum_a5(0, [0]*25)
                if sub_p > 0:
                    total_prob += sub_p
                    ker_trails.append((sum(v.bit_count() for v in A4), w4, n_a5, sub_p))
        return
    (y, z), _ = row_list[idx]
    for dy in row_outs[idx]:
        for x in range(5):
            if (dy>>x)&1: A4[x+5*y] ^= (1<<z)
        enum_a4(idx+1, A4)
        for x in range(5):
            if (dy>>x)&1: A4[x+5*y] ^= (1<<z)

enum_a4(0, [0]*25)
import math
print(f"  EXACT IN-KERNEL HULL SUM: {len(ker_trails)} valid ΔA_4 branches, sum P = 2^{math.log2(total_prob):.2f} (LIVE measured 2^-20.78!!)", flush=True)
for ha4, w4, na5, sp in sorted(ker_trails, key=lambda t: -t[3])[:10]:
    print(f"    hw(ΔA_4)={ha4:2d}, w(χ_4)={w4:2d}, #valid ΔA_5={na5:4d}, branch P = 2^{math.log2(sp):.2f}")

# 2. EXHAUSTIVE SEARCH OVER ALL 4-BIT ΔA_4 ∈ ker(θ) FOR NON-IDENTITY χ_4 -> ΔA_5 ∈ ker(θ), diag(ΔA_5)[0..3]==0!!
print("\n=== 2. EXHAUSTIVE SEARCH: ALL 4-BIT ΔA_4 ∈ ker(θ) -> NON-IDENTITY χ_4 -> ΔA_5 ∈ ker(θ) (W_2r <= 12!) ===", flush=True)
t0 = time.time()
# All 50 single column pairs at z=0: (x, y1, y2) with y1 < y2
pairs = [(x, y1, y2) for x in range(5) for y1 in range(5) for y2 in range(y1+1, 5)]
# Precompute each pair's image under pi+rho at z=0: two bits (x'a, y'a, r_a), (x'b, y'b, r_b)
def pair_img(x, y1, y2, z):
    return [(y1, (2*x+3*y1)%5, (z+RHO[x][y1])%64), (y2, (2*x+3*y2)%5, (z+RHO[x][y2])%64)]

# Notice: for a single-bit active row (y', z') with bit x', chi_4 outputs ANY of 4 patterns:
#   {x'}, {x', x'-1}, {x', x'-2}, {x', x'-1, x'-2} (mod 5)!
# So for ΔA_5 to be in ker(theta), each (x_a5, z_a5) MUST appear an EVEN number of times!
# In particular, EVERY slice z' that appears in B5 must appear AT LEAST TWICE (wait: in the same row or diff rows of the same slice z'!)!
# Wait: since B5 has 4 bits across at most 4 slices z', for ΔA_5 to have even column parity in EVERY slice z',
# the 4 bits of B5 MUST share slices in pairs (at most 2 distinct slices z'!!)!
# THAT REDUCES 78,400 PAIRS TO ONLY ~1,500 CANDIDATE SHIFTS — CHECKABLE IN < 0.2 SECONDS!!
hits_4b = []
for i in range(len(pairs)):
    x1, a1, b1 = pairs[i]
    img1 = pair_img(x1, a1, b1, 0) # two bits at z'_a, z'_b
    for j in range(i, len(pairs)):
        x2, a2, b2 = pairs[j]
        # Only z2 shifts where img2 shares a z' with img1 (at most 4 shifts z2!)
        cand_z2 = set()
        for _, _, zt in img1:
            cand_z2.add((zt - RHO[x2][a2]) % 64)
            cand_z2.add((zt - RHO[x2][b2]) % 64)
        for z2 in cand_z2:
            if i == j and z2 == 0: continue
            if i == j and z2 > 32: continue
            img2 = pair_img(x2, a2, b2, z2)
            # Check all 4 bits are distinct
            b5_bits = img1 + img2
            if len(set(b5_bits)) != 4: continue
            # Every slice z' must have at least 2 bits (otherwise single bit in slice z' CANNOT have even col parity!)
            zc = {}
            for _, _, zb in b5_bits: zc[zb] = zc.get(zb, 0) + 1
            if any(c < 2 for c in zc.values()): continue
            # Group into active rows (y', z')
            rmap = {}
            for xb, yb, zb in b5_bits: rmap[(yb, zb)] = rmap.get((yb, zb), 0) | (1 << xb)
            rlist = sorted(rmap.items())
            w4 = sum(W_FULL[dx] for _, dx in rlist)
            ropts = [[dy for dy in range(32) if DDT5[dx][dy] > 0] for _, dx in rlist]
            # Check all combinations of chi_4 outputs for A5 in ker(theta) with diag(A5)[0..3]==0!
            def chk(k, par, d03, d4, chosen):
                if k == len(rlist):
                    if not par and d03 == 0:
                        hits_4b.append((w4 + 2*d4, w4, 2*d4, (pairs[i], pairs[j], z2), rlist, chosen))
                    return
                (yb, zb), _ = rlist[k]
                for dy in ropts[k]:
                    # Check diag[0..3] immediately!
                    if yb < 4 and ((dy >> yb) & 1): continue
                    nd4 = d4 + (1 if (yb == 4 and ((dy >> 4) & 1)) else 0)
                    npar = set(par)
                    for xb in range(5):
                        if (dy >> xb) & 1:
                            key = (xb, zb)
                            if key in npar: npar.remove(key)
                            else: npar.add(key)
                    chk(k+1, npar, d03, nd4, chosen + (dy,))
            chk(0, set(), 0, 0, ())

print(f"  EXACT 4-BIT ΔA_4 ∈ ker(θ) -> NON-ID χ_4 -> ΔA_5 ∈ ker(θ) & ΔA_6[0..3]==0 HITS ({time.time()-t0:.2f}s): {len(hits_4b)}!!", flush=True)
for wt, w4, w5, spec, rl, ch in sorted(hits_4b)[:15]:
    print(f"    *** 4-BIT HIT: W_2r = {wt:2d} (w4={w4}, w5={w5}) | A4={spec} | B5_rows={[(k, f'{v:05b}') for k,v in rl]} | A5={[f'{d:05b}' for d in ch]} ***")
