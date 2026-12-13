#!/usr/bin/env python3
"""
Wave 74A (TOCK 7): Exact bilinear-rank anatomy of the 12 Round-2 chi_2 quadratic forms Q_2^{(0..11)}
on our ALL-320-row linear-B_1 subspace across SHA3-256 (dim=64), SHA3-224 (dim=98), & TurboSHAKE128 (dim=194)!
Why did TurboSHAKE128 yield a 64-D totally isotropic subspace when 194/12 = 16?!
"""
import os, random, subprocess, sys, tempfile
sys.path.insert(0, "/home/devon/overnight_bt")
import wave72b_RATE_THRESHOLD_AND_SLINCS_AUDIT as w

B1_PTS = [(y, (2*x + 3*y) % 5, (z + w.RHO[x][y]) % 64) for x, y, z in w.CYC0]

def rref_k(pv, dim):
    pv = dict(pv)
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

def analyze_profile(name, rate_lanes, pad_byte, seed=5):
    n_free = rate_lanes * 64 - 8
    cnf = w.CNF()
    m_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    dm_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    m_list = []; dm_list = []
    for i in range(rate_lanes):
        x, y = i % 5, i // 5; nb = 56 if i == rate_lanes - 1 else 64
        for z in range(nb):
            vm = cnf.new(); vd = cnf.new()
            m_v[x][y][z] = vm; dm_v[x][y][z] = vd
            m_list.append((x, y, z, vm)); dm_list.append((x, y, z, vd))
    px, py = (rate_lanes - 1) % 5, (rate_lanes - 1) // 5
    for b in range(8): m_v[px][py][56 + b] = cnf.T if ((pad_byte >> b) & 1) else cnf.F
    def build_B0(A):
        C = [[cnf.xor_list([A[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                bx, by = y, (2*x + 3*y) % 5; r = w.RHO[x][y]
                for z in range(64): B[bx][by][(z + r) % 64] = cnf.xor2(A[x][y][z], D[x][z])
        return B
    B0 = build_B0(m_v); dB0 = build_B0(dm_v)
    for by in range(5):
        for bz in range(64):
            dy = sum((((w.dA1[bx][by] >> bz) & 1) << bx) for bx in range(5))
            dvs = [dB0[bx][by][bz] for bx in range(5)]; xvs = [B0[bx][by][bz] for bx in range(5)]
            for dx in range(32):
                if (dx, dy) not in w.AFFINE_FIBERS:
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
            if ax == 0 and ay == 0 and ((w.RC[0] >> az) & 1): v = -v
            a1_cache[k] = v
        return a1_cache[k]
    for (bx, by, bz) in w.CYC0:
        cnf.eq_const(cnf.xor_list([get_a1(*p) for p in w.b1_ctrl_a1_bits((bx-1)%5, by, bz)]), 1)
        cnf.eq_const(cnf.xor_list([get_a1(*p) for p in w.b1_ctrl_a1_bits((bx+1)%5, by, bz)]), 0)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", "--time=30", fn], capture_output=True, text=True)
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
        if pad: st[px][py] |= pad_byte << 56
        return st
    dB0_st = w.theta_rhopi(bits_to_st(dm_bits, pad=False))
    A0_m = [[[0]*64 for _ in range(5)] for _ in range(5)]
    for i in range(rate_lanes):
        x, y = i % 5, i // 5; nb = 56 if i == rate_lanes - 1 else 64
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
            bx, by = y, (2*x + 3*y) % 5; r = w.RHO[x][y]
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
    r0_basis = rref_k(pivs, n_free)
    def eval_ctrl1(m):
        B1 = w.theta_rhopi(w.chi_iota(w.theta_rhopi(bits_to_st(m, True)), 0))
        err = 0
        for idx, (bx, by, bz) in enumerate(w.CYC0):
            if ((B1[(bx-1)%5][by] >> bz) & 1) != 1: err |= 1 << (2*idx)
            if ((B1[(bx+1)%5][by] >> bz) & 1) != 0: err |= 1 << (2*idx + 1)
        return err
    l1 = [eval_ctrl1(m_bits ^ v) for v in r0_basis]
    lp1 = {}
    for k in range(12):
        row = sum((1 << i) for i in range(len(r0_basis)) if (l1[i] >> k) & 1)
        while row:
            c = row.bit_length() - 1
            if c in lp1: row ^= lp1[c]
            else: lp1[c] = row; break
    basis2 = []
    for kv in rref_k(lp1, len(r0_basis)):
        mv = 0
        for i in range(len(r0_basis)):
            if (kv >> i) & 1: mv ^= r0_basis[i]
        basis2.append(mv)
    D2 = len(basis2)

    def eval_ctrl2(m):
        A1 = w.chi_iota(w.theta_rhopi(bits_to_st(m, True)), 0)
        A2 = w.chi_iota(w.theta_rhopi(A1), 1)
        B2 = w.theta_rhopi(A2)
        err = 0
        for idx, (bx, by, bz) in enumerate(B1_PTS):
            if ((B2[(bx-1)%5][by] >> bz) & 1) != 1: err |= 1 << (2*idx)
            if ((B2[(bx+1)%5][by] >> bz) & 1) != 0: err |= 1 << (2*idx + 1)
        return err
    c0 = eval_ctrl2(m_bits)
    L2 = [eval_ctrl2(m_bits ^ basis2[i]) ^ c0 for i in range(D2)]
    Q2 = [[0]*D2 for _ in range(D2)]
    for i in range(D2):
        mi = m_bits ^ basis2[i]
        for j in range(i + 1, D2):
            q = eval_ctrl2(mi ^ basis2[j]) ^ L2[i] ^ L2[j] ^ c0
            Q2[i][j] = q; Q2[j][i] = q

    # 1. Exact individual rank of EACH of the 12 quadratic forms Q_2^{(k)}!
    indiv_ranks = []
    tot_pivs = {}
    for k in range(12):
        pk = {}
        for i in range(D2):
            row = sum((1 << j) for j in range(D2) if (Q2[i][j] >> k) & 1)
            r1 = row
            while r1:
                c = r1.bit_length() - 1
                if c in pk: r1 ^= pk[c]
                else: pk[c] = r1; break
            r2 = row
            while r2:
                c = r2.bit_length() - 1
                if c in tot_pivs: r2 ^= tot_pivs[c]
                else: tot_pivs[c] = r2; break
        indiv_ranks.append(len(pk))
    # 2. Check ACTUAL rank of the 12-bit linear dependence among the 12 forms!
    # Wait: how many linearly INDEPENDENT quadratic forms are among the 12?
    form_pivs = {}
    for k in range(12):
        # Flatten upper triangle of Q2^{(k)} into a single bitmask!
        fmask = 0; bit = 0
        for i in range(D2):
            for j in range(i + 1, D2):
                if (Q2[i][j] >> k) & 1: fmask |= 1 << bit
                bit += 1
        while fmask:
            c = fmask.bit_length() - 1
            if c in form_pivs: fmask ^= form_pivs[c]
            else: form_pivs[c] = fmask; break
    print(f"\n=== [{name}] D2={D2} | INDIV RANKS of 12 Q2 forms = {indiv_ranks} (sum={sum(indiv_ranks)}, union_rad_rank={len(tot_pivs)}) | lin-indep Q2 forms = {len(form_pivs)}/12 ===")

    # 3. ALSO CHECK THE TRUE UNCAPPED ISOTROPIC DIMENSION ON TurboSHAKE128 & SHA3-256!
    # WAIT A SECOND! Look at wave73d: why did TurboSHAKE128 get dim=64?!
    # Print len(kb) at EACH step of wave73d's isotropic construction!
    rng = random.Random(73)
    def eval_anf2(vm):
        idxs = [i for i in range(D2) if (vm >> i) & 1]
        rv = c0
        for a in range(len(idxs)):
            ia = idxs[a]; rv ^= L2[ia]; qa = Q2[ia]
            for b in range(a + 1, len(idxs)): rv ^= qa[idxs[b]]
        return rv
    u0 = next(v for _ in range(100000) for v in [rng.getrandbits(D2)] if eval_anf2(v) == 0)
    u0_idxs = [j for j in range(D2) if (u0 >> j) & 1]
    L2p = [L2[i] for i in range(D2)]
    for i in range(D2):
        for j in u0_idxs: L2p[i] ^= Q2[i][j]
    def eval_anf2p(vm):
        idxs = [i for i in range(D2) if (vm >> i) & 1]
        rv = 0
        for a in range(len(idxs)):
            ia = idxs[a]; rv ^= L2p[ia]; qa = Q2[ia]
            for b in range(a + 1, len(idxs)): rv ^= qa[idxs[b]]
        return rv
    U = []; lin_p = {}
    def add_eq(mask):
        while mask:
            c = mask.bit_length() - 1
            if c in lin_p: mask ^= lin_p[c]
            else: lin_p[c] = mask; return
    kb_trace = []
    for step in range(D2):
        kb = rref_k(lin_p, D2)
        kb_trace.append(len(kb))
        if len(kb) < 12: break
        up = {}
        for u in U:
            m = u
            while m:
                c = m.bit_length() - 1
                if c in up: m ^= up[c]
                else: up[c] = m; break
        def in_U(v):
            m = v
            while m:
                c = m.bit_length() - 1
                if c in up: m ^= up[c]
                else: return False
            return True
        found = None
        for _ in range(40000):
            v = 0
            for b in kb:
                if rng.getrandbits(1): v ^= b
            if v == 0 or in_U(v): continue
            if eval_anf2p(v) == 0: found = v; break
        if found is None: break
        U.append(found)
        f_idxs = [i for i in range(D2) if (found >> i) & 1]
        for k in range(12):
            row = 0
            for j in range(D2):
                bit = 0
                for i in f_idxs:
                    if (Q2[i][j] >> k) & 1: bit ^= 1
                if bit: row |= 1 << j
            add_eq(row)
    print(f"  True max isotropic dim = {len(U)} | len(kb) trace (first 25 + last 5) = {kb_trace[:25]} ... {kb_trace[-5:]}")

analyze_profile("SHA3-256", 17, 0x86)
analyze_profile("SHA3-224", 18, 0x86)
analyze_profile("TurboSHAKE128", 21, 0x9F)
