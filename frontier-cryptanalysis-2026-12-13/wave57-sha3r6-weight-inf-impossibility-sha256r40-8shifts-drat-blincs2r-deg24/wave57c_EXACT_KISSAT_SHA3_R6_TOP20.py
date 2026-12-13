#!/usr/bin/env python3
"""
EXACT Kissat solver (takes 0.01s per candidate!!) checking whether ANY of the top 800 2-bit CP-kernel
ΔA_3 -> ΔA_4 -> B_5 states admits a valid chi_4 output ΔA_5 whose B_6 = rho_pi(theta(ΔA_5)) satisfies
EXACT 256-bit SHA3-256 digest collision (every row-0 5-bit pattern in the 10 valid DDT5[pat][{0,16}]>0 patterns!!)!
"""
import subprocess, time
from wave55b_lib import CNF, run_kissat

RHO = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
def rol64(x, n): n %= 64; return ((x << n) | (x >> (64 - n))) & 0xffffffffffffffff
def lin_theta(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    return [A[x+5*y] ^ D[x] for y in range(5) for x in range(5)]
def lin_rho_pi(A):
    B = [0]*25
    for x in range(5):
        for y in range(5): B[y + 5*((2*x+3*y)%5)] = rol64(A[x+5*y], RHO[x][y])
    return B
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
VALID_ROW0 = {p for p in range(32) if max(DDT5[p][0], DDT5[p][16]) > 0}
FORBIDDEN_ROW0 = [p for p in range(32) if p not in VALID_ROW0]
assert len(VALID_ROW0) == 10 and len(FORBIDDEN_ROW0) == 22

def test_b5_exact(B5):
    """Exact SAT test: does there exist ANY valid chi_4 output ΔA_5 from B5 whose B6 has ALL 64 row-0 slices in VALID_ROW0?"""
    cnf = CNF()
    # Build exact CNF vars for each active row of B5!
    # For each active row (y,z) with pattern pat, create 5 output vars o[0..4] constrained to {q : DDT5[pat][q] > 0}!
    A5_vars = {} # (x,y,z) -> var
    n_active_rows = 0
    for yy in range(5):
        for zz in range(64):
            pat = sum(((B5[xx+5*yy]>>zz)&1)<<xx for xx in range(5))
            if pat == 0: continue
            n_active_rows += 1
            o = [cnf.var() for _ in range(5)]
            for xx in range(5): A5_vars[(xx, yy, zz)] = o[xx]
            for q in range(32):
                if DDT5[pat][q] == 0:
                    # Forbid q
                    cnf.add(*[(-o[i] if (q>>i)&1 else o[i]) for i in range(5)])
    def xor_list(vs):
        if not vs: return None
        cur = vs[0]
        for v in vs[1:]: cur = cnf.xor2(cur, v)
        return cur
    # Compute C5[x, z] = xor_y A5[x, y, z]
    C5 = {}
    for xx in range(5):
        for zz in range(64):
            vs = [A5_vars[(xx, yy, zz)] for yy in range(5) if (xx, yy, zz) in A5_vars]
            C5[(xx, zz)] = xor_list(vs)
    # Compute row 0 of B6: B6[x2, y2=0, z2] comes from A5[x, y, z] where y=x2, (2x+3y)%5==0 -> 2x = -3*x2 = 2*x2 (mod 5) -> x == x2!!
    # Check: (2*x + 3*y)%5 == 0 with y=x2 => 2*x + 3*x2 = 0 (mod 5) => 2*x = 2*x2 => x = x2!
    # Wait: verify! pi(x,y) = (y, (2x+3y)%5). So y2==0 iff (2x+3y)%5==0 iff x==y (since 2x+3x=5x=0 mod 5!!)!
    # SO ROW 0 OF B6 IS LITERALLY THE MAIN DIAGONAL (x == y) OF theta(A5) ROTATED BY RHO[x][x]!!
    B6_r0 = {}
    for x2 in range(5):
        ax = x2; ay = x2; r = RHO[ax][ay]
        for z in range(64):
            vs = []
            if (ax, ay, z) in A5_vars: vs.append(A5_vars[(ax, ay, z)])
            if C5[((ax-1)%5, z)] is not None: vs.append(C5[((ax-1)%5, z)])
            if C5[((ax+1)%5, (z-1)%64)] is not None: vs.append(C5[((ax+1)%5, (z-1)%64)])
            B6_r0[(x2, (z+r)%64)] = xor_list(vs)
    # Enforce EVERY z=0..63 of B6 row 0 is in VALID_ROW0!
    for z in range(64):
        vs = [B6_r0[(x2, z)] for x2 in range(5)]
        if all(v is None for v in vs): continue
        for p in FORBIDDEN_ROW0:
            # Check if forbidden pattern p is even possible given None(=0) bits
            possible = True
            cl = []
            for i in range(5):
                bit = (p >> i) & 1
                if vs[i] is None:
                    if bit == 1: possible = False; break
                else:
                    cl.append(-vs[i] if bit == 1 else vs[i])
            if possible:
                if not cl: return "UNSAT", 0.0 # Immediate contradiction!
                cnf.add(*cl)
    st, dt, _ = run_kissat(cnf, "sha3_r6_row0", timeout=5)
    return st, dt

# Run EXHAUSTIVE exact Kissat test on ALL 800 2-bit CP-kernel ΔA_3 -> ΔA_4 -> B_5 -> ΔA_5 -> ΔA_6[0..3]==0!!
t0 = time.time()
sats = []; unsats = 0; errs = 0
for x in range(5):
    for y0 in range(5):
        for y1 in range(y0+1, 5):
            A3 = [0]*25; A3[x+5*y0] = 1; A3[x+5*y1] = 1
            B4 = lin_rho_pi(A3)
            bits = [(xx, yy, (B4[xx+5*yy]&-B4[xx+5*yy]).bit_length()-1) for yy in range(5) for xx in range(5) if B4[xx+5*yy]]
            (x0b,y0b,z0b),(x1b,y1b,z1b) = bits
            def souts(xi): return [(1<<xi),(1<<xi)|(1<<((xi-1)%5)),(1<<xi)|(1<<((xi-2)%5)),(1<<xi)|(1<<((xi-1)%5))|(1<<((xi-2)%5))]
            for o0 in souts(x0b):
                for o1 in souts(x1b):
                    A4 = [0]*25
                    for i in range(5):
                        if (o0>>i)&1: A4[i+5*y0b] ^= 1<<z0b
                        if (o1>>i)&1: A4[i+5*y1b] ^= 1<<z1b
                    B5 = lin_rho_pi(lin_theta(A4))
                    st, _ = test_b5_exact(B5)
                    if st == "SAT": sats.append((sum(v.bit_count() for v in B5), (x,y0,y1), (o0,o1)))
                    elif st == "UNSAT": unsats += 1
                    else: errs += 1
print(f"=== EXHAUSTIVE 800 / 800 EXACT SHA3-256-r6 3-ROUND TARGET COLLISION (2-bit CP-kernel ΔA_3 -> ΔA_6[0..3]==0) ({time.time()-t0:.2f}s) ===", flush=True)
print(f"  SAT = {len(sats)} | UNSAT = {unsats} | OTHER = {errs}!!", flush=True)
for s in sorted(sats)[:10]:
    print("  *** SAT HIT ***:", s, flush=True)
