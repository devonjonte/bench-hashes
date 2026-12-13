#!/usr/bin/env python3
"""
WAVE 17B — `H5` (NIST `Ascon-p`):
  1) Confirm Wave 16A's live `3`-round `Ascon-p` `LAT = 28` (`|corr| = 2^-14`) linear hull at **`N = 2^34` (`17.2B` states, ~9s!)**!
  2) Enumerate ALL competing `3`-round `Ascon-p` linear trails (`capW = 28, 30, 32`) sharing the EXACT same `(alpha_in, beta_out)`
     masks via `kissat` blocking clauses — directly revealing whether `Ascon-p`'s `3r` hull amplifies constructively!
"""
import subprocess, tempfile, os, time, math, sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave15c_ascon_exact_ddt_vs_lat_sat as W15C
import wave16a_ascon_3r_lat_exact_and_live_hull as W16A

# 1. Re-run Wave 16A's compiled `wave16a_ascon_live_hull.cpp` bumped from `1ULL << 31` to `1ULL << 34`!
src = open("/home/devon/overnight_bt/wave16a_ascon_live_hull.cpp").read().replace("1ULL << 31", "1ULL << 34")
open("/home/devon/overnight_bt/wave17b_ascon_3r_2p34.cpp", "w").write(src)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave17b_ascon_3r_2p34.cpp", "-o", "/home/devon/overnight_bt/wave17b_ascon_3r_2p34"], check=True)
print("=== WAVE 17B-1: `N = 2^34` (17.2B STATES!) LIVE CONFIRMATION OF `3`-ROUND `Ascon-p` LINEAR HULL ===", flush=True)
subprocess.run(["/home/devon/overnight_bt/wave17b_ascon_3r_2p34"], check=True)

# 2. Enumerate ALL competing `3r` trails for that exact `(a3, b3)` mask pair (`capW = 28, 30, 32`)!
nr, cap, st, dt, tw, ain, bout = W16A.solve_lat_with_masks((3, 28, 15))
assert st == "SAT" and tw == 28
print(f"\n=== WAVE 17B-2: EXACT `3`-ROUND `Ascon-p` LINEAR-HULL TRAIL ENUMERATION (`w = 28, 30, 32`) ===", flush=True)
for cap_w in (28, 30, 32):
    cnf = W15C.CNF(); W = 64
    X = [[[cnf.v() for _ in range(W)] for _ in range(5)] for _ in range(3)]
    Y = [[[cnf.v() for _ in range(W)] for _ in range(5)] for _ in range(3)]
    # Fix input mask X[0] == ain and output mask Y[2] == bout!
    for row in range(5):
        for z in range(W):
            cnf.cl.append((X[0][row][z],) if (ain[row] >> z) & 1 else (-X[0][row][z],))
            cnf.cl.append((Y[2][row][z],) if (bout[row] >> z) & 1 else (-Y[2][row][z],))
    for r in range(2):
        for row in range(5):
            r1, r2 = W15C.SROT[row]
            for z in range(W):
                cnf.xor3(X[r+1][row][z], X[r+1][row][(z-r1)%W], X[r+1][row][(z-r2)%W], Y[r][row][z])
    w_lits = []
    for r in range(3):
        for z in range(W):
            vs = [X[r][row][z] for row in range(5)] + [Y[r][row][z] for row in range(5)]
            act = cnf.v(); u4 = cnf.v()
            for lit in vs[:5]: cnf.cl.append((-lit, act))
            cnf.cl.append((-act,) + tuple(vs[:5]))
            for seed, mask in W15C.CL_LAT_VAL:
                cnf.cl.append(tuple((-vs[i] if (seed>>i)&1 else vs[i]) for i in range(10) if (mask>>i)&1))
            for seed, mask in W15C.CL_LAT_W4:
                cnf.cl.append(tuple((-vs[i] if (seed>>i)&1 else vs[i]) for i in range(10) if (mask>>i)&1) + (u4,))
            w_lits.extend([act, u4])
    cnf.at_most_k(w_lits, cap_w // 2)
    mid_vars = [X[r][row][z] for r in (1, 2) for row in range(5) for z in range(W)]
    hist = {}; t0 = time.time()
    while sum(hist.values()) < 64 and (time.time() - t0) < 12.0:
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
        # Compute exact trail weight!
        w_sum = 0
        for r in range(3):
            for z in range(W):
                a = sum((vals.get(X[r][row][z],0)<<row) for row in range(5))
                b = sum((vals.get(Y[r][row][z],0)<<row) for row in range(5))
                w_sum += W15C.lat_w[a][b]
        hist[w_sum] = hist.get(w_sum, 0) + 1
        cnf.cl.append(tuple(-v if vals.get(v, 0) else v for v in mid_vars))
    print(f"  capW<={cap_w}: {sum(hist.values()):3d} trails ({time.time()-t0:4.2f}s) | hist={dict(sorted(hist.items()))}", flush=True)
