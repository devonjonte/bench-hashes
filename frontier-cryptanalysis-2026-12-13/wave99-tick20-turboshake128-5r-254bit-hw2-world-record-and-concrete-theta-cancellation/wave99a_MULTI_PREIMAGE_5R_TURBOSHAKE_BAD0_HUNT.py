import time, json, subprocess, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import (
    RC, RHO, M64, rol64, DDT, EQS, MIN_COST, fiber_affine_eqs, fiber_chi5_affine,
    fiber_chi5_hw1, apply_L, axor, uxor, CNF
)
from wave85a11_64CORE_PARALLEL_5R_TURBOSHAKE_HUNTER import A0_G, B0_G
from wave81a10_FIND_FES_READY_SYM_A3 import iterative_q_elim

# Exact L^{-1} from wave85a4
M = [0]*320
for x in range(5):
    for z in range(64):
        M[x*64 + z] = (1 << (x*64 + z)) | (1 << (((x-1)%5)*64 + z)) | (1 << (((x+1)%5)*64 + ((z-1)%64)))
aug = [M[i] | (1 << (320 + i)) for i in range(320)]
for col in range(320):
    piv = next(r for r in range(col, 320) if (aug[r] >> col) & 1)
    aug[col], aug[piv] = aug[piv], aug[col]
    for r in range(320):
        if r != col and ((aug[r] >> col) & 1): aug[r] ^= aug[col]
Minv = [aug[i] >> 320 for i in range(320)]

def apply_L_inv_64(B):
    T = [0]*25
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5
            T[x + 5*y] = rol64(B[bx + 5*by], -RHO[x][y])
    Cp = [T[x]^T[x+5]^T[x+10]^T[x+15]^T[x+20] for x in range(5)]
    cp_vec = 0
    for x in range(5): cp_vec |= Cp[x] << (64*x)
    C = [0]*5
    for x in range(5):
        w = 0
        for z in range(64):
            if (Minv[x*64 + z] & cp_vec).bit_count() & 1: w |= (1 << z)
        C[x] = w
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    return [T[x + 5*y] ^ D[x] for y in range(5) for x in range(5)]

CYC0_PTS = [(2, 0, 0), (2, 4, 0), (3, 0, 34), (3, 3, 34), (4, 3, 47), (4, 4, 47)]

def get_top_preimages(top_n=16):
    row_opts = []
    for x_bit, y, z in CYC0_PTS:
        dy = 1 << x_bit
        opts = []
        for dx in range(1, 32):
            if DDT[dx][dy] > 0:
                B = [0]*25
                for l in range(5):
                    if (dx >> l) & 1: B[5*y + l] = 1 << z
                opts.append((dx, apply_L_inv_64(B)))
        row_opts.append(opts)
    # 0.05s C scan dumping all preimages with eq1 <= 400!
    csrc = [
        "#include <cstdint>", "#include <cstdio>", "#include <omp.h>",
        "static const int MC[32] = {" + ",".join(map(str, MIN_COST)) + "};",
        "static const int DX[6][9] = {" + ",".join("{" + ",".join(str(o[0]) for o in ro) + "}" for ro in row_opts) + "};",
        "static const uint64_t VEC[6][9][25] = {"
    ]
    for ro in row_opts:
        csrc.append("  {" + ",".join("{" + ",".join(f"0x{w:016x}ULL" for w in o[1]) + "}" for o in ro) + "},")
    csrc.append("};")
    csrc.append("""
int main() {
    #pragma omp parallel for schedule(dynamic, 1)
    for (int i0 = 0; i0 < 9; i0++)
    for (int i1 = 0; i1 < 9; i1++)
    for (int i2 = 0; i2 < 9; i2++) {
        uint64_t p3[25];
        for (int k = 0; k < 25; k++) p3[k] = VEC[0][i0][k] ^ VEC[1][i1][k] ^ VEC[2][i2][k];
        for (int i3 = 0; i3 < 9; i3++)
        for (int i4 = 0; i4 < 9; i4++) {
            uint64_t p5[25];
            for (int k = 0; k < 25; k++) p5[k] = p3[k] ^ VEC[3][i3][k] ^ VEC[4][i4][k];
            for (int i5 = 0; i5 < 9; i5++) {
                int eq1 = 0, nz = 0;
                for (int y = 0; y < 5; y++) {
                    uint64_t r0 = p5[5*y+0]^VEC[5][i5][5*y+0], r1 = p5[5*y+1]^VEC[5][i5][5*y+1];
                    uint64_t r2 = p5[5*y+2]^VEC[5][i5][5*y+2], r3 = p5[5*y+3]^VEC[5][i5][5*y+3];
                    uint64_t r4 = p5[5*y+4]^VEC[5][i5][5*y+4];
                    uint64_t m = r0 | r1 | r2 | r3 | r4;
                    while (m) {
                        int z = __builtin_ctzll(m); m &= m - 1; nz++;
                        int dy = ((r0>>z)&1)|(((r1>>z)&1)<<1)|(((r2>>z)&1)<<2)|(((r3>>z)&1)<<3)|(((r4>>z)&1)<<4);
                        eq1 += MC[dy];
                    }
                }
                if (eq1 <= 405) {
                    #pragma omp critical
                    printf("%d %d %d %d %d %d %d %d\\n", eq1, nz, DX[0][i0], DX[1][i1], DX[2][i2], DX[3][i3], DX[4][i4], DX[5][i5]);
                }
            }
        }
    }
    return 0;
}
""")
    open("/tmp/w99a_scan.cpp", "w").write("\n".join(csrc))
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/tmp/w99a_scan.cpp", "-o", "/tmp/w99a_scan"], check=True)
    out = subprocess.run(["/tmp/w99a_scan"], capture_output=True, text=True, check=True).stdout
    rows = []
    for ln in out.splitlines():
        vals = list(map(int, ln.split()))
        rows.append((vals[0], vals[1], vals[2:]))
    rows.sort()
    res = []
    for eq1, nz, dxs in rows[:top_n]:
        B = [0]*25
        for (x_bit, y, z), dx in zip(CYC0_PTS, dxs):
            for l in range(5):
                if (dx >> l) & 1: B[5*y + l] ^= (1 << z)
        res.append((eq1, nz, dxs, apply_L_inv_64(B)))
    return res

def build_cnf_for_dA2(dA2_flat, max_hw2, tag):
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
    is_hw2 = []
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
                if hw > 2: cnf.cl.append(cl)
                else: cnf.cl.append(cl + ([ind2] if hw == 2 else [-ind2]))
            is_hw2.append(ind2)
    cnf.at_most(is_hw2, max_hw2)
    dB1 = bL(dA1_v)
    for by in range(5):
        for bz in range(64):
            dy = sum(((dA2_flat[5*by+bx]>>bz)&1)<<bx for bx in range(5))
            dvs = [dB1[bx][by][bz] for bx in range(5)]
            if dy == 0:
                for v in dvs: cnf.eq_c(v, 0); continue
            mc = MIN_COST[dy]
            for dx in range(32):
                if not (DDT[dx][dy]>0 and EQS[dx][dy]==mc):
                    cnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)])
    fn = f"/tmp/w99a_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    return fn, dm_l, dA1_v

def worker_p(args):
    pidx, eq1, dxs, fn, dm_l, dA1_v, dA2_flat, seed = args
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", "--time=8", fn],
                         capture_output=True, text=True)
    if res.returncode != 10: return (pidx, seed, -1, 0, None)
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    dm_fl = [0]*25
    for x,y,z,v in dm_l:
        if v in vals: dm_fl[x+5*y] |= (1<<z)
    da1_fl = [0]*25
    for x in range(5):
        for y in range(5):
            for z in range(64):
                if dA1_v[x][y][z] in vals: da1_fl[x+5*y] |= (1<<z)
    db0 = apply_L(dm_fl); db1 = apply_L(da1_fl)
    nvars = 21*64
    r0_eqs = [(A0_G[20][56+b][0], A0_G[20][56+b][1]^((0x9F>>b)&1)) for b in range(8)]
    for y in range(5):
        for z in range(64):
            dx = sum(((db0[5*y+l]>>z)&1)<<l for l in range(5))
            dy = sum(((da1_fl[5*y+l]>>z)&1)<<l for l in range(5))
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc=(0,0)
                for l in range(5):
                    if (fm>>l)&1: acc=axor(acc, B0_G[5*y+l][z])
                r0_eqs.append((acc[0], acc[1]^fr))
    pivs={}
    for m, rhs in r0_eqs:
        cm,cr=m,rhs
        while cm:
            msb=cm.bit_length()-1
            if msb in pivs: pm,pr=pivs[msb]; cm^=pm; cr^=pr
            else: pivs[msb]=(cm,cr); break
        else:
            if cr: return (pidx, seed, 999, 0, None)
    free_v=[v for v in range(nvars) if v not in pivs]; po=sorted(pivs.keys())
    def sf_u(fa):
        x=dict(fa)
        for p in po:
            pm,pr=pivs[p]; val=pr; rem=pm^(1<<p)
            while rem: lb=(rem&-rem).bit_length()-1; val^=x[lb]; rem^=(1<<lb)
            x[p]=val
        return sum(x[i]<<i for i in range(nvars))
    x0_u=sf_u({v:0 for v in free_v}); bas_u=[sf_u({v:(1 if v==fv else 0) for v in free_v})^x0_u for fv in free_v]
    def to_u(f):
        m,c=f; cu=c^((m&x0_u).bit_count()&1); mu=0
        for i,bv in enumerate(bas_u):
            if (m&bv).bit_count()&1: mu|=(1<<i)
        return (mu,cu)
    quad_defs=[]; A1_u=[[None]*64 for _ in range(25)]
    for y in range(5):
        for z in range(64):
            dx=sum(((db0[5*y+l]>>z)&1)<<l for l in range(5)); dy=sum(((da1_fl[5*y+l]>>z)&1)<<l for l in range(5))
            b_u=[to_u(B0_G[5*y+l][z]) for l in range(5)]; hw=bin(dx).count("1")
            rcb = ((RC[0]>>z)&1) if (y==0) else 0
            if hw>=2:
                aff=fiber_chi5_affine(dx,dy)
                for j in range(5):
                    am,ac=aff[j]; mu,cu=0,ac
                    for l in range(5):
                        if (am>>l)&1: mu^=b_u[l][0]; cu^=b_u[l][1]
                    A1_u[5*y+j][z]=(mu,0,cu^(rcb if j==0 else 0))
            elif hw==1:
                f1=fiber_chi5_hw1(dx,dy)
                for j in range(5):
                    if f1[j][0]=="lin":
                        _,am,ac=f1[j]; mu,cu=0,ac
                        for l in range(5):
                            if (am>>l)&1: mu^=b_u[l][0]; cu^=b_u[l][1]
                        A1_u[5*y+j][z]=(mu,0,cu^(rcb if j==0 else 0))
                    else:
                        _,am,ac,ai,bi=f1[j]; mu,cu=0,ac
                        for l in range(5):
                            if (am>>l)&1: mu^=b_u[l][0]; cu^=b_u[l][1]
                        qid=len(quad_defs); quad_defs.append((b_u[ai],b_u[bi]))
                        A1_u[5*y+j][z]=(mu,1<<qid,cu^(rcb if j==0 else 0))
            else:
                for j in range(5):
                    qid=len(quad_defs); quad_defs.append(((b_u[(j+1)%5][0],b_u[(j+1)%5][1]^1),b_u[(j+2)%5]))
                    A1_u[5*y+j][z]=(b_u[j][0],1<<qid,b_u[j][1]^(rcb if j==0 else 0))
    C1_u=[[(0,0,0)]*64 for _ in range(5)]
    for x in range(5):
        for z in range(64):
            acc=(0,0,0)
            for y in range(5): acc=uxor(acc,A1_u[x+5*y][z])
            C1_u[x][z]=acc
    D1_u=[[uxor(C1_u[(x-1)%5][z],C1_u[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B1_u=[[(0,0,0)]*64 for _ in range(25)]
    for x in range(5):
        for y in range(5):
            bx,by=y,(2*x+3*y)%5; r=RHO[x][y]
            for z in range(64): B1_u[bx+5*by][(z+r)%64]=uxor(A1_u[x+5*y][z],D1_u[x][z])
    r1_eqs=[]
    for y in range(5):
        for z in range(64):
            dx=sum(((db1[5*y+l]>>z)&1)<<l for l in range(5)); dy=sum(((dA2_flat[5*y+l]>>z)&1)<<l for l in range(5))
            if dy==0: continue
            for fm,fr in fiber_affine_eqs(dx,dy):
                acc=(0,0,0)
                for l in range(5):
                    if (fm>>l)&1: acc=uxor(acc,B1_u[5*y+l][z])
                r1_eqs.append((acc[0],acc[1],acc[2]^fr))
    qp={}; pu=[]
    for mu,mq,r in r1_eqs:
        cmu,cmq,cr=mu,mq,r
        while cmq:
            msb=cmq.bit_length()-1
            if msb in qp: pmu,pmq,pr=qp[msb]; cmu^=pmu; cmq^=pmq; cr^=pr
            else: qp[msb]=(cmu,cmq,cr); break
        else:
            pu.append((cmu,cr))
    up={}; deps=0; bad=0
    for mu,cr in pu:
        cmu,r=mu,cr
        while cmu:
            msb=cmu.bit_length()-1
            if msb in up: pmu,pr=up[msb]; cmu^=pmu; r^=pr
            else: up[msb]=(cmu,r); break
        else:
            deps+=1
            if r: bad+=1
    if bad == 0:
        res_q = iterative_q_elim(len(free_v), quad_defs, r1_eqs)
        if res_q is None: return (pidx, seed, 100, deps, None)
        dw, q_rem, eq_rem = res_q
        return (pidx, seed, 0, deps, {"eq1": eq1, "dxs": dxs, "dw": dw, "nq": len(q_rem), "neq": len(eq_rem),
                                      "fes_dim": dw, "dm_fl": dm_fl, "da1_fl": da1_fl, "dA2_flat": dA2_flat})
    return (pidx, seed, bad, deps, None)

if __name__ == "__main__":
    t0 = time.time()
    pre = get_top_preimages(16)
    print(f"=== WAVE 99A: TOP {len(pre)} LOW-eq1 ΔB_3 PREIMAGES OF cyc[0] (eq1={pre[0][0]}..{pre[-1][0]}) ===")
    for i, (eq1, nz, dxs, _) in enumerate(pre[:8]):
        print(f"  P#{i:2d}: eq1={eq1}, nz_rows={nz}, dxs={dxs}")
    tasks = []
    for pidx, (eq1, nz, dxs, dA2_flat) in enumerate(pre):
        fn, dm_l, dA1_v = build_cnf_for_dA2(dA2_flat, 185, f"p{pidx}")
        for s in range(32):
            tasks.append((pidx, eq1, dxs, fn, dm_l, dA1_v, dA2_flat, 99000 + pidx*1000 + s*29))
    print(f"Built 16 CNFs in {time.time()-t0:.1f}s. Running {len(tasks)} tasks across 64 cores...", flush=True)
    sat = 0; bad_hist = {}; winners = []; near = []
    with ProcessPoolExecutor(max_workers=64) as ex:
        futs = [ex.submit(worker_p, t) for t in tasks]
        for fut in as_completed(futs):
            pidx, seed, bad, deps, info = fut.result()
            if bad >= 0:
                sat += 1; bad_hist[bad] = bad_hist.get(bad, 0) + 1
            if bad == 0 and info is not None:
                winners.append((pidx, seed, deps, info))
                print(f"\n  *** [{time.time()-t0:5.1f}s] JACKPOT!! CONSISTENT 5r TURBOSHAKE128 FULL COLLISION TRAIL!! P#{pidx} (eq1={info['eq1']}, dxs={info['dxs']}, seed={seed}): deps={deps}, dw={info['dw']}, nq={info['nq']}, neq={info['neq']}!! ***", flush=True)
                json.dump(winners, open("/home/devon/overnight_bt/wave99a_CONSISTENT_5R_WINNERS.json", "w"))
                if len(winners) >= 3:
                    for f in futs: f.cancel()
                    break
            elif bad in (1, 100):
                near.append((pidx, seed, bad, deps))
                print(f"  [{time.time()-t0:5.1f}s] P#{pidx:2d} seed={seed}: bad={bad} (deps={deps})", flush=True)
    print(f"DONE ({time.time()-t0:.1f}s): sat={sat}/{len(tasks)} | bad_hist={dict(sorted(bad_hist.items()))} | WINNERS={len(winners)}!")
    json.dump({"sat": sat, "total": len(tasks), "bad_hist": bad_hist, "winners": len(winners), "near": near},
              open("/home/devon/overnight_bt/wave99a_multi_preimage_summary.json", "w"), indent=2)
