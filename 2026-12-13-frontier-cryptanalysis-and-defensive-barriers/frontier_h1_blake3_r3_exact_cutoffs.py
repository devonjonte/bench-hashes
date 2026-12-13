#!/usr/bin/env python3
"""
FRONTIER H1 (`BLAKE3-r3`):
1) Pin down the EXACT minimum active-G (`minG`) AND minimum active-additions (`minAdds`) UNSAT cutoffs
   for 3-round BLAKE3 across ALL 4 attack modes (`1blk_root`, `1blk_same_len`, `2blk_cv_only`, `freestart`)!
2) Test `Δm15 = 0x80000000` (the unique 1-word injection that touches ZERO column G-functions in ALL 3 rounds —
   only Diag 3 in R0, Diag 3 in R1, Diag 2 in R2!!) on REAL 3-round BLAKE3!
"""
import subprocess, tempfile, os, random
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import frontier_h1_blake3_r3_sat as B

def solve_min_adds(args):
    label, nrounds, mode, metric, cap = args
    cnf = B.CNF()
    v = [cnf.v() for _ in range(16)]; m = [cnf.v() for _ in range(16)]
    if mode == "1blk_root":
        for i in range(16):
            if i != 14: cnf.fix(v[i], 0)
        cnf.cl.append(tuple(m + [v[14]]))
    elif mode == "1blk_same_len":
        for i in range(16): cnf.fix(v[i], 0)
        cnf.cl.append(tuple(m))
    elif mode == "2blk_cv_only":
        for i in range(8, 16): cnf.fix(v[i], 0)
        for i in range(16): cnf.fix(m[i], 0)
        cnf.cl.append(tuple(v[:8]))
    elif mode == "freestart":
        for i in range(8, 16):
            if i != 14: cnf.fix(v[i], 0)
        cnf.cl.append(tuple(v[:8] + m + [v[14]]))

    add_lits = []; g_lits = []
    cur = list(v)
    for r in range(nrounds):
        ms = B.msg_sched(r)
        for k, (ia, ib, ic, id_) in enumerate(B.G_POS):
            mx, my = m[ms[2*k]], m[ms[2*k+1]]
            a, b, c, d = cur[ia], cur[ib], cur[ic], cur[id_]
            ga = cnf.v()
            for x in (a, b, c, d, mx, my): cnf.add(-x, ga)
            g_lits.append(ga)
            a1 = cnf.v(); cnf.xor_trunc([a, b, mx], a1)
            d1 = cnf.v(); cnf.xor_trunc([d, a1], d1)
            c1 = cnf.v(); cnf.xor_trunc([c, d1], c1)
            b1 = cnf.v(); cnf.xor_trunc([b, c1], b1)
            a2 = cnf.v(); cnf.xor_trunc([a1, b1, my], a2)
            d2 = cnf.v(); cnf.xor_trunc([d1, a2], d2)
            c2 = cnf.v(); cnf.xor_trunc([c1, d2], c2)
            b2 = cnf.v(); cnf.xor_trunc([b1, c2], b2)
            for ins in ([a, b, mx], [c, d1], [a1, b1, my], [c1, d2]):
                ua = cnf.v()
                for x in ins: cnf.add(-x, ua)
                add_lits.append(ua)
            cur[ia], cur[ib], cur[ic], cur[id_] = a2, b2, c2, d2
    for i in range(8):
        cnf.add(-cur[i], cur[i+8]); cnf.add(cur[i], -cur[i+8])

    cnf.at_most_k(g_lits if metric == "G" else add_lits, cap)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=10", fn], capture_output=True, text=True)
    os.unlink(fn)
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        ng = sum(vals.get(x, 0) for x in g_lits); na = sum(vals.get(x, 0) for x in add_lits)
        am = [i for i in range(16) if vals.get(m[i], 0)]; av = [i for i in range(16) if vals.get(v[i], 0)]
        return f"  [SAT  ] {label:22s} {metric}<={cap:2d} => G={ng:2d}/24, adds={na:2d}/96 | Δv={av} Δm={am}"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO':5s}] {label:22s} {metric}<={cap:2d}"

if __name__ == "__main__":
    print("=== EXACT BLAKE3-r3 ACTIVE-G AND ACTIVE-ADDITION LOWER BOUNDS ===", flush=True)
    jobs = (
        [("r3 1blk_root",     3, "1blk_root",     "G", c) for c in (8, 9, 10, 11)] +
        [("r3 1blk_same_len", 3, "1blk_same_len", "G", c) for c in (11, 12, 13)] +
        [("r3 2blk_cv_only",  3, "2blk_cv_only",  "G", c) for c in (9, 10, 11)] +
        [("r3 freestart",     3, "freestart",     "G", c) for c in (7, 8, 9)] +
        [("r3 1blk_root",     3, "1blk_root",     "A", c) for c in (28, 32, 36, 40, 44)] +
        [("r3 1blk_same_len", 3, "1blk_same_len", "A", c) for c in (36, 40, 44, 48)] +
        [("r3 freestart",     3, "freestart",     "A", c) for c in (24, 28, 32, 36)]
    )
    with ProcessPoolExecutor(max_workers=24) as ex:
        for r in ex.map(solve_min_adds, jobs): print(r, flush=True)
