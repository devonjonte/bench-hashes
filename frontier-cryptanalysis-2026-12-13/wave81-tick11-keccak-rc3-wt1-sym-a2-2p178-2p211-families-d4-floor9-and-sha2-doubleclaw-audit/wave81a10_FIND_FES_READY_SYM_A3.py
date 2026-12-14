import time, subprocess, random, json
from wave81a3_ALGEBRAIC_SYM_A2_FAMILY import (
    RC, RHO, rol64, rol32, k_round, asym32_word, full_asym32, dig_asym32,
    chi5, DDT, FIBER, fiber_affine_eqs, fiber_chi5_affine,
    apply_L_inv_32, apply_L_32, x_to_A0
)
from wave81a9_SOLVE_100PCT_SYM_A3_TURBOSHAKE import fiber_chi5_hw1, axor, uxor, solve_dA0_min_hw1

def iterative_q_elim(dim_u, quad_defs, eqs_uq):
    # Iteratively eliminate q-cols, reduce u via pure_u eqs, simplify quad_defs (drop constant q's!), repeat!
    # Represent u as affine map from current vars w[0..dw-1]:
    # Initially each u_i is var i.
    dw = dim_u
    # Current forms: quad_defs[j] = ((am, ac), (bm, bc)) over current w; eqs_uq = [(mw, mq, rhs)]
    cur_quads = list(quad_defs)
    cur_eqs = list(eqs_uq)
    # Track transform from final w to original u: u_vec = u0 ^ sum_{i} w_i * bas_i
    u0 = 0
    bas = [1 << i for i in range(dim_u)]

    def apply_w_map(mu, cu, w0, wbas):
        cw = cu ^ (bin(mu & w0).count("1") & 1)
        mw = 0
        for i, bv in enumerate(wbas):
            if bin(mu & bv).count("1") & 1: mw |= (1 << i)
        return (mw, cw)

    for it in range(10):
        # 1. Simplify constant or linear quads (a=0, b=0, a=1, b=1, a==b, a==~b)!
        changed = False
        new_quads = []
        old_to_new = {}
        # eq_sub[j] = (mw_add, c_add) if quad j collapsed to an affine form!
        collapsed = {}
        for j, ((am, ac), (bm, bc)) in enumerate(cur_quads):
            if (am == 0 and ac == 0) or (bm == 0 and bc == 0):
                collapsed[j] = (0, 0); changed = True
            elif am == 0 and ac == 1:
                collapsed[j] = (bm, bc); changed = True
            elif bm == 0 and bc == 1:
                collapsed[j] = (am, ac); changed = True
            elif am == bm:
                if ac == bc: collapsed[j] = (am, ac); changed = True
                else:        collapsed[j] = (0, 0);   changed = True
            else:
                old_to_new[j] = len(new_quads)
                new_quads.append(((am, ac), (bm, bc)))
        if changed:
            next_eqs = []
            for mw, mq, rhs in cur_eqs:
                nmw, nmq, nr = mw, 0, rhs
                rem = mq
                while rem:
                    j = (rem & -rem).bit_length() - 1
                    rem ^= (1 << j)
                    if j in collapsed:
                        cmw, cc = collapsed[j]
                        nmw ^= cmw; nr ^= cc
                    else:
                        nmq |= (1 << old_to_new[j])
                next_eqs.append((nmw, nmq, nr))
            cur_quads = new_quads
            cur_eqs = next_eqs

        # 2. Eliminate q-columns
        q_pivs = {}; pure_w = []
        for mw, mq, rhs in cur_eqs:
            cmw, cmq, cr = mw, mq, rhs
            while cmq:
                msb = cmq.bit_length() - 1
                if msb in q_pivs: pmu, pmq, pr = q_pivs[msb]; cmw ^= pmu; cmq ^= pmq; cr ^= pr
                else: q_pivs[msb] = (cmw, cmq, cr); break
            else: pure_w.append((cmw, cr))

        if not pure_w:
            break

        # 3. Reduce w via pure_w!
        wpivs = {}
        for mw, cr in pure_w:
            cm, r = mw, cr
            while cm:
                msb = cm.bit_length() - 1
                if msb in wpivs: pm, pr = wpivs[msb]; cm ^= pm; r ^= pr
                else: wpivs[msb] = (cm, r); break
            else:
                if r: return None # INCONSISTENT!
        if not wpivs:
            # All pure_w were 0==0; rebuild cur_eqs from q_pivs and stop if not changed
            cur_eqs = list(q_pivs.values())
            if not changed: break
            continue

        free_w = [v for v in range(dw) if v not in wpivs]
        wpo = sorted(wpivs.keys())
        def sf(fa):
            x = dict(fa)
            for p in wpo:
                pm, pr = wpivs[p]; val = pr; rem = pm ^ (1 << p)
                while rem: lb = (rem & -rem).bit_length() - 1; val ^= x[lb]; rem ^= (1 << lb)
                x[p] = val
            return sum(x[i] << i for i in range(dw))
        w0 = sf({v: 0 for v in free_w})
        wbas = [sf({v: (1 if v == fv else 0) for v in free_w}) ^ w0 for fv in free_w]

        # Compose u transform:
        new_u0 = u0
        for i in range(dw):
            if (w0 >> i) & 1: new_u0 ^= bas[i]
        new_bas = []
        for bv in wbas:
            nb = 0
            for i in range(dw):
                if (bv >> i) & 1: nb ^= bas[i]
            new_bas.append(nb)
        u0, bas = new_u0, new_bas
        dw = len(free_w)

        cur_quads = [(apply_w_map(am, ac, w0, wbas), apply_w_map(bm, bc, w0, wbas)) for (am, ac), (bm, bc) in cur_quads]
        cur_eqs = [(apply_w_map(pmw, pr, w0, wbas)[0], pmq, apply_w_map(pmw, pr, w0, wbas)[1]) for pmw, pmq, pr in q_pivs.values()]

    # Drop unused quads
    used_mask = 0
    for mw, mq, r in cur_eqs: used_mask |= mq
    used_qs = [j for j in range(len(cur_quads)) if (used_mask >> j) & 1]
    remap = {old: new for new, old in enumerate(used_qs)}
    final_quads = [cur_quads[j] for j in used_qs]
    final_eqs = []
    for mw, mq, r in cur_eqs:
        nmq = 0; rem = mq
        while rem:
            j = (rem & -rem).bit_length() - 1; rem ^= (1 << j); nmq |= (1 << remap[j])
        final_eqs.append((mw, nmq, r))
    return (dw, final_quads, final_eqs, u0, bas)

if __name__ == "__main__":
    rc0_asym = asym32_word(RC[0]); rc1_asym = asym32_word(RC[1])
    rc2_bits = [b for b in range(32) if (asym32_word(RC[2]) >> b) & 1]
    dxs_b3 = (1, 1, 9, 27, 1)
    dB3 = [0]*25
    for iz, z in enumerate(rc2_bits):
        for l in range(5):
            if (dxs_b3[iz]>>l)&1: dB3[l] |= (1<<z)
    dA2_raw = apply_L_inv_32(dB3)
    dA2_chi = list(dA2_raw); dA2_chi[0] ^= rc1_asym

    # Try min_hw1 = 70 (fewer dependencies -> higher chance of incons=0!) across 150 random dB2 trials!
    rng = random.Random(314159)
    n_found = 0
    best = None
    t0 = time.time()
    for trial in range(150):
        dB2 = [0]*25; b2_fiber_eqs = []
        for y in range(5):
            for z in range(32):
                dy = sum(((dA2_chi[5*y+l]>>z)&1)<<l for l in range(5))
                if dy != 0:
                    mx = max(DDT[d][dy] for d in range(1, 32))
                    cands = [d for d in range(1, 32) if DDT[d][dy] == mx]
                    dx = rng.choice(cands)
                    for l in range(5):
                        if (dx>>l)&1: dB2[5*y+l] |= (1<<z)
                    for fm, fr in fiber_affine_eqs(dx, dy):
                        b2_fiber_eqs.append((y, z, fm, fr))
        dA1 = apply_L_inv_32(dB2); dA1[0] ^= rc0_asym
        sol_dA0 = solve_dA0_min_hw1(dA1, min_hw1=65)
        if sol_dA0 is None: continue
        dB1 = apply_L_32(sol_dA0)
        nvars = 21*32
        A0_64 = [[(1<<(l*32+z),0) for z in range(32)]+[(1<<(l*32+z),(sol_dA0[l]>>z)&1) for z in range(32)] if l<21 else [(0,0)]*64 for l in range(25)]
        C64 = [[(0,0)]*64 for _ in range(5)]
        for x in range(5):
            for z in range(64):
                acc=(0,0)
                for y in range(5): acc=axor(acc,A0_64[x+5*y][z])
                C64[x][z]=acc
        D64 = [[axor(C64[(x-1)%5][z],C64[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B1_64 = [[(0,0)]*64 for _ in range(25)]
        for x in range(5):
            for y in range(5):
                bx,by=y,(2*x+3*y)%5; r=RHO[x][y]
                for z in range(64): B1_64[bx+5*by][(z+r)%64]=axor(A0_64[x+5*y][z],D64[x][z])
        r0_eqs = [(A0_64[20][56+b][0], A0_64[20][56+b][1]^((0x9F>>b)&1)) for b in range(8)]
        for y in range(5):
            for z in range(32):
                dx=sum(((dB1[5*y+l]>>z)&1)<<l for l in range(5))
                dy=sum(((dA1[5*y+l]>>z)&1)<<l for l in range(5))
                for fm,fr in fiber_affine_eqs(dx,dy):
                    acc=(0,0)
                    for l in range(5):
                        if (fm>>l)&1: acc=axor(acc,B1_64[5*y+l][z])
                    r0_eqs.append((acc[0], acc[1]^fr))
        pivs={}; bad=False
        for m,rhs in r0_eqs:
            cm,cr=m,rhs
            while cm:
                msb=cm.bit_length()-1
                if msb in pivs: pm,pr=pivs[msb]; cm^=pm; cr^=pr
                else: pivs[msb]=(cm,cr); break
            else:
                if cr: bad=True; break
        if bad: continue
        dim_u = nvars - len(pivs)
        free_v = [v for v in range(nvars) if v not in pivs]; po = sorted(pivs.keys())
        def sf_u(fa):
            x=dict(fa)
            for p in po:
                pm,pr=pivs[p]; val=pr; rem=pm^(1<<p)
                while rem: lb=(rem&-rem).bit_length()-1; val^=x[lb]; rem^=(1<<lb)
                x[p]=val
            return sum(x[i]<<i for i in range(nvars))
        x0_u = sf_u({v:0 for v in free_v})
        bas_u = [sf_u({v:(1 if v==fv else 0) for v in free_v})^x0_u for fv in free_v]
        def to_u(f):
            m,c=f; cu=c^(bin(m&x0_u).count("1")&1); mu=0
            for i,bv in enumerate(bas_u):
                if bin(m&bv).count("1")&1: mu|=(1<<i)
            return (mu,cu)
        quad_defs=[]; A1_u=[[None]*64 for _ in range(25)]
        for y in range(5):
            for z in range(32):
                dx=sum(((dB1[5*y+l]>>z)&1)<<l for l in range(5))
                dy=sum(((dA1[5*y+l]>>z)&1)<<l for l in range(5))
                b_u=[to_u(B1_64[5*y+l][z]) for l in range(5)]
                hw=bin(dx).count("1")
                if hw>=2:
                    aff=fiber_chi5_affine(dx,dy)
                    for j in range(5):
                        am,ac=aff[j]; mu,cu=0,ac
                        for l in range(5):
                            if (am>>l)&1: mu^=b_u[l][0]; cu^=b_u[l][1]
                        rl=((RC[0]>>z)&1) if (y==0 and j==0) else 0
                        rh=((RC[0]>>(z+32))&1) if (y==0 and j==0) else 0
                        A1_u[5*y+j][z]=(mu,0,cu^rl); A1_u[5*y+j][z+32]=(mu,0,cu^((dy>>j)&1)^rh)
                elif hw==1:
                    f1=fiber_chi5_hw1(dx,dy)
                    for j in range(5):
                        rl=((RC[0]>>z)&1) if (y==0 and j==0) else 0
                        rh=((RC[0]>>(z+32))&1) if (y==0 and j==0) else 0
                        if f1[j][0]=="lin":
                            _,am,ac=f1[j]; mu,cu=0,ac
                            for l in range(5):
                                if (am>>l)&1: mu^=b_u[l][0]; cu^=b_u[l][1]
                            A1_u[5*y+j][z]=(mu,0,cu^rl); A1_u[5*y+j][z+32]=(mu,0,cu^((dy>>j)&1)^rh)
                        else:
                            _,am,ac,ai,bi=f1[j]; mu,cu=0,ac
                            for l in range(5):
                                if (am>>l)&1: mu^=b_u[l][0]; cu^=b_u[l][1]
                            qid=len(quad_defs); quad_defs.append((b_u[ai],b_u[bi]))
                            A1_u[5*y+j][z]=(mu,1<<qid,cu^rl); A1_u[5*y+j][z+32]=(mu,1<<qid,cu^((dy>>j)&1)^rh)
                else:
                    for j in range(5):
                        rl=((RC[0]>>z)&1) if (y==0 and j==0) else 0
                        rh=((RC[0]>>(z+32))&1) if (y==0 and j==0) else 0
                        qid=len(quad_defs); quad_defs.append(((b_u[(j+1)%5][0],b_u[(j+1)%5][1]^1),b_u[(j+2)%5]))
                        mu,cu=b_u[j]
                        A1_u[5*y+j][z]=(mu,1<<qid,cu^rl); A1_u[5*y+j][z+32]=(mu,1<<qid,cu^rh)

        C2_u=[[(0,0,0)]*64 for _ in range(5)]
        for x in range(5):
            for z in range(64):
                acc=(0,0,0)
                for y in range(5): acc=uxor(acc,A1_u[x+5*y][z])
                C2_u[x][z]=acc
        D2_u=[[uxor(C2_u[(x-1)%5][z],C2_u[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B2_u=[[(0,0,0)]*64 for _ in range(25)]
        for x in range(5):
            for y in range(5):
                bx,by=y,(2*x+3*y)%5; r=RHO[x][y]
                for z in range(64): B2_u[bx+5*by][(z+r)%64]=uxor(A1_u[x+5*y][z],D2_u[x][z])

        b2_eqs_uq = []
        for y,z,fm,fr in b2_fiber_eqs:
            acc=(0,0,0)
            for l in range(5):
                if (fm>>l)&1: acc=uxor(acc,B2_u[5*y+l][z])
            b2_eqs_uq.append((acc[0], acc[1], acc[2]^fr))

        res = iterative_q_elim(dim_u, quad_defs, b2_eqs_uq)
        if res is not None:
            dw, fqs, feqs, u0_f, bas_f = res
            spare = dw - len(feqs)
            fes_dim = len(fqs) - spare # exact FES search dimension after killing `spare` quads!
            n_found += 1
            print(f"  *** [FOUND #{n_found} trial={trial:3d}] dw={dw}, used_q={len(fqs)}, q_eqs={len(feqs)}, SPARE={spare:+d} -> EXACT FES DIM = {fes_dim} (2^{fes_dim}!!) ***")
            if best is None or fes_dim < best[0]:
                best = (fes_dim, trial, dw, len(fqs), len(feqs), sol_dA0, dB2, x0_u, bas_u, u0_f, bas_f, fqs, feqs)
            if fes_dim <= 34:
                break
        if time.time() - t0 > 60:
            break
    print(f"Done in {time.time()-t0:.1f}s: {n_found} fully consistent systems found!")
    if best is not None:
        fes_dim, trial, dw, nfq, nfeq, sol_dA0, dB2, x0_u, bas_u, u0_f, bas_f, fqs, feqs = best
        print(f"  BEST: trial={trial}, FES_DIM={fes_dim} (dw={dw}, used_q={nfq}, q_eqs={nfeq})")
        json.dump({
            "trial": trial, "fes_dim": fes_dim, "dw": dw, "nq": nfq, "neq": nfeq,
            "sol_dA0": sol_dA0, "dB2": dB2,
            "x0_u": str(x0_u), "bas_u": [str(b) for b in bas_u],
            "u0_f": str(u0_f), "bas_f": [str(b) for b in bas_f],
            "fqs": [[[str(am), ac], [str(bm), bc]] for (am, ac), (bm, bc) in fqs],
            "feqs": [[str(mw), str(mq), r] for mw, mq, r in feqs]
        }, open("/home/devon/overnight_bt/wave81a10_best_a3_fes_system.json", "w"))
