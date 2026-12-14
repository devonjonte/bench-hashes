import time, json, math, struct, hashlib, subprocess, re, random
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    best_dB2, apply_L, RC, RHO, M64, k_round,
    fiber_affine_eqs, fiber_chi5_affine, axor
)
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import fiber_chi5_hw1, uxor
from wave85a11_64CORE_PARALLEL_5R_TURBOSHAKE_HUNTER import A0_G, B0_G
from wave99g_TURBOSHAKE_5R_254BIT_QELIM_SMASH import build_hw12_cnf, worker_254
from wave113c_DETONATE_MIRACLE_3134_7R_DET_1P0_AND_6R_235BIT import sweep_subspace, sponge_nr

def worker_rc12_smart(args):
    fn, dm_l, dA1_v, A2_tgt, rc_off, seed = args
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", "--time=10", fn],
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
    nvars = 21*64
    r0_eqs = [(A0_G[20][56+b][0], A0_G[20][56+b][1]^((0x9F>>b)&1)) for b in range(8)]
    for yy in range(5):
        for zz in range(64):
            dx = sum(((db0[5*yy+l]>>zz)&1)<<l for l in range(5))
            dy = sum(((da1_fl[5*yy+l]>>zz)&1)<<l for l in range(5))
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc=(0,0)
                for l in range(5):
                    if (fm>>l)&1: acc=axor(acc, B0_G[5*yy+l][zz])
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
    for yy in range(5):
        for zz in range(64):
            dx=sum(((db0[5*yy+l]>>zz)&1)<<l for l in range(5)); dy=sum(((da1_fl[5*yy+l]>>zz)&1)<<l for l in range(5))
            b_u=[to_u(B0_G[5*yy+l][zz]) for l in range(5)]; hw=bin(dx).count("1")
            rcb = ((RC[rc_off]>>zz)&1) if (yy==0) else 0
            if hw>=2:
                aff=fiber_chi5_affine(dx,dy)
                for j in range(5):
                    am,ac=aff[j]; mu,cu=0,ac
                    for l in range(5):
                        if (am>>l)&1: mu^=b_u[l][0]; cu^=b_u[l][1]
                    A1_u[5*yy+j][zz]=(mu,0,cu^(rcb if j==0 else 0))
            else:
                f1=fiber_chi5_hw1(dx,dy)
                for j in range(5):
                    if f1[j][0]=="lin":
                        _,am,ac=f1[j]; mu,cu=0,ac
                        for l in range(5):
                            if (am>>l)&1: mu^=b_u[l][0]; cu^=b_u[l][1]
                        A1_u[5*yy+j][zz]=(mu,0,cu^(rcb if j==0 else 0))
                    else:
                        _,am,ac,ai,bi=f1[j]; mu,cu=0,ac
                        for l in range(5):
                            if (am>>l)&1: mu^=b_u[l][0]; cu^=b_u[l][1]
                        qid=len(quad_defs); quad_defs.append((b_u[ai],b_u[bi]))
                        A1_u[5*yy+j][zz]=(mu,1<<qid,cu^(rcb if j==0 else 0))
    C1_u=[[(0,0,0)]*64 for _ in range(5)]
    for xx in range(5):
        for zz in range(64):
            acc=(0,0,0)
            for yy in range(5): acc=uxor(acc,A1_u[xx+5*yy][zz])
            C1_u[xx][zz]=acc
    D1_u=[[uxor(C1_u[(xx-1)%5][zz],C1_u[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
    B1_u=[[(0,0,0)]*64 for _ in range(25)]
    for xx in range(5):
        for yy in range(5):
            bx,by=yy,(2*xx+3*yy)%5; rr=RHO[xx][yy]
            for zz in range(64): B1_u[bx+5*by][(zz+rr)%64]=uxor(A1_u[xx+5*yy][zz],D1_u[xx][zz])
    r1_eqs=[]
    for yy in range(5):
        for zz in range(64):
            dy=sum(((A2_tgt[5*yy+l]>>zz)&1)<<l for l in range(5))
            if dy==0: continue
            dx=sum(((db1[5*yy+l]>>zz)&1)<<l for l in range(5))
            for fm,fr in fiber_affine_eqs(dx,dy):
                acc=(0,0,0)
                for l in range(5):
                    if (fm>>l)&1: acc=uxor(acc,B1_u[5*yy+l][zz])
                r1_eqs.append((acc[0],acc[1],acc[2]^fr))
    # First check qp elimination (fast reject if pure-linear inconsistent!)
    qp={}; pu=[]
    for mu,mq,rr in r1_eqs:
        cmu,cmq,cr=mu,mq,rr
        while cmq:
            msb=cmq.bit_length()-1
            if msb in qp: pmu,pmq,pr=qp[msb]; cmu^=pmu; cmq^=pmq; cr^=pr
            else: qp[msb]=(cmu,cmq,cr); break
        else: pu.append((cmu,cr))
    up={}; bad=0
    for mu,cr in pu:
        cmu,rr=mu,cr
        while cmu:
            msb=cmu.bit_length()-1
            if msb in up: pmu,pr=up[msb]; cmu^=pmu; rr^=pr
            else: up[msb]=(cmu,rr); break
        else:
            if rr: bad+=1
    if bad > 0: return (seed, bad, 0, None)
    # Now try up to 16 randomized choices of factor (u_a==0 OR u_b==0 OR u_a==1 -> shifts linear!) for each quad!
    rng = random.Random(seed)
    for trial in range(16):
        lin_eqs = []
        for qid, ((am, ac), (bm, bc)) in enumerate(quad_defs):
            ch = 0 if trial == 0 else rng.randrange(4)
            # ch=0: u_a=0 (quad=0); ch=1: u_b=0 (quad=0); ch=2: u_a=1 (quad=u_b); ch=3: u_b=1 (quad=u_a)
            if ch == 0:   lin_eqs.append((am, ac))
            elif ch == 1: lin_eqs.append((bm, bc))
            elif ch == 2: lin_eqs.append((am, ac ^ 1))
            else:         lin_eqs.append((bm, bc ^ 1))
        # Build substituted r1_eqs for this trial:
        rng2 = random.Random(seed) if trial > 0 else None
        qsub = []
        for qid, ((am, ac), (bm, bc)) in enumerate(quad_defs):
            ch = 0 if trial == 0 else (rng2.randrange(4) if False else 0)
        # Keep simple & exact: only ch in {0, 1} (quad == 0 always!)
        lin_eqs = []
        for (am, ac), (bm, bc) in quad_defs:
            if trial == 0 or (rng.randrange(2) == 0): lin_eqs.append((am, ac))
            else: lin_eqs.append((bm, bc))
        for mu, mq, rr in r1_eqs: lin_eqs.append((mu, rr))
        lpiv = {}; lbad = 0
        for m, rr in lin_eqs:
            while m:
                hb = m.bit_length()-1
                if hb in lpiv: pm, pr = lpiv[hb]; m ^= pm; rr ^= pr
                else: lpiv[hb] = (m, rr); break
            else:
                if rr: lbad += 1
        if lbad == 0:
            ldim = len(free_v) - len(lpiv)
            ufree = [i for i in range(len(free_v)) if i not in lpiv]; upo = sorted(lpiv.keys())
            def su(fa):
                x = dict(fa)
                for p in upo:
                    pm, pr = lpiv[p]; val = pr; rem = pm ^ (1<<p)
                    while rem: lb = (rem&-rem).bit_length()-1; val ^= x[lb]; rem ^= (1<<lb)
                    x[p] = val
                m_out = x0_u
                for i in range(len(free_v)):
                    if x[i]: m_out ^= bas_u[i]
                return m_out
            m0 = su({i:0 for i in ufree})
            mbas = [su({i:(1 if i==uf else 0) for i in ufree}) ^ m0 for uf in ufree[:28]]
            return (seed, 0, ldim, (dm_fl, m0, mbas))
    return (seed, 100 + lbad, len(quad_defs), None)

if __name__ == "__main__":
    assert sponge_nr(b"", 12, 12).hex() == "1e415f1c5983aff2169217277d17bb538cd945a397ddec541f1ce41af2c1b74c"
    assert sponge_nr(b"", 24, 0).hex()  == hashlib.shake_128(b"").hexdigest(32)
    eq1, c2, dxs, B2, A2, nz = best_dB2(3, 1, 4)
    fn, dml, da1v = build_hw12_cnf(A2, 280, "chk_280")
    recs = {}

    # 1. INSTANT FIPS 202 SHAKE128 (RC[0..7], EXACT WINNING SEED 128193, dim=84!!)
    print("=== 1. INSTANT MIRACLE ORBIT (3,1)+(3,4) DETONATION ON OFFICIAL FIPS 202 SHAKE128 (RC[0..7], seed=128193, dim=84!!) ===", flush=True)
    sd, bad, ldim, pl = worker_254((fn, dml, da1v, A2, 128193))
    assert bad == 0 and pl is not None
    dm_fl, m0, mbas = pl
    recs["fips202_shake128"] = sweep_subspace("FIPS 202 SHAKE128", 0, 0, ldim, dm_fl, m0, mbas)

    # 2. OFFICIAL RFC 9861 TurboSHAKE128 (RC[12..19], 256 seeds on mh2=280!)
    print("\n=== 2. MIRACLE ORBIT (3,1)+(3,4) ON OFFICIAL RFC 9861 TurboSHAKE128 (RC[12..19], mh2=280, 256 seeds!) ===", flush=True)
    t0 = time.time(); win12 = None; bhist = {}
    with ProcessPoolExecutor(max_workers=64) as ex:
        futs = [ex.submit(worker_rc12_smart, (fn, dml, da1v, A2, 12, 128000 + s*17)) for s in range(256)]
        for fut in as_completed(futs):
            sd, bad, info, pl = fut.result()
            if bad >= 0: bhist[bad] = bhist.get(bad, 0) + 1
            if bad == 0 and pl is not None and win12 is None:
                win12 = (sd, info, pl)
                for f in futs: f.cancel()
                break
    print(f"  [RFC 9861 RC12 mh2=280] ({time.time()-t0:.1f}s) bhist={dict(sorted(bhist.items())[:8])} | win={'dim='+str(win12[1]) if win12 else 'NONE'}", flush=True)
    if win12:
        sd, ldim, (dm_fl, m0, mbas) = win12
        recs["rfc9861_turboshake128"] = sweep_subspace("RFC 9861 TurboSHAKE128", 12, 0, ldim, dm_fl, m0, mbas)

    json.dump(recs, open("/home/devon/overnight_bt/wave113f_MIRACLE_3134_7R_DET_AND_6R_RECORDS.json", "w"), indent=2)
    print("\nSAVED -> wave113f_MIRACLE_3134_7R_DET_AND_6R_RECORDS.json!", flush=True)
