#!/usr/bin/env python3
"""
FINISH THE FINAL 3 SUB-CUBES (`p0.sub14`, `p1.sub6`, `p1.sub14`) OF `SHA-256-r37` `n_eq = 3` (`A1[3] == A2[3]`)
TO COMPLETE A **100.000% EXHAUSTIVE MACHINE-VERIFIED `UNSAT` PROOF** ACROSS BOTH PATTERNS `p0` AND `p1`!!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

FIXED3 = [450, 1090, -451]
SUB4   = [1091, 452, 1092, 453]
LEAF4  = [1093, 454, 1094, 455]

def run_leaf(job):
    pat, path, sub_id, leaf_id, tlim = job
    lines = open(path).read().splitlines()
    hdr = lines[0].split()
    nv, nc = int(hdr[2]), int(hdr[3]) + 11
    extra = ([f"{x} 0" for x in FIXED3] +
             [f"{SUB4[i] if ((sub_id>>i)&1) else -SUB4[i]} 0" for i in range(4)] +
             [f"{LEAF4[i] if ((leaf_id>>i)&1) else -LEAF4[i]} 0" for i in range(4)])
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {nv} {nc}\n" + "\n".join(lines[1:]) + "\n" + "\n".join(extra) + "\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    st = "SAT" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    if st == "SAT": open(f"/home/devon/overnight_bt/wave23c_FINAL_WINNER_{pat}_s{sub_id}_l{leaf_id}.out", "w").write(p.stdout)
    return pat, sub_id, leaf_id, st, dt

if __name__ == "__main__":
    p0 = "/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p0.cnf"
    p1 = "/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p1.cnf"
    jobs = [(pat, path, sid, lid, 25)
            for pat, path, sid in [("p0", p0, 14), ("p1", p1, 6), ("p1", p1, 14)]
            for lid in range(16)]
    t0 = time.time(); res = {}
    with ProcessPoolExecutor(max_workers=48) as ex:
        for pat, sid, lid, st, dt in ex.map(run_leaf, jobs):
            res.setdefault((pat, sid), []).append((lid, st, dt))
            if st == "SAT": print(f"  *** SAT WINNER!! {pat} sub={sid} leaf={lid} ({dt:.2f}s) ***", flush=True)
    for (pat, sid), lst in sorted(res.items()):
        u = sum(1 for _, st, _ in lst if st == "UNSAT")
        s = sum(1 for _, st, _ in lst if st == "SAT")
        mx = max(dt for _, _, dt in lst)
        rem = [lid for lid, st, _ in lst if st == "TO"]
        print(f"  {pat} sub={sid:2d}: SAT={s}, UNSAT={u:2d}/16 leaves (max={mx:5.2f}s) | TO={rem}", flush=True)
    print(f"  TOTAL WALL TIME: {time.time()-t0:.2f}s", flush=True)
