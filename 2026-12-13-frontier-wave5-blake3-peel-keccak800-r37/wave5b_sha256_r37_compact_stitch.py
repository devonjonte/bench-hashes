#!/usr/bin/env python3
"""
WAVE 5B-2 — ULTRA-COMPACT (`~6,500` vars!) 10-STEP `A[2..5]`-STITCHED `sha256-r37` `REAL_K37` SOLVER!!
Adds ONLY the 3 `A`-equality equations `A1[5]==A2[5], A1[4]==A2[4], A1[3]==A2[3]` (steps 7, 8, 9 — step 6 `A1[2]==A2[2]`
holds identically since ΔE[6]==ΔA[6]==0x20000000!) AND the 3 `ΔW[7,8,9]` difference equations (using FREE equal `E[4], E[5]`)
WITHOUT encoding `s0(W[6..9])` inside the SAT solver (checking `s0` afterward — or encoding ONLY the 3 `A` equalities first)!
Tests BOTH:
  - Mode A (`A_only`, ~5,800 vars): exact 6-step `K37` + `A1[2..5] == A2[2..5]`!
  - Mode B (`A_and_dW789`, ~7,800 vars): exact 6-step `K37` + `A1[2..5] == A2[2..5]` + exact `ΔW[7,8,9]`!
"""
import subprocess, tempfile, os, time, json, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import sha256_r37_step1_clean as C
import sha256_r37_solve_step1_and_verify as S

M = S.M; Ax, Ex, Wx = S.Ax, S.Ex, S.Wx; Ay, Ey, Wy = S.Ay, S.Ey, S.Wy
s0, s1, S0, S1, CH, MAJ = S.s0, S.s1, S.S0, S.S1, S.CH, S.MAJ
W_CH = {11:(527360,524288,527360), 15:(71305216,67108864,71305216), 16:(536870912,536870912,536870912)}

def solve_compact(args):
    label, Kuse, mode, seed, tmax = args
    cnf = S.CNF()
    A_x = {i: cnf.w32() for i in range(6, 16)}; E_x = {i: cnf.w32() for i in range(6, 16)}
    A_y = {i: cnf.w32() for i in range(6, 16)}; E_y = {i: cnf.w32() for i in range(6, 16)}
    W_x = {i: cnf.w32() for i in (10, 14, 15)}; W_y = {i: cnf.w32() for i in (10, 14, 15)}
    A_eq = {i: cnf.w32() for i in (3, 4, 5)} # A[3], A[4], A[5] equal!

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

    # Steps 10..15 (exact same as fast 6-step solver!):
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

    # ADD THE 3 EQUAL-A EQUATIONS FOR STEPS 9, 8, 7 (`A1[5]==A2[5], A1[4]==A2[4], A1[3]==A2[3]`!!):
    A_x.update(A_eq); A_y.update(A_eq)
    for i in (9, 8, 7):
        cnf.eq_w(cnf.add2(A_x[i], A_x[i-4]), cnf.add_list([E_x[i], cnf.S0_w(A_x[i-1]), cnf.maj_w(A_x[i-1], A_x[i-2], A_x[i-3])]))
        cnf.eq_w(cnf.add2(A_y[i], A_y[i-4]), cnf.add_list([E_y[i], cnf.S0_w(A_y[i-1]), cnf.maj_w(A_y[i-1], A_y[i-2], A_y[i-3])]))

    if mode == "A_and_dW789":
        E_eq = {4: cnf.w32(), 5: cnf.w32()}
        E_x.update(E_eq); E_y.update(E_eq)
        # Exact ΔW[7], ΔW[8], ΔW[9] = old ΔW[8], ΔW[9], ΔW[10] (modular diffs!)!
        for i in (7, 8, 9):
            dwi = (Wy[i+1] - Wx[i+1]) & M
            # E_y[i] - S1(E_y[i-1]) - CH(E_y[i-1..i-3]) == E_x[i] - S1(E_x[i-1]) - CH(E_x[i-1..i-3]) + dwi!
            cnf.eq_w(cnf.add_list([E_y[i], cnf.S1_w(E_x[i-1]), cnf.ch_w(E_x[i-1], E_x[i-2], E_x[i-3])]),
                     cnf.add_const(cnf.add_list([E_x[i], cnf.S1_w(E_y[i-1]), cnf.ch_w(E_y[i-1], E_y[i-2], E_y[i-3])]), dwi))

    # Step 16 entry:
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
        a1 = {i: rd(A_x[i]) for i in range(3, 16)}; a2 = {i: rd(A_y[i]) for i in range(3, 16)}
        e1 = {i: rd(E_x[i]) for i in range(6, 16)}; e2 = {i: rd(E_y[i]) for i in range(6, 16)}
        out = f"/home/devon/overnight_bt/wave5b_COMPACT_{label}_{mode}_s{seed}.json"
        json.dump({"A1": a1, "A2": a2, "E1": e1, "E2": e2}, open(out, "w"))
        return f"  [*** SAT {dt:5.2f}s ***] {label:10s} {mode:11s} s={seed:2d} [nv={cnf.nv}] -> {out}!!"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] {label:10s} {mode:11s} s={seed:2d} [nv={cnf.nv}]"

if __name__ == "__main__":
    print("=== WAVE 5B-2: COMPACT `A[2..5]`-STITCHED REAL-`K37` `SHA-256-r37` SOLVER ===", flush=True)
    jobs = (
        [("SANITY_K38", S.K38[1:], "A_only",      1, 20), ("SANITY_K38", S.K38[1:], "A_and_dW789", 1, 20)] +
        [("REAL_K37",   S.K37,     "A_only",      s, 25) for s in range(1, 10)] +
        [("REAL_K37",   S.K37,     "A_and_dW789", s, 25) for s in range(1, 10)]
    )
    with ProcessPoolExecutor(max_workers=20) as ex:
        for r in ex.map(solve_compact, jobs):
            if "SAT" in r or "SANITY" in r or "UNSAT" in r: print(r, flush=True)
    print("DONE!", flush=True)
