#!/usr/bin/env python3
import subprocess, time, os, signal
from concurrent.futures import ProcessPoolExecutor, as_completed

def run_k(seed):
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", "--time=90",
                        "/home/devon/overnight_bt/wave6a_k37_neq3.cnf"], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        out = f"/home/devon/overnight_bt/wave6a_NEQ3_JACKPOT_s{seed}.txt"
        open(out, "w").write(p.stdout)
        return (seed, "SAT", dt, out)
    return (seed, "UNSAT" if p.returncode==20 else "TO", dt, None)

if __name__ == "__main__":
    print("=== LAUNCHING 48-CORE `kissat` PORTFOLIO ON FULL 10-STEP `REAL_K37` (`n_eq=3`: A1[3..5]==A2[3..5], 90s) ===", flush=True)
    hits = 0
    with ProcessPoolExecutor(max_workers=48) as ex:
        futs = [ex.submit(run_k, s) for s in range(101, 149)]
        for fut in as_completed(futs):
            seed, st, dt, out = fut.result()
            if st in ("SAT", "UNSAT"):
                print(f"  [*** {st:5s} {dt:5.2f}s ***] REAL_K37 FULL n_eq=3 kissat s={seed} -> {out}!!", flush=True)
                hits += 1
    print(f"DONE neq3 48-core portfolio! hits={hits}", flush=True)
