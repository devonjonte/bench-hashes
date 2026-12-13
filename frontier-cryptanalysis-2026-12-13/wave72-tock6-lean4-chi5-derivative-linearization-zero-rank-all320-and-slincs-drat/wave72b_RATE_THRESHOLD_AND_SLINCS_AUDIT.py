#!/usr/bin/env python3
"""
Wave 72B & 72C (TOCK 6):
  1. Cross-target generalization of Wave 71's 2-Round Bilinear-Radical Connector across ALL
     Keccak-f[1600] sponge rates:
       - TurboSHAKE128 (rate = 1344, 21 lanes, cap = 256)
       - SHA3-224      (rate = 1152, 18 lanes, cap = 448)
       - SHA3-256      (rate = 1088, 17 lanes, cap = 512)
       - SHA3-384      (rate = 832,  13 lanes, cap = 768)
       - SHA3-512      (rate = 576,   9 lanes, cap = 1024)
       - SLINCS-SHA3 Π_THF (|B| = 64 B = 512 free bits, 8 lanes!)
     Measure exact: SAT/UNSAT, R0_dim, bilin_rank, rad_dim, 2r_locked_dim, AND verify live 4r collisions
     on TurboSHAKE128 and SHA3-224!
  2. Test our brand-new Wave 72A theorem: if we restrict ΔB_0 rows to EQS in {3(linear), 4} (forbidding
     all quadratic fibers!), does bilinear rank drop to LITERAL ZERO (bilin_rank == 0) on TurboSHAKE128 / SHA3-256?!
"""
import math, os, random, subprocess, tempfile, time

def _make_rho():
    r = [[0]*5 for _ in range(5)]
    x, y = 1, 0
    for t in range(24):
        r[x][y] = ((t + 1) * (t + 2) // 2) % 64
        x, y = y, (2*x + 3*y) % 5
    return r
def _make_rc(nr=24):
    rc = []; r = 1
    for _ in range(nr):
        c = 0
        for j in range(7):
            if r & 1: c ^= 1 << ((1 << j) - 1)
            r = ((r << 1) ^ (0x71 if (r & 0x80) else 0)) & 0xFF
        rc.append(c)
    return rc

RHO = _make_rho(); RC = _make_rc(24)
INV_PI = {(y, (2*x + 3*y) % 5): (x, y) for x in range(5) for y in range(5)}
CYC0 = [(2,0,0), (2,4,0), (3,0,34), (3,3,34), (4,3,47), (4,4,47)]

def rol64(v, s): s &= 63; return ((v << s) | (v >> (64 - s))) & ((1 << 64) - 1)
def theta_rhopi(A):
    C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    B = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): B[y][(2*x+3*y)%5] = rol64(A[x][y] ^ D[x], RHO[x][y])
    return B
def chi_iota(B, ir):
    A = [[B[x][y] ^ ((~B[(x+1)%5][y]) & B[(x+2)%5][y]) for y in range(5)] for x in range(5)]
    A[0][0] ^= RC[ir]
    return A
def keccak_p(st, nr):
    A = [row[:] for row in st]
    for ir in range(nr): A = chi_iota(theta_rhopi(A), ir)
    return A

def _invert_320():
    M = [0]*320; I = [1 << i for i in range(320)]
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
THETA_PAR_INV = _invert_320()
def theta_inv(st):
    Cp = [st[x][0]^st[x][1]^st[x][2]^st[x][3]^st[x][4] for x in range(5)]
    cp_vec = sum(Cp[x] << (x*64) for x in range(5))
    c_vec = sum((1 << r) for r in range(320) if (THETA_PAR_INV[r] & cp_vec).bit_count() & 1)
    d_vec = c_vec ^ cp_vec
    D = [(d_vec >> (x*64)) & ((1<<64)-1) for x in range(5)]
    return [[st[x][y] ^ D[x] for y in range(5)] for x in range(5)]
def pi_rho_inv(B):
    st = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): st[x][y] = rol64(B[y][(2*x+3*y)%5], -RHO[x][y])
    return st

def b1_ctrl_a1_bits(bx, by, bz):
    ax, ay = INV_PI[(bx, by)]; az = (bz - RHO[ax][ay]) % 64
    bits = [(ax, ay, az)]
    for yy in range(5):
        bits.append(((ax-1)%5, yy, az)); bits.append(((ax+1)%5, yy, (az-1)%64))
    return bits

class CNF:
    def __init__(self): self.nv = 1; self.cl = [[1]]; self.T = 1; self.F = -1
    def new(self): self.nv += 1; return self.nv
    def xor2(self, a, b):
        if a == self.F: return b
        if b == self.F: return a
        if a == self.T: return -b
        if b == self.T: return -a
        if a == b: return self.F
        if a == -b: return self.T
        o = self.new(); self.cl.extend([[-o,a,b],[-o,-a,-b],[o,-a,b],[o,a,-b]]); return o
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
        o = self.new(); self.cl.extend([[-o, a], [-o, b], [o, -a, -b]]); return o
    def eq_const(self, lit, val):
        if lit == self.F: assert val == 0; return
        if lit == self.T: assert val == 1; return
        self.cl.append([lit if val else -lit])

dB1 = [[0]*5 for _ in range(5)]
for x, y, z in CYC0: dB1[x][y] |= 1 << z
dA1 = theta_inv(pi_rho_inv(dB1))

# Also compute which rows of B0 touch any of the 12 chi_1 control bits (for testing bilin_rank == 0!)
CTRL_ROWS = set()
for bx, by, bz in CYC0:
    for p in b1_ctrl_a1_bits((bx-1)%5, by, bz) + b1_ctrl_a1_bits((bx+1)%5, by, bz):
        CTRL_ROWS.add((p[1], p[2]))
print(f"[INFO] 12 chi_1 control bits touch {len(CTRL_ROWS)} distinct (y, z) rows of B_0 (out of 320)!")

def chi5(v):
    out = 0
    for i in range(5):
        b0 = (v>>i)&1; b1 = (v>>((i+1)%5))&1; b2 = (v>>((i+2)%5))&1
        out |= (b0 ^ ((1^b1)&b2)) << i
    return out

# Precompute which (dx, dy) fibers are 100% affine-linear (0 quadratic output bits!)
AFFINE_FIBERS = set()
for dx in range(32):
    fibs = {}
    for x in range(32): fibs.setdefault(chi5(x)^chi5(x^dx), []).append(x)
    for dy, S in fibs.items():
        ok = True
        for a in S:
            for b in S:
                for c in S:
                    if chi5(a^b^c) != (chi5(a)^chi5(b)^chi5(c)): ok = False; break
                if not ok: break
            if not ok: break
        if ok: AFFINE_FIBERS.add((dx, dy))

def test_profile(name, rate_lanes, pad_byte, tlim=20, force_affine_ctrl=False, seed=5, drat_out=None):
    n_free = rate_lanes * 64 - (8 if pad_byte is not None else 0)
    cnf = CNF()
    m_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    dm_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    m_list = []; dm_list = []
    for i in range(rate_lanes):
        x, y = i % 5, i // 5; nb = (56 if (pad_byte is not None and i == rate_lanes - 1) else 64)
        for z in range(nb):
            vm = cnf.new(); vd = cnf.new()
            m_v[x][y][z] = vm; dm_v[x][y][z] = vd
            m_list.append((x, y, z, vm)); dm_list.append((x, y, z, vd))
    if pad_byte is not None:
        px, py = (rate_lanes - 1) % 5, (rate_lanes - 1) // 5
        for b in range(8): m_v[px][py][56 + b] = cnf.T if ((pad_byte >> b) & 1) else cnf.F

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
            dy = sum((((dA1[bx][by] >> bz) & 1) << bx) for bx in range(5))
            dvs = [dB0[bx][by][bz] for bx in range(5)]; xvs = [B0[bx][by][bz] for bx in range(5)]
            if force_affine_ctrl and (by, bz) in CTRL_ROWS:
                for dx in range(32):
                    if (dx, dy) not in AFFINE_FIBERS:
                        cl = []; skip = False
                        for bx in range(5):
                            bit = (dx >> bx) & 1; v = dvs[bx]
                            if v == cnf.F:
                                if bit == 1: skip = True; break
                            elif v == cnf.T:
                                if bit == 0: skip = True; break
                            else: cl.append(-v if bit else v)
                        if not skip: cnf.cl.append(cl)
            for i in range(5):
                d0, d1, d2 = dvs[i], dvs[(i+1)%5], dvs[(i+2)%5]
                x1, x2 = xvs[(i+1)%5], xvs[(i+2)%5]
                cnf.eq_const(cnf.xor_list([d0, d2, cnf.and2(d1, d2), cnf.and2(d1, x2), cnf.and2(d2, x1)]), (dy >> i) & 1)

    a1_cache = {}
    def get_a1(ax, ay, az):
        k = (ax, ay, az)
        if k not in a1_cache:
            v = cnf.xor2(B0[ax][ay][az], cnf.and2(-B0[(ax+1)%5][ay][az], B0[(ax+2)%5][ay][az]))
            if ax == 0 and ay == 0 and ((RC[0] >> az) & 1): v = -v
            a1_cache[k] = v
        return a1_cache[k]

    for (bx, by, bz) in CYC0:
        cnf.eq_const(cnf.xor_list([get_a1(*p) for p in b1_ctrl_a1_bits((bx-1)%5, by, bz)]), 1)
        cnf.eq_const(cnf.xor_list([get_a1(*p) for p in b1_ctrl_a1_bits((bx+1)%5, by, bz)]), 0)

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    cmd = ["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tlim}", fn] + ([drat_out] if drat_out else [])
    res = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0
    if res.returncode != 10:
        st = "UNSAT" if res.returncode == 20 else f"TIMEOUT/RC={res.returncode}"
        ver = ""
        if res.returncode == 20 and drat_out:
            vr = subprocess.run(["/home/devon/arx-sat-bin/drat-trim", fn, drat_out], capture_output=True, text=True)
            ver = " [drat-trim s VERIFIED!]" if "s VERIFIED" in vr.stdout else " [drat FAIL]"
        os.unlink(fn)
        print(f"  [{name:26s}] rate={rate_lanes*64:4d}b (free={n_free:4d}b) aff={int(force_affine_ctrl)}: {st} in {dt:.2f}s{ver}")
        return
    os.unlink(fn)
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    m_bits = 0; dm_bits = 0
    for x, y, z, v in m_list:
        if v in vals: m_bits |= 1 << ((y*5 + x)*64 + z)
    for x, y, z, v in dm_list:
        if v in vals: dm_bits |= 1 << ((y*5 + x)*64 + z)

    def bits_to_st(b, pad=True):
        st = [[0]*5 for _ in range(5)]
        for i in range(rate_lanes): st[i%5][i//5] = (b >> (i*64)) & ((1<<64)-1)
        if pad and pad_byte is not None: st[(rate_lanes-1)%5][(rate_lanes-1)//5] |= pad_byte << 56
        return st

    dB0_st = theta_rhopi(bits_to_st(dm_bits, pad=False))
    A0_m = [[[0]*64 for _ in range(5)] for _ in range(5)]
    for i in range(rate_lanes):
        x, y = i % 5, i // 5; nb = (56 if (pad_byte is not None and i == rate_lanes - 1) else 64)
        for z in range(nb): A0_m[x][y][z] = 1 << (i*64 + z)
    C_m = [[0]*64 for _ in range(5)]
    for x in range(5):
        for z in range(64):
            m = 0
            for y in range(5): m ^= A0_m[x][y][z]
            C_m[x][z] = m
    D_m = [[C_m[(x-1)%5][z] ^ C_m[(x+1)%5][(z-1)%64] for z in range(64)] for x in range(5)]
    B0_m = [[[0]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5; r = RHO[x][y]
            for z in range(64): B0_m[bx][by][(z + r) % 64] = A0_m[x][y][z] ^ D_m[x][z]

    pivs = {}
    for by in range(5):
        for bz in range(64):
            dx = sum((((dB0_st[bx][by] >> bz) & 1) << bx) for bx in range(5))
            mr = [B0_m[bx][by][bz] for bx in range(5)]
            for i in range(5):
                d1, d2 = (dx>>((i+1)%5))&1, (dx>>((i+2)%5))&1
                mask = (mr[(i+2)%5] if d1 else 0) ^ (mr[(i+1)%5] if d2 else 0)
                while mask:
                    c = mask.bit_length() - 1
                    if c in pivs: mask ^= pivs[c]
                    else: pivs[c] = mask; break
    def rref_k(pv, dim):
        pc = sorted(pv.keys())
        for i in range(len(pc)):
            c = pc[i]; pm = pv[c]
            for j in range(i+1, len(pc)):
                if (pv[pc[j]] >> c) & 1: pv[pc[j]] ^= pm
        fcols = [c for c in range(dim) if c not in pv]
        out = []
        for fc in fcols:
            v = 1 << fc
            for c, pm in pv.items():
                if (pm >> fc) & 1: v |= 1 << c
            out.append(v)
        return out
    basis = rref_k(pivs, n_free)
    D_dim = len(basis)
    def eval_ctrl(m):
        B1 = theta_rhopi(chi_iota(theta_rhopi(bits_to_st(m, True)), 0))
        err = 0
        for idx, (bx, by, bz) in enumerate(CYC0):
            if ((B1[(bx-1)%5][by] >> bz) & 1) != 1: err |= 1 << (2*idx)
            if ((B1[(bx+1)%5][by] >> bz) & 1) != 0: err |= 1 << (2*idx + 1)
        return err
    L_val = [eval_ctrl(m_bits ^ basis[i]) for i in range(D_dim)]
    Q_val = [[0]*D_dim for _ in range(D_dim)]
    for i in range(D_dim):
        mi = m_bits ^ basis[i]
        for j in range(i + 1, D_dim):
            q = eval_ctrl(mi ^ basis[j]) ^ L_val[i] ^ L_val[j]
            Q_val[i][j] = q; Q_val[j][i] = q
    rad_pivs = {}
    for k in range(12):
        for i in range(D_dim):
            row = 0
            for j in range(D_dim):
                if (Q_val[i][j] >> k) & 1: row |= 1 << j
            while row:
                c = row.bit_length() - 1
                if c in rad_pivs: row ^= rad_pivs[c]
                else: rad_pivs[c] = row; break
    rad_b = rref_k(rad_pivs, D_dim); R_dim = len(rad_b)
    def eval_anf(vm):
        idxs = [i for i in range(D_dim) if (vm >> i) & 1]
        rv = 0
        for a in range(len(idxs)):
            ia = idxs[a]; rv ^= L_val[ia]; qa = Q_val[ia]
            for b in range(a + 1, len(idxs)): rv ^= qa[idxs[b]]
        return rv
    f_rad = [eval_anf(v) for v in rad_b]
    lp = {}
    for k in range(12):
        row = 0
        for r in range(R_dim):
            if (f_rad[r] >> k) & 1: row |= 1 << r
        while row:
            c = row.bit_length() - 1
            if c in lp: row ^= lp[c]
            else: lp[c] = row; break
    locked_dim = R_dim - len(lp)
    # Count how many CTRL_ROWS landed in AFFINE_FIBERS!
    aff_cnt = sum(1 for by, bz in CTRL_ROWS if (sum((((dB0_st[bx][by]>>bz)&1)<<bx) for bx in range(5)),
                                                 sum((((dA1[bx][by]>>bz)&1)<<bx) for bx in range(5))) in AFFINE_FIBERS)
    # Quick live 4r collision check (512 samples) if locked_dim >= 9!
    c4_str = ""
    if locked_dim >= 9:
        iso_r = rref_k(lp, R_dim)
        iso_m = []
        for rv in iso_r[:12]:
            dm = 0
            for r in range(R_dim):
                if (rv >> r) & 1: dm ^= rad_b[r]
            mv = 0
            for i in range(D_dim):
                if (dm >> i) & 1: mv ^= basis[i]
            iso_m.append(mv)
        c4 = 0
        for idx in range(512):
            m = m_bits
            for k in range(9):
                if (idx >> k) & 1: m ^= iso_m[k]
            a4 = keccak_p(bits_to_st(m, True), 4); a4p = keccak_p(bits_to_st(m ^ dm_bits, True), 4)
            if all(a4[x][0] == a4p[x][0] for x in range(4)): c4 += 1
        c4_str = f" | live_4r={c4}/512"
    print(f"  [{name:26s}] rate={rate_lanes*64:4d}b aff={int(force_affine_ctrl)}: SAT({dt:.2f}s) | R0_dim={D_dim:3d} | aff_ctrl={aff_cnt}/{len(CTRL_ROWS)} | bilin_rank={len(rad_pivs):3d} | 2r_dim={locked_dim:3d}{c4_str}")

print("=== WAVE 72B/72C: CROSS-RATE BILINEAR-RADICAL SWEEP & AFFINE-FIBER ZERO-RANK TEST ===")
test_profile("TurboSHAKE128 (r=1344)", 21, 0x9F, tlim=20, force_affine_ctrl=False)
test_profile("TurboSHAKE128 [AFF=0RANK]", 21, 0x9F, tlim=20, force_affine_ctrl=True)
test_profile("SHA3-224 (r=1152)", 18, 0x86, tlim=20, force_affine_ctrl=False)
test_profile("SHA3-256 (r=1088)", 17, 0x86, tlim=20, force_affine_ctrl=False)
test_profile("SHA3-256 [AFF=0RANK]", 17, 0x86, tlim=20, force_affine_ctrl=True)
test_profile("SHA3-384 (r=832)", 13, 0x86, tlim=20, force_affine_ctrl=False)
test_profile("SHA3-512 (r=576)",  9, 0x86, tlim=20, force_affine_ctrl=False, drat_out="/tmp/w72_sha3_512.drat")
test_profile("SLINCS Π_THF (64B=512b)", 8, None, tlim=20, force_affine_ctrl=False, drat_out="/tmp/w72_slincs_512.drat")
