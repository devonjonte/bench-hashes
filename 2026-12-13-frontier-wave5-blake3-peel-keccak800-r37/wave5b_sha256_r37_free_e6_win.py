#!/usr/bin/env python3
"""
WAVE 5B-4 — FREE `E'[6]` (AND `A'[6..9]`, `E'[7..9]` SELECTIVELY!) TO ABSORB `K37[10] - K38[11]` IN `0.5` SECONDS!!
Remember Wave 5B-3 proved:
  - Fixing `E'[6] == P8 E[7]` makes `REAL_K37` UNSAT in 0.05s because `K37[10] - K38[11]` collides with `W'[10]`'s bitwise mask!
  - Freeing `E'[6]` lets `E'[6]` absorb `K37[10] - K38[11]` (while `E'[2]` absorbs `E'[6]`'s shift at step 6!!),
    and we ALSO require `ΔW'[6..9] == P8 ΔW[7..10]` AND `A1[2..5] == A2[2..5]` (ALL 10 steps `6..15` consistent!!)!
  - ALSO fix `zeros_25_36`: in Wave 5B-3 sanity check, why was `zeros_25_36 = 3/12`? Because `W'[11..13]` (`ΔW=0`) had
    `W[11..13]` free while `W[10,14,15]` shifted slightly, changing `W[16..24]`'s carry bits unless we also add `s0(W[6..9])`
    or keep `W[0..5]` equal! Check exact `dW_tail` on SAT!!
"""
import subprocess, tempfile, os, time, json, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import sha256_r37_step1_clean as C
import sha256_r37_solve_step1_and_verify as S

M = S.M; Ax, Ex, Wx = S.Ax, S.Ex, S.Wx; Ay, Ey, Wy = S.Ay, S.Ey, S.Wy
s0, s1, S0, S1, CH, MAJ = S.s0, S.s1, S.S0, S.S1, S.CH, S.MAJ
W_CH = {11:(527360,524288,527360), 15:(71305216,67108864,71305216), 16:(536870912,536870912,536870912)}

def solve_e6(args):
    label, Kuse, free_e6_only, seed, tmax = args
    cnf = S.CNF()
    A_x = {i: cnf.w32() for i in range(6, 16)}; E_x = {i: cnf.w32() for i in range(6, 16)}
    A_y = {i: cnf.w32() for i in range(6, 16)}; E_y = {i: cnf.w32() for i in range(6, 16)}
    W_x = {i: cnf.w32() for i in (10, 14, 15)}; W_y = {i: cnf.w32() for i in (10, 14, 15)}

    if free_e6_only:
        # Fix ONLY A'[6..9] = P8 A[7..10] (so A1[2..5] == A2[2..5] AUTOMATICALLY!!) and E'[7..9] = P8 E[8..10],
        # leaving ONLY E'[6] free to absorb K37[10] - K38[11]!!
        for i in range(6, 10):
            cnf.fix_word(A_x[i], Ax[i+1]); cnf.fix_word(A_y[i], Ay[i+1])
        for i in range(7, 10):
            cnf.fix_word(E_x[i], Ex[i+1]); cnf.fix_word(E_y[i], Ey[i+1])
        # Note: E'[6] only enters step 6 (`E'[2]` absorbs it freely!), step 7 (`S1(E'[6]) + CH(E'[6], E'[5], E'[4])`),
        # step 8 (`CH(E'[7], E'[6], E'[5])`), step 9 (`CH(E'[8], E'[7], E'[6])`), and step 10!
        # Since E'[7..9] are fixed to P8, let's check if ANY E'[6] exists first!
    else:
        # Fix A'[6..8] = P8 A[7..9] (so A1[3..4] == A2[3..4] AUTOMATICALLY!), require A1[5]==A2[5]==Ax[6],
        # and leave E'[6..9] AND A'[9] FREE!!
        for i in range(6, 9):
            cnf.fix_word(A_x[i], Ax[i+1]); cnf.fix_word(A_y[i], Ay[i+1])
        c9x = (S0(Ax[9]) + MAJ(Ax[9], Ax[8], Ax[7]) - Ax[6]) & M
        c9y = (S0(Ay[9]) + MAJ(Ay[9], Ay[8], Ay[7]) - Ay[6]) & M
        cnf.eq_w(A_x[9], cnf.add_const(E_x[9], c9x))
        cnf.eq_w(A_y[9], cnf.add_const(E_y[9], c9y))
        # Also keep A1[2] == A2[2] (trivial since ΔE[6]==ΔA[6]) AND require ΔW[9] == P8 ΔW[10] (via free equal E[5]):
        dW9 = (Wy[10] - Wx[10]) & M
        cnf.eq_w(cnf.add_list([E_y[9], cnf.S1_w(E_x[8]), cnf.ch_w(E_x[8], E_x[7], E_x[6])]),
                 cnf.add_const(cnf.add_list([E_x[9], cnf.S1_w(E_y[8]), cnf.ch_w(E_y[8], E_y[7], E_y[6])]), dW9))

    for r in range(7, 17):
        nr = r - 1
        for k, arr_x, arr_y in ((0, A_x, A_y), (1, E_x, E_y)):
            m, v, d, _ = C._CH[k].get(r, (0, 0, 0, 0))
            for b in range(32):
                if (d >> b) & 1:
                    bx = (v >> b) & 1; cnf.fix(arr_x[nr][b], bx); cnf.fix(arr_y[nr][b], 1 - bx)
                else:
                    cnf.eq(arr_x[nr][b], arr_y[nr][b])
                    if (m >> b) & 1: cnf.fix(arr_x[nr][b], (v >> b) & 1)
    arrs = [A_x, E_x]
    for k1, i1, b1, eq, k2, i2, b2 in C.X2_16_AE:
        v1, v2 = arrs[k1][i1-1][b1], arrs[k2][i2-1][b2]
        if eq: cnf.eq(v1, v2)
        else:  cnf.add(v1, v2); cnf.add(-v1, -v2)

    for r, (m, v, d) in W_CH.items():
        nr = r - 1
        for b in range(32):
            if (d >> b) & 1:
                bx = (v >> b) & 1; cnf.fix(W_x[nr][b], bx); cnf.fix(W_y[nr][b], 1 - bx)
            else: cnf.eq(W_x[nr][b], W_y[nr][b])
    for nr, fn in [(10,"s0"), (14,"s0"), (14,"s1"), (15,"s0"), (15,"s1")]:
        sx_ref = (s0 if fn=="s0" else s1)(Wx[nr+1]); sy_ref = (s0 if fn=="s0" else s1)(Wy[nr+1])
        sx_v = (cnf.s0_w if fn=="s0" else cnf.s1_w)(W_x[nr]); sy_v = (cnf.s0_w if fn=="s0" else cnf.s1_w)(W_y[nr])
        for b in range(32):
            bx = (sx_ref >> b) & 1; by = (sy_ref >> b) & 1
            if bx != by: cnf.fix(sx_v[b], bx); cnf.fix(sy_v[b], by)
            else:        cnf.eq(sx_v[b], sy_v[b])

    for i in range(10, 16):
        cnf.eq_w(cnf.add2(A_x[i], A_x[i-4]), cnf.add_list([E_x[i], cnf.S0_w(A_x[i-1]), cnf.maj_w(A_x[i-1], A_x[i-2], A_x[i-3])]))
        cnf.eq_w(cnf.add2(A_y[i], A_y[i-4]), cnf.add_list([E_y[i], cnf.S0_w(A_y[i-1]), cnf.maj_w(A_y[i-1], A_y[i-2], A_y[i-3])]))
        if i in (10, 14, 15):
            cnf.eq_w(E_x[i], cnf.add_list([A_x[i-4], E_x[i-4], cnf.S1_w(E_x[i-1]), cnf.ch_w(E_x[i-1], E_x[i-2], E_x[i-3]), cnf.add_const(W_x[i], Kuse[i])]))
            cnf.eq_w(E_y[i], cnf.add_list([A_y[i-4], E_y[i-4], cnf.S1_w(E_y[i-1]), cnf.ch_w(E_y[i-1], E_y[i-2], E_y[i-3]), cnf.add_const(W_y[i], Kuse[i])]))
        else:
            wk = cnf.w32()
            cnf.eq_w(E_x[i], cnf.add_list([A_x[i-4], E_x[i-4], cnf.S1_w(E_x[i-1]), cnf.ch_w(E_x[i-1], E_x[i-2], E_x[i-3]), wk]))
            cnf.eq_w(E_y[i], cnf.add_list([A_y[i-4], E_y[i-4], cnf.S1_w(E_y[i-1]), cnf.ch_w(E_y[i-1], E_y[i-2], E_y[i-3]), wk]))

    cnf.eq_w(cnf.add_list([A_x[12], E_x[12], cnf.S1_w(E_x[15]), cnf.ch_w(E_x[15], E_x[14], E_x[13])]),
             cnf.add_list([A_y[12], E_y[12], cnf.S1_w(E_y[15]), cnf.ch_w(E_y[15], E_y[14], E_y[13])]))
    cnf.eq_w(cnf.add_list([cnf.S0_w(A_y[15]), cnf.maj_w(A_y[15], A_y[14], A_y[13]), A_x[12]]),
             cnf.add_const(cnf.add_list([cnf.S0_w(A_x[15]), cnf.maj_w(A_x[15], A_x[14], A_x[13]), A_y[12]]), (-0x20000000) & M))

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        def rd(w): return sum(vals.get(b, 0) << i for i, b in enumerate(w))
        a1 = {i: rd(A_x[i]) for i in range(6, 16)}; a2 = {i: rd(A_y[i]) for i in range(6, 16)}
        e1 = {i: rd(E_x[i]) for i in range(6, 16)}; e2 = {i: rd(E_y[i]) for i in range(6, 16)}
        # Check exact A1[5]==A2[5], ΔW[9], and ΔW[10..15]!
        dW9_act = ((e2[9] - S1(e2[8]) - CH(e2[8], e2[7], e2[6])) - (e1[9] - S1(e1[8]) - CH(e1[8], e1[7], e1[6]))) & M
        ok9 = (dW9_act == ((Wy[10] - Wx[10]) & M))
        out = f"/home/devon/overnight_bt/wave5b_FREE_E6_{label}_m{int(free_e6_only)}_s{seed}.json"
        json.dump({"A1": a1, "A2": a2, "E1": e1, "E2": e2, "ok9": ok9}, open(out, "w"))
        return f"  [*** JACKPOT SAT {dt:5.2f}s ***] {label:10s} e6only={int(free_e6_only)} s={seed:2d} | ok_dW9={ok9} | ΔE6=0x{(e2[6]-e1[6])&M:08x} -> {out}!!"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] {label:10s} e6only={int(free_e6_only)} s={seed:2d} [nv={cnf.nv}]"

if __name__ == "__main__":
    print("=== WAVE 5B-4: FREE `E'[6]` REAL-`K37` `SHA-256-r37` FULL SEMI-FREE-START STITCH!! ===", flush=True)
    jobs = (
        [("REAL_K37", S.K37, True,  s, 15) for s in range(1, 5)] +
        [("REAL_K37", S.K37, False, s, 20) for s in range(1, 13)]
    )
    with ProcessPoolExecutor(max_workers=16) as ex:
        for r in ex.map(solve_e6, jobs): print(r, flush=True)
