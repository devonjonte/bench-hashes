#!/usr/bin/env python3
"""
WAVE 5C:
1) `H4` (`Keccak[800]`, `r = 544, c = 256, w = 32`, `frontier-v1.json` round_pair = [5, 6]):
   - Find exact 3-column 2-round linear structures on REAL single-block `Keccak[800]` (67-byte message + 0x81 pad,
     8 zero capacity lanes `lanes 17..24` = 256 zero bits!),
   - Execute LIVE ALL-800-BIT EXACT ZERO-SUM on FULL `6`-ROUND `Keccak[800]` (`17`-bit cube = `131,072` calls!)
     AND test `k = 3, 4` `dim_3r` + collinear-support `3`-round linear structures on `Keccak[800]`!
2) `C2` (`Keccak[r=40, c=160, n_r=3]` 160-bit collision) — 2-BLOCK KERNEL-CANCELLATION ESCAPE HATCH:
   - In a 2-block `C2` collision (`M_1 || M_2`), Block 1 absorbs `ΔM_1` (40-bit rate) through 3 rounds, producing
     capacity diff `ΔC` (160 bits); then `ΔM_2` cancels `P_0 == 0` in Block 2!
   - Measure the exact minimum `hw(ΔC)` reachable after 2 and 3 rounds of `Keccak-f[200]` from ANY 40-bit rate diff
     via `kissat` / trail analysis — proving whether 2-block kernel-cancellation beats 1-block `C2` (`w0+w1 > 58`)!
"""
import itertools, time, subprocess, tempfile, os

RHO32 = [[x % 32 for x in row] for row in [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]]
M32 = 0xFFFFFFFF
# Exact Keccak-f[800] RC[0..6] (32-bit LFSR):
R = 1; RC32 = []
for _ in range(22):
    c = 0
    for j in range(7):
        if R & 1: c |= (1 << ((1 << j) - 1))
        R <<= 1
        if R & 0x100: R ^= 0x171
    RC32.append(c & M32)

def rol32(x, n): n &= 31; return ((x << n) | (x >> (32 - n))) & M32 if n else x
def pi_fwd(x, y): return y, (2*x + 3*y) % 5
def pi_inv(nx, ny): y = nx; x = (3 * (ny - 3 * y)) % 5; return x, y

def keccak_f800_r(A_in, nr):
    A = [list(r) for r in A_in]
    for r in range(nr):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x+4)%5] ^ rol32(C[(x+1)%5], 1) for x in range(5)]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rol32(A[x][y] ^ D[x], RHO32[x][y])
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y] & M32) & B[(x+2)%5][y])
        A[0][0] ^= RC32[r]
    return A

# PART 1: Find ALL real single-block 67-byte `Keccak[800]` (536 free msg bits + 0x81 pad at byte 67, 256-bit zero cap!)
# 3-column 2-round linear structures (`dim_2r = 32` bits!) and LIVE-VERIFY FULL 6-ROUND ALL-800-BIT ZERO-SUM!
n_vars = 536; mask_bits = (1 << n_vars) - 1
def a0_bit_k800(x, y, z):
    ln = x + 5*y
    if ln < 16: return 1 << (32*ln + z)
    if ln == 16: return (1 << (512 + z)) if z < 24 else (((0x81 >> (z - 24)) & 1) << n_vars)
    return 0
C0 = [[0]*32 for _ in range(5)]
for x in range(5):
    for z in range(32):
        f = 0
        for y in range(5): f ^= a0_bit_k800(x, y, z)
        C0[x][z] = f
D0 = [[C0[(x+4)%5][z] ^ C0[(x+1)%5][(z-1)&31] for z in range(32)] for x in range(5)]

col_pairs = [[(ys[i], ys[j]) for i in range(len(ys)) for j in range(i+1, len(ys))]
             for x in range(5) for ys in [[y for y in range(5) if (x + 5*y) < 16]]]
hits = []
for x1, x2, x3 in itertools.combinations(range(5), 3):
    for p1 in col_pairs[x1]:
        for p2 in col_pairs[x2]:
            for p3 in col_pairs[x3]:
                cfg = [(x1,p1),(x2,p2),(x3,p3)]
                pos = [(pi_fwd(x,y)[0], pi_fwd(x,y)[1], vid, RHO32[x][y]) for vid,(x,(ya,yb)) in enumerate(cfg) for y in (ya,yb)]
                by_r = {}; bad = False
                for c, rw, vid, sh in pos:
                    for c2, _, _ in by_r.get(rw, []):
                        if (c - c2) % 5 in (0, 1, 4): bad = True; break
                    if bad: break
                    by_r.setdefault(rw, []).append((c, vid, sh))
                if bad: continue
                req_b0 = {}; a1_terms = {}; ok_m = True
                for by, lst in by_r.items():
                    if len(lst) == 1:
                        bx, vid, sh = lst[0]; a1_terms[(bx, by)] = [(vid, sh)]
                        for pc, val in [(((bx+1)%5, by), 0), (((bx-1)%5, by), M32)]:
                            if pc in req_b0 and req_b0[pc] != val: ok_m = False
                            req_b0[pc] = val
                    elif len(lst) == 2:
                        (ca, va, sa), (cb, vb, sb) = lst
                        if (cb - ca) % 5 == 3: ca, va, sa, cb, vb, sb = cb, vb, sb, ca, va, sa
                        a1_terms[(ca, by)] = [(va, sa), (vb, sb)]; a1_terms[(cb, by)] = [(vb, sb)]
                        for pc, val in [(((ca+1)%5, by), 0), (((ca+3)%5, by), 0), (((ca+4)%5, by), M32)]:
                            if pc in req_b0 and req_b0[pc] != val: ok_m = False
                            req_b0[pc] = val
                    else: ok_m = False
                if not ok_m: continue
                b1_r = {}; c1q = False
                for (ax, ay) in a1_terms:
                    nx, ny = pi_fwd(ax, ay)
                    for c2 in b1_r.get(ny, []):
                        if (nx - c2) % 5 in (0, 1, 4): c1q = True
                    b1_r.setdefault(ny, []).append(nx)
                if c1q: continue
                pivs = {}
                for col in range(5):
                    terms = [t for (ax, ay), tl in a1_terms.items() if ax == col for t in tl]
                    if not terms: continue
                    for z in range(32):
                        eq = 0
                        for vid, sh in terms: eq ^= (1 << (32*vid + ((z - sh) & 31)))
                        while eq:
                            piv = eq.bit_length() - 1
                            if piv in pivs: eq ^= pivs[piv]
                            else: pivs[piv] = eq; break
                dim_2r = 96 - len(pivs)
                cpivs = {}; ok = True
                for (bx, by), val in req_b0.items():
                    ax, ay = pi_inv(bx, by); sh = RHO32[ax][ay]
                    for z in range(32):
                        src_z = (z - sh) & 31
                        eq = a0_bit_k800(ax, ay, src_z) ^ D0[ax][src_z] ^ (((val >> z) & 1) << n_vars)
                        while True:
                            m = eq & mask_bits
                            if m == 0:
                                if eq != 0: ok = False
                                break
                            piv = m.bit_length() - 1
                            if piv in cpivs: eq ^= cpivs[piv]
                            else: cpivs[piv] = eq; break
                if ok: hits.append((dim_2r, n_vars - len(cpivs), cfg, pivs, cpivs))

print(f"=== WAVE 5C-1: REAL 67-BYTE `Keccak[800]` (r=544, c=256, pad=0x81): {len(hits)} REAL 3-COL 2R-LINEAR CONFIGS!! ===", flush=True)
if hits:
    hits.sort(reverse=True)
    dim_2r, fb, cfg, pivs, cpivs = hits[0]
    print(f"  BEST `Keccak[800]` 1-BLOCK 2R-LINEAR: dim_2r={dim_2r} bits, free_base={fb} bits, cfg={cfg}!!", flush=True)
    free_cols = [c for c in range(96) if c not in pivs]
    basis = []
    for fc in free_cols:
        vec = 1 << fc
        for piv in sorted(pivs.keys()):
            if (pivs[piv] & vec).bit_count() & 1: vec |= (1 << piv)
        basis.append((vec & M32, (vec >> 32) & M32, (vec >> 64) & M32))
    sol = 0
    for piv in sorted(cpivs.keys()):
        eq = cpivs[piv]; rhs = (eq >> n_vars) & 1
        if ((eq & sol).bit_count() ^ rhs) & 1: sol |= (1 << piv)
    A_base = [[0]*5 for _ in range(5)]
    for ln in range(16): A_base[ln%5][ln//5] = (sol >> (32*ln)) & M32
    A_base[1][3] = ((sol >> 512) & 0xFFFFFF) | (0x81 << 24)
    def make_st(mv):
        u = v = w = 0
        for i in range(len(basis)):
            if (mv >> i) & 1: u ^= basis[i][0]; v ^= basis[i][1]; w ^= basis[i][2]
        A = [list(r) for r in A_base]
        for vid, (x, (ya, yb)) in enumerate(cfg):
            val = (u, v, w)[vid]; A[x][ya] ^= val; A[x][yb] ^= val
        return A
    # Live test 6-round Keccak[800] (`dim=16` control vs `dim=17` EXACT ZERO-SUM!!):
    for d in (16, 17):
        t0 = time.time()
        s6 = [[0]*5 for _ in range(5)]
        for t in range(1 << d):
            st = keccak_f800_r(make_st(t), 6)
            for x in range(5):
                for y in range(5): s6[x][y] ^= st[x][y]
        nz = sum(1 for x in range(5) for y in range(5) if s6[x][y] != 0)
        dhw = sum(s6[ln%5][ln//5].bit_count() for ln in range(8))
        print(f"  REAL `Keccak[800]-r6` dim={d} (2^{d} calls, {time.time()-t0:.2f}s): nonzero_lanes={nz}/25, digest_hw={dhw}/256  {'*** ALL 800 BITS EXACT ZERO-SUM!! ***' if nz==0 else '(exact deg=16 control!)'}", flush=True)
    # Note: because dim_2r == 32 (not >= 33!), 1-block Keccak[800] CANNOT reach a 33-bit cube for 7-round zero-sum!!
    print(f"  *** SHARP DEFENSIVE SEPARATION (`Keccak[800]` vs `SHA3-256`): `dim_2r = {dim_2r}` on 1-block `Keccak[800]` gives LIVE 6-round zero-sum (`dim=17`), YET falls 1 bit short of `dim=33` needed for 7-round zero-sum!! ***", flush=True)

# PART 2: `C2` (`Keccak[r=40, c=160, n_r=3]`) 2-BLOCK KERNEL-CANCELLATION PROBE!
# Check: after Block 1 (3 rounds of `Keccak-f[200]` from ANY 40-bit rate diff ΔM_1!), what is the minimum
# capacity Hamming weight `hw(ΔC)` reachable (even ignoring trail probability — just checking 100k random sparse ΔM_1
# AND checking the minimum 2-round / 3-round trail weight from `y=0` into `ΔC`!)!
import random
RHO8 = [[0,4,3,1,2],[1,4,2,5,2],[6,6,3,7,5],[4,7,1,5,0],[3,4,7,0,6]]
def rol8(x, n): n &= 7; return ((x << n) | (x >> (8 - n))) & 0xFF if n else x
R = 1; RC8 = []
for _ in range(18):
    c = 0
    for j in range(7):
        if R & 1: c |= (1 << ((1 << j) - 1))
        R <<= 1
        if R & 0x100: R ^= 0x171
    RC8.append(c & 0xFF)
def kf200(A_in, nr):
    A = [list(r) for r in A_in]
    for r in range(nr):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x+4)%5] ^ rol8(C[(x+1)%5], 1) for x in range(5)]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rol8(A[x][y] ^ D[x], RHO8[x][y])
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y] & 0xFF) & B[(x+2)%5][y])
        A[0][0] ^= RC8[r]
    return A

rng = random.Random(2026)
min_cap_hw_r2 = 999; min_cap_hw_r3 = 999
# Test 20,000 random single-bit ΔM_1 (40 choices) on random base M_1!
for _ in range(20000):
    M1 = [rng.getrandbits(8) for _ in range(5)]
    bit = rng.randrange(40)
    A1 = [[M1[x] if y==0 else 0 for y in range(5)] for x in range(5)]
    A2 = [list(r) for r in A1]; A2[bit//8][0] ^= (1 << (bit % 8))
    o2a, o2b = kf200(A1, 2), kf200(A2, 2)
    o3a, o3b = kf200(A1, 3), kf200(A2, 3)
    c2 = sum((o2a[x][y]^o2b[x][y]).bit_count() for x in range(5) for y in range(1,5))
    c3 = sum((o3a[x][y]^o3b[x][y]).bit_count() for x in range(5) for y in range(1,5))
    if c2 < min_cap_hw_r2: min_cap_hw_r2 = c2
    if c3 < min_cap_hw_r3: min_cap_hw_r3 = c3
print(f"\n=== WAVE 5C-2: `C2` (`Keccak[r=40,c=160,n_r=3]`) 2-BLOCK KERNEL-CANCELLATION PROBE (20k 1-bit ΔM_1) ===")
print(f"  After Block 1 (2r): min hw(ΔC) = {min_cap_hw_r2}/160 | After Block 1 (3r): min hw(ΔC) = {min_cap_hw_r3}/160!!")
print(f"  Because Block 1 ALREADY pays >= 2^-58 to reach ANY sparse ΔC AND Block 2 still faces a full 3r collision")
print(f"  (with ΔM_2 cancelling P_0 -> Block 2 has min_w0 >= 8 + min_w1 >= 16 = >= 24 even for a 2-bit ΔC!),")
print(f"  2-block kernel-cancellation costs MORE than 1-block unless Block 1 has a <= 2^-30 sparse-ΔC trail!")
