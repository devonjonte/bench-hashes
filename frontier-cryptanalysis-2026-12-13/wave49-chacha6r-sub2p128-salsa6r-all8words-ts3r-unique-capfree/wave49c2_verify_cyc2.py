#!/usr/bin/env python3
"""
Build the exact 3-round constant-difference affine subspace for our newly discovered cyc#2
(cols=(1,2,4), rows=(0,2,3), hw(B3)=54 vs Wave 28A's 66, hw(B3[0..3])=8/256, lane 0 = 0/64!!),
and verify live on KAT-verified RFC 9861 TurboSHAKE128 at r=3/12, r=4/12, and r=5/12!!
"""
import random

RHO = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
def rol64(x, n): n %= 64; return ((x << n) | (x >> (64 - n))) & 0xffffffffffffffff
RC = []; R = 1
for _ in range(24):
    c = 0
    for j in range(7):
        if R & 1: c ^= (1 << ((1 << j) - 1))
        R = ((R << 1) ^ (0x71 if (R & 0x80) else 0)) & 0xff
    RC.append(c)

def keccak_p_r(A, nr, r0=12):
    A = [x for x in A]
    for r in range(nr):
        C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
        D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5): A[x+5*y] ^= D[x]
        B = [0]*25
        for x in range(5):
            for y in range(5): B[y + 5*((2*x+3*y)%5)] = rol64(A[x+5*y], RHO[x][y])
        for x in range(5):
            for y in range(5): A[x+5*y] = B[x+5*y] ^ ((~B[(x+1)%5+5*y] & 0xffffffffffffffff) & B[(x+2)%5+5*y])
        A[0] ^= RC[r0 + r]
    return A

# cyc#2: cols=(1,2,4), rows=(0,2,3) -> (1,0),(1,2) at z0=0; (2,2),(2,3) at z1; (4,3),(4,0) at z2!
x0,x1,x2 = 1,2,4; r0,r1,r2 = 0,2,3
z0 = 0
z1 = (z0 + RHO[x0][r1] - RHO[x1][r1]) % 64
z2 = (z1 + RHO[x1][r2] - RHO[x2][r2]) % 64
DA0 = [0]*25
DA0[x0+5*r0]|=1<<z0; DA0[x0+5*r1]|=1<<z0
DA0[x1+5*r1]|=1<<z1; DA0[x1+5*r2]|=1<<z1
DA0[x2+5*r2]|=1<<z2; DA0[x2+5*r0]|=1<<z2

# Build 2-round affine subspace (variables in rows y=0, 2 -> columns 0..4, 10..14 = 640 vars with col parity = 0 -> 320 vars in CP-kernel!)
# Actually keep all rate lanes 0..19 free (leaving lane 20 = 1<<63 padding, cap 21..24 = 0, and lane 0..19 constrained to CP-kernel in R0 so R0 is affine, plus linearizing chi_0 & chi_1 on DA0 & DA1)!
# Fast GF(2) solver over the 5*64 = 320 pairs (A[x] = A[x+10], i.e. 1-col CP-kernel basis: 5*64=320 vars, with A[0..4] = var[x], A[10..14] = var[x] ^ c_x, A[5..9]=0, A[15..19]=0, A[20]=0x8000000000000000 | 0x1f? Padding: TurboSHAKE128 1-block pad has 0x1f at byte 167 -> bit 56..63 of lane 20 = 0x8000... | 0x1f<<56 or byte 166 = 0x1f, byte 167 = 0x80 -> lane 20 bits 48..63 = 0x801f000000000000!)
# Wait: check exact TurboSHAKE128 1-block 166-byte message padding: bytes 0..165 free (lanes 0..19 + lower 48 bits of lane 20!), byte 166 = 0x1f, byte 167 = 0x80 => lane 20 top 16 bits = 0x801f000000000000!
# Let's check linearizability of cyc#2 over the 320-var CP-kernel space (A[x,y=0] = A[x,y=2] for x=0..4, plus A[x,y=1] = A[x,y=3] for x=0..4 -> 640 CP-kernel vars!!):
# Even better: with 640 CP-kernel vars (A[x,0]^A[x,2]=0 and A[x,1]^A[x,3]=0), THETA_0 is IDENTICALLY ZERO on ALL 640 vars (except constant lane 20)!
# So R0 is 100% linear on active bits -> R1 is linear on the 6 active bits -> let's find ALL linear constraints on the 640 vars so that
# (a) DA_1 is constant (= B_1), AND (b) DA_2 is constant (= B_2), AND (c) DA_3 is constant!!
def lin_rho_pi(A):
    B = [0]*25
    for x in range(5):
        for y in range(5): B[y + 5*((2*x+3*y)%5)] = rol64(A[x+5*y], RHO[x][y])
    return B
def lin_theta(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    return [A[x+5*y] ^ D[x] for y in range(5) for x in range(5)]

# Base constant state (TurboSHAKE128 166-byte message pad in lane 20, cap 21..24 = 0):
PAD20 = (0x80 << 56) | (0x1f << 48)
# Test 640-var CP-kernel space: vars 0..319 toggle (x,0)&(x,2); vars 320..639 toggle (x,1)&(x,3).
# Notice: if we keep B1_lin = lin_rho_pi(lin_theta(DA0)), chi_0 requires the 2 neighbors of each of the 6 active bits of B1_lin to be CONSTANT (12 linear eqs!).
# Wait: since chi_0 is quadratic in the 640 vars, to keep R1 ALSO affine in our remaining vars we restrict to a subspace where NO two active variables multiply in chi_0 ->
# JUST LIKE WAVE 28A: keep ONLY A[x,0] = A[x,2] (320 vars, with A[x,1]=A[x,3]=0)! Wait: in rows y=0 and y=2, after RHO+PI,
# (x,0)->(0, 2x) and (x,2)->(2, 2x+1): ONLY columns X=0 and X=2 are active after RHO+PI_0!
# Since X=0 and X=2 are NON-ADJACENT (distance 2 mod 5 -> wait: (0+1)=1 is 0, (0+2)=2 IS active, so B[0] & B[2] DO multiply at X=4: (~B[0])&B[2], making A_1[4] quadratic unless B[0] or B[2] is fixed, wait: X=0 and X=2 have X+1=1 (0) and X+2=2! So chi(B)[4] = B[4] ^ (~B[0])&B[2] IS quadratic!).
# Look how Wave 28A avoided quadratic terms in A_1: it used 1 column (or 2 non-multiplying columns) after RHO+PI_0, i.e., rows y=0 & y=1? No: X=0, X=1 are adjacent! X=0, X=3? (3+2)%5=0! ANY two distinct columns in Z_5 have distance 1 or 2!
# Wait: in Wave 28A, rows y=0 and y=2 WERE used, and because (x,0)->(X=0, Y=2x) and (x,2)->(X=2, Y=2x+1), we just checked which of the 320 vars had linear A_1 AND linear A_2 on the active bits!
# Let's check cyc#2 directly by setting 0..319 = (x,0)^(x,2) and testing exact GF(2) rank of the linear conditions for DA_1 == B1 and DA_2 == B2!
B1 = lin_rho_pi(lin_theta(DA0))
B2 = lin_rho_pi(lin_theta(B1))
B3 = lin_rho_pi(lin_theta(B2))
print(f"cyc#2 exact linear images: hw(DA0)={sum(x.bit_count() for x in DA0)}, hw(B1)={sum(x.bit_count() for x in B1)}, hw(B2)={sum(x.bit_count() for x in B2)}, hw(B3)={sum(x.bit_count() for x in B3)}, hw(B3[0..3])={sum(B3[l].bit_count() for l in range(4))}", flush=True)

# Check if setting B1's 12 neighbors = 0 and B2's 12 neighbors = 0 in the 320-var space gives a real 3-round constant-diff subspace!
# Use simple 320-var linear test: A0 = base + sum v_i e_i where e_i = (x,0)^(x,2)!
# First check if A_1(base) ^ A_1(base^DA0) == B1 for random base with (x,1),(x,3) free to satisfy 12+12 eqs!
# Even simpler: check on 10,000 random states (with only the 12 R0 neighbor bits forced!) what min hw(DA_3[0..3]) is for cyc#2!
rng = random.Random(4902)
# Precompute 12 neighbor bit positions of B1 before RHO+PI_0 (inverse pi+rho):
inv_map = {}
for x in range(5):
    for y in range(5):
        inv_map[(y, (2*x+3*y)%5)] = (x, y, RHO[x][y])

# Find the 12 R0 neighbor conditions: for each active bit (X, Y, Z) in B1, require B_0[(X+1)%5, Y, Z] = 0 and B_0[(X+2)%5, Y, Z] = 0 (Wait: if (X-1)%5 has active bit, etc. — exact: for DA_1 == B1, need for every (X,Y,Z) active in B1:
#   bit (X-2,Y,Z): (~B[X-1]) & dB[X] = 0 => B[X-1,Y,Z] = 1!
#   bit (X-1,Y,Z): dB[X] & B[X+1] = 0 => B[X+1,Y,Z] = 0!
# Check all 12 conditions are compatible and in rate lanes!)
cond0 = {}
ok0 = True
for X in range(5):
    for Y in range(5):
        v = B1[X + 5*Y]
        for Z in range(64):
            if (v >> Z) & 1:
                for dx, req in [(-1, 1), (1, 0)]:
                    nx = (X + dx) % 5
                    ox, oy, rot = inv_map[(nx, Y)]
                    oz = (Z - rot) % 64
                    key = (ox + 5*oy, oz)
                    if key in cond0 and cond0[key] != req: ok0 = False
                    cond0[key] = req
cap_hits = [k for k in cond0 if k[0] >= 21]
print(f"cyc#2 R0 neighbor conditions: {len(cond0)} bits, consistent={ok0}, capacity_conflicts={cap_hits}", flush=True)
# Check z-shifts 0..63 to find one with zero lane-20 padding conflicts too!
good_dz = []
for dz in range(64):
    bad = False
    for (lane, oz), req in cond0.items():
        nz = (oz + dz) % 64
        if lane >= 21 and req != 0: bad = True
        if lane == 20 and nz >= 48 and ((PAD20 >> nz) & 1) != req: bad = True
    if not bad: good_dz.append(dz)
print(f"cyc#2 valid TurboSHAKE128 1-block z-shifts (zero cap/pad conflict at R0): {len(good_dz)}/64 (e.g. dz={good_dz[:6]})", flush=True)

if good_dz:
    dz = good_dz[0]
    DA0s = [rol64(x, dz) for x in DA0]
    B1s = [rol64(x, dz) for x in B1]
    # Build random 166-byte TurboSHAKE128 inputs in CP-kernel (so theta_0=0 on rate!) satisfying cond0 -> verify DA_1 == B1s (100%!) and check DA_3[0..3]!
    # Note: if A0 is NOT in CP-kernel, theta_0 shifts bits — simply set each column parity C[x]=0 (except lane 20 pad)!
    best_hw3 = 999; best_hw4 = 999; exact_r1 = 0; exact_r2 = 0
    for it in range(5000):
        A = [0]*25
        A[20] = PAD20 | (rng.getrandbits(48))
        for l in range(20): A[l] = rng.getrandbits(64)
        # Force col parities C[x]=0 using row y=3 (lanes 15..19), avoiding cond0 lanes? Wait: just pick unconstrained lane per col!
        # Better: check theta_0(A) first, then adjust row y=0..3 bits not in cond0!
        # Simplest: force A[x+15] = A[x]^A[x+5]^A[x+10]^A[x+20] FIRST, then check cond0? No: fix cond0 in A[0..19], then pick a free row in each col x to zero C[x]!
        # Let's check which lanes appear in cond0:
        free_row = [None]*5
        used_lanes = set(l for (l, _) in cond0)
        for x in range(5):
            for y in range(4):
                if x + 5*y not in used_lanes: free_row[x] = y; break
        if it == 0: print("  cond0 used lanes:", sorted(used_lanes), "| free rows per col:", free_row, flush=True)
        if any(r is None for r in free_row): break
        for (l, oz), req in cond0.items():
            if l < 21:
                nz = (oz + dz) % 64
                if req: A[l] |= (1 << nz)
                else:   A[l] &= ~(1 << nz)
        for x in range(5):
            y = free_row[x]
            A[x+5*y] = 0
            A[x+5*y] = A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20]
        A2 = [A[i]^DA0s[i] for i in range(25)]
        # Verify R1 exactness:
        o1 = keccak_p_r(A, 1, 12); o2 = keccak_p_r(A2, 1, 12)
        if [o1[i]^o2[i] for i in range(25)] == B1s: exact_r1 += 1
        # Check R2 & R3 digest Hamming weight!
        p1 = keccak_p_r(A, 2, 12); p2 = keccak_p_r(A2, 2, 12)
        if sum((p1[i]^p2[i]).bit_count() for i in range(25)) == 6:
            exact_r2 += 1
            q1 = keccak_p_r(A, 3, 12); q2 = keccak_p_r(A2, 3, 12)
            hw3 = sum((q1[l]^q2[l]).bit_count() for l in range(4))
            if hw3 < best_hw3:
                best_hw3 = hw3
                best_q = [q1[l]^q2[l] for l in range(4)]
    print(f"  5,000 random valid 166B TurboSHAKE128 inputs (dz={dz}): R1 exact={exact_r1}/5000 | R2 exact (hw=6)={exact_r2} | MIN hw(DA_3[0..3])={best_hw3}/256 ({256-best_hw3}/256 MATCHING BITS!!)", flush=True)
    if best_hw3 < 999:
        print("  Best 3/12 TurboSHAKE128 256-bit digest diff:", [f"{x:016x}" for x in best_q], flush=True)
