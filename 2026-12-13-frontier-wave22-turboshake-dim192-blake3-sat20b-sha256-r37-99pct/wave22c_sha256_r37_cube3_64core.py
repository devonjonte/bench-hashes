#!/usr/bin/env python3
"""
WAVE 22C — `SHA-256-r37` `n_eq = 3` (`A1[3] == A2[3]`):
64-CORE SUB-CUBE SPLIT OF THE SOLE SURVIVING `cube = 3` (`v450=1, v1090=1, v451=0`) ACROSS 4 MORE HIGH-DEGREE VARS
(`16` sub-cubes x 2 patterns x 2 solvers = 64 parallel Zen-4 workers!) TO DECIDE `SHA-256-r37` `n_eq = 3` COMPLETELY!!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

FIXED = [450, 1090, -451] # cube = 3 (`v450=1, v1090=1, v451=0`)!
def top4_after_fixed(cnf_path):
    cnt = {}; excl = {450, 1090, 451}
    for ln in open(cnf_path):
        if ln.startswith(("p", "c")): continue
        for tok in ln.split():
            v = abs(int(tok))
            if v and v not in excl: cnt[v] = cnt.get(v, 0) + 1
    return [v for v, _ in sorted(cnt.items(), key=lambda kv: -kv[1])[:4]]

def run_sub(job):
    pat, path, cid, vs, slv, tlim = job
    lines = open(path).read().splitlines()
    hdr = lines[0].split()
    nv, nc = int(hdr[2]), int(hdr[3]) + len(FIXED) + len(vs)
    extra = [f"{x} 0" for x in FIXED] + [f"{vs[i] if ((cid>>i)&1) else -vs[i]} 0" for i in range(len(vs))]
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name
        f.write(f"p cnf {nv} {nc}\n")
        f.write("\n".join(lines[1:]) + "\n" + "\n".join(extra) + "\n")
    t0 = time.time()
    cmd = (["/home/devon/arx-sat-bin/kissat", f"--time={tlim}", fn] if slv == "kissat"
           else ["/home/devon/arx-sat-bin/cadical", "-t", str(tlim), fn])
    p = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    st = "SAT" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    if st == "SAT":
        open(f"/home/devon/overnight_bt/wave22c_WINNER_{pat}_c3_{cid}_{slv}.out", "w").write(p.stdout)
    return pat, cid, slv, st, dt

if __name__ == "__main__":
    p0 = "/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p0.cnf"
    p1 = "/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p1.cnf"
    v0, v1 = top4_after_fixed(p0), top4_after_fixed(p1)
    print(f"=== WAVE 22C: 64-CORE SUB-CUBE SPLIT OF `cube = 3` (`v450=1, v1090=1, v451=0`) ===", flush=True)
    print(f"  p0 sub-split={v0} | p1 sub-split={v1}", flush=True)
    jobs = [(pat, path, cid, vs, slv, 30)
            for pat, path, vs in [("p0", p0, v0), ("p1", p1, v1)]
            for cid in range(16) for slv in ("kissat", "cadical")]
    t0 = time.time(); by_pat = {"p0": {}, "p1": {}}
    with ProcessPoolExecutor(max_workers=64) as ex:
        for pat, cid, slv, st, dt in ex.map(run_sub, jobs):
            prev = by_pat[pat].get(cid, "TO")
            if st == "SAT" or (st == "UNSAT" and prev != "SAT"): by_pat[pat][cid] = st
            if st == "SAT": print(f"  *** SAT WINNER!! {pat} sub={cid} {slv} ({dt:.2f}s) ***", flush=True)
    for pat in ("p0", "p1"):
        u = sum(1 for v in by_pat[pat].values() if v == "UNSAT")
        s = sum(1 for v in by_pat[pat].values() if v == "SAT")
        rem = [c for c in range(16) if by_pat[pat].get(c) == "TO"]
        print(f"  {pat} cube=3 ({time.time()-t0:.2f}s): SAT={s}, UNSAT={u}/16 sub-cubes! surviving={rem}", flush=True)
