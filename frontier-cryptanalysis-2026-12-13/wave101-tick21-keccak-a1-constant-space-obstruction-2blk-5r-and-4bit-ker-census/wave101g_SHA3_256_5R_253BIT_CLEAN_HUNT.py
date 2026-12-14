import time, subprocess, json
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    best_dB2, apply_L, RC, RHO, M64, k_round, DDT, EQS, MIN_COST, fiber_affine_eqs, fiber_chi5_affine, axor, CNF
)

eq1, c2, dxs, B2_4042, A2_4042, nz = best_dB2(4, 0, 2)

# Build clean trail CNF for rl=17 allowing hw(dx) in {0, 1, 2} (NOT forbidding DDT==2!), capping total eq0 <= max_eq0?
# Even simpler: allow hw in {1, 2} with AT LEAST min_hw1 rows of hw==1 (i.e., at_most(is_hw2, 320 - min_hw1))!
def build_s3_hw12_cnf(A2_tgt, max_hw2, tag):
    cnf = CNF()
    dm_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    dm_l = []
    for i in range(17):
        xx, yy = i%5, i//5; nb = 56 if i==16 else 64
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
                if hw > 2: cnf.cl.append(cl)
                elif hw == 2: cnf.cl.append(cl + [ind2])
                else: cnf.cl.append(cl + [-ind2]) # allows hw==0 AND hw==1!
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
    fn = f"/tmp/w101g_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    return fn, dm_l, dA1_v

from wave101f_1BLK_FIPS202_SHA3_256_5R_253BIT_SAT import test_sha3_1blk_seed

if __name__ == "__main__":
    print(f"=== WAVE 101G: 1-BLK FIPS 202 SHA3-256 (135 B) ΔA_3=(4,0)+(4,2) (eq1={eq1}) WITH hw IN {{0,1,2}} ===", flush=True)
    for mh2 in [180, 140, 100]:
        fn, dml, da1v = build_s3_hw12_cnf(A2_4042, mh2, f"mh{mh2}")
        hist = {}; win = None
        with ProcessPoolExecutor(max_workers=32) as ex:
            futs = [ex.submit(test_sha3_1blk_seed, (fn, dml, da1v, 101700 + mh2*10 + s*17, 6, 8)) for s in range(32)]
            for fut in as_completed(futs):
                seed, st, dt, pl = fut.result()
                hist[st] = hist.get(st, 0) + 1
                if st == "SAT" and win is None:
                    win = (seed, dt, pl)
                    print(f"  *** BOOOOOOOM!! [1-BLK FIPS 202 SHA3-256 mh2={mh2}] CONCRETE R0+R1 WITNESS FOUND in {dt:.2f}s (seed={seed})!! ***", flush=True)
                    for f in futs: f.cancel()
                    break
        print(f"  [mh2={mh2:3d}] hist={hist}", flush=True)
        if win:
            seed, dt, (M1, dm_fl, da1_fl) = win
            # Check eq0 & hw counts of this SAT trail!
            db0 = apply_L(dm_fl)
            hws = [sum(((db0[5*y+l]>>z)&1) for l in range(5)) for y in range(5) for z in range(64)]
            print(f"    hw(dB0) dist: hw0={hws.count(0)}, hw1={hws.count(1)}, hw2={hws.count(2)}", flush=True)
            json.dump({"seed": seed, "mh2": mh2, "M1": [hex(v) for v in M1], "DM": [hex(v) for v in dm_fl],
                       "DA1": [hex(v) for v in da1_fl]}, open("/home/devon/overnight_bt/wave101g_SHA3_256_1BLK_R0R1_WITNESS.json", "w"), indent=2)
            break
