import time, subprocess, json, random
from wave87a_BLAKE3_2R_DIFFLEN_R1_EXACT_FOLD_STRIKE import CNF as BCNF

# ==============================================================================
# PART 91A: SHA-256 STEP-8 dW[8] MINIMUM WEIGHT OVER ALL s0_32 FIXED POINTS (W3, DELTA != 0)!
# Remember: dW[8] = -(S1(e + DELTA) - S1(e)) - (Ch(e + DELTA, f, g) - Ch(e, f, g))!
# Can dW[8] have hw == 0 or hw == 1 (1 single bit -> INSTANT 34/64-STEP 53.1% BREAK!!)?
# ==============================================================================
print("=== PART 91A: SHA-256 STEP-8 dW[8] MIN WEIGHT OVER s0_32 FIXED POINTS ===")
def cnf_s0(cnf, W):
    r7 = cnf.ror_w(W, 7); r18 = cnf.ror_w(W, 18); sh3 = W[3:] + [cnf.F]*3
    return cnf.xor_w(cnf.xor_w(r7, r18), sh3)
def cnf_S1(cnf, W):
    return cnf.xor_w(cnf.xor_w(cnf.ror_w(W, 6), cnf.ror_w(W, 11)), cnf.ror_w(W, 25))
def cnf_Ch(cnf, E, F, G):
    return [cnf.xor2(cnf.and2(E[i], F[i]), cnf.and2(-E[i], G[i])) for i in range(32)]

# First test for fixed DELTA = 0x02880100 (our Wave 89 workhorse!), then for ARBITRARY s0_32 fixed point DELTA!
for label, fixed_delta in [("DELTA=0x02880100", 0x02880100), ("ANY_s0_FP_DELTA", None)]:
    for target_hw in [0, 1, 2, 3, 4]:
        cnf = BCNF()
        if fixed_delta is not None:
            D = cnf.const_w(fixed_delta)
        else:
            W3 = cnf.new_w(); D = cnf.new_w()
            cnf.cl.append(list(D)) # D != 0
            # Require low 3 bits of D == 0 (for high domino yield) or arbitrary? Test arbitrary first!
            W3p = cnf.add_w(W3, D)
            cnf.eq_w(cnf.add_w(cnf_s0(cnf, W3), D), cnf_s0(cnf, W3p))
        E = cnf.new_w(); F = cnf.new_w(); G = cnf.new_w()
        Ep = cnf.add_w(E, D)
        # b1 = S1(E) + Ch(E,F,G), b2 = S1(Ep) + Ch(Ep,F,G), dW8 = b1 - b2 <=> b2 + dW8 == b1!
        b1 = cnf.add_w(cnf_S1(cnf, E), cnf_Ch(cnf, E, F, G))
        b2 = cnf.add_w(cnf_S1(cnf, Ep), cnf_Ch(cnf, Ep, F, G))
        dW8 = cnf.new_w()
        cnf.eq_w(cnf.add_w(b2, dW8), b1)
        if target_hw > 0: cnf.cl.append(list(dW8)) # dW8 != 0 when testing hw>=1!
        cnf.at_most(dW8, target_hw)
        fn = f"/tmp/w91a_{label}_{target_hw}.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        t0 = time.time()
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=91", "--time=10", fn], capture_output=True, text=True)
        st = {10:"SAT",20:"UNSAT"}.get(res.returncode,"TO")
        print(f"  [{label:16s} | hw(dW[8])<={target_hw}] {st:5s} in {time.time()-t0:.2f}s", end="", flush=True)
        if st == "SAT":
            vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
            rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
            dv = fixed_delta if fixed_delta is not None else rd(D)
            print(f" -> DELTA={hex(dv)} (hw={dv.bit_count()}), dW8={hex(rd(dW8))} (hw={rd(dW8).bit_count()}), E={hex(rd(E))}, E&D={hex(rd(E)&dv)}", flush=True)
            if fixed_delta is None and target_hw <= 1:
                print(f"     W3={hex(rd(W3))}", flush=True)
            if target_hw >= 1: break
        else: print(flush=True)

# ==============================================================================
# PART 91B: REAL 135-BYTE FIPS 202 SHA3-256 HYBRID --ddt4 (AT MOST K DDT==2 ROWS OUT OF 320)!
# Goal: Cross the 107-bit Q_2 linearization phase transition on REAL FIPS 202 SHA3-256 ->
#       SMASH SHA3-256's Wave 74 3r-locked O(1) 4r collision dimension PAST 2^5!!
# ==============================================================================
print("\n=== PART 91B: REAL 135-BYTE FIPS 202 SHA3-256 HYBRID DDT==4 (AT MOST K DDT==2 ROWS OUT OF 320!) ===")
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import RC, RHO, M64, k_round, DDT, fiber_affine_eqs, fiber_chi5_affine, apply_L, apply_L_inv, axor, CNF as KCNF

CYC0 = [0]*25
for x,y,z in [(2,0,0),(2,4,0),(3,0,34),(3,3,34),(4,3,47),(4,4,47)]: CYC0[x+5*y] |= (1<<z)
B2_tgt = apply_L(CYC0)
dA1_tgt = apply_L_inv(CYC0)
CYC0_PTS = [(2,0,0),(2,4,0),(3,0,34),(3,3,34),(4,3,47),(4,4,47)]
INV_PI = {(y, (2*x + 3*y) % 5): (x, y) for x in range(5) for y in range(5)}
def b1_a1_bits(bx, by, bz):
    ax, ay = INV_PI[(bx, by)]; az = (bz - RHO[ax][ay]) % 64
    bits = [(ax, ay, az)]
    for yy in range(5): bits.append(((ax-1)%5, yy, az)); bits.append(((ax+1)%5, yy, (az-1)%64))
    return bits

# Build reusable SHA3-256 base CNF (M + dM, all 320 rows hw(dB0)>=2, indicator is_ddt2[r] for DDT==2 rows)!
def test_sha3_hybrid(max_ddt2, seed=91, tlim=10):
    rl = 17; pad_b = 0x86
    cnf = KCNF()
    m_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    dm_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    m_l = []; dm_l = []
    for i in range(rl):
        x, y = i%5, i//5; nb = 56 if i==rl-1 else 64
        for z in range(nb):
            vm = cnf.new(); vd = cnf.new()
            m_v[x][y][z] = vm; dm_v[x][y][z] = vd
            m_l.append((i, z, vm)); dm_l.append((i, z, vd))
    px, py = (rl-1)%5, (rl-1)//5
    for b in range(8): m_v[px][py][56+b] = cnf.T if ((pad_b>>b)&1) else cnf.F
    def bL(A):
        C = [[cnf.xor_l([A[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                bx, by = y, (2*x+3*y)%5; r = RHO[x][y]
                for z in range(64): B[bx][by][(z+r)%64] = cnf.xor2(A[x][y][z], D[x][z])
        return B
    B0 = bL(m_v); dB0 = bL(dm_v)
    is_ddt2 = []
    for by in range(5):
        for bz in range(64):
            dy = sum(((dA1_tgt[5*by+bx]>>bz)&1)<<bx for bx in range(5))
            dvs = [dB0[bx][by][bz] for bx in range(5)]; xvs = [B0[bx][by][bz] for bx in range(5)]
            ind = cnf.new()
            for dx in range(32):
                cl = [(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)]
                if DDT[dx][dy] == 0 or bin(dx).count("1") < 2:
                    cnf.cl.append(cl)
                elif DDT[dx][dy] == 2:
                    cnf.cl.append(cl + [ind]) # if dx is DDT==2, ind MUST be true!
            is_ddt2.append(ind)
            for i in range(5):
                d0,d1,d2 = dvs[i],dvs[(i+1)%5],dvs[(i+2)%5]; x1,x2 = xvs[(i+1)%5],xvs[(i+2)%5]
                cnf.eq_c(cnf.xor_l([d0,d2,cnf.and2(d1,d2),cnf.and2(d1,x2),cnf.and2(d2,x1)]), (dy>>i)&1)
    cnf.at_most(is_ddt2, max_ddt2)
    a1c = {}
    def ga1(ax,ay,az):
        k=(ax,ay,az)
        if k not in a1c:
            v = cnf.xor2(B0[ax][ay][az], cnf.and2(-B0[(ax+1)%5][ay][az], B0[(ax+2)%5][ay][az]))
            if ax==0 and ay==0 and ((RC[0]>>az)&1): v = -v
            a1c[k] = v
        return a1c[k]
    for (bx,by,bz) in CYC0_PTS:
        cnf.eq_c(cnf.xor_l([ga1(*p) for p in b1_a1_bits((bx-1)%5, by, bz)]), 1)
        cnf.eq_c(cnf.xor_l([ga1(*p) for p in b1_a1_bits((bx+1)%5, by, bz)]), 0)
    fn = f"/tmp/w91b_s3_k{max_ddt2}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = {10:"SAT",20:"UNSAT"}.get(res.returncode,"TO")
    if st != "SAT":
        print(f"  [SHA3-256 max_ddt2<={max_ddt2:3d} (target linB1>={120-max_ddt2:3d})] {st:5s} in {dt:5.2f}s", flush=True)
        return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    M1 = [0]*25; dM = [0]*25
    for i, z, v in m_l:
        if v in vals: M1[i] |= (1<<z)
    M1[rl-1] |= (pad_b << 56)
    for i, z, v in dm_l:
        if v in vals: dM[i] |= (1<<z)
    dB0_s = apply_L(dM)
    act_ddt2 = sum(1 for y in range(5) for z in range(64)
                   if DDT[sum(((dB0_s[5*y+l]>>z)&1)<<l for l in range(5))][sum(((dA1_tgt[5*y+l]>>z)&1)<<l for l in range(5))] == 2)
    # Compute exact R_0 + R_1 linear dimension!
    n_free = rl*64 - 8
    A0_m = [[(1<<(l*64+z)) if (l<rl and (l<rl-1 or z<56)) else 0 for z in range(64)] for l in range(25)]
    C_m = [[0]*64 for _ in range(5)]
    for x in range(5):
        for z in range(64):
            mm = 0
            for y in range(5): mm ^= A0_m[x+5*y][z]
            C_m[x][z] = mm
    D_m = [[C_m[(x-1)%5][z] ^ C_m[(x+1)%5][(z-1)%64] for z in range(64)] for x in range(5)]
    B0_m = [[0]*64 for _ in range(25)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x+3*y)%5; r = RHO[x][y]
            for z in range(64): B0_m[bx+5*by][(z+r)%64] = A0_m[x+5*y][z] ^ D_m[x][z]
    pivs = {}
    for by in range(5):
        for bz in range(64):
            dx = sum(((dB0_s[5*by+l]>>bz)&1)<<l for l in range(5))
            mr = [B0_m[5*by+l][bz] for l in range(5)]
            for i in range(5):
                d1, d2 = (dx>>((i+1)%5))&1, (dx>>((i+2)%5))&1
                msk = (mr[(i+2)%5] if d1 else 0) ^ (mr[(i+1)%5] if d2 else 0)
                while msk:
                    c = msk.bit_length()-1
                    if c in pivs: msk ^= pivs[c]
                    else: pivs[c] = msk; break
    r0_dim = n_free - len(pivs)
    print(f"  *** [SHA3-256 max_ddt2<={max_ddt2:3d}] SAT in {dt:5.2f}s!! actual_ddt2={act_ddt2:3d} -> EXACT R0_dim={r0_dim:3d} (linB1_dim={r0_dim-12:3d} vs Wave74=64!!) ***", flush=True)
    return {"max_ddt2": max_ddt2, "act_ddt2": act_ddt2, "r0_dim": r0_dim, "linB1_dim": r0_dim-12, "M1": M1[:rl], "dM": dM[:rl]}

best_s3 = None
for k in [80, 50, 30, 20, 10, 5]:
    r = test_sha3_hybrid(k, seed=91, tlim=8)
    if r is not None: best_s3 = r
    else: break
if best_s3:
    json.dump(best_s3, open("/home/devon/overnight_bt/wave91b_SHA3_256_HYBRID_DDT4.json", "w"), indent=2)
