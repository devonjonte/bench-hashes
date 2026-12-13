#!/usr/bin/env python3
"""
WAVE 10D:
1) `C2` (`Keccak[r=40, c=160, n_r=3]`): Push exact 1-block Squeeze-0 `chi`-DDT impossibility proof past `46` (`capW = 48, 50` with `cadical`!)!
2) `H4` (`Keccak[800]`, `r=544, c=256, w=32`): Live 4-round & 4-bit-masked 5-round `DL` check (in C++, ~2s)!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave6c_keccak_chi_ddt_scaling as D

def solve_c2_cadical(args):
    cap_w, tmax = args
    t0 = time.time(); w = 8
    cnf = D.CNF()
    A0 = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(1, 5):
            for z in range(w): cnf.add(-A0[x][y][z])
    cnf.cl.append(tuple(A0[x][0][z] for x in range(5) for z in range(w)))
    w_lits = []; cur = A0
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
    p = subprocess.run(["/home/devon/arx-sat-bin/cadical", "-t", str(tmax), fn], capture_output=True, text=True)
    os.unlink(fn)
    return f"  [{'SAT  ' if p.returncode==10 else ('UNSAT' if p.returncode==20 else 'TO   ')} {time.time()-t0:5.2f}s] C2 1-blk Squeeze-0 (cadical) capW={cap_w:2d}"

if __name__ == "__main__":
    print("=== WAVE 10D: `C2` `cadical` `capW = 47, 48, 50` ===", flush=True)
    with ProcessPoolExecutor(max_workers=3) as ex:
        for r in ex.map(solve_c2_cadical, [(47, 35), (48, 35), (50, 35)]): print(r, flush=True)
