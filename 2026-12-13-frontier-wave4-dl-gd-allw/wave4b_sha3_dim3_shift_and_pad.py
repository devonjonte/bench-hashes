#!/usr/bin/env python3
"""
WAVE 4B — `H2` (`SHA3-256`):
1) Holding our Wave 3B verified `SHA3-256` (`cap = 8` zero lanes!) 3-round linear structure's `(A64, U64)` FIXED,
   check in `kissat` whether a SECOND linearly independent 3-round invariant shift `w_2` (`w_2 != 0, w_2 != w_1`,
   `deg(A_3) == 1` on `span(U, U^w_1, U^w_2)`) exists — testing `dim = 3` on REAL `SHA3-256` in < 1 second!!
2) Also check if `SHA3-256` (`cap = 8` zero lanes + REAL NIST `0x86` final byte padding at bits 56..63 of lane 16!)
   admits a 3-round linear structure (`dim = 2`) with `w = 4` or `w = 8` (remember lane 16 = `(1, 3)` had nibble `1` in
   `U`, `0` in `V`, `3` in `A` -> let's check if fixing the top byte of lane 16 to `0x86` on slice 15 keeps `deg(A_3) == 1`!!)!
"""
import subprocess, tempfile, os, time
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave2b_keccak1600_sha3_3r_linstruct_exact as W

RHO64 = W.RHO64
# Exact verified nibbles from Wave 3B (y=0..4, x=0..4):
A_nib_yx = [[0xf,0xf,0x5,0x5,0x9],[0x5,0x4,0xb,0x2,0xa],[0xb,0xf,0xc,0x9,0xb],[0x9,0x3,0x0,0x0,0x0],[0x0,0x0,0x0,0x0,0x0]]
U_nib_yx = [[0x0,0xc,0x1,0xa,0x5],[0xa,0x0,0x4,0x2,0x4],[0x8,0xd,0x5,0x8,0x1],[0x2,0x1,0x0,0x0,0x0],[0x0,0x0,0x0,0x0,0x0]]
V_nib_yx = [[0x2,0xc,0x0,0x8,0x5],[0xa,0x0,0x5,0x2,0x4],[0x8,0xc,0x5,0xa,0x1],[0x0,0x0,0x0,0x0,0x0],[0x0,0x0,0x0,0x0,0x0]]
# Transpose to [x][y]:
A_nib = [[A_nib_yx[y][x] for y in range(5)] for x in range(5)]
U_nib = [[U_nib_yx[y][x] for y in range(5)] for x in range(5)]
V_nib = [[V_nib_yx[y][x] for y in range(5)] for x in range(5)]

# TEST 1: Fix A0 = A_nib, U0 = U_nib, U1 = V_nib (on w=4), and ask kissat for ANY third vector W2 (cap=8l zero,
# linearly independent of {U0, U1}, RC64[0]-invariant!) making span(U0, U1, W2) a dim=3 3-round linear structure!
cnf = W.CNF(); w = 4
A0 = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
Us = [[[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)] for _ in range(3)]
for x in range(5):
    for y in range(5):
        for z in range(w):
            cnf.fix(A0[x][y][z], (A_nib[x][y] >> z) & 1)
            cnf.fix(Us[0][x][y][z], (U_nib[x][y] >> z) & 1)
            cnf.fix(Us[1][x][y][z], (V_nib[x][y] >> z) & 1)
            if x + 5*y >= 17: cnf.fix(Us[2][x][y][z], 0)
# Require Us[2] != 0, Us[2] != U0, Us[2] != U1, Us[2] != U0^U1!
for target in ([[0]*5 for _ in range(5)], U_nib, V_nib, [[U_nib[x][y]^V_nib[x][y] for y in range(5)] for x in range(5)]):
    diff = []
    for x in range(5):
        for y in range(5):
            for z in range(w):
                bit = (target[x][y] >> z) & 1
                diff.append(-Us[2][x][y][z] if bit else Us[2][x][y][z])
    cnf.cl.append(tuple(diff))

curA, curU = A0, Us
for r in range(3):
    for k in range(3):
        for x in range(5):
            for z in range(w): cnf.xor_zero([curU[k][x][y][z] for y in range(5)])
    BU = [[[[None]*w for _ in range(5)] for _ in range(5)] for _ in range(3)]
    for k in range(3):
        for x in range(5):
            for y in range(5):
                nx, ny = y, (2*x + 3*y) % 5; sh = RHO64[x][y] % w
                for z in range(w): BU[k][nx][ny][(z + sh) % w] = curU[k][x][y][z]
    for a in range(3):
        for b in range(a+1, 3):
            for x in range(5):
                x1=(x+1)%5; x2=(x+2)%5
                for y in range(5):
                    for z in range(w):
                        p1 = cnf.and2(BU[a][x1][y][z], BU[b][x2][y][z]); p2 = cnf.and2(BU[b][x1][y][z], BU[a][x2][y][z])
                        cnf.add(-p1, p2); cnf.add(p1, -p2)
    if r == 2: break
    if r == 1:
        rc0 = [(0,0,0)] + [(y, (2+3*y)%5, RHO64[1][y]%w) for y in range(5)] + [(y, (8+3*y)%5, (1+RHO64[4][y])%w) for y in range(5)]
        for cx, cy, cz in rc0:
            cnf.fix(BU[2][(cx-1)%5][cy][cz], 0); cnf.fix(BU[2][(cx+1)%5][cy][cz], 0)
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
        x1=(x+1)%5; x2=(x+2)%5
        for y in range(5):
            for z in range(w):
                at = cnf.and2(-C[x1][y][z], C[x2][y][z]); cnf.xor2(C[x][y][z], at, nA[x][y][z])
    curA = nA
    nxtU = [[[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)] for _ in range(3)]
    for k in range(3):
        for x in range(5):
            x1=(x+1)%5; x2=(x+2)%5
            for y in range(5):
                for z in range(w):
                    c1=C[x1][y][z]; c2=C[x2][y][z]
                    t1=cnf.and2(-c1, BU[k][x2][y][z]); t2=cnf.and2(c2, BU[k][x1][y][z]); t3=cnf.and2(BU[k][x1][y][z], BU[k][x2][y][z])
                    cnf.xor_list([BU[k][x][y][z], t1, t2, t3], nxtU[k][x][y][z])
    curU = nxtU

with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
    fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
    for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
t0 = time.time()
p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=15", fn], capture_output=True, text=True)
os.unlink(fn)
print(f"=== WAVE 4B-1: FIXING (A64, U64, V64), DOES A 3RD VECTOR W2 EXIST (`dim=3` ON SHA3-256)? {'SAT!!' if p.returncode==10 else ('PROVEN UNSAT!!' if p.returncode==20 else 'TO')} ({time.time()-t0:.3f}s) ===", flush=True)

# TEST 2: Real NIST FIPS 202 `SHA3-256` 135-byte padding (`lane 16 = (1,3)` top byte = `0x86`, U and V ZERO on lane 16!)
# Check if `cap_lanes = 9` (fixing ALL of lane 16 `(1,3)` to zero in U and V, AND fixing bits of lane 16 in A0!)
# still yields a REAL 135-BYTE NIST FIPS 202 `SHA3-256` 3-ROUND LINEAR STRUCTURE!!
# Wait: if U and V are ZERO in lanes 16..24 (`cap_lanes = 9` for U, V), and A0 is FREE in lane 16 (or even fixed to `0x86`!),
# test `cap_lanes = 9` (for U, V) with `w = 4` AND `w = 8` (where `0x86` is an EXACT 8-bit periodic byte!!)!!
for w_test, pad_byte in [(4, None), (8, 0x86)]:
    cnf2 = W.CNF()
    A0 = [[[cnf2.v() for _ in range(w_test)] for _ in range(5)] for _ in range(5)]
    Us = [[[[cnf2.v() for _ in range(w_test)] for _ in range(5)] for _ in range(5)] for _ in range(2)]
    for ln in range(16, 25):
        x, y = ln % 5, ln // 5
        for z in range(w_test):
            cnf2.fix(Us[0][x][y][z], 0); cnf2.fix(Us[1][x][y][z], 0)
            if ln >= 17: cnf2.fix(A0[x][y][z], 0)
            elif pad_byte is not None: cnf2.fix(A0[x][y][z], (pad_byte >> z) & 1)
    cnf2.cl.append(tuple(Us[0][x][y][z] for x in range(5) for y in range(5) for z in range(w_test)))
    cnf2.cl.append(tuple(Us[1][x][y][z] for x in range(5) for y in range(5) for z in range(w_test)))
    duv = [cnf2.v() for _ in range(25*w_test)]
    idx = 0
    for x in range(5):
        for y in range(5):
            for z in range(w_test): cnf2.xor2(Us[0][x][y][z], Us[1][x][y][z], duv[idx]); idx += 1
    cnf2.cl.append(tuple(duv))
    curA, curU = A0, Us
    for r in range(3):
        for k in range(2):
            for x in range(5):
                for z in range(w_test): cnf2.xor_zero([curU[k][x][y][z] for y in range(5)])
        BU = [[[[None]*w_test for _ in range(5)] for _ in range(5)] for _ in range(2)]
        for k in range(2):
            for x in range(5):
                for y in range(5):
                    nx, ny = y, (2*x + 3*y) % 5; sh = RHO64[x][y] % w_test
                    for z in range(w_test): BU[k][nx][ny][(z + sh) % w_test] = curU[k][x][y][z]
        for x in range(5):
            x1=(x+1)%5; x2=(x+2)%5
            for y in range(5):
                for z in range(w_test):
                    p1=cnf2.and2(BU[0][x1][y][z], BU[1][x2][y][z]); p2=cnf2.and2(BU[1][x1][y][z], BU[0][x2][y][z])
                    cnf2.add(-p1, p2); cnf2.add(p1, -p2)
        if r == 2: break
        if r == 1:
            rc0 = [(0,0,0)] + [(y, (2+3*y)%5, RHO64[1][y]%w_test) for y in range(5)] + [(y, (8+3*y)%5, (1+RHO64[4][y])%w_test) for y in range(5)]
            for cx, cy, cz in rc0:
                for k in range(2): cnf2.fix(BU[k][(cx-1)%5][cy][cz], 0); cnf2.fix(BU[k][(cx+1)%5][cy][cz], 0)
        Cc = [[cnf2.v() for _ in range(w_test)] for _ in range(5)]
        for x in range(5):
            for z in range(w_test): cnf2.xor_list([curA[x][y][z] for y in range(5)], Cc[x][z])
        Dc = [[cnf2.v() for _ in range(w_test)] for _ in range(5)]
        for x in range(5):
            for z in range(w_test): cnf2.xor2(Cc[(x+4)%5][z], Cc[(x+1)%5][(z-1)%w_test], Dc[x][z])
        C = [[[None]*w_test for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                nx, ny = y, (2*x + 3*y) % 5; sh = RHO64[x][y] % w_test
                for z in range(w_test):
                    t = cnf2.v(); cnf2.xor2(curA[x][y][z], Dc[x][z], t); C[nx][ny][(z + sh) % w_test] = t
        nA = [[[cnf2.v() for _ in range(w_test)] for _ in range(5)] for _ in range(5)]
        for x in range(5):
            x1=(x+1)%5; x2=(x+2)%5
            for y in range(5):
                for z in range(w_test):
                    at = cnf2.and2(-C[x1][y][z], C[x2][y][z]); cnf2.xor2(C[x][y][z], at, nA[x][y][z])
        curA = nA
        nxtU = [[[[cnf2.v() for _ in range(w_test)] for _ in range(5)] for _ in range(5)] for _ in range(2)]
        for k in range(2):
            for x in range(5):
                x1=(x+1)%5; x2=(x+2)%5
                for y in range(5):
                    for z in range(w_test):
                        c1=C[x1][y][z]; c2=C[x2][y][z]
                        t1=cnf2.and2(-c1, BU[k][x2][y][z]); t2=cnf2.and2(c2, BU[k][x1][y][z]); t3=cnf2.and2(BU[k][x1][y][z], BU[k][x2][y][z])
                        cnf2.xor_list([BU[k][x][y][z], t1, t2, t3], nxtU[k][x][y][z])
        curU = nxtU
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn2 = f.name; f.write(f"p cnf {cnf2.nv} {len(cnf2.cl)}\n")
        for cl in cnf2.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p2 = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=25", fn2], capture_output=True, text=True)
    os.unlink(fn2)
    extra = ""
    if p2.returncode == 10:
        vals = {}
        for ln in p2.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        def lift(arr):
            rep = 64 // w_test
            return [[sum(sum((vals.get(arr[x][y][z],0)<<z) for z in range(w_test)) << (w_test*i) for i in range(rep)) for y in range(5)] for x in range(5)]
        A64, U64, V64 = lift(A0), lift(Us[0]), lift(Us[1])
        def xor_s(X, Y): return [[X[x][y]^Y[x][y] for y in range(5)] for x in range(5)]
        f0 = W.real_keccak1600(A64, 3); fu = W.real_keccak1600(xor_s(A64,U64), 3); fv = W.real_keccak1600(xor_s(A64,V64), 3); fuv = W.real_keccak1600(xor_s(xor_s(A64,U64),V64), 3)
        d2 = sum((f0[x][y]^fu[x][y]^fv[x][y]^fuv[x][y]).bit_count() for x in range(5) for y in range(5))
        extra = f" | REAL 135B NIST SHA3-256 R=3 2nd-deriv_hw = {d2} (lane16=0x{A64[1][3]:016x})!!"
    print(f"=== WAVE 4B-2: REAL NIST SHA3-256 (U,V zero in lane 16..24, pad={hex(pad_byte) if pad_byte else 'free'}, w={w_test}): {'SAT' if p2.returncode==10 else ('UNSAT' if p2.returncode==20 else 'TO')} ({time.time()-t0:.2f}s){extra} ===", flush=True)
