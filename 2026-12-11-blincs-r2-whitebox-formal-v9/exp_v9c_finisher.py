#!/usr/bin/env python3
"""Study V9C: Final razor-focused 8-job finisher (native b3sum + as_completed)."""
import concurrent.futures, os, sys
sys.path.insert(0, os.path.expanduser("~/exp_v9b"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import exp_v9b_diff128 as v9b
import exp3_drat_xu_clustering as e3
import blake3_arx_sat as b3

def build_quad_coll(num_hr: int, bound: int):
    cnf, state, msg, weights = e3.build_exact_diff_cnf(
        active_words=list(range(16)), fixed_words=[], start_hr=0, num_hr=num_hr, bound=bound)
    for i in range(4):
        for bit in range(32):
            cnf.eq(state[i][bit], state[i + 8][bit])
    return cnf

def build_diff_outzero256(bound: int):
    cnf = b3.CNF()
    state = [cnf.new_word() for _ in range(16)]
    cnf.add(*(state[0] + state[4] + state[8] + state[12]))
    hr_w = []
    for step_idx in range(2):
        w_this = []
        step = e3.DIAGS if (step_idx & 1) == 1 else e3.COLS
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
    for i in range(8):
        for bit in range(32):
            cnf.eq(state[i][bit], state[i + 8][bit])
    cnf.add_at_most([v for ws in hr_w for v in ws], bound)
    return cnf

def run_v9c(job):
    import subprocess, tempfile, time
    kind, lbl, params, b, solve_to, drat_to = job
    if kind == "diff_r0":
        cnf = v9b.build_diff_r0_m0(params[0], b, lb_r0=37)
    elif kind == "outzero":
        cnf = build_diff_outzero256(b)
    elif kind == "quad":
        cnf = build_quad_coll(params[0], b)
    else:
        cnf = v9b.build_lin_sym(4, False, b, lb3=6, folded_out=False)
    tag = f"{lbl}_b{b}"
    with tempfile.TemporaryDirectory(prefix=f"v9c_{tag}_") as td:
        cnf_path = os.path.join(td, f"{tag}.cnf")
        drat_path = os.path.join(td, f"{tag}.drat")
        cnf.write_dimacs(cnf_path)
        c_sha, c_b3, c_sz = v9b.dual_hashes_fast(cnf_path)
        t0 = time.monotonic()
        try:
            proc = subprocess.run([v9b.SOLVER, "-q", cnf_path, drat_path],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=solve_to)
            dt_solve = time.monotonic() - t0
        except subprocess.TimeoutExpired:
            return (lbl, b, "TIMEOUT", float(solve_to), 0.0, c_sha, c_b3, "", "", c_sz, 0)
        if proc.returncode == 10:
            return (lbl, b, "SAT", dt_solve, 0.0, c_sha, c_b3, "", "", c_sz, 0)
        if proc.returncode != 20:
            return (lbl, b, f"ERR({proc.returncode})", dt_solve, 0.0, c_sha, c_b3, "", "", c_sz, 0)
        t1 = time.monotonic()
        try:
            dv = subprocess.run([v9b.DRAT, cnf_path, drat_path, "-t", str(int(drat_to))],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=drat_to + 30)
            dt_drat = time.monotonic() - t1
            ok = ("s VERIFIED" in dv.stdout)
            status = "UNSAT_VERIFIED" if ok else "DRAT_FAIL"
        except subprocess.TimeoutExpired:
            dt_drat = float(drat_to)
            status = "UNSAT_DRAT_TO"
        d_sha, d_b3, d_sz = v9b.dual_hashes_fast(drat_path) if status == "UNSAT_VERIFIED" else ("", "", 0)
        return (lbl, b, status, dt_solve, dt_drat, c_sha, c_b3, d_sha, d_b3, c_sz, d_sz)

def main():
    jobs = [
        ("outzero", "D_outZero256_HR2_m0_sym", (), 15, 300, 300),
        ("diff_r0", "D_R0R1_HR4_m0", (4,), 57, 1000, 1000),
        ("diff_r0", "D_R0R1_HR4_m0", (4,), 58, 1200, 1200),
        ("diff_r0", "D_R0R1_HR4_m0", (4,), 59, 1200, 1200),
        ("quad",    "QuadColl_HR3", (3,), 20, 900, 900),
        ("quad",    "QuadColl_HR4", (4,), 20, 900, 900),
        ("quad",    "QuadColl_HR4", (4,), 22, 900, 900),
        ("lin0",    "W_free_HR4_m0_sym", (), 18, 1200, 1200),
    ]
    log_path = os.path.expanduser("~/exp_v9b/exp_v9c_results.log")
    with open(log_path, "w", buffering=1) as lf:
        hdr = f"=== STUDY V9C FINISHER: {len(jobs)} JOBS ON x86-workhorse ==="
        print(hdr, flush=True); lf.write(hdr + "\n")
        with concurrent.futures.ProcessPoolExecutor(max_workers=8) as ex:
            futs = [ex.submit(run_v9c, j) for j in jobs]
            for fut in concurrent.futures.as_completed(futs):
                lbl, b, st, ts, td, cs, cb, ds, db, csz, dsz = fut.result()
                line = f"  {lbl:24s} b={b:2d} | {st:14s} | solve={ts:6.1f}s drat={td:6.1f}s | cnf_sha256={cs[:16]} cnf_b3={cb[:16]} | drat_sha256={ds[:16] or '-':16s} drat_b3={db[:16] or '-':16s}"
                print(line, flush=True); lf.write(line + "\n")

if __name__ == "__main__":
    main()
