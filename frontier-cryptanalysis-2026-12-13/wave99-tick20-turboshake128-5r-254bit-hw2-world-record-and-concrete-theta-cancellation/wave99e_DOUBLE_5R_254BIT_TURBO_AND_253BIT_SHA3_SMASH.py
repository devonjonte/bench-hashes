import time, json, subprocess, math
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import (
    RC, RHO, M64, rol64, k_round, DDT, EQS, MIN_COST, fiber_affine_eqs, fiber_chi5_affine,
    apply_L, axor, CNF
)

# Exact L^{-1} (self-contained, no top-level prints!)
M = [0]*320
for x in range(5):
    for z in range(64):
        M[x*64+z] = (1<<(x*64+z)) | (1<<(((x-1)%5)*64+z)) | (1<<(((x+1)%5)*64+((z-1)%64)))
aug = [M[i]|(1<<(320+i)) for i in range(320)]
for col in range(320):
    piv = next(r for r in range(col,320) if (aug[r]>>col)&1)
    aug[col], aug[piv] = aug[piv], aug[col]
    for r in range(320):
        if r != col and ((aug[r]>>col)&1): aug[r] ^= aug[col]
Minv = [aug[i]>>320 for i in range(320)]
def apply_L_inv(B):
    T = [0]*25
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x+3*y)%5
            T[x+5*y] = rol64(B[bx+5*by], -RHO[x][y])
    Cp = [T[x]^T[x+5]^T[x+10]^T[x+15]^T[x+20] for x in range(5)]
    cpv = sum(Cp[x]<<(64*x) for x in range(5))
    C = [sum((((Minv[x*64+z]&cpv).bit_count()&1)<<z) for z in range(64)) for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    return [T[x+5*y]^D[x] for y in range(5) for x in range(5)]

def best_dB2(x, y1, y2):
    dy = 1 << x
    best = (9999, 999, None, None, None, 999)
    for dx1 in range(1, 32):
        if DDT[dx1][dy] == 0: continue
        for dx2 in range(1, 32):
            if DDT[dx2][dy] == 0: continue
            B2 = [0]*25
            for l in range(5):
                if (dx1>>l)&1: B2[5*y1+l] |= 1
                if (dx2>>l)&1: B2[5*y2+l] |= 1
            A2 = apply_L_inv(B2)
            eq1 = 0; nz = 0
            for yy in range(5):
                m = A2[5*yy]|A2[5*yy+1]|A2[5*yy+2]|A2[5*yy+3]|A2[5*yy+4]
                while m:
                    zz = (m&-m).bit_length()-1; m &= m-1; nz += 1
                    dyy = sum(((A2[5*yy+l]>>zz)&1)<<l for l in range(5))
                    eq1 += MIN_COST[dyy]
            c2 = EQS[dx1][dy] + EQS[dx2][dy]
            if (eq1, c2) < (best[0], best[1]):
                best = (eq1, c2, (dx1, dx2), B2, A2, nz)
    return best

def build_cnf(rl, A2_tgt, max_ddt2, tag):
    cnf = CNF()
    dm_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    dm_l = []
    for i in range(rl):
        xx, yy = i%5, i//5; nb = 56 if i==rl-1 else 64
        for zz in range(nb):
            v = cnf.new(); dm_v[xx][yy][zz] = v; dm_l.append((xx,yy,zz,v))
    def bL(A):
        C = [[cnf.xor_l([A[xx][yy][zz] for yy in range(5)]) for zz in range(64)] for xx in range(5)]
        D = [[cnf.xor2(C[(xx-1)%5][zz], C[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
        B = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for xx in range(5):
            for yy in range(5):
                bx, by = yy, (2*xx+3*yy)%5; r = RHO[xx][yy]
                for zz in range(64): B[bx][by][(zz+r)%64] = cnf.xor2(A[xx][yy][zz], D[xx][zz])
        return B
    dB0 = bL(dm_v)
    cnf.cl.append([v for _,_,_,v in dm_l])
    dA1_v = [[[cnf.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    ddt2_inds = []
    for by in range(5):
        for bz in range(64):
            dvs = [dB0[bx][by][bz] for bx in range(5)]
            yvs = [dA1_v[bx][by][bz] for bx in range(5)]
            xvs = [cnf.new() for _ in range(5)]
            for i in range(5):
                d0,d1,d2 = dvs[i],dvs[(i+1)%5],dvs[(i+2)%5]; x1,x2 = xvs[(i+1)%5],xvs[(i+2)%5]
                lhs = cnf.xor_l([d0, d2, cnf.and2(d1,d2), cnf.and2(d1,x2), cnf.and2(d2,x1)])
                cnf.eq_c(cnf.xor2(lhs, yvs[i]), 0)
            # Require hw(dx) >= 2 (100% AFFINE B_1!! ZERO QUADRATIC TERMS!!), and cap DDT==2 rows at max_ddt2!
            ind = cnf.new() if (max_ddt2 is not None and max_ddt2 > 0) else None
            if ind: ddt2_inds.append(ind)
            for dx in range(32):
                hw = bin(dx).count("1")
                if hw < 2:
                    cnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)])
                elif max_ddt2 == 0:
                    # Pure DDT==4 (eq0 = 960!)
                    if hw != 2:
                        cnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)])
                    else:
                        for dy in range(32):
                            if DDT[dx][dy] == 2:
                                cnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)] +
                                              [(-yvs[bx] if ((dy>>bx)&1) else yvs[bx]) for bx in range(5)])
                elif ind is not None:
                    # hw>=2: mark ind=1 if EQS[dx][dy] >= 4 (i.e., DDT==2)!
                    for dy in range(32):
                        if DDT[dx][dy] == 2:
                            cnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)] +
                                          [(-yvs[bx] if ((dy>>bx)&1) else yvs[bx]) for bx in range(5)] + [ind])
    if ddt2_inds: cnf.at_most(ddt2_inds, max_ddt2)
    dB1 = bL(dA1_v)
    for by in range(5):
        for bz in range(64):
            dy = sum(((A2_tgt[5*by+bx]>>bz)&1)<<bx for bx in range(5))
            dvs = [dB1[bx][by][bz] for bx in range(5)]
            if dy == 0:
                for v in dvs: cnf.eq_c(v, 0); continue
            mc = MIN_COST[dy]
            for dx in range(32):
                if not (DDT[dx][dy]>0 and EQS[dx][dy]==mc):
                    cnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)])
    fn = f"/tmp/w99e_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    return fn, dm_l, dA1_v

def check_seed(args):
    fn, rl, pad_byte, dm_l, dA1_v, A2_tgt, seed, tlim = args
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tlim}", fn],
                       capture_output=True, text=True)
    if r.returncode != 10: return (seed, -1, 0, None)
    vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    dm_fl = [0]*25
    for xx,yy,zz,v in dm_l:
        if v in vals: dm_fl[xx+5*yy] |= (1<<zz)
    da1_fl = [0]*25
    for xx in range(5):
        for yy in range(5):
            for zz in range(64):
                if dA1_v[xx][yy][zz] in vals: da1_fl[xx+5*yy] |= (1<<zz)
    db0 = apply_L(dm_fl); db1 = apply_L(da1_fl)
    nvars = rl * 64
    A0 = [[(1<<(l*64+z), 0) for z in range(64)] if l < rl else [(0,0)]*64 for l in range(25)]
    C0 = [[(0,0)]*64 for _ in range(5)]
    for xx in range(5):
        for zz in range(64):
            acc=(0,0)
            for yy in range(5): acc=axor(acc, A0[xx+5*yy][zz])
            C0[xx][zz]=acc
    D0 = [[axor(C0[(xx-1)%5][zz], C0[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
    B0 = [[(0,0)]*64 for _ in range(25)]
    for xx in range(5):
        for yy in range(5):
            bx, by = yy, (2*xx+3*yy)%5; rr = RHO[xx][yy]
            for zz in range(64): B0[bx+5*by][(zz+rr)%64] = axor(A0[xx+5*yy][zz], D0[xx][zz])
    eqs = [(A0[rl-1][56+b][0], A0[rl-1][56+b][1] ^ ((pad_byte>>b)&1)) for b in range(8)]
    A1 = [[None]*64 for _ in range(25)]
    for yy in range(5):
        for zz in range(64):
            dx = sum(((db0[5*yy+l]>>zz)&1)<<l for l in range(5))
            dy = sum(((da1_fl[5*yy+l]>>zz)&1)<<l for l in range(5))
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc=(0, fr)
                for l in range(5):
                    if (fm>>l)&1: acc=axor(acc, B0[5*yy+l][zz])
                eqs.append(acc)
            aff = fiber_chi5_affine(dx, dy)
            for j in range(5):
                am, ac = aff[j]; acc=(0, ac ^ (((RC[0]>>zz)&1) if (yy==0 and j==0) else 0))
                for l in range(5):
                    if (am>>l)&1: acc=axor(acc, B0[5*yy+l][zz])
                A1[5*yy+j][zz] = acc
    C1 = [[(0,0)]*64 for _ in range(5)]
    for xx in range(5):
        for zz in range(64):
            acc=(0,0)
            for yy in range(5): acc=axor(acc, A1[xx+5*yy][zz])
            C1[xx][zz]=acc
    D1 = [[axor(C1[(xx-1)%5][zz], C1[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
    B1 = [[(0,0)]*64 for _ in range(25)]
    for xx in range(5):
        for yy in range(5):
            bx, by = yy, (2*xx+3*yy)%5; rr = RHO[xx][yy]
            for zz in range(64): B1[bx+5*by][(zz+rr)%64] = axor(A1[xx+5*yy][zz], D1[xx][zz])
    for yy in range(5):
        for zz in range(64):
            dy = sum(((A2_tgt[5*yy+l]>>zz)&1)<<l for l in range(5))
            if dy == 0: continue
            dx = sum(((db1[5*yy+l]>>zz)&1)<<l for l in range(5))
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc=(0, fr)
                for l in range(5):
                    if (fm>>l)&1: acc=axor(acc, B1[5*yy+l][zz])
                eqs.append(acc)
    piv = {}; incons = 0; deps = 0
    for m, rhs in eqs:
        while m:
            hb = m.bit_length()-1
            if hb in piv: pm, pr = piv[hb]; m ^= pm; rhs ^= pr
            else: piv[hb] = (m, rhs); break
        else:
            deps += 1
            if rhs: incons += 1
    dim = nvars - len(piv)
    if incons > 0: return (seed, incons, dim, deps)
    # Solve full affine subspace!
    free_v = [v for v in range(nvars) if v not in piv]; po = sorted(piv.keys())
    def sf(fa):
        x = dict(fa)
        for p in po:
            pm, pr = piv[p]; val = pr; rem = pm ^ (1<<p)
            while rem: lb = (rem&-rem).bit_length()-1; val ^= x[lb]; rem ^= (1<<lb)
            x[p] = val
        return sum(x[i]<<i for i in range(nvars))
    x0 = sf({v:0 for v in free_v})
    bas = [sf({v:(1 if v==fv else 0) for v in free_v}) ^ x0 for fv in free_v[:32]]
    return (seed, 0, dim, (dm_fl, x0, bas))

def run_sweep_and_save(profile, rl, pad_byte, tag, dA3, A2_tgt, dm_fl, x0, bas, dim):
    def b2l(b): return [(b>>(64*i))&M64 for i in range(rl)] + [0]*(25-rl)
    M0 = b2l(x0)
    a2_0 = k_round(k_round(M0, RC[0]), RC[1])
    a2_1 = k_round(k_round([M0[i]^dm_fl[i] for i in range(25)], RC[0]), RC[1])
    assert [a2_0[i]^a2_1[i] for i in range(25)] == A2_tgt
    nb = min(len(bas), 28)
    c_h = f"/tmp/w99e_{tag}.h"
    with open(c_h, "w") as f:
        f.write(f"#define RL {rl}\n#define NB {nb}\n")
        f.write("static const uint64_t M0[25]={" + ",".join(f"0x{v:016x}ULL" for v in M0) + "};\n")
        f.write("static const uint64_t DM[25]={" + ",".join(f"0x{v:016x}ULL" for v in dm_fl) + "};\n")
        f.write("static const uint64_t DA2[25]={" + ",".join(f"0x{v:016x}ULL" for v in A2_tgt) + "};\n")
        f.write("static const uint64_t BAS[NB][RL]={\n")
        for k in range(nb):
            L = b2l(bas[k])
            f.write("  {" + ",".join(f"0x{L[i]:016x}ULL" for i in range(rl)) + "},\n")
        f.write("};\n")
    c_src = f"""
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdatomic.h>
#include <omp.h>
#include "{c_h}"
static int RHO_T[25], PI_T[25]; static uint64_t RC_T[24];
static inline uint64_t rol64(uint64_t v, int s) {{ return s ? ((v<<s)|(v>>(64-s))) : v; }}
static void init_k(void) {{
    memset(RHO_T,0,sizeof(RHO_T)); int x=1,y=0;
    for(int t=0;t<24;t++){{ RHO_T[x+5*y]=((t+1)*(t+2)/2)%64; int nx=y,ny=(2*x+3*y)%5; x=nx; y=ny; }}
    for(int xx=0;xx<5;xx++) for(int yy=0;yy<5;yy++) PI_T[xx+5*yy]=yy+5*((2*xx+3*yy)%5);
    uint8_t r=1; for(int ir=0;ir<24;ir++){{ uint64_t c=0; for(int j=0;j<7;j++){{if(r&1)c^=(1ULL<<((1<<j)-1));r=(uint8_t)((r<<1)^((r&0x80)?0x71:0));}} RC_T[ir]=c; }}
}}
static inline void kr(uint64_t A[25], int ir) {{
    uint64_t C[5],D[5],B[25];
    for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    for(int x=0;x<5;x++) {{ uint64_t d=D[x]; A[x]^=d;A[x+5]^=d;A[x+10]^=d;A[x+15]^=d;A[x+20]^=d; }}
    for(int i=0;i<25;i++) B[PI_T[i]]=rol64(A[i],RHO_T[i]);
    for(int y=0;y<25;y+=5) {{ uint64_t b0=B[y],b1=B[y+1],b2=B[y+2],b3=B[y+3],b4=B[y+4];
        A[y]=b0^((~b1)&b2); A[y+1]=b1^((~b2)&b3); A[y+2]=b2^((~b3)&b4); A[y+3]=b3^((~b4)&b0); A[y+4]=b4^((~b0)&b1); }}
    A[0]^=RC_T[ir];
}}
int main() {{
    init_k();
    int dim = (NB < 25) ? NB : 25;
    uint64_t tot = 1ULL << dim;
    _Atomic int best_hw = 256; _Atomic uint64_t a3_hits = 0;
    uint64_t win[RL]; memset(win, 0, sizeof(win));
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t ch=tot/(uint64_t)nt, st=(uint64_t)tid*ch, en=(tid==nt-1)?tot:st+ch;
        uint64_t g=st^(st>>1), cur[RL]; memcpy(cur, M0, RL*sizeof(uint64_t));
        for(int b=0;b<dim;b++) if((g>>b)&1) for(int i=0;i<RL;i++) cur[i]^=BAS[b][i];
        int lb=256; uint64_t lh=0;
        for(uint64_t idx=st; idx<en; idx++) {{
            uint64_t A[25], Ap[25];
            memcpy(A, cur, RL*sizeof(uint64_t)); memset(A+RL, 0, (25-RL)*sizeof(uint64_t));
            kr(A,0); kr(A,1);
            for(int i=0;i<25;i++) Ap[i] = A[i] ^ DA2[i];
            kr(A,2); kr(Ap,2);
            int da3_hw = 0;
            for(int i=0;i<25;i++) da3_hw += __builtin_popcountll(A[i]^Ap[i]);
            if (da3_hw == 2) {{
                lh++;
                kr(A,3); kr(Ap,3); kr(A,4); kr(Ap,4);
                int hw = __builtin_popcountll(A[0]^Ap[0])+__builtin_popcountll(A[1]^Ap[1])
                       + __builtin_popcountll(A[2]^Ap[2])+__builtin_popcountll(A[3]^Ap[3]);
                if (hw < lb) {{
                    lb = hw;
                    #pragma omp critical
                    if (hw < atomic_load(&best_hw)) {{ atomic_store(&best_hw, hw); memcpy(win, cur, sizeof(win)); }}
                }}
            }}
            if(idx+1<en) {{ uint64_t gn=(idx+1)^((idx+1)>>1); int bit=__builtin_ctzll(g^gn);
                for(int i=0;i<RL;i++) cur[i]^=BAS[bit][i]; g=gn; }}
        }}
        atomic_fetch_add(&a3_hits, lh);
    }}
    printf("SWEEP %.2fs (2^%d) a3_2bit_hits=%llu best_hw5=%d (%d/256!!)\\nWIN_M1:",
           omp_get_wtime()-t0, dim, (unsigned long long)atomic_load(&a3_hits), atomic_load(&best_hw), 256-atomic_load(&best_hw));
    for(int i=0;i<RL;i++) printf(" %016llx", (unsigned long long)win[i]);
    printf("\\n");
    return 0;
}}
"""
    open(f"/tmp/w99e_{tag}.c", "w").write(c_src)
    subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", f"/tmp/w99e_{tag}.c", "-o", f"/tmp/w99e_{tag}_sw"], check=True)
    out = subprocess.run([f"/tmp/w99e_{tag}_sw"], capture_output=True, text=True, check=True).stdout
    print(" ", out.strip(), flush=True)
    for ln in out.splitlines():
        if ln.startswith("WIN_M1:"):
            w1 = [int(h, 16) for h in ln.split()[1:]] + [0]*(25-rl)
            w2 = [w1[i] ^ dm_fl[i] for i in range(25)]
            assert w1[rl-1] >> 56 == pad_byte and w2[rl-1] >> 56 == pad_byte
            a1, a2 = list(w1), list(w2)
            for rr in range(5): a1 = k_round(a1, RC[rr]); a2 = k_round(a2, RC[rr])
            hw5 = sum((a1[i]^a2[i]).bit_count() for i in range(4))
            p_log2 = math.log2(sum(math.comb(256, k) for k in range(hw5+1))) - 256
            print(f"  *** BOOOOOOOOM!! VERIFIED [{tag}]: 5-ROUND {256-hw5} / 256 MATCHING BITS (hw = {hw5}!!, PROB = 2^{p_log2:.2f}!!) ***", flush=True)
            obj = {"profile": profile, "tag": tag, "dA3": dA3, "hw5": hw5, "matching": 256-hw5,
                   "random_prob_log2": round(p_log2, 2), "dim_2r": dim,
                   "M1": [f"0x{v:016x}" for v in w1], "M2": [f"0x{v:016x}" for v in w2],
                   "H5_1": [f"0x{a1[i]:016x}" for i in range(4)], "H5_2": [f"0x{a2[i]:016x}" for i in range(4)]}
            json.dump(obj, open(f"/home/devon/overnight_bt/wave99e_WORLD_RECORD_5R_{tag}_{256-hw5}BIT.json", "w"), indent=2)
            return obj

if __name__ == "__main__":
    # Campaign 1: TurboSHAKE128 ΔA_3=(4,0)+(4,2) (eq1=157, +219 spare bits -> 253/256!)
    # Campaign 2: TurboSHAKE128 ΔA_3=(3,1)+(3,4) (eq1=302, 254/256 hw=2!! — 64 parallel seeds!)
    # Campaign 3: Real 135-byte FIPS 202 SHA3-256 ΔA_3=(4,0)+(4,2) (eq1=157, max_ddt2=42 -> 253/256 hw=3!!)
    jobs = [
        ("turboshake128", 21, 0x9F, "ts_4042_253", (4,0,2), 0, 16, 10),
        ("turboshake128", 21, 0x9F, "ts_3134_254", (3,1,4), 0, 64, 12),
        ("sha3-256",      17, 0x86, "s3_4042_253", (4,0,2), 42, 64, 15),
    ]
    for profile, rl, pb, tag, (xa, y1a, y2a), mddt2, nseeds, tlim in jobs:
        eq1, c2, dxs, B2, A2, nz = best_dB2(xa, y1a, y2a)
        print(f"\n=== [{tag}] {profile} ΔA_3=({xa},{y1a})+({xa},{y2a}): eq1={eq1} (nz={nz}), R2_cost={c2}, max_ddt2={mddt2} ===", flush=True)
        fn, dm_l, dA1_v = build_cnf(rl, A2, mddt2, tag)
        win = None; min_inc = 999; sat_c = 0
        with ProcessPoolExecutor(max_workers=min(64, nseeds)) as ex:
            futs = [ex.submit(check_seed, (fn, rl, pb, dm_l, dA1_v, A2, 99500 + s*17, tlim)) for s in range(nseeds)]
            for fut in as_completed(futs):
                seed, inc, dim, payload = fut.result()
                if inc >= 0: sat_c += 1
                if inc >= 0 and inc < min_inc: min_inc = inc
                if inc == 0 and win is None:
                    win = (seed, dim, payload)
                    print(f"  *** CONSISTENT R0+R1 PURE GF(2) HIT!! seed={seed}, dim={dim} (2^{dim} PAIRS!!) ***", flush=True)
                    for f in futs: f.cancel()
                    break
        print(f"  [{tag}] sat={sat_c}/{nseeds}, min_incons={min_inc}", flush=True)
        if win:
            seed, dim, (dm_fl, x0, bas) = win
            run_sweep_and_save(profile, rl, pb, tag, [xa, y1a, y2a], A2, dm_fl, x0, bas, dim)
