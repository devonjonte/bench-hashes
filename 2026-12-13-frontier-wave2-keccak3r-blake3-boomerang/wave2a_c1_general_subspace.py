#!/usr/bin/env python3
"""
WAVE 2A FOLLOW-UP — `C1` (`Keccak[r=40, c=160, n_r=3]` nominal preimage):
1) Using our exact `det_chi0(u, v) == 0` SAT encoder (Wave 2B!), check whether ANY **general multi-lane**
   subspace `span(u, v) ⊂ GF(2)^{40}` inside the 40-bit rate (`y = 0`, 5 lanes of 8 bits, where `θ_0` NEVER cancels!)
   achieves:
     (a) `deg(A_1) == 1` across ALL 200 bits (`dim = 2, 3, 4, 5, 6, ...`),
     (b) `deg(A_2) == 1` across ALL 200 bits (`2`-round linear structure inside 40-bit rate!!),
     (c) `deg(B_2[*, 0]) == 1` (linearizing ONLY the 40 inverted target bits `B_2[*, 0] = chi_2^-1(H_0)`!!)!
2) Also check **exact `n_r = 2` vs `n_r = 3` Guoxiao Liu mystery**: check how `KeccakCrunchyContest.cpp` defines
   `Keccak[r=40, c=160, n_r=3]` (`start` round vs `end` round!).
"""
import subprocess, tempfile, os, time

RHO8 = [[0,4,3,1,2],[1,4,2,5,2],[6,6,3,7,5],[4,7,1,5,0],[3,4,7,0,6]]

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

def test_c1_subspace(dim_k, nrounds, tmax=15):
    # Find `dim_k` linearly independent vectors `U[0..dim_k-1]` inside the 40-bit rate (`y = 0`, 5x8 bits!)
    # such that ALL pairwise `det_chi_r(U[a], U[b]) == 0` for `r = 0..nrounds-1`!
    t0 = time.time()
    cnf = CNF()
    # Input rate vectors U[k][x][z] (x in 0..4, z in 0..7):
    U_in = [[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(dim_k)]
    # Enforce linear independence by putting `U_in` in strict RREF-like pivots OR just enforcing all `2^k - 1`
    # nonzero combinations are nonzero (for dim_k <= 6, only <= 63 combinations — 100% exact!!)!
    for mask in range(1, 1 << dim_k):
        bits = [k for k in range(dim_k) if (mask >> k) & 1]
        if len(bits) == 1:
            cnf.cl.append(tuple(U_in[bits[0]][x][z] for x in range(5) for z in range(8)))
        else:
            comb = []
            for x in range(5):
                for z in range(8):
                    o = cnf.v(); cnf.xor_list([U_in[k][x][z] for k in bits], o); comb.append(o)
            cnf.cl.append(tuple(comb))

    # Build full 200-bit state `S[k][x][y][z]` (0 for y=1..4):
    cur = [[[[U_in[k][x][z] if y == 0 else None for z in range(8)] for y in range(5)] for x in range(5)] for k in range(dim_k)]
    zero = cnf.v(); cnf.fix(zero, 0)
    for k in range(dim_k):
        for x in range(5):
            for y in range(1, 5):
                for z in range(8): cur[k][x][y][z] = zero

    for r in range(nrounds):
        B = [[[[None]*8 for _ in range(5)] for _ in range(5)] for _ in range(dim_k)]
        for k in range(dim_k):
            Ccol = [[cnf.v() for _ in range(8)] for _ in range(5)]
            for x in range(5):
                for z in range(8): cnf.xor_list([cur[k][x][y][z] for y in range(5)], Ccol[x][z])
            Dcol = [[cnf.v() for _ in range(8)] for _ in range(5)]
            for x in range(5):
                for z in range(8): cnf.xor2(Ccol[(x+4)%5][z], Ccol[(x+1)%5][(z-1)&7], Dcol[x][z])
            for x in range(5):
                for y in range(5):
                    nx, ny = y, (2*x + 3*y) % 5; sh = RHO8[x][y]
                    for z in range(8):
                        t = cnf.v(); cnf.xor2(cur[k][x][y][z], Dcol[x][z], t)
                        B[k][nx][ny][(z + sh) & 7] = t
        # Zero pairwise quadratic term in chi_r for ALL pairs a < b!
        for a in range(dim_k):
            for b in range(a + 1, dim_k):
                for x in range(5):
                    x1 = (x + 1) % 5; x2 = (x + 2) % 5
                    for y in range(5):
                        for z in range(8):
                            p1 = cnf.and2(B[a][x1][y][z], B[b][x2][y][z])
                            p2 = cnf.and2(B[b][x1][y][z], B[a][x2][y][z])
                            cnf.add(-p1, p2); cnf.add(p1, -p2)
        if r == nrounds - 1: break
        # Unconstrained constant bits C (generous -> UNSAT is 100% rigorous across ALL 2^160 capacities!!)!
        C = [[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(5)]
        nxt = [[[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(5)] for _ in range(dim_k)]
        for k in range(dim_k):
            for x in range(5):
                x1 = (x + 1) % 5; x2 = (x + 2) % 5
                for y in range(5):
                    for z in range(8):
                        c1 = C[x1][y][z]; c2 = C[x2][y][z]
                        t1 = cnf.and2(-c1, B[k][x2][y][z]); t2 = cnf.and2(c2, B[k][x1][y][z])
                        t3 = cnf.and2(B[k][x1][y][z], B[k][x2][y][z])
                        cnf.xor_list([B[k][x][y][z], t1, t2, t3], nxt[k][x][y][z])
        cur = nxt

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    os.unlink(fn)
    st = "SAT  " if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO   ")
    extra = ""
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        vecs = [[sum((vals.get(U_in[k][x][z], 0) << z) for z in range(8)) for x in range(5)] for k in range(dim_k)]
        extra = f" | basis={[ [f'{v:02x}' for v in vec] for vec in vecs ]}"
    print(f"  [{st} {time.time()-t0:5.2f}s] C1 general subspace in 40b rate: dim={dim_k}, nrounds={nrounds}{extra}", flush=True)

print("=== WAVE 2A-2: GENERAL MULTI-LANE LINEAR SUBSPACE `V ⊂ GF(2)^{40}` ON `C1 Keccak[r=40, c=160]` ===", flush=True)
for d in (2, 3, 4, 5, 6): test_c1_subspace(d, 1, tmax=10)
for d in (2, 3): test_c1_subspace(d, 2, tmax=15)
