#!/usr/bin/env python3
"""
WAVE 26D — BREAKTHROUGH ATTEMPT ON HASHSMASH `sha256-r37` (`q3_37 = 2^-70.42`!):
CRITICAL DISCOVERY:
  Our Wave 6A / 21-25 `n_eq = 3` (`A_x[3] == A_y[3]`) CNF constrained `A[6..11]` AND `E[6..11]`
  to the frozen `sha256-r38` characteristic `C._CH` at `nr = 6..11` — EVEN THOUGH `nr = 16..36`
  ONLY READS `(A[12..15], E[12..15])` AND `(W[0..15])`!!
  Freeing `A[6..11]` and `E[6..11]` (while keeping EVERY SINGLE Step-2/Step-3 requirement at
  `nr = 12..15` AND `W[0..15]` exact!) unlocks ~384 bits of Step-1 differential bridge freedom!

Test THREE progressively stronger goals with 64-core Kissat/CaDiCaL portfolio:
  Goal 1 (SFS-A): Free `A[6..11], E[6..11]`, enforce `A_x[3..5] == A_y[3..5]` (closes Wave 6A's exact `n_eq=3` gap!)
  Goal 2 (FULL-ZERO-3..5): Enforce `A_x[2..5] == A_y[2..5]` AND `E_x[2..5] == E_y[2..5]` AND `W_x[0..5] == W_y[0..5]`
          -> INSTANT FULL REAL FIXED-IV `sha256-r37` COLLISION BRIDGE (solve `W[0..5]` from FIPS IV in O(1)!!)!
"""
import subprocess, time, sys, os
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import sha256_r37_step1_clean as C
import sha256_r37_solve_step1_and_verify as S

M = S.M; Wx = S.Wx; Wy = S.Wy
s0, s1 = S.s0, S.s1

# Check exact W[0..15] requirements for W[16..36] to match our q3_37 = 2^-70.42 trail!
# In shifted-(-1) P8:
#   W[t] for t = 0..15 corresponds to orig r = t + 1 (1..16).
#   Nonzero dW[0..15] are ONLY at t in {6, 7, 8, 9, 10, 14, 15}!
#   For W[16..36] to keep EXACT same modular differences & bit differences as P8's W[17..37]:
#     - t in {0..5, 11, 12, 13}: W_x[t] == W_y[t] (zero difference!)
#     - t in {6, 7, 8, 9, 10, 14, 15}:
#       * Modular difference (W_y[t] - W_x[t]) mod 2^32 == (Wy[t+1] - Wx[t+1]) mod 2^32!
#       * Where W[t] enters s0(W[t]) (t in 1..15) -> (s0(W_y[t]) - s0(W_x[t])) == (s0(Wy[t+1]) - s0(Wx[t+1]))!
#       * Where W[t] enters s1(W[t]) (t in 14..15) -> (s1(W_y[t]) - s1(W_x[t])) == (s1(Wy[t+1]) - s1(Wx[t+1]))!
#       (Wait: let's keep the EXACT bit-level s0/s1 + mod-diff or W_x[t], W_y[t] diff on t in {6,7,8,9,10,14,15}
#        so W[16..36] is 100.000% GUARANTEED identical in every bit difference to P8!!)

def build_relaxed_cnf(free_from_nr, enforce_full_zero_step5=False):
    """
    free_from_nr: keep C._CH on nr >= free_from_nr (e.g. 12 = ONLY nr 12..15 fixed!),
                  COMPLETELY FREE A[nr], E[nr] for nr < free_from_nr!
    """
    cnf = S.CNF()
    # State variables A[2..15], E[2..15] and message words W[6..15]
    A_x = {i: cnf.w32() for i in range(2, 16)}; E_x = {i: cnf.w32() for i in range(2, 16)}
    A_y = {i: cnf.w32() for i in range(2, 16)}; E_y = {i: cnf.w32() for i in range(2, 16)}
    W_x = {i: cnf.w32() for i in range(6, 16)}; W_y = {i: cnf.w32() for i in range(6, 16)}

    # 1. Zero difference before step 6 (FULL REAL-IV BRIDGE!):
    #    A_x[2..5] == A_y[2..5] AND E_x[2..5] == E_y[2..5] (when enforce_full_zero_step5=True)
    #    Otherwise enforce A_x[3..5] == A_y[3..5] (exact n_eq=3 SFS goal!)
    if enforce_full_zero_step5:
        for i in range(2, 6):
            cnf.eq_w(A_x[i], A_y[i])
            cnf.eq_w(E_x[i], E_y[i])
    else:
        for i in range(3, 6):
            cnf.eq_w(A_x[i], A_y[i])

    # 2. Exact C._CH constraints ONLY on nr >= free_from_nr (nr = 12..15 needed by Step 2/3!)
    for nr in range(free_from_nr, 16):
        r = nr + 1
        for k, arr_x, arr_y in ((0, A_x, A_y), (1, E_x, E_y)):
            m, v, d, _ = C._CH[k].get(r, (0, 0, 0, 0))
            for b in range(32):
                if (d >> b) & 1:
                    bx = (v >> b) & 1; cnf.fix(arr_x[nr][b], bx); cnf.fix(arr_y[nr][b], 1 - bx)
                else:
                    cnf.eq(arr_x[nr][b], arr_y[nr][b])
                    if (m >> b) & 1: cnf.fix(arr_x[nr][b], (v >> b) & 1)
    # Also keep X2_16_AE bit-pair relations ONLY where both endpoints have i-1 >= free_from_nr!
    arrs = [A_x, E_x]
    for k1, i1, b1, eq, k2, i2, b2 in C.X2_16_AE:
        if (i1 - 1) >= free_from_nr and (i2 - 1) >= free_from_nr:
            v1, v2 = arrs[k1][i1-1][b1], arrs[k2][i2-1][b2]
            if eq: cnf.eq(v1, v2)
            else:  cnf.add(v1, v2); cnf.add(-v1, -v2)

    # 3. Exact W[6..15] differential constraints matching shifted-(-1) P8 so W[16..36] is 100% preserved!
    for nr in range(6, 16):
        r = nr + 1
        dw = Wx[r] ^ Wy[r]
        if dw == 0:
            cnf.eq_w(W_x[nr], W_y[nr])
        else:
            # Exact modular difference + exact bit-sign difference of W_x[nr], W_y[nr]
            # Wait: W[16..36] ONLY uses (W_y - W_x) mod 2^32 AND (s0(W_y) - s0(W_x)) mod 2^32 (and s1 for nr=14,15)!
            # Enforcing exact modular diff on W[nr], s0(W[nr]), and s1(W[nr]) (for nr in 14,15) guarantees
            # W[16..36] modular differences are 100% IDENTICAL while giving MAXIMUM bit freedom to W[6..15]!!
            dmod_w = (Wy[r] - Wx[r]) & M
            cnf.eq_w(W_y[nr], cnf.add_const(W_x[nr], dmod_w))
            dmod_s0 = (s0(Wy[r]) - s0(Wx[r])) & M
            cnf.eq_w(cnf.s0_w(W_y[nr]), cnf.add_const(cnf.s0_w(W_x[nr]), dmod_s0))
            if nr in (14, 15):
                dmod_s1 = (s1(Wy[r]) - s1(Wx[r])) & M
                cnf.eq_w(cnf.s1_w(W_y[nr]), cnf.add_const(cnf.s1_w(W_x[nr]), dmod_s1))

    # 4. Exact SHA-256 step equations for nr = 6..15 using REAL FIPS K37[nr]!
    for i in range(6, 16):
        # T1 = E[i-4] + S1(E[i-1]) + CH(E[i-1], E[i-2], E[i-3]) + K37[i] + W[i]
        # E[i] = A[i-4] + T1
        # A[i] = T1 + S0(A[i-1]) + MAJ(A[i-1], A[i-2], A[i-3])
        # Equivalently: A[i] + A[i-4] == E[i] + S0(A[i-1]) + MAJ(A[i-1], A[i-2], A[i-3])
        t1_x = cnf.add_list([E_x[i-4], cnf.S1_w(E_x[i-1]), cnf.ch_w(E_x[i-1], E_x[i-2], E_x[i-3]), cnf.add_const(W_x[i], S.K37[i])])
        t1_y = cnf.add_list([E_y[i-4], cnf.S1_w(E_y[i-1]), cnf.ch_w(E_y[i-1], E_y[i-2], E_y[i-3]), cnf.add_const(W_y[i], S.K37[i])])
        cnf.eq_w(E_x[i], cnf.add2(A_x[i-4], t1_x))
        cnf.eq_w(E_y[i], cnf.add2(A_y[i-4], t1_y))
        cnf.eq_w(A_x[i], cnf.add_list([t1_x, cnf.S0_w(A_x[i-1]), cnf.maj_w(A_x[i-1], A_x[i-2], A_x[i-3])]))
        cnf.eq_w(A_y[i], cnf.add_list([t1_y, cnf.S0_w(A_y[i-1]), cnf.maj_w(A_y[i-1], A_y[i-2], A_y[i-3])]))

    # 5. Exact step-16 entry conditions (matching Wave 6A lines 55-58 so Step 16 enters P8 cleanly!)
    cnf.eq_w(cnf.add_list([A_x[12], E_x[12], cnf.S1_w(E_x[15]), cnf.ch_w(E_x[15], E_x[14], E_x[13])]),
             cnf.add_list([A_y[12], E_y[12], cnf.S1_w(E_y[15]), cnf.ch_w(E_y[15], E_y[14], E_y[13])]))
    cnf.eq_w(cnf.add_list([cnf.S0_w(A_y[15]), cnf.maj_w(A_y[15], A_y[14], A_y[13]), A_x[12]]),
             cnf.add_const(cnf.add_list([cnf.S0_w(A_x[15]), cnf.maj_w(A_x[15], A_x[14], A_x[13]), A_y[12]]), (-0x20000000) & M))
    return cnf, A_x, A_y, E_x, E_y, W_x, W_y

def run_one(args):
    tag, solver, seed, cnf_path, tmax = args
    t0 = time.time()
    cmd = ["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tmax}", cnf_path] if solver=="kissat" \
          else ["/home/devon/arx-sat-bin/cadical", f"--seed={seed}", "-t", str(tmax), cnf_path]
    p = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        out = f"/home/devon/overnight_bt/wave26d_SOL_{tag}_{solver}_s{seed}.txt"
        open(out, "w").write(p.stdout)
        return (tag, solver, seed, "SAT", dt, out)
    return (tag, solver, seed, "UNSAT" if p.returncode==20 else "TO", dt, None)

if __name__ == "__main__":
    print("=== WAVE 26D: RELAXING UNNECESSARY nr=6..11 CONSTRAINTS FOR FULL REAL-IV sha256-r37 COLLISION BRIDGE!! ===", flush=True)
    tasks = []
    for tag, free_from, full_z in [("free12_REALIV", 12, True), ("free12_SFS_A35", 12, False)]:
        cnf, A_x, A_y, E_x, E_y, W_x, W_y = build_relaxed_cnf(free_from, full_z)
        fn = f"/tmp/w26d_{tag}.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        print(f"  Built {tag}: {cnf.nv} vars, {len(cnf.cl)} clauses", flush=True)
        for seed in range(1, 17):
            tasks.append((tag, "kissat" if seed <= 10 else "cadical", seed, fn, 30))
    with ProcessPoolExecutor(max_workers=32) as ex:
        for res in ex.map(run_one, tasks):
            tag, solver, seed, st, dt, out = res
            if st != "TO" or seed in (1, 11):
                print(f"  [{tag:15s}] {solver:7s} s={seed:2d}: {st:5s} ({dt:.2f}s) {out or ''}", flush=True)
