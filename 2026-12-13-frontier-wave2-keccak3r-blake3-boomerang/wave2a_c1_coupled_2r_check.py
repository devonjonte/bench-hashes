#!/usr/bin/env python3
"""
WAVE 2A-3 — `C1` (`Keccak[r=40, c=160, n_r=3]`):
Checks whether our brand-new Wave 2A-2 `dim = 2, nrounds = 2` 40-bit-rate linear structure
  `u = [53, c4, b9, 9f, 1d], v = [53, 44, b9, 9f, 1d]` (or ANY `dim >= 2` 2-round linear structure inside `y = 0`!)
survives **REAL COUPLED `Keccak-f[200]`** (where `C_0` comes from a real 160-bit capacity state `A_base`!!)!
Also checks `dim = 6, 7` for `nrounds = 1` (coupled!).
"""
import subprocess, tempfile, os, time

RHO8 = [[0,4,3,1,2],[1,4,2,5,2],[6,6,3,7,5],[4,7,1,5,0],[3,4,7,0,6]]
R = 1; RC8 = []
for _ in range(18):
    c = 0
    for j in range(7):
        if R & 1: c |= (1 << ((1 << j) - 1))
        R <<= 1
        if R & 0x100: R ^= 0x171
    RC8.append(c & 0xFF)

def rol8(x, n): n &= 7; return ((x << n) | (x >> (8 - n))) & 0xFF if n else x
def keccak_f200(A_in, nrounds):
    A = [list(r) for r in A_in]
    for r in range(nrounds):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x+4)%5] ^ rol8(C[(x+1)%5], 1) for x in range(5)]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rol8(A[x][y] ^ D[x], RHO8[x][y])
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y] & 0xFF) & B[(x+2)%5][y])
        A[0][0] ^= RC8[r]
    return A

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

def test_c1_coupled(dim_k, nrounds, cap_free=True, tmax=20):
    t0 = time.time()
    cnf = CNF()
    A0 = [[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(5)]
    if not cap_free:
        for x in range(5):
            for y in range(1, 5):
                for z in range(8): cnf.fix(A0[x][y][z], 0)
    U_in = [[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(dim_k)]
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
    zero = cnf.v(); cnf.fix(zero, 0)
    curU = [[[[U_in[k][x][z] if y == 0 else zero for z in range(8)] for y in range(5)] for x in range(5)] for k in range(dim_k)]
    curA = A0
    for r in range(nrounds):
        B = [[[[None]*8 for _ in range(5)] for _ in range(5)] for _ in range(dim_k)]
        for k in range(dim_k):
            Cc = [[cnf.v() for _ in range(8)] for _ in range(5)]
            for x in range(5):
                for z in range(8): cnf.xor_list([curU[k][x][y][z] for y in range(5)], Cc[x][z])
            Dc = [[cnf.v() for _ in range(8)] for _ in range(5)]
            for x in range(5):
                for z in range(8): cnf.xor2(Cc[(x+4)%5][z], Cc[(x+1)%5][(z-1)&7], Dc[x][z])
            for x in range(5):
                for y in range(5):
                    nx, ny = y, (2*x + 3*y) % 5; sh = RHO8[x][y]
                    for z in range(8):
                        t = cnf.v(); cnf.xor2(curU[k][x][y][z], Dc[x][z], t)
                        B[k][nx][ny][(z + sh) & 7] = t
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
        # Real coupled C_r from curA!
        Cc = [[cnf.v() for _ in range(8)] for _ in range(5)]
        for x in range(5):
            for z in range(8): cnf.xor_list([curA[x][y][z] for y in range(5)], Cc[x][z])
        Dc = [[cnf.v() for _ in range(8)] for _ in range(5)]
        for x in range(5):
            for z in range(8): cnf.xor2(Cc[(x+4)%5][z], Cc[(x+1)%5][(z-1)&7], Dc[x][z])
        C = [[[None]*8 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                nx, ny = y, (2*x + 3*y) % 5; sh = RHO8[x][y]
                for z in range(8):
                    t = cnf.v(); cnf.xor2(curA[x][y][z], Dc[x][z], t)
                    C[nx][ny][(z + sh) & 7] = t
        nA = [[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(5)]
        for x in range(5):
            x1 = (x + 1) % 5; x2 = (x + 2) % 5
            for y in range(5):
                for z in range(8):
                    a_t = cnf.and2(-C[x1][y][z], C[x2][y][z])
                    if x == 0 and y == 0 and ((RC8[r] >> z) & 1):
                        t = cnf.v(); cnf.xor2(C[x][y][z], a_t, t)
                        cnf.add(-t, -nA[x][y][z]); cnf.add(t, nA[x][y][z])
                    else: cnf.xor2(C[x][y][z], a_t, nA[x][y][z])
        curA = nA
        nxtU = [[[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(5)] for _ in range(dim_k)]
        for k in range(dim_k):
            for x in range(5):
                x1 = (x + 1) % 5; x2 = (x + 2) % 5
                for y in range(5):
                    for z in range(8):
                        c1 = C[x1][y][z]; c2 = C[x2][y][z]
                        t1 = cnf.and2(-c1, B[k][x2][y][z]); t2 = cnf.and2(c2, B[k][x1][y][z])
                        t3 = cnf.and2(B[k][x1][y][z], B[k][x2][y][z])
                        cnf.xor_list([B[k][x][y][z], t1, t2, t3], nxtU[k][x][y][z])
        curU = nxtU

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
        a_b = [[sum((vals.get(A0[x][y][z], 0) << z) for z in range(8)) for y in range(5)] for x in range(5)]
        us = [[sum((vals.get(U_in[k][x][z], 0) << z) for z in range(8)) for x in range(5)] for k in range(dim_k)]
        def add_u(S, u):
            O = [list(r) for r in S]
            for x in range(5): O[x][0] ^= u[x]
            return O
        f0 = keccak_f200(a_b, nrounds)
        fu = [keccak_f200(add_u(a_b, u), nrounds) for u in us]
        nl = 0
        for a in range(dim_k):
            for b in range(a + 1, dim_k):
                fab = keccak_f200(add_u(add_u(a_b, us[a]), us[b]), nrounds)
                if any(f0[x][y]^fu[a][x][y]^fu[b][x][y]^fab[x][y] for x in range(5) for y in range(5)): nl += 1
        extra = f" | REAL Keccak-f[200] R={nrounds} dim={dim_k}: {nl}/{dim_k*(dim_k-1)//2} quad pairs | basis={[[f'{v:02x}' for v in u] for u in us]}"
    print(f"  [{st} {time.time()-t0:5.2f}s] C1 REAL coupled 40b-rate dim={dim_k}, R={nrounds}, cap_free={cap_free}{extra}", flush=True)

print("=== WAVE 2A-3: REAL COUPLED `C1 Keccak[r=40, c=160]` 2-ROUND LINEAR STRUCTURE VERIFY!! ===", flush=True)
test_c1_coupled(2, 2, cap_free=True,  tmax=15)
test_c1_coupled(2, 2, cap_free=False, tmax=15)
test_c1_coupled(3, 2, cap_free=True,  tmax=20)
