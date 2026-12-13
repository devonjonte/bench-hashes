#!/usr/bin/env python3
"""
WAVE 23C — `SHA-256-r37` `n_eq = 3` (`A1[3] == A2[3]`):
CLOSING THE SOLE SURVIVING `1 / 128` (`0.78%`!) SUB-CUBE OF `p0` AND `p1` ON `64` CORES TO DECIDE `SHA-256-r37` `n_eq = 3` 100%!!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

FIXED3 = [450, 1090, -451]
SUB4   = [1091, 452, 1092, 453]

def probe_sub(job):
    pat, path, cid = job
    lines = open(path).read().splitlines()
    hdr = lines[0].split()
    nv, nc = int(hdr[2]), int(hdr[3]) + 7
    extra = [f"{x} 0" for x in FIXED3] + [f"{SUB4[i] if ((cid>>i)&1) else -SUB4[i]} 0" for i in range(4)]
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {nv} {nc}\n" + "\n".join(lines[1:]) + "\n" + "\n".join(extra) + "\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=3", fn], capture_output=True, text=True)
    os.unlink(fn)
    return pat, cid, ("SAT" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO"))

def top4_rem(cnf_path, excl):
    cnt = {}
    for ln in open(cnf_path):
        if ln.startswith(("p", "c")): continue
        for tok in ln.split():
            v = abs(int(tok))
            if v and v not in excl: cnt[v] = cnt.get(v, 0) + 1
    return [v for v, _ in sorted(cnt.items(), key=lambda kv: -kv[1])[:4]]

def run_leaf(job):
    pat, path, fixed_lits, vs, cid, slv, tlim = job
    lines = open(path).read().splitlines()
    hdr = lines[0].split()
    nv, nc = int(hdr[2]), int(hdr[3]) + len(fixed_lits) + len(vs)
    extra = [f"{x} 0" for x in fixed_lits] + [f"{vs[i] if ((cid>>i)&1) else -vs[i]} 0" for i in range(len(vs))]
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {nv} {nc}\n" + "\n".join(lines[1:]) + "\n" + "\n".join(extra) + "\n")
    t0 = time.time()
    cmd = (["/home/devon/arx-sat-bin/kissat", f"--time={tlim}", fn] if slv=="kissat"
           else ["/home/devon/arx-sat-bin/cadical", "-t", str(tlim), fn])
    p = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    st = "SAT" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    if st == "SAT": open(f"/home/devon/overnight_bt/wave23c_WINNER_{pat}_{cid}_{slv}.out", "w").write(p.stdout)
    return pat, cid, slv, st, dt

if __name__ == "__main__":
    p0 = "/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p0.cnf"
    p1 = "/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p1.cnf"
    surv = {"p0": [], "p1": []}
    with ProcessPoolExecutor(max_workers=32) as ex:
        for pat, cid, st in ex.map(probe_sub, [(pat, path, cid) for pat, path in [("p0",p0),("p1",p1)] for cid in range(16)]):
            if st != "UNSAT": surv[pat].append((cid, st))
    print(f"=== WAVE 23C-1: SOLE SURVIVING 1/128th SUB-CUBES: p0={surv['p0']}, p1={surv['p1']} ===", flush=True)
    excl = {450, 1090, 451, 1091, 452, 1092, 453}
    jobs = []
    for pat, path in [("p0", p0), ("p1", p1)]:
        if not surv[pat]: continue
        cid_s = surv[pat][0][0]
        fixed7 = FIXED3 + [SUB4[i] if ((cid_s>>i)&1) else -SUB4[i] for i in range(4)]
        v4 = top4_rem(path, excl)
        print(f"  Splitting {pat} surviving sub={cid_s} (fixed7={fixed7}) on {v4} across 32 workers...", flush=True)
        for leaf in range(16):
            for slv in ("kissat", "cadical"):
                jobs.append((pat, path, fixed7, v4, leaf, slv, 30))
    t0 = time.time(); by_pat = {"p0": {}, "p1": {}}
    with ProcessPoolExecutor(max_workers=64) as ex:
        for pat, leaf, slv, st, dt in ex.map(run_leaf, jobs):
            prev = by_pat[pat].get(leaf, "TO")
            if st == "SAT" or (st == "UNSAT" and prev != "SAT"): by_pat[pat][leaf] = st
            if st == "SAT": print(f"  *** SAT WINNER!! {pat} leaf={leaf} {slv} ({dt:.2f}s) ***", flush=True)
    for pat in ("p0", "p1"):
        u = sum(1 for c in range(16) if by_pat[pat].get(c) == "UNSAT")
        s = sum(1 for c in range(16) if by_pat[pat].get(c) == "SAT")
        rem = [c for c in range(16) if by_pat[pat].get(c) not in ("UNSAT", "SAT")]
        print(f"  {pat} FINAL LEAF SPLIT ({time.time()-t0:.2f}s): SAT={s}, UNSAT={u}/16 leaves! remaining={rem} ({len(rem)}/2048 of total!)", flush=True)
