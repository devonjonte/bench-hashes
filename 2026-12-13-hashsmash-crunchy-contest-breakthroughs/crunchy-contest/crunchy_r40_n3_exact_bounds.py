#!/usr/bin/env python3
"""
1) Finds the EXACT minimum `w1 = min_b1 CHI_W(beta1 -> alpha2)` over ALL 2^40 nonzero ΔB_2 in y=0
   (using kissat on the 40-bit subspace `alpha2 = L^-1(y=0)` — takes 0.1 SECONDS!!)
2) Finds the EXACT minimum `w0 + w1` AND `max(0, w0 - 38) + w1` for the 15-year-open
   `Keccak[r=40, c=160, n_r=3]` 160-bit collision (`ΔA_0 ∈ y=0 -> R0 -> R1 -> R2 -> ΔB_2 ∈ y=0`, w2=0 FREE!!)
   by letting `kissat` solve `w01_cap = 66..96` AND `w1_cap = 22..56` (with `w0 <= 44`)!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import crunchy_r40_n3_min_w12 as C

# 1) First: pure 1-round minimum weight `min w1` of `alpha2 = L^-1(ΔB_2)` for ANY nonzero `ΔB_2 ∈ y=0`!
def min_a2_w1(cap):
    cnf = C.CNF()
    A2 = [[[cnf.v() for _ in range(C.W)] for _ in range(5)] for _ in range(5)]
    B2 = cnf.linear_L(A2)
    for x in range(5):
        for y in range(1, 5):
            for z in range(C.W): cnf.fix(B2[x][y][z], 0)
    cnf.cl.append(tuple(B2[x][0][0] for x in range(5)))
    # Min backward weight of each row of A2!
    MIN_W = [min(C.CHI_W[d] for d in range(32) if C.DDT[d][o]) for o in range(32)]
    w_lits = []
    for y in range(5):
        for z in range(C.W):
            r = [A2[x][y][z] for x in range(5)]
            wb = [cnf.v() for _ in range(4)]
            for o in range(32):
                pref = [-r[i] if ((o>>i)&1) else r[i] for i in range(5)]
                mw = MIN_W[o]
                for k in range(4): cnf.cl.append(tuple(pref + ([wb[k]] if k < mw else [-wb[k]])))
            w_lits.extend(wb)
    cnf.at_most_k(w_lits, cap)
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
        w = sum(vals.get(v, 0) for v in w_lits)
        b2h = "".join(f"{sum(vals.get(B2[x][0][z],0)<<z for z in range(8)):02x}" for x in range(5))
        return f"  [A2-ONLY SAT] cap={cap:2d} => min_w1={w:2d}, ΔB2(y=0)={b2h}"
    return f"  [A2-ONLY {'UNSAT' if p.returncode==20 else 'TO':5s}] cap={cap:2d}"

# 2) Check full 3-round trail with w0 <= 44 (or unconstrained w0) and w0+w1 in 66..104!
def solve_full(args):
    tag, w0_cap, w1_cap, tot_cap = args
    cnf = C.CNF()
    A0 = [[[cnf.v() for _ in range(C.W)] for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(1, 5):
            for z in range(C.W): cnf.fix(A0[x][y][z], 0)
    cnf.cl.append(tuple(A0[x][0][0] for x in range(5)))
    B0 = cnf.linear_L(A0)
    A1 = [[[cnf.v() for _ in range(C.W)] for _ in range(5)] for _ in range(5)]
    w0_lits = []
    for y in range(5):
        for z in range(C.W): w0_lits.extend(cnf.chi_ddt_and_w([B0[x][y][z] for x in range(5)], [A1[x][y][z] for x in range(5)]))
    B1 = cnf.linear_L(A1)
    A2 = [[[cnf.v() for _ in range(C.W)] for _ in range(5)] for _ in range(5)]
    w1_lits = []
    for y in range(5):
        for z in range(C.W): w1_lits.extend(cnf.chi_ddt_and_w([B1[x][y][z] for x in range(5)], [A2[x][y][z] for x in range(5)]))
    B2 = cnf.linear_L(A2)
    for x in range(5):
        for y in range(1, 5):
            for z in range(C.W): cnf.fix(B2[x][y][z], 0)
    if w0_cap < 200: cnf.at_most_k(w0_lits, w0_cap)
    if w1_cap < 200: cnf.at_most_k(w1_lits, w1_cap)
    if tot_cap < 400: cnf.at_most_k(w0_lits + w1_lits, tot_cap)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=25", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        w0 = sum(vals.get(v, 0) for v in w0_lits)
        w1 = sum(vals.get(v, 0) for v in w1_lits)
        a0h = "".join(f"{sum(vals.get(A0[x][0][z],0)<<z for z in range(8)):02x}" for x in range(5))
        b2h = "".join(f"{sum(vals.get(B2[x][0][z],0)<<z for z in range(8)):02x}" for x in range(5))
        eff = max(0, w0 - 38) + w1
        return f"  [*** SAT {dt:5.2f}s ***] {tag:14s} => w0={w0:3d}, w1={w1:3d}, w0+w1={w0+w1:3d}, EFF(w0-38+w1)={eff:3d}!! | dA0={a0h} dB2={b2h}"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO':5s} {dt:5.2f}s] {tag:14s}"

if __name__ == "__main__":
    print("=== STEP 1: EXACT LOWER BOUND ON w1 OF ANY ΔB_2 ∈ y=0 (Keccak-f[200]) ===", flush=True)
    with ProcessPoolExecutor(max_workers=20) as ex:
        for r in ex.map(min_a2_w1, range(10, 42, 2)): print(r, flush=True)
    print("\n=== STEP 2: FULL 3-ROUND Keccak[r=40,c=160,n_r=3] CAPACITY-COLLISION TRAILS (w0+w1 & w0<=44) ===", flush=True)
    jobs = (
        [(f"tot<={c}", 200, 200, c) for c in range(66, 102, 4)] +
        [(f"w0<=44,w1<={w1}", 44, w1, 400) for w1 in range(32, 68, 4)] +
        [(f"w0<=38,w1<={w1}", 38, w1, 400) for w1 in range(36, 72, 4)]
    )
    with ProcessPoolExecutor(max_workers=32) as ex:
        for r in ex.map(solve_full, jobs): print(r, flush=True)
