import time, json, subprocess, random
from wave99h_5R_FULL_256BIT_TURBOSHAKE_AND_253BIT_SHA3_224_QUADLIN import build_hw12_cnf_rl
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    apply_L, RC, RHO, M64, k_round, DDT, EQS, MIN_COST, fiber_affine_eqs, fiber_chi5_affine, axor
)
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import fiber_chi5_hw1, dA2_flat as CYC0_A2
from wave101b_2BLK_QUADLIN_5R_FULL_TURBOSHAKE_COLLISION import B0_1600, X_MASK

# Wait: when you set b_ai = c_r (c_r in {0, 1}), look at what happens to A1 on that hw==1 row:
#   - Every linear term with b_ai shifts by c_r!
#   - The quadratic term b_ai * b_bi becomes (0 if c_r==0 else b_bi) -> STILL 100% LINEAR IN B_0!!
#   - AND we ALSO have the option to set b_bi = c_r (c_r in {0, 1}) -> 4 LINEARIZATION MODES PER hw==1 ROW!!
#   - Notice: flipping c_r from 0 to 1 changes BOTH the RHS constants AND the column-space of A_1 (adding b_bi to y_q!)!
# Let's test 500 random 4-mode linearization vectors on 10 SAT mh2=240..260 trails!

def eval_4mode_lin(db0, da1_fl, db1, hw1_rows, modes):
    """modes[k] in {0:(ai=0), 1:(ai=1), 2:(bi=0), 3:(bi=1)} for each hw==1 row!"""
    mode_map = dict(zip(hw1_rows, modes))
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
                f1 = fiber_chi5_hw1(dx, dy)
                md = mode_map[(yy, zz)]
                added = False
                for j in range(5):
                    if f1[j][0] == "lin":
                        _, am, ac = f1[j]; acc = (0, ac ^ (rcb if j==0 else 0))
                        for l in range(5):
                            if (am>>l)&1: acc = axor(acc, B0_1600[5*yy+l][zz])
                        A1[5*yy+j][zz] = acc
                    else:
                        _, am, ac, ai, bi = f1[j]
                        fix_idx = ai if (md < 2) else bi
                        oth_idx = bi if (md < 2) else ai
                        fix_val = md & 1
                        if not added:
                            bm, bc = B0_1600[5*yy+fix_idx][zz]
                            eqs.append((bm, bc ^ fix_val)) # b_{fix_idx} == fix_val!
                            added = True
                        acc = (0, ac ^ (rcb if j==0 else 0))
                        for l in range(5):
                            if (am>>l)&1: acc = axor(acc, B0_1600[5*yy+l][zz])
                        if fix_val == 1:
                            acc = axor(acc, B0_1600[5*yy+oth_idx][zz]) # 1 * b_{oth_idx} = b_{oth_idx}!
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
    # Check FULL 1,600-bit consistency (2-block) AND 1,336-bit consistency (1-block)!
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
    return hard, len(piv_c), 1336 - len(piv_x), piv_x, piv_c

if __name__ == "__main__":
    print("=== WAVE 101C: 4-MODE PER-ROW hw==1 LINEARIZATION ({ai=0, ai=1, bi=0, bi=1}) ON 2-BLOCK 5r cyc[0] ===", flush=True)
    fn, dm_l, dA1_v = build_hw12_cnf_rl(21, CYC0_A2, 240, "w101c_mh240")
    rng = random.Random(10101)
    winner = None
    for s in range(8):
        r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={101500+s*31}", "--time=8", fn], capture_output=True, text=True)
        if r.returncode != 10: continue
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
        hw1_rows = [(yy, zz) for yy in range(5) for zz in range(64) if sum(((db0[5*yy+l]>>zz)&1) for l in range(5)) == 1]
        # Hill-climb 4-mode choices on this trail to drive hard_incons -> 0!!
        modes = [rng.randrange(4) for _ in hw1_rows]
        best_h, best_nc, best_dx, bpx, bpc = eval_4mode_lin(db0, da1_fl, db1, hw1_rows, modes)
        print(f"  [trail s={s}, n_hw1={len(hw1_rows)}] init hard={best_h}, nc={best_nc}, dim_x={best_dx}", flush=True)
        for step in range(80):
            if best_h == 0: break
            idx = rng.randrange(len(hw1_rows))
            old_m = modes[idx]
            modes[idx] = (old_m + 1 + rng.randrange(3)) % 4
            h, nc, dx, px, pc = eval_4mode_lin(db0, da1_fl, db1, hw1_rows, modes)
            if h < best_h or (h == best_h and nc < best_nc):
                best_h, best_nc, best_dx, bpx, bpc = h, nc, dx, px, pc
                if best_h <= 2:
                    print(f"    step {step:2d}: *** hard={best_h}, nc={best_nc}, dim_x={best_dx}!! ***", flush=True)
            else:
                modes[idx] = old_m
        print(f"  [trail s={s}] after 80 hill-climb steps: best_hard={best_h}, nc={best_nc}, dim_x={best_dx}!", flush=True)
        if best_h == 0:
            winner = (dm_fl, bpx, bpc, best_nc, best_dx)
            break

    if winner:
        dm_fl, piv_x, piv_c, nc, dimx = winner
        print(f"\n*** BOOOOOOOOOOOOM!! HARD_INCONS == 0 ACHIEVED!! nc={nc} (P=2^-{nc}!), dim_x={dimx} -> LAUNCHING 64-CORE C HUNTER FOR LIVE 2-BLOCK 5-ROUND FULL 256/256-BIT TurboSHAKE128 COLLISION!! ***", flush=True)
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
        # Verify synthetic 2-block lock!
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
        assert [a2A[i]^a2B[i] for i in range(25)] == CYC0_A2, "SYNTHETIC LOCK FAIL!"
        print("  [SYNTHETIC 2-BLK R0+R1 LOCK TO CYC0_A2 VERIFIED 100.000000%!!]", flush=True)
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
        subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w101a_hunt.c", "-o", "/tmp/w101c_hunt"], check=True)
        out = subprocess.run(["/tmp/w101c_hunt"], capture_output=True, text=True, check=True).stdout
        print(out, flush=True)
        open("/home/devon/overnight_bt/wave101c_LIVE_2BLK_5R_FULL_COLLISION.log", "w").write(out)
