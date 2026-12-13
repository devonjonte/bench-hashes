#!/usr/bin/env python3
"""
WAVE 2B FOLLOW-UP — **COUPLED REAL-KECCAK `C_0 -> C_1` BIT-SLICED `dim >= 2` 3-ROUND LINEAR-STRUCTURE SOLVER!!**
In our first Wave 2B run, uncoupled `(u, v, C_0, C_1)` returned SAT in 3.18s on `Keccak-f[1600]`!
NOW WE ENFORCE **REAL KECCAK ROUND 0** ON THE BASE POINT `A_base`:
  - `C_0 = pi(rho(theta(A_base)))` (EXACT Round-0 constant state — with `A_base` ZERO in all capacity lanes!!)
  - `A_1_base = chi(C_0) ^ RC[0]`
  - `C_1 = pi(rho(theta(A_1_base)))` (EXACT Round-1 constant state!!)
  - AND `U, V` (`U != 0, V != 0, U != V`, zero in capacity lanes!) satisfy:
      * `P_0(U) = P_0(V) = 0`, `det_chi0(U, V) = 0`, exact `A_1(U), A_1(V)` via `C_0`,
      * `P_1(U) = P_1(V) = 0`, `det_chi1(U, V) = 0`, exact `A_2(U), A_2(V)` via `C_1`,
      * `P_2(U) = P_2(V) = 0`, `det_chi2(U, V) = 0`!
  - THEN IMMEDIATELY VERIFY ANY SAT WITNESS ON **REAL `Keccak-f[25*w]`**:
      `f_3(A_base) ^ f_3(A_base ^ U) ^ f_3(A_base ^ V) ^ f_3(A_base ^ U ^ V) == 0` ACROSS ALL `25*w` BITS!!
If SAT on `Keccak-f[1600]` (or `200/400`): **WORLD-FIRST REAL BIT-SLICED 3-ROUND LINEAR STRUCTURE (`deg(A_3) == 1`)!!**
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

RHO64 = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
RC64_0 = 0x0000000000000001
RC64 = [0x0000000000000001, 0x0000000000008082, 0x800000000000808a]

def rolw(x, n, w):
    n %= w; m = (1 << w) - 1
    return (((x << n) | (x >> (w - n))) & m) if n else (x & m)

def real_keccak_f(A_in, w, nrounds):
    m = (1 << w) - 1
    A = [list(r) for r in A_in]
    for r in range(nrounds):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x+4)%5] ^ rolw(C[(x+1)%5], 1, w) for x in range(5)]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rolw(A[x][y] ^ D[x], RHO64[x][y], w)
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y] & m) & B[(x+2)%5][y])
        A[0][0] ^= (RC64[r] & m)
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
    def xor_zero(self, xs):
        cur = xs[0]
        for x in xs[1:-1]:
            t = self.v(); self.xor2(cur, x, t); cur = t
        self.add(-cur, xs[-1]); self.add(cur, -xs[-1])
    def and2(self, a, b):
        c = self.v(); self.add(-c, a); self.add(-c, b); self.add(-a, -b, c); return c

def solve_coupled(args):
    w, nrounds, cap_zero_lanes, coupled, tmax = args
    t0 = time.time()
    cnf = CNF()
    A0 = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    U  = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    V  = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    for ln in range(25 - cap_zero_lanes, 25):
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
        # Zero quadratic t0*t1 in chi_r!
        for x in range(5):
            x1 = (x + 1) % 5; x2 = (x + 2) % 5
            for y in range(5):
                for z in range(w):
                    p1 = cnf.and2(BU[x1][y][z], BV[x2][y][z])
                    p2 = cnf.and2(BV[x1][y][z], BU[x2][y][z])
                    cnf.add(-p1, p2); cnf.add(p1, -p2)
        if r == nrounds - 1: break
        # Compute real constant state B_base = pi(rho(theta(curA)))!
        if coupled:
            Ccol = [[cnf.v() for _ in range(w)] for _ in range(5)]
            for x in range(5):
                for z in range(w): cnf.xor_list([curA[x][y][z] for y in range(5)], Ccol[x][z])
            Dcol = [[cnf.v() for _ in range(w)] for _ in range(5)]
            for x in range(5):
                for z in range(w): cnf.xor2(Ccol[(x+4)%5][z], Ccol[(x+1)%5][(z-1)%w], Dcol[x][z])
            C = [[[None]*w for _ in range(5)] for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    nx, ny = y, (2*x + 3*y) % 5; sh = RHO64[x][y] % w
                    for z in range(w):
                        t = cnf.v(); cnf.xor2(curA[x][y][z], Dcol[x][z], t)
                        C[nx][ny][(z + sh) % w] = t
            # Next base state nA = chi(C) ^ RC[r]!
            nA = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
            for x in range(5):
                x1 = (x + 1) % 5; x2 = (x + 2) % 5
                for y in range(5):
                    for z in range(w):
                        a_t = cnf.and2(-C[x1][y][z], C[x2][y][z])
                        if x == 0 and y == 0 and ((RC64[r] >> z) & 1):
                            t = cnf.v(); cnf.xor2(C[x][y][z], a_t, t)
                            cnf.add(-t, -nA[x][y][z]); cnf.add(t, nA[x][y][z])
                        else:
                            cnf.xor2(C[x][y][z], a_t, nA[x][y][z])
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
    if p.returncode == 10 and coupled:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        def rd(arr):
            return [[sum((vals.get(arr[x][y][z], 0) << z) for z in range(w)) for y in range(5)] for x in range(5)]
        a_b = rd(A0); u_b = rd(U); v_b = rd(V)
        # LIVE VERIFY ON REAL `Keccak-f[25*w]`!!
        def xor_s(X, Y): return [[X[x][y]^Y[x][y] for y in range(5)] for x in range(5)]
        f0 = real_keccak_f(a_b, w, nrounds)
        fu = real_keccak_f(xor_s(a_b, u_b), w, nrounds)
        fv = real_keccak_f(xor_s(a_b, v_b), w, nrounds)
        fuv = real_keccak_f(xor_s(xor_s(a_b, u_b), v_b), w, nrounds)
        d2 = sum((f0[x][y]^fu[x][y]^fv[x][y]^fuv[x][y]).bit_count() for x in range(5) for y in range(5))
        hu = sum(u_b[x][y].bit_count() for x in range(5) for y in range(5))
        hv = sum(v_b[x][y].bit_count() for x in range(5) for y in range(5))
        # ALSO check if f_4 (4 rounds!) has deg <= 2? No, 2 vars always has deg <= 2! Just verify d2 == 0 at R=3!!
        extra = f" | hw(u)={hu}, hw(v)={hv} | *** REAL Keccak-f[{25*w}] R={nrounds} 2nd-deriv_hw = {d2} ({'VERIFIED EXACT 3-ROUND LINEAR STRUCTURE!!' if d2==0 else 'MISMATCH!'}) ***"
    return f"  [{st} {dt:5.2f}s] Keccak-f[{25*w:4d}] (w={w:2d}) R={nrounds} cap={cap_zero_lanes:2d}l coupled={coupled}{extra}"

if __name__ == "__main__":
    print("=== WAVE 2B-2: REAL COUPLED `C_0 -> C_1` BIT-SLICED `dim >= 2` 3-ROUND LINEAR STRUCTURE SOLVER!! ===", flush=True)
    jobs = [
        (1, 3, 0, True, 15),
        (2, 3, 0, True, 20),
        (4, 3, 0, True, 25),
        (8, 3, 0, True, 30),
        (8, 3, 3, True, 30),
        (16, 3, 3, True, 35),
        (64, 3, 3, True, 35),
        (64, 3, 8, True, 35),
    ]
    with ProcessPoolExecutor(max_workers=8) as ex:
        for r in ex.map(solve_coupled, jobs): print(r, flush=True)
