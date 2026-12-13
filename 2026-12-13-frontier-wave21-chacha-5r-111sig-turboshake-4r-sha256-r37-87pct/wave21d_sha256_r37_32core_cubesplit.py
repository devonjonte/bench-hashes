#!/usr/bin/env python3
"""
WAVE 21D — `SHA-256`: `32`-CORE PARALLEL CUBE-SPLIT (`cadical` + `kissat`) ON `SHA-256-r37` `n_eq = 3`
(`wave7a_k37_analytic_neq3_p0.cnf` & `p1.cnf`) FOR LIVE 9-STEP `A1[3..5] == A2[3..5]` `REAL_K37` STITCH!!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

def top3_vars(cnf_path):
    cnt = {}
    for ln in open(cnf_path):
        if ln.startswith(("p", "c")): continue
        for tok in ln.split():
            v = abs(int(tok))
            if v: cnt[v] = cnt.get(v, 0) + 1
    return [v for v, _ in sorted(cnt.items(), key=lambda kv: -kv[1])[:3]]

def run_cube(job):
    pat, cnf_path, cube_id, vs, solver, tlim = job
    lines = open(cnf_path).read().splitlines()
    hdr = lines[0].split()
    nv, nc = int(hdr[2]), int(hdr[3]) + len(vs)
    extra = [f"{vs[i] if ((cube_id>>i)&1) else -vs[i]} 0" for i in range(len(vs))]
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name
        f.write(f"p cnf {nv} {nc}\n")
        f.write("\n".join(lines[1:]) + "\n" + "\n".join(extra) + "\n")
    t0 = time.time()
    cmd = (["/home/devon/arx-sat-bin/kissat", f"--time={tlim}", fn] if solver == "kissat"
           else ["/home/devon/arx-sat-bin/cadical", "-t", str(tlim), fn])
    p = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    st = "SAT" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    if st == "SAT":
        open(f"/home/devon/overnight_bt/wave21d_WINNER_{pat}_c{cube_id}_{solver}.out", "w").write(p.stdout)
    return pat, cube_id, solver, st, dt

if __name__ == "__main__":
    p0 = "/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p0.cnf"
    p1 = "/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p1.cnf"
    v0, v1 = top3_vars(p0), top3_vars(p1)
    print(f"=== WAVE 21D: 32-CORE PARALLEL CUBE-SPLIT ON `SHA-256-r37` `n_eq = 3` (`A1[3]==A2[3]`) ===", flush=True)
    print(f"  p0 split vars={v0} | p1 split vars={v1}", flush=True)
    jobs = [(pat, path, cid, vs, slv, 30)
            for pat, path, vs in [("p0", p0, v0), ("p1", p1, v1)]
            for cid in range(8) for slv in ("kissat", "cadical")]
    t0 = time.time(); sat = unsat = to = 0
    with ProcessPoolExecutor(max_workers=32) as ex:
        for pat, cid, slv, st, dt in ex.map(run_cube, jobs):
            if st == "SAT": sat += 1; print(f"  *** SAT WINNER!! {pat} cube={cid} {slv} ({dt:.2f}s) ***", flush=True)
            elif st == "UNSAT": unsat += 1; print(f"  UNSAT: {pat} cube={cid} {slv} ({dt:.2f}s)", flush=True)
            else: to += 1
    print(f"  SUMMARY ({time.time()-t0:.2f}s): SAT={sat}, UNSAT={unsat}, TO={to} across 32 cube-workers!", flush=True)
