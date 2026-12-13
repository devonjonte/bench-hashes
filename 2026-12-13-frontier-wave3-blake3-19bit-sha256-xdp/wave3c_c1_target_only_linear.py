#!/usr/bin/env python3
"""
WAVE 3C — `C1` (`Keccak[r=40, c=160, n_r=3]` nominal 80-bit preimage):
TARGET-ONLY LINEARIZATION (`deg(B_{nr-1}[*, 0]) == 1` — ONLY the 40 inverted target bits `B[*, 0] = chi^-1(H_0)`!!)
Wait: check EXACTLY how big a linear subspace `V ⊂ GF(2)^{40}` inside the 40-bit rate (`y = 0`) can make ONLY the
40 inverted target bits `B_1[*, 0]` (`n_r = 2`, broken!) vs `B_2[*, 0]` (`n_r = 3`, `C1`!) purely LINEAR (degree 1)
when a prefix block tunes the 160-bit capacity!!
Note: `B_1[*, 0]` is a linear function of `A_1` -> `B_1[*, 0]` is linear on `V` iff EVERY `chi_0` quadratic term
cancels in `B_1[*, 0]`, i.e., `f_{B1_row0}(0) ^ f(u_a) ^ f(u_b) ^ f(u_a ^ u_b) == 0` for all `a < b`!!
We encode that EXACT 4-evaluation 2nd-derivative = 0 condition directly on `B_1[*, 0]` (for `n_r = 2`) and `B_2[*, 0]` (for `n_r = 3`)!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

RHO8 = [[0,4,3,1,2],[1,4,2,5,2],[6,6,3,7,5],[4,7,1,5,0],[3,4,7,0,6]]
R = 1; RC8 = []
for _ in range(18):
    c = 0
    for j in range(7):
        if R & 1: c |= (1 << ((1 << j) - 1))
        R <<= 1
        if R & 0x100: R ^= 0x171
    RC8.append(c & 0xFF)

class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def v(self): self.nv += 1; return self.nv
    def add(self, *l): self.cl.append(tuple(l))
    def fix(self, x, val): self.add(x if val else -x)
    def xor2(self, a, b, c):
        self.add(-a,-b,-c); self.add(-a,b,c); self.add(a,-b,c); self.add(a,b,-c)
    def xor_list(self, xs, out):
        cur = xs[0]
        for x in xs[1:-1]:
            t = self.v(); self.xor2(cur, x, t); cur = t
        self.xor2(cur, xs[-1], out)
    def and2(self, a, b):
        c = self.v(); self.add(-c, a); self.add(-c, b); self.add(-a, -b, c); return c

def build_keccak_b_row0(cnf, A_in, nr_total):
    # Returns the 40 bit variables of `B_{nr_total-1}[0..4, 0]`!
    A = A_in
    for r in range(nr_total):
        Cc = [[cnf.v() for _ in range(8)] for _ in range(5)]
        for x in range(5):
            for z in range(8): cnf.xor_list([A[x][y][z] for y in range(5)], Cc[x][z])
        Dc = [[cnf.v() for _ in range(8)] for _ in range(5)]
        for x in range(5):
            for z in range(8): cnf.xor2(Cc[(x+4)%5][z], Cc[(x+1)%5][(z-1)&7], Dc[x][z])
        B = [[[None]*8 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                nx, ny = y, (2*x + 3*y) % 5; sh = RHO8[x][y]
                for z in range(8):
                    t = cnf.v(); cnf.xor2(A[x][y][z], Dc[x][z], t)
                    B[nx][ny][(z + sh) & 7] = t
        if r == nr_total - 1:
            return [B[x][0][z] for x in range(5) for z in range(8)]
        nA = [[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(5)]
        for x in range(5):
            x1 = (x + 1) % 5; x2 = (x + 2) % 5
            for y in range(5):
                for z in range(8):
                    at = cnf.and2(-B[x1][y][z], B[x2][y][z])
                    if x == 0 and y == 0 and ((RC8[r] >> z) & 1):
                        t = cnf.v(); cnf.xor2(B[x][y][z], at, t)
                        cnf.add(-t, -nA[x][y][z]); cnf.add(t, nA[x][y][z])
                    else: cnf.xor2(B[x][y][z], at, nA[x][y][z])
        A = nA

def solve_target_lin(args):
    nr_total, dim_k, tmax = args
    t0 = time.time()
    cnf = CNF()
    A0 = [[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(5)]
    Us = [[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(dim_k)]
    # Linear independence of Us[0..dim_k-1]!
    for mask in range(1, 1 << dim_k):
        bits = [k for k in range(dim_k) if (mask >> k) & 1]
        if len(bits) == 1:
            cnf.cl.append(tuple(Us[bits[0]][x][z] for x in range(5) for z in range(8)))
        else:
            comb = []
            for x in range(5):
                for z in range(8):
                    o = cnf.v(); cnf.xor_list([Us[k][x][z] for k in bits], o); comb.append(o)
            cnf.cl.append(tuple(comb))
    # Evaluate B_{nr-1}[*, 0] at 0, e_a, and e_a^e_b (for all a < b) and require 2nd deriv == 0!
    def make_state(bits_idx):
        S = [[list(A0[x][y]) for y in range(5)] for x in range(5)]
        if bits_idx:
            for x in range(5):
                for z in range(8):
                    o = cnf.v(); cnf.xor_list([A0[x][0][z]] + [Us[k][x][z] for k in bits_idx], o)
                    S[x][0][z] = o
        return S
    f0 = build_keccak_b_row0(cnf, make_state([]), nr_total)
    fu = [build_keccak_b_row0(cnf, make_state([k]), nr_total) for k in range(dim_k)]
    for a in range(dim_k):
        for b in range(a + 1, dim_k):
            fab = build_keccak_b_row0(cnf, make_state([a, b]), nr_total)
            for idx in range(40):
                t1 = cnf.v(); cnf.xor2(f0[idx], fu[a][idx], t1)
                t2 = cnf.v(); cnf.xor2(fu[b][idx], fab[idx], t2)
                cnf.add(-t1, t2); cnf.add(t1, -t2)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    os.unlink(fn)
    st = "SAT  " if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO   ")
    return f"  [{st} {time.time()-t0:5.2f}s] C1 target-only B_{nr_total-1}[*,0] linear: n_r={nr_total}, dim={dim_k}"

if __name__ == "__main__":
    print("=== WAVE 3C: `C1 Keccak[r=40, c=160]` TARGET-ONLY (`B_{nr-1}[*, 0] = chi^-1(H_0)`) LINEARIZATION CLIFF (n_r=2 vs n_r=3) ===", flush=True)
    jobs = (
        [(2, d, 15) for d in (2, 4, 6, 8)] +
        [(3, d, 20) for d in (2, 3, 4)]
    )
    with ProcessPoolExecutor(max_workers=7) as ex:
        for r in ex.map(solve_target_lin, jobs): print(r, flush=True)
