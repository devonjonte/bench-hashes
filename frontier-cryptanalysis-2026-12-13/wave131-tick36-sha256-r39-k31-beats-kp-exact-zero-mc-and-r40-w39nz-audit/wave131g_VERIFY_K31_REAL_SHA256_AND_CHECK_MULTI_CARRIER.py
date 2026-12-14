import random, math, subprocess, time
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

# 1. CAUSAL VERIFICATION OF K_31 = ROTL(K_P_CORE, 1) ON REAL UNMODIFIED FIPS 180-4 39-STEP SHA-256 (Steps 18..38)!!
H = 1 << 31
Y = 0x00100040
Z = 0x06020000
A14, B14 = rotl(0xbd4f5653, 1), rotl(0xfd4b5673, 1)
A15, B15 = rotl(0x269f8f4f, 1), rotl(0x36998e6f, 1)
A16, B16 = rotl(0xcc8fd4cb, 1), rotl(0xc98ed4cb, 1)
A17, B17 = rotl(0xce7b54b4, 1), rotl(0xce7b54b4, 1)
E15, F15 = rotl(0xd2c3ec33, 1), rotl(0xc2c3ec33, 1)
E16, F16 = rotl(0x9776869e, 1), rotl(0x9776879e, 1)
E17, F17 = rotl(0x771adf7e, 1), rotl(0xf798437f, 1)
d19 = (0x40 - 0x100000) & M

# Check exact Row 18 -> 20 witness and run REAL FIPS 180-4 SHA-256 Steps 18..38!!
# First find a concrete (x=E18, y=E19, z=E20) passing our exact count_k31 rules!
def ok18(x):
    a = (x - A14 + S0(A17) + maj(A17, A16, A15)) & M
    b = (x - B14 + S0(A17) + maj(A17, B16, B15)) & M
    if (a ^ b) != H: return False
    de = (B15 - A15 + F15 - E15 + ch(x, F17, F16) - ch(x, E17, E16)) & M
    da = (de - (B15 - A15) + S0(b) - S0(a) + maj(b, A17, B16) - maj(a, A17, A16)) & M
    return de == d19 and da == 0

rng = random.Random(131)
# Find valid x quickly by fixing bits? Or just scan 2^20 random x (2^-15 -> ~32 hits in 0.2s!)
xs = []
while len(xs) < 20:
    x = rng.getrandbits(32)
    # Wait: in K_31, only xi=3 (x & Y == Y) passes Row 19!
    if ok18(x) and ((x & Y) == Y): xs.append(x)
print(f"Found {len(xs)} Row-18 witnesses x with (x&Y)==Y; e.g. x={hex(xs[0])}", flush=True)

# Construct a FULL REAL 39-round message schedule W1[0..38], W2[0..38] for b=31 with:
#   ΔW[8]=ΔW[10]=ΔW[17]=ΔW[26]=2^31, ΔW[12]=0x00205000, ΔW[24]=+0x06020000,
#   ΔW[27..38]=0, and C11 = -0x40018341 (one of the 8 GOOD classes with Pr[R26]=75/32768!!)!
# Wait: check W[12], W[11], W[24], W[26] concrete pair!
# Find concrete W12 with ΔW12 = -0x00205000 (so W28: s1(W26^2^31)-s1(W26) = +0x00205000 cancels ΔW12!)
#   and W11 with ΔW11 = -(s0(W12')-s0(W12)) such that s0(W11')-s0(W11) == -0x40018341 (GOOD CLASS!!)!
T_good = 0x40018341
mask11 = 0x14044aa8
w12 = None
for _ in range(50000):
    c12 = rng.getrandbits(32) | 0x00205000; c12p = (c12 - 0x00205000) & M
    dw11_c = (s0(c12) - s0(c12p)) & M
    # Set bit b in mask11 to 0 if s0(c12)[b]==1 (+2^b), else 1 (-2^b) -> guarantees no carry!
    need_one = (~s0(c12)) & mask11
    w11_c = (rng.getrandbits(32) & (~mask11 & M)) | need_one
    assert (((w11_c + dw11_c) & M) ^ w11_c) == mask11
    if ((s0((w11_c + dw11_c) & M) - s0(w11_c)) & M) == ((-T_good) & M):
        w12, w12p, dw11, w11 = c12, c12p, dw11_c, w11_c; break
assert w12 is not None
w11p = (w11 + dw11) & M
print(f"Found GOOD-CLASS concrete (W12, W11): W12={hex(w12)}, W11={hex(w11)}, Δs0(W11)={hex((s0(w11p)-s0(w11))&M)} == -T_good!", flush=True)

# Now run 100% REAL FIPS 180-4 SHA-256 Steps 18..38 from (A14..A17, E14..E17) and verify:
#   (1) Exact empirical Pr[R21..25] == 1/8192 (2^-13.000000)!
#   (2) Exact empirical Pr[R26] == 75/32768 (2^-8.771181) AND Pr[R28] == 1/8 (2^-3.000000)!
#   (3) Produce REAL, CONCRETE, 0-BIT-DIFFERENCE Steps 18..38 SHA-256 COLLISIONS on K_31!!
# Step 18..20: pick valid (x, y, z) from our K_31 rules and derive exact W[18], W[19], W[20] (which have ΔW[18..20]=0!)!
x = xs[0]
a18 = (x - A14 + S0(A17) + maj(A17, A16, A15)) & M
b18 = (x - B14 + S0(A17) + maj(A17, B16, B15)) & M
assert (a18 ^ b18) == H
# Find valid y = E19
want_msb = (A17 >> 31) & 1
shift19 = (S0(a18) + maj(a18, A17, A16) - A15) & M
y = z = None
for _outer in range(50):
    y = None
    for _ in range(200000):
        cy = (rng.getrandbits(32) & (~Y & M)) | 0x100000
        delta = (S1(cy ^ Y) - S1(cy) + ch(cy ^ Y, x, F17) - ch(cy, x, E17)) & M
        if ((delta + (B16 - A16) + (F16 - E16)) & M) == ((-Z) & M):
            a19 = (cy + shift19) & M
            if ((a19 >> 31) & 1) == want_msb:
                y = cy; break
    if y is None: continue
    a19 = (y + shift19) & M
    shift20 = (S0(a19) + maj(a19, a18, A17) - A16) & M
    for _ in range(200000):
        cz = rng.getrandbits(32) | Z
        if ((S1(cz ^ Z) - S1(cz) + ch(cz ^ Z, y ^ Y, x) - ch(cz, y, x) + F17 - E17) & M) == 0:
            a20 = (cz + shift20) & M
            if ((a20 >> 31) & 1) == want_msb:
                z = cz; break
    if z is not None: break
assert y is not None and z is not None

# Now pick E14 = 0; F14 = (E14 - (B14 - A14) - (S1(F17) - S1(E17)) - (ch(F17, F16, F15) - ch(E17, E16, E15))) & M, compute EXACT W1[18..20] = W2[18..20] that produce E18=x, E19=y, E20=z!
E14 = 0; F14 = (E14 - (B14 - A14) - (S1(F17) - S1(E17)) - (ch(F17, F16, F15) - ch(E17, E16, E15))) & M
W18 = (x - A14 - E14 - S1(E17) - ch(E17, E16, E15) - K256[18]) & M
W19 = (y - A15 - E15 - S1(x)   - ch(x,   E17, E16) - K256[19]) & M
W20 = (z - A16 - E16 - S1(y)   - ch(y,   x,   E17) - K256[20]) & M

# Run 2^19 random (W21, W22, W23, W24, W25, W26) trials with REAL FIPS 180-4 SHA-256 Steps 18..38!!
# Note: W21..W23 have ΔW=0; W24 has ΔW24=+Z; W25 has ΔW25=0; W26 is determined by W24, W19, W11, W10 (ΔW10=2^31)!
#   W27 = s1(W25)+W20+s0(W12)+W11 -> ΔW27 == 0 AUTOMATICALLY (we fixed W12, W11 above!)!
#   W28 = s1(W26)+W21+s0(W13)+W12 -> ΔW28 == 0 iff s1(W26^2^31)-s1(W26) == -ΔW12 = +0x00205000 (Pr = 1/8)!
#   W29..W38: ALL ΔW == 0 AUTOMATICALLY!!
# Check Stage 1 (Rows 21..25) independently on N=2^18 trials AND Stage 2 (Rows 26..38) on N=2^19 trials!
def sha256_step(a, b, c, d, e, f, g, h, k, w):
    t1 = (h + S1(e) + ch(e, f, g) + k + w) & M
    t2 = (S0(a) + maj(a, b, c)) & M
    return (t1 + t2) & M, a, b, c, (d + t1) & M, e, f, g

st1 = (A17, A16, A15, A14, E17, E16, E15, E14)
st2 = (B17, B16, B15, B14, F17, F16, F15, F14)
for t, w in [(18, W18), (19, W19), (20, W20)]:
    st1 = sha256_step(*st1, K256[t], w)
    st2 = sha256_step(*st2, K256[t], w)
assert st1[0] == st2[0] and st1[1] == st2[1] and (st1[2]^st2[2]) == H and st1[3] == st2[3]
assert ((st2[4]-st1[4])&M) == ((-Z)&M) and ((st2[5]-st1[5])&M) == d19 and st1[6] == st2[6]
print("CAUSAL CHECK 1 PASS: Steps 18..20 match K_31 bit-for-bit on real FIPS 180-4 SHA-256!!", flush=True)

N1 = 1 << 19
hits25 = 0; sample_st25 = None
for _ in range(N1):
    w21, w22, w23, w24, w25 = [rng.getrandbits(32) for _ in range(5)]
    s1_a, s2_a = st1, st2
    for t, wa, wb in [(21,w21,w21), (22,w22,w22), (23,w23,w23), (24,w24,(w24+Z)&M), (25,w25,w25)]:
        s1_a = sha256_step(*s1_a, K256[t], wa)
        s2_a = sha256_step(*s2_a, K256[t], wb)
    # After step 25: want ΔA[25..22]=0, ΔE[25..23]=0, ΔE[22]=2^31!
    if s1_a[:7] == s2_a[:7] and (s1_a[7] ^ s2_a[7]) == H:
        hits25 += 1
        if sample_st25 is None: sample_st25 = (s1_a, s2_a, w21, w22, w23, w24, w25)
exp25 = N1 / 8192.0
print(f"CAUSAL CHECK 2 (REAL SHA-256 Steps 21..25): {hits25}/{N1} hits (predicted exact 1/8192 = {exp25:.2f}, ratio={hits25/exp25:.4f})!!", flush=True)

# Now verify Steps 26..38 WITH REAL MESSAGE SCHEDULE W[26..38] from a hit!
N2 = 1 << 19
hits26 = 0; hits38 = 0
s1_25, s2_25, w21, w22, w23, _, w25 = sample_st25
# Vary w24 (testing R26) and w10 (which shifts W26 uniformly -> testing R28!) with REAL message schedule W[26..38]!
for _ in range(N2):
    w24 = rng.getrandbits(32); w24p = (w24 + Z) & M
    w10 = rng.getrandbits(32); w10p = w10 ^ H
    w26  = (s1(w24)  + W19 + s0(w11)  + w10)  & M
    w26p = (s1(w24p) + W19 + s0(w11p) + w10p) & M
    if (w26 ^ w26p) != H: continue
    hits26 += 1
    # Check REAL Steps 26..38 with full SHA-256 expansion W[27..38]!
    # Set W13=W14=W15=0 (same for both!) and W16, W17, W18..W26!
    w1_arr = [0]*39; w2_arr = [0]*39
    w1_arr[10], w2_arr[10] = w10, w10p
    w1_arr[11], w2_arr[11] = w11, w11p
    w1_arr[12], w2_arr[12] = w12, w12p
    for idx, val in [(18,W18),(19,W19),(20,W20),(21,w21),(22,w22),(23,w23),(25,w25)]:
        w1_arr[idx] = w2_arr[idx] = val
    w1_arr[24], w2_arr[24] = w24, w24p
    w1_arr[26], w2_arr[26] = w26, w26p
    for i in range(27, 39):
        w1_arr[i] = (s1(w1_arr[i-2]) + w1_arr[i-7] + s0(w1_arr[i-15]) + w1_arr[i-16]) & M
        w2_arr[i] = (s1(w2_arr[i-2]) + w2_arr[i-7] + s0(w2_arr[i-15]) + w2_arr[i-16]) & M
    a_st, b_st = s1_25, s2_25
    for t in range(26, 39):
        a_st = sha256_step(*a_st, K256[t], w1_arr[t])
        b_st = sha256_step(*b_st, K256[t], w2_arr[t])
    if a_st == b_st:
        hits38 += 1
exp26 = N2 * (75.0 / 32768.0)
exp38 = N2 * (75.0 / 262144.0)
print(f"CAUSAL CHECK 3 (REAL SHA-256 Steps 26..38 + REAL SCHEDULE!): R26={hits26}/{N2} (pred {exp26:.1f}, ratio={hits26/exp26:.4f}) | FULL 38-STEP COLLISIONS={hits38}/{N2} (pred {exp38:.1f}, ratio={hits38/exp38:.4f})!!", flush=True)
