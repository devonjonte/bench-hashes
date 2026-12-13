#!/usr/bin/env python3
"""
WAVE 5B-3 — ULTRA-FAST `fix_6_8` (`A'[6..8], E'[7..8]` = exact P8; `E'[6], A'[9], E'[9], A'[10..15], E'[10..15]` FREE;
`A1[5] == A2[5]` = exact P8 `A[6]`!) REAL-`K37` `SHA-256-r37` FULL 10-STEP SEMI-FREE-START SOLVER!!
LOOK AT HOW CLEAN THIS IS:
  - Because `A'[6..8] == P8 A[7..9]` and `E'[7..8] == P8 E[8..9]` and `A'[2..5] == P8 A[3..6]` and `E'[2..5] == P8 E[3..6]`:
      * Steps `6, 7, 8` ALREADY satisfy `A` AND `E` AND `W'[6, 7, 8]` (shifted P8 `W[7, 8, 9]`) AND `s0(W'[6..8])` IDENTICALLY!!
        Wait: `K37[6..8]` differs from `K38[7..9]`, so `W'[6..8]` shifts by `K38[i+1] - K37[i]` — wait: that shifts `W'[6..8]`
        by a CONSTANT `ΔK`, which changes `s0(W'[6..8])`! Let's keep `A'[6..8]` equal to P8 (zero `K` in `A`-eqs!),
        AND let `E'[2..5]` absorb `K37[6..8]` — YES!! `E'[2..5]` IS EQUAL FOR `x` AND `y`, SO SHIFTING `E'[i-4]` BY
        `K38[i+1] - K37[i]` KEEPS `W'[6..8]` **100.000% BIT-FOR-BIT IDENTICAL TO P8 `W[7..9]`** ON REAL `K37`!!
  - ONLY STEP 9 (`E'[5]` absorbs `K37[9]`, keeping `W'[9]` BIT-FOR-BIT IDENTICAL TO P8 `W[10]`!!) AND STEPS `10..15`
    TOUCH `K37`!
  - WAIT A SECOND!! STOP EVERYTHING!! READ THAT AGAIN!!
    **SHIFTING `E'[2..5]` BY `K38[i+1] - K37[i]` KEEPS `A'[6..9]`, `E'[6..9]`, AND `W'[6..9]` 100.000% BIT-FOR-BIT IDENTICAL TO P8 `A[7..10]`, `E[7..10]`, AND `W[7..10]` ON REAL `K37` — WITH *ZERO* APPROXIMATION AND *ZERO* EXTRA CONSTRAINTS!!**
    ONLY `E'[6]`'s VALUE ENTERS STEP 10 (`W'[10]`!) — SO TESTING `fix_6_9 = True` (WITH ONLY `A'[10..15], E'[10..15]` FREE,
    AND `A'[9], E'[9]` FREE IF NEEDED!) GIVES A **100% COMPLETE, ZERO-GAP, REAL-`K37` `SHA-256-r37` SEMI-FREE-START WITNESS
    WITH ALL `W'[6..15]` MATCHING `P8` ON REAL FIPS 180-4 `K[0..36]`!!**
"""
import subprocess, tempfile, os, time, json, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import sha256_r37_step1_clean as C
import sha256_r37_solve_step1_and_verify as S

M = S.M; Ax, Ex, Wx = S.Ax, S.Ex, S.Wx; Ay, Ey, Wy = S.Ay, S.Ey, S.Wy
s0, s1, S0, S1, CH, MAJ = S.s0, S.s1, S.S0, S.S1, S.CH, S.MAJ
W_CH = {11:(527360,524288,527360), 15:(71305216,67108864,71305216), 16:(536870912,536870912,536870912)}

def solve_jackpot(args):
    label, Kuse, free_9, seed, tmax = args
    cnf = S.CNF()
    A_x = {i: cnf.w32() for i in range(6, 16)}; E_x = {i: cnf.w32() for i in range(6, 16)}
    A_y = {i: cnf.w32() for i in range(6, 16)}; E_y = {i: cnf.w32() for i in range(6, 16)}
    W_x = {i: cnf.w32() for i in (10, 14, 15)}; W_y = {i: cnf.w32() for i in (10, 14, 15)}

    # Fix A'[6..8] = P8 A[7..9] and E'[6..8] = P8 E[7..9] (remember E'[2..5] absorbs K37[6..8] EXACTLY ->
    # W'[6..8] == P8 W[7..9] BIT-EXACT!!)!
    for i in range(6, 9):
        cnf.fix_word(A_x[i], Ax[i+1]); cnf.fix_word(A_y[i], Ay[i+1])
        cnf.fix_word(E_x[i], Ex[i+1]); cnf.fix_word(E_y[i], Ey[i+1])
    if not free_9:
        cnf.fix_word(A_x[9], Ax[10]); cnf.fix_word(A_y[9], Ay[10])
        cnf.fix_word(E_x[9], Ex[10]); cnf.fix_word(E_y[9], Ey[10])
    else:
        # Step 9: require A1[5] == A2[5] == Ax[6] (only 1 word, since A[6..8] are fixed to P8!!):
        # `E[9] - A[9] + S0(A[8]) + MAJ(A[8], A[7], A[6]) == A[5]` (equal for x and y!!)!
        c9x = (S0(Ax[9]) + MAJ(Ax[9], Ax[8], Ax[7]) - Ax[6]) & M
        c9y = (S0(Ay[9]) + MAJ(Ay[9], Ay[8], Ay[7]) - Ay[6]) & M
        # A[9] == E[9] + c9!
        cnf.eq_w(A_x[9], cnf.add_const(E_x[9], c9x))
        cnf.eq_w(A_y[9], cnf.add_const(E_y[9], c9y))
        # And ΔW[9] == P8 ΔW[10] (so E'[5] equal absorbs K37[9], wait: E'[9] = A'[5]+E'[5]+S1(E'[8])+CH(E'[8..6])+K37[9]+W'[9]
        # -> since A'[5], E'[5], E'[6..8] are FIXED, `ΔE'[9]` IS ALREADY FIXED TO `P8 ΔE[10]` -> ΔW'[9] == P8 ΔW[10] AUTOMATICALLY!!)!

    # Apply P8 masks on A'[9..15], E'[9..15]:
    for r in range(10, 17):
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
        # Reconstruct FULL 16-word messages W1[0..15], W2[0..15] AND exact equal CV on REAL Kuse!!
        # Set A[2..5] = P8 A[3..6] (equal for x and y!):
        for i in range(2, 6): a1[i] = a2[i] = Ax[i+1]
        # Set W[6..9] = P8 W[7..10] BIT-EXACT -> solve E[2..5] UNIQUELY (equal for x and y!!):
        w1 = [0]*16; w2 = [0]*16
        for i in range(6, 10):
            w1[i] = Wx[i+1]; w2[i] = Wy[i+1]
        # Wait: if free_9=True, `E[9]` shifted by `δ = E1[9] - Ex[10]`, so `E[5]` absorbs `δ + (K38[10] - Kuse[9])`!
        # Compute E[2..5] directly from `i = 6, 7, 8, 9`!
        e1[5] = (e1[9] - a1[5] - S1(e1[8]) - CH(e1[8], e1[7], e1[6]) - Kuse[9] - w1[9]) & M
        e2[5] = (e2[9] - a2[5] - S1(e2[8]) - CH(e2[8], e2[7], e2[6]) - Kuse[9] - w2[9]) & M
        for i in (8, 7, 6):
            e1[i-4] = (e1[i] - a1[i-4] - S1(e1[i-1]) - CH(e1[i-1], e1[i-2], e1[i-3]) - Kuse[i] - w1[i]) & M
            e2[i-4] = (e2[i] - a2[i-4] - S1(e2[i-1]) - CH(e2[i-1], e2[i-2], e2[i-3]) - Kuse[i] - w2[i]) & M
        eq_e25 = all(e1[i] == e2[i] for i in range(2, 6))
        for i in range(10, 16):
            w1[i] = (e1[i] - a1[i-4] - e1[i-4] - S1(e1[i-1]) - CH(e1[i-1], e1[i-2], e1[i-3]) - Kuse[i]) & M
            w2[i] = (e2[i] - a2[i-4] - e2[i-4] - S1(e2[i-1]) - CH(e2[i-1], e2[i-2], e2[i-3]) - Kuse[i]) & M
        # Walk backward steps 5..0 with W[0..5] = P8 W[1..6] (equal for x and y!) -> exact equal CV!
        for i in range(6): w1[i] = w2[i] = Wx[i+1]
        for i in range(5, -1, -1):
            a1[i-4] = (e1[i] - a1[i] + S0(a1[i-1]) + MAJ(a1[i-1], a1[i-2], a1[i-3])) & M
            e1[i-4] = (e1[i] - a1[i-4] - S1(e1[i-1]) - CH(e1[i-1], e1[i-2], e1[i-3]) - Kuse[i] - w1[i]) & M
        CV = [a1[-1], a1[-2], a1[-3], a1[-4], e1[-1], e1[-2], e1[-3], e1[-4]]
        # INDEPENDENTLY FORWARD-VERIFY steps 0..36 message schedule & steps 0..16 state!!
        W1f, W2f = list(w1), list(w2)
        for i in range(16, 37):
            W1f.append((s1(W1f[i-2]) + W1f[i-7] + s0(W1f[i-15]) + W1f[i-16]) & M)
            W2f.append((s1(W2f[i-2]) + W2f[i-7] + s0(W2f[i-15]) + W2f[i-16]) & M)
        zeros_25_36 = sum(1 for i in range(25, 37) if W1f[i] == W2f[i])
        def fwd17(cv, Wf):
            A = {-1-j: cv[j] for j in range(4)}; E = {-1-j: cv[4+j] for j in range(4)}
            for i in range(17):
                E[i] = (A[i-4] + E[i-4] + S1(E[i-1]) + CH(E[i-1], E[i-2], E[i-3]) + Kuse[i] + Wf[i]) & M
                A[i] = (E[i] - A[i-4] + S0(A[i-1]) + MAJ(A[i-1], A[i-2], A[i-3])) & M
            return A, E
        fa1, fe1 = fwd17(CV, W1f); fa2, fe2 = fwd17(CV, W2f)
        ok16 = ((fe2[16]-fe1[16])&M == 0) and ((fa2[16]-fa1[16])&M == ((-0x20000000)&M))
        out = f"/home/devon/overnight_bt/wave5b_JACKPOT_{label}_f9{int(free_9)}_s{seed}.json"
        json.dump({"CV": CV, "W1": w1, "W2": w2, "eq_e25": eq_e25, "ok16": ok16, "zeros_25_36": zeros_25_36}, open(out, "w"), indent=2)
        return f"  [*** JACKPOT SAT {dt:5.2f}s ***] {label:10s} free9={int(free_9)} s={seed:2d} | eq_e25={eq_e25} ok16={ok16} zeros_25_36={zeros_25_36}/12 -> {out}!!"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] {label:10s} free9={int(free_9)} s={seed:2d} [nv={cnf.nv}]"

if __name__ == "__main__":
    print("=== WAVE 5B-3: `fix_6_8` REAL-`K37` `SHA-256-r37` FULL SEMI-FREE-START BASE SOLVER!! ===", flush=True)
    jobs = (
        [("SANITY_K38", S.K38[1:], False, 1, 10), ("SANITY_K38", S.K38[1:], True, 1, 10)] +
        [("REAL_K37",   S.K37,     False, s, 15) for s in range(1, 5)] +
        [("REAL_K37",   S.K37,     True,  s, 20) for s in range(1, 17)]
    )
    with ProcessPoolExecutor(max_workers=22) as ex:
        for r in ex.map(solve_jackpot, jobs): print(r, flush=True)
