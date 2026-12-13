#!/usr/bin/env python3
"""
WAVE 24C — `SHA-256-r37` `n_eq = 3` (`A1[3] == A2[3]`):
SPLITTING THE SOLE SURVIVING `1 / 2,048` (`0.049%`) LEAF (`sub=14, leaf=1`) OF `p0` AND `p1` ON 5 MORE HIGH-DEGREE VARS
(`32` sub-leaves x 2 patterns = `64` PARALLEL ZEN-4 `kissat` WORKERS!) TO DECIDE `SHA-256-r37` `n_eq = 3` 100.000%!!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

FIXED11 = [450, 1090, -451,  -1091, 452, 1092, 453,  1093, -454, -1094, -455] # cube=3, sub=14 (0b1110), leaf=1 (0b0001)!

def top5_rem(cnf_path, excl):
    cnt = {}
    for ln in open(cnf_path):
        if ln.startswith(("p", "c")): continue
        for tok in ln.split():
            v = abs(int(tok))
            if v and v not in excl: cnt[v] = cnt.get(v, 0) + 1
    return [v for v, _ in sorted(cnt.items(), key=lambda kv: -kv[1])[:5]]

def run_subleaf(job):
    pat, path, vs, cid, tlim = job
    lines = open(path).read().splitlines()
    hdr = lines[0].split()
    nv, nc = int(hdr[2]), int(hdr[3]) + len(FIXED11) + len(vs)
    extra = [f"{x} 0" for x in FIXED11] + [f"{vs[i] if ((cid>>i)&1) else -vs[i]} 0" for i in range(len(vs))]
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {nv} {nc}\n" + "\n".join(lines[1:]) + "\n" + "\n".join(extra) + "\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    st = "SAT" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    if st == "SAT": open(f"/home/devon/overnight_bt/wave24c_WINNER_{pat}_{cid}.out", "w").write(p.stdout)
    return pat, cid, st, dt

if __name__ == "__main__":
    p0 = "/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p0.cnf"
    p1 = "/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p1.cnf"
    excl = {abs(x) for x in FIXED11}
    v0, v1 = top5_rem(p0, excl), top5_rem(p1, excl)
    print(f"=== WAVE 24C: 64-CORE SPLIT OF SOLE SURVIVING 1/2048th LEAF (`sub=14, leaf=1`) ===", flush=True)
    print(f"  p0 next-5 vars={v0} | p1 next-5 vars={v1}", flush=True)
    jobs = [(pat, path, vs, cid, 30) for pat, path, vs in [("p0",p0,v0),("p1",p1,v1)] for cid in range(32)]
    t0 = time.time(); res = {"p0": [], "p1": []}
    with ProcessPoolExecutor(max_workers=64) as ex:
        for pat, cid, st, dt in ex.map(run_subleaf, jobs):
            res[pat].append((cid, st, dt))
            if st == "SAT": print(f"  *** SAT WINNER!! {pat} subleaf={cid} ({dt:.2f}s) ***", flush=True)
    for pat in ("p0", "p1"):
        u = sum(1 for _, st, _ in res[pat] if st == "UNSAT")
        s = sum(1 for _, st, _ in res[pat] if st == "SAT")
        rem = [cid for cid, st, _ in res[pat] if st == "TO"]
        print(f"  {pat} ({time.time()-t0:.2f}s): SAT={s}, UNSAT={u:2d}/32 sub-leaves! remaining={rem} ({len(rem)}/65536 = {100*len(rem)/65536:.4f}% of total!!)", flush=True)
