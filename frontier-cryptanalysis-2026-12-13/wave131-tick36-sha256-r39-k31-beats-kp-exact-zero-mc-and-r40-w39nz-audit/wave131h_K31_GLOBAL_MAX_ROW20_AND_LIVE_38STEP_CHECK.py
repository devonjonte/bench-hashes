import math, random
from collections import Counter
from fractions import Fraction
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import M32, s0, s1
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256

M = M32
rotr = lambda x, n: ((x >> n) | (x << (32 - n))) & M
rotl = lambda x, n: ((x << n) | (x >> (32 - n))) & M
S1 = lambda x: rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)
S0 = lambda x: rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)
ch = lambda x, y, z: (x & y) ^ ((~x & M) & z)
maj = lambda x, y, z: (x & y) ^ (x & z) ^ (y & z)

def global_max_row20(label, Z, Y, d19_pos_mask):
    """Exact global maximum of Pr_{z in 2^32}[(z&Z)==Z AND ds(z,Z) + ch(z^Z, y^Y, x) - ch(z, y, x) == T]
    over ALL 2^32 targets T = -(F17 - E17) AND all 64 (x_on_Z, y_on_Z) bins!
    Note: zr = Z | reads(Z) | Y has only <= 21 bits, so exact enumeration takes 0.5 seconds!"""
    rZ = rotl(S1(Z), 6) | rotl(S1(Z), 11) | rotl(S1(Z), 25)
    zr = Z | rZ | Y
    free_bits = [b for b in range(32) if ((zr & ~Z) >> b) & 1]
    print(f"\n=== {label}: Z={hex(Z)}, Y={hex(Y)}, |zr|={zr.bit_count()}, |free_zr|={len(free_bits)} ===", flush=True)
    # Enumerate ALL 2^{|free_zr|} values of z (with z&Z==Z) for each of the 4 distinct (x^y on Z) patterns!
    # Wait: ch(z^Z, y^Y, x) - ch(z, y, x):
    #   at b in Z: z goes 1->0, so Δch[b] = x[b] - y[b] in {-1, 0, +1}! Depends ONLY on x[b]-y[b] (independent of z!!)!
    #   HOLD EVERYTHING!! READ THAT LINE AGAIN!!
    #   At bit b in Z: z[b]=1, z'[b]=0 ALWAYS! So ch(z',y,x)[b] - ch(z,y,x)[b] = x[b] - y[b] — A CONSTANT INDEPENDENT OF z!!
    #   So shifting T by (x_on_Z - y_on_Z) just shifts the distribution of T!!
    #   At bit b in Y: y goes y[b] -> y[b]^1, so Δch[b] = z[b] * (y'[b] - y[b])!
    #   THEREFORE, the MAXIMUM over ALL targets T of Pr_z[ds(z,Z) + sum_{b in Y} z[b]*s_b == T'] is
    #   EXACTLY INDEPENDENT OF (x, y) on Z, and depends ONLY on the 2 signs of d19 on Y!!
    y_bits = [b for b in range(32) if (Y >> b) & 1]
    y_val = d19_pos_mask # bits where y=1 (so y'=0 -> -2^b)
    # Enumerate all 2^{|free_bits|} z values!
    cnt = Counter()
    # Fast bit-basis enumeration
    n_f = len(free_bits)
    # Precompute bit masks
    f_masks = [1 << b for b in free_bits]
    sz = S1(Z)
    # Wait: S1(z^Z) - S1(z) depends ONLY on S1(z) & S1(Z) (at most 9 bits!!), and Δch on Y depends ONLY on z & Y (2 bits!!)!
    # SO IT'S JUST A 11-BIT LINEAR MAP FROM 29 FREE BITS OF z — EXACT IN 0.002 SECONDS!!
    s1_bits = [b for b in range(32) if (sz >> b) & 1]
    # Build GF(2) image of (S1(z) & sz, z & Y) over all 29 bits of z not in Z!
    # Wait: z = Z | u where u ranges over ~Z (29 bits!).
    # Each bit i of u contributes a vector in GF(2)^{|s1_bits| + 2}!
    k = len(s1_bits) + len(y_bits)
    vecs = []
    for b in range(32):
        if (Z >> b) & 1: continue
        s1b = S1(1 << b)
        v = sum(((s1b >> s1_bits[i]) & 1) << i for i in range(len(s1_bits)))
        for j, yb in enumerate(y_bits):
            if b == yb: v |= 1 << (len(s1_bits) + j)
        vecs.append(v)
    # Base vector from z = Z
    s1Z_base = S1(Z)
    base_v = sum(((s1Z_base >> s1_bits[i]) & 1) << i for i in range(len(s1_bits)))
    # Basis of span(vecs)
    basis = []
    for v in vecs:
        x = v
        for bv in basis:
            hb = bv.bit_length() - 1
            if (x >> hb) & 1: x ^= bv
        if x: basis.append(x); basis.sort(reverse=True)
    rank = len(basis)
    mult = 1 << (29 - rank) # out of 2^32 total z (3 bits fixed by z&Z==Z, 29 free!)
    # Enumerate all 2^rank outputs in coset base_v + span(basis)!
    spans = [base_v]
    for bv in basis: spans += [x ^ bv for x in spans]
    for vec in spans:
        # ds(z, Z) = S1(Z) - 2*(S1(z) & S1(Z))
        ones = sum((1 << s1_bits[i]) for i in range(len(s1_bits)) if (vec >> i) & 1)
        dsz = (sz - 2 * ones) & M
        dchy = 0
        for j, yb in enumerate(y_bits):
            if (vec >> (len(s1_bits) + j)) & 1:
                dchy = (dchy + (-(1<<yb) if ((y_val>>yb)&1) else (1<<yb))) & M
        cnt[(dsz + dchy) & M] += mult
    assert sum(cnt.values()) == (1 << 29) # (1/8 of 2^32 since z&Z==Z!)
    top = cnt.most_common(6)
    mx = top[0][1]
    # Include the 1/2 semicircle A20[msb]==want_msb factor for direct comparison to Row 20!
    f_no_semi = Fraction(mx, 1 << 32)
    f_with_semi = f_no_semi * Fraction(1, 2)
    print(f"  |s1_bits|={len(s1_bits)} (rank={rank}/{k}): MAX Pr_z[Row 20 eq] = {f_no_semi} (2^{math.log2(float(f_no_semi)):.6f}) | × 1/2 (A20 msb) = 2^{math.log2(float(f_with_semi)):.6f}", flush=True)
    for tval, c in top[:4]:
        print(f"    T = -(F17-E17) + Δch_Z = {tval:#010x}: count={c}/2^32 ({Fraction(c,1<<32)} = 2^{math.log2(c/(1<<32)):.6f})", flush=True)

global_max_row20("K_P  (b=30, Z=0x03010000, d19=+2^5-2^19)", 0x03010000, 0x00080020, 0x00080000)
global_max_row20("K_31 (b=31, Z=0x06020000, d19=+2^6-2^20)", 0x06020000, 0x00100040, 0x00100000)
global_max_row20("K_31 (b=31, Z=0x06020000, d19=-2^6-2^20)", 0x06020000, 0x00100040, 0x00100040)
global_max_row20("K_31 (b=31, Z=0x06020000, d19=+2^6+2^20)", 0x06020000, 0x00100040, 0x00000000)
global_max_row20("K_31 (b=31, Z=0x05fe0000, d19=+2^6-2^20)", 0x05fe0000, 0x00100040, 0x00100000)
global_max_row20("K_31 (b=31, Z=0x0a020000, d19=+2^6-2^20)", 0x0a020000, 0x00100040, 0x00100000)
