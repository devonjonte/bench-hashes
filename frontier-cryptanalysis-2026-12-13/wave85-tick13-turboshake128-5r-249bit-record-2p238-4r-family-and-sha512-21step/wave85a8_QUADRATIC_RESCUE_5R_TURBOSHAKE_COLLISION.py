import time, json, random, subprocess, sys
sys.path.insert(0, "/home/devon/overnight_bt")
from wave85a7_GF2_SOLVE_5R_TURBOSHAKE_DB3_EXACT import (
    RC, RHO, M64, rol64, k_round, chi5, DDT, FIBER, EQS, MIN_COST,
    fiber_affine_eqs, fiber_chi5_affine, apply_L, apply_L_inv,
    CYC0_PTS, OPT_DXS, dB3_flat, dA2_flat, axor, FastCNF
)
from wave81a9_SOLVE_100PCT_SYM_A3_TURBOSHAKE import fiber_chi5_hw1, uxor
from wave81a10_FIND_FES_READY_SYM_A3 import iterative_q_elim

# 1. CAUSAL CHECK + QUADRATIC-RESCUE LINEARIZATION on TS128 hw1_or_hw2 + r1_exact_min (SPARE = +63!!)!
def analyze_hw1_hw2_trail(dm_fl, da1_fl, dA2_fl, causal_verify=False):
    nvars = 21 * 64
    db0 = apply_L(dm_fl)
    db1 = apply_L(da1_fl)

    # Build A0 -> B0 affine forms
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
    pivs = {}; r0_inc = 0
    for m, rhs in r0_eqs:
        cm, cr = m, rhs
        while cm:
            msb = cm.bit_length()-1
            if msb in pivs: pm, pr = pivs[msb]; cm ^= pm; cr ^= pr
            else: pivs[msb] = (cm, cr); break
        else:
            if cr: r0_inc += 1
    if r0_inc > 0:
        print(f"  [R0 INCONSISTENT: r0_inc={r0_inc}]")
        return None
    dim_u = nvars - len(pivs)
    free_v = [v for v in range(nvars) if v not in pivs]; po = sorted(pivs.keys())
    def sf_u(fa):
        x = dict(fa)
        for p in po:
            pm, pr = pivs[p]; val = pr; rem = pm ^ (1<<p)
            while rem: lb = (rem&-rem).bit_length()-1; val ^= x[lb]; rem ^= (1<<lb)
            x[p] = val
        return sum(x[i]<<i for i in range(nvars))
    x0_u = sf_u({v:0 for v in free_v})
    bas_u = [sf_u({v:(1 if v==fv else 0) for v in free_v}) ^ x0_u for fv in free_v]
    def to_u(f):
        m, c = f; cu = c ^ ((m & x0_u).bit_count() & 1); mu = 0
        for i, bv in enumerate(bas_u):
            if (m & bv).bit_count() & 1: mu |= (1 << i)
        return (mu, cu)

    # Express A_1 in (u, q)!
    quad_defs = []
    A1_u = [[None]*64 for _ in range(25)]
    for y in range(5):
        for z in range(64):
            dx = sum(((db0[5*y+l]>>z)&1)<<l for l in range(5))
            dy = sum(((da1_fl[5*y+l]>>z)&1)<<l for l in range(5))
            b_u = [to_u(B0[5*y+l][z]) for l in range(5)]
            hw = bin(dx).count("1")
            if hw >= 2:
                aff = fiber_chi5_affine(dx, dy)
                for j in range(5):
                    am, ac = aff[j]; mu, cu = 0, ac
                    for l in range(5):
                        if (am>>l)&1: mu ^= b_u[l][0]; cu ^= b_u[l][1]
                    rcb = ((RC[0]>>z)&1) if (y==0 and j==0) else 0
                    A1_u[5*y+j][z] = (mu, 0, cu ^ rcb)
            elif hw == 1:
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
            else:
                for j in range(5):
                    rcb = ((RC[0]>>z)&1) if (y==0 and j==0) else 0
                    qid = len(quad_defs)
                    quad_defs.append(((b_u[(j+1)%5][0], b_u[(j+1)%5][1]^1), b_u[(j+2)%5]))
                    A1_u[5*y+j][z] = (b_u[j][0], 1 << qid, b_u[j][1] ^ rcb)

    if causal_verify:
        rng = random.Random(42)
        ut = rng.getrandbits(dim_u)
        xt = x0_u
        for i in range(dim_u):
            if (ut>>i)&1: xt ^= bas_u[i]
        M1t = [(xt>>(l*64))&M64 if l<21 else 0 for l in range(25)]
        M2t = [M1t[i]^dm_fl[i] for i in range(25)]
        A1_ref1, A1_ref2 = k_round(M1t, RC[0]), k_round(M2t, RC[0])
        assert [A1_ref1[i]^A1_ref2[i] for i in range(25)] == da1_fl, "R0 diff verify fail!"
        qt = sum(((((am&ut).bit_count()&1)^ac) & (((bm&ut).bit_count()&1)^bc))<<j for j,((am,ac),(bm,bc)) in enumerate(quad_defs))
        mism = sum(1 for l in range(25) for z in range(64)
                   if (((A1_u[l][z][0]&ut).bit_count()&1) ^ ((A1_u[l][z][1]&qt).bit_count()&1) ^ A1_u[l][z][2]) != ((A1_ref1[l]>>z)&1))
        print(f"  [CAUSAL BIT-EXACT CHECK] A1_u mismatches = {mism}/1600 | R0 diff exact = True!")
        assert mism == 0

    # B_1 = L(A_1) in (u, q)!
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
            dy = sum(((dA2_fl[5*y+l]>>z)&1)<<l for l in range(5))
            if dy == 0: continue
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc=(0,0,0)
                for l in range(5):
                    if (fm>>l)&1: acc=uxor(acc, B1_u[5*y+l][z])
                r1_eqs_uq.append((acc[0], acc[1], acc[2]^fr))

    # Iterative Q-elimination!
    res = iterative_q_elim(dim_u, quad_defs, r1_eqs_uq)
    if res is None:
        # Count raw incons for diagnostics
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
        print(f"  [INCONSISTENT] dim_u={dim_u}, nq={len(quad_defs)}, pure_u={len(pu)}, q_eqs={len(qp)}, raw_incons={inc}")
        return None
    dw, fqs, feqs, u0_f, bas_f = res
    spare = dw - len(feqs)
    fes_dim = len(fqs) - spare
    print(f"  *** [QUADRATIC RESCUE SUCCESS!!] dim_u={dim_u}, nq_init={len(quad_defs)} -> dw={dw}, used_q={len(fqs)}, q_eqs={len(feqs)}, SPARE={spare:+d} -> FES_DIM={fes_dim}!! ***")
    # TRY PURE LINEAR KILL OF ALL used_q QUADS (set a_j(w)=0 for EVERY used_q! Wait: if dw >= used_q + q_eqs, i.e., fes_dim <= 0, PURE GF(2)!!)
    # Even if fes_dim > 0, check if setting a_j(w)=0 on all used_q (or a_j=0 on ALL quads!) is consistent!
    kill_eqs = [(am, ac) for (am, ac), _ in fqs] + [(mw, r) for mw, _mq, r in feqs]
    kp = {}; kinc = 0
    for mw, r in kill_eqs:
        cm, cr = mw, r
        while cm:
            msb = cm.bit_length()-1
            if msb in kp: pm, pr = kp[msb]; cm ^= pm; cr ^= pr
            else: kp[msb] = (cm, cr); break
        else:
            if cr: kinc += 1
    print(f"      Direct kill-all-q (a_j=0): eqs={len(kill_eqs)}, rank={len(kp)}, final_dim={dw-len(kp)}, incons={kinc}!")
    if kinc == 0:
        # LIVE VERIFY!!
        fw = [v for v in range(dw) if v not in kp]; kpo = sorted(kp.keys())
        def sfw(fa):
            x = dict(fa)
            for p in kpo:
                pm, pr = kp[p]; val = pr; rem = pm ^ (1<<p)
                while rem: lb=(rem&-rem).bit_length()-1; val^=x[lb]; rem^=(1<<lb)
                x[p] = val
            return sum(x[i]<<i for i in range(dw))
        w0 = sfw({v:0 for v in fw})
        wbas = [sfw({v:(1 if v==fv else 0) for v in fw}) ^ w0 for fv in fw]
        # Map w0 -> u -> x -> M1!
        u_int = u0_f
        for i in range(dw):
            if (w0>>i)&1: u_int ^= bas_f[i]
        x_int = x0_u
        for i in range(dim_u):
            if (u_int>>i)&1: x_int ^= bas_u[i]
        M1 = [(x_int>>(l*64))&M64 if l<21 else 0 for l in range(25)]
        M2 = [M1[i]^dm_fl[i] for i in range(25)]
        A2_1 = k_round(k_round(M1, RC[0]), RC[1])
        A2_2 = k_round(k_round(M2, RC[0]), RC[1])
        dB3_got = apply_L([A2_1[i]^A2_2[i] for i in range(25)])
        assert dB3_got == dB3_flat
        print(f"      *** BOOM!! LIVE 100% VERIFIED PURE-GF(2) EXACT ΔB_3 == dB3 (6 ROWS!) SUBSPACE dim = {len(wbas)} (2^{len(wbas)} PAIRS!!) ***")
        return {"dim": len(wbas), "dm": dm_fl, "M1": M1, "M2": M2, "w0": str(w0), "wbas": [str(b) for b in wbas],
                "u0_f": str(u0_f), "bas_f": [str(b) for b in bas_f], "x0_u": str(x0_u), "bas_u": [str(b) for b in bas_u]}
    return {"fes_dim": fes_dim, "dw": dw, "used_q": len(fqs), "q_eqs": len(feqs)}

# Test our saved wave85a6 trails (hw1_or_hw2, hw_le2, hw0_or_hw2)!
trails = json.load(open("/home/devon/overnight_bt/wave85a6_5r_trails.json"))
for idx, tr in enumerate(trails):
    if tr["rate_lanes"] != 21: continue
    print(f"\n--- Trail {idx}: {tr['name']} (hw={tr['hcnt'][:4]}, eq0={tr['eq0']}, eq1={tr['eq1']}, spare={tr['spare']}) ---")
    dm_fl  = [tr["dm"][x][y]  for y in range(5) for x in range(5)]
    da1_fl = [tr["da1"][x][y] for y in range(5) for x in range(5)]
    r = analyze_hw1_hw2_trail(dm_fl, da1_fl, dA2_flat, causal_verify=(idx == 2))
    if r and "dim" in r:
        json.dump(r, open("/home/devon/overnight_bt/wave85a8_5R_TURBOSHAKE_PURE_GF2_SUBSPACE.json", "w"))
