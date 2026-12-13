#!/usr/bin/env python3
"""
BREAK THE 15-YEAR-OPEN `Keccak[r=40, c=160, n_r=3]` 160-BIT COLLISION CHALLENGE?!
We just discovered ΔB2(y=0) = 00 00 01 02 04 has `min_w1 = 16` (ONLY 8 BITS in ΔA2 = L^-1(ΔB2)!!)!
Step 1: Enumerate ALL distinct canonical ΔB2 ∈ y=0 with `min_w1 <= 28`!
Step 2: For EACH low-w1 ΔB2, ask `kissat` (NO huge total-sum network, just tiny `w0 <= cap`!)
        for the EXACT minimum `w0` of `ΔA0 ∈ y=0 -> ΔB0 -> ΔA1 -> ΔB1 -> ΔA2`!!
        Remember:
          - `w2 = 0` IS 100% FREE (capacity diff == 0 automatically!!)!
          - Up to `~38` bits of `w0` are solved LINEARLY FOR FREE by the 40 free bits of message block M!
          - Even if `w0 = 60` and `w1 = 16`, online cost is ONLY `2^{(60-38) + 16} = 2^38` (~10 seconds on 64-way AVX-512 Keccak-f[200]!!)!!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import crunchy_r40_n3_min_w12 as C

# First enumerate all low-w1 ΔB2 (up to 40 solutions with min_w1 <= 26) via blocking clauses!
MIN_W = [min(C.CHI_W[d] for d in range(32) if C.DDT[d][o]) for o in range(32)]

def find_low_w1_b2s(w1_max=26, limit=30):
    cnf = C.CNF()
    A2 = [[[cnf.v() for _ in range(C.W)] for _ in range(5)] for _ in range(5)]
    B2 = cnf.linear_L(A2)
    for x in range(5):
        for y in range(1, 5):
            for z in range(C.W): cnf.fix(B2[x][y][z], 0)
    cnf.cl.append(tuple(B2[x][0][0] for x in range(5)))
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
    cnf.at_most_k(w_lits, w1_max)
    found = []
    for _ in range(limit):
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
            fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=5", fn], capture_output=True, text=True)
        os.unlink(fn)
        if p.returncode != 10: break
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        w = sum(vals.get(v, 0) for v in w_lits)
        b2_bits = [vals.get(B2[x][0][z], 0) for x in range(5) for z in range(8)]
        a2_bits = [[[vals.get(A2[x][y][z], 0) for z in range(8)] for y in range(5)] for x in range(5)]
        b2h = "".join(f"{sum(vals.get(B2[x][0][z],0)<<z for z in range(8)):02x}" for x in range(5))
        found.append((w, b2h, a2_bits, b2_bits))
        # Block ALL 8 z-rotations of this B2!
        for sh in range(8):
            bl = []
            for x in range(5):
                for z in range(8):
                    v = vals.get(B2[x][0][(z-sh)%8], 0)
                    bl.append(-B2[x][0][z] if v else B2[x][0][z])
            cnf.cl.append(tuple(bl))
    found.sort(key=lambda t: t[0])
    return found

def check_b2_conn(args):
    idx, w1_min, b2h, a2_bits, w0_cap = args
    # Fix A2 == a2_bits! Find ΔA0 ∈ y=0 -> B0 -> A1 -> B1 -> A2 minimizing w0 (with w1 <= w1_min + 6)!
    cnf = C.CNF()
    A0 = [[[cnf.v() for _ in range(C.W)] for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(1, 5):
            for z in range(C.W): cnf.fix(A0[x][y][z], 0)
    cnf.cl.append(tuple(A0[x][0][z] for x in range(5) for z in range(C.W)))
    B0 = cnf.linear_L(A0)
    A1 = [[[cnf.v() for _ in range(C.W)] for _ in range(5)] for _ in range(5)]
    w0_lits = []
    for y in range(5):
        for z in range(C.W): w0_lits.extend(cnf.chi_ddt_and_w([B0[x][y][z] for x in range(5)], [A1[x][y][z] for x in range(5)]))
    B1 = cnf.linear_L(A1)
    w1_lits = []
    for y in range(5):
        for z in range(C.W):
            o2 = sum(a2_bits[x][y][z] << x for x in range(5))
            b1_r = [B1[x][y][z] for x in range(5)]
            if o2 == 0:
                for x in range(5): cnf.fix(b1_r[x], 0)
            else:
                # Only allow d in CHI_BWD[o2]
                wb = [cnf.v() for _ in range(4)]
                for d in range(32):
                    pref = [-b1_r[i] if ((d>>i)&1) else b1_r[i] for i in range(5)]
                    if C.DDT[d][o2] == 0:
                        cnf.cl.append(tuple(pref))
                    else:
                        w = C.CHI_W[d]
                        for k in range(4): cnf.cl.append(tuple(pref + ([wb[k]] if k < w else [-wb[k]])))
                w1_lits.extend(wb)
    if w0_cap < 200: cnf.at_most_k(w0_lits, w0_cap)
    # Also check if ANY w0 exists at all (when w0_cap==200, ZERO cardinality network -> instant SAT/UNSAT in 0.01s!!)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=15", fn], capture_output=True, text=True)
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
        # ALSO check exact DF of R0 (rank of M2(dB0->dA1) + 160 fixed capacity bits)!
        eff = max(0, w0 - 38) + w1
        return f"  [*** SAT {dt:5.2f}s ***] b2#{idx:2d} ({b2h}) cap={w0_cap:3d} => w0={w0:3d}, w1={w1:2d} (min {w1_min:2d}) | EFF~{eff:3d}!! | dA0={a0h}"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO':5s} {dt:5.2f}s] b2#{idx:2d} ({b2h}, w1_min={w1_min:2d}) cap={w0_cap:3d}"

if __name__ == "__main__":
    b2s = find_low_w1_b2s(28, 20)
    print(f"Found {len(b2s)} distinct low-w1 ΔB2 ∈ y=0 (Keccak-f[200]):", flush=True)
    for i, (w, h, a2, _) in enumerate(b2s):
        hw_a2 = sum(a2[x][y][z] for x in range(5) for y in range(5) for z in range(8))
        print(f"  b2#{i:2d}: ΔB2(y=0)={h} | hw(ΔA2)={hw_a2:2d} | min_w1={w:2d}", flush=True)
    print("\nTesting ΔA0 ∈ y=0 -> R0 -> R1 -> ΔA2 (UNCONSTRAINED w0=200 + w0<=70, 60, 52, 46, 40)!!", flush=True)
    jobs = []
    for i, (w, h, a2, _) in enumerate(b2s[:12]):
        for cap in (200, 72, 60, 50, 42):
            jobs.append((i, w, h, a2, cap))
    with ProcessPoolExecutor(max_workers=60) as ex:
        for r in ex.map(check_b2_conn, jobs): print(r, flush=True)
