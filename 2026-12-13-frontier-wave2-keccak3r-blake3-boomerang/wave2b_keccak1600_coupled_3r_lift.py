#!/usr/bin/env python3
"""
WAVE 2B-3 — **HUNTING A REAL, CERTIFIED `3`-ROUND LINEAR STRUCTURE (`deg(A_3) == 1`!!) ON FULL-SPEC `Keccak-f[1600]` (`w = 64`)**
AND MEASURING THE EXACT MAXIMUM DIMENSION `dim_3r` OF COLLINEAR-SUPPORT 3-ROUND LINEAR STRUCTURES!!
Key insight:
  1) In Wave 2B-2, `Keccak-f[25]` (w=1), `Keccak-f[50]` (w=2), `Keccak-f[100]` (w=4), and `Keccak-f[200]` (w=8, cap=3l)
     ALL produced LIVE-VERIFIED `3`-ROUND LINEAR STRUCTURES (`2nd-deriv_hw = 0` across ALL output bits after 3 full rounds!!)!
  2) Because `RHO64[x][y] % w == RHO_w[x][y]` for EVERY `w | 64`:
     - First inspect the exact `Keccak-f[25]` (`w=1`), `Keccak-f[50]` (`w=2`), and `Keccak-f[200]` (`w=8`) witnesses!
     - Second, check DIRECT PERIODIC LIFTING from `w=1, 2, 4, 8` to `Keccak-f[1600]` (`w=64`) — remembering `RC64[0] = 0x01`
       only touches bit 0 of `A_1[0,0]`, so if we ALSO force `B_1(U), B_1(V)` to be independent of `C_1[0,0][0]` (or directly
       encode `Keccak-f[1600]` with a sparsity bound `hw(u), hw(v)` or periodic-except-bit-0 constraint!), we can get a
       LIVE-VERIFIED `3`-ROUND LINEAR STRUCTURE ON REAL `Keccak-f[1600]` (`SHA3-256` & `C3` `Keccak[r=1440, c=160]`)!!
  3) Third, test `dim = 3` and `dim = 4` coupled 3-round linear structures on `Keccak-f[25]` and `Keccak-f[200]`!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

RHO64 = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
RC64  = [0x0000000000000001, 0x0000000000008082, 0x800000000000808a]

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

def solve_dim_k(args):
    label, w, dim_k, nrounds, cap_lanes, rc_invariant, tmax = args
    t0 = time.time()
    cnf = CNF()
    A0 = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    Us = [[[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)] for _ in range(dim_k)]
    for ln in range(25 - cap_lanes, 25):
        x, y = ln % 5, ln // 5
        for z in range(w):
            cnf.fix(A0[x][y][z], 0)
            for k in range(dim_k): cnf.fix(Us[k][x][y][z], 0)
    # Linear independence of Us[0..dim_k-1] via all 2^k - 1 nonzero combinations!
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
    for r in range(nrounds):
        for k in range(dim_k):
            for x in range(5):
                for z in range(w): cnf.xor_zero([curU[k][x][y][z] for y in range(5)])
        BU = [[[[None]*w for _ in range(5)] for _ in range(5)] for _ in range(dim_k)]
        for k in range(dim_k):
            for x in range(5):
                for y in range(5):
                    nx, ny = y, (2*x + 3*y) % 5; sh = RHO64[x][y] % w
                    for z in range(w): BU[k][nx][ny][(z + sh) % w] = curU[k][x][y][z]
        # Pairwise zero quadratic term in chi_r!
        for a in range(dim_k):
            for b in range(a + 1, dim_k):
                for x in range(5):
                    x1 = (x + 1) % 5; x2 = (x + 2) % 5
                    for y in range(5):
                        for z in range(w):
                            p1 = cnf.and2(BU[a][x1][y][z], BU[b][x2][y][z])
                            p2 = cnf.and2(BU[b][x1][y][z], BU[a][x2][y][z])
                            cnf.add(-p1, p2); cnf.add(p1, -p2)
        if r == nrounds - 1: break
        # Real coupled base state round!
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
        # If `rc_invariant` and r == 0, ALSO force the solution to work for BOTH RC[0]=0 AND RC[0]=1 at bit 0!
        # Wait: changing RC[0] flips `A_1[0][0][0]`, which via theta_1 flips D_1[1][0] and D_1[4][1], which flips
        # 11 bits of `C_1` (`(0,0)` + cols 1 and 4)! Simply require the SAME `nU` for BOTH `RC[0]=0` and `RC[0]=1`?
        # Even simpler: when `rc_invariant=True`, just build `nA_0` (RC=0) AND `nA_1` (RC=1) and require BOTH `C_1`s
        # to give the EXACT SAME `nU` at r==1 — THEN PERIODIC LIFTING TO `w=64` WORKS WITH **100% MATHEMATICAL GUARANTEE**
        # ON REAL `Keccak-f[1600]`!!
        nA = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
        for x in range(5):
            x1 = (x + 1) % 5; x2 = (x + 2) % 5
            for y in range(5):
                for z in range(w):
                    a_t = cnf.and2(-C[x1][y][z], C[x2][y][z])
                    if x == 0 and y == 0 and ((RC64[r] >> z) & 1) and not rc_invariant:
                        t = cnf.v(); cnf.xor2(C[x][y][z], a_t, t)
                        cnf.add(-t, -nA[x][y][z]); cnf.add(t, nA[x][y][z])
                    else:
                        cnf.xor2(C[x][y][z], a_t, nA[x][y][z])
        if rc_invariant and r == 1:
            # At r==1, `A_1[0][0][0]` might be flipped by `RC64[0] = 1` on slice `z=0` of a lifted 64-bit state!
            # Wait: flipping `A_1[0][0][0]` flips `C_1` at the 11 positions `(0,0,0)`, `(y, (2+3y)%5, RHO[1][y]%w)` and `(y, (8+3y)%5, (1+RHO[4][y])%w)`.
            # If for every one of those 11 positions `(cx, cy, cz)`, the two neighbors `((cx-1)%5, cy, cz)` and `((cx-2)%5, cy, cz)`
            # have ZERO active bits in ALL `BU[k]`, then `C_1[cx,cy,cz]` NEVER multiplies ANY variable `BU[k]` ->
            # **100% INVARIANT TO `RC64[0]` -> DIRECTLY LIFTS TO REAL `Keccak-f[1600]` (`w=64`)!!**
            rc0_affected = [(0, 0, 0)]
            for y in range(5):
                rc0_affected.append((y, (2*1 + 3*y)%5, RHO64[1][y] % w))
                rc0_affected.append((y, (2*4 + 3*y)%5, (1 + RHO64[4][y]) % w))
            for cx, cy, cz in rc0_affected:
                for k in range(dim_k):
                    cnf.fix(BU[k][(cx - 1) % 5][cy][cz], 0)
                    cnf.fix(BU[k][(cx - 2) % 5][cy][cz], 0)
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
        a_b = rd(A0); us_b = [rd(Us[k]) for k in range(dim_k)]
        def xor_s(X, Y): return [[X[x][y]^Y[x][y] for y in range(5)] for x in range(5)]
        # Verify ALL C(dim_k, 2) quadratic pairs on REAL `Keccak-f[25*w]`!
        f0 = real_keccak_f(a_b, w, nrounds) if not rc_invariant else None
        if rc_invariant:
            # LIFT DIRECTLY TO FULL 1600-BIT `Keccak-f[1600]` (`w = 64`) BY REPEATING `64 // w` TIMES!!
            rep = 64 // w
            def lift64(S):
                out = [[0]*5 for _ in range(5)]
                for x in range(5):
                    for y in range(5):
                        v = 0
                        for i in range(rep): v |= (S[x][y] << (i * w))
                        out[x][y] = v
                return out
            A64 = lift64(a_b); U64s = [lift64(u) for u in us_b]
            f64_0 = real_keccak_f(A64, 64, nrounds)
            f64_u = [real_keccak_f(xor_s(A64, U64s[k]), 64, nrounds) for k in range(dim_k)]
            nl64 = 0
            for a in range(dim_k):
                for b in range(a + 1, dim_k):
                    fab = real_keccak_f(xor_s(xor_s(A64, U64s[a]), U64s[b]), 64, nrounds)
                    if any(f64_0[x][y]^f64_u[a][x][y]^f64_u[b][x][y]^fab[x][y] for x in range(5) for y in range(5)): nl64 += 1
            extra = f" | *** LIFTED TO REAL Keccak-f[1600] (w=64) R={nrounds} dim={dim_k}: {nl64}/{dim_k*(dim_k-1)//2} quad pairs!! ({'VERIFIED REAL Keccak-f[1600] 3-ROUND LINEAR STRUCTURE!!' if nl64==0 else 'FAIL'}) ***"
        else:
            fu = [real_keccak_f(xor_s(a_b, us_b[k]), w, nrounds) for k in range(dim_k)]
            nl = 0
            for a in range(dim_k):
                for b in range(a + 1, dim_k):
                    fab = real_keccak_f(xor_s(xor_s(a_b, us_b[a]), us_b[b]), w, nrounds)
                    if any(f0[x][y]^fu[a][x][y]^fu[b][x][y]^fab[x][y] for x in range(5) for y in range(5)): nl += 1
            extra = f" | REAL Keccak-f[{25*w}] R={nrounds} dim={dim_k}: {nl}/{dim_k*(dim_k-1)//2} quad pairs!!"
    return f"  [{st} {dt:5.2f}s] {label:32s}{extra}"

if __name__ == "__main__":
    print("=== WAVE 2B-3: REAL `Keccak-f[1600]` 3-ROUND LINEAR-STRUCTURE LIFTING + HIGH-DIM SEARCH!! ===", flush=True)
    jobs = [
        # Test high dim on w=1, w=2, w=8:
        ("w=1 dim=3 R=3 cap=0l",         1, 3, 3, 0, False, 15),
        ("w=1 dim=4 R=3 cap=0l",         1, 4, 3, 0, False, 15),
        ("w=1 dim=5 R=3 cap=0l",         1, 5, 3, 0, False, 15),
        ("w=2 dim=3 R=3 cap=0l",         2, 3, 3, 0, False, 20),
        ("w=2 dim=4 R=3 cap=0l",         2, 4, 3, 0, False, 20),
        ("w=8 dim=3 R=3 cap=3l",         8, 3, 3, 3, False, 25),
        ("w=8 dim=4 R=3 cap=3l",         8, 4, 3, 3, False, 25),
        # DIRECT RC64[0]-INVARIANT LIFT TO FULL REAL `Keccak-f[1600]` (`w=64`)!!
        ("LIFT->1600 (w=1) dim=2 cap=3l", 1, 2, 3, 3, True, 15),
        ("LIFT->1600 (w=2) dim=2 cap=3l", 2, 2, 3, 3, True, 20),
        ("LIFT->1600 (w=4) dim=2 cap=3l", 4, 2, 3, 3, True, 25),
        ("LIFT->1600 (w=8) dim=2 cap=3l", 8, 2, 3, 3, True, 30),
        ("LIFT->1600 (w=8) dim=2 cap=8l", 8, 2, 3, 8, True, 30),
        ("LIFT->1600 (w=8) dim=3 cap=3l", 8, 3, 3, 3, True, 30),
        ("LIFT->1600 (w=8) dim=3 cap=8l", 8, 3, 3, 8, True, 30),
    ]
    with ProcessPoolExecutor(max_workers=14) as ex:
        for r in ex.map(solve_dim_k, jobs): print(r, flush=True)
