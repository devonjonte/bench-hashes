#!/usr/bin/env python3
"""
WAVE 27D — SURGICAL STEP-1 BRIDGE RELAXATION ON HASHSMASH `sha256-r37` (`q3_37 = 2^-70.42`!):
Sweep `free_from = 7, 8, 9, 10` (freeing ONLY `nr = 6`, `nr = 6..7`, `nr = 6..8`, `nr = 6..9`!)
for `A_x[3..5] == A_y[3..5]` (SFS) AND `A_x[2..5]==A_y[2..5], E_x[2..5]==E_y[2..5]` (REAL-IV!)
across 32 Kissat/CaDiCaL workers!
"""
import subprocess, time, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import wave26d_sha256_r37_free_nr6_11 as W26D

def run_one(args):
    tag, solver, seed, fn, tmax = args
    t0 = time.time()
    cmd = ["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tmax}", fn] if solver=="kissat" \
          else ["/home/devon/arx-sat-bin/cadical", f"--seed={seed}", "-t", str(tmax), fn]
    p = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        out = f"/home/devon/overnight_bt/wave27d_SOL_{tag}_{solver}_s{seed}.txt"
        open(out, "w").write(p.stdout)
        return (tag, solver, seed, "SAT", dt, out)
    return (tag, solver, seed, "UNSAT" if p.returncode==20 else "TO", dt, None)

if __name__ == "__main__":
    print("\n=== WAVE 27D: SURGICAL STEP-1 RELAXATION (free_from = 7, 8, 9, 10) FOR sha256-r37!! ===", flush=True)
    tasks = []
    for ff in (7, 8, 9, 10):
        for full_z, lbl in [(False, "SFS"), (True, "REALIV")]:
            tag = f"ff{ff}_{lbl}"
            cnf, *_ = W26D.build_relaxed_cnf(ff, full_z)
            fn = f"/tmp/w27d_{tag}.cnf"
            with open(fn, "w") as f:
                f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
                for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
            for seed in range(1, 5):
                tasks.append((tag, "kissat" if seed <= 2 else "cadical", seed, fn, 20))
    with ProcessPoolExecutor(max_workers=32) as ex:
        by_tag = {}
        for res in ex.map(run_one, tasks):
            tag, solver, seed, st, dt, out = res
            by_tag.setdefault(tag, []).append((solver, seed, st, dt, out))
    for tag in sorted(by_tag.keys()):
        sts = [f"{s[0][0]}{s[1]}:{s[2]}({s[3]:.1f}s)" for s in by_tag[tag]]
        print(f"  [{tag:12s}] " + " | ".join(sts), flush=True)
