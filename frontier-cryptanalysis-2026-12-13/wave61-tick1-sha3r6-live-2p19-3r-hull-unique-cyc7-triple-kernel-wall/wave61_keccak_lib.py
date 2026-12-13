#!/usr/bin/env python3
"""
Side-effect-free Keccak-f[1600] exact chi_5 DDT + EXACT differential-weight CNF library!
"""
from wave55b_lib import CNF

RHO = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]

def chi5(x):
    y = 0
    for i in range(5):
        b0=(x>>i)&1; b1=(x>>((i+1)%5))&1; b2=(x>>((i+2)%5))&1
        y |= (b0 ^ ((1^b1)&b2)) << i
    return y

DDT5 = [[0]*32 for _ in range(32)]
for x in range(32):
    yx = chi5(x)
    for dx in range(32): DDT5[dx][yx ^ chi5(x ^ dx)] += 1

W_FULL = []
for dx in range(32):
    nz = [c for c in DDT5[dx] if c > 0]
    assert len(set(nz)) == 1
    W_FULL.append(5 - (nz[0].bit_length() - 1))

W_DIG0 = []
for dx in range(32):
    c = DDT5[dx][0] + DDT5[dx][16]
    if c == 0: W_DIG0.append(None)
    else:
        assert (c & (c - 1)) == 0, f"dx={dx}: c={c}"
        W_DIG0.append(5 - (c.bit_length() - 1))

def _qm_clauses(target_set, allow_dont_care=frozenset()):
    forbidden = set(range(32)) - set(target_set) - set(allow_dont_care)
    cubes = []
    for mask in range(32):
        for val in range(32):
            if (val & ~mask) != 0: continue
            if any((f & mask) == val for f in forbidden): continue
            cov = frozenset(p for p in target_set if (p & mask) == val)
            if cov: cubes.append((mask.bit_count(), mask, val, cov))
    uncov = set(target_set)
    chosen = []
    while uncov:
        best = max(cubes, key=lambda c: (len(c[3] & uncov) > 0, -c[0], len(c[3] & uncov)))
        _, mask, val, cov = best
        chosen.append([(i, (val >> i) & 1) for i in range(5) if (mask >> i) & 1])
        uncov -= cov
    return chosen

_W4_PRIME_CLAUSES = _qm_clauses({p for p in range(32) if W_FULL[p] == 4})
_VALID_DIG0 = {p for p in range(32) if W_DIG0[p] is not None}
_INVALID_DIG0 = set(range(32)) - _VALID_DIG0
_FORBID_DIG0_CLAUSES = _qm_clauses(_INVALID_DIG0)
_WDIG3_PRIME_CLAUSES = _qm_clauses({p for p in _VALID_DIG0 if W_DIG0[p] >= 3}, allow_dont_care=_INVALID_DIG0)
_WDIG4_PRIME_CLAUSES = _qm_clauses({p for p in _VALID_DIG0 if W_DIG0[p] >= 4}, allow_dont_care=_INVALID_DIG0)

def add_chi5_ddt_row(cnf, dx, dy):
    x = [cnf.var() for _ in range(5)]
    for i in range(5):
        d0 = dx[i]; d1 = dx[(i+1)%5]; d2 = dx[(i+2)%5]
        x1 = x[(i+1)%5]; x2 = x[(i+2)%5]
        t1 = cnf.var(); cnf.add(-d1, -d2, t1); cnf.add(d1, -t1); cnf.add(d2, -t1)
        t2 = cnf.var(); cnf.add(-d2, -x1, t2); cnf.add(d2, -t2); cnf.add(x1, -t2)
        t3 = cnf.var(); cnf.add(-d1, -x2, t3); cnf.add(d1, -t3); cnf.add(x2, -t3)
        u1 = cnf.xor2(d0, d2); u2 = cnf.xor2(t1, t2); u3 = cnf.xor2(u1, u2)
        cnf.eq(dy[i], cnf.xor2(u3, t3))

def add_chi5_weight_full(cnf, dx, wvars):
    w2 = cnf.var(); w3 = cnf.var(); w4 = cnf.var()
    for i in range(5): cnf.add(-dx[i], w2)
    for i in range(5):
        for j in range(i+1, 5): cnf.add(-dx[i], -dx[j], w3)
    for cl in _W4_PRIME_CLAUSES:
        cnf.add(*[(-dx[i] if val else dx[i]) for i, val in cl], w4)
    wvars.extend([w2, w2, w3, w4])

def add_chi5_row0_dig0_with_weight(cnf, dx, wvars):
    for cl in _FORBID_DIG0_CLAUSES:
        cnf.add(*[(-dx[i] if val else dx[i]) for i, val in cl])
    w2 = cnf.var(); w3 = cnf.var(); w4 = cnf.var()
    cnf.add(-dx[4], w2)
    for cl in _WDIG3_PRIME_CLAUSES:
        cnf.add(*[(-dx[i] if val else dx[i]) for i, val in cl], w3)
    for cl in _WDIG4_PRIME_CLAUSES:
        cnf.add(*[(-dx[i] if val else dx[i]) for i, val in cl], w4)
    wvars.extend([w2, w2, w3, w4])

def add_theta_rhopi(cnf, A):
    C = [[None]*64 for _ in range(5)]
    for x in range(5):
        for z in range(64):
            u1 = cnf.xor2(A[x+0][z], A[x+5][z])
            u2 = cnf.xor2(A[x+10][z], A[x+15][z])
            C[x][z] = cnf.xor2(cnf.xor2(u1, u2), A[x+20][z])
    D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B = [[None]*64 for _ in range(25)]
    for x in range(5):
        for y in range(5):
            x2 = y; y2 = (2*x + 3*y) % 5; r = RHO[x][y]
            for z in range(64): B[x2 + 5*y2][(z + r) % 64] = cnf.xor2(A[x + 5*y][z], D[x][z])
    return B

def add_theta_row0_only(cnf, A):
    C = [[None]*64 for _ in range(5)]
    for x in range(5):
        for z in range(64):
            u1 = cnf.xor2(A[x+0][z], A[x+5][z])
            u2 = cnf.xor2(A[x+10][z], A[x+15][z])
            C[x][z] = cnf.xor2(cnf.xor2(u1, u2), A[x+20][z])
    D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B_r0 = [[None]*64 for _ in range(5)]
    for x in range(5):
        r = RHO[x][x]
        for z in range(64): B_r0[x][(z + r) % 64] = cnf.xor2(A[x + 5*x][z], D[x][z])
    return B_r0

if __name__ == "__main__":
    from wave55b_lib import run_kissat
    print("W_DIG0 valid:", {f"{p:05b}": (DDT5[p][0], DDT5[p][16], W_DIG0[p]) for p in sorted(_VALID_DIG0)})
    print(f"Clauses: W4={len(_W4_PRIME_CLAUSES)}, ForbidDig0={len(_FORBID_DIG0_CLAUSES)}, WDig3={len(_WDIG3_PRIME_CLAUSES)}, WDig4={len(_WDIG4_PRIME_CLAUSES)}")
    # Verify ALL 32/32 W_FULL and W_DIG0 via Kissat!
    for p in range(32):
        # Test exact W_FULL[p]: W<=W_FULL[p] MUST be SAT, W<=W_FULL[p]-1 MUST be UNSAT!
        c1 = CNF(); X = c1.vec(5); wv = []
        for i in range(5): c1.add(X[i] if (p>>i)&1 else -X[i])
        add_chi5_weight_full(c1, X, wv); c1.add_at_most_k(wv, W_FULL[p])
        assert run_kissat(c1, "tt_wf", 5)[0] == "SAT"
        if W_FULL[p] > 0:
            c2 = CNF(); X = c2.vec(5); wv = []
            for i in range(5): c2.add(X[i] if (p>>i)&1 else -X[i])
            add_chi5_weight_full(c2, X, wv); c2.add_at_most_k(wv, W_FULL[p]-1)
            assert run_kissat(c2, "tt_wf", 5)[0] == "UNSAT"
        # Test exact W_DIG0[p]:
        c3 = CNF(); X = c3.vec(5); wv = []
        for i in range(5): c3.add(X[i] if (p>>i)&1 else -X[i])
        add_chi5_row0_dig0_with_weight(c3, X, wv)
        if W_DIG0[p] is None:
            assert run_kissat(c3, "tt_wd", 5)[0] == "UNSAT"
        else:
            c3.add_at_most_k(wv, W_DIG0[p])
            assert run_kissat(c3, "tt_wd", 5)[0] == "SAT"
            if W_DIG0[p] > 0:
                c4 = CNF(); X = c4.vec(5); wv = []
                for i in range(5): c4.add(X[i] if (p>>i)&1 else -X[i])
                add_chi5_row0_dig0_with_weight(c4, X, wv); c4.add_at_most_k(wv, W_DIG0[p]-1)
                assert run_kissat(c4, "tt_wd", 5)[0] == "UNSAT"
    print("ALL 32/32 W_FULL AND ALL 32/32 W_DIG0 CAUSALLY VERIFIED 100% EXACT!")
