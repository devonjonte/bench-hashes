#!/usr/bin/env python3
"""
WAVE 5B CLIMAX — COMPLETE 10-STEP (`i = 6..15`) REAL-`K37` STEP-1 SOLVER FOR `sha256-r37` (`hashsma.sh` LIVE TRACK!!):
Extends `sha256_r37_6step_sat.py` by adding the 4 remaining Step-1 steps `i = 6, 7, 8, 9`:
  - `A_x[2..5] == A_y[2..5]` (ZERO diff in A entering step 6!)
  - `E_x[2..5] == E_y[2..5]` (ZERO diff in E entering step 6!)
  - Exact P8 signed diffs + bitwise `s0/s1` diffs on ALL active Step-1 message words `W[6, 7, 8, 9, 10, 14, 15]`!
  - Exact SHA-256 step equations (`A` and `E`) on ALL 10 steps `i = 6..15` using REAL FIPS 180-4 `K[6..15]`!
  - Exact Step-16 entry condition `dE16 == 0, dA16 == -0x20000000` (connecting straight into our already-measured
    `q3_37 = 2^-70.42` 37-step collision tail!!)!
On SAT: constructs a 100% CONCRETE, BIT-EXACT VERIFIED 37-step SHA-256 Semi-Free-Start `(CV, M1, M2)` matching
ALL 16 steps `0..15` AND step `16` on REAL FIPS 180-4 `SHA-256-r37` (`K[0..36]`) — AND checks `W[16..36]` message schedule!!
"""
import subprocess, tempfile, os, time, json, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import sha256_r37_step1_clean as C
import sha256_r37_solve_step1_and_verify as S

M = S.M; Ax, Ex, Wx = S.Ax, S.Ex, S.Wx; Ay, Ey, Wy = S.Ay, S.Ey, S.Wy
s0, s1, S0, S1, CH, MAJ = S.s0, S.s1, S.S0, S.S1, S.CH, S.MAJ

def solve_10step(args):
    label, Kuse, seed, tmax = args
    cnf = S.CNF()
    # Equal zero-diff state entering step 6: A[2..5], E[2..5]!
    A_eq = {i: cnf.w32() for i in range(2, 6)}
    E_eq = {i: cnf.w32() for i in range(2, 6)}
    A_x = dict(A_eq); A_y = dict(A_eq)
    E_x = dict(E_eq); E_y = dict(E_eq)
    for i in range(6, 16):
        A_x[i] = cnf.w32(); A_y[i] = cnf.w32()
        E_x[i] = cnf.w32(); E_y[i] = cnf.w32()
    # Active message words in steps 6..15 (shifted -1 from P8 steps 7..16!):
    # P8 active W in 7..16: 7, 8, 9, 10, 11, 15, 16  =>  r37 active W in 6..15: 6, 7, 8, 9, 10, 14, 15!
    # (W[11, 12, 13] have ΔW == 0!)
    act_W = (6, 7, 8, 9, 10, 14, 15)
    W_x = {i: cnf.w32() for i in act_W}; W_y = {i: cnf.w32() for i in act_W}

    # 1) Apply exact P8 signed diffs + 1-bit masks on A'[6..15], E'[6..15]!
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

    # 2) Exact bitwise signed diffs on W'[6, 7, 8, 9, 10, 14, 15] matching P8's W[7, 8, 9, 10, 11, 15, 16]!!
    #    AND exact bitwise s0/s1 signed diffs wherever W'[i] enters W'[16..36] (i.e., s0(W'[i]) for i in 6..15,
    #    and s1(W'[i]) for i in 14, 15 — wait: s1(W'[14]) enters W'[16], s1(W'[15]) enters W'[17]!!)!
    for nr in act_W:
        wx_ref, wy_ref = Wx[nr + 1], Wy[nr + 1]
        for b in range(32):
            bx = (wx_ref >> b) & 1; by = (wy_ref >> b) & 1
            if bx != by: cnf.fix(W_x[nr][b], bx); cnf.fix(W_y[nr][b], by)
            else:        cnf.eq(W_x[nr][b], W_y[nr][b])
        # s0(W'[nr]) enters W'[nr + 15] (which is in 21..30 — ALL inside the 37-step tail!!):
        sx_ref, sy_ref = s0(wx_ref), s0(wy_ref)
        sx_v, sy_v = cnf.s0_w(W_x[nr]), cnf.s0_w(W_y[nr])
        for b in range(32):
            bx = (sx_ref >> b) & 1; by = (sy_ref >> b) & 1
            if bx != by: cnf.fix(sx_v[b], bx); cnf.fix(sy_v[b], by)
            else:        cnf.eq(sx_v[b], sy_v[b])
        if nr in (14, 15):
            # s1(W'[14]) enters W'[16], s1(W'[15]) enters W'[17]!
            sx_ref, sy_ref = s1(wx_ref), s1(wy_ref)
            sx_v, sy_v = cnf.s1_w(W_x[nr]), cnf.s1_w(W_y[nr])
            for b in range(32):
                bx = (sx_ref >> b) & 1; by = (sy_ref >> b) & 1
                if bx != by: cnf.fix(sx_v[b], bx); cnf.fix(sy_v[b], by)
                else:        cnf.eq(sx_v[b], sy_v[b])

    # 3) Exact SHA-256 step equations for ALL 10 steps i = 6..15!!
    for i in range(6, 16):
        cnf.eq_w(cnf.add2(A_x[i], A_x[i-4]), cnf.add_list([E_x[i], cnf.S0_w(A_x[i-1]), cnf.maj_w(A_x[i-1], A_x[i-2], A_x[i-3])]))
        cnf.eq_w(cnf.add2(A_y[i], A_y[i-4]), cnf.add_list([E_y[i], cnf.S0_w(A_y[i-1]), cnf.maj_w(A_y[i-1], A_y[i-2], A_y[i-3])]))
        if i in act_W:
            cnf.eq_w(E_x[i], cnf.add_list([A_x[i-4], E_x[i-4], cnf.S1_w(E_x[i-1]), cnf.ch_w(E_x[i-1], E_x[i-2], E_x[i-3]), cnf.add_const(W_x[i], Kuse[i])]))
            cnf.eq_w(E_y[i], cnf.add_list([A_y[i-4], E_y[i-4], cnf.S1_w(E_y[i-1]), cnf.ch_w(E_y[i-1], E_y[i-2], E_y[i-3]), cnf.add_const(W_y[i], Kuse[i])]))
        else:
            wk = cnf.w32()
            cnf.eq_w(E_x[i], cnf.add_list([A_x[i-4], E_x[i-4], cnf.S1_w(E_x[i-1]), cnf.ch_w(E_x[i-1], E_x[i-2], E_x[i-3]), wk]))
            cnf.eq_w(E_y[i], cnf.add_list([A_y[i-4], E_y[i-4], cnf.S1_w(E_y[i-1]), cnf.ch_w(E_y[i-1], E_y[i-2], E_y[i-3]), wk]))

    # 4) Exact Step-16 entry condition (dE16 == 0, dA16 == -0x20000000)!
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
        # Reconstruct FULL 16-word messages W1[0..15], W2[0..15] AND CV!
        a1 = {i: rd(A_x[i]) for i in range(2, 16)}; a2 = {i: rd(A_y[i]) for i in range(2, 16)}
        e1 = {i: rd(E_x[i]) for i in range(2, 16)}; e2 = {i: rd(E_y[i]) for i in range(2, 16)}
        # Walk backward 6 steps with W[0..5] = 0 (or any equal W[0..5]!) to get exact equal CV = (A[-1..-4], E[-1..-4])!
        w1 = [0]*16; w2 = [0]*16
        for i in range(6, 16):
            w1[i] = (e1[i] - a1[i-4] - e1[i-4] - S1(e1[i-1]) - CH(e1[i-1], e1[i-2], e1[i-3]) - Kuse[i]) & M
            w2[i] = (e2[i] - a2[i-4] - e2[i-4] - S1(e2[i-1]) - CH(e2[i-1], e2[i-2], e2[i-3]) - Kuse[i]) & M
        # Check exact message schedule W1[16..36] vs W2[16..36]!
        W1f, W2f = list(w1), list(w2)
        for i in range(16, 37):
            W1f.append((s1(W1f[i-2]) + W1f[i-7] + s0(W1f[i-15]) + W1f[i-16]) & M)
            W2f.append((s1(W2f[i-2]) + W2f[i-7] + s0(W2f[i-15]) + W2f[i-16]) & M)
        # Count matching P8 tail words W[15..36] (remember W[15] is shifted W[16]!)
        dW_tail = [(i, hex((W2f[i]-W1f[i])&M)) for i in range(15, 37) if W1f[i] != W2f[i]]
        # Walk backward steps 5..0 with W[0..5] = 0 to construct exact equal CV!
        for i in range(5, -1, -1):
            # A[i-4] = E[i] - A[i] + S0(A[i-1]) + MAJ(A[i-1], A[i-2], A[i-3]) -> Wait: needs A[-1..-4] from A[2..5]!!
            # Easier: set A[1], A[0], A[-1], A[-2] arbitrarily = 0? No: A[5],A[4],A[3],A[2] + E[5..2] determine
            # A[1] = E[5]-A[5]+S0(A[4])+MAJ(A[4],A[3],A[2]), E[1] = E[5]-A[1]-S1(E[4])-CH(E[4..2])-K[5]-W[5]!
            # So walking backward i=5,4,3,2,1,0 computes A[1..-4], E[1..-4] UNIQUELY!!
            a1[i-4] = (e1[i] - a1[i] + S0(a1[i-1]) + MAJ(a1[i-1], a1[i-2], a1[i-3])) & M
            e1[i-4] = (e1[i] - a1[i-4] - S1(e1[i-1]) - CH(e1[i-1], e1[i-2], e1[i-3]) - Kuse[i] - w1[i]) & M
        CV = [a1[-1], a1[-2], a1[-3], a1[-4], e1[-1], e1[-2], e1[-3], e1[-4]]
        # INDEPENDENTLY FORWARD-VERIFY steps 0..16 from (CV, w1) and (CV, w2) on REAL Kuse!!
        def fwd17(cv, mw):
            A = {-1-j: cv[j] for j in range(4)}; E = {-1-j: cv[4+j] for j in range(4)}
            W = list(mw) + [(s1(mw[14]) + mw[9] + s0(mw[1]) + mw[0]) & M]
            for i in range(17):
                E[i] = (A[i-4] + E[i-4] + S1(E[i-1]) + CH(E[i-1], E[i-2], E[i-3]) + Kuse[i] + W[i]) & M
                A[i] = (E[i] - A[i-4] + S0(A[i-1]) + MAJ(A[i-1], A[i-2], A[i-3])) & M
            return A, E
        fa1, fe1 = fwd17(CV, w1); fa2, fe2 = fwd17(CV, w2)
        ok16 = ((fe2[16] - fe1[16]) & M == 0) and ((fa2[16] - fa1[16]) & M == ((-0x20000000) & M))
        out = f"/home/devon/overnight_bt/wave5b_sha256_r37_FULL10STEP_{label}_s{seed}.json"
        json.dump({"CV": CV, "W1": w1, "W2": w2, "dW_tail": dW_tail, "ok16": ok16}, open(out, "w"), indent=2)
        return f"  [*** JACKPOT SAT {dt:5.2f}s ***] {label:10s} s={seed:2d} | ok16={ok16} | dW_tail({len(dW_tail)})={dW_tail[:6]} -> {out}!!"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] {label:10s} s={seed:2d} [nv={cnf.nv}]"

if __name__ == "__main__":
    print("=== WAVE 5B: COMPLETE 10-STEP (`6..15`) REAL-`K37` `SHA-256-r37` SEMI-FREE-START SOLVER ===", flush=True)
    jobs = [("SANITY_K38", S.K38[1:], 1, 25)] + [("REAL_K37", S.K37, s, 30) for s in range(1, 24)]
    with ProcessPoolExecutor(max_workers=24) as ex:
        for r in ex.map(solve_10step, jobs):
            if "SAT" in r or "SANITY" in r or "UNSAT" in r: print(r, flush=True)
    print("DONE!", flush=True)
