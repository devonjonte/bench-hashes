#!/usr/bin/env python3
"""
WAVE 10C — EXACT BLOCKING-CLAUSE ENUMERATION OF COMPETING TRAILS INSIDE OUR `1.5r` `BLAKE3` `lat_w = 6` LINEAR HULL!!
Fixes `(Γ_in, Γ_out)` of our live-verified `1.5r` `BLAKE3` linear trail (`empirical |corr| = 2^-5.46 .. 2^-6.39`
across 5 random messages!) and enumerates competing trails of weight `w = 6, 7, 8, 9` via `kissat` blocking clauses
on the intermediate state masks after `0.5r` (R0 Col) and `1.0r` (R0 Diag)!
Directly exposes how many competing trails cluster inside a 1.5-round BLAKE3 linear hull!
"""
import subprocess, tempfile, os, time
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8

# First get our exact 1.5r w=6 `(min_m, mout_m)`!
_, st, _, tw, hrs, min_m, mout_m = W8.solve_lat_job(("1.5r", [False, True, False], 6, False, 10))
assert st == "SAT" and tw == 6

print(f"=== WAVE 10C: EXACT BLOCKING-CLAUSE HULL ENUMERATION FOR `BLAKE3` `1.5r` `lat_w=6` LINEAR HULL ===", flush=True)
for cap_w in (6, 7, 8, 9):
    # Build CNF with fixed input mask `min_m` and fixed output mask `mout_m`, tracking intermediate state masks
    # `mid1` (after R0 Col) and `mid2` (after R0 Diag)!
    cnf = W8.CNF()
    v = [cnf.v32() for _ in range(16)]
    for i in range(16):
        for b in range(32): cnf.fix(v[i][b], (min_m[i] >> b) & 1)
    w_lits = []
    cur = list(v)
    mids = []
    for is_diag in [False, True, False]:
        for ia, ib, ic, id_ in (W8.G_DIAG if is_diag else W8.G_COL):
            cur[ia], cur[ib], cur[ic], cur[id_] = W8.apply_G_linear(cnf, cur[ia], cur[ib], cur[ic], cur[id_], w_lits)
        mids.append([list(x) for x in cur])
    # Fix final output mask == mout_m!
    for i in range(16):
        for b in range(32): cnf.fix(cur[i][b], (mout_m[i] >> b) & 1)
    cnf.at_most_k(w_lits, cap_w)

    # Track distinct intermediate trail states `(mid0, mid1)` (512 + 512 = 1024 bits)!
    track_vars = [b for st_m in mids[:2] for w in st_m for b in w]
    found_by_w = {}
    t0 = time.time()
    max_trails = 64
    while sum(found_by_w.values()) < max_trails and (time.time() - t0) < 12.0:
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
            fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=3", fn], capture_output=True, text=True)
        os.unlink(fn)
        if p.returncode != 10: break
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        w_sol = sum(vals.get(x, 0) for x in w_lits)
        found_by_w[w_sol] = found_by_w.get(w_sol, 0) + 1
        # Block this exact `(mid0, mid1)` trail!
        cnf.cl.append(tuple(-x if vals.get(x, 0) else x for x in track_vars))
    # Compute Parseval ELP = sum count[w] * 2^(-2w) and max constructive sum = sum count[w] * 2^(-w)!
    import math
    elp = sum(cnt * (2.0 ** (-2 * w)) for w, cnt in found_by_w.items())
    csum = sum(cnt * (2.0 ** (-w)) for w, cnt in found_by_w.items())
    print(f"  capW<={cap_w}: found {sum(found_by_w.values()):2d} distinct trails ({time.time()-t0:4.2f}s) | hist={dict(sorted(found_by_w.items()))} | RMS |corr|=2^{0.5*math.log2(max(1e-18,elp)):6.2f}, max_aligned |corr|=2^{math.log2(max(1e-18,csum)):6.2f}", flush=True)
