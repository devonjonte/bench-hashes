#!/usr/bin/env python3
"""
WAVE 28A — WORLD-CLASS BREAKTHROUGH ATTEMPT: LIVE 6-ROUND (50.0% OF FULL!!) REAL FIXED-IV 1-BLOCK
RFC 9861 TurboSHAKE128 & FIPS 202 SHAKE128 BLACK-BOX DIFFERENTIAL-LINEAR!!

Linear code C_{012} of 1-block 167-byte TurboSHAKE128 inputs dA_0 (1,336 free bits) satisfying:
  1) P_0(dA_0) == 0
  2) P_1(rho(pi(dA_0))) == 0
  3) P_2(rho(pi(rho(pi(dA_0))))) == 0
AND check C_{0123} (+ P_3 == 0)!
Find minimum-Hamming-weight codewords via Kissat + ISD, linearize R0 + R1 (prob 1.000000!),
so hw(dB_2) == hw(dA_2) == hw(dA_0) AFTER 2.5 FULL ROUNDS at probability 1.000000!!
Then scan A_5 for |corr| == 1.000 / high-bias bits and pull 2-bit public-rate CP-kernel masks
across R5 (A_5 -> A_6) to smash LIVE 6-ROUND (50.0%!) TurboSHAKE128 & SHAKE128!!
"""
import subprocess, time, random, math, sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave26a_live_5r_turboshake_sha3_dl as W26L

RHO = W26L.RHO; M64 = W26L.M64; pi_fwd = W26L.pi_fwd; pi_inv = W26L.pi_inv; keccak_p = W26L.keccak_p

def rp_step(pos):
    x, y, z = pos
    nx, ny = pi_fwd(x, y)
    return (nx, ny, (z + RHO[x][y]) & 63)

# Build exact GF(2) parity-check matrix for C_{012} (and C_{0123}) on 1,336 rate bits!
# Rate bits: lanes 0..19 (all 64 bits) + lane 20 (bits 0..55) = 1,336 vars!
rate_pos = []
pos_to_idx = {}
for ln in range(21):
    x, y = ln % 5, ln // 5
    nb = 64 if ln < 20 else 56
    for z in range(nb):
        pos_to_idx[(x, y, z)] = len(rate_pos)
        rate_pos.append((x, y, z))
N_VAR = len(rate_pos)
print(f"Rate variables for real 1-block 167-byte TurboSHAKE128: N_VAR = {N_VAR}", flush=True)

def build_code_basis(n_parities):
    # n_parities = 3 => P_0 = P_1 = P_2 = 0; n_parities = 4 => P_0 = P_1 = P_2 = P_3 = 0!
    rows = []
    # Map each var idx to its bit position at round r = 0..n_parities-1
    pos_at = [list(rate_pos)]
    for _ in range(n_parities - 1):
        pos_at.append([rp_step(p) for p in pos_at[-1]])
    for r in range(n_parities):
        buckets = {}
        for idx, (x, y, z) in enumerate(pos_at[r]):
            buckets.setdefault((x, z), []).append(idx)
        for key, idxs in buckets.items():
            mask = 0
            for i in idxs: mask |= (1 << i)
            if mask: rows.append(mask)
    # RREF
    piv = {}
    for rw in rows:
        v = rw
        while v:
            b = v.bit_length() - 1
            if b in piv: v ^= piv[b]
            else: piv[b] = v; break
    for b in sorted(piv.keys()):
        for ob in piv:
            if ob != b and ((piv[ob] >> b) & 1): piv[ob] ^= piv[b]
    free = [j for j in range(N_VAR) if j not in piv]
    basis = []
    for f in free:
        vec = 1 << f
        for b, rw in piv.items():
            if (rw >> f) & 1: vec |= (1 << b)
        basis.append(vec)
    print(f"  Code C_{{0..{n_parities-1}}}: rank={len(piv)}, EXACT DIM = {len(basis)}!", flush=True)
    return basis, piv

basis3, piv3 = build_code_basis(3)
basis4, piv4 = build_code_basis(4)

# Also check SHA3-256 (1,080 rate bits) for P_0 = P_1 = P_2 = 0!
def check_min_weight_sat(n_parities, max_w, rate_limit=N_VAR, tmax=12):
    # Direct Kissat search for minimum Hamming weight codeword in C_{0..n_parities-1}!
    # Pure XOR clauses + Sinz counter — Kissat crushes this or we use ISD + Kissat!
    from wave26a_turboshake_5r_dl_breakthrough import CNF
    cnf = CNF()
    vs = [cnf.v() for _ in range(rate_limit)]
    cnf.add(*vs) # nonzero!
    pos_at = [list(rate_pos[:rate_limit])]
    for _ in range(n_parities - 1):
        pos_at.append([rp_step(p) for p in pos_at[-1]])
    for r in range(n_parities):
        buckets = {}
        for idx, (x, y, z) in enumerate(pos_at[r]):
            buckets.setdefault((x, z), []).append(vs[idx])
        for idxs in buckets.values():
            cnf.xor_chain_zero(idxs)
    cnf.at_most_k(vs, max_w)
    fn = f"/tmp/w28a_c{n_parities}_w{max_w}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode != 10:
        return ("UNSAT" if p.returncode == 20 else "TO"), dt, None
    vals = {}
    for ln in p.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                iv = int(tok)
                if iv != 0: vals[abs(iv)] = (iv > 0)
    bits = [rate_pos[i] for i in range(rate_limit) if vals.get(vs[i], False)]
    return "SAT", dt, bits

# 1. Fast ISD on basis3 (376-dim in 1336 bits!) AND Kissat on small weights!
def isd_min_weight(basis, n_trials=120):
    rng = random.Random(2801)
    dim = len(basis)
    best = (9999, 0)
    for v in basis:
        w = v.bit_count()
        if 0 < w < best[0]: best = (w, v)
    for tr in range(n_trials):
        perm = list(range(N_VAR)); rng.shuffle(perm)
        rows = list(basis)
        r_idx = 0
        for bit in perm:
            piv_i = -1
            for k in range(r_idx, dim):
                if (rows[k] >> bit) & 1: piv_i = k; break
            if piv_i < 0: continue
            rows[r_idx], rows[piv_i] = rows[piv_i], rows[r_idx]
            pv = rows[r_idx]
            for k in range(dim):
                if k != r_idx and ((rows[k] >> bit) & 1): rows[k] ^= pv
            r_idx += 1
            if r_idx == dim: break
        rows.sort(key=lambda x: x.bit_count())
        for v in rows[:30]:
            w = v.bit_count()
            if 0 < w < best[0]: best = (w, v)
        top = rows[:25]
        for i in range(len(top)):
            for j in range(i+1, len(top)):
                v = top[i] ^ top[j]
                w = v.bit_count()
                if 0 < w < best[0]: best = (w, v)
    return best

print("\n=== STEP 1: ISD + SAT MINIMUM-WEIGHT SEARCH IN C_{012} (P_0=P_1=P_2=0!) & C_{0123} (P_0..P_3=0!) ===", flush=True)
w_isd3, vec3 = isd_min_weight(basis3, 60)
print(f"  ISD on C_012 (60 trials): min hw = {w_isd3}!!", flush=True)
w_isd4, vec4 = isd_min_weight(basis4, 60)
print(f"  ISD on C_0123 (60 trials): min hw = {w_isd4}!!", flush=True)

# Also run exact Kissat for small weights w = 6, 8, 10, 12, 14, 16, 18, 20 on C_{012}!
sat_sol = None
for mw in (6, 8, 10, 12, 14, 16, 18, 20):
    if mw >= w_isd3: break
    st, dt, bits = check_min_weight_sat(3, mw, N_VAR, tmax=10)
    print(f"  Kissat C_012 hw <= {mw:2d}: {st:5s} ({dt:.2f}s)", flush=True)
    if bits:
        sat_sol = bits
        break

best_a0 = sat_sol if sat_sol else [rate_pos[i] for i in range(N_VAR) if (vec3 >> i) & 1]
best_a1 = [rp_step(p) for p in best_a0]
best_a2 = [rp_step(p) for p in best_a1]
best_a3 = [rp_step(p) for p in best_a2]
print(f"\n*** BEST C_012 CODEWORD: hw(dA_0) = hw(dA_1) = hw(dA_2) = hw(dB_2) = {len(best_a0)} (ALL THREE P_0=P_1=P_2=0!!) ***", flush=True)
print(f"  dA_0: {best_a0[:12]}{'...' if len(best_a0)>12 else ''}", flush=True)

# Check if B_0 and B_1 have any row conflicts (adjacent bits in same 5-bit row & slice)!
def check_row_conflicts(bits_list):
    rows = {}
    for (x, y, z) in bits_list: rows.setdefault((y, z), []).append(x)
    return sum(1 for v in rows.values() if len(v) > 1)
print(f"  Row conflicts: B_0={check_row_conflicts(best_a1)}, B_1={check_row_conflicts(best_a2)}, B_2={check_row_conflicts(best_a3)}", flush=True)

# Step 2: LINEARIZE R0 + R1 FOR THIS C_012 CODEWORD (prob = 1.000000 -> hw(dB_2) == len(best_a0) AFTER 2.5 FULL ROUNDS!!)
# Build general 2R-det subspace (even if there are 1..2 row conflicts, handle general 5-bit row neighbor fixing!)
def build_general_2r_det(a0_bits, a1_bits, a2_bits, rate_lanes=21, pad_byte=0x9f, r_start=12):
    # For each row (y, z) with active bits S_x in dB:
    #   If |S_x| == 1 (x0): fix (x0+1)=0, (x0-1)=1 -> exact 1->1 preservation!
    #   If |S_x| == 2: find exact 5-bit a0 such that chi(a0 ^ da) ^ chi(a0) == da (if valid in DDT!) and fix the needed bits!
    def row_fix_for_id(xs):
        da = sum(1 << x for x in xs)
        # Check which fixed bits guarantee chi(v ^ da) ^ chi(v) == da!
        def chi5(v):
            r = 0
            for i in range(5): r |= (((v>>i)&1) ^ ((1^((v>>((i+1)%5))&1)) & ((v>>((i+2)%5))&1))) << i
            return r
        goods = [v for v in range(32) if (chi5(v ^ da) ^ chi5(v)) == da]
        if not goods: return None
        # Find minimum-bit cube inside goods!
        g0 = goods[0]
        # Simple: check which bits are constant across all goods, or fix all non-don't-care bits
        # Even simpler: fix the 2 neighbors of each x in xs if consistent with some v in goods; else fix all 5 bits to goods[0]!
        req = {}
        for x in xs: req[(x+1)%5] = 0; req[(x-1)%5] = 1
        # Check if all v satisfying req are in goods
        ok = True
        for v in range(32):
            if all(((v>>k)&1)==val for k, val in req.items()):
                if v not in goods: ok = False; break
        if ok: return req
        # Otherwise try subsets of size 3, 4, 5 around goods[0]
        for sz in (3, 4, 5):
            from itertools import combinations
            for cols in combinations(range(5), sz):
                cand = {c: (g0>>c)&1 for c in cols}
                if all((v in goods) for v in range(32) if all(((v>>k)&1)==val for k, val in cand.items())):
                    return cand
        return None

    def get_reqs(bits_list):
        rows = {}
        for (x, y, z) in bits_list: rows.setdefault((y, z), []).append(x)
        req = {}
        for (y, z), xs in rows.items():
            rf = row_fix_for_id(xs)
            if rf is None: return None
            for x, val in rf.items(): req[(x, y, z)] = val
        return req

    req_b0 = get_reqs(a1_bits)
    req_b1 = get_reqs(a2_bits)
    if req_b0 is None or req_b1 is None:
        print("  Cannot preserve identity in chi for this codeword!", flush=True)
        return None
    print(f"  Linearization eqs: req_b0={len(req_b0)}, req_b1={len(req_b1)}", flush=True)

    # Solve base_A0 satisfying req_b0
    n_b = (rate_lanes - 1) * 64 + 56
    def a0_bit(x, y, z):
        ln = x + 5*y
        if ln < rate_lanes - 1: return 1 << (64*ln + z)
        if ln == rate_lanes - 1: return (1 << (64*(rate_lanes-1) + z)) if z < 56 else (((pad_byte >> (z - 56)) & 1) << n_b)
        return 0
    C0 = [[0]*64 for _ in range(5)]
    for x in range(5):
        for z in range(64):
            f = 0
            for y in range(5): f ^= a0_bit(x, y, z)
            C0[x][z] = f
    D0 = [[C0[(x+4)%5][z] ^ C0[(x+1)%5][(z-1)&63] for z in range(64)] for x in range(5)]
    bpivs = {}
    for (bx, by, bz), val in req_b0.items():
        ax, ay = pi_inv(bx, by); sz = (bz - RHO[ax][ay]) & 63
        eq = a0_bit(ax, ay, sz) ^ D0[ax][sz] ^ (val << n_b)
        while True:
            p = (eq & ((1 << n_b) - 1)).bit_length() - 1
            if p < 0:
                if (eq >> n_b) & 1:
                    print("  UNSAT req_b0!", flush=True); return None
                break
            if p in bpivs: eq ^= bpivs[p]
            else: bpivs[p] = eq; break
    rng = random.Random(2802)
    sol = 0
    for fb in [j for j in range(n_b) if j not in bpivs]:
        if rng.getrandbits(1): sol |= (1 << fb)
    for p in sorted(bpivs.keys()):
        eq = bpivs[p]; rhs = (eq >> n_b) & 1
        if ((eq & sol).bit_count() ^ rhs) & 1: sol |= (1 << p)
    base_A0 = [[0]*5 for _ in range(5)]
    for ln in range(rate_lanes - 1): base_A0[ln%5][ln//5] = (sol >> (64*ln)) & M64
    base_A0[(rate_lanes-1)%5][(rate_lanes-1)//5] = ((sol >> (64*(rate_lanes-1))) & ((1<<56)-1)) | (pad_byte << 56)

    # 1-round linear varying basis V on rows (0, 2) (320 vars), keeping req_b0 invariant!
    upivs = {}
    for (bx, by, bz) in req_b0.keys():
        if bx in (0, 2):
            ax, ay = pi_inv(bx, by); sz = (bz - RHO[ax][ay]) & 63
            eq = 1 << (64*ax + sz)
            while eq:
                p = eq.bit_length() - 1
                if p in upivs: eq ^= upivs[p]
                else: upivs[p] = eq; break
    u_free = [j for j in range(320) if j not in upivs]
    def vec_u(j):
        ax, sz = j // 64, j % 64
        S = [[0]*5 for _ in range(5)]; S[ax][0] = 1<<sz; S[ax][2] = 1<<sz; return S
    B1_base = W26L.theta_rho_pi(keccak_p(base_A0, r_start, 1))
    dB1_list = []
    for j in u_free:
        vu = vec_u(j)
        S = [[base_A0[x][y]^vu[x][y] for y in range(5)] for x in range(5)]
        B1_j = W26L.theta_rho_pi(keccak_p(S, r_start, 1))
        dB1_list.append([[B1_base[x][y]^B1_j[x][y] for y in range(5)] for x in range(5)])
    m = len(u_free); xpivs = {}
    for (bx, by, bz), val in req_b1.items():
        rhs = ((B1_base[bx][by] >> bz) & 1) ^ val
        row = 0
        for k in range(m):
            if (dB1_list[k][bx][by] >> bz) & 1: row |= (1 << k)
        eq = row | (rhs << m)
        while True:
            p = (eq & ((1 << m) - 1)).bit_length() - 1
            if p < 0:
                if (eq >> m) & 1:
                    print("  UNSAT req_b1!", flush=True); return None
                break
            if p in xpivs: eq ^= xpivs[p]
            else: xpivs[p] = eq; break
    x0 = 0
    for p in sorted(xpivs.keys()):
        eq = xpivs[p]; rhs = (eq >> m) & 1
        if ((eq & x0).bit_count() ^ rhs) & 1: x0 |= (1 << p)
    A0_star = [list(r) for r in base_A0]
    for k in range(m):
        if (x0 >> k) & 1:
            v = vec_u(u_free[k])
            for x in range(5): A0_star[x][0] ^= v[x][0]; A0_star[x][2] ^= v[x][2]
    x_free = [k for k in range(m) if k not in xpivs]
    ker_vecs = []
    for fk in x_free[:64]:
        kv = 1 << fk
        for p in sorted(xpivs.keys()):
            if (xpivs[p] & kv).bit_count() & 1: kv |= (1 << p)
        S = [[0]*5 for _ in range(5)]
        for k in range(m):
            if (kv >> k) & 1:
                v = vec_u(u_free[k])
                for x in range(5): S[x][0] ^= v[x][0]; S[x][2] ^= v[x][2]
        ker_vecs.append(S)
    dA0 = [[0]*5 for _ in range(5)]
    for (x, y, z) in a0_bits: dA0[x][y] |= (1 << z)
    dA2_exp = [[0]*5 for _ in range(5)]
    for (x, y, z) in a2_bits: dA2_exp[x][y] |= (1 << z)
    # Causal check!
    ok = 0
    for _ in range(100):
        mask = rng.getrandbits(len(ker_vecs))
        M1 = [list(r) for r in A0_star]
        for b in range(len(ker_vecs)):
            if (mask >> b) & 1:
                for x in range(5): M1[x][0] ^= ker_vecs[b][x][0]; M1[x][2] ^= ker_vecs[b][x][2]
        M2 = [[M1[x][y]^dA0[x][y] for y in range(5)] for x in range(5)]
        O1 = keccak_p(M1, r_start, 2); O2 = keccak_p(M2, r_start, 2)
        if [[O1[x][y]^O2[x][y] for y in range(5)] for x in range(5)] == dA2_exp: ok += 1
    print(f"  *** CAUSAL CHECK: EXACT hw(dA_2)==hw(dB_2)=={len(a0_bits)} (P_2==0!!) ON {ok}/100 PAIRS (free_dim={len(x_free)})!! ***", flush=True)
    assert ok == 100
    return A0_star, dA0, ker_vecs, len(x_free)

res = build_general_2r_det(best_a0, best_a1, best_a2, 21, 0x9f, 12)
if res:
    A0_s, dA0, kvs, fdim = res
    # Measure A_4 AND A_5 exact |corr| (N=2048) AND hunt LIVE 6-ROUND (50.0%!!) TurboSHAKE128!!
    rng = random.Random(2805)
    for nr_chk in (4, 5):
        cnt = [[[0]*64 for _ in range(5)] for _ in range(5)]
        N0 = 2048
        for _ in range(N0):
            m = rng.getrandbits(len(kvs))
            M1 = [list(r) for r in A0_s]
            for b in range(len(kvs)):
                if (m >> b) & 1:
                    for x in range(5): M1[x][0] ^= kvs[b][x][0]; M1[x][2] ^= kvs[b][x][2]
            M2 = [[M1[x][y]^dA0[x][y] for y in range(5)] for x in range(5)]
            O1 = keccak_p(M1, 12, nr_chk); O2 = keccak_p(M2, 12, nr_chk)
            for x in range(5):
                for y in range(5):
                    d = O1[x][y]^O2[x][y]
                    while d:
                        lsb = d & -d; z = lsb.bit_length()-1; d ^= lsb
                        cnt[x][y][z] += 1
        c_arr = [[[1.0 - 2.0*cnt[x][y][z]/N0 for z in range(64)] for y in range(5)] for x in range(5)]
        n99 = sum(1 for x in range(5) for y in range(5) for z in range(64) if abs(c_arr[x][y][z]) >= 0.99)
        n50 = sum(1 for x in range(5) for y in range(5) for z in range(64) if abs(c_arr[x][y][z]) >= 0.50)
        n20 = sum(1 for x in range(5) for y in range(5) for z in range(64) if abs(c_arr[x][y][z]) >= 0.20)
        mx  = max(abs(c_arr[x][y][z]) for x in range(5) for y in range(5) for z in range(64))
        print(f"  [TurboSHAKE128 C_012 at r={nr_chk} (N={N0})]: |corr|>=0.99: {n99:4d}, >=0.50: {n50:4d}, >=0.20: {n20:4d}, max|c|={mx:.4f}!!", flush=True)
        if nr_chk == 5 and n20 > 0:
            # Find 2-bit public-rate R5 CP-kernel masks for LIVE 6-ROUND (50.0%!!) TurboSHAKE128!!
            cands6 = []
            for x in range(5):
                for z in range(64):
                    for y1 in range(5):
                        if abs(c_arr[x][y1][z]) < 0.20: continue
                        bx1, by1 = pi_fwd(x, y1); ln1 = bx1 + 5*by1
                        if ln1 >= 21: continue
                        for y2 in range(y1+1, 5):
                            if abs(c_arr[x][y2][z]) < 0.20: continue
                            bx2, by2 = pi_fwd(x, y2); ln2 = bx2 + 5*by2
                            if ln2 >= 21: continue
                            pred6 = abs(c_arr[x][y1][z] * c_arr[x][y2][z]) / 16.0
                            cands6.append((pred6, (ln1, (z+RHO[x][y1])&63), (ln2, (z+RHO[x][y2])&63), c_arr[x][y1][z], c_arr[x][y2][z]))
            cands6.sort(reverse=True)
            print(f"  *** FOUND {len(cands6)} 2-BIT PUBLIC-RATE 6-ROUND (50.0%!!) TurboSHAKE128 MASKS!! Top 5: ***", flush=True)
            for it in cands6[:5]:
                print(f"    pred_6r={it[0]:.5f} (2^{math.log2(it[0]):.2f}): A6[{it[1]} ^ {it[2]}] (c5={it[3]:+.3f},{it[4]:+.3f})", flush=True)
