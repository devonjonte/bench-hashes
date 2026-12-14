import time, subprocess, random, json

def gen_rc(n=24):
    rcs, r = [], 1
    for _ in range(n):
        c = 0
        for j in range(7):
            if r & 1: c ^= 1 << ((1 << j) - 1)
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
def rol32(x, r):
    r %= 32
    return ((x << r) | (x >> (32 - r))) & 0xFFFFFFFF if r else x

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
def full_asym32(A):
    return sum(bin(asym32_word(A[i])).count("1") for i in range(25))
def dig_asym32(A):
    return sum(bin(asym32_word(A[i])).count("1") for i in range(4))

def chi5(x):
    out = 0
    for i in range(5):
        b0 = (x >> i) & 1; b1 = (x >> ((i+1)%5)) & 1; b2 = (x >> ((i+2)%5)) & 1
        out |= (b0 ^ ((1 ^ b1) & b2)) << i
    return out

DDT = [[0]*32 for _ in range(32)]
FIBER = [[[] for _ in range(32)] for _ in range(32)]
for dx in range(32):
    for x in range(32):
        dy = chi5(x) ^ chi5(x ^ dx)
        DDT[dx][dy] += 1
        FIBER[dx][dy].append(x)

# Exact affine equations (mask, rhs) defining FIBER[dx][dy] for any valid (dx, dy)
def fiber_affine_eqs(dx, dy):
    pts = FIBER[dx][dy]
    assert len(pts) > 0
    eqs = []
    # Find all linear forms m in 1..31 that are constant on pts, then reduce to basis
    basis_m = []
    basis_r = []
    for m in range(1, 32):
        v0 = bin(m & pts[0]).count("1") & 1
        if all((bin(m & p).count("1") & 1) == v0 for p in pts[1:]):
            # Reduce m against basis_m
            cm, cr = m, v0
            for bm, br in zip(basis_m, basis_r):
                if cm & (1 << (bm.bit_length() - 1)):
                    cm ^= bm; cr ^= br
            if cm:
                # Insert sorted by MSB
                basis_m.append(cm); basis_r.append(cr)
                # Keep upper-triangular
                order = sorted(range(len(basis_m)), key=lambda i: -basis_m[i].bit_length())
                basis_m = [basis_m[i] for i in order]
                basis_r = [basis_r[i] for i in order]
    assert (1 << (5 - len(basis_m))) == len(pts)
    return list(zip(basis_m, basis_r))

# Exact affine formula for chi5(x) on FIBER[dx][dy] when hw(dx) >= 2 (Wave 72 Theorem!):
def fiber_chi5_affine(dx, dy):
    pts = FIBER[dx][dy]
    assert bin(dx).count("1") >= 2 and len(pts) > 0
    # For each output bit j in 0..4, find (mask, const) such that ((chi5(p) >> j) & 1) == parity(mask & p) ^ const for all p in pts
    res = []
    for j in range(5):
        found = None
        for m in range(32):
            vals = set(((chi5(p) >> j) & 1) ^ (bin(m & p).count("1") & 1) for p in pts)
            if len(vals) == 1:
                found = (m, next(iter(vals)))
                break
        assert found is not None, f"Wave 72 violated at dx={dx} dy={dy} j={j}!"
        res.append(found)
    return res

# Build exact L^{-1} on 800-bit quotient
M = [0]*160
for x in range(5):
    for z in range(32):
        M[x*32 + z] = (1 << (x*32 + z)) | (1 << (((x-1)%5)*32 + z)) | (1 << (((x+1)%5)*32 + ((z-1)%32)))
aug = [M[i] | (1 << (160 + i)) for i in range(160)]
for col in range(160):
    piv = next(r for r in range(col, 160) if (aug[r] >> col) & 1)
    aug[col], aug[piv] = aug[piv], aug[col]
    for r in range(160):
        if r != col and ((aug[r] >> col) & 1): aug[r] ^= aug[col]
Minv = [aug[i] >> 160 for i in range(160)]

def apply_L_inv_32(B_asym):
    T = [0]*25
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5
            T[x + 5*y] = rol32(B_asym[bx + 5*by], -RHO[x][y])
    Cp = [T[x]^T[x+5]^T[x+10]^T[x+15]^T[x+20] for x in range(5)]
    cp_vec = 0
    for x in range(5): cp_vec |= Cp[x] << (32*x)
    C = [0]*5
    for x in range(5):
        w = 0
        for z in range(32):
            if bin(Minv[x*32 + z] & cp_vec).count("1") & 1: w |= (1 << z)
        C[x] = w
    D = [C[(x-1)%5] ^ rol32(C[(x+1)%5], 1) for x in range(5)]
    return [T[x + 5*y] ^ D[x] for y in range(5) for x in range(5)]

def apply_L_32(A_asym):
    C = [A_asym[x]^A_asym[x+5]^A_asym[x+10]^A_asym[x+15]^A_asym[x+20] for x in range(5)]
    D = [C[(x-1)%5] ^ rol32(C[(x+1)%5], 1) for x in range(5)]
    B = [0]*25
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5
            B[bx + 5*by] = rol32(A_asym[x + 5*y] ^ D[x], RHO[x][y])
    return B

# Stage 1: tiny SAT over ONLY the 544/672 asymmetry bits dA0!
# Require: dA0[rate..24] == 0, AND for every row (y, z) of dB1 = L(dA0), DDT[dB1_row][dA1_row] > 0!
# Optionally require hw(dB1_row) >= 2 on ALL 160 rows (strict Wave 72 100%-affine A_1!) or allow hw==0 when dy==0!
class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def new(self): self.nv += 1; return self.nv
    def fix(self, v, val): self.cl.append([v if val else -v])
    def xor2(self, a, b):
        c = self.new()
        self.cl.append([-a,-b,-c]); self.cl.append([a,b,-c])
        self.cl.append([a,-b,c]);   self.cl.append([-a,b,c])
        return c
    def xor_list(self, vs):
        cur = vs[0]
        for v in vs[1:]: cur = self.xor2(cur, v)
        return cur

def solve_dA0_for_A2(profile, dxs_b2, force_all_hw2=False):
    rc0_asym = asym32_word(RC[0])
    rc1_asym = asym32_word(RC[1])
    rc1_bits = [b for b in range(32) if (rc1_asym >> b) & 1]
    dB2 = [0]*25
    for idx_z, z in enumerate(rc1_bits):
        dx = dxs_b2[idx_z]
        for l in range(5):
            if (dx >> l) & 1: dB2[l] |= (1 << z)
    dA1 = apply_L_inv_32(dB2)
    dA1[0] ^= rc0_asym

    rate_lanes = 17 if profile == "sha3-256" else 21
    cnf = CNF()
    dA0 = [[cnf.new() for _ in range(32)] for _ in range(25)]
    for lane in range(rate_lanes, 25):
        for z in range(32): cnf.fix(dA0[lane][z], 0)
    # Encode dB1 = L_32(dA0)
    C = [[cnf.xor_list([dA0[x+5*y][z] for y in range(5)]) for z in range(32)] for x in range(5)]
    D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%32]) for z in range(32)] for x in range(5)]
    dB1 = [[0]*32 for _ in range(25)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5
            r = RHO[x][y] % 32
            for z in range(32):
                dB1[bx + 5*by][(z + r) % 32] = cnf.xor2(dA0[x + 5*y][z], D[x][z])

    # For each of 160 rows, forbid invalid dx values for dy = dA1_row
    for y in range(5):
        for z in range(32):
            dy = sum(((dA1[5*y + l] >> z) & 1) << l for l in range(5))
            row_vs = [dB1[5*y + l][z] for l in range(5)]
            for dx in range(32):
                ok = (DDT[dx][dy] > 0)
                if force_all_hw2 and bin(dx).count("1") < 2:
                    ok = False
                if not ok:
                    # Forbid row_vs == dx
                    cnf.cl.append([(-row_vs[l] if ((dx >> l) & 1) else row_vs[l]) for l in range(5)])

    fn = f"/tmp/w81a3_{profile}_hw2{int(force_all_hw2)}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", fn], capture_output=True, text=True, timeout=30)
    dt = time.time() - t0
    if res.returncode != 10:
        return None, dt, dA1, dB2
    vals = {}
    for line in res.stdout.splitlines():
        if line.startswith("v "):
            for tok in line.split()[1:]:
                v = int(tok)
                if v != 0: vals[abs(v)] = 1 if v > 0 else 0
    sol_dA0 = [sum((vals.get(dA0[lane][z], 0) << z) for z in range(32)) for lane in range(25)]
    return sol_dA0, dt, dA1, dB2

# Stage 2: Pure GF(2) Gaussian elimination on A0_lo (rate_lanes * 32 variables!)
# Variables: bit idx = lane*32 + z for lane in 0..rate_lanes-1, z in 0..31.
# A0[lane][z] = var(lane, z); A0[lane][z+32] = var(lane, z) ^ ((dA0[lane] >> z) & 1).
# Capacity lanes are 0 (both halves = 0, constant 0).
# Padding byte: top byte of pad_lane (bits 56..63 = z in 24..31 of upper half!) = pad_byte
#   => A0[pad_lane][z+32] = (pad_byte >> (z-24)) & 1 => var(pad_lane, z) = ((pad_byte >> (z-24)) & 1) ^ ((dA0[pad_lane] >> z) & 1)!
def build_linear_family_A2(profile, sol_dA0, dA1, dxs_b2):
    rate_lanes, pad_lane, pad_byte = (17, 16, 0x86) if profile == "sha3-256" else (21, 20, 0x9F)
    nvars = rate_lanes * 32
    # Represent any affine form in x[0..nvars-1] as (mask_int, const_bit)
    # Build A0_lo and A0_hi affine forms:
    A0_lo = [[(0, 0) for _ in range(32)] for _ in range(25)]
    A0_hi = [[(0, 0) for _ in range(32)] for _ in range(25)]
    for lane in range(rate_lanes):
        for z in range(32):
            m = 1 << (lane*32 + z)
            db = (sol_dA0[lane] >> z) & 1
            A0_lo[lane][z] = (m, 0)
            A0_hi[lane][z] = (m, db)

    def axor(p, q): return (p[0] ^ q[0], p[1] ^ q[1])

    # Compute B1_lo (and B1_hi = B1_lo ^ dB1) as affine forms!
    # Wait: full 64-bit L mixes lo and hi via rol64! So represent full 64-bit A0[lane][0..63]!
    A0_64 = [A0_lo[l] + A0_hi[l] for l in range(25)]
    C64 = [[(0,0) for _ in range(64)] for _ in range(5)]
    for x in range(5):
        for z in range(64):
            acc = (0, 0)
            for y in range(5): acc = axor(acc, A0_64[x+5*y][z])
            C64[x][z] = acc
    D64 = [[axor(C64[(x-1)%5][z], C64[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B1_64 = [[(0,0) for _ in range(64)] for _ in range(25)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5
            r = RHO[x][y]
            for z in range(64):
                B1_64[bx + 5*by][(z + r) % 64] = axor(A0_64[x + 5*y][z], D64[x][z])

    dB1 = apply_L_32(sol_dA0)
    # Collect linear equations (mask, rhs):
    eqs = []
    # 1. Padding byte on A0_64[pad_lane][56..63]:
    for b in range(8):
        m, c = A0_64[pad_lane][56 + b]
        eqs.append((m, c ^ ((pad_byte >> b) & 1)))

    # 2. For every row (y, z in 0..31), require B1_64[5*y+l][z] in FIBER[dx][dy]!
    # AND compute A1_64[5*y+l][z] & [z+32] as affine forms (requires hw(dx) >= 2 on ALL 160 rows, or check!)
    hw1_rows = 0; hw0_rows = 0
    A1_64 = [[None]*64 for _ in range(25)]
    for y in range(5):
        for z in range(32):
            dx = sum(((dB1[5*y + l] >> z) & 1) << l for l in range(5))
            dy = sum(((dA1[5*y + l] >> z) & 1) << l for l in range(5))
            assert DDT[dx][dy] > 0
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc = (0, 0)
                for l in range(5):
                    if (fm >> l) & 1: acc = axor(acc, B1_64[5*y + l][z])
                eqs.append((acc[0], acc[1] ^ fr))
            hw = bin(dx).count("1")
            if hw >= 2:
                aff = fiber_chi5_affine(dx, dy)
                for j in range(5):
                    am, ac = aff[j]
                    acc = (0, ac)
                    for l in range(5):
                        if (am >> l) & 1: acc = axor(acc, B1_64[5*y + l][z])
                    # Add RC[0] on lane 0:
                    rc_lo = ((RC[0] >> z) & 1) if (y == 0 and j == 0) else 0
                    rc_hi = ((RC[0] >> (z+32)) & 1) if (y == 0 and j == 0) else 0
                    A1_64[5*y + j][z] = (acc[0], acc[1] ^ rc_lo)
                    # Since chi5(x^dx) = chi5(x) ^ dy, A1_hi = chi5(x) ^ dy ^ rc_hi = A1_lo ^ rc_lo ^ dy ^ rc_hi!
                    dy_j = (dy >> j) & 1
                    A1_64[5*y + j][z + 32] = (acc[0], acc[1] ^ dy_j ^ rc_hi)
            elif hw == 1: hw1_rows += 1
            else: hw0_rows += 1

    # 3. If ALL 160 rows have hw >= 2, then A1_64 is 100% AFFINE-LINEAR!
    #    So B2_64 = L(A1_64) is 100% AFFINE-LINEAR, and the 3 slices of Row 0 of B2 just add ~9 linear eqs!
    if hw1_rows == 0 and hw0_rows == 0:
        C2 = [[(0,0) for _ in range(64)] for _ in range(5)]
        for x in range(5):
            for z in range(64):
                acc = (0, 0)
                for y in range(5): acc = axor(acc, A1_64[x+5*y][z])
                C2[x][z] = acc
        D2 = [[axor(C2[(x-1)%5][z], C2[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B2_row0 = [[(0,0) for _ in range(64)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                bx, by = y, (2*x + 3*y) % 5
                if by == 0:
                    r = RHO[x][y]
                    for z in range(64):
                        B2_row0[bx][(z + r) % 64] = axor(A1_64[x + 5*y][z], D2[x][z])
        rc1_bits = [b for b in range(32) if (asym32_word(RC[1]) >> b) & 1]
        for idx_z, z in enumerate(rc1_bits):
            dx = dxs_b2[idx_z]
            for fm, fr in fiber_affine_eqs(dx, 1):
                acc = (0, 0)
                for l in range(5):
                    if (fm >> l) & 1: acc = axor(acc, B2_row0[l][z])
                eqs.append((acc[0], acc[1] ^ fr))

    # Solve GF(2) linear system eqs over nvars variables!
    pivots = {}
    inconsistent = False
    for m, rhs in eqs:
        cm, cr = m, rhs
        while cm:
            msb = cm.bit_length() - 1
            if msb in pivots:
                pm, pr = pivots[msb]
                cm ^= pm; cr ^= pr
            else:
                pivots[msb] = (cm, cr)
                break
        else:
            if cr:
                inconsistent = True
                break
    rank = len(pivots)
    dim = nvars - rank
    if inconsistent:
        return None, dim, rank, (hw0_rows, hw1_rows)

    # Back-substitute to get particular solution x0 and basis vectors!
    free_vars = [v for v in range(nvars) if v not in pivots]
    piv_order = sorted(pivots.keys())
    def solve_with_free(free_assign):
        x = dict(free_assign)
        for p in piv_order:
            pm, pr = pivots[p]
            val = pr
            rem = pm ^ (1 << p)
            while rem:
                lb = (rem & -rem).bit_length() - 1
                val ^= x[lb]
                rem ^= (1 << lb)
            x[p] = val
        return sum((x[i] << i) for i in range(nvars))

    x0 = solve_with_free({v: 0 for v in free_vars})
    basis = []
    for fv in free_vars:
        fa = {v: 0 for v in free_vars}; fa[fv] = 1
        basis.append(solve_with_free(fa) ^ x0)
    return (x0, basis), dim, rank, (hw0_rows, hw1_rows)

def x_to_A0(x_int, sol_dA0, rate_lanes):
    A0 = [0]*25
    for lane in range(rate_lanes):
        lo = (x_int >> (lane*32)) & 0xFFFFFFFF
        hi = lo ^ sol_dA0[lane]
        A0[lane] = lo | (hi << 32)
    return A0

if __name__ == "__main__":
    for profile in ["sha3-256", "turboshake128"]:
        rate_lanes, pad_lane, pad_byte = (17, 16, 0x86) if profile == "sha3-256" else (21, 20, 0x9F)
        print(f"\n================ {profile.upper()} (rate={rate_lanes} lanes) 100%-SYM A_2 LINEAR FAMILY ================")
        for dxs in [(9, 17, 17), (17, 9, 17), (17, 17, 9), (9, 9, 17), (9, 9, 9), (1, 1, 1)]:
            sol_dA0, dt, dA1, dB2 = solve_dA0_for_A2(profile, dxs, force_all_hw2=True)
            if sol_dA0 is None:
                print(f"  dxs={dxs} all_hw2=True: UNSAT in {dt:.2f}s")
                continue
            fam, dim, rank, (h0, h1) = build_linear_family_A2(profile, sol_dA0, dA1, dxs)
            if fam is None:
                print(f"  dxs={dxs} all_hw2=True: SAT dA0 ({dt:.2f}s) -> Stage-2 INCONSISTENT (rank={rank})")
                continue
            x0, basis = fam
            # Verify 1,000 random draws LIVE!!
            rng = random.Random(42)
            ok = 0; min_d4 = 999; min_d5 = 999; min_d6 = 999
            for _ in range(1000):
                x = x0
                for bvec in basis:
                    if rng.getrandbits(1): x ^= bvec
                A = x_to_A0(x, sol_dA0, rate_lanes)
                assert (A[pad_lane] >> 56) == pad_byte and all(A[l] == 0 for l in range(rate_lanes, 25))
                A1 = k_round(A, RC[0]); A2 = k_round(A1, RC[1])
                assert full_asym32(A2) == 0, f"FAIL A2 asym={full_asym32(A2)}"
                A3 = k_round(A2, RC[2]); A4 = k_round(A3, RC[3]); A5 = k_round(A4, RC[4]); A6 = k_round(A5, RC[5])
                ok += 1
                min_d4 = min(min_d4, dig_asym32(A4))
                min_d5 = min(min_d5, dig_asym32(A5))
                min_d6 = min(min_d6, dig_asym32(A6))
            print(f"  *** JACKPOT! dxs={dxs}: dA0 SAT in {dt:.2f}s | EXACT AFFINE FAMILY dim = {dim} (2^{dim} msgs!) | rank={rank} | LIVE VERIFIED {ok}/1000 (100.000% sym A_2!) | min digAsym(4,5,6)=({min_d4},{min_d5},{min_d6}) ***")
            break
