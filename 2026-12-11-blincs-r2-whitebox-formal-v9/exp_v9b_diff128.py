#!/usr/bin/env python3
"""
Study V9B: Push Full-7-Round BLAKE3f Differential Bound D_14 Past 128 Bits!
Uses native b3sum + sha256sum (3+ GiB/s) and concurrent.futures.as_completed
(zero head-of-line blocking!).

Every cutting plane used is 100% sound and backed by existing drat-trim certs:
  - D_R0(0x4/0x8, HR=0..1) >= 37  (Study V6 b=36 UNSAT_VERIFIED)
  - D_free(m=0, HR=2)      >= 2   (Study V8 b=1  UNSAT_VERIFIED)
  - D_free(m=0, HR=3)      >= 12  (Study V8 b=11 UNSAT_VERIFIED)
  - W_free(mAny, HR=3)     >= 7   (Study V8 b=6  UNSAT_VERIFIED)
"""
import concurrent.futures
import hashlib
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, "/home/devon/exp_v5")
import exp3_drat_xu_clustering as e3
import blake3_arx_sat as b3

SOLVER = os.path.expanduser("~/arx-sat-bin/kissat")
DRAT = os.path.expanduser("~/arx-sat-bin/drat-trim")
B3SUM = os.path.expanduser("~/arx-sat-bin/b3sum")

def dual_hashes_fast(path: str):
    h_sha = hashlib.sha256()
    sz = 0
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h_sha.update(chunk)
            sz += len(chunk)
    b3_out = subprocess.check_output([B3SUM, "--no-names", path], text=True).strip()
    return h_sha.hexdigest(), b3_out, sz

def build_diff_r0_m0(num_hr: int, bound: int, lb_r0: int = 37):
    """Exact counter-only 0x4/0x8 (Δh=0, Δm=0, Δt[0..57] != 0) differential CNF for HR=0..num_hr-1."""
    cnf = b3.CNF()
    state = [cnf.new_word() for _ in range(16)]
    # Fixed zero input differences on words 0..11, 14, 15 and top 6 bits of word 13 (t < 2^58)
    for w in list(range(12)) + [14, 15]:
        for bit in range(32):
            cnf.add(-state[w][bit])
    for bit in range(26, 32):
        cnf.add(-state[13][bit])
    # Non-zero Δt in bits 0..57 (state[12][0..31] + state[13][0..25])
    cnf.add(*(state[12] + state[13][:26]))
    hr_w = []
    for step_idx in range(num_hr):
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
    all_w = [v for ws in hr_w for v in ws]
    cnf.add_at_most(all_w, bound)
    # Sound cutting plane: first 2 half-rounds (HR 0..1) have weight >= lb_r0 = 37 (drat-trim certified!)
    if num_hr >= 3 and bound >= lb_r0:
        rest_w = [v for ws in hr_w[2:] for v in ws]
        cnf.add_at_most(rest_w, bound - lb_r0)
    return cnf

def build_diff_sym(num_hr: int, bound: int, lb3: int, start_is_diag: bool = False):
    cnf = b3.CNF()
    state = [cnf.new_word() for _ in range(16)]
    # 4-fold cyclic column symmetry: require column 0 active (exact automorphism for both col/diag!)
    cnf.add(*(state[0] + state[4] + state[8] + state[12]))
    hr_w = []
    for step_idx in range(num_hr):
        w_this = []
        is_diag = ((step_idx + (1 if start_is_diag else 0)) & 1) == 1
        step = e3.DIAGS if is_diag else e3.COLS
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
    if num_hr == 4 and lb3 is not None and bound >= lb3:
        cnf.add_at_most(hr_w[0], bound - lb3)
        cnf.add_at_most(hr_w[3], bound - lb3)
        cnf.add_at_most(hr_w[0] + hr_w[1], bound - 2)
        cnf.add_at_most(hr_w[2] + hr_w[3], bound - 2)
    return cnf

def build_lin_sym(num_hr: int, with_msg: bool, bound: int, lb3=None, folded_out: bool = False):
    cnf = b3.CNF()
    state = [cnf.new_word() for _ in range(16)]
    if not folded_out:
        cnf.add(*(state[0] + state[4] + state[8] + state[12]))
    hr_w = []
    def branch(g_in, g1, g2):
        for i in range(32): cnf.xor2(g1[i], g2[i], g_in[i])
    for step_idx in range(num_hr):
        w_this = []
        step = e3.DIAGS if (step_idx & 1) == 1 else e3.COLS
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
            for bit in range(32): cnf.eq(state[i][bit], state[i + 8][bit])
        cnf.add(*(state[0] + state[4]))
    all_w = [v for ws in hr_w for v in ws]
    cnf.add_at_most(all_w, bound)
    if num_hr == 4 and not folded_out and lb3 is not None and bound >= lb3:
        cnf.add_at_most(hr_w[0], bound - lb3)
        cnf.add_at_most(hr_w[3], bound - lb3)
        cnf.add_at_most(hr_w[0] + hr_w[1], bound - 1)
        cnf.add_at_most(hr_w[2] + hr_w[3], bound - 1)
    return cnf

def run_job(job):
    kind, lbl, params, b, solve_to, drat_to = job
    if kind == "diff_r0":
        (nhr, lbr0) = params
        cnf = build_diff_r0_m0(nhr, b, lb_r0=lbr0)
    elif kind == "diff_sym":
        (nhr, lb3, sdiag) = params
        cnf = build_diff_sym(nhr, b, lb3=lb3, start_is_diag=sdiag)
    else:
        (nhr, wmsg, lb3, fout) = params
        cnf = build_lin_sym(nhr, wmsg, b, lb3=lb3, folded_out=fout)

    tag = f"{lbl}_b{b}"
    with tempfile.TemporaryDirectory(prefix=f"v9b_{tag}_") as td:
        cnf_path = os.path.join(td, f"{tag}.cnf")
        drat_path = os.path.join(td, f"{tag}.drat")
        cnf.write_dimacs(cnf_path)
        c_sha, c_b3, c_sz = dual_hashes_fast(cnf_path)
        t0 = time.monotonic()
        try:
            proc = subprocess.run([SOLVER, "-q", cnf_path, drat_path],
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
            dv = subprocess.run([DRAT, cnf_path, drat_path, "-t", str(int(drat_to))],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=drat_to + 30)
            dt_drat = time.monotonic() - t1
            ok = ("s VERIFIED" in dv.stdout)
            status = "UNSAT_VERIFIED" if ok else "DRAT_FAIL"
        except subprocess.TimeoutExpired:
            dt_drat = float(drat_to)
            status = "UNSAT_DRAT_TO"
        d_sha, d_b3, d_sz = dual_hashes_fast(drat_path) if status == "UNSAT_VERIFIED" else ("", "", 0)
        return (lbl, b, status, dt_solve, dt_drat, c_sha, c_b3, d_sha, d_b3, c_sz, d_sz)

def main():
    jobs = []
    # 1. Counter-only 0x4/0x8 HR=0..2 (R0+col1) and HR=0..3 (R0+R1) — fast because Δh=Δm=0!
    for b in (50, 56, 60, 62, 64, 66, 68, 70):
        jobs.append(("diff_r0", "D_R0col1_HR3_m0", (3, 37), b, 600, 600))
    for b in (55, 62, 68, 71, 74, 78):
        jobs.append(("diff_r0", "D_R0R1_HR4_m0", (4, 37), b, 900, 900))
    # 2. Push D_free_HR4_m0_sym (start=col) from 27..31 -> 37 + 3*31 = 130!
    for b in (27, 28, 29, 30, 31):
        jobs.append(("diff_sym", "D_free_HR4_m0_sym", (4, 12, False), b, 1200, 1200))
    # 3. Diagonal-start D_free(HR=3, HR=4) for 3+4+4+3 partition!
    for b in (10, 11, 12):
        jobs.append(("diff_sym", "D_free_HR3_m0_diag", (3, None, True), b, 600, 600))
    for b in (22, 24, 26, 28):
        jobs.append(("diff_sym", "D_free_HR4_m0_diag", (4, None, True), b, 1200, 1200))
    # 4. Push W_free_HR4_mAny_sym (20..22) & W_outFold_HR2_mAny_sym (16..17) past W_14 >= 80!
    for b in (20, 21, 22):
        jobs.append(("lin_sym", "W_free_HR4_mAny_sym", (4, True, 7, False), b, 1200, 1200))
    for b in (16, 17):
        jobs.append(("lin_sym", "W_outFold_HR2_mAny_sym", (2, True, None, True), b, 1200, 1200))

    log_path = os.path.expanduser("~/exp_v9b/exp_v9b_results.log")
    with open(log_path, "w", buffering=1) as lf:
        hdr = f"=== STUDY V9B (FAST NATIVE b3sum, as_completed): {len(jobs)} JOBS ON x86-workhorse ==="
        print(hdr, flush=True); lf.write(hdr + "\n")
        with concurrent.futures.ProcessPoolExecutor(max_workers=36) as ex:
            futs = [ex.submit(run_job, j) for j in jobs]
            for fut in concurrent.futures.as_completed(futs):
                try:
                    lbl, b, st, ts, td, cs, cb, ds, db, csz, dsz = fut.result()
                    line = f"  {lbl:24s} b={b:2d} | {st:14s} | solve={ts:6.1f}s drat={td:6.1f}s | cnf_sha256={cs[:16]} cnf_b3={cb[:16]} | drat_sha256={ds[:16] or '-':16s} drat_b3={db[:16] or '-':16s}"
                except Exception as exc:
                    line = f"  [WORKER_ERR] {exc!r}"
                print(line, flush=True); lf.write(line + "\n")

if __name__ == "__main__":
    main()
