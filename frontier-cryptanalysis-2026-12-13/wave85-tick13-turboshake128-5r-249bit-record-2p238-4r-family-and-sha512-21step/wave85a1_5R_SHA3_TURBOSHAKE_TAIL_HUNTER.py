import time, itertools, subprocess, json

RHO = [
    [0, 36, 3, 41, 18],
    [1, 44, 10, 45, 2],
    [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56],
    [27, 20, 39, 8, 14],
]
M64 = (1 << 64) - 1
def rol64(x, r): r %= 64; return ((x << r) | (x >> (64 - r))) & M64 if r else x

def chi5(x):
    o = 0
    for i in range(5):
        o |= (((x>>i)&1) ^ ((1^((x>>((i+1)%5))&1)) & ((x>>((i+2)%5))&1))) << i
    return o

DDT = [[0]*32 for _ in range(32)]
for dx in range(32):
    for x in range(32):
        DDT[dx][chi5(x) ^ chi5(x ^ dx)] += 1

# Exact probability of Row-0 chi5 output having bits 0..3 == 0 (i.e., dy in {0, 16}!)
# For each dx in 0..31: P_dig0(dx) = (DDT[dx][0] + DDT[dx][16]) / 32!
P_DIG0_CNT = [DDT[dx][0] + DDT[dx][16] for dx in range(32)]
VALID_ROW0 = [dx for dx in range(32) if P_DIG0_CNT[dx] > 0]
W_DIG0 = [None if c == 0 else (5 - (c.bit_length() - 1)) for c in P_DIG0_CNT]
print("VALID_ROW0 (10/32):", [(dx, W_DIG0[dx]) for dx in VALID_ROW0])

def L_state(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    B = [0]*25
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5
            B[bx + 5*by] = rol64(A[x + 5*y] ^ D[x], RHO[x][y])
    return B

def eval_row0_dig0_cost(B5):
    # Check all 64 slices of Row 0 of B5 (lanes 0..4)!
    w0, w1, w2, w3, w4 = B5[0], B5[1], B5[2], B5[3], B5[4]
    nz = w0 | w1 | w2 | w3 | w4
    cost = 0; bad = 0
    while nz:
        z = (nz & -nz).bit_length() - 1
        nz ^= (1 << z)
        dx = ((w0>>z)&1) | (((w1>>z)&1)<<1) | (((w2>>z)&1)<<2) | (((w3>>z)&1)<<3) | (((w4>>z)&1)<<4)
        w = W_DIG0[dx]
        if w is None: bad += 1
        else: cost += w
    return bad, cost

# 1. EXHAUSTIVE CHECK OF ALL 50 2-BIT ker(theta) ΔA_3 PATTERNS (800 chi_3 branches)!
print("\n=== 1. EXHAUSTIVE CHECK: ALL 50 2-BIT ker(theta) ΔA_3 -> ΔB_4 -> χ_3 -> ΔA_4 -> L -> ΔB_5 (5r COLLISION!) ===")
best2 = (999, 999, None)
hits2 = []
for x in range(5):
    for y1, y2 in itertools.combinations(range(5), 2):
        # ΔA_3 has 2 bits at (x, y1, z=0) and (x, y2, z=0)
        # Under pi(rho): bx1=y1, by1=(2x+3y1)%5, z1=RHO[x][y1]; bx2=y2, by2=(2x+3y2)%5, z2=RHO[x][y2]
        bx1, by1, z1 = y1, (2*x + 3*y1) % 5, RHO[x][y1]
        bx2, by2, z2 = y2, (2*x + 3*y2) % 5, RHO[x][y2]
        # Valid chi5 outputs for single bit at bx: dx = 1<<bx has 4 outputs of DDT=8 (w=2 each!):
        #   dy = (1<<bx) ^ (m1 << ((bx+3)%5)) ^ (m2 << ((bx+4)%5)) for m1,m2 in {0,1}
        outs1 = [dy for dy in range(32) if DDT[1<<bx1][dy] > 0]
        outs2 = [dy for dy in range(32) if DDT[1<<bx2][dy] > 0]
        # Note: by1 != by2 always when y1 != y2 since 3*(y1-y2) != 0 mod 5!
        assert by1 != by2
        for dy1 in outs1:
            for dy2 in outs2:
                A4 = [0]*25
                for l in range(5):
                    if (dy1>>l)&1: A4[5*by1 + l] ^= (1 << z1)
                    if (dy2>>l)&1: A4[5*by2 + l] ^= (1 << z2)
                B5 = L_state(A4)
                bad, c_r4 = eval_row0_dig0_cost(B5)
                c_r3 = (5 - (DDT[1<<bx1][dy1].bit_length()-1)) + (5 - (DDT[1<<bx2][dy2].bit_length()-1))
                tot = c_r3 + c_r4
                if bad == 0:
                    hits2.append((tot, c_r3, c_r4, (x, y1, y2, dy1, dy2)))
                if (bad, tot) < (best2[0], best2[1]):
                    best2 = (bad, tot, (x, y1, y2, dy1, dy2, c_r3, c_r4))
print(f"  2-bit ker(theta) ΔA_3: ZERO-FORBIDDEN-SLICE 5r COLLISION HITS = {len(hits2)} / 800!")
if hits2:
    hits2.sort()
    for h in hits2[:10]: print("   *** HIT:", h)
else:
    print("  Best 2-bit (min forbidden slices, cost):", best2)

# 2. EXHAUSTIVE CHECK OF ALL 139 8-BIT RHO-CYCLES (L=4) + ALL 8 6-BIT RHO-CYCLES!
#    Wait: ALSO check ANY 4-bit ker(theta) ΔA_3 (two 2-bit columns, e.g., where A4 cancels theta parity -> B5 stays in ker(theta)!!)!
print("\n=== 2. CHECKING ALL 2-COLUMN (4-BIT) ker(theta) ΔA_3 WHERE ΔA_4 IS ALSO IN ker(theta) (ZERO θ DIFFUSION IN R_4!!) ===")
# WAIT A SECOND!! If ΔA_4 is IN ker(theta), then ΔB_5 = pi(rho(ΔA_4)) ONLY HAS WEIGHT hw(ΔA_4) (4..12 bits!),
# AND EVERY SINGLE ROW-0 BIT OF ΔB_5 COMES ONLY FROM THE MAIN DIAGONAL (x==y) OF ΔA_4!!
# Even better: if ΔA_4 is IN ker(theta) AND HAS ZERO BITS ON THE MAIN DIAGONAL (x==y) EXCEPT LANE (4,4) ->
# THEN ΔB_5 ROW-0 HAS ZERO BITS ON LANES 0..3 -> 100.000000% (W_r4 == 0!!) 5-ROUND FULL 256/256-BIT COLLISION!!
# WAIT A MINUTE!! CHECK THAT!!
# For ANY ΔA_4 in ker(theta):
#   Main diagonal of ΔA_4 is (0,0), (1,1), (2,2), (3,3), (4,4), which pi(rho) maps to Row 0 Lanes 0, 1, 2, 3, 4 of B_5!
#   So if ΔA_4 in ker(theta) has ZERO bits on (0,0), (1,1), (2,2), (3,3) (ANY bits on (4,4) are OK — Lane 4!!),
#   then ΔB_5 Row 0 ONLY has Lane 4 active -> W_r4 == 0 (or 1-2 bits per Lane-4 bit!!), PROBABILITY ~ 2^{-4} TO 2^{-12}!!

# Let's build a TINY exact SAT query over ΔB_4 -> χ_3 -> ΔA_4 -> L -> ΔB_5 (VALID_ROW0_DIG0!) minimizing W(R_3) + W(R_4)
# WITH ΔA_3 = L^{-1}(ΔB_4) IN ker(theta) AND hw(ΔB_4) in {2, 4, 6, 8}!!
# Even simpler: check ALL single-slice & 2-slice 4-bit ker(theta) ΔA_3 -> ΔA_4 in ker(theta) in pure Python FIRST (takes 0.5s!)!
# Map each single bit (x, y, z=0) of ΔA_3 to its 4 possible χ_3 output masks (at slice RHO[x][y], row by=(2x+3y)%5):
col_pairs = []
for x in range(5):
    for y1, y2 in itertools.combinations(range(5), 2):
        bx1, by1, z1 = y1, (2*x+3*y1)%5, RHO[x][y1]
        bx2, by2, z2 = y2, (2*x+3*y2)%5, RHO[x][y2]
        # Collect all 16 (A4_col_parity_profile, A4_bits) pairs
        branches = []
        for dy1 in [d for d in range(32) if DDT[1<<bx1][d] > 0]:
            for dy2 in [d for d in range(32) if DDT[1<<bx2][d] > 0]:
                # Active bits in A4: (l, by1, z1) for l in dy1, (l, by2, z2) for l in dy2
                bits = set()
                for l in range(5):
                    if (dy1>>l)&1: bits.add((l, by1, z1))
                    if (dy2>>l)&1: bits.add((l, by2, z2))
                branches.append((dy1, dy2, bits))
        col_pairs.append((x, y1, y2, branches))

# Can TWO 2-bit columns (at shift dz in 0..63) combine so ΔA_4 is IN ker(theta) (every (col, z) has EVEN parity)?!
# That requires each (col, z) parity of pair1 to match pair2 shifted by dz!
ker4_hits = []
# Pre-index pair1 by canonicalized col-parity signature (shift min z to 0)!
sig_map = {}
for idx, (x, y1, y2, branches) in enumerate(col_pairs):
    for bi, (dy1, dy2, bits) in enumerate(branches):
        # Compute col-parity set P = {(col, z) with odd count}
        P = set()
        for c, r, z in bits:
            if (c, z) in P: P.remove((c, z))
            else: P.add((c, z))
        if not P:
            # ALREADY in ker(theta) with just 2 bits?!
            A4 = [0]*25
            for c, r, z in bits: A4[c + 5*r] ^= (1 << z)
            bad, cr4 = eval_row0_dig0_cost(L_state(A4))
            print(f"  WOW! 2-bit ΔA_3 -> ΔA_4 in ker(theta)! (x={x},y={y1},{y2}) bad={bad}, cr4={cr4}")
            continue
        # Canonicalize P over all 64 cyclic z-shifts? Just key by (len(P), sorted cols) and test shifts!
        z_ref = min(z for _, z in P)
        # Actually store for each (c0, z0) in P the shifted set so we find exact matches in O(1)!
        # Wait: smallest (c, z) in shifted P: just normalize by subtracting z of the FIRST bit in min-col!
        min_c = min(c for c, _ in P)
        for z0 in [z for c, z in P if c == min_c]:
            norm = frozenset((c, (z - z0) % 64) for c, z in P)
            sig_map.setdefault(norm, []).append((idx, bi, z0, bits))

print(f"  Built ker(theta) parity table over 800 2-bit branches ({len(sig_map)} distinct signatures)!")
for norm, items in sig_map.items():
    if len(items) < 2: continue
    for i in range(len(items)):
        idx1, bi1, z01, bits1 = items[i]
        for j in range(i, len(items)):
            idx2, bi2, z02, bits2 = items[j]
            dz = (z01 - z02) % 64
            if idx1 == idx2 and dz == 0: continue
            # Check that ΔA_3 pairs don't collide on the exact same row/slice in B_4 (or even if they do, verify!)
            x1, y1a, y1b, _ = col_pairs[idx1]
            x2, y2a, y2b, _ = col_pairs[idx2]
            # Build exact ΔA_3 and ΔB_4 = L(ΔA_3), ΔA_4 = bits1 ^ (bits2 shifted by dz)
            A3 = [0]*25
            A3[x1 + 5*y1a] ^= 1; A3[x1 + 5*y1b] ^= 1
            A3[x2 + 5*y2a] ^= (1 << dz); A3[x2 + 5*y2b] ^= (1 << dz)
            hw3 = sum(bin(w).count("1") for w in A3)
            if hw3 != 4: continue
            B4 = L_state(A3)
            A4 = [0]*25
            for c, r, z in bits1: A4[c + 5*r] ^= (1 << z)
            for c, r, z in bits2: A4[c + 5*r] ^= (1 << ((z + dz) % 64))
            # Verify DDT(B4 -> A4) > 0 and compute exact c_r3!
            c_r3 = 0; ok_ddt = True
            for y in range(5):
                b0,b1,b2,b3,b4 = B4[5*y:5*y+5]; a0,a1,a2,a3,a4 = A4[5*y:5*y+5]
                nz = b0|b1|b2|b3|b4|a0|a1|a2|a3|a4
                while nz:
                    z = (nz & -nz).bit_length()-1; nz ^= (1<<z)
                    dx = ((b0>>z)&1)|(((b1>>z)&1)<<1)|(((b2>>z)&1)<<2)|(((b3>>z)&1)<<3)|(((b4>>z)&1)<<4)
                    dy = ((a0>>z)&1)|(((a1>>z)&1)<<1)|(((a2>>z)&1)<<2)|(((a3>>z)&1)<<3)|(((a4>>z)&1)<<4)
                    if DDT[dx][dy] == 0: ok_ddt = False; break
                    c_r3 += 5 - (DDT[dx][dy].bit_length() - 1)
                if not ok_ddt: break
            if not ok_ddt: continue
            B5 = L_state(A4)
            bad, c_r4 = eval_row0_dig0_cost(B5)
            if bad == 0:
                ker4_hits.append((c_r3 + c_r4, c_r3, c_r4, sum(bin(w).count("1") for w in A4), (x1,y1a,y1b, x2,y2a,y2b, dz), A3, A4))

ker4_hits.sort(key=lambda t: t[0])
print(f"\n  *** 4-BIT ker(theta) ΔA_3 -> ker(theta) ΔA_4 -> 0-FORBIDDEN-SLICE 5r FULL COLLISION HITS: {len(ker4_hits)}!! ***")
for h in ker4_hits[:15]:
    tot, cr3, cr4, hwa4, desc, A3, A4 = h
    print(f"    *** 5r FULL COLLISION TRAIL! W(R3+R4) = {tot:2d} (W_R3={cr3}, W_R4={cr4}!!) | hw(A3)=4, hw(A4)={hwa4} | desc={desc} ***")
if ker4_hits:
    top = []
    for tot, cr3, cr4, hwa4, desc, A3, A4 in ker4_hits[:20]:
        top.append({"W_tot": tot, "W_R3": cr3, "W_R4": cr4, "hw_A4": hwa4, "desc": list(desc), "A3": A3, "A4": A4})
    json.dump(top, open("/home/devon/overnight_bt/wave85a1_5r_ker4_trails.json", "w"), indent=2)
