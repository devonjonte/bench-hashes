#!/usr/bin/env python3
"""Parallel threshold DRAT prover for exact m[2..9] (addr_8||data), C2_da, PRF_S, and Wallen Linear bounds."""
import concurrent.futures, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp3_drat_xu_clustering as e3

SOLVER = "/home/devon/arx-sat-bin/kissat"
DRAT = "/home/devon/arx-sat-bin/drat-trim"

JOBS = [
    # Exact R01 m[2..9] (addr_8||data) — closes fixed_b40 superset gap!
    ("Diff_R01_C2_ad(m2..9)", "diff", list(range(2,10)), [0,1], 4, 31),
    ("Diff_R01_C2_ad(m2..9)", "diff", list(range(2,10)), [0,1], 4, 33),
    ("Diff_R01_C2_ad(m2..9)", "diff", list(range(2,10)), [0,1], 4, 35),
    ("Diff_R01_C2_ad(m2..9)", "diff", list(range(2,10)), [0,1], 4, 37),
    # Exact R01 C2_da (data||addr_8) with fixed_c addr_8
    ("Diff_R01_C2_da(m0..7)", "diff", list(range(8)), [8,9], 4, 33),
    ("Diff_R01_C2_da(m0..7)", "diff", list(range(8)), [8,9], 4, 35),
    ("Diff_R01_C2_da(m0..7)", "diff", list(range(8)), [8,9], 4, 37),
    ("Diff_R01_C2_da(m0..7)", "diff", list(range(8)), [8,9], 4, 39),
    # Exact R01 PRF_S (m0..1)
    ("Diff_R01_PRF_S(m0..1)", "diff", [0,1], [], 4, 46),
    ("Diff_R01_PRF_S(m0..1)", "diff", [0,1], [], 4, 48),
    ("Diff_R01_PRF_S(m0..1)", "diff", [0,1], [], 4, 50),
    ("Diff_R01_PRF_S(m0..1)", "diff", [0,1], [], 4, 52),
    # Exact R01 C1 (m0..3, fixed_c addr m4..5)
    ("Diff_R01_C1(m0..3)",    "diff", [0,1,2,3], [4,5], 4, 46),
    # Exact Wallen Linear R0 (HR 0..1) & R01 (HR 0..3)
    ("Lin_R0_C1(m0..3)",      "lin",  [0,1,2,3], [4,5], 2, 16),
    ("Lin_R0_C2_da(m0..7)",   "lin",  list(range(8)), [8,9], 2, 16),
    ("Lin_R0_C2_ad(m2..9)",   "lin",  list(range(2,10)), [0,1], 2, 16),
    ("Lin_R0_h1(m0..15)",     "lin",  list(range(16)), [], 2, 16),
    ("Lin_R01_PRF_S(m0..1)",  "lin",  [0,1], [], 4, 24),
    ("Lin_R01_C1(m0..3)",     "lin",  [0,1,2,3], [4,5], 4, 24),
    ("Lin_R01_C2_da(m0..7)",  "lin",  list(range(8)), [8,9], 4, 24),
    ("Lin_R01_C2_ad(m2..9)",  "lin",  list(range(2,10)), [0,1], 4, 24),
    ("Lin_R01_h1(m0..15)",    "lin",  list(range(16)), [], 4, 24),
]

def run_one(job):
    lbl, kind, act, fixw, nhr, b = job
    if kind == "diff":
        cnf, _, _, _ = e3.build_exact_diff_cnf(act, fixw, 0, nhr, b)
    else:
        cnf, _, _, _ = e3.build_exact_linear_cnf(act, fixw, nhr, b)
    st, dt, _, csha, dsha = e3.solve_with_drat(cnf, SOLVER, DRAT, verify_drat=True, timeout_s=150)
    return (lbl, b, st, dt, csha, dsha)

if __name__ == "__main__":
    print(f"Running {len(JOBS)} parallel DRAT-verified threshold queries (timeout=150s each)...")
    with concurrent.futures.ProcessPoolExecutor(max_workers=24) as ex:
        for lbl, b, st, dt, csha, dsha in ex.map(run_one, JOBS):
            ds = f"cnf={csha[:12]} drat={dsha[:12]}" if dsha else ""
            print(f"  {lbl:24s} b={b:2d} | {st:7s} | {dt:6.1f}s | {ds}", flush=True)
