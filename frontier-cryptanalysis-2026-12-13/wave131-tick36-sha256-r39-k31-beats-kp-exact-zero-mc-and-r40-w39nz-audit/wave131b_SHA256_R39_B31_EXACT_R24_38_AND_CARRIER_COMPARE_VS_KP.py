import math
from collections import Counter, defaultdict
from fractions import Fraction

M = (1 << 32) - 1
rotr = lambda x, n: ((x >> n) | (x << (32 - n))) & M
s0 = lambda x: rotr(x, 7) ^ rotr(x, 18) ^ (x >> 3)
s1 = lambda x: rotr(x, 17) ^ rotr(x, 19) ^ (x >> 10)
S0 = lambda x: rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)
S1 = lambda x: rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)

def exact_w24_dist(dW24):
    """Exact distribution of T = s1(W24 + dW24) - s1(W24) mod 2^32 over ALL 2^32 W24 (assuming low 16 bits of dW24 == 0)."""
    assert (dW24 & 0xffff) == 0
    s1_lo = [s1(1 << b) for b in range(16)]
    dx_to_base = defaultdict(Counter)
    for h in range(65536):
        w = h << 16
        dx = ((w + dW24) & M) ^ w
        dx_to_base[dx][s1(w) & s1(dx)] += 1
    exact_T = Counter(); exact_T_by_dx = defaultdict(Counter)
    for dx, base_cnts in dx_to_base.items():
        mS = s1(dx)
        bits = [b for b in range(32) if (mS >> b) & 1]
        k = len(bits)
        vecs = [sum(((s1_lo[b] >> bits[i]) & 1) << i for i in range(k)) for b in range(16)]
        basis = []
        for v in vecs:
            x = v
            for bv in basis:
                hb = bv.bit_length() - 1
                if (x >> hb) & 1: x ^= bv
            if x: basis.append(x); basis.sort(reverse=True)
        mult = 1 << (16 - len(basis))
        coset_cnt = Counter()
        for bmask, hcnt in base_cnts.items():
            v = sum(((bmask >> bits[i]) & 1) << i for i in range(k))
            for bv in basis:
                hb = bv.bit_length() - 1
                if (v >> hb) & 1: v ^= bv
            coset_cnt[v] += hcnt
        spans = [0]
        for bv in basis: spans += [x ^ bv for x in spans]
        for rep, hcnt in coset_cnt.items():
            w_mult = hcnt * mult
            for off in spans:
                vec = rep ^ off
                ones = 0; tmp = vec
                while tmp:
                    lb = tmp & -tmp; ones |= 1 << bits[lb.bit_length() - 1]; tmp ^= lb
                T = (mS - 2 * ones) & M
                exact_T[T] += w_mult
                exact_T_by_dx[T][dx] += w_mult
    assert sum(exact_T.values()) == (1 << 32)
    return exact_T, exact_T_by_dx

def exact_row28_for_b(b):
    """Exact max Pr_{W26}[s1(W26 + 2^b) - s1(W26) == -dW12] over all 2^32 W26 & all targets!"""
    d = 1 << b
    # Enumerate exact distribution of s1(W26 + 2^b) - s1(W26)
    # Only bits >= b can change in W26 + 2^b! For b >= 28, top 4 bits (28..31) determine dx!
    s1_lo = [s1(1 << i) for i in range(b)]
    dx_to_base = defaultdict(Counter)
    for h in range(1 << (32 - b)):
        w = h << b
        dx = ((w + d) & M) ^ w
        dx_to_base[dx][s1(w) & s1(dx)] += 1
    exact_T = Counter()
    for dx, base_cnts in dx_to_base.items():
        mS = s1(dx)
        bits = [i for i in range(32) if (mS >> i) & 1]
        k = len(bits)
        vecs = [sum(((s1_lo[i] >> bits[j]) & 1) << j for j in range(k)) for i in range(b)]
        basis = []
        for v in vecs:
            x = v
            for bv in basis:
                hb = bv.bit_length() - 1
                if (x >> hb) & 1: x ^= bv
            if x: basis.append(x); basis.sort(reverse=True)
        mult = 1 << (b - len(basis))
        coset_cnt = Counter()
        for bmask, hcnt in base_cnts.items():
            v = sum(((bmask >> bits[j]) & 1) << j for j in range(k))
            for bv in basis:
                hb = bv.bit_length() - 1
                if (v >> hb) & 1: v ^= bv
            coset_cnt[v] += hcnt
        spans = [0]
        for bv in basis: spans += [x ^ bv for x in spans]
        for rep, hcnt in coset_cnt.items():
            w_mult = hcnt * mult
            for off in spans:
                vec = rep ^ off; ones = 0; tmp = vec
                while tmp:
                    lb = tmp & -tmp; ones |= 1 << bits[lb.bit_length() - 1]; tmp ^= lb
                exact_T[(mS - 2 * ones) & M] += w_mult
    assert sum(exact_T.values()) == (1 << 32)
    top = exact_T.most_common(12)
    return top

print("=== [1] EXACT ROW 28 (W26 + 2^b -> ΔW28 == 0) ACROSS ALL b in {28, 29, 30, 31}!! ===", flush=True)
for b in (28, 29, 30, 31):
    top = exact_row28_for_b(b)
    mx = top[0][1]; nmx = sum(1 for _, c in top if c == mx)
    f = Fraction(mx, 1<<32)
    print(f"  b={b} (ΔW26=2^{b}): MAX Pr[R28] = {f} = 2^{math.log2(float(f)):.6f} ({nmx} targets, e.g. T={hex(top[0][0])})", flush=True)

print("\n=== [2] EXACT ROW 26 (W24 + ΔW24 -> ΔW26 == ±2^b) ACROSS b=30 (K_P) vs b=31!! ===", flush=True)
# Recall for b=30 (K_P): ΔW24_GF2 = s0(s0(2^30)) = 0x05010000; carry variants = 0x03010000 (-2^24+2^26), 0x05010000, -0x03010000, -0x05010000!
# For b=31: ΔW24_GF2 = s0(s0(2^31)) = 0x0a020000; carry variants = 0x06020000 (+2^26+2^25+2^17), 0x0a020000, -0x06020000 (0xf9fe0000), -0x0a020000 (0xf5fe0000)!
# ALSO check what ΔW11_GF2 is for b=31 so we check the ACTUAL sign classes of C11 = s0(W11') - s0(W11)!
w11_gf2_31 = 0x14044aa8  # from wave121 / Sha2ScheduleAndRecords.lean!
w11_gf2_30 = 0x06022334  # Wait: check K_P's W11'^W11 = 0x06022334 (= 0x0a022554 with carries!)
# Wait: for b=31, W11' ^ W11 in GF(2) is s1(s0(2^31)) ^ s0(2^31)? Check directly!
# In the 9-word GF(2) eigen-schedule for b=31:
#   W8 = 2^31, W9 = s0(2^31) = 0x11002000, W10 = 2^31, W11 = s0(W10) ^ s1(W9)? No:
#   W26 = s1(W24) + W19 + s0(W11) + W10 -> so ΔW26 = Δs1(W24) + Δs0(W11) + ΔW10!
#   Wait: in K_P (b=30): ΔW26 = +2^30, ΔW10 = -2^30 (so ΔW26 - ΔW10 = +2^31!), hence Δs1(W24) + Δs0(W11) = 2^31!
#   HOLD EVERYTHING!! AT b=31: ΔW26 = 2^31, ΔW10 = 2^31 -> ΔW26 - ΔW10 = 0 (mod 2^32)!!
#   SO AT b=31: Δs1(W24) + Δs0(W11) == 0 (mod 2^32)!! i.e. T = -C11 (mod 2^32)!!
for label, dW24, dW11_xor, rhs in [
    ("b=30 K_P   (+0x03010000)", 0x03010000, 0x06022334, 0x80000000),
    ("b=30 no-cy (+0x05010000)", 0x05010000, 0x0a022554, 0x80000000),
    ("b=31 cy    (+0x06020000)", 0x06020000, 0x0c044668, 0x00000000),
    ("b=31 cy    (-0x06020000)", (-0x06020000)&M, 0x0c044668, 0x00000000),
    ("b=31 GF2   (+0x0a020000)", 0x0a020000, 0x14044aa8, 0x00000000),
    ("b=31 GF2   (-0x0a020000)", (-0x0a020000)&M, 0x14044aa8, 0x00000000),
    ("b=31 alt11 (+0x06020000, w11=w125)", 0x06020000, 0xebfc3958, 0x00000000),
    ("b=31 alt11 (-0x06020000, w11=w125)", (-0x06020000)&M, 0xebfc3958, 0x00000000),
]:
    exact_T, by_dx = exact_w24_dist(dW24)
    mx = max(exact_T.values()); nmx = sum(1 for v in exact_T.values() if v == mx)
    # Check against ALL sign classes of s0(dW11_xor)!
    ds0 = s0(dW11_xor)
    bits_s0 = [i for i in range(31) if (ds0 >> i) & 1]
    has31 = (ds0 >> 31) & 1
    classes = sorted({
        ((has31 << 31) + sum(((1<<b) if ((m>>i)&1) else -(1<<b)) for i, b in enumerate(bits_s0))) & M
        for m in range(1 << len(bits_s0))
    })
    cls_hits = Counter(exact_T[(rhs - c11) & M] for c11 in classes)
    best_cls = max(cls_hits.keys())
    n_best_cls = cls_hits[best_cls]
    f_glob = Fraction(mx, 1<<32); f_cls = Fraction(best_cls, 1<<32)
    print(f"  [{label:36s}] GLOB max={f_glob} (2^{math.log2(float(f_glob)):.4f}, n={nmx:3d}) | in {len(classes):4d} s0(W11) classes: MAX={f_cls} (2^{math.log2(float(f_cls)) if best_cls else -999:.4f}, n={n_best_cls:3d})", flush=True)
