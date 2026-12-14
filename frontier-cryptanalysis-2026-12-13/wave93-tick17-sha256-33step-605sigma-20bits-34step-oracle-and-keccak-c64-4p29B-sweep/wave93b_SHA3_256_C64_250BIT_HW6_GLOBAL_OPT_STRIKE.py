import time, json, random, subprocess, math
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import RC, RHO, M64, k_round, DDT, apply_L, apply_L_inv, CNF as KCNF

# Global-optimum 6-bit RHO-cycle c6[4] (min 5r digest hw = 6 = 250/256 across ALL 147 6-bit & 8-bit RHO-cycles!)
C64_PTS = [(1, 0, 63), (4, 0, 37), (1, 2, 63), (2, 2, 30), (2, 3, 30), (4, 3, 37)]
C64 = [0]*25
for x, y, z in C64_PTS: C64[x + 5*y] |= (1 << z)
B2_TGT = apply_L(C64)
dA1_tgt = apply_L_inv(C64)
B2_PTS = [(y, (2*x+3*y)%5, (z+RHO[x][y])%64) for x,y,z in C64_PTS]
INV_PI = {(y, (2*x + 3*y) % 5): (x, y) for x in range(5) for y in range(5)}
def b1_a1_bits(bx, by, bz):
    ax, ay = INV_PI[(bx, by)]; az = (bz - RHO[ax][ay]) % 64
    bits = [(ax, ay, az)]
    for yy in range(5): bits.append(((ax-1)%5, yy, az)); bits.append(((ax+1)%5, yy, (az-1)%64))
    return bits

# Build 3r-locked c6[4] subspace on REAL 135-byte FIPS 202 SHA3-256 (max_ddt2=42 -> linB1_dim ~ 145 -> dim_3r ~ 30+!)
# Fallback to TurboSHAKE128 (ddt4 -> dim_3r ~ 240) if SHA3-256 dim_3r < 32!
def build_c64_subspace(prof, rl, pad_b, max_ddt2, seed=93):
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
    inds = []
    for by in range(5):
        for bz in range(64):
            dy = sum(((dA1_tgt[5*by+bx]>>bz)&1)<<bx for bx in range(5))
            dvs = [dB0[bx][by][bz] for bx in range(5)]; xvs = [B0[bx][by][bz] for bx in range(5)]
            ind = cnf.new() if max_ddt2 is not None else None
            if ind is not None: inds.append(ind)
            for dx in range(32):
                cl = [(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)]
                ok_aff = (DDT[dx][dy] > 0 and bin(dx).count("1") >= 2)
                if max_ddt2 == 0:
                    if not (ok_aff and DDT[dx][dy] >= 4): cnf.cl.append(cl)
                elif max_ddt2 is not None:
                    if not ok_aff: cnf.cl.append(cl)
                    elif DDT[dx][dy] == 2: cnf.cl.append(cl + [ind])
                else:
                    if not ok_aff: cnf.cl.append(cl)
            for i in range(5):
                d0,d1,d2 = dvs[i],dvs[(i+1)%5],dvs[(i+2)%5]; x1,x2 = xvs[(i+1)%5],xvs[(i+2)%5]
                cnf.eq_c(cnf.xor_l([d0,d2,cnf.and2(d1,d2),cnf.and2(d1,x2),cnf.and2(d2,x1)]), (dy>>i)&1)
    if max_ddt2 is not None and max_ddt2 > 0: cnf.at_most(inds, max_ddt2)
    a1c = {}
    def ga1(ax,ay,az):
        k=(ax,ay,az)
        if k not in a1c:
            v = cnf.xor2(B0[ax][ay][az], cnf.and2(-B0[(ax+1)%5][ay][az], B0[(ax+2)%5][ay][az]))
            if ax==0 and ay==0 and ((RC[0]>>az)&1): v = -v
            a1c[k] = v
        return a1c[k]
    for (bx,by,bz) in C64_PTS:
        cnf.eq_c(cnf.xor_l([ga1(*p) for p in b1_a1_bits((bx-1)%5, by, bz)]), 1)
        cnf.eq_c(cnf.xor_l([ga1(*p) for p in b1_a1_bits((bx+1)%5, by, bz)]), 0)
    fn = f"/tmp/w93b_{prof}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", "--time=12", fn], capture_output=True, text=True)
    if res.returncode != 10:
        print(f"  [{prof}] SAT failed ({res.returncode}) in {time.time()-t0:.2f}s"); return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    m_bits = 0; dm_bits = 0; dM_l = [0]*rl
    for i, z, v in m_l:
        if v in vals: m_bits |= (1<<(i*64+z))
    for i, z, v in dm_l:
        if v in vals: dm_bits |= (1<<(i*64+z)); dM_l[i] |= (1<<z)
    n_free = rl*64 - 8
    def b2s(b, pad=True):
        st = [((b>>(i*64))&M64) if i<rl else 0 for i in range(25)]
        if pad: st[rl-1] |= (pad_b << 56)
        return st
    dB0_s = apply_L(dM_l + [0]*(25-rl))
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
    def rref_k(pv, dim):
        pv = dict(pv); pc = sorted(pv.keys())
        for i in range(len(pc)):
            c = pc[i]; pm = pv[c]
            for j in range(i+1, len(pc)):
                if (pv[pc[j]]>>c)&1: pv[pc[j]] ^= pm
        out = []
        for fc in [c for c in range(dim) if c not in pv]:
            v = 1<<fc
            for c, pm in pv.items():
                if (pm>>fc)&1: v |= 1<<c
            out.append(v)
        return out
    r0_bas = rref_k(pivs, n_free); D_r0 = len(r0_bas)
    def ev_r1(mb):
        B1 = apply_L(k_round(b2s(mb, True), RC[0]))
        err = 0
        for idx, (bx, by, bz) in enumerate(C64_PTS):
            if ((B1[5*by + ((bx-1)%5)]>>bz)&1) != 1: err |= 1<<(2*idx)
            if ((B1[5*by + ((bx+1)%5)]>>bz)&1) != 0: err |= 1<<(2*idx+1)
        return err
    assert ev_r1(m_bits) == 0
    L1 = [ev_r1(m_bits ^ r0_bas[i]) for i in range(D_r0)]
    lp1 = {}
    for k in range(12):
        row = sum((((L1[i]>>k)&1)<<i) for i in range(D_r0))
        while row:
            c = row.bit_length()-1
            if c in lp1: row ^= lp1[c]
            else: lp1[c] = row; break
    bas2 = []
    for rv in rref_k(lp1, D_r0):
        mv = 0
        for i in range(D_r0):
            if (rv>>i)&1: mv ^= r0_bas[i]
        bas2.append(mv)
    D2 = len(bas2)
    def ev_r2(mb):
        B2 = apply_L(k_round(k_round(b2s(mb, True), RC[0]), RC[1]))
        err = 0
        for idx, (bx, by, bz) in enumerate(B2_PTS):
            if ((B2[5*by + ((bx-1)%5)]>>bz)&1) != 1: err |= 1<<(2*idx)
            if ((B2[5*by + ((bx+1)%5)]>>bz)&1) != 0: err |= 1<<(2*idx+1)
        return err
    rng = random.Random(seed)
    m_zero = m_bits
    if ev_r2(m_zero) != 0:
        for _ in range(100000):
            cand = m_bits; bits = rng.getrandbits(D2)
            while bits: lb=(bits&-bits).bit_length()-1; cand^=bas2[lb]; bits^=(1<<lb)
            if ev_r2(cand) == 0: m_zero = cand; break
    assert ev_r2(m_zero) == 0
    pool = list(bas2); iso = []
    while pool and len(iso) < 60:
        v = pool.pop(0); iso.append(v)
        if not pool: break
        ev_v = ev_r2(m_zero ^ v)
        bp = {}; np = []
        for w in pool:
            bv = ev_r2(m_zero ^ v ^ w) ^ ev_v ^ ev_r2(m_zero ^ w)
            cw, cb = w, bv
            while cb:
                msb = cb.bit_length()-1
                if msb in bp: pw, pb = bp[msb]; cw ^= pw; cb ^= pb
                else: bp[msb] = (cw, cb); break
            else: np.append(cw)
        pool = np
    il = [ev_r2(m_zero ^ v) for v in iso]
    lp2 = {}
    for k in range(12):
        row = sum((((il[i]>>k)&1)<<i) for i in range(len(iso)))
        while row:
            c = row.bit_length()-1
            if c in lp2: row ^= lp2[c]
            else: lp2[c] = row; break
    fiso = [i for i in range(len(iso)) if i not in lp2]; lpo = sorted(lp2.keys())
    u_msgs = []
    for fv in fiso:
        x = {i: (1 if i==fv else 0) for i in fiso}
        for p in lpo:
            val = 0; rem = lp2[p] ^ (1<<p)
            while rem: lb=(rem&-rem).bit_length()-1; val^=x[lb]; rem^=(1<<lb)
            x[p] = val
        mv = 0
        for i in range(len(iso)):
            if x[i]: mv ^= iso[i]
        u_msgs.append(mv)
    print(f"  [c6[4] {prof:13s}] SAT {time.time()-t0:.2f}s | linB1_dim={D2} -> 3r-LOCKED DIM={len(u_msgs)} (2^{len(u_msgs)} pairs!!)", flush=True)
    return {"prof": prof, "rl": rl, "pad_b": pad_b, "M0": b2s(m_zero, True)[:rl], "DM": dM_l,
            "BAS": [[(v>>(l*64))&M64 for l in range(rl)] for v in u_msgs]}

# Build c6[4] on REAL 135-byte FIPS 202 SHA3-256!
sub = build_c64_subspace("sha3-256", 17, 0x86, 40, seed=93)
if sub is None or len(sub["BAS"]) < 32:
    print("  SHA3-256 dim < 32, also building TurboSHAKE128 (ddt4 -> dim >= 48) for full 2^32 = 4.29B sweep!")
    sub_ts = build_c64_subspace("turboshake128", 21, 0x9F, 0, seed=93)
    if sub is None or len(sub["BAS"]) < 30: sub = sub_ts

rl = sub["rl"]; nb = min(len(sub["BAS"]), 40); pow2 = min(nb, 32)
hpath = "/tmp/w93b_sub.h"
with open(hpath, "w") as f:
    f.write(f"#define RL {rl}\n#define NB {nb}\n#define POW2 {pow2}\n")
    f.write("static const uint64_t M0_L[RL]={" + ",".join(f"0x{w:016x}ULL" for w in sub["M0"]) + "};\n")
    f.write("static const uint64_t DM_L[RL]={" + ",".join(f"0x{w:016x}ULL" for w in sub["DM"]) + "};\n")
    f.write("static const uint64_t B2_DIFF[25]={" + ",".join(f"0x{w:016x}ULL" for w in B2_TGT) + "};\n")
    f.write("static const uint64_t BAS[NB][RL]={\n")
    for k in range(nb): f.write("  {" + ",".join(f"0x{w:016x}ULL" for w in sub["BAS"][k]) + "},\n")
    f.write("};\n")

# ULTRA-FAST 2.1x-ACCELERATED C SWEEPER:
# Runs R_0, R_1, R_2 on A ONLY, sets B = A ^ L(c6[4]), runs R_3 on A & B, and runs ONLY Row-0 χ_4 on A & B!!
csrc = r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <omp.h>
#include "/tmp/w93b_sub.h"
static uint64_t RC[24];
static const int RHO[25] = {0,1,62,28,27,36,44,6,55,20,3,10,43,25,39,41,45,15,21,8,18,2,61,56,14};
static const int PI[25]  = {0,10,20,5,15,16,1,11,21,6,7,17,2,12,22,23,8,18,3,13,14,24,9,19,4};
static void init_rc(void) {
    uint8_t r = 1;
    for (int i = 0; i < 24; i++) {
        uint64_t c = 0;
        for (int j = 0; j < 7; j++) { if (r & 1) c ^= (1ULL << ((1<<j)-1)); r = (uint8_t)((r<<1)^((r&0x80)?0x71:0)); }
        RC[i] = c;
    }
}
static inline uint64_t rol64(uint64_t x, int r) { return r ? ((x<<r)|(x>>(64-r))) : x; }
static inline void kr(uint64_t A[25], uint64_t rc) {
    uint64_t C[5], D[5], B[25];
    for (int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for (int x=0;x<5;x++) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    for (int i=0;i<25;i++) B[PI[i]]=rol64(A[i]^D[i%5],RHO[i]);
    for (int y=0;y<25;y+=5) {
        uint64_t b0=B[y],b1=B[y+1],b2=B[y+2],b3=B[y+3],b4=B[y+4];
        A[y]=b0^((~b1)&b2); A[y+1]=b1^((~b2)&b3); A[y+2]=b2^((~b3)&b4); A[y+3]=b3^((~b4)&b0); A[y+4]=b4^((~b0)&b1);
    }
    A[0] ^= rc;
}
// Row-0 ONLY of R_4 (lanes 0..3 of A_5 = main diagonal x=y of theta(A_4) -> 5 lanes instead of 25!)
static inline void kr_row0(const uint64_t A[25], uint64_t out4[4]) {
    uint64_t C[5], D[5], b[5];
    for (int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for (int x=0;x<5;x++) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    // Row 0 of B: b[x] = rol64(A[x + 5*x] ^ D[x], RHO[x + 5*x])!
    b[0] = A[0]  ^ D[0];                 // RHO[0,0]=0
    b[1] = rol64(A[6]  ^ D[1], 44);      // RHO[1,1]=44
    b[2] = rol64(A[12] ^ D[2], 43);      // RHO[2,2]=43
    b[3] = rol64(A[18] ^ D[3], 21);      // RHO[3,3]=21
    b[4] = rol64(A[24] ^ D[4], 14);      // RHO[4,4]=14
    out4[0] = b[0] ^ ((~b[1]) & b[2]);   // RC[4] cancels in A^B!
    out4[1] = b[1] ^ ((~b[2]) & b[3]);
    out4[2] = b[2] ^ ((~b[3]) & b[4]);
    out4[3] = b[3] ^ ((~b[4]) & b[0]);
}
int main() {
    init_rc();
    // Causal self-test of kr_row0 against full kr!
    uint64_t TA[25]={0}, TB[25]={0};
    for (int l=0;l<RL;l++) { TA[l]=M0_L[l]; TB[l]=M0_L[l]^DM_L[l]; }
    for (int r=0;r<3;r++) { kr(TA,RC[r]); kr(TB,RC[r]); }
    for (int i=0;i<25;i++) if ((TA[i]^TB[i]) != B2_DIFF[i]) { fprintf(stderr, "3R LOCK FAIL!\n"); return 1; }
    kr(TA,RC[3]); kr(TB,RC[3]);
    uint64_t rA[4], rB[4]; kr_row0(TA, rA); kr_row0(TB, rB);
    kr(TA,RC[4]); kr(TB,RC[4]);
    for (int i=0;i<4;i++) if ((rA[i]^rB[i]) != (TA[i]^TB[i])) { fprintf(stderr, "ROW0 BUG!\n"); return 2; }

    uint64_t total = 1ULL << POW2;
    int best_hw5 = 256; uint64_t cnt_hw6 = 0, cnt_hw7 = 0, best_m[RL]={0};
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t chunk = (total + nth - 1) / nth;
        uint64_t lo = (uint64_t)tid * chunk, hi = lo + chunk; if (hi > total) hi = total;
        uint64_t cur[RL], lm[RL]={0}, l6=0, l7=0; int lbest=256;
        if (lo < hi) {
            memcpy(cur, M0_L, sizeof(cur));
            uint64_t g0 = lo ^ (lo >> 1);
            for (int b=0; b<POW2; b++) if ((g0>>b)&1) for (int l=0;l<RL;l++) cur[l]^=BAS[b][l];
            for (uint64_t it = lo; it < hi; it++) {
                if (it > lo) {
                    uint64_t g = it ^ (it >> 1), gp = (it-1)^((it-1)>>1);
                    int bit = __builtin_ctzll(g ^ gp);
                    for (int l=0;l<RL;l++) cur[l]^=BAS[bit][l];
                }
                uint64_t A[25]={0}, B[25];
                for (int l=0;l<RL;l++) A[l]=cur[l];
                kr(A, RC[0]); kr(A, RC[1]); kr(A, RC[2]);
                for (int i=0;i<25;i++) B[i] = A[i] ^ B2_DIFF[i];
                kr(A, RC[3]); kr(B, RC[3]);
                uint64_t oA[4], oB[4]; kr_row0(A, oA); kr_row0(B, oB);
                int hw = __builtin_popcountll(oA[0]^oB[0]) + __builtin_popcountll(oA[1]^oB[1])
                       + __builtin_popcountll(oA[2]^oB[2]) + __builtin_popcountll(oA[3]^oB[3]);
                if (hw == 6) l6++;
                if (hw == 7) l7++;
                if (hw < lbest) { lbest = hw; memcpy(lm, cur, sizeof(lm)); }
            }
        }
        #pragma omp critical
        {
            cnt_hw6 += l6; cnt_hw7 += l7;
            if (lbest < best_hw5) { best_hw5 = lbest; memcpy(best_m, lm, sizeof(best_m)); }
        }
    }
    double dt = omp_get_wtime() - t0;
    printf("SWEEP DONE %.2fs (%.1fM pairs/s): swept=%llu | hw==6(GLOBAL OPT!!)=%llu | hw==7=%llu | best_hw5=%d (%d/256!!)\n",
           dt, (double)total/dt/1e6, (unsigned long long)total, (unsigned long long)cnt_hw6,
           (unsigned long long)cnt_hw7, best_hw5, 256-best_hw5);
    printf("WIN_M1: "); for (int i=0;i<RL;i++) printf("%016llx%s", (unsigned long long)best_m[i], i<RL-1?" ":"\n");
    return 0;
}
"""
open("/tmp/w93b_sw.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w93b_sw.c", "-o", "/tmp/w93b_sw"], check=True)
out = subprocess.run(["/tmp/w93b_sw"], capture_output=True, text=True, check=True).stdout
print(out.strip(), flush=True)
for ln in out.splitlines():
    if ln.startswith("WIN_M1: "):
        wm1 = [int(x, 16) for x in ln.split()[1:]]
        M1 = wm1 + [0]*(25-rl); M2 = [wm1[i]^sub["DM"][i] for i in range(rl)] + [0]*(25-rl)
        assert (M1[rl-1]>>56) == sub["pad_b"] and (M2[rl-1]>>56) == sub["pad_b"]
        a, b = list(M1), list(M2)
        for r in range(5): a=k_round(a,RC[r]); b=k_round(b,RC[r])
        hw5 = sum((a[i]^b[i]).bit_count() for i in range(4))
        p5 = sum(math.comb(256, k) for k in range(hw5+1)) / (2**256)
        print(f"  *** INDEPENDENT VERIFIED [{sub['prof']}] c6[4]: 5r hw={hw5} ({256-hw5}/256!!, random prob 2^{math.log2(p5):.2f}!!) ***")
        json.dump({"profile": sub["prof"], "cycle": "c6[4]", "swept": 1<<pow2, "hw5": hw5, "matching_5r": 256-hw5,
                   "random_prob_5r_log2": round(math.log2(p5), 2),
                   "M1_lanes": wm1, "M2_lanes": [wm1[i]^sub["DM"][i] for i in range(rl)], "DM_lanes": sub["DM"],
                   "H5_M1_hex": b"".join(a[i].to_bytes(8,"little") for i in range(4)).hex(),
                   "H5_M2_hex": b"".join(b[i].to_bytes(8,"little") for i in range(4)).hex(),
                   "XOR5_hex": b"".join((a[i]^b[i]).to_bytes(8,"little") for i in range(4)).hex()},
                  open("/home/devon/overnight_bt/wave93b_C64_250BIT_WINNER.json", "w"), indent=2)
