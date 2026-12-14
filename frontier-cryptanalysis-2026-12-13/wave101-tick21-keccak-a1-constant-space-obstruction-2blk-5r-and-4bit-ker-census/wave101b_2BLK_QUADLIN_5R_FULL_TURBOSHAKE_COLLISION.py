import time, json, subprocess, math
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave99h_5R_FULL_256BIT_TURBOSHAKE_AND_253BIT_SHA3_224_QUADLIN import build_hw12_cnf_rl
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    apply_L, RC, RHO, M64, k_round, DDT, EQS, MIN_COST, fiber_affine_eqs, fiber_chi5_affine, axor
)
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import fiber_chi5_hw1, uxor, dA2_flat as CYC0_A2

# Precompute full 1600-bit B0 linear expressions ONCE!
A0_1600 = [[(1 << (l*64 + z), 0) for z in range(64)] for l in range(25)]
C0_1600 = [[(0,0)]*64 for _ in range(5)]
for xx in range(5):
    for zz in range(64):
        acc = (0, 0)
        for yy in range(5): acc = axor(acc, A0_1600[xx+5*yy][zz])
        C0_1600[xx][zz] = acc
D0_1600 = [[axor(C0_1600[(xx-1)%5][zz], C0_1600[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
B0_1600 = [[(0,0)]*64 for _ in range(25)]
for xx in range(5):
    for yy in range(5):
        bx, by = yy, (2*xx+3*yy)%5; rr = RHO[xx][yy]
        for zz in range(64): B0_1600[bx+5*by][(zz+rr)%64] = axor(A0_1600[xx+5*yy][zz], D0_1600[xx][zz])

X_MASK = (1 << 1336) - 1

def test_2blk_seed(args):
    fn, dm_l, dA1_v, seed = args
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", "--time=8", fn],
                       capture_output=True, text=True)
    if r.returncode != 10: return (seed, -1, 0, 0, None)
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

    # Build ALL R_0 equations in full 1,600-bit S_2 = (x[0..1335], p_byte+C_1[1336..1599])!
    # For EVERY hw==1 row, ALSO include its quad-linearizing equation (setting factor u_a == 0 -> linear in S_2!!)!
    # Wait: even better, try 2 factor choices (u_a=0 vs u_b=0) for hw==1 rows!
    best_hard = 999; best_nc = 999
    for pick_b in (0, 1):
        eqs = []
        A1 = [[None]*64 for _ in range(25)]
        for yy in range(5):
            for zz in range(64):
                dx = sum(((db0[5*yy+l]>>zz)&1)<<l for l in range(5))
                dy = sum(((da1_fl[5*yy+l]>>zz)&1)<<l for l in range(5))
                for fm, fr in fiber_affine_eqs(dx, dy):
                    acc = (0, fr)
                    for l in range(5):
                        if (fm>>l)&1: acc = axor(acc, B0_1600[5*yy+l][zz])
                    eqs.append(acc)
                rcb = ((RC[0]>>zz)&1) if (yy==0) else 0
                if bin(dx).count("1") >= 2:
                    aff = fiber_chi5_affine(dx, dy)
                    for j in range(5):
                        am, ac = aff[j]; acc = (0, ac ^ (rcb if j==0 else 0))
                        for l in range(5):
                            if (am>>l)&1: acc = axor(acc, B0_1600[5*yy+l][zz])
                        A1[5*yy+j][zz] = acc
                else:
                    # hw == 1: linearize the unique quadratic bit by forcing factor ai (or bi) == 0!
                    f1 = fiber_chi5_hw1(dx, dy)
                    added_lin = False
                    for j in range(5):
                        if f1[j][0] == "lin":
                            _, am, ac = f1[j]; acc = (0, ac ^ (rcb if j==0 else 0))
                            for l in range(5):
                                if (am>>l)&1: acc = axor(acc, B0_1600[5*yy+l][zz])
                            A1[5*yy+j][zz] = acc
                        else:
                            _, am, ac, ai, bi = f1[j]
                            if not added_lin:
                                eqs.append(B0_1600[5*yy+(bi if pick_b else ai)][zz]) # forces factor == 0!
                                added_lin = True
                            acc = (0, ac ^ (rcb if j==0 else 0))
                            for l in range(5):
                                if (am>>l)&1: acc = axor(acc, B0_1600[5*yy+l][zz])
                            A1[5*yy+j][zz] = acc
        C1 = [[(0,0)]*64 for _ in range(5)]
        for xx in range(5):
            for zz in range(64):
                acc = (0, 0)
                for yy in range(5): acc = axor(acc, A1[xx+5*yy][zz])
                C1[xx][zz] = acc
        D1 = [[axor(C1[(xx-1)%5][zz], C1[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
        B1 = [[(0,0)]*64 for _ in range(25)]
        for xx in range(5):
            for yy in range(5):
                bx, by = yy, (2*xx+3*yy)%5; rr = RHO[xx][yy]
                for zz in range(64): B1[bx+5*by][(zz+rr)%64] = axor(A1[xx+5*yy][zz], D1[xx][zz])
        for yy in range(5):
            for zz in range(64):
                dy = sum(((CYC0_A2[5*yy+l]>>zz)&1)<<l for l in range(5))
                if dy == 0: continue
                dx = sum(((db1[5*yy+l]>>zz)&1)<<l for l in range(5))
                for fm, fr in fiber_affine_eqs(dx, dy):
                    acc = (0, fr)
                    for l in range(5):
                        if (fm>>l)&1: acc = axor(acc, B1[5*yy+l][zz])
                    eqs.append(acc)
        # Eliminate x (0..1335) first!
        piv_x = {}; c_eqs = []
        for full_m, rhs in eqs:
            xm = full_m & X_MASK; cm = full_m >> 1336
            while xm:
                hb = xm.bit_length()-1
                if hb in piv_x: px, pc, pr = piv_x[hb]; xm ^= px; cm ^= pc; rhs ^= pr
                else: piv_x[hb] = (xm, cm, rhs); break
            else: c_eqs.append((cm, rhs))
        piv_c = {}; hard = 0
        for cm, rhs in c_eqs:
            while cm:
                hb = cm.bit_length()-1
                if hb in piv_c: pc, pr = piv_c[hb]; cm ^= pc; rhs ^= pr
                else: piv_c[hb] = (cm, rhs); break
            else:
                if rhs: hard += 1
        if hard < best_hard or (hard == best_hard and len(piv_c) < best_nc):
            best_hard = hard; best_nc = len(piv_c)
        if hard == 0:
            return (seed, 0, len(piv_c), 1336 - len(piv_x), (dm_fl, piv_x, piv_c, pick_b))
    return (seed, best_hard, best_nc, 0, None)

if __name__ == "__main__":
    print("=== WAVE 101B: 2-BLOCK QUAD-LIN HARD_INCONS == 0 HUNT FOR LIVE 5-ROUND FULL 256/256 TurboSHAKE128 COLLISION!! ===", flush=True)
    t0 = time.time()
    winner = None
    for mh2 in [260, 220, 180, 320]:
        fn, dml, da1v = build_hw12_cnf_rl(21, CYC0_A2, mh2, f"w101b_mh2_{mh2}")
        sat = 0; hhist = {}; nc_min = 999
        with ProcessPoolExecutor(max_workers=64) as ex:
            futs = [ex.submit(test_2blk_seed, (fn, dml, da1v, 101000 + mh2*100 + s*17)) for s in range(64)]
            for fut in as_completed(futs):
                seed, hard, nc, dimx, payload = fut.result()
                if hard >= 0:
                    sat += 1; hhist[hard] = hhist.get(hard, 0) + 1
                    if hard == 0 and nc < nc_min: nc_min = nc
                if hard == 0 and payload is not None and winner is None:
                    winner = (mh2, seed, nc, dimx, payload)
                    print(f"\n  *** NUCLEAR JACKPOT!! [mh2={mh2}, seed={seed}] HARD_INCONS = 0!! n_c_conds = {nc} (P = 2^-{nc}!!), BLOCK-2 DIM = {dimx} (2^{dimx} PAIRS/PREFIX!!) ***", flush=True)
                    for f in futs: f.cancel()
                    break
        print(f"  [mh2={mh2:3d} ({time.time()-t0:4.1f}s)] sat={sat}/64 | hard_incons_hist={dict(sorted(hhist.items()))} | win={winner is not None}", flush=True)
        if winner: break

    if winner:
        mh2, seed, nc, dimx, (dm_fl, piv_x, piv_c, pick_b) = winner
        print(f"\n[LAUNCHING 64-CORE C HUNTER] mh2={mh2}, n_c_conds={nc}, Block-2 dim={dimx} -> HUNTING LIVE 2-BLOCK 5r FULL 256/256 COLLISION!!", flush=True)
        free_x = [i for i in range(1336) if i not in piv_x]
        p_ord = sorted(piv_x.keys())
        def solve_x(fb, cb, uc=True):
            x = fb
            for p in p_ord:
                px, pc, pr = piv_x[p]
                val = (pr if uc else 0) ^ (((px ^ (1<<p)) & x).bit_count() & 1) ^ ((pc & cb).bit_count() & 1)
                if val: x |= (1<<p)
            return x
        x0_c = solve_x(0, 0, True)
        x0_of_c = [solve_x(0, 1<<j, False) for j in range(264)]
        bas_x = [solve_x(1<<fv, 0, False) for fv in free_x[:24]]
        # Verify synthetic 2-block lock first!
        c_ord = sorted(piv_c.keys()); c_t = 0
        for p in c_ord:
            pc, pr = piv_c[p]
            if (pr ^ (((pc ^ (1<<p)) & c_t).bit_count() & 1)): c_t |= (1<<p)
        xt = x0_c
        for j in range(264):
            if (c_t >> j) & 1: xt ^= x0_of_c[j]
        ft = xt | (c_t << 1336)
        S2A = [(ft>>(64*i))&M64 for i in range(25)]; S2B = [S2A[i]^dm_fl[i] for i in range(25)]
        a2A = k_round(k_round(S2A, RC[0]), RC[1]); a2B = k_round(k_round(S2B, RC[0]), RC[1])
        assert [a2A[i]^a2B[i] for i in range(25)] == CYC0_A2, "SYNTHETIC 2-BLK LOCK FAIL!"
        print("  [SYNTHETIC 2-BLK R0+R1 LOCK VERIFIED 100.000000%!!]", flush=True)

        H_rows = [(pc, pr) for _, (pc, pr) in sorted(piv_c.items())]
        u264 = lambda v: [(v>>(64*k))&M64 for k in range(5)]
        u1336 = lambda v: [(v>>(64*i))&M64 for i in range(21)]
        nb = len(bas_x)
        with open("/tmp/w101a_data.h", "w") as f:
            f.write(f"#define DIM_X {nb}\n#define NC {nc}\n")
            f.write("static const uint64_t DM[25]={" + ",".join(f"0x{v:016x}ULL" for v in dm_fl) + "};\n")
            f.write("static const uint64_t DA2[25]={" + ",".join(f"0x{v:016x}ULL" for v in CYC0_A2) + "};\n")
            f.write("static const uint64_t X0C[21]={" + ",".join(f"0x{v:016x}ULL" for v in u1336(x0_c)) + "};\n")
            f.write("static const uint64_t X0_OF_C[264][21]={\n")
            for j in range(264): f.write("  {" + ",".join(f"0x{v:016x}ULL" for v in u1336(x0_of_c[j])) + "},\n")
            f.write("};\n")
            f.write(f"static const uint64_t BAS[{max(1,nb)}][21]={{\n")
            for k in range(nb): f.write("  {" + ",".join(f"0x{v:016x}ULL" for v in u1336(bas_x[k])) + "},\n")
            if nb == 0: f.write("  {0},\n")
            f.write("};\n")
            f.write(f"static const uint64_t H_MAT[{max(1,nc)}][5]={{\n")
            for pc, pr in H_rows: f.write("  {" + ",".join(f"0x{w:016x}ULL" for w in u264(pc)) + "},\n")
            if nc == 0: f.write("  {0},\n")
            f.write("};\n")
            rhs_s = ",".join(str(pr) for _, pr in H_rows) if H_rows else "0"
            f.write("static const int H_RHS[%d] = {%s};\n" % (max(1, nc), rhs_s))
        subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w101a_hunt.c", "-o", "/tmp/w101b_hunt"], check=True)
        out = subprocess.run(["/tmp/w101b_hunt"], capture_output=True, text=True, check=True).stdout
        print(out, flush=True)
        open("/home/devon/overnight_bt/wave101b_2blk_5r_full_collision.log", "w").write(out)
