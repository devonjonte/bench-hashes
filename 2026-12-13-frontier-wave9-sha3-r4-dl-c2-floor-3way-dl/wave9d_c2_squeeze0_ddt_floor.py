#!/usr/bin/env python3
"""
WAVE 9D — `C2` (`Keccak[r=40, c=160, n_r=3]` 15-year-open 160-bit collision):
EXACT `chi`-DDT MINIMUM DIFFERENTIAL WEIGHT `w0 + w1` OF A 1-BLOCK `40`-BIT SQUEEZE-0 COLLISION (`ΔA_3[*, 0] == 0`)!!
Remember:
  - Input diff `ΔA_0` is nonzero ONLY in `y = 0` (`40`-bit rate; `y = 1..4` ALL ZERO!).
  - Output Squeeze-0 diff `ΔA_3[*, 0] == 0` <=> `ΔB_2[*, 0] == 0` (exact `chi_2^-1(0) == 0`!!)!
  - Weight `w2` on Round 2 doesn't even matter for Squeeze-0 (`y=0` is zero -> `w2` on row 0 is `0`!!)!
  - So `w0 + w1` is the EXACT 1-block differential cost just to collide the FIRST 40 bits of `C2`!!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave6c_keccak_chi_ddt_scaling as D

def solve_c2_sq0(args):
    cap_w, tmax = args
    t0 = time.time(); w = 8
    cnf = D.CNF()
    A0 = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    # Fix capacity y = 1..4 to ZERO!
    for x in range(5):
        for y in range(1, 5):
            for z in range(w): cnf.add(-A0[x][y][z])
    cnf.cl.append(tuple(A0[x][0][z] for x in range(5) for z in range(w)))
    w_lits = []
    cur = A0
    for r in range(3):
        Cc = [[cnf.v() for _ in range(w)] for _ in range(5)]
        for x in range(5):
            for z in range(w): cnf.xor_list([cur[x][y][z] for y in range(5)], Cc[x][z])
        Dc = [[cnf.v() for _ in range(w)] for _ in range(5)]
        for x in range(5):
            for z in range(w): cnf.xor2(Cc[(x+4)%5][z], Cc[(x+1)%5][(z-1)%w], Dc[x][z])
        B = [[[None]*w for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                nx, ny = y, (2*x + 3*y) % 5; sh = D.RHO64[x][y] % w
                for z in range(w):
                    t = cnf.v(); cnf.xor2(cur[x][y][z], Dc[x][z], t)
                    B[nx][ny][(z + sh) % w] = t
        if r == 2:
            # Exact Squeeze-0 collision: B_2[*, 0] == 0!!
            for x in range(5):
                for z in range(w): cnf.add(-B[x][0][z])
            break
        nA = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
        for y in range(5):
            for z in range(w):
                D.add_chi_ddt(cnf, [B[x][y][z] for x in range(5)], [nA[x][y][z] for x in range(5)], w_lits)
        cur = nA
    cnf.at_most_k(w_lits, cap_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    os.unlink(fn)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        tw = sum(vals.get(x, 0) for x in w_lits)
        in_hw = sum(vals.get(A0[x][0][z], 0) for x in range(5) for z in range(w))
        return f"  [SAT   {dt:5.2f}s] C2 1-blk Squeeze-0 (40b coll) capW={cap_w:2d} => exact w0+w1 <= {tw:2d} (in_hw={in_hw})!!"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] C2 1-blk Squeeze-0 (40b coll) capW={cap_w:2d}"

if __name__ == "__main__":
    print("=== WAVE 9D: EXACT 1-BLOCK `chi`-DDT WEIGHT `w0+w1` FOR `C2` (`Keccak[r=40,c=160,n_r=3]`) 40-BIT SQUEEZE-0 COLLISION ===", flush=True)
    with ProcessPoolExecutor(max_workers=8) as ex:
        for r in ex.map(solve_c2_sq0, [(c, 30) for c in (24, 30, 34, 38, 42, 46, 50, 56)]):
            print(r, flush=True)
