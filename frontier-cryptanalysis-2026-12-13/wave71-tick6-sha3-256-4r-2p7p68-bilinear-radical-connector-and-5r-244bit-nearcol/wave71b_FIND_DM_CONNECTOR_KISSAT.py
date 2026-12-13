#!/usr/bin/env python3
"""
Wave 71B (TICK 6):
  1. Find ALL 8 6-bit RHO cycles in Keccak-f[1600] and verify exact 2r & 3r SHA3-256 collision prob!
  2. Set target ΔB_1 = dA_cyc (6 bits in ker(theta_2)!), compute ΔA_1 = L^{-1}(ΔB_1).
  3. Encode `DDT(L(ΔM)[r], ΔA_1[r]) > 0` for all 320 rows r (135-byte FIPS 202 SHA3-256, Δcap=0, Δpad=0)
     into CNF and solve with Kissat for ΔM!
"""
import itertools, subprocess, tempfile, time, os, hashlib, random

RHO = [[0]*5 for _ in range(5)]
x, y = 1, 0
for t in range(24):
    RHO[x][y] = ((t + 1) * (t + 2) // 2) % 64
    x, y = y, (2*x + 3*y) % 5

def gen_rc(nr=24):
    rc = []; r = 1
    for _ in range(nr):
        c = 0
        for j in range(7):
            if r & 1: c ^= 1 << ((1 << j) - 1)
            r = ((r << 1) ^ (0x71 if (r & 0x80) else 0)) & 0xFF
        rc.append(c)
    return rc
RC = gen_rc(24)

def rol64(v, s): s &= 63; return ((v << s) | (v >> (64 - s))) & ((1 << 64) - 1)

def keccak_p(st, nr):
    A = [row[:] for row in st]
    for ir in range(nr):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5): A[x][y] ^= D[x]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rol64(A[x][y], RHO[x][y])
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y]) & B[(x+2)%5][y])
        A[0][0] ^= RC[ir]
    return A

def chi5(v):
    out = 0
    for i in range(5):
        b0 = (v >> i) & 1; b1 = (v >> ((i+1)%5)) & 1; b2 = (v >> ((i+2)%5)) & 1
        out |= (b0 ^ ((1 ^ b1) & b2)) << i
    return out

DDT = [[0]*32 for _ in range(32)]
EQS = {}
for dx in range(32):
    for x0 in range(32):
        DDT[dx][chi5(x0) ^ chi5(x0 ^ dx)] += 1
    for dy in range(32):
        if DDT[dx][dy] > 0:
            EQS[(dx, dy)] = 5 - (DDT[dx][dy].bit_length() - 1)

def invert_320():
    M = [0] * 320; I = [1 << i for i in range(320)]
    for x in range(5):
        for z in range(64):
            r = x*64 + z
            M[r] = (1 << (x*64 + z)) | (1 << (((x-1)%5)*64 + z)) | (1 << (((x+1)%5)*64 + ((z-1)%64)))
    for col in range(320):
        piv = next(r for r in range(col, 320) if (M[r] >> col) & 1)
        M[col], M[piv] = M[piv], M[col]; I[col], I[piv] = I[piv], I[col]
        for r in range(320):
            if r != col and ((M[r] >> col) & 1): M[r] ^= M[col]; I[r] ^= I[col]
    return I
THETA_PAR_INV = invert_320()

def theta_fwd(st):
    C = [st[x][0]^st[x][1]^st[x][2]^st[x][3]^st[x][4] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    return [[st[x][y] ^ D[x] for y in range(5)] for x in range(5)]

def theta_inv(st):
    Cp = [st[x][0]^st[x][1]^st[x][2]^st[x][3]^st[x][4] for x in range(5)]
    cp_vec = 0
    for x in range(5): cp_vec |= Cp[x] << (x*64)
    c_vec = 0
    for r in range(320):
        if bin(THETA_PAR_INV[r] & cp_vec).count("1") & 1: c_vec |= 1 << r
    d_vec = c_vec ^ cp_vec
    D = [(d_vec >> (x*64)) & ((1<<64)-1) for x in range(5)]
    return [[st[x][y] ^ D[x] for y in range(5)] for x in range(5)]

def pi_rho_fwd(st):
    B = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): B[y][(2*x+3*y)%5] = rol64(st[x][y], RHO[x][y])
    return B

def pi_rho_inv(B):
    st = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): st[x][y] = rol64(B[y][(2*x+3*y)%5], -RHO[x][y])
    return st

# 1. Enumerate ALL 8 6-bit RHO cycles cleanly!
seen = set(); cycles = []
for c0, c1, c2 in itertools.combinations(range(5), 3):
    for d0, d1, d2 in itertools.permutations(range(5), 3):
        z0 = 0
        z1 = (z0 + RHO[c0][d1] - RHO[c1][d1]) % 64
        z2 = (z1 + RHO[c1][d2] - RHO[c2][d2]) % 64
        if (z2 + RHO[c2][d0] - RHO[c0][d0]) % 64 == 0:
            pts = frozenset([(c0,d0,z0),(c0,d1,z0),(c1,d1,z1),(c1,d2,z1),(c2,d2,z2),(c2,d0,z2)])
            canon = min(frozenset((x,y,(z-s)%64) for x,y,z in pts) for s in range(64))
            if canon in seen: continue
            seen.add(canon)
            pts_l = sorted(pts)
            b_pts = [(y, (2*x+3*y)%5, (z+RHO[x][y])%64) for x,y,z in pts_l]
            b2_pts = [(y, (2*x+3*y)%5, (z+RHO[x][y])%64) for x,y,z in b_pts]
            r1 = sum(1 for x,y,z in b_pts if y == 0)
            r2 = sum(1 for x,y,z in b2_pts if y == 0)
            dig2 = sum(1 for x,y,z in b2_pts if y == 0 and x < 4)
            cycles.append((dig2, r2, r1, pts_l, b_pts, b2_pts))

cycles.sort()
print(f"[1] ALL {len(cycles)} distinct 6-bit RHO cycles in Keccak-f[1600]:")
for i, (dig2, r2, r1, pts, b_pts, b2_pts) in enumerate(cycles):
    print(f"  cyc[{i}]: dig_b2={dig2}, row0_b2={r2}, row0_b1={r1}, pts={pts}")

# Empirical 2-round & 3-round collision probability from ΔA_0 = best_cyc!
best_cyc = cycles[0]
dA_cyc = [[0]*5 for _ in range(5)]
for x,y,z in best_cyc[3]: dA_cyc[x][y] |= 1 << z
rng = random.Random(42)
h1 = h2 = h3 = 0; N_TEST = 40000
for _ in range(N_TEST):
    A = [[rng.getrandbits(64) for _ in range(5)] for _ in range(5)]
    Ap = [[A[x][y] ^ dA_cyc[x][y] for y in range(5)] for x in range(5)]
    A1 = keccak_p(A, 1); A1p = keccak_p(Ap, 1)
    if all(A1[x][0] == A1p[x][0] for x in range(4)): h1 += 1
    A2 = keccak_p(A1, 1); A2p = keccak_p(A1p, 1)
    if all(A2[x][0] == A2p[x][0] for x in range(4)): h2 += 1
    A3 = keccak_p(A2, 1); A3p = keccak_p(A2p, 1)
    if all(A3[x][0] == A3p[x][0] for x in range(4)): h3 += 1
print(f"\n[EMPIRICAL random A, ΔA=cyc[0] (row0_b2={best_cyc[1]}) over {N_TEST}]: 1r={h1}, 2r={h2}, 3r={h3}")

# Also test from ΔB_1 = dA_cyc (so R_1 chi_1 maps ΔB_1 -> ΔA_2 = dA_cyc, then R_2 + R_3 = 2r!)
# Wait: test directly from B_1 with ΔB_1 = dA_cyc through chi_1 + R_2 + R_3 (= 3 chi layers -> 4-round SHA3-256!)
def chi_iota(B, ir):
    A = [[B[x][y] ^ ((~B[(x+1)%5][y]) & B[(x+2)%5][y]) for y in range(5)] for x in range(5)]
    A[0][0] ^= RC[ir]
    return A

h_3chi = 0
for _ in range(N_TEST):
    B1 = [[rng.getrandbits(64) for _ in range(5)] for _ in range(5)]
    B1p = [[B1[x][y] ^ dA_cyc[x][y] for y in range(5)] for x in range(5)]
    A2 = chi_iota(B1, 1); A2p = chi_iota(B1p, 1)
    # 2 more full rounds: ir=2, 3 -> A4!
    A4 = keccak_p(A2, 2); A4p = keccak_p(A2p, 2) # note RC offset doesn't affect diff!
    if all(A4[x][0] == A4p[x][0] for x in range(4)): h_3chi += 1
print(f"[EMPIRICAL random B1, ΔB1=cyc[0] -> 3 chi layers (4r SHA3-256!) over {N_TEST}]: hits={h_3chi}")

# 2. Kissat SAT solve for ΔM (135-byte SHA3-256, Δcap=0, Δpad=0) -> DDT(L(ΔM), L^-1(dA_cyc)) > 0!
dA1_target = theta_inv(pi_rho_inv(dA_cyc))
hw_t = sum(bin(dA1_target[x][y]).count("1") for x in range(5) for y in range(5))
zrows = sum(1 for y in range(5) for z in range(64) if all(((dA1_target[x][y]>>z)&1)==0 for x in range(5)))
print(f"\n[2] Target dA1 = L^-1(cyc[0]): hw={hw_t}, zero_rows={zrows}/320")

class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def new(self): self.nv += 1; return self.nv
    def add(self, c): self.cl.append(c)
    def xor2(self, a, b):
        if a == 0: return b
        if b == 0: return a
        o = self.new()
        self.cl.extend([[-o,a,b],[-o,-a,-b],[o,-a,b],[o,a,-b]])
        return o
    def xor_list(self, xs):
        xs = [v for v in xs if v != 0]
        if not xs: return 0
        cur = xs[0]
        for v in xs[1:]: cur = self.xor2(cur, v)
        return cur

def solve_dm(dA1, max_eq_per_row=4, seed=1, tlim=30):
    cnf = CNF()
    dm = [[[0]*64 for _ in range(5)] for _ in range(5)]
    dm_vars = []
    for i in range(17):
        x, y = i % 5, i // 5
        nb = 56 if i == 16 else 64
        for z in range(nb):
            v = cnf.new(); dm[x][y][z] = v; dm_vars.append((x, y, z, v))
    C = [[cnf.xor_list([dm[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B0 = [[[0]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5; r = RHO[x][y]
            for z in range(64): B0[bx][by][(z + r) % 64] = cnf.xor2(dm[x][y][z], D[x][z])
    for by in range(5):
        for bz in range(64):
            dy = sum((((dA1[bx][by] >> bz) & 1) << bx) for bx in range(5))
            vs = [B0[bx][by][bz] for bx in range(5)]
            for dx in range(32):
                ok = (DDT[dx][dy] > 0) and (EQS[(dx, dy)] <= max_eq_per_row)
                if not ok:
                    clause = []; skip = False
                    for bx in range(5):
                        bit = (dx >> bx) & 1; v = vs[bx]
                        if v == 0:
                            if bit == 1: skip = True; break
                        else: clause.append(-v if bit else v)
                    if not skip: cnf.add(clause)
    t0 = time.time()
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tlim}", fn],
                         capture_output=True, text=True)
    os.unlink(fn)
    dt = time.time() - t0
    if res.returncode == 10:
        vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        dm_st = [[0]*5 for _ in range(5)]
        for x, y, z, v in dm_vars:
            if v in vals: dm_st[x][y] |= 1 << z
        dB0 = pi_rho_fwd(theta_fwd(dm_st))
        tot_eq = 0
        for by in range(5):
            for bz in range(64):
                dx = sum((((dB0[bx][by] >> bz) & 1) << bx) for bx in range(5))
                dy = sum((((dA1[bx][by] >> bz) & 1) << bx) for bx in range(5))
                assert DDT[dx][dy] > 0
                tot_eq += EQS[(dx, dy)]
        print(f"  [KISSAT SAT in {dt:.2f}s] max_eq={max_eq_per_row}: total_linear_eqs = {tot_eq} / 1080 (FREE DIM = {1080 - tot_eq}!)")
        return dm_st, tot_eq
    else:
        print(f"  [KISSAT RC={res.returncode} in {dt:.2f}s] max_eq={max_eq_per_row}")
        return None, None

solve_dm(dA1_target, max_eq_per_row=4, seed=1, tlim=30)
solve_dm(dA1_target, max_eq_per_row=3, seed=1, tlim=30)
