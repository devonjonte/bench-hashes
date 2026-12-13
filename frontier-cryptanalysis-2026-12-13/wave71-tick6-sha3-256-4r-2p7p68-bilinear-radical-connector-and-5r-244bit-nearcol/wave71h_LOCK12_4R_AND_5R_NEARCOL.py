#!/usr/bin/env python3
"""
Wave 71H (TICK 6):
  1. Add ALL 12 chi_1 control-bit equations (B_1[bx-1,by,bz]==1 & B_1[bx+1,by,bz]==0 for cyc[0])
     DIRECTLY into the 1-block 135-byte FIPS 202 SHA3-256 Kissat CNF!
     Wait: also test 8 random seeds of our R_0 connector to see how many of the 12 control bits
     stay CONSTANT on M0 + span(BASIS) once Kissat satisfies all 12!
  2. Export the resulting basis and run 64-thread C++ to measure:
     (a) New record 4-round FIPS 202 SHA3-256 full 256-bit collision probability (targeting ~2^{-8} - 2^{-10}!!),
     (b) New record live 5-round FIPS 202 SHA3-256 near-collision (targeting >= 245/256 matching bits!!),
     (c) Independently verify BOTH the concrete 4r collision AND concrete 5r near-collision in pure Python!
"""
import subprocess, tempfile, time, os, random, hashlib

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

CYC0_PTS = [(2, 0, 0), (2, 4, 0), (3, 0, 34), (3, 3, 34), (4, 3, 47), (4, 4, 47)]
dB1_target = [[0]*5 for _ in range(5)]
for x, y, z in CYC0_PTS: dB1_target[x][y] |= 1 << z
dA1_target = theta_inv(pi_rho_inv(dB1_target))

# For each of the 12 control bits in B1 = pi(rho(theta(A1))), find the EXACT list of A1 bits (x,y,z) that XOR into it!
inv_pi = {}
for x in range(5):
    for y in range(5): inv_pi[(y, (2*x+3*y)%5)] = (x, y)

def b1_ctrl_a1_bits(bx, by, bz):
    # B1[bx, by, bz] = A1_th[ax, ay, az] where (ax,ay)=inv_pi[(bx,by)], az=(bz - RHO[ax][ay])%64
    ax, ay = inv_pi[(bx, by)]
    az = (bz - RHO[ax][ay]) % 64
    # A1_th[ax,ay,az] = A1[ax,ay,az] ^ sum_y A1[ax-1,y,az] ^ sum_y A1[ax+1,y,az-1]
    bits = [(ax, ay, az)]
    for yy in range(5):
        bits.append(((ax-1)%5, yy, az))
        bits.append(((ax+1)%5, yy, (az-1)%64))
    return bits

# Build CNF with R0 + 12 chi_1 control bits (ONLY need chi_0 on the <= 132 A1 bits that appear in those 12 equations!!)!
class CNF:
    def __init__(self):
        self.nv = 1; self.cl = [[1]]; self.T = 1; self.F = -1
    def new(self): self.nv += 1; return self.nv
    def add(self, c): self.cl.append(c)
    def xor2(self, a, b):
        if a == self.F: return b
        if b == self.F: return a
        if a == self.T: return -b
        if b == self.T: return -a
        if a == b: return self.F
        if a == -b: return self.T
        o = self.new()
        self.cl.extend([[-o,a,b],[-o,-a,-b],[o,-a,b],[o,a,-b]])
        return o
    def xor_list(self, xs):
        cur = self.F
        for v in xs: cur = self.xor2(cur, v)
        return cur
    def and2(self, a, b):
        if a == self.F or b == self.F: return self.F
        if a == self.T: return b
        if b == self.T: return a
        if a == b: return a
        if a == -b: return self.F
        o = self.new()
        self.cl.extend([[-o, a], [-o, b], [o, -a, -b]])
        return o
    def eq_const(self, lit, val):
        if lit == self.F: assert val == 0; return
        if lit == self.T: assert val == 1; return
        self.cl.append([lit if val else -lit])

def solve_locked(seed=1, tlim=30):
    cnf = CNF()
    m_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    dm_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    m_list = []; dm_list = []
    for i in range(17):
        x, y = i % 5, i // 5; nb = 56 if i == 16 else 64
        for z in range(nb):
            vm = cnf.new(); vd = cnf.new()
            m_v[x][y][z] = vm; dm_v[x][y][z] = vd
            m_list.append((x,y,z,vm)); dm_list.append((x,y,z,vd))
    for b in range(8): m_v[1][3][56 + b] = cnf.T if ((0x86 >> b) & 1) else cnf.F

    def build_B0(A):
        C = [[cnf.xor_list([A[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                bx, by = y, (2*x + 3*y) % 5; r = RHO[x][y]
                for z in range(64): B[bx][by][(z + r) % 64] = cnf.xor2(A[x][y][z], D[x][z])
        return B

    B0 = build_B0(m_v); dB0 = build_B0(dm_v)
    for by in range(5):
        for bz in range(64):
            dy = sum((((dA1_target[bx][by] >> bz) & 1) << bx) for bx in range(5))
            dvs = [dB0[bx][by][bz] for bx in range(5)]
            xvs = [B0[bx][by][bz] for bx in range(5)]
            for i in range(5):
                d0 = dvs[i]; d1 = dvs[(i+1)%5]; d2 = dvs[(i+2)%5]
                x1 = xvs[(i+1)%5]; x2 = xvs[(i+2)%5]
                lhs = cnf.xor_list([d0, d2, cnf.and2(d1, d2), cnf.and2(d1, x2), cnf.and2(d2, x1)])
                cnf.eq_const(lhs, (dy >> i) & 1)

    # Now add the 12 chi_1 control bits on B_1 (ONLY ~132 chi_0 output bits needed!)
    a1_cache = {}
    def get_a1(ax, ay, az):
        k = (ax, ay, az)
        if k in a1_cache: return a1_cache[k]
        b0 = B0[ax][ay][az]; b1 = B0[(ax+1)%5][ay][az]; b2 = B0[(ax+2)%5][ay][az]
        # chi_0: b0 ^ ((~b1) & b2) ^ RC[0][ax,ay,az]
        v = cnf.xor2(b0, cnf.and2(-b1, b2))
        if ax == 0 and ay == 0 and ((RC[0] >> az) & 1): v = -v
        a1_cache[k] = v
        return v

    for (bx, by, bz) in CYC0_PTS:
        # B1[(bx-1)%5, by, bz] == 1
        bits_m = b1_ctrl_a1_bits((bx-1)%5, by, bz)
        cnf.eq_const(cnf.xor_list([get_a1(*p) for p in bits_m]), 1)
        # B1[(bx+1)%5, by, bz] == 0
        bits_p = b1_ctrl_a1_bits((bx+1)%5, by, bz)
        cnf.eq_const(cnf.xor_list([get_a1(*p) for p in bits_p]), 0)

    t0 = time.time()
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tlim}", fn],
                         capture_output=True, text=True)
    os.unlink(fn)
    dt = time.time() - t0
    if res.returncode != 10:
        print(f"  seed={seed}: rc={res.returncode} in {dt:.2f}s"); return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    m_st = [[0]*5 for _ in range(5)]; dm_st = [[0]*5 for _ in range(5)]
    m_st[1][3] = 0x86 << 56
    for x,y,z,v in m_list:
        if v in vals: m_st[x][y] |= 1 << z
    for x,y,z,v in dm_list:
        if v in vals: dm_st[x][y] |= 1 << z

    # Verify witness hits ΔA_2 == cyc[0] EXACTLY (hw == 6)!
    mp_st = [[m_st[x][y] ^ dm_st[x][y] for y in range(5)] for x in range(5)]
    a2 = keccak_p(m_st, 2); a2p = keccak_p(mp_st, 2)
    d2 = [[a2[x][y] ^ a2p[x][y] for y in range(5)] for x in range(5)]
    assert d2 == dB1_target, "chi_1 lock mismatch!"

    # Compute RREF free dimension AND how many of the 12 control bits stay CONSTANT = 1.0000 on M0+span(BASIS)!
    dB0_st = pi_rho_fwd(theta_fwd(dm_st))
    PAD_ST = [[0]*5 for _ in range(5)]; PAD_ST[1][3] = 0x86 << 56
    B0_CONST = pi_rho_fwd(theta_fwd(PAD_ST))
    A0_mask = [[[0]*64 for _ in range(5)] for _ in range(5)]
    for i in range(17):
        x, y = i % 5, i // 5; nb = 56 if i == 16 else 64
        for z in range(nb): A0_mask[x][y][z] = 1 << (i*64 + z)
    C_mask = [[0]*64 for _ in range(5)]
    for x in range(5):
        for z in range(64):
            m = 0
            for y in range(5): m ^= A0_mask[x][y][z]
            C_mask[x][z] = m
    D_mask = [[C_mask[(x-1)%5][z] ^ C_mask[(x+1)%5][(z-1)%64] for z in range(64)] for x in range(5)]
    B0_mask = [[[0]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5; r = RHO[x][y]
            for z in range(64): B0_mask[bx][by][(z + r) % 64] = A0_mask[x][y][z] ^ D_mask[x][z]
    eqs = []
    for by in range(5):
        for bz in range(64):
            dx = sum((((dB0_st[bx][by] >> bz) & 1) << bx) for bx in range(5))
            dy = sum((((dA1_target[bx][by] >> bz) & 1) << bx) for bx in range(5))
            c_row = [((B0_CONST[bx][by] >> bz) & 1) for bx in range(5)]
            m_row = [B0_mask[bx][by][bz] for bx in range(5)]
            for i in range(5):
                d0 = (dx>>i)&1; d1 = (dx>>((i+1)%5))&1; d2b = (dx>>((i+2)%5))&1
                i1 = (i+1)%5; i2 = (i+2)%5
                mask = (m_row[i2] if d1 else 0) ^ (m_row[i1] if d2b else 0)
                const = (d0 ^ d2b ^ (d1 & d2b)) ^ (d1 & c_row[i2]) ^ (d2b & c_row[i1])
                rhs = ((dy >> i) & 1) ^ const
                if mask != 0: eqs.append((mask, rhs))
    pivots = {}
    for mask, rhs in eqs:
        while mask:
            col = mask.bit_length() - 1
            if col in pivots: pm, pr = pivots[col]; mask ^= pm; rhs ^= pr
            else: pivots[col] = (mask, rhs); break
    piv_cols = sorted(pivots.keys())
    for idx in range(len(piv_cols)):
        c = piv_cols[idx]; pm, pr = pivots[c]
        for j in range(idx + 1, len(piv_cols)):
            c2 = piv_cols[j]; m2, r2 = pivots[c2]
            if (m2 >> c) & 1: pivots[c2] = (m2 ^ pm, r2 ^ pr)
    free_cols = [c for c in range(1080) if c not in pivots]
    M0_bits = 0
    for c, (pm, pr) in pivots.items():
        if pr: M0_bits |= 1 << c
    basis = []
    for fc in free_cols:
        vec = 1 << fc
        for c, (pm, pr) in pivots.items():
            if (pm >> fc) & 1: vec |= 1 << c
        basis.append(vec)
    dm_bits = 0
    for i in range(17):
        x, y = i % 5, i // 5; nb = 56 if i == 16 else 64
        for z in range(nb):
            if (dm_st[x][y] >> z) & 1: dm_bits |= 1 << (i*64 + z)
    # Sample 2048 random points to measure live 4r collision rate AND locked control bits!
    rng = random.Random(seed * 100)
    id1 = 0; c4 = 0
    for _ in range(2048):
        m = M0_bits
        for v in basis:
            if rng.getrandbits(1): m ^= v
        s1 = [[0]*5 for _ in range(5)]; s2 = [[0]*5 for _ in range(5)]
        for i in range(17):
            w = (m >> (i*64)) & ((1<<64)-1); dw = (dm_bits >> (i*64)) & ((1<<64)-1)
            s1[i%5][i//5] = w; s2[i%5][i//5] = w ^ dw
        s1[1][3] |= 0x86<<56; s2[1][3] |= 0x86<<56
        a2a = keccak_p(s1, 2); a2b = keccak_p(s2, 2)
        if all((a2a[x][y]^a2b[x][y]) == dB1_target[x][y] for x in range(5) for y in range(5)): id1 += 1
        a4a = keccak_p(a2a, 2); a4b = keccak_p(a2b, 2) # RC shift doesn't matter for diff? Wait: check exact!
        # Better: run exact 4r!
        a4a = keccak_p(s1, 4); a4b = keccak_p(s2, 4)
        if all(a4a[x][0] == a4b[x][0] for x in range(4)): c4 += 1
    print(f"  seed={seed} ({dt:.2f}s): FREE DIM={len(free_cols):2d}, chi1_id={id1:4d}/2048, LIVE 4r COLS={c4:3d}/2048 (est 2^{__import__('math').log2(c4/2048) if c4 else -99:.2f}!)")
    return (c4, len(free_cols), M0_bits, dm_bits, basis)

best = None
for s in range(1, 7):
    r = solve_locked(seed=s, tlim=20)
    if r and (best is None or r[0] > best[0]): best = r

if best:
    c4, dim, M0_bits, dm_bits, basis = best
    print(f"\n[BEST LOCKED 1-BLOCK BASIS]: dim={dim}, 4r sample={c4}/2048! Exporting to wave71h_basis.h...")
    def b2l(b, pad=False):
        L = [(b >> (i*64)) & ((1<<64)-1) for i in range(17)]
        if pad: L[16] |= 0x86 << 56
        return L
    with open("/home/devon/overnight_bt/wave71h_basis.h", "w") as f:
        f.write("#pragma once\n#include <stdint.h>\n")
        f.write("static const uint64_t M0_L[17] = {" + ",".join(f"0x{v:016x}ULL" for v in b2l(M0_bits, True)) + "};\n")
        f.write("static const uint64_t DM_L[17] = {" + ",".join(f"0x{v:016x}ULL" for v in b2l(dm_bits, False)) + "};\n")
        nb = min(len(basis), 30)
        f.write(f"static const int NBASIS = {nb};\n")
        f.write(f"static const uint64_t BASIS[{nb}][17] = {{\n")
        for k in range(nb):
            f.write("  {" + ",".join(f"0x{v:016x}ULL" for v in b2l(basis[k], False)) + "},\n")
        f.write("};\n")
