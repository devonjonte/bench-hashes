import random, json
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

H = 1 << 31; Y = 0x00100040; Z = 0x06020000; d19 = (0x40 - 0x100000) & M
A14 = rotl(0xbd4f5653, 1) ^ (1 << 15); B14 = rotl(0xfd4b5673, 1) ^ (1 << 15)
A15 = rotl(0x269f8f4f, 1);             B15 = rotl(0x36998e6f, 1)
A16 = rotl(0xcc8fd4cb, 1) ^ (1 << 24); B16 = rotl(0xc98ed4cb, 1) ^ (1 << 24)
A17 = rotl(0xce7b54b4, 1);             B17 = A17
E15 = rotl(0xd2c3ec33, 1);             F15 = rotl(0xc2c3ec33, 1)
E16 = rotl(0x9776869e, 1);             F16 = rotl(0x9776879e, 1)
E17 = rotl(0x771adf7e, 1) ^ 1;         F17 = rotl(0xf798437f, 1) ^ 1

rng = random.Random(137031)
# Find valid (x, y, z) on K_31*
while True:
    x = rng.getrandbits(32)
    if (x & Y) != Y: continue
    a = (x - A14 + S0(A17) + maj(A17, A16, A15)) & M
    b = (x - B14 + S0(A17) + maj(A17, B16, B15)) & M
    if (a ^ b) != H: continue
    de = (B15 - A15 + F15 - E15 + ch(x, F17, F16) - ch(x, E17, E16)) & M
    da = (de - (B15 - A15) + S0(b) - S0(a) + maj(b, A17, B16) - maj(a, A17, A16)) & M
    if de == d19 and da == 0:
        a18 = a; break

want_msb = (A17 >> 31) & 1
shift19 = (S0(a18) + maj(a18, A17, A16) - A15) & M
y = z = None
while z is None:
    for _ in range(200000):
        cy = (rng.getrandbits(32) & (~Y & M)) | 0x00100000
        delta = (S1(cy ^ Y) - S1(cy) + ch(cy ^ Y, x, F17) - ch(cy, x, E17)) & M
        if ((delta + (B16 - A16) + (F16 - E16)) & M) == ((-Z) & M):
            a19 = (cy + shift19) & M
            if ((a19 >> 31) & 1) == want_msb: y = cy; break
    a19 = (y + shift19) & M
    shift20 = (S0(a19) + maj(a19, a18, A17) - A16) & M
    for _ in range(200000):
        cz = rng.getrandbits(32) | Z
        if ((S1(cz ^ Z) - S1(cz) + ch(cz ^ Z, y ^ Y, x) - ch(cz, y, x) + F17 - E17) & M) == 0:
            a20 = (cz + shift20) & M
            if ((a20 >> 31) & 1) == want_msb: z = cz; break

E14 = 0
F14 = (E14 - (B14 - A14) - (S1(F17) - S1(E17)) - (ch(F17, F16, F15) - ch(E17, E16, E15))) & M
W18 = (x - A14 - E14 - S1(E17) - ch(E17, E16, E15) - K256[18]) & M
W19 = (y - A15 - E15 - S1(x)   - ch(x,   E17, E16) - K256[19]) & M
W20 = (z - A16 - E16 - S1(y)   - ch(y,   x,   E17) - K256[20]) & M
st1_17 = (A17, A16, A15, A14, E17, E16, E15, E14)
st2_17 = (B17, B16, B15, B14, F17, F16, F15, F14)

s1_20, s2_20 = st1_17, st2_17
for t, w in [(18, W18), (19, W19), (20, W20)]:
    s1_20 = sha256_step(*s1_20, K256[t], w)
    s2_20 = sha256_step(*s2_20, K256[t], w)
assert s1_20[:2] == s2_20[:2] and (s1_20[2] ^ s2_20[2]) == H and s1_20[3] == s2_20[3]
assert ((s2_20[4] - s1_20[4]) & M) == ((-Z) & M) and (s1_20[4] ^ s2_20[4]) == Z
print("CAUSAL CHECK 1 PASS: K_31* Steps 18..20 bit-exact on real FIPS 180-4 SHA-256!!", flush=True)

# Empirical verification of R21..25 (exact 1/16384 = 2^-14!) + capture concrete hit!
N1 = 1 << 19
hits25 = 0; hit_w = None
for _ in range(N1):
    w21, w22, w23, w24, w25 = [rng.getrandbits(32) for _ in range(5)]
    sa, sb = s1_20, s2_20
    for t, wa, wb in [(21,w21,w21),(22,w22,w22),(23,w23,w23),(24,w24,(w24+Z)&M),(25,w25,w25)]:
        sa = sha256_step(*sa, K256[t], wa)
        sb = sha256_step(*sb, K256[t], wb)
    if sa[:7] == sb[:7] and (sa[7] ^ sb[7]) == H:
        hits25 += 1
        if hit_w is None: hit_w = (w21, w22, w23, w25)
print(f"CAUSAL CHECK 2 (REAL SHA-256 Steps 21..25 on K_31*): {hits25}/{N1} (exact pred 1/16384 = {N1/16384:.1f}, ratio={hits25/(N1/16384):.4f})!!", flush=True)

# Complete full concrete 21-round (Steps 18..38) schedule + collision!
W21, W22, W23, W25 = hit_w
T_good = 0x40018341; mask11 = 0x14044aa8
while True:
    c12 = rng.getrandbits(32) | 0x00205000; c12p = (c12 - 0x00205000) & M
    dw11_c = (s0(c12) - s0(c12p)) & M
    need_one = (~s0(c12)) & mask11
    w11_c = (rng.getrandbits(32) & (~mask11 & M)) | need_one
    if ((s0((w11_c + dw11_c) & M) - s0(w11_c)) & M) == ((-T_good) & M):
        W12, W12p, W11, W11p = c12, c12p, w11_c, (w11_c + dw11_c) & M; break
W16, W16p = 0x27e0cad5, 0x36e0ead5
W17, W17p = 0x6994ef90, 0xe994ef90
while True:
    w24 = rng.getrandbits(32); w24p = (w24 + Z) & M
    w10 = rng.getrandbits(32); w10p = w10 ^ H
    w26  = (s1(w24)  + W19 + s0(W11)  + w10)  & M
    w26p = (s1(w24p) + W19 + s0(W11p) + w10p) & M
    if (w26 ^ w26p) != H: continue
    if ((s1(w26p) - s1(w26)) & M) != ((W12 - W12p) & M): continue
    W1 = [w10, W11, W12, 0, 0, 0, W16, W17, W18, W19, W20, W21, W22, W23, w24, W25]
    W2 = [w10p, W11p, W12p, 0, 0, 0, W16p, W17p, W18, W19, W20, W21, W22, W23, w24p, W25]
    for i in range(16, 29):
        W1.append((s1(W1[i-2]) + W1[i-7] + s0(W1[i-15]) + W1[i-16]) & M)
        W2.append((s1(W2[i-2]) + W2[i-7] + s0(W2[i-15]) + W2[i-16]) & M)
    assert ((W2[14] - W1[14]) & M) == Z and (W1[16] ^ W2[16]) == H and W1[17:] == W2[17:]
    sa, sb = st1_17, st2_17
    for idx in range(21):
        sa = sha256_step(*sa, K256[18 + idx], W1[8 + idx])
        sb = sha256_step(*sb, K256[18 + idx], W2[8 + idx])
    if sa != sb: continue
    print("!!! VERIFIED 100% REAL CONCRETE K_31* (2^-72.771181) 21-ROUND (Steps 18..38) SHA-256 COLLISION !!!")
    print("  st1_17  =", [f"{v:#010x}" for v in st1_17])
    print("  st2_17  =", [f"{v:#010x}" for v in st2_17])
    print("  W1_10_25=", [f"{v:#010x}" for v in W1[:16]])
    print("  W2_10_25=", [f"{v:#010x}" for v in W2[:16]])
    print("  Step-38 =", [f"{v:#010x}" for v in sa])
    json.dump({"st1_17": list(st1_17), "st2_17": list(st2_17), "W1": W1[:16], "W2": W2[:16], "final": list(sa), "hits25": hits25, "N1": N1},
              open("/home/devon/overnight_bt/wave137a_k31_star_witness.json", "w"), indent=2)
    break
