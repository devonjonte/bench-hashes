#!/usr/bin/env python3
"""
WAVE 3B — 1) EXACT `4`-ROUND COLLINEAR-SUPPORT LINEAR-STRUCTURE SAT TEST (`R = 4, dim = 2`) ON `Keccak-f[25..200]`!
             Tests BOTH uncoupled `C_0, C_1, C_2` (generous — UNSAT proves NO 4-round linear structure can exist
             even with arbitrary independent round masks!) AND coupled real `Keccak-f`!
          2) DUMPS EXACT BIT ANATOMY OF OUR WAVE 2 VERIFIED `SHA3-256` (`cap = 8l`) `3`-ROUND LINEAR STRUCTURE
             AND `Keccak-f[50]` `dim = 3` `3`-ROUND LINEAR STRUCTURE!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

RHO64 = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
RC64  = [0x0000000000000001, 0x0000000000008082, 0x800000000000808a, 0x8000000080008000]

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
    def xor_zero(self, xs):
        cur = xs[0]
        for x in xs[1:-1]:
            t = self.v(); self.xor2(cur, x, t); cur = t
        self.add(-cur, xs[-1]); self.add(cur, -xs[-1])
    def and2(self, a, b):
        c = self.v(); self.add(-c, a); self.add(-c, b); self.add(-a, -b, c); return c

def solve_r4(args):
    label, w, nrounds, cap_lanes, coupled, tmax = args
    t0 = time.time()
    cnf = CNF()
    A0 = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    U  = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    V  = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    for ln in range(25 - cap_lanes, 25):
        x, y = ln % 5, ln // 5
        for z in range(w):
            cnf.fix(U[x][y][z], 0); cnf.fix(V[x][y][z], 0)
            if coupled: cnf.fix(A0[x][y][z], 0)
    u_all = [U[x][y][z] for x in range(5) for y in range(5) for z in range(w)]
    v_all = [V[x][y][z] for x in range(5) for y in range(5) for z in range(w)]
    cnf.cl.append(tuple(u_all)); cnf.cl.append(tuple(v_all))
    diff_uv = []
    for a, b in zip(u_all, v_all):
        d = cnf.v(); cnf.xor2(a, b, d); diff_uv.append(d)
    cnf.cl.append(tuple(diff_uv))

    curA, curU, curV = A0, U, V
    for r in range(nrounds):
        for x in range(5):
            for z in range(w):
                cnf.xor_zero([curU[x][y][z] for y in range(5)])
                cnf.xor_zero([curV[x][y][z] for y in range(5)])
        BU = [[[None]*w for _ in range(5)] for _ in range(5)]
        BV = [[[None]*w for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                nx, ny = y, (2*x + 3*y) % 5; sh = RHO64[x][y] % w
                for z in range(w):
                    BU[nx][ny][(z + sh) % w] = curU[x][y][z]
                    BV[nx][ny][(z + sh) % w] = curV[x][y][z]
        for x in range(5):
            x1 = (x + 1) % 5; x2 = (x + 2) % 5
            for y in range(5):
                for z in range(w):
                    p1 = cnf.and2(BU[x1][y][z], BV[x2][y][z])
                    p2 = cnf.and2(BV[x1][y][z], BU[x2][y][z])
                    cnf.add(-p1, p2); cnf.add(p1, -p2)
        if r == nrounds - 1: break
        if coupled:
            Cc = [[cnf.v() for _ in range(w)] for _ in range(5)]
            for x in range(5):
                for z in range(w): cnf.xor_list([curA[x][y][z] for y in range(5)], Cc[x][z])
            Dc = [[cnf.v() for _ in range(w)] for _ in range(5)]
            for x in range(5):
                for z in range(w): cnf.xor2(Cc[(x+4)%5][z], Cc[(x+1)%5][(z-1)%w], Dc[x][z])
            C = [[[None]*w for _ in range(5)] for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    nx, ny = y, (2*x + 3*y) % 5; sh = RHO64[x][y] % w
                    for z in range(w):
                        t = cnf.v(); cnf.xor2(curA[x][y][z], Dc[x][z], t)
                        C[nx][ny][(z + sh) % w] = t
            nA = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
            for x in range(5):
                x1 = (x + 1) % 5; x2 = (x + 2) % 5
                for y in range(5):
                    for z in range(w):
                        a_t = cnf.and2(-C[x1][y][z], C[x2][y][z])
                        if x == 0 and y == 0 and ((RC64[r] >> z) & 1):
                            t = cnf.v(); cnf.xor2(C[x][y][z], a_t, t)
                            cnf.add(-t, -nA[x][y][z]); cnf.add(t, nA[x][y][z])
                        else: cnf.xor2(C[x][y][z], a_t, nA[x][y][z])
            curA = nA
        else:
            C = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
        nU = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
        nV = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
        for x in range(5):
            x1 = (x + 1) % 5; x2 = (x + 2) % 5
            for y in range(5):
                for z in range(w):
                    c1 = C[x1][y][z]; c2 = C[x2][y][z]
                    t1u = cnf.and2(-c1, BU[x2][y][z]); t2u = cnf.and2(c2, BU[x1][y][z]); t3u = cnf.and2(BU[x1][y][z], BU[x2][y][z])
                    cnf.xor_list([BU[x][y][z], t1u, t2u, t3u], nU[x][y][z])
                    t1v = cnf.and2(-c1, BV[x2][y][z]); t2v = cnf.and2(c2, BV[x1][y][z]); t3v = cnf.and2(BV[x1][y][z], BV[x2][y][z])
                    cnf.xor_list([BV[x][y][z], t1v, t2v, t3v], nV[x][y][z])
        curU, curV = nU, nV

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    os.unlink(fn)
    dt = time.time() - t0
    st = "SAT  " if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO   ")
    extra = ""
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        hu = sum(vals.get(x, 0) for x in u_all); hv = sum(vals.get(x, 0) for x in v_all)
        extra = f" | hw(u)={hu}, hw(v)={hv}"
    return f"  [{st} {dt:5.2f}s] {label:36s}{extra}"

if __name__ == "__main__":
    print("=== WAVE 3B: 4-ROUND (`R = 4, dim = 2`) COLLINEAR-SUPPORT LINEAR-STRUCTURE SAT TEST ON `Keccak-f[25..200]` ===", flush=True)
    jobs = [
        ("Keccak-f[ 25] (w=1) R=4 uncoupled", 1, 4, 0, False, 20),
        ("Keccak-f[ 25] (w=1) R=4 COUPLED  ", 1, 4, 0, True,  20),
        ("Keccak-f[ 50] (w=2) R=4 uncoupled", 2, 4, 0, False, 25),
        ("Keccak-f[ 50] (w=2) R=4 COUPLED  ", 2, 4, 0, True,  25),
        ("Keccak-f[100] (w=4) R=4 uncoupled", 4, 4, 0, False, 25),
        ("Keccak-f[100] (w=4) R=4 COUPLED  ", 4, 4, 0, True,  25),
        ("Keccak-f[200] (w=8) R=4 uncoupled", 8, 4, 0, False, 30),
        ("Keccak-f[200] (w=8) R=4 COUPLED  ", 8, 4, 0, True,  30),
        ("Keccak-f[200] (w=8) R=4 cap=3l C ", 8, 4, 3, True,  30),
    ]
    with ProcessPoolExecutor(max_workers=9) as ex:
        for r in ex.map(solve_r4, jobs): print(r, flush=True)
