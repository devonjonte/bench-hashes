import time, json, random, subprocess, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import (
    RC, RHO, M64, rol64, k_round, DDT, EQS, MIN_COST, fiber_affine_eqs, fiber_chi5_affine,
    fiber_chi5_hw1, apply_L, dB3_flat, dA2_flat, axor, uxor, CNF
)
from wave81a10_FIND_FES_READY_SYM_A3 import iterative_q_elim

# Build the max_hw2 CNF ONCE and share across 32 parallel Kissat workers!
def build_cnf(max_hw2=180):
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
    fn = f"/tmp/w85a11_mh2_{max_hw2}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    return fn, dm_l, dA1_v

# Precompute B0 affine map once per worker
def make_B0():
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
    return A0, B0

A0_G, B0_G = make_B0()

def worker(args):
    fn, dm_l, dA1_v, seed = args
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", "--time=10", fn],
                         capture_output=True, text=True)
    if res.returncode != 10:
        return (seed, -1, 0, None)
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
            if cr: return (seed, 999, 0, None)
    dim_u = nvars - len(pivs)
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
            if hw>=2:
                aff=fiber_chi5_affine(dx,dy)
                for j in range(5):
                    am,ac=aff[j]; mu,cu=0,ac
                    for l in range(5):
                        if (am>>l)&1: mu^=b_u[l][0]; cu^=b_u[l][1]
                    A1_u[5*y+j][z]=(mu,0,cu^(((RC[0]>>z)&1) if (y==0 and j==0) else 0))
            elif hw==1:
                f1=fiber_chi5_hw1(dx,dy)
                for j in range(5):
                    rcb=((RC[0]>>z)&1) if (y==0 and j==0) else 0
                    if f1[j][0]=="lin":
                        _,am,ac=f1[j]; mu,cu=0,ac
                        for l in range(5):
                            if (am>>l)&1: mu^=b_u[l][0]; cu^=b_u[l][1]
                        A1_u[5*y+j][z]=(mu,0,cu^rcb)
                    else:
                        _,am,ac,ai,bi=f1[j]; mu,cu=0,ac
                        for l in range(5):
                            if (am>>l)&1: mu^=b_u[l][0]; cu^=b_u[l][1]
                        qid=len(quad_defs); quad_defs.append((b_u[ai],b_u[bi]))
                        A1_u[5*y+j][z]=(mu,1<<qid,cu^rcb)
            else:
                for j in range(5):
                    rcb=((RC[0]>>z)&1) if (y==0 and j==0) else 0
                    qid=len(quad_defs); quad_defs.append(((b_u[(j+1)%5][0],b_u[(j+1)%5][1]^1),b_u[(j+2)%5]))
                    A1_u[5*y+j][z]=(b_u[j][0],1<<qid,b_u[j][1]^rcb)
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
        else: pu.append((cmu,cr))
    up={}; bad=0; deps=0
    for mu,cr in pu:
        cm,r=mu,cr
        while cm:
            msb=cm.bit_length()-1
            if msb in up: pm,pr=up[msb]; cm^=pm; r^=pr
            else: up[msb]=(cm,r); break
        else:
            deps += 1
            if r: bad += 1
    if bad == 0:
        # Full iterative_q_elim!
        res = iterative_q_elim(dim_u, quad_defs, r1_eqs)
        if res is not None:
            dw, fqs, feqs, u0_f, bas_f = res
            return (seed, 0, deps, {"dm": dm_fl, "da1": da1_fl, "dw": dw, "nq": len(fqs), "neq": len(feqs),
                                    "fes_dim": len(fqs) - (dw - len(feqs))})
        return (seed, 100, deps, None)
    return (seed, bad, deps, None)

if __name__ == "__main__":
    t0 = time.time()
    fn, dm_l, dA1_v = build_cnf(180)
    print(f"Built max_hw2=180 CNF in {time.time()-t0:.2f}s! Launching 96 parallel seeds across 48 cores...")
    t1 = time.time()
    tasks = [(fn, dm_l, dA1_v, 10000 + s * 37) for s in range(96)]
    min_bad = 999; winners = []; sat_cnt = 0
    with ProcessPoolExecutor(max_workers=48) as ex:
        futs = [ex.submit(worker, t) for t in tasks]
        for fut in as_completed(futs):
            seed, bad, deps, info = fut.result()
            if bad >= 0: sat_cnt += 1
            if bad >= 0 and bad < min_bad:
                min_bad = bad
                print(f"  [{time.time()-t1:5.1f}s] NEW BEST seed={seed}: bad={bad}, deps={deps} {'' if not info else info['fes_dim']}", flush=True)
            if bad == 0 and info is not None:
                winners.append((seed, info))
                print(f"  *** [WINNER!!] seed={seed} CONSISTENT!! dw={info['dw']}, nq={info['nq']}, neq={info['neq']}, FES_DIM={info['fes_dim']}!! ***", flush=True)
    print(f"Done in {time.time()-t1:.1f}s: sat={sat_cnt}/96, min_bad={min_bad}, CONSISTENT_WINNERS={len(winners)}!")
    if winners:
        json.dump(winners, open("/home/devon/overnight_bt/wave85a11_CONSISTENT_5R_WINNERS.json", "w"))
