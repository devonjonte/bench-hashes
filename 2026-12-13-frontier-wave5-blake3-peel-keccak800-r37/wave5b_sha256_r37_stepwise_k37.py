#!/usr/bin/env python3
"""
WAVE 5B-5 — STEPWISE `A[5]`, `A[4]`, `A[3]` STITCH ON `REAL_K37` WITH `A'[6..9]` FREE!!
Wave 5B-4 proved fixing `A'[6..8] = P8 A[7..9]` is UNSAT on `REAL_K37` (0.76s), whereas keeping `A'[6..9]` FREE
solved 12/12 seeds in < 5s! Now add ONLY `A1[5]==A2[5]` (n_eq=1), then `A1[4..5]==A2[4..5]` (n_eq=2),
then `A1[3..5]==A2[3..5]` (n_eq=3 — FULL 10-step `A`-stitch!) with `A'[6..9]` FREE!
"""
import subprocess, tempfile, os, time, json, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import sha256_r37_step1_clean as C
import sha256_r37_solve_step1_and_verify as S

M = S.M; Ax, Ex, Wx = S.Ax, S.Ex, S.Wx; Ay, Ey, Wy = S.Ay, S.Ey, S.Wy
s0, s1, S0, S1, CH, MAJ = S.s0, S.s1, S.S0, S.S1, S.CH, S.MAJ
W_CH = {11:(527360,524288,527360), 15:(71305216,67108864,71305216), 16:(536870912,536870912,536870912)}

def solve_stepwise(args):
    n_eq, seed, tmax = args
    cnf = S.CNF()
    A_x = {i: cnf.w32() for i in range(6, 16)}; E_x = {i: cnf.w32() for i in range(6, 16)}
    A_y = {i: cnf.w32() for i in range(6, 16)}; E_y = {i: cnf.w32() for i in range(6, 16)}
    W_x = {i: cnf.w32() for i in (10, 14, 15)}; W_y = {i: cnf.w32() for i in (10, 14, 15)}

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
            cnf.eq_w(E_x[i], cnf.add_list([A_x[i-4], E_x[i-4], cnf.S1_w(E_x[i-1]), cnf.ch_w(E_x[i-1], E_x[i-2], E_x[i-3]), cnf.add_const(W_x[i], S.K37[i])]))
            cnf.eq_w(E_y[i], cnf.add_list([A_y[i-4], E_y[i-4], cnf.S1_w(E_y[i-1]), cnf.ch_w(E_y[i-1], E_y[i-2], E_y[i-3]), cnf.add_const(W_y[i], S.K37[i])]))
        else:
            wk = cnf.w32()
            cnf.eq_w(E_x[i], cnf.add_list([A_x[i-4], E_x[i-4], cnf.S1_w(E_x[i-1]), cnf.ch_w(E_x[i-1], E_x[i-2], E_x[i-3]), wk]))
            cnf.eq_w(E_y[i], cnf.add_list([A_y[i-4], E_y[i-4], cnf.S1_w(E_y[i-1]), cnf.ch_w(E_y[i-1], E_y[i-2], E_y[i-3]), wk]))

    # Add stepwise A-equalities from step 9 downward: n_eq=1 -> A[5], n_eq=2 -> A[4,5], n_eq=3 -> A[3,4,5]!
    if n_eq >= 1:
        A5 = cnf.w32(); A_x[5] = A_y[5] = A5
        cnf.eq_w(cnf.add2(A_x[9], A5), cnf.add_list([E_x[9], cnf.S0_w(A_x[8]), cnf.maj_w(A_x[8], A_x[7], A_x[6])]))
        cnf.eq_w(cnf.add2(A_y[9], A5), cnf.add_list([E_y[9], cnf.S0_w(A_y[8]), cnf.maj_w(A_y[8], A_y[7], A_y[6])]))
    if n_eq >= 2:
        A4 = cnf.w32(); A_x[4] = A_y[4] = A4
        cnf.eq_w(cnf.add2(A_x[8], A4), cnf.add_list([E_x[8], cnf.S0_w(A_x[7]), cnf.maj_w(A_x[7], A_x[6], A5)]))
        cnf.eq_w(cnf.add2(A_y[8], A4), cnf.add_list([E_y[8], cnf.S0_w(A_y[7]), cnf.maj_w(A_y[7], A_y[6], A5)]))
    if n_eq >= 3:
        A3 = cnf.w32(); A_x[3] = A_y[3] = A3
        cnf.eq_w(cnf.add2(A_x[7], A3), cnf.add_list([E_x[7], cnf.S0_w(A_x[6]), cnf.maj_w(A_x[6], A5, A4)]))
        cnf.eq_w(cnf.add2(A_y[7], A3), cnf.add_list([E_y[7], cnf.S0_w(A_y[6]), cnf.maj_w(A_y[6], A5, A4)]))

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
        out = f"/home/devon/overnight_bt/wave5b_STEPWISE_K37_neq{n_eq}_s{seed}.json"
        a1 = {i: rd(A_x[i]) for i in range(6-n_eq, 16)}; a2 = {i: rd(A_y[i]) for i in range(6-n_eq, 16)}
        e1 = {i: rd(E_x[i]) for i in range(6, 16)}; e2 = {i: rd(E_y[i]) for i in range(6, 16)}
        json.dump({"A1": a1, "A2": a2, "E1": e1, "E2": e2}, open(out, "w"))
        return f"  [*** JACKPOT SAT {dt:5.2f}s ***] REAL_K37 n_eq={n_eq} s={seed:2d} [nv={cnf.nv}] -> {out}!!"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] REAL_K37 n_eq={n_eq} s={seed:2d} [nv={cnf.nv}]"

if __name__ == "__main__":
    print("=== WAVE 5B-5: STEPWISE `A[5]`, `A[4,5]`, `A[3,4,5]` REAL-`K37` STITCH (A'[6..9] FREE!) ===", flush=True)
    jobs = (
        [(1, s, 20) for s in range(1, 7)] +
        [(2, s, 25) for s in range(1, 9)] +
        [(3, s, 30) for s in range(1, 13)]
    )
    with ProcessPoolExecutor(max_workers=26) as ex:
        for r in ex.map(solve_stepwise, jobs):
            if "SAT" in r or "UNSAT" in r: print(r, flush=True)
    print("DONE!", flush=True)
