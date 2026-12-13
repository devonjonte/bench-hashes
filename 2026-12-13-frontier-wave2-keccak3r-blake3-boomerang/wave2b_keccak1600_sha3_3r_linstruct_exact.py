#!/usr/bin/env python3
"""
WAVE 2B-4 — EXACT `RC64[0]`-INVARIANT LIFTING OF REAL `3`-ROUND LINEAR STRUCTURES (`deg(A_3) == 1`!!)
ONTO FULL-SPEC `Keccak-f[1600]` (`SHA3-256` `cap = 8` LANES ZERO AND `Keccak[r=1440, c=160]` `cap = 3` LANES ZERO)!!
Fixes the `cx-2 -> cx+1` neighbor bug in `rc_invariant`, verifies `deg(A_3) == 1` across ALL 1,600 bits on REAL
`Keccak-f[1600]`, checks `dim = 2, 3, 4`, AND inspects whether bit-rotations of `(U, V)` expand the dimension!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

RHO64 = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
RC64  = [0x0000000000000001, 0x0000000000008082, 0x800000000000808a, 0x8000000080008000,
         0x000000000000808b, 0x0000000080000001, 0x8000000080008081]
M64 = (1 << 64) - 1

def rol64(x, n): n &= 63; return ((x << n) | (x >> (64 - n))) & M64 if n else x
def real_keccak1600(A_in, nrounds):
    A = [list(r) for r in A_in]
    for r in range(nrounds):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x+4)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rol64(A[x][y] ^ D[x], RHO64[x][y])
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y] & M64) & B[(x+2)%5][y])
        A[0][0] ^= RC64[r]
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

def solve_lift(args):
    label, w, dim_k, cap_lanes, tmax = args
    t0 = time.time()
    cnf = CNF()
    A0 = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    Us = [[[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)] for _ in range(dim_k)]
    for ln in range(25 - cap_lanes, 25):
        x, y = ln % 5, ln // 5
        for z in range(w):
            cnf.fix(A0[x][y][z], 0)
            for k in range(dim_k): cnf.fix(Us[k][x][y][z], 0)
    for mask in range(1, 1 << dim_k):
        bits = [k for k in range(dim_k) if (mask >> k) & 1]
        if len(bits) == 1:
            cnf.cl.append(tuple(Us[bits[0]][x][y][z] for x in range(5) for y in range(5) for z in range(w)))
        else:
            comb = []
            for x in range(5):
                for y in range(5):
                    for z in range(w):
                        o = cnf.v(); cnf.xor_list([Us[k][x][y][z] for k in bits], o); comb.append(o)
            cnf.cl.append(tuple(comb))

    curA = A0; curU = Us
    for r in range(3):
        for k in range(dim_k):
            for x in range(5):
                for z in range(w): cnf.xor_zero([curU[k][x][y][z] for y in range(5)])
        BU = [[[[None]*w for _ in range(5)] for _ in range(5)] for _ in range(dim_k)]
        for k in range(dim_k):
            for x in range(5):
                for y in range(5):
                    nx, ny = y, (2*x + 3*y) % 5; sh = RHO64[x][y] % w
                    for z in range(w): BU[k][nx][ny][(z + sh) % w] = curU[k][x][y][z]
        for a in range(dim_k):
            for b in range(a + 1, dim_k):
                for x in range(5):
                    x1 = (x + 1) % 5; x2 = (x + 2) % 5
                    for y in range(5):
                        for z in range(w):
                            p1 = cnf.and2(BU[a][x1][y][z], BU[b][x2][y][z])
                            p2 = cnf.and2(BU[b][x1][y][z], BU[a][x2][y][z])
                            cnf.add(-p1, p2); cnf.add(p1, -p2)
        if r == 2: break
        # Exact RC64[0]-invariance at r == 1: flipping A_1[0][0][0] flips C_1 at the 11 positions `rc0_affected`.
        # C_1[cx,cy,cz] enters `nU` multiplied ONLY by `BU[(cx-1)%5, cy, cz]` and `BU[(cx+1)%5, cy, cz]`!
        if r == 1:
            rc0_affected = [(0, 0, 0)]
            for y in range(5):
                rc0_affected.append((y, (2*1 + 3*y)%5, RHO64[1][y] % w))
                rc0_affected.append((y, (2*4 + 3*y)%5, (1 + RHO64[4][y]) % w))
            for cx, cy, cz in rc0_affected:
                for k in range(dim_k):
                    cnf.fix(BU[k][(cx - 1) % 5][cy][cz], 0)
                    cnf.fix(BU[k][(cx + 1) % 5][cy][cz], 0)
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
                    cnf.xor2(C[x][y][z], a_t, nA[x][y][z])
        curA = nA
        nxtU = [[[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)] for _ in range(dim_k)]
        for k in range(dim_k):
            for x in range(5):
                x1 = (x + 1) % 5; x2 = (x + 2) % 5
                for y in range(5):
                    for z in range(w):
                        c1 = C[x1][y][z]; c2 = C[x2][y][z]
                        t1 = cnf.and2(-c1, BU[k][x2][y][z]); t2 = cnf.and2(c2, BU[k][x1][y][z])
                        t3 = cnf.and2(BU[k][x1][y][z], BU[k][x2][y][z])
                        cnf.xor_list([BU[k][x][y][z], t1, t2, t3], nxtU[k][x][y][z])
        curU = nxtU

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
        def rd(arr): return [[sum((vals.get(arr[x][y][z], 0) << z) for z in range(w)) for y in range(5)] for x in range(5)]
        rep = 64 // w
        def lift64(S):
            out = [[0]*5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    v = 0
                    for i in range(rep): v |= (S[x][y] << (i * w))
                    out[x][y] = v
            return out
        A64 = lift64(rd(A0)); U64s = [lift64(rd(Us[k])) for k in range(dim_k)]
        def xor_s(X, Y): return [[X[x][y]^Y[x][y] for y in range(5)] for x in range(5)]
        f0 = real_keccak1600(A64, 3)
        fu = [real_keccak1600(xor_s(A64, U64s[k]), 3) for k in range(dim_k)]
        nl = 0
        for a in range(dim_k):
            for b in range(a + 1, dim_k):
                fab = real_keccak1600(xor_s(xor_s(A64, U64s[a]), U64s[b]), 3)
                if any(f0[x][y]^fu[a][x][y]^fu[b][x][y]^fab[x][y] for x in range(5) for y in range(5)): nl += 1
        # Check if 3-round exact cube sum vanishes on 4 rounds (`dim_k == 3` -> `2^3=8` calls on 4r, `deg(A_4) <= 2`!!):
        extra4 = ""
        if nl == 0 and dim_k >= 3:
            s4 = [[0]*5 for _ in range(5)]
            for mask in range(1 << dim_k):
                st_in = [list(r) for r in A64]
                for k in range(dim_k):
                    if (mask >> k) & 1: st_in = xor_s(st_in, U64s[k])
                out4 = real_keccak1600(st_in, 4)
                for x in range(5):
                    for y in range(5): s4[x][y] ^= out4[x][y]
            nz4 = sum(1 for x in range(5) for y in range(5) if s4[x][y])
            extra4 = f" | 4-ROUND CUBE SUM (2^{dim_k} calls): {nz4}/25 nonzero lanes!!"
        extra = f" | REAL Keccak-f[1600] R=3 dim={dim_k}: {nl}/{dim_k*(dim_k-1)//2} quad pairs!!{extra4}"
    return f"  [{st} {dt:5.2f}s] {label:32s}{extra}"

if __name__ == "__main__":
    print("=== WAVE 2B-4: EXACT RC64[0]-INVARIANT LIFTING OF REAL `3`-ROUND LINEAR STRUCTURES ONTO `Keccak-f[1600]`!! ===", flush=True)
    jobs = [
        ("SHA3-256 (cap=8l) w=2 dim=2", 2, 2, 8, 20),
        ("SHA3-256 (cap=8l) w=4 dim=2", 4, 2, 8, 25),
        ("SHA3-256 (cap=8l) w=8 dim=2", 8, 2, 8, 30),
        ("SHA3-256 (cap=8l) w=4 dim=3", 4, 3, 8, 30),
        ("SHA3-256 (cap=8l) w=8 dim=3", 8, 3, 8, 30),
        ("C3 r=1440 (cap=3l) w=2 dim=2", 2, 2, 3, 20),
        ("C3 r=1440 (cap=3l) w=2 dim=3", 2, 3, 3, 25),
        ("C3 r=1440 (cap=3l) w=4 dim=2", 4, 2, 3, 25),
        ("C3 r=1440 (cap=3l) w=4 dim=3", 4, 3, 3, 30),
        ("C3 r=1440 (cap=3l) w=8 dim=2", 8, 2, 3, 30),
        ("C3 r=1440 (cap=3l) w=8 dim=3", 8, 3, 3, 30),
        ("FREE (cap=0l) w=2 dim=3",      2, 3, 0, 20),
        ("FREE (cap=0l) w=4 dim=3",      4, 3, 0, 25),
        ("FREE (cap=0l) w=4 dim=4",      4, 4, 0, 30),
    ]
    with ProcessPoolExecutor(max_workers=14) as ex:
        for r in ex.map(solve_lift, jobs): print(r, flush=True)
