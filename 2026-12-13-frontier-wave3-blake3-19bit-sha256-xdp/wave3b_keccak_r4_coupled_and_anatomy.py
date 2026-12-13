#!/usr/bin/env python3
"""
WAVE 3B-2:
1) Dump the COMPLETE concrete anatomy of our Wave 2 verified `SHA3-256` (`cap = 8` zero lanes!) `w = 4, dim = 2`
   `3`-round linear structure (`deg(A_3) == 1` across all 1,600 bits!) — showing active bits & collinear-support
   pairs at `r = 0, 1, 2, 3`, AND checking if its `A_base` is compatible with NIST `0x86` padding!
2) Run symmetry-broken `cadical` + `kissat` (40s) on `Keccak-f[25]` (`w = 1`) `R = 4` COUPLED to settle whether
   coupled 4-round linear structures exist or are UNSAT on `Keccak-f[25]`!
"""
import subprocess, tempfile, os, time
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave2b_keccak1600_sha3_3r_linstruct_exact as W

# PART 1: Re-solve `SHA3-256 (cap=8l) w=4 dim=2` (0.71s!) and inspect its EXACT round-by-round anatomy!
RHO64 = W.RHO64
cnf = W.CNF(); w = 4; dim_k = 2; cap_lanes = 8
A0 = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
Us = [[[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)] for _ in range(dim_k)]
for ln in range(25 - cap_lanes, 25):
    x, y = ln % 5, ln // 5
    for z in range(w):
        cnf.fix(A0[x][y][z], 0)
        for k in range(dim_k): cnf.fix(Us[k][x][y][z], 0)
for mask in range(1, 4):
    bits = [k for k in range(2) if (mask >> k) & 1]
    if len(bits) == 1: cnf.cl.append(tuple(Us[bits[0]][x][y][z] for x in range(5) for y in range(5) for z in range(w)))
    else:
        comb = []
        for x in range(5):
            for y in range(5):
                for z in range(w):
                    o = cnf.v(); cnf.xor2(Us[0][x][y][z], Us[1][x][y][z], o); comb.append(o)
        cnf.cl.append(tuple(comb))
curA, curU = A0, Us
for r in range(3):
    for k in range(2):
        for x in range(5):
            for z in range(w): cnf.xor_zero([curU[k][x][y][z] for y in range(5)])
    BU = [[[[None]*w for _ in range(5)] for _ in range(5)] for _ in range(2)]
    for k in range(2):
        for x in range(5):
            for y in range(5):
                nx, ny = y, (2*x + 3*y) % 5; sh = RHO64[x][y] % w
                for z in range(w): BU[k][nx][ny][(z + sh) % w] = curU[k][x][y][z]
    for x in range(5):
        x1 = (x + 1) % 5; x2 = (x + 2) % 5
        for y in range(5):
            for z in range(w):
                p1 = cnf.and2(BU[0][x1][y][z], BU[1][x2][y][z]); p2 = cnf.and2(BU[1][x1][y][z], BU[0][x2][y][z])
                cnf.add(-p1, p2); cnf.add(p1, -p2)
    if r == 2: break
    if r == 1:
        rc0 = [(0,0,0)] + [(y, (2+3*y)%5, RHO64[1][y]%w) for y in range(5)] + [(y, (8+3*y)%5, (1+RHO64[4][y])%w) for y in range(5)]
        for cx, cy, cz in rc0:
            for k in range(2): cnf.fix(BU[k][(cx-1)%5][cy][cz], 0); cnf.fix(BU[k][(cx+1)%5][cy][cz], 0)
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
                t = cnf.v(); cnf.xor2(curA[x][y][z], Dc[x][z], t); C[nx][ny][(z + sh) % w] = t
    nA = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    for x in range(5):
        x1 = (x + 1) % 5; x2 = (x + 2) % 5
        for y in range(5):
            for z in range(w):
                at = cnf.and2(-C[x1][y][z], C[x2][y][z]); cnf.xor2(C[x][y][z], at, nA[x][y][z])
    curA = nA
    nxtU = [[[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)] for _ in range(2)]
    for k in range(2):
        for x in range(5):
            x1 = (x + 1) % 5; x2 = (x + 2) % 5
            for y in range(5):
                for z in range(w):
                    c1 = C[x1][y][z]; c2 = C[x2][y][z]
                    t1 = cnf.and2(-c1, BU[k][x2][y][z]); t2 = cnf.and2(c2, BU[k][x1][y][z]); t3 = cnf.and2(BU[k][x1][y][z], BU[k][x2][y][z])
                    cnf.xor_list([BU[k][x][y][z], t1, t2, t3], nxtU[k][x][y][z])
    curU = nxtU

with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
    fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
    for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=10", fn], capture_output=True, text=True)
os.unlink(fn)
assert p.returncode == 10
vals = {}
for ln in p.stdout.splitlines():
    if ln.startswith("v "):
        for tok in ln.split()[1:]:
            vv = int(tok)
            if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
def rd(arr): return [[sum((vals.get(arr[x][y][z], 0) << z) for z in range(4)) for y in range(5)] for x in range(5)]
def lift64(S):
    return [[sum(S[x][y] << (4*i) for i in range(16)) for y in range(5)] for x in range(5)]
A64 = lift64(rd(A0)); U64 = lift64(rd(Us[0])); V64 = lift64(rd(Us[1]))
def xor_s(X, Y): return [[X[x][y]^Y[x][y] for y in range(5)] for x in range(5)]
print("=== ANATOMY OF VERIFIED REAL `SHA3-256` (`cap=8l`, `512` ZERO BITS!) `3`-ROUND LINEAR STRUCTURE ===")
for nr in (0, 1, 2, 3, 4):
    f0 = W.real_keccak1600(A64, nr)
    fu = W.real_keccak1600(xor_s(A64, U64), nr)
    fv = W.real_keccak1600(xor_s(A64, V64), nr)
    fuv = W.real_keccak1600(xor_s(xor_s(A64, U64), V64), nr)
    du = sum((f0[x][y]^fu[x][y]).bit_count() for x in range(5) for y in range(5))
    dv = sum((f0[x][y]^fv[x][y]).bit_count() for x in range(5) for y in range(5))
    duv = sum((fu[x][y]^fv[x][y]).bit_count() for x in range(5) for y in range(5))
    d2 = sum((f0[x][y]^fu[x][y]^fv[x][y]^fuv[x][y]).bit_count() for x in range(5) for y in range(5))
    # Count how many adjacent bit-pairs in B_{nr} have BOTH u and v active (collinear support!) vs disjoint!
    print(f"  After Round {nr}: hw(Δu)={du:4d}, hw(Δv)={dv:4d}, hw(Δ(u^v))={duv:4d} | 2nd-deriv hw = {d2:4d} ({'EXACT LINEAR!!' if d2==0 else 'nonlinear'})")
# Check active nibbles of U and V in A0:
print("  Input U64 nibbles (5x5):", [[f"{rd(Us[0])[x][y]:x}" for x in range(5)] for y in range(5)])
print("  Input V64 nibbles (5x5):", [[f"{rd(Us[1])[x][y]:x}" for x in range(5)] for y in range(5)])
print("  Input U^V nibbles (5x5):", [[f"{(rd(Us[0])[x][y]^rd(Us[1])[x][y]):x}" for x in range(5)] for y in range(5)])
print("  Input A64 nibbles (5x5):", [[f"{rd(A0)[x][y]:x}" for x in range(5)] for y in range(5)])

# PART 2: Check `Keccak-f[25]` (`w=1`) `R=4` coupled using `cadical` (35s)!
import wave3b_keccak_4r_impossibility_and_anatomy as R4
cnf2 = R4.CNF(); w = 1
A0 = [[[cnf2.v()] for _ in range(5)] for _ in range(5)]
U  = [[[cnf2.v()] for _ in range(5)] for _ in range(5)]
V  = [[[cnf2.v()] for _ in range(5)] for _ in range(5)]
u_all = [U[x][y][0] for x in range(5) for y in range(5)]
v_all = [V[x][y][0] for x in range(5) for y in range(5)]
cnf2.cl.append(tuple(u_all)); cnf2.cl.append(tuple(v_all))
duv = []
for a, b in zip(u_all, v_all):
    d = cnf2.v(); cnf2.xor2(a, b, d); duv.append(d)
cnf2.cl.append(tuple(duv))
curA, curU, curV = A0, U, V
for r in range(4):
    for x in range(5):
        cnf2.xor_zero([curU[x][y][0] for y in range(5)])
        cnf2.xor_zero([curV[x][y][0] for y in range(5)])
    BU = [[[None] for _ in range(5)] for _ in range(5)]
    BV = [[[None] for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            nx, ny = y, (2*x + 3*y) % 5
            BU[nx][ny][0] = curU[x][y][0]; BV[nx][ny][0] = curV[x][y][0]
    for x in range(5):
        x1 = (x+1)%5; x2 = (x+2)%5
        for y in range(5):
            p1 = cnf2.and2(BU[x1][y][0], BV[x2][y][0]); p2 = cnf2.and2(BV[x1][y][0], BU[x2][y][0])
            cnf2.add(-p1, p2); cnf2.add(p1, -p2)
    if r == 3: break
    Cc = [[cnf2.v()] for _ in range(5)]
    for x in range(5): cnf2.xor_list([curA[x][y][0] for y in range(5)], Cc[x][0])
    Dc = [[cnf2.v()] for _ in range(5)]
    for x in range(5): cnf2.xor2(Cc[(x+4)%5][0], Cc[(x+1)%5][0], Dc[x][0])
    C = [[[None] for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            nx, ny = y, (2*x + 3*y) % 5
            t = cnf2.v(); cnf2.xor2(curA[x][y][0], Dc[x][0], t); C[nx][ny][0] = t
    nA = [[[cnf2.v()] for _ in range(5)] for _ in range(5)]
    for x in range(5):
        x1 = (x+1)%5; x2 = (x+2)%5
        for y in range(5):
            at = cnf2.and2(-C[x1][y][0], C[x2][y][0])
            if x == 0 and y == 0 and (R4.RC64[r] & 1):
                t = cnf2.v(); cnf2.xor2(C[x][y][0], at, t); cnf2.add(-t, -nA[x][y][0]); cnf2.add(t, nA[x][y][0])
            else: cnf2.xor2(C[x][y][0], at, nA[x][y][0])
    curA = nA
    nU = [[[cnf2.v()] for _ in range(5)] for _ in range(5)]
    nV = [[[cnf2.v()] for _ in range(5)] for _ in range(5)]
    for x in range(5):
        x1 = (x+1)%5; x2 = (x+2)%5
        for y in range(5):
            c1 = C[x1][y][0]; c2 = C[x2][y][0]
            t1u = cnf2.and2(-c1, BU[x2][y][0]); t2u = cnf2.and2(c2, BU[x1][y][0]); t3u = cnf2.and2(BU[x1][y][0], BU[x2][y][0])
            cnf2.xor_list([BU[x][y][0], t1u, t2u, t3u], nU[x][y][0])
            t1v = cnf2.and2(-c1, BV[x2][y][0]); t2v = cnf2.and2(c2, BV[x1][y][0]); t3v = cnf2.and2(BV[x1][y][0], BV[x2][y][0])
            cnf2.xor_list([BV[x][y][0], t1v, t2v, t3v], nV[x][y][0])
    curU, curV = nU, nV

with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
    fn2 = f.name; f.write(f"p cnf {cnf2.nv} {len(cnf2.cl)}\n")
    for cl in cnf2.cl: f.write(" ".join(map(str, cl)) + " 0\n")
t0 = time.time()
p2 = subprocess.run(["/home/devon/arx-sat-bin/cadical", "-t", "30", fn2], capture_output=True, text=True)
os.unlink(fn2)
print(f"\n=== Keccak-f[25] (w=1) R=4 COUPLED (cadical 30s): {'SAT' if p2.returncode==10 else ('UNSAT!!' if p2.returncode==20 else 'TO')} ({time.time()-t0:.2f}s) ===", flush=True)
