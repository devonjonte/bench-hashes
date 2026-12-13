#!/usr/bin/env python3
"""
FRONTIER H2 (`SHA3-256-r6 / r7`) & C3 (`Keccak[r=1440, c=160, n_r=6]`):
1) LIVE VERIFICATION ON REAL 1-BLOCK NIST FIPS 202 `SHA3-256` (135-byte message: 1080 free message bits + final pad byte 0x86
   at bits 56..63 of lane 16, 512-bit zero capacity!!):
   Tests `cfg = [(0,(0,2)), (1,(0,2)), (2,(0,2))]` (and all 15 3-column SHA3-256 configs!) ->
   extracts exact 2R-linear dimension (`~56..64` bits!), verifies `deg(A_2) == 1`, AND runs a LIVE 17-bit cube
   (`131,072` calls) on FULL 6-ROUND `SHA3-256` (testing ALL 1,600 state bits & 256-bit digest for EXACT ZERO-SUM!!)!
2) FIXED 4-column (`8`-lane) `P_0 = P_1 = 0` & `P_2 = 0` search on `C3` (`Keccak[r=1440, c=160]`)!
"""
import itertools, time

RHO = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
M64 = (1 << 64) - 1
RC64 = [0x0000000000000001, 0x0000000000008082, 0x800000000000808a, 0x8000000080008000,
        0x000000000000808b, 0x0000000080000001, 0x8000000080008081]
def rol64(x, n): n &= 63; return ((x << n) | (x >> (64 - n))) & M64 if n else x
def pi_fwd(x, y): return y, (2*x + 3*y) % 5
def pi_inv(nx, ny): y = nx; x = (3 * (ny - 3 * y)) % 5; return x, y

def keccak_f1600_r(A_in, nrounds):
    A = [list(row) for row in A_in]
    for r in range(nrounds):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x+4)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rol64(A[x][y] ^ D[x], RHO[x][y])
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y] & M64) & B[(x+2)%5][y])
        A[0][0] ^= RC64[r]
    return A

# PART 1: Test REAL 1-block 135-byte SHA3-256 (1080 free message bits = lanes 0..15 + bits 0..55 of lane 16; bits 56..63 of lane 16 = 0x86!)
# Note: in FIPS 202 SHA3-256 (rate = 136 bytes = 1088 bits), a 135-byte message M[0..134] gets padded by appending
# `0x06 | 0x80 = 0x86` at byte 135 (bits 56..63 of lane 16 = `(x=1, y=3)`!!).
# Check exact `hashlib.sha3_256` match for 24 rounds FIRST so our padding & byte order are 1000% certified!!
import hashlib
def sha3_256_bytes_to_state(msg135):
    assert len(msg135) == 135
    blk = msg135 + b"\x86"
    A = [[0]*5 for _ in range(5)]
    for ln in range(17):
        A[ln % 5][ln // 5] = int.from_bytes(blk[8*ln:8*ln+8], "little")
    return A
# Verify 24-round match against Python hashlib.sha3_256!
RC24 = [0x0000000000000001,0x0000000000008082,0x800000000000808a,0x8000000080008000,
        0x000000000000808b,0x0000000080000001,0x8000000080008081,0x8000000000008009,
        0x000000000000008a,0x0000000000000088,0x0000000080008009,0x000000008000000a,
        0x000000008000808b,0x800000000000008b,0x8000000000008089,0x8000000000008003,
        0x8000000000008002,0x8000000000000080,0x000000000000800a,0x800000008000000a,
        0x8000000080008081,0x8000000000008080,0x0000000080000001,0x8000000080008008]
def sha3_256_full_check(msg135):
    A = sha3_256_bytes_to_state(msg135)
    for r in range(24):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x+4)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rol64(A[x][y] ^ D[x], RHO[x][y])
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y] & M64) & B[(x+2)%5][y])
        A[0][0] ^= RC24[r]
    return b"".join(A[x][0].to_bytes(8, "little") for x in range(4))

test_m = bytes(range(135))
assert sha3_256_full_check(test_m) == hashlib.sha3_256(test_m).digest()
print("=== CERTIFIED 100% EXACT NIST FIPS 202 `SHA3-256` (135-byte msg + 0x86 pad) MATCH WITH hashlib.sha3_256!! ===", flush=True)

# Now solve `cfg = [(0,(0,2)), (1,(0,2)), (2,(0,2))]` on REAL 1-block 135-byte SHA3-256 (1080 free base bits)!
# Wait: `cfg` uses lanes `(0,0),(0,2),(1,0),(1,2),(2,0),(2,2)` (all in lanes 0..12, NONE touches lane 16!).
# The ONLY fixed bits in the entire 1600-bit input state are:
#   - bits 56..63 of lane 16 `(1, 3)` == `0x86` (8 fixed bits!)
#   - lanes 17..24 == `0` (512 fixed bits!)
# Check ALL 15 3-column SHA3-256 configs with REAL 1080-bit free message space!
col_pairs_sha3 = []
for x in range(5):
    ys = [y for y in range(5) if (x + 5*y) < 16]
    col_pairs_sha3.append([(ys[i], ys[j]) for i in range(len(ys)) for j in range(i+1, len(ys))])

n_vars = 1080; mask_bits = (1 << n_vars) - 1
def a0_bit_sha3(x, y, z):
    ln = x + 5*y
    if ln < 16: return 1 << (64*ln + z)
    if ln == 16:
        if z < 56: return 1 << (1024 + z)
        return (((0x86 >> (z - 56)) & 1) << n_vars)
    return 0
C0 = [[0]*64 for _ in range(5)]
for x in range(5):
    for z in range(64):
        f = 0
        for y in range(5): f ^= a0_bit_sha3(x, y, z)
        C0[x][z] = f
D0 = [[C0[(x+4)%5][z] ^ C0[(x+1)%5][(z-1)&63] for z in range(64)] for x in range(5)]

sha3_hits = []
for x1, x2, x3 in itertools.combinations(range(5), 3):
    for p1 in col_pairs_sha3[x1]:
        for p2 in col_pairs_sha3[x2]:
            for p3 in col_pairs_sha3[x3]:
                cfg = [(x1,p1),(x2,p2),(x3,p3)]
                pos = [(pi_fwd(x,y)[0], pi_fwd(x,y)[1], vid, RHO[x][y]) for vid,(x,(ya,yb)) in enumerate(cfg) for y in (ya,yb)]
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
                        for pc, val in [(((bx+1)%5, by), 0), (((bx-1)%5, by), M64)]:
                            if pc in req_b0 and req_b0[pc] != val: ok_m = False
                            req_b0[pc] = val
                    elif len(lst) == 2:
                        (ca, va, sa), (cb, vb, sb) = lst
                        if (cb - ca) % 5 == 3: ca, va, sa, cb, vb, sb = cb, vb, sb, ca, va, sa
                        a1_terms[(ca, by)] = [(va, sa), (vb, sb)]; a1_terms[(cb, by)] = [(vb, sb)]
                        for pc, val in [(((ca+1)%5, by), 0), (((ca+3)%5, by), 0), (((ca+4)%5, by), M64)]:
                            if pc in req_b0 and req_b0[pc] != val: ok_m = False
                            req_b0[pc] = val
                    else: ok_m = False
                if not ok_m: continue
                b1_by_r = {}; chi1_q = False
                for (ax, ay) in a1_terms:
                    nx, ny = pi_fwd(ax, ay)
                    for c2 in b1_by_r.get(ny, []):
                        if (nx - c2) % 5 in (0, 1, 4): chi1_q = True
                    b1_by_r.setdefault(ny, []).append(nx)
                if chi1_q: continue
                # Solve P_1 == 0!
                pivs = {}
                for col in range(5):
                    terms = [t for (ax, ay), tl in a1_terms.items() if ax == col for t in tl]
                    if not terms: continue
                    for z in range(64):
                        eq = 0
                        for vid, sh in terms: eq ^= (1 << (64*vid + ((z - sh) & 63)))
                        while eq:
                            piv = eq.bit_length() - 1
                            if piv in pivs: eq ^= pivs[piv]
                            else: pivs[piv] = eq; break
                dim_2r = 192 - len(pivs)
                # Solve constant-mask eqs on REAL 135-byte SHA3-256!
                cpivs = {}; consistent = True; n_fail = 0
                for (bx, by), val in req_b0.items():
                    ax, ay = pi_inv(bx, by); sh = RHO[ax][ay]
                    for z in range(64):
                        src_z = (z - sh) & 63
                        eq = a0_bit_sha3(ax, ay, src_z) ^ D0[ax][src_z] ^ (((val >> z) & 1) << n_vars)
                        while True:
                            m = eq & mask_bits
                            if m == 0:
                                if eq != 0: consistent = False; n_fail += 1
                                break
                            piv = m.bit_length() - 1
                            if piv in cpivs: eq ^= cpivs[piv]
                            else: cpivs[piv] = eq; break
                if consistent:
                    sha3_hits.append((dim_2r, n_vars - len(cpivs), cfg, pivs, cpivs))
                else:
                    print(f"    cfg={cfg}: dim_2r={dim_2r}, n_inconsistent_eqs={n_fail}")

print(f"\n=== REAL 1-BLOCK 135-BYTE NIST FIPS 202 `SHA3-256`: {len(sha3_hits)} REAL CONSISTENT 3-COL 2R-LINEAR CONFIGS!! ===", flush=True)
if sha3_hits:
    sha3_hits.sort(key=lambda r: (r[0], r[1]), reverse=True)
    dim_2r, free_b, cfg, pivs, cpivs = sha3_hits[0]
    print(f"  BEST REAL SHA3-256 1-BLOCK 2R-LINEAR STRUCTURE: dim_2r = {dim_2r} bits, free_base = {free_b} bits, cfg = {cfg}!!", flush=True)
    free_cols = [c for c in range(192) if c not in pivs]
    basis = []
    for fc in free_cols:
        vec = 1 << fc
        for piv in sorted(pivs.keys()):
            if (pivs[piv] & vec).bit_count() & 1: vec |= (1 << piv)
        basis.append((vec & M64, (vec >> 64) & M64, (vec >> 128) & M64))
    sol = 0
    for piv in sorted(cpivs.keys()):
        eq = cpivs[piv]; rhs = (eq >> n_vars) & 1
        if ((eq & sol).bit_count() ^ rhs) & 1: sol |= (1 << piv)
    # Convert base solution to 135-byte message!
    base_bytes = bytearray(135)
    for ln in range(16): base_bytes[8*ln:8*ln+8] = ((sol >> (64*ln)) & M64).to_bytes(8, "little")
    base_bytes[128:135] = ((sol >> 1024) & ((1<<56)-1)).to_bytes(7, "little")
    A_base = sha3_256_bytes_to_state(bytes(base_bytes))
    def make_st(mv):
        u = v = w = 0
        for i in range(len(basis)):
            if (mv >> i) & 1: u ^= basis[i][0]; v ^= basis[i][1]; w ^= basis[i][2]
        A = [list(r) for r in A_base]
        for vid, (x, (ya, yb)) in enumerate(cfg):
            val = (u, v, w)[vid]; A[x][ya] ^= val; A[x][yb] ^= val
        return A
    # Verify deg(A_2) == 1!
    f0 = keccak_f1600_r(make_st(0), 2)
    fs = [keccak_f1600_r(make_st(1 << i), 2) for i in range(dim_2r)]
    nl = 0
    for i in range(min(dim_2r, 20)):
        for j in range(i+1, min(dim_2r, 20)):
            fij = keccak_f1600_r(make_st((1 << i) | (1 << j)), 2)
            if any(f0[x][y]^fs[i][x][y]^fs[j][x][y]^fij[x][y] for x in range(5) for y in range(5)): nl += 1
    print(f"  REAL 1-BLOCK SHA3-256 VERIFY: R2 nonlin = {nl}/190!!", flush=True)
    if nl == 0 and dim_2r >= 17:
        t0 = time.time()
        s6 = [[0]*5 for _ in range(5)]
        for t in range(1 << 17):
            st = keccak_f1600_r(make_st(t), 6)
            for x in range(5):
                for y in range(5): s6[x][y] ^= st[x][y]
        nz = sum(1 for x in range(5) for y in range(5) if s6[x][y] != 0)
        print(f"  *** LIVE FULL 6-ROUND REAL NIST `SHA3-256` 17-BIT CUBE (131,072 calls, {time.time()-t0:.2f}s): nonzero_lanes={nz}/25 => {'ALL 1600 BITS EXACT ZERO-SUM ON FULL 6-ROUND SHA3-256!!' if nz == 0 else 'NONZERO'} ***", flush=True)

# PART 2: Fixed 4-column `C3` (`Keccak[r=1440, c=160]`) `P_0 = P_1 = 0` & `P_2 = 0` search!
print("\n=== PART 2: FIXED 4-COLUMN (8-LANE) `P_0 = P_1 = 0` & `P_2 = 0` SEARCH ON `C3 Keccak[r=1440, c=160]` ===", flush=True)
col_pairs_c3 = []
for x in range(5):
    ys = [y for y in range(5) if (x + 5*y) < 22]
    col_pairs_c3.append([(ys[i], ys[j]) for i in range(len(ys)) for j in range(i+1, len(ys))])

n_chi0 = n_chi1 = n_ok = 0; best_d2 = 0; best_d3 = 0; best_c2 = None; best_c3 = None
for x1, x2, x3, x4 in itertools.combinations(range(5), 4):
    for q1 in col_pairs_c3[x1]:
        for q2 in col_pairs_c3[x2]:
            for q3 in col_pairs_c3[x3]:
                for q4 in col_pairs_c3[x4]:
                    cfg = [(x1,q1),(x2,q2),(x3,q3),(x4,q4)]
                    pos = [(pi_fwd(x,y)[0], pi_fwd(x,y)[1], vid, RHO[x][y]) for vid,(x,(ya,yb)) in enumerate(cfg) for y in (ya,yb)]
                    by_r = {}; bad = False
                    for c, rw, vid, sh in pos:
                        for c2, _, _ in by_r.get(rw, []):
                            if (c - c2) % 5 in (0, 1, 4): bad = True; break
                        if bad: break
                        by_r.setdefault(rw, []).append((c, vid, sh))
                    if bad: continue
                    n_chi0 += 1
                    req_b0 = {}; a1_terms = {}; ok_m = True
                    for by, lst in by_r.items():
                        if len(lst) == 1:
                            bx, vid, sh = lst[0]; a1_terms[(bx, by)] = [(vid, sh)]
                            for pc, val in [(((bx+1)%5, by), 0), (((bx-1)%5, by), M64)]:
                                if pc in req_b0 and req_b0[pc] != val: ok_m = False
                                req_b0[pc] = val
                        elif len(lst) == 2:
                            (ca, va, sa), (cb, vb, sb) = lst
                            if (cb - ca) % 5 == 3: ca, va, sa, cb, vb, sb = cb, vb, sb, ca, va, sa
                            a1_terms[(ca, by)] = [(va, sa), (vb, sb)]; a1_terms[(cb, by)] = [(vb, sb)]
                            for pc, val in [(((ca+1)%5, by), 0), (((ca+3)%5, by), 0), (((ca+4)%5, by), M64)]:
                                if pc in req_b0 and req_b0[pc] != val: ok_m = False
                                req_b0[pc] = val
                        else: ok_m = False
                    if not ok_m: continue
                    b1_by_r = {}; chi1_q = False; b1_terms = {}
                    for (ax, ay), tl in a1_terms.items():
                        nx, ny = pi_fwd(ax, ay); rsh = RHO[ax][ay]
                        for c2 in b1_by_r.get(ny, []):
                            if (nx - c2) % 5 in (0, 1, 4): chi1_q = True
                        b1_by_r.setdefault(ny, []).append(nx)
                        b1_terms[(nx, ny)] = [(vid, (sh + rsh) & 63) for vid, sh in tl]
                    if chi1_q: continue
                    n_chi1 += 1
                    pivs = {}
                    for col in range(5):
                        terms = [t for (ax, ay), tl in a1_terms.items() if ax == col for t in tl]
                        if not terms: continue
                        for z in range(64):
                            eq = 0
                            for vid, sh in terms: eq ^= (1 << (64*vid + ((z - sh) & 63)))
                            while eq:
                                piv = eq.bit_length() - 1
                                if piv in pivs: eq ^= pivs[piv]
                                else: pivs[piv] = eq; break
                    dim_2r = 256 - len(pivs)
                    if dim_2r < 2: continue
                    n_ok += 1
                    # Check P_2 == 0 zero-leak!
                    p2 = dict(pivs)
                    for col in range(5):
                        terms = []
                        for ny, cols in b1_by_r.items():
                            if len(cols) == 1:
                                if cols[0] == col: terms.extend(b1_terms[(col, ny)])
                            else:
                                ca, cb = cols[0], cols[1]
                                if (cb - ca) % 5 == 3: ca, cb = cb, ca
                                if col == ca: terms.extend(b1_terms[(ca, ny)] + b1_terms[(cb, ny)])
                                elif col == cb: terms.extend(b1_terms[(cb, ny)])
                        if not terms: continue
                        for z in range(64):
                            eq = 0
                            for vid, sh in terms: eq ^= (1 << (64*vid + ((z - sh) & 63)))
                            while eq:
                                piv = eq.bit_length() - 1
                                if piv in p2: eq ^= p2[piv]
                                else: p2[piv] = eq; break
                    dim_3r = 256 - len(p2)
                    if dim_2r > best_d2: best_d2 = dim_2r; best_c2 = (dim_2r, dim_3r, len(req_b0), cfg)
                    if dim_3r > best_d3: best_d3 = dim_3r; best_c3 = (dim_2r, dim_3r, len(req_b0), cfg)
print(f"  4-col C3: chi0_ok={n_chi0}, chi1_ok={n_chi1}, d2>=2={n_ok} | MAX dim_2r={best_d2} {best_c2} | MAX dim_3r={best_d3} {best_c3}", flush=True)
