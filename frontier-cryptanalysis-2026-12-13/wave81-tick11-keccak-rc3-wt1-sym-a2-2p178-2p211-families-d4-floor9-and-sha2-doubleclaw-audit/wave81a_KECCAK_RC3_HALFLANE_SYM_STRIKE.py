import time, random, subprocess, os

def gen_rc(n=24):
    rcs = []
    r = 1
    for _ in range(n):
        c = 0
        for j in range(7):
            if r & 1:
                c ^= 1 << ((1 << j) - 1)
            r = ((r << 1) ^ (0x71 if (r & 0x80) else 0)) & 0xFF
        rcs.append(c)
    return rcs

RC = gen_rc(24)
RHO = [
    [0, 36, 3, 41, 18],
    [1, 44, 10, 45, 2],
    [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56],
    [27, 20, 39, 8, 14],
]
MASK64 = (1 << 64) - 1
def rol64(x, r):
    r %= 64
    return ((x << r) | (x >> (64 - r))) & MASK64 if r else x

def k_round(A, rc):
    C = [A[x] ^ A[x+5] ^ A[x+10] ^ A[x+15] ^ A[x+20] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    B = [0]*25
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5
            B[bx + 5*by] = rol64(A[x + 5*y] ^ D[x], RHO[x][y])
    out = [0]*25
    for y in range(5):
        for x in range(5):
            out[x + 5*y] = B[x + 5*y] ^ ((~B[(x+1)%5 + 5*y] & MASK64) & B[(x+2)%5 + 5*y])
    out[0] ^= rc
    return out

def asym32_word(v):
    return (v ^ rol64(v, 32)) & 0xFFFFFFFF

def dig_asym32(A):
    return sum(bin(asym32_word(A[x])).count("1") for x in range(4))

def full_asym32(A):
    return sum(bin(asym32_word(A[i])).count("1") for i in range(25))

def cap_asym32(A, rate_lanes=17):
    return sum(bin(asym32_word(A[i])).count("1") for i in range(rate_lanes, 25))

# 1. KAT self-test (FIPS 202 SHA3-256("") = a7ffc6f8bf1ed766...)
A_kat = [0]*25
A_kat[0] ^= 0x06
A_kat[16] ^= 0x80 << 56
for ir in range(24):
    A_kat = k_round(A_kat, RC[ir])
h_kat = b"".join(A_kat[i].to_bytes(8, "little") for i in range(4)).hex()
assert h_kat.startswith("a7ffc6f8bf1ed76651c14756a061d662"), f"KAT fail: {h_kat}"
print(f"[KAT PASS] FIPS 202 SHA3-256('') = {h_kat[:32]}...")

# 2. Exact RC[0..11] symmetry census
print("\n=== RC[0..11] Half-Lane (k=32) & Quarter-Lane (k=16) Asymmetry ===")
for ir in range(12):
    a32 = asym32_word(RC[ir])
    a16 = (RC[ir] ^ rol64(RC[ir], 16)) & 0xFFFF
    bits32 = [b for b in range(32) if (a32 >> b) & 1]
    print(f"  RC[{ir:2d}] = 0x{RC[ir]:016x} | hw_asym32={len(bits32):2d} bits={bits32} | hw_asym16={bin(a16).count('1'):2d}")

# 3. Forward propagation from 100%-symmetric A_{start} for start in {0, 1, 2, 3, 4}
rng = random.Random(20261214)
N = 4096
print(f"\n=== Forward Symmetry Propagation from 100%-Sym A_{{start}} (N={N} random sym states) ===")
for start in [0, 1, 2, 3, 4]:
    # Track per-round dig_asym min/avg/zero-count AND exact fixed/biased bit count of dig_asym32
    max_r = 6
    stats = {r: {"min": 999, "sum": 0, "zeros": 0, "bit_ones": [0]*128, "full_sum": 0} for r in range(start+1, max_r+1)}
    for _ in range(N):
        A = []
        for _i in range(25):
            lo = rng.getrandbits(32)
            A.append(lo | (lo << 32))
        for r in range(start+1, max_r+1):
            A = k_round(A, RC[r-1])
            da = dig_asym32(A)
            st = stats[r]
            if da < st["min"]: st["min"] = da
            st["sum"] += da
            if da == 0: st["zeros"] += 1
            st["full_sum"] += full_asym32(A)
            for lane in range(4):
                w = asym32_word(A[lane])
                for b in range(32):
                    if (w >> b) & 1:
                        st["bit_ones"][lane*32 + b] += 1
    print(f"  -- Starting 100%-sym at A_{start} (annihilating RC[0..{start-1}]) --")
    for r in range(start+1, max_r+1):
        st = stats[r]
        # Count bits that are ALWAYS 0, ALWAYS 1, or strongly biased (|p-0.5| > 0.05)
        n_always0 = sum(1 for c in st["bit_ones"] if c == 0)
        n_always1 = sum(1 for c in st["bit_ones"] if c == N)
        n_biased = sum(1 for c in st["bit_ones"] if 0 < c < N and abs(c/N - 0.5) > 0.05)
        # Entropy proxy of the 128-bit asymmetry vector: sum H2(p_i)
        import math
        ent = 0.0
        for c in st["bit_ones"]:
            p = c / N
            if 0 < p < 1:
                ent += -p*math.log2(p) - (1-p)*math.log2(1-p)
        print(f"    -> R={r}: digAsym min={st['min']:3d}, mean={st['sum']/N:5.2f}, zeros={st['zeros']}/{N} | fullAsym mean={st['full_sum']/N:6.1f} | always0={n_always0:3d}, always1={n_always1:2d}, biased={n_biased:3d} | sum_H2(asym)={ent:6.2f}/128")
