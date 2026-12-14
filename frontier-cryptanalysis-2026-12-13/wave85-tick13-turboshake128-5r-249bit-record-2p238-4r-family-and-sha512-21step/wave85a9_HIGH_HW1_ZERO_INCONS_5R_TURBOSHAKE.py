import time, json, random, subprocess, sys
sys.path.insert(0, "/home/devon/overnight_bt")
from wave81a3_ALGEBRAIC_SYM_A2_FAMILY import (
    RC, RHO, rol64, k_round, chi5, DDT, FIBER, fiber_affine_eqs, fiber_chi5_affine
)
from wave81a9_SOLVE_100PCT_SYM_A3_TURBOSHAKE import fiber_chi5_hw1, uxor
from wave81a10_FIND_FES_READY_SYM_A3 import iterative_q_elim

M64 = (1 << 64) - 1
EQS = [[9 if DDT[dx][dy]==0 else (5 - (DDT[dx][dy].bit_length()-1)) for dy in range(32)] for dx in range(32)]
MIN_COST = [0 if dy==0 else min(EQS[dx][dy] for dx in range(1,32) if DDT[dx][dy]>0) for dy in range(32)]

M_mat = [0]*320
for x in range(5):
    for z in range(64):
        M_mat[x*64+z] = (1<<(x*64+z)) | (1<<(((x-1)%5)*64+z)) | (1<<(((x+1)%5)*64+((z-1)%64)))
aug = [M_mat[i] | (1<<(320+i)) for i in range(320)]
for col in range(320):
    piv = next(r for r in range(col, 320) if (aug[r]>>col)&1)
    aug[col], aug[piv] = aug[piv], aug[col]
    for r in range(320):
        if r != col and ((aug[r]>>col)&1): aug[r] ^= aug[col]
Minv = [aug[i]>>320 for i in range(320)]

def apply_L_inv(B):
    T = [0]*25
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x+3*y)%5; T[x+5*y] = rol64(B[bx+5*by], -RHO[x][y])
    Cp = [T[x]^T[x+5]^T[x+10]^T[x+15]^T[x+20] for x in range(5)]
    cpv = sum(Cp[x]<<(64*x) for x in range(5))
    C = [sum((((Minv[x*64+z]&cpv).bit_count()&1)<<z) for z in range(64)) for x in range(5)]
    D = [C[(x-1)%5]^rol64(C[(x+1)%5], 1) for x in range(5)]
    return [T[x+5*y]^D[x] for y in range(5) for x in range(5)]

def apply_L(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5]^rol64(C[(x+1)%5], 1) for x in range(5)]
    B = [0]*25
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x+3*y)%5; B[bx+5*by] = rol64(A[x+5*y]^D[x], RHO[x][y])
    return B

CYC0_PTS = [(2, 0, 0), (2, 4, 0), (3, 0, 34), (3, 3, 34), (4, 3, 47), (4, 4, 47)]
OPT_DXS  = [6, 13, 14, 30, 16, 16]
dB3_flat = [0]*25
for (xb, y, z), dx in zip(CYC0_PTS, OPT_DXS):
    for l in range(5):
        if (dx>>l)&1: dB3_flat[5*y+l] |= (1<<z)
dA2_flat = apply_L_inv(dB3_flat)

def axor(p, q): return (p[0]^q[0], p[1]^q[1])

class CNF:
    def __init__(self): self.nv = 1; self.T = 1; self.F = -1; self.cl = [[1]]
    def new(self): self.nv += 1; return self.nv
    def eq_c(self, v, val): self.cl.append([v if val else -v])
    def xor2(self, a, b):
        if a==self.F: return b
        if b==self.F: return a
        if a==self.T: return -b
        if b==self.T: return -a
        if a==b: return self.F
        if a==-b: return self.T
        o = self.new()
        self.cl.append([-o,a,b]); self.cl.append([-o,-a,-b]); self.cl.append([o,-a,b]); self.cl.append([o,a,-b])
        return o
    def xor_l(self, vs):
        cur = self.F
        for v in vs: cur = self.xor2(cur, v)
        return cur
    def and2(self, a, b):
        if a==self.F or b==self.F: return self.F
        if a==self.T: return b
        if b==self.T: return a
        o = self.new()
        self.cl.append([-o,a]); self.cl.append([-o,b]); self.cl.append([-a,-b,o])
        return o
    def at_most(self, xs, m):
        n = len(xs)
        if m < 0: self.cl.append([]); return
        if m == 0:
            for x in xs: self.cl.append([-x])
            return
        if m >= n: return
        s = [[self.new() for _ in range(m)] for _ in range(n - 1)]
        self.cl.append([-xs[0], s[0][0]])
        for j in range(1, m): self.cl.append([-s[0][j]])
        for i in range(1, n - 1):
            self.cl.append([-xs[i], s[i][0]])
            self.cl.append([-s[i-1][0], s[i][0]])
            for j in range(1, m):
                self.cl.append([-xs[i], -s[i-1][j-1], s[i][j]])
                self.cl.append([-s[i-1][j], s[i][j]])
            self.cl.append([-xs[i], -s[i-1][m-1]])
        self.cl.append([-xs[n-1], -s[n-2][m-1]])

def solve_high_hw1_trail(min_hw1=160, seed=1):
    # Require EVERY row of dB0 to have hw in {1, 2}, AND at least min_hw1 rows with hw == 1 (so max_hw2 = 320 - min_hw1)!
    cnf = CNF()
    dm_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    dm_l = []
    for i in range(21):
        x, y = i%5, i//5; nb = 56 if i==20 else 64
        for z in range(nb):
            v = cnf.new(); dm_v[x][y][z] = v; dm_l.append((x,y,z,v))
    def bL(A):
        C = [[cnf.xor_l([A[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                bx, by = y, (2*x+3*y)%5; r = RHO[x][y]
                for z in range(64): B[bx][by][(z+r)%64] = cnf.xor2(A[x][y][z], D[x][z])
        return B
    dB0 = bL(dm_v)
    cnf.cl.append([v for _,_,_,v in dm_l])
    dA1_v = [[[cnf.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    is_hw2_lits = []
    for by in range(5):
        for bz in range(64):
            dvs = [dB0[bx][by][bz] for bx in range(5)]
            yvs = [dA1_v[bx][by][bz] for bx in range(5)]
            xvs = [cnf.new() for _ in range(5)]
            for i in range(5):
                d0,d1,d2 = dvs[i],dvs[(i+1)%5],dvs[(i+2)%5]; x1,x2 = xvs[(i+1)%5],xvs[(i+2)%5]
                lhs = cnf.xor_l([d0, d2, cnf.and2(d1,d2), cnf.and2(d1,x2), cnf.and2(d2,x1)])
                cnf.eq_c(cnf.xor2(lhs, yvs[i]), 0)
            ind2 = cnf.new()
            for dx in range(32):
                hw = bin(dx).count("1")
                cl = [(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)]
                if hw not in (1, 2):
                    cnf.cl.append(cl)
                else:
                    cnf.cl.append(cl + ([ind2] if hw == 2 else [-ind2]))
            is_hw2_lits.append(ind2)
    cnf.at_most(is_hw2_lits, 320 - min_hw1)

    dB1 = bL(dA1_v)
    for by in range(5):
        for bz in range(64):
            dy = sum(((dA2_flat[5*by+bx]>>bz)&1)<<bx for bx in range(5))
            dvs = [dB1[bx][by][bz] for bx in range(5)]
            if dy == 0:
                for v in dvs: cnf.eq_c(v, 0)
                continue
            mc = MIN_COST[dy]
            for dx in range(32):
                if not (DDT[dx][dy]>0 and EQS[dx][dy]==mc):
                    cnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)])

    fn = f"/tmp/w85a9_hw1_{min_hw1}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", "--time=25", fn],
                         capture_output=True, text=True)
    dt = time.time() - t0
    if res.returncode != 10:
        print(f"  [min_hw1={min_hw1}] {'UNSAT' if res.returncode==20 else 'TO'} in {dt:.2f}s (nv={cnf.nv})")
        return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    dm_f = [0]*25
    for x,y,z,v in dm_l:
        if v in vals: dm_f[x+5*y] |= (1<<z)
    da1_f = [0]*25
    for x in range(5):
        for y in range(5):
            for z in range(64):
                if dA1_v[x][y][z] in vals: da1_f[x+5*y] |= (1<<z)
    print(f"  [min_hw1={min_hw1}] SAT in {dt:.2f}s! Running iterative_q_elim + pure-GF(2) kill...")
    return dm_f, da1_f

def test_rescue(dm_fl, da1_fl):
    nvars = 21*64
    db0 = apply_L(dm_fl); db1 = apply_L(da1_fl)
    A0 = [[(1<<(l*64+z), 0) for z in range(64)] if l < 21 else [(0,0)]*64 for l in range(25)]
    C0 = [[(0,0)]*64 for _ in range(5)]
    for x in range(5):
        for z in range(64):
            acc=(0,0)
            for y in range(5): acc=axor(acc, A0[x+5*y][z])
            C0[x][z]=acc
    D0 = [[axor(C0[(x-1)%5][z], C0[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B0 = [[(0,0)]*64 for _ in range(25)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x+3*y)%5; r = RHO[x][y]
            for z in range(64): B0[bx+5*by][(z+r)%64] = axor(A0[x+5*y][z], D0[x][z])

    r0_eqs = [(A0[20][56+b][0], A0[20][56+b][1]^((0x9F>>b)&1)) for b in range(8)]
    for y in range(5):
        for z in range(64):
            dx = sum(((db0[5*y+l]>>z)&1)<<l for l in range(5))
            dy = sum(((da1_fl[5*y+l]>>z)&1)<<l for l in range(5))
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc=(0,0)
                for l in range(5):
                    if (fm>>l)&1: acc=axor(acc, B0[5*y+l][z])
                r0_eqs.append((acc[0], acc[1]^fr))
    pivs={}
    for m, rhs in r0_eqs:
        cm, cr = m, rhs
        while cm:
            msb = cm.bit_length()-1
            if msb in pivs: pm, pr = pivs[msb]; cm ^= pm; cr ^= pr
            else: pivs[msb] = (cm, cr); break
        else:
            if cr: return None
    dim_u = nvars - len(pivs)
    free_v = [v for v in range(nvars) if v not in pivs]; po = sorted(pivs.keys())
    def sf_u(fa):
        x = dict(fa)
        for p in po:
            pm, pr = pivs[p]; val = pr; rem = pm ^ (1<<p)
            while rem: lb=(rem&-rem).bit_length()-1; val^=x[lb]; rem^=(1<<lb)
            x[p] = val
        return sum(x[i]<<i for i in range(nvars))
    x0_u = sf_u({v:0 for v in free_v})
    bas_u = [sf_u({v:(1 if v==fv else 0) for v in free_v}) ^ x0_u for fv in free_v]
    def to_u(f):
        m, c = f; cu = c ^ ((m & x0_u).bit_count() & 1); mu = 0
        for i, bv in enumerate(bas_u):
            if (m & bv).bit_count() & 1: mu |= (1 << i)
        return (mu, cu)

    quad_defs = []; A1_u = [[None]*64 for _ in range(25)]
    for y in range(5):
        for z in range(64):
            dx = sum(((db0[5*y+l]>>z)&1)<<l for l in range(5))
            dy = sum(((da1_fl[5*y+l]>>z)&1)<<l for l in range(5))
            b_u = [to_u(B0[5*y+l][z]) for l in range(5)]
            if bin(dx).count("1") >= 2:
                aff = fiber_chi5_affine(dx, dy)
                for j in range(5):
                    am, ac = aff[j]; mu, cu = 0, ac
                    for l in range(5):
                        if (am>>l)&1: mu ^= b_u[l][0]; cu ^= b_u[l][1]
                    rcb = ((RC[0]>>z)&1) if (y==0 and j==0) else 0
                    A1_u[5*y+j][z] = (mu, 0, cu ^ rcb)
            else:
                f1 = fiber_chi5_hw1(dx, dy)
                for j in range(5):
                    rcb = ((RC[0]>>z)&1) if (y==0 and j==0) else 0
                    if f1[j][0] == "lin":
                        _, am, ac = f1[j]; mu, cu = 0, ac
                        for l in range(5):
                            if (am>>l)&1: mu ^= b_u[l][0]; cu ^= b_u[l][1]
                        A1_u[5*y+j][z] = (mu, 0, cu ^ rcb)
                    else:
                        _, am, ac, ai, bi = f1[j]; mu, cu = 0, ac
                        for l in range(5):
                            if (am>>l)&1: mu ^= b_u[l][0]; cu ^= b_u[l][1]
                        qid = len(quad_defs); quad_defs.append((b_u[ai], b_u[bi]))
                        A1_u[5*y+j][z] = (mu, 1 << qid, cu ^ rcb)

    C1_u = [[(0,0,0)]*64 for _ in range(5)]
    for x in range(5):
        for z in range(64):
            acc=(0,0,0)
            for y in range(5): acc=uxor(acc, A1_u[x+5*y][z])
            C1_u[x][z]=acc
    D1_u = [[uxor(C1_u[(x-1)%5][z], C1_u[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B1_u = [[(0,0,0)]*64 for _ in range(25)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x+3*y)%5; r = RHO[x][y]
            for z in range(64): B1_u[bx+5*by][(z+r)%64] = uxor(A1_u[x+5*y][z], D1_u[x][z])
    r1_eqs_uq = []
    for y in range(5):
        for z in range(64):
            dx = sum(((db1[5*y+l]>>z)&1)<<l for l in range(5))
            dy = sum(((dA2_flat[5*y+l]>>z)&1)<<l for l in range(5))
            if dy == 0: continue
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc=(0,0,0)
                for l in range(5):
                    if (fm>>l)&1: acc=uxor(acc, B1_u[5*y+l][z])
                r1_eqs_uq.append((acc[0], acc[1], acc[2]^fr))

    res = iterative_q_elim(dim_u, quad_defs, r1_eqs_uq)
    if res is None:
        qp={}; pu=[]
        for mu,mq,r in r1_eqs_uq:
            cmu,cmq,cr=mu,mq,r
            while cmq:
                msb=cmq.bit_length()-1
                if msb in qp: pmu,pmq,pr=qp[msb]; cmu^=pmu; cmq^=pmq; cr^=pr
                else: qp[msb]=(cmu,cmq,cr); break
            else: pu.append((cmu,cr))
        up={}; inc=0
        for mu,cr in pu:
            cm,r=mu,cr
            while cm:
                msb=cm.bit_length()-1
                if msb in up: pm,pr=up[msb]; cm^=pm; r^=pr
                else: up[msb]=(cm,r); break
            else:
                if r: inc+=1
        print(f"    -> INCONS: dim_u={dim_u}, nq={len(quad_defs)}, pure_u={len(pu)}, q_eqs={len(qp)}, raw_incons={inc}")
        return None
    dw, fqs, feqs, u0_f, bas_f = res
    spare = dw - len(feqs)
    fes_dim = len(fqs) - spare
    print(f"    *** CONSISTENT!! dw={dw}, used_q={len(fqs)}, q_eqs={len(feqs)}, SPARE={spare:+d}, FES_DIM={fes_dim}!! ***")
    # Try killing ALL used_q quads (random choice of a_j=0 or b_j=0 across 50 random masks!)
    rng = random.Random(859)
    for att in range(50):
        kill_eqs = [(fqs[j][rng.getrandbits(1)]) for j in range(len(fqs))] + [(mw, r) for mw, _mq, r in feqs]
        kp={}; kinc=0
        for mw, r in kill_eqs:
            cm, cr = mw, r
            while cm:
                msb=cm.bit_length()-1
                if msb in kp: pm,pr=kp[msb]; cm^=pm; cr^=pr
                else: kp[msb]=(cm,cr); break
            else:
                if cr: kinc += 1
        if kinc == 0:
            fdim = dw - len(kp)
            fw = [v for v in range(dw) if v not in kp]; kpo = sorted(kp.keys())
            def sfw(fa):
                x = dict(fa)
                for p in kpo:
                    pm,pr=kp[p]; val=pr; rem=pm^(1<<p)
                    while rem: lb=(rem&-rem).bit_length()-1; val^=x[lb]; rem^=(1<<lb)
                    x[p]=val
                return sum(x[i]<<i for i in range(dw))
            w0 = sfw({v:0 for v in fw})
            wbas = [sfw({v:(1 if v==fv else 0) for v in fw})^w0 for fv in fw]
            def w_to_M(wi):
                ui = u0_f
                for i in range(dw):
                    if (wi>>i)&1: ui ^= bas_f[i]
                xi = x0_u
                for i in range(dim_u):
                    if (ui>>i)&1: xi ^= bas_u[i]
                return [(xi>>(l*64))&M64 if l<21 else 0 for l in range(25)]
            M1 = w_to_M(w0); M2 = [M1[i]^dm_fl[i] for i in range(25)]
            A2_1 = k_round(k_round(M1, RC[0]), RC[1]); A2_2 = k_round(k_round(M2, RC[0]), RC[1])
            assert apply_L([A2_1[i]^A2_2[i] for i in range(25)]) == dB3_flat
            # Map all basis vectors directly to 21-lane message XOR basis!
            m_bas = [[w_to_M(w0^bv)[l]^M1[l] for l in range(21)] for bv in wbas]
            print(f"    ******************************************************************************")
            print(f"    *** EUREKA!! PURE-GF(2) EXACT 1-BLOCK TURBOSHAKE128 ΔB_3 == dB3 (6 ROWS!) ***")
            print(f"    *** EXACT LINEAR SUBSPACE dim = {fdim} (2^{fdim} PAIRS!!) [kill attempt {att+1}] ***")
            print(f"    ******************************************************************************")
            json.dump({"dim": fdim, "M1": M1, "dm": dm_fl, "m_bas": m_bas, "dB3": dB3_flat},
                      open("/home/devon/overnight_bt/wave85a9_TURBOSHAKE_5R_SUBSPACE_WINNER.json", "w"))
            return fdim
    print(f"      (50 random kill-all-q masks had min incons > 0; system IS consistent with FES_DIM={fes_dim}!)")
    return 0

if __name__ == "__main__":
    for mh in [200, 175, 150, 125]:
        r = solve_high_hw1_trail(min_hw1=mh, seed=85+mh)
        if r is not None:
            fdim = test_rescue(*r)
            if fdim and fdim >= 20:
                break
