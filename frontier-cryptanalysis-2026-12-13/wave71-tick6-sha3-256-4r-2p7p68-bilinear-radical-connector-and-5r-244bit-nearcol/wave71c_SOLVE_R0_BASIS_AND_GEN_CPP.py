#!/usr/bin/env python3
"""
Wave 71C (TICK 6):
  Clean SAT + GF(2) RREF R_0 Connector for REAL 1-block 135-byte FIPS 202 SHA3-256!
  Target: R_0(M) ^ R_0(M ^ ΔM) == L^{-1}(cyc[0]) -> ΔB_1 == cyc[0] (6 bits)!
  Uses clean dedicated TRUE_VAR = 1 (unit clause [1]), FALSE_VAR = -1 — ZERO sentinel aliasing!
"""
import subprocess, tempfile, time, os, hashlib, random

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
    for x0 in range(32): DDT[dx][chi5(x0) ^ chi5(x0 ^ dx)] += 1
    for dy in range(32):
        if DDT[dx][dy] > 0: EQS[(dx, dy)] = 5 - (DDT[dx][dy].bit_length() - 1)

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

class CNF:
    def __init__(self):
        self.nv = 1; self.cl = [[1]] # var 1 = TRUE, lit -1 = FALSE!
        self.T = 1; self.F = -1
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

def solve_pair(dA1, max_eq=4, seed=1, tlim=60, two_block=False):
    cnf = CNF()
    # If two_block=True, allow arbitrary capacity bits in M (from an arbitrary 1-block prefix M_0!), keeping Δcap=0!
    m_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    dm_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    m_list = []; dm_list = []; cap_list = []
    for i in range(17):
        x, y = i % 5, i // 5
        nb = 56 if i == 16 else 64
        for z in range(nb):
            vm = cnf.new(); vd = cnf.new()
            m_v[x][y][z] = vm; dm_v[x][y][z] = vd
            m_list.append((x,y,z,vm)); dm_list.append((x,y,z,vd))
    for b in range(8):
        m_v[1][3][56 + b] = cnf.T if ((0x86 >> b) & 1) else cnf.F
    if two_block:
        for i in range(17, 25):
            x, y = i % 5, i // 5
            for z in range(64):
                vc = cnf.new(); m_v[x][y][z] = vc; cap_list.append((x,y,z,vc))

    def build_B0(A):
        C = [[cnf.xor_list([A[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                bx, by = y, (2*x + 3*y) % 5; r = RHO[x][y]
                for z in range(64): B[bx][by][(z + r) % 64] = cnf.xor2(A[x][y][z], D[x][z])
        return B

    B0 = build_B0(m_v)
    dB0 = build_B0(dm_v)

    for by in range(5):
        for bz in range(64):
            dy = sum((((dA1[bx][by] >> bz) & 1) << bx) for bx in range(5))
            dvs = [dB0[bx][by][bz] for bx in range(5)]
            if max_eq < 4:
                for dx in range(32):
                    if not ((DDT[dx][dy] > 0) and (EQS[(dx, dy)] <= max_eq)):
                        cl = []; skip = False
                        for bx in range(5):
                            bit = (dx >> bx) & 1; v = dvs[bx]
                            if v == cnf.F:
                                if bit == 1: skip = True; break
                            elif v == cnf.T:
                                if bit == 0: skip = True; break
                            else: cl.append(-v if bit else v)
                        if not skip: cnf.add(cl)
            xvs = [B0[bx][by][bz] for bx in range(5)]
            for i in range(5):
                d0 = dvs[i]; d1 = dvs[(i+1)%5]; d2 = dvs[(i+2)%5]
                x1 = xvs[(i+1)%5]; x2 = xvs[(i+2)%5]
                t1 = cnf.and2(d1, d2); t2 = cnf.and2(d1, x2); t3 = cnf.and2(d2, x1)
                lhs = cnf.xor_list([d0, d2, t1, t2, t3])
                cnf.eq_const(lhs, (dy >> i) & 1)

    t0 = time.time()
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    print(f"[1] CNF built: {cnf.nv} vars, {len(cnf.cl)} clauses (max_eq={max_eq}, 2blk={two_block}). Running Kissat...")
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tlim}", fn],
                         capture_output=True, text=True)
    os.unlink(fn)
    dt = time.time() - t0
    print(f"    Kissat finished in {dt:.2f}s with rc={res.returncode}")
    if res.returncode != 10: return None, None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    m_st = [[0]*5 for _ in range(5)]; dm_st = [[0]*5 for _ in range(5)]
    m_st[1][3] = 0x86 << 56
    for x,y,z,v in m_list:
        if v in vals: m_st[x][y] |= 1 << z
    for x,y,z,v in cap_list:
        if v in vals: m_st[x][y] |= 1 << z
    for x,y,z,v in dm_list:
        if v in vals: dm_st[x][y] |= 1 << z
    return m_st, dm_st

# Try 1-block max_eq=3 first!
m_st, dm_st = solve_pair(dA1_target, max_eq=3, seed=1, tlim=45, two_block=False)
if m_st is None:
    print("  1-block max_eq=3 not found -> trying 1-block max_eq=4 (unrestricted)...")
    m_st, dm_st = solve_pair(dA1_target, max_eq=4, seed=1, tlim=45, two_block=False)
assert m_st is not None, "Both timed out!"

# Verify witness pair IMMEDIATELY!
mp_st = [[m_st[x][y] ^ dm_st[x][y] for y in range(5)] for x in range(5)]
a1 = keccak_p(m_st, 1); a1p = keccak_p(mp_st, 1)
diff = [[a1[x][y] ^ a1p[x][y] for y in range(5)] for x in range(5)]
assert diff == dA1_target, "Witness pair failed R_0 check!"
print("[2] CONCRETE 1-BLOCK 135-BYTE FIPS 202 SHA3-256 WITNESS VERIFIED BIT-EXACT: R_0(M) ^ R_0(M') == L^{-1}(cyc[0])!!")

# Now build EXACT GF(2) RREF basis for this fixed dm_st!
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
            d0 = (dx>>i)&1; d1 = (dx>>((i+1)%5))&1; d2 = (dx>>((i+2)%5))&1
            i1 = (i+1)%5; i2 = (i+2)%5
            mask = (m_row[i2] if d1 else 0) ^ (m_row[i1] if d2 else 0)
            const = (d0 ^ d2 ^ (d1 & d2)) ^ (d1 & c_row[i2]) ^ (d2 & c_row[i1])
            rhs = ((dy >> i) & 1) ^ const
            if mask == 0: assert rhs == 0
            else: eqs.append((mask, rhs))

pivots = {}
for mask, rhs in eqs:
    while mask:
        col = mask.bit_length() - 1
        if col in pivots:
            pm, pr = pivots[col]; mask ^= pm; rhs ^= pr
        else:
            pivots[col] = (mask, rhs); break
    else: assert rhs == 0

piv_cols = sorted(pivots.keys())
for idx in range(len(piv_cols)):
    c = piv_cols[idx]; pm, pr = pivots[c]
    for j in range(idx + 1, len(piv_cols)):
        c2 = piv_cols[j]; m2, r2 = pivots[c2]
        if (m2 >> c) & 1: pivots[c2] = (m2 ^ pm, r2 ^ pr)

free_cols = [c for c in range(1080) if c not in pivots]
print(f"[3] EXACT GF(2) RREF COMPLETE: RANK = {len(pivots)} / 1080, EXACT FREE AFFINE DIMENSION = {len(free_cols)} (2^{len(free_cols)} PAIRS!!)")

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

def bits_to_state(b):
    st = [[0]*5 for _ in range(5)]
    for i in range(17): st[i%5][i//5] = (b >> (i*64)) & ((1<<64)-1)
    st[1][3] |= 0x86 << 56
    return st

rng = random.Random(71)
for t in range(100):
    m = M0_bits
    for v in basis:
        if rng.getrandbits(1): m ^= v
    s1 = keccak_p(bits_to_state(m), 1)
    s2 = keccak_p(bits_to_state(m ^ dm_bits), 1)
    diff = [[s1[x][y]^s2[x][y] for y in range(5)] for x in range(5)]
    assert diff == dA1_target
print("[4] VERIFIED 100 / 100 RANDOM AFFINE MESSAGES HIT ΔB_1 == cyc[0] BIT-EXACT ON 1-BLOCK 135-BYTE FIPS 202 SHA3-256!!")

def bits_to_lanes17(b, add_pad=False):
    lanes = [(b >> (i*64)) & ((1<<64)-1) for i in range(17)]
    if add_pad: lanes[16] |= 0x86 << 56
    return lanes

with open("/home/devon/overnight_bt/wave71c_basis.h", "w") as f:
    f.write("#pragma once\n#include <stdint.h>\n")
    m0_l = bits_to_lanes17(M0_bits, add_pad=True)
    dm_l = bits_to_lanes17(dm_bits, add_pad=False)
    f.write("static const uint64_t M0_L[17] = {" + ",".join(f"0x{v:016x}ULL" for v in m0_l) + "};\n")
    f.write("static const uint64_t DM_L[17] = {" + ",".join(f"0x{v:016x}ULL" for v in dm_l) + "};\n")
    nb = min(len(basis), 64)
    f.write(f"static const int NBASIS = {nb};\n")
    f.write(f"static const uint64_t BASIS[{nb}][17] = {{\n")
    for k in range(nb):
        bl = bits_to_lanes17(basis[k], add_pad=False)
        f.write("  {" + ",".join(f"0x{v:016x}ULL" for v in bl) + "},\n")
    f.write("};\n")
print(f"[5] Exported M0, DM, and {nb} independent basis vectors to ~/overnight_bt/wave71c_basis.h!")
