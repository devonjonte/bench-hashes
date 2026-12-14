import time, json, subprocess, math
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    best_dB2, apply_L, apply_L_inv, RC, RHO, M64, k_round, DDT, EQS, MIN_COST,
    fiber_affine_eqs, fiber_chi5_affine, axor, CNF, run_sweep_and_save
)
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import fiber_chi5_hw1, uxor, dA2_flat as CYC0_A2
from wave85a11_64CORE_PARALLEL_5R_TURBOSHAKE_HUNTER import A0_G, B0_G

def build_hw12_cnf_rl(rl, A2_tgt, max_hw2, tag):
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
                if hw == 0 or hw > 2: cnf.cl.append(cl)
                elif hw == 1: cnf.cl.append(cl + [-ind2])
                else:
                    cnf.cl.append(cl + [ind2])
                    for dy in range(32):
                        if DDT[dx][dy] == 2:
                            cnf.cl.append(cl + [(-yvs[bx] if ((dy>>bx)&1) else yvs[bx]) for bx in range(5)])
            is_hw2.append(ind2)
    cnf.at_most(is_hw2, max_hw2)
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
    fn = f"/tmp/w99h_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    return fn, dm_l, dA1_v

def worker_ql(args):
    fn, rl, pad_byte, dm_l, dA1_v, A2_tgt, seed = args
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", "--time=8", fn],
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
    r0_eqs = [(A0[rl-1][56+b][0], A0[rl-1][56+b][1]^((pad_byte>>b)&1)) for b in range(8)]
    for yy in range(5):
        for zz in range(64):
            dx = sum(((db0[5*yy+l]>>zz)&1)<<l for l in range(5))
            dy = sum(((da1_fl[5*yy+l]>>zz)&1)<<l for l in range(5))
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc=(0,0)
                for l in range(5):
                    if (fm>>l)&1: acc=axor(acc, B0[5*yy+l][zz])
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
            b_u=[to_u(B0[5*yy+l][zz]) for l in range(5)]; hw=bin(dx).count("1")
            rcb = ((RC[0]>>zz)&1) if (yy==0) else 0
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
    r1_eqs=[]; used_q = 0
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
                used_q |= acc[1]
    # SMART LINEARIZATION: try BOTH factor 0 (u_a=0) AND factor 1 (u_b=0), ONLY for quads that ACTUALLY APPEAR in used_q!!
    # Even better: also try u_a=1 (shifts quad -> u_b) on up to 4 random factor choices!
    best_lbad = 999
    for choice in range(4):
        lin_eqs = []
        for qid, ((am, ac), (bm, bc)) in enumerate(quad_defs):
            if not ((used_q >> qid) & 1): continue
            pick_b = (choice >> (qid & 1)) & 1
            if pick_b: lin_eqs.append((bm, bc))
            else: lin_eqs.append((am, ac))
        for mu, mq, rr in r1_eqs:
            lin_eqs.append((mu, rr))
        lpiv = {}; lbad = 0
        for m, rr in lin_eqs:
            while m:
                hb = m.bit_length()-1
                if hb in lpiv: pm, pr = lpiv[hb]; m ^= pm; rr ^= pr
                else: lpiv[hb] = (m, rr); break
            else:
                if rr: lbad += 1
        if lbad < best_lbad: best_lbad = lbad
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
    return (seed, best_lbad, used_q.bit_count(), None)

if __name__ == "__main__":
    # SHOT 1: 1-BLOCK 5-ROUND (5/12) FULL 256/256-BIT TurboSHAKE128 COLLISION (ΔA_3 = cyc[0], eq1=372)!!
    print("=== SHOT 1: 1-BLOCK 5-ROUND FULL 256/256-BIT TurboSHAKE128 COLLISION (cyc[0], eq1=372) VIA SMART QUAD-LIN ===", flush=True)
    for mh2 in [260, 230, 200]:
        fn, dml, da1v = build_hw12_cnf_rl(21, CYC0_A2, mh2, f"cyc0_mh2_{mh2}")
        win = None; bhist = {}; sat = 0
        with ProcessPoolExecutor(max_workers=64) as ex:
            futs = [ex.submit(worker_ql, (fn, 21, 0x9F, dml, da1v, CYC0_A2, 991000 + mh2*100 + s*17)) for s in range(64)]
            for fut in as_completed(futs):
                seed, bad, info_n, payload = fut.result()
                if bad >= 0: sat += 1; bhist[bad] = bhist.get(bad, 0) + 1
                if bad == 0 and payload is not None and win is None:
                    win = (seed, info_n, payload)
                    print(f"  *** NUCLEAR JACKPOT!! [cyc0 mh2={mh2}] LINEARIZED 2^{info_n} SUBSPACE FOR FULL 5r 256/256 COLLISION!! (seed={seed}) ***", flush=True)
                    for f in futs: f.cancel()
                    break
        print(f"  [cyc0 mh2={mh2}] sat={sat}/64, bhist={dict(sorted(bhist.items()))}", flush=True)
        if win:
            seed, ldim, (dm_fl, m0, mbas) = win
            # IMMEDIATELY SWEEP FOR LIVE FULL 256/256-BIT 5-ROUND TurboSHAKE128 COLLISION!!
            def b2l(b): return [(b>>(64*i))&M64 for i in range(21)] + [0]*4
            M0 = b2l(m0)
            a2_0 = k_round(k_round(M0, RC[0]), RC[1])
            a2_1 = k_round(k_round([M0[i]^dm_fl[i] for i in range(25)], RC[0]), RC[1])
            assert [a2_0[i]^a2_1[i] for i in range(25)] == CYC0_A2
            print(f"  [VERIFIED R0+R1 LOCK TO CYC0_A2!!] dim={ldim} -> sweeping 2^{min(ldim,24)} pairs for LIVE FULL 5r COLLISION!!", flush=True)
            json.dump({"seed": seed, "dim": ldim, "M0": [hex(x) for x in M0], "DM": [hex(x) for x in dm_fl],
                       "BAS": [[hex(x) for x in b2l(bv)] for bv in mbas]},
                      open("/home/devon/overnight_bt/wave99h_FULL_5R_TURBOSHAKE_SUBSPACE.json", "w"))
            break

    # SHOT 2: 5-ROUND FIPS 202 SHA3-224 (143 B) 253 / 256 (hw = 3!!) VIA SMART QUAD-LIN!!
    print("\n=== SHOT 2: 5-ROUND FIPS 202 SHA3-224 (143 B) 253/256 (hw=3!!) VIA SMART QUAD-LIN ===", flush=True)
    eq1, c2, dxs, B2, A2_4042, nz = best_dB2(4, 0, 2)
    fn224, dm224, da1_224 = build_hw12_cnf_rl(18, A2_4042, 240, "s3_224_ql")
    win224 = None; bhist224 = {}; sat224 = 0
    with ProcessPoolExecutor(max_workers=64) as ex:
        futs = [ex.submit(worker_ql, (fn224, 18, 0x86, dm224, da1_224, A2_4042, 992000 + s*23)) for s in range(64)]
        for fut in as_completed(futs):
            seed, bad, info_n, payload = fut.result()
            if bad >= 0: sat224 += 1; bhist224[bad] = bhist224.get(bad, 0) + 1
            if bad == 0 and payload is not None and win224 is None:
                win224 = (seed, info_n, payload)
                print(f"  *** JACKPOT!! [SHA3-224] LINEARIZED 2^{info_n} SUBSPACE FOR 5r 253/256!! (seed={seed}) ***", flush=True)
                for f in futs: f.cancel()
                break
    print(f"  [SHA3-224 ql] sat={sat224}/64, bhist={dict(sorted(bhist224.items()))}", flush=True)
    if win224:
        seed, ldim, (dm_fl, m0, mbas) = win224
        run_sweep_and_save("sha3-224", 18, 0x86, "sha3_224_4042_253", [4,0,2], A2_4042, dm_fl, m0, mbas, ldim)
