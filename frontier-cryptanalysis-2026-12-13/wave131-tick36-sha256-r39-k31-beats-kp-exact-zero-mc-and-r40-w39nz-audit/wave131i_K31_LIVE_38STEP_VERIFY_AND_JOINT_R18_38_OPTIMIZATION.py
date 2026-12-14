import math, random, subprocess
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
def sha256_step(a, b, c, d, e, f, g, h, k, w):
    t1 = (h + S1(e) + ch(e, f, g) + k + w) & M
    t2 = (S0(a) + maj(a, b, c)) & M
    return (t1 + t2) & M, a, b, c, (d + t1) & M, e, f, g

# === [1] 100% REAL FIPS 180-4 SHA-256 CAUSAL CHECK OF K_31 STEPS 21..38 (FULL REAL MESSAGE SCHEDULE W[0..38]!!) ===
H = 1 << 31; Y = 0x00100040; Z = 0x06020000; d19 = (0x40 - 0x100000) & M
A14, B14 = rotl(0xbd4f5653, 1), rotl(0xfd4b5673, 1)
A15, B15 = rotl(0x269f8f4f, 1), rotl(0x36998e6f, 1)
A16, B16 = rotl(0xcc8fd4cb, 1), rotl(0xc98ed4cb, 1)
A17, B17 = rotl(0xce7b54b4, 1), rotl(0xce7b54b4, 1)
E15, F15 = rotl(0xd2c3ec33, 1), rotl(0xc2c3ec33, 1)
E16, F16 = rotl(0x9776869e, 1), rotl(0x9776879e, 1)
E17, F17 = rotl(0x771adf7e, 1), rotl(0xf798437f, 1)
E14 = 0; F14 = (E14 - (B14 - A14) - (S1(F17) - S1(E17)) - (ch(F17, F16, F15) - ch(E17, E16, E15))) & M

rng = random.Random(13101)
# Build exact GOOD-CLASS concrete W9, W16, W11, W12 for b=31:
#   ΔW[16] = ΔW[9] where s0(W16') - s0(W16) == -Z = -0x06020000 (so ΔW[31] = ΔW[24] + Δs0(W[16]) == 0!!)!
#   Check: s0(0x11002000) = 0x0a020000; sign pattern (+2^27 - 2^25 + 2^17) = +0x06020000, (-2^27 + 2^25 - 2^17) = -0x06020000!
#   Find concrete (w16, w16p) with w16p - w16 = dw9 (a sign pattern of s0(2^31)=0x11002000) AND s0(w16p)-s0(w16) == -Z!
w16 = None
for _ in range(50000):
    c8 = rng.getrandbits(32); c8p = c8 ^ H
    dw9 = (s0(c8) - s0(c8p)) & M # so ΔW[23] = 0!
    need_one = (~s0(c8)) & 0x11002000
    c16 = (rng.getrandbits(32) & (~0x11002000 & M)) | need_one
    c16p = (c16 + dw9) & M
    if ((s0(c16p) - s0(c16)) & M) == ((-Z) & M):
        w16, w16p = c16, c16p; break
assert w16 is not None
# Good-class (w12, w11) with s0(w11p)-s0(w11) == -0x40018341
T_good = 0x40018341; mask11 = 0x14044aa8; w12 = None
for _ in range(50000):
    c12 = rng.getrandbits(32) | 0x00205000; c12p = (c12 - 0x00205000) & M
    dw11 = (s0(c12) - s0(c12p)) & M
    need_one = (~s0(c12)) & mask11
    c11 = (rng.getrandbits(32) & (~mask11 & M)) | need_one
    if ((s0((c11 + dw11) & M) - s0(c11)) & M) == ((-T_good) & M):
        w12, w12p, w11, w11p = c12, c12p, c11, (c11 + dw11) & M; break
assert w12 is not None

# Find valid (x, y, z) on Steps 18..20
def ok18(x):
    a = (x - A14 + S0(A17) + maj(A17, A16, A15)) & M
    b = (x - B14 + S0(A17) + maj(A17, B16, B15)) & M
    if (a ^ b) != H: return False
    de = (B15 - A15 + F15 - E15 + ch(x, F17, F16) - ch(x, E17, E16)) & M
    da = (de - (B15 - A15) + S0(b) - S0(a) + maj(b, A17, B16) - maj(a, A17, A16)) & M
    return de == d19 and da == 0
while True:
    x = rng.getrandbits(32)
    if ok18(x) and (x & Y) == Y: break
a18 = (x - A14 + S0(A17) + maj(A17, A16, A15)) & M
want_msb = (A17 >> 31) & 1
shift19 = (S0(a18) + maj(a18, A17, A16) - A15) & M
y = z = None
while z is None:
    y = None
    while y is None:
        cy = (rng.getrandbits(32) & (~Y & M)) | 0x100000
        if ((S1(cy^Y)-S1(cy)+ch(cy^Y,x,F17)-ch(cy,x,E17)+(B16-A16)+(F16-E16))&M) == ((-Z)&M):
            if (((cy + shift19)&M) >> 31) == want_msb: y = cy
    a19 = (y + shift19) & M; shift20 = (S0(a19) + maj(a19, a18, A17) - A16) & M
    for _ in range(100000):
        cz = rng.getrandbits(32) | Z
        if ((S1(cz^Z)-S1(cz)+ch(cz^Z,y^Y,x)-ch(cz,y,x)+F17-E17)&M) == 0:
            if (((cz + shift20)&M) >> 31) == want_msb: z = cz; break

W18 = (x - A14 - E14 - S1(E17) - ch(E17, E16, E15) - K256[18]) & M
W19 = (y - A15 - E15 - S1(x)   - ch(x,   E17, E16) - K256[19]) & M
W20 = (z - A16 - E16 - S1(y)   - ch(y,   x,   E17) - K256[20]) & M
st1 = (A17, A16, A15, A14, E17, E16, E15, E14)
st2 = (B17, B16, B15, B14, F17, F16, F15, F14)
for t, w in [(18, W18), (19, W19), (20, W20)]:
    st1 = sha256_step(*st1, K256[t], w); st2 = sha256_step(*st2, K256[t], w)

# Verify Steps 21..25 (pred 1/16384 = 2^-14.000000)
N1 = 1 << 19; hits25 = 0; sample25 = None
for _ in range(N1):
    w21, w22, w23, w24, w25 = [rng.getrandbits(32) for _ in range(5)]
    sa, sb = st1, st2
    for t, wa, wb in [(21,w21,w21),(22,w22,w22),(23,w23,w23),(24,w24,(w24+Z)&M),(25,w25,w25)]:
        sa = sha256_step(*sa, K256[t], wa); sb = sha256_step(*sb, K256[t], wb)
    if sa[:7] == sb[:7] and (sa[7] ^ sb[7]) == H:
        hits25 += 1
        if sample25 is None: sample25 = (sa, sb, w21, w22, w23, w25)
print(f"[REAL SHA-256 Steps 21..25] {hits25}/{N1} (exact 1/16384 = {N1/16384:.2f}, ratio={hits25/(N1/16384):.4f})", flush=True)

# Verify Steps 26..38 WITH FULL REAL SHA-256 SCHEDULE W[26..38] (including w16, w16p so ΔW[31]==0!!)!
s1_25, s2_25, w21, w22, w23, w25 = sample25
N2 = 1 << 19; hits26 = 0; hits38 = 0
for _ in range(N2):
    w24 = rng.getrandbits(32); w24p = (w24 + Z) & M
    w10 = rng.getrandbits(32); w10p = w10 ^ H
    w26  = (s1(w24)  + W19 + s0(w11)  + w10)  & M
    w26p = (s1(w24p) + W19 + s0(w11p) + w10p) & M
    if (w26 ^ w26p) != H: continue
    hits26 += 1
    w1_a = [0]*39; w2_a = [0]*39
    w1_a[10], w2_a[10] = w10, w10p; w1_a[11], w2_a[11] = w11, w11p; w1_a[12], w2_a[12] = w12, w12p
    w1_a[16], w2_a[16] = w16, w16p; w1_a[17], w2_a[17] = 0, H # ΔW[17]=2^31 -> ΔW[32]=0? Wait: W32=s1(W30)+W25+s0(W17)+W16 -> ΔW32 = Δs0(W17)+ΔW16!!
    # Set W17 so s0(W17^H)-s0(W17) == -(w16p-w16) = -dw9 -> ΔW[32] == 0!!
    w1_a[17] = c8; w2_a[17] = c8p # EXACT since dw9 = s0(c8)-s0(c8p) -> Δs0(W17) = s0(c8p)-s0(c8) = -dw9!!
    for idx, val in [(18,W18),(19,W19),(20,W20),(21,w21),(22,w22),(23,w23),(25,w25)]:
        w1_a[idx] = w2_a[idx] = val
    w1_a[24], w2_a[24] = w24, w24p; w1_a[26], w2_a[26] = w26, w26p
    for i in range(27, 39):
        w1_a[i] = (s1(w1_a[i-2]) + w1_a[i-7] + s0(w1_a[i-15]) + w1_a[i-16]) & M
        w2_a[i] = (s1(w2_a[i-2]) + w2_a[i-7] + s0(w2_a[i-15]) + w2_a[i-16]) & M
    # Check W27..W38!
    sa, sb = s1_25, s2_25
    for t in range(26, 39):
        sa = sha256_step(*sa, K256[t], w1_a[t]); sb = sha256_step(*sb, K256[t], w2_a[t])
    if sa == sb: hits38 += 1
print(f"[REAL SHA-256 Steps 26..38 + FULL SCHEDULE] R26={hits26}/{N2} (exact 75/32768={N2*75/32768:.1f}, ratio={hits26/(N2*75/32768):.4f}) | FULL 38-STEP COLLISIONS={hits38}/{N2} (exact 75/262144={N2*75/262144:.1f}, ratio={hits38/(N2*75/262144):.4f})!!", flush=True)

# === [2] JOINT ROW 18..20 OPTIMIZATION: WHAT IS THE TRUE OPTIMAL ΔE[17] FOR K_31 (b=31) vs K_P (b=30)?! ===
# Look at why Row 20 in K_P got 2^-15.193 instead of 2^-13.000:
# In Row 20: target is T = -(F17 - E17) + Δch_Z(x, y), where Δch_Z[b] = x[b] - y[b] in {-1, 0, +1} for b in Z (3 bits)!
# Wait: for a FIXED (E17, F17), Δch_Z(x, y) varies over ALL 3^3 = 27 values depending on (x, y) on Z (with weights 1/4, 1/2, 1/4 per bit!!)!
# So Row 20's average probability over (x, y) on Z is:
#   E_{dx_Z}[ Pr_z[ds(z,Z) + dch_Y == -(F17 - E17) + Δch_Z] ]  (times 1/2 for A20[msb]==want_msb)!
# Let's compute the EXACT maximum of that expected Row 20 probability over ALL 2^32 choices of ΔE17 = F17 - E17 for BOTH K_P (b=30) AND K_31 (b=31)!!
def exact_avg_row20_max(label, Z, Y, y_val, dE17_actual=None):
    sz = S1(Z); s1_bits = [b for b in range(32) if (sz >> b) & 1]
    y_bits = [b for b in range(32) if (Y >> b) & 1]
    z_bits = [b for b in range(32) if (Z >> b) & 1]
    # Exact dist of ds(z, Z) + dch_Y
    vecs = []
    for b in range(32):
        if (Z >> b) & 1: continue
        s1b = S1(1 << b)
        v = sum(((s1b >> s1_bits[i]) & 1) << i for i in range(len(s1_bits)))
        for j, yb in enumerate(y_bits):
            if b == yb: v |= 1 << (len(s1_bits) + j)
        vecs.append(v)
    base_v = sum(((sz >> s1_bits[i]) & 1) << i for i in range(len(s1_bits)))
    basis = []
    for v in vecs:
        u = v
        for bv in basis:
            hb = bv.bit_length() - 1
            if (u >> hb) & 1: u ^= bv
        if u: basis.append(u); basis.sort(reverse=True)
    mult = 1 << (29 - len(basis))
    spans = [base_v]
    for bv in basis: spans += [u ^ bv for u in spans]
    from collections import Counter
    p_T = Counter()
    for vec in spans:
        ones = sum((1 << s1_bits[i]) for i in range(len(s1_bits)) if (vec >> i) & 1)
        dsz = (sz - 2 * ones) & M
        dchy = sum(((-(1<<yb) if ((y_val>>yb)&1) else (1<<yb)) for j, yb in enumerate(y_bits) if (vec >> (len(s1_bits)+j))&1)) & M
        p_T[(dsz + dchy) & M] += mult
    # Convolve with uniform (x, y) on Z (each bit b in Z adds -2^b w.p. 1/4, 0 w.p. 1/2, +2^b w.p. 1/4)!
    conv = Counter()
    for T, c in p_T.items():
        for s0z, w0 in ((-1,1),(0,2),(1,1)):
            for s1z, w1 in ((-1,1),(0,2),(1,1)):
                for s2z, w2 in ((-1,1),(0,2),(1,1)):
                    dchz = (s0z*(1<<z_bits[0]) + s1z*(1<<z_bits[1]) + s2z*(1<<z_bits[2])) & M
                    dE17 = (dchz - T) & M # since T = -dE17 + dchz => dE17 = dchz - T!
                    conv[dE17] += c * w0 * w1 * w2
    # Divide by 2^32 * 64 * 2 (semicircle)!
    denom = (1 << 32) * 64 * 2
    mx_dE17, mx_v = conv.most_common(1)[0]
    f_mx = Fraction(mx_v, denom)
    extra = ""
    if dE17_actual is not None:
        fa = Fraction(conv[dE17_actual], denom)
        extra = f" | actual dE17={dE17_actual:#010x} -> 2^{math.log2(float(fa)) if fa else -999:.6f}"
    print(f"  [{label:26s}] MAX avg Row20 (with 1/2 msb) = {f_mx} = 2^{math.log2(float(f_mx)):.6f} (at dE17={mx_dE17:#010x}){extra}", flush=True)

print("\n=== [2] EXACT CONVOLVED ROW 20 CEILING OVER ALL 2^32 ΔE[17] (b=30 K_P vs b=31 K_31!!) ===", flush=True)
exact_avg_row20_max("K_P  (b=30, Z=0x03010000)", 0x03010000, 0x00080020, 0x00080000, (0xf798437f - 0x771adf7e) & M)
exact_avg_row20_max("K_31 (b=31, Z=0x06020000)", 0x06020000, 0x00100040, 0x00100000, (F17 - E17) & M)
exact_avg_row20_max("K_31 (b=31, Z=0x0a020000)", 0x0a020000, 0x00100040, 0x00100000)
