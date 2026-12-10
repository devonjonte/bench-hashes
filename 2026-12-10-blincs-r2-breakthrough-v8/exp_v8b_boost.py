#!/usr/bin/env python3
"""
Study V8-Part2: Symmetry-Broken + Sub-Block Cutting-Plane DRAT Proofs Pushing
Full-7-Round (HR=14) BLAKE3f Linear & Differential Bounds Past 128 Bits!
Soundness:
  1. 4-fold cyclic column symmetry of BLAKE3f's (COLS, DIAGS) round permutation:
     rotating columns j -> (j+1) mod 4 is an exact automorphism of both m=0 and
     unconstrained-mask mAny (and of folded output s[i]==s[i+8] for i=0..7!).
     Hence WLOG Column 0 ({s[0], s[4], s[8], s[12]}) is non-zero at HR=0.
  2. Already DRAT-certified sub-block lower bounds (Study V8-A):
     - D_free(HR=2, m0) >= 2 (drat 84ae1c48e6a3), D_free(HR=3, m0) >= 11 (7823e33dd229, 8c6439ade62c)
       => in any 4-HR trail of weight <= B: w(0) <= B-11, w(3) <= B-11, w(0..1) <= B-2, w(2..3) <= B-2!
     - W_free(HR=2, m0/mAny) >= 1 (5dc02fad0497, 6a76e292307d),
       W_free(HR=3, m0) >= 5 (686abf1a59f8, c2d67f8b8f00), W_free(HR=3, mAny) >= 7 (d7d30be15862, d0e91b23b061)
       => in any 4-HR trail of weight <= B: w(0) <= B-lb3, w(3) <= B-lb3, w(0..1) <= B-1, w(2..3) <= B-1!
"""
import concurrent.futures, subprocess, sys
sys.path.insert(0, "/home/devon/exp_v5")
import exp3_drat_xu_clustering as e3
import blake3_arx_sat as b3

SOLVER = "/home/devon/arx-sat-bin/kissat"
DRAT   = "/home/devon/arx-sat-bin/drat-trim"

def build_lin_sym(num_hr, with_msg, bound, lb3=None, folded_out=False, start_is_diag=False):
    cnf = b3.CNF()
    state = [cnf.new_word() for _ in range(16)]
    if folded_out:
        # Folded output y[0..7]: col-rot (j->(j+1)%4) preserves s[i]==s[i+8] for all i=0..7!
        # Enforce non-zero on output col 0 ({s[0], s[4]})!
        pass
    else:
        # WLOG col 0 active at input ({s[0], s[4], s[8], s[12]})!
        cnf.add(*(state[0] + state[4] + state[8] + state[12]))
    hr_w = []
    def branch(g_in, g1, g2):
        for i in range(32): cnf.xor2(g1[i], g2[i], g_in[i])
    for step_idx in range(num_hr):
        w_this = []
        is_diag = ((step_idx + (1 if start_is_diag else 0)) & 1) == 1
        step = e3.DIAGS if is_diag else e3.COLS
        for a, b, c, d in step:
            for r_d, r_b in ((16, 12), (8, 7)):
                ba, bp = cnf.new_word(), cnf.new_word(); branch(state[b], ba, bp)
                t1 = cnf.add2_lin_exact(state[a], ba, w_this)
                a1 = cnf.add2_lin_exact(t1, cnf.new_word(), w_this) if with_msg else t1
                ax, ap = state[d], cnf.new_word(); branch(a1, ax, ap); state[a] = ap
                d1 = cnf.ror(state[d], r_d)
                da, dp = cnf.new_word(), cnf.new_word(); branch(d1, da, dp); state[d] = dp
                c1 = cnf.add2_lin_exact(state[c], da, w_this)
                cx, cp = bp, cnf.new_word(); branch(c1, cx, cp); state[c] = cp
                state[b] = cnf.ror(bp, r_b)
        hr_w.append(w_this)
    if folded_out:
        for i in range(8):
            for bit in range(32): cnf.eq(state[i][bit], state[i+8][bit])
        # WLOG col 0 active on folded output y[0], y[4]!
        cnf.add(*(state[0] + state[4]))
    all_w = [v for ws in hr_w for v in ws]
    cnf.add_at_most(all_w, bound)
    if num_hr == 4 and lb3 is not None and bound >= lb3:
        # Sound cutting planes from DRAT-proven W_free(HR=3) >= lb3 & W_free(HR=2) >= 1
        cnf.add_at_most(hr_w[0], bound - lb3)
        cnf.add_at_most(hr_w[3], bound - lb3)
        cnf.add_at_most(hr_w[0] + hr_w[1], bound - 1)
        cnf.add_at_most(hr_w[2] + hr_w[3], bound - 1)
    return cnf

def build_diff_sym(num_hr, bound, lb3=11):
    cnf = b3.CNF()
    state = [cnf.new_word() for _ in range(16)]
    # WLOG col 0 active at input ({s[0], s[4], s[8], s[12]})!
    cnf.add(*(state[0] + state[4] + state[8] + state[12]))
    hr_w = []
    for step_idx in range(num_hr):
        w_this = []
        step = e3.DIAGS if (step_idx & 1) else e3.COLS
        for a, b, c, d in step:
            state[a] = cnf.add2_diff_exact(state[a], state[b], w_this)
            state[d] = cnf.ror(cnf.xor2_word(state[d], state[a]), 16)
            state[c] = cnf.add2_diff_exact(state[c], state[d], w_this)
            state[b] = cnf.ror(cnf.xor2_word(state[b], state[c]), 12)
            state[a] = cnf.add2_diff_exact(state[a], state[b], w_this)
            state[d] = cnf.ror(cnf.xor2_word(state[d], state[a]), 8)
            state[c] = cnf.add2_diff_exact(state[c], state[d], w_this)
            state[b] = cnf.ror(cnf.xor2_word(state[b], state[c]), 7)
        hr_w.append(w_this)
    all_w = [v for ws in hr_w for v in ws]
    cnf.add_at_most(all_w, bound)
    if num_hr == 4 and bound >= lb3:
        cnf.add_at_most(hr_w[0], bound - lb3)
        cnf.add_at_most(hr_w[3], bound - lb3)
        cnf.add_at_most(hr_w[0] + hr_w[1], bound - 2)
        cnf.add_at_most(hr_w[2] + hr_w[3], bound - 2)
    return cnf

def run_job(job):
    kind, lbl, params, b, tout = job
    if kind == "lin":
        nhr, wmsg, lb3, fout, sdiag = params
        cnf = build_lin_sym(nhr, wmsg, b, lb3=lb3, folded_out=fout, start_is_diag=sdiag)
    else:
        nhr, lb3 = params
        cnf = build_diff_sym(nhr, b, lb3=lb3)
    try:
        st, dt, _, csha, dsha = e3.solve_with_drat(cnf, SOLVER, DRAT, verify_drat=True, timeout_s=tout)
    except subprocess.TimeoutExpired:
        return (lbl, b, "DRAT_TO", float(tout), "", None)
    return (lbl, b, st, dt, csha, dsha)

def main():
    jobs = []
    # Tighten HR=3 exact thresholds first (fast!)
    for b in (5,): jobs.append(("lin", "W_free_HR3_m0_sym", (3, False, None, False, False), b, 60))
    for b in (7,): jobs.append(("lin", "W_free_HR3_mAny_sym", (3, True, None, False, False), b, 60))
    for b in (11,): jobs.append(("diff", "D_free_HR3_m0_sym", (3, 11), b, 60))
    # Tighten W_outFold_HR2 (folded output boundary!)
    for b in (11, 12, 13, 14):
        jobs.append(("lin", "W_outFold_HR2_m0_sym", (2, False, None, True, False), b, 150))
        jobs.append(("lin", "W_outFold_HR2_mAny_sym", (2, True, None, True, False), b, 150))
    # Push W_free_HR4 (need >= 18 for W_14 >= 65 => cor^2 <= 2^-130!)
    for b in (14, 16, 18, 20, 22):
        jobs.append(("lin", "W_free_HR4_m0_sym", (4, False, 5, False, False), b, 240))
        jobs.append(("lin", "W_free_HR4_mAny_sym", (4, True, 7, False, False), b, 240))
    # Push D_free_HR4_m0 (need >= 31 for D_14 = 37 + 3*31 = 130 > 128!)
    for b in (18, 20, 22, 24, 26, 28, 30, 32):
        jobs.append(("diff", "D_free_HR4_m0_sym", (4, 11), b, 240))

    print("=== STUDY V8-PART2: SYMMETRY-BROKEN + CUTTING-PLANE FULL-7-ROUND DRAT BOUNDS ===", flush=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=28) as ex:
        res = list(ex.map(run_job, jobs))
    for lbl, b, st, dt, csha, dsha in sorted(res):
        ds = dsha[:12] if dsha else "None"
        print(f"  {lbl:24s} b={b:2d} | {st:7s} | {dt:5.1f}s | cnf={csha[:12]} drat={ds}", flush=True)

if __name__ == "__main__":
    main()
