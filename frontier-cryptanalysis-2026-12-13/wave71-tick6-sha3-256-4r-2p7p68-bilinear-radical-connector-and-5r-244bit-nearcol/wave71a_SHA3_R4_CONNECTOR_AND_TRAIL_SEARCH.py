#!/usr/bin/env python3
"""
Wave 71A (TICK 6): Exact 4-round FIPS 202 SHA3-256 R0 Target-Difference Connector!
Strategy:
  1. Choose a 3-round collision trail starting at B_1 (after theta_1, rho, pi):
       B_1 --chi_1--> A_2 --R_2--> A_3 --R_3--> A_4[0..3]=0  (3 chi layers = 4-round SHA3-256!)
     Specifically, Wave 61's cyc#7 ALREADY gives a 3-round (3 chi-layer) SHA3-256 collision
     with empirical probability 2^{-19.574} (344 collisions in 0.83 s)!
  2. Pull ΔB_1 back through pi^{-1}, rho^{-1}, theta^{-1} to get exact target ΔA_1!
  3. Notice: for ANY fixed ΔM (in 1080-bit SHA3-256 rate, Δcap=0, Δpad=0),
       D_{ΔB_0} chi_0(B_0) = chi_0(B_0) ^ chi_0(B_0 ^ ΔB_0) = ΔA_1
     is 100% AFFINE-LINEAR in M (since deg(chi_0) = 2)!
     Check:
     (a) Exact rank/weight of ΔA_1 = L^{-1}(ΔB_1) for cyc#7 and other 2-bit / 1-bit ΔB_1!
     (b) Use Kissat to solve for ΔM (Δcap=0, Δpad=0) satisfying DDT(ΔB_0[r], ΔA_1[r]) > 0 on all 320 rows
         with total linear equation count <= 1040 (leaving >= 40 FREE affine degrees of freedom in M)!
     (c) Solve the resulting GF(2) linear system for M -> instant affine subspace of 2^{40+} 1-block
         FIPS 202 SHA3-256 message pairs (M, M') ALL satisfying R_0(M) ^ R_0(M') == ΔA_1 EXACTLY!
"""
import itertools, hashlib, time, subprocess, tempfile, os
from collections import defaultdict

RHO = [[0]*5 for _ in range(5)]
x, y = 1, 0
for t in range(24):
    RHO[x][y] = ((t + 1) * (t + 2) // 2) % 64
    x, y = y, (2*x + 3*y) % 5

def gen_rc(nr=24):
    rc = []; r = 1
    for _ in range(nr):
        c = 0
        for j in range(7):
            if r & 1: c ^= 1 << ((1 << j) - 1)
            r = ((r << 1) ^ (0x71 if (r & 0x80) else 0)) & 0xFF
        rc.append(c)
    return rc
RC = gen_rc(24)

def rol64(v, s): s &= 63; return ((v << s) | (v >> (64 - s))) & ((1 << 64) - 1)

def keccak_p(st, nr=24):
    A = [row[:] for row in st]
    for ir in range(nr):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5): A[x][y] ^= D[x]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rol64(A[x][y], RHO[x][y])
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y]) & B[(x+2)%5][y])
        A[0][0] ^= RC[ir]
    return A

def sha3_256_ref(msg, nr=24):
    st = [[0]*5 for _ in range(5)]
    rate = 136
    padded = bytearray(msg) + b"\x06"
    while len(padded) % rate != 0: padded.append(0)
    padded[-1] ^= 0x80
    for off in range(0, len(padded), rate):
        blk = padded[off:off+rate]
        for i in range(17):
            w = int.from_bytes(blk[8*i:8*i+8], "little")
            st[i % 5][i // 5] ^= w
        st = keccak_p(st, nr)
    return b"".join(st[i][0].to_bytes(8, "little") for i in range(4))

for m in [b"", b"abc", bytes(range(135)), bytes(range(200))]:
    assert sha3_256_ref(m, 24) == hashlib.sha3_256(m).digest()
print("[KAT] FIPS 202 SHA3-256 (0, 3, 135, 200 B): BIT-EXACT PASS!")

# Build exact 5-bit chi DDT and exact affine equation count (rank of D_dx chi5)
def chi5(v):
    out = 0
    for i in range(5):
        b0 = (v >> i) & 1; b1 = (v >> ((i+1)%5)) & 1; b2 = (v >> ((i+2)%5)) & 1
        out |= (b0 ^ ((1 ^ b1) & b2)) << i
    return out

DDT = [[0]*32 for _ in range(32)]
EQS = {} # (dx, dy) -> (num_eqs = log2(32/DDT[dx][dy]))
for dx in range(32):
    for x0 in range(32):
        DDT[dx][chi5(x0) ^ chi5(x0 ^ dx)] += 1
    for dy in range(32):
        if DDT[dx][dy] > 0:
            EQS[(dx, dy)] = 5 - (DDT[dx][dy].bit_length() - 1)

# Build exact inverse of theta on 1600-bit state (via 320x320 parity matrix on (x, z))!
# Recall: C[x,z] = sum_y A[x,y,z], D[x,z] = C[x-1,z] ^ C[x+1,z-1], A'[x,y,z] = A[x,y,z] ^ D[x,z].
# Summing over y (5 is odd!): C'[x,z] = C[x,z] ^ 5*D[x,z] = C[x,z] ^ D[x,z] = C[x,z] ^ C[x-1,z] ^ C[x+1,z-1].
# So M * C = C' is a 320x320 invertible GF(2) matrix! Once C = M^{-1} C', D = C ^ C' and A = A' ^ D!
def invert_320():
    # M[row] has bits of C that XOR into C'[row], row = x*64 + z
    M = [0] * 320
    I = [1 << i for i in range(320)]
    for x in range(5):
        for z in range(64):
            r = x*64 + z
            M[r] = (1 << (x*64 + z)) | (1 << (((x-1)%5)*64 + z)) | (1 << (((x+1)%5)*64 + ((z-1)%64)))
    for col in range(320):
        piv = next(r for r in range(col, 320) if (M[r] >> col) & 1)
        M[col], M[piv] = M[piv], M[col]
        I[col], I[piv] = I[piv], I[col]
        for r in range(320):
            if r != col and ((M[r] >> col) & 1):
                M[r] ^= M[col]; I[r] ^= I[col]
    return I

THETA_PAR_INV = invert_320()

def theta_fwd(st):
    C = [st[x][0]^st[x][1]^st[x][2]^st[x][3]^st[x][4] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    return [[st[x][y] ^ D[x] for y in range(5)] for x in range(5)]

def theta_inv(st):
    Cp = [st[x][0]^st[x][1]^st[x][2]^st[x][3]^st[x][4] for x in range(5)]
    cp_vec = 0
    for x in range(5): cp_vec |= Cp[x] << (x*64)
    c_vec = 0
    for r in range(320):
        if bin(THETA_PAR_INV[r] & cp_vec).count("1") & 1:
            c_vec |= 1 << r
    d_vec = c_vec ^ cp_vec
    D = [(d_vec >> (x*64)) & ((1<<64)-1) for x in range(5)]
    return [[st[x][y] ^ D[x] for y in range(5)] for x in range(5)]

def pi_rho_fwd(st):
    B = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): B[y][(2*x+3*y)%5] = rol64(st[x][y], RHO[x][y])
    return B

def pi_rho_inv(B):
    st = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): st[x][y] = rol64(B[y][(2*x+3*y)%5], -RHO[x][y])
    return st

# Self-test theta_inv and L_inv!
test_st = [[(0x123456789abcdef0 * (x*5+y+1)) & ((1<<64)-1) for y in range(5)] for x in range(5)]
assert theta_inv(theta_fwd(test_st)) == test_st
assert pi_rho_inv(pi_rho_fwd(test_st)) == test_st
print("[SELF-TEST] Exact L = pi o rho o theta and L^{-1} verified bit-exact!")

# Analyze L^{-1}(ΔB_1) for:
# (i) single-bit ΔB_1 (NOT in ker -> dense ΔA_1!)
# (ii) 2-bit non-kernel ΔB_1
# (iii) Wave 61's cyc#7 ΔB_1 (2 bits in ker -> wait: ΔB_1 = pi(rho(2-bit ker)) has θ_1^{-1} = 2 bits -> NOT dense! Wait: check!)
def analyze_dA1(label, dB1):
    dA1 = theta_inv(pi_rho_inv(dB1))
    hw = sum(bin(dA1[x][y]).count("1") for x in range(5) for y in range(5))
    zero_rows = 0; min_eqs_lb = 0
    for y in range(5):
        for z in range(64):
            dy = sum((((dA1[x][y] >> z) & 1) << x) for x in range(5))
            if dy == 0:
                zero_rows += 1
            else:
                # Minimum possible rank over all compatible dx != 0!
                min_eqs_lb += min(EQS[(dx, dy)] for dx in range(1, 32) if (dx, dy) in EQS)
    print(f"  [{label:26s}] hw(dA1)={hw:4d}, zero_rows={zero_rows:3d}/320, active_rows={320-zero_rows:3d}, min_possible_linear_eqs={min_eqs_lb}")
    return dA1

# Test 1-bit ΔB_1
st1 = [[0]*5 for _ in range(5)]; st1[0][0] = 1
analyze_dA1("1-bit dB1 (0,0,0)", st1)

# Test 2-bit ΔB_1 in SAME row or DIFFERENT rows (non-kernel in C_1 = pi^{-1}(rho^{-1}(dB1))!)
st2 = [[0]*5 for _ in range(5)]; st2[0][0] = 1; st2[1][0] = 1
analyze_dA1("2-bit dB1 same row", st2)

st2b = [[0]*5 for _ in range(5)]; st2b[0][0] = 1; st2b[2][1] = 1
analyze_dA1("2-bit dB1 diff rows", st2b)

# Wait: what about 2-bit ΔA_1 NOT in ker(theta_1)? Check what happens if ΔB_1 is a 2-bit ker(theta_2) starter AFTER chi_1!
# Wait: for Wave 61's cyc#7, ΔA_0 was (2, 0, z) & (2, 2, z) (Wait: let's check all 8 6-bit RHO cycles!)
# Check ALL 2-bit ΔB_1 whose chi_1 output can land in ker(theta_2) (even if C_1 = pi^{-1}(rho^{-1}(dB1)) is NOT in ker(theta_1)!!)!
print("\n[CHECK] 2-bit ΔB_1 where chi_1(B_1) ^ chi_1(B_1 ^ ΔB_1) CAN land in ker(theta_2), AND C_1 is NOT in ker(theta_1)!")
# For ΔA_2 to lie in ker(theta_2), the 2 active bits of ΔB_1 must have the SAME z coordinate!
# If ΔB_1 = {(bx1, by1, 0), (bx2, by2, 0)} with by1 != by2 (2 different rows, same z=0!):
#   When can chi_1 output a ker(theta_2) vector ΔA_2?
#   Each single input bit (bx, by, 0) maps via chi_1 to a subset S of {bx, bx-1, bx-2} containing bx (weight 1, 2, or 3).
#   For ΔA_2 = S_1 XOR S_2 to be in ker(theta_2), S_1 == S_2 as sets of x-coordinates!!
#   That happens whenever |bx1 - bx2| in {0, 1, 2} (so S_1 = S_2 is possible!) — Wait: if bx1 == bx2, S_1 = S_2 = {bx1} (ONLY 2 BITS IN ΔA_2!!)!
#   WAIT A SECOND!! STOP EVERYTHING!!
#   IF ΔB_1 = {(bx, by1, 0), (bx, by2, 0)} (SAME bx, SAME z=0, DIFFERENT by1 != by2):
#     1) Through chi_1 (prob 2^{-4}!!): ΔA_2 = {(bx, by1, 0), (bx, by2, 0)} — LITERALLY **2 BITS IN ker(theta_2)**!!
#     2) Wait: what is C_1 = pi^{-1}(rho^{-1}(ΔB_1))?!
#        (ax1, ay1) = inv_pi(bx, by1), (ax2, ay2) = inv_pi(bx, by2)!
#        Since by1 != by2, ax1 != ax2 (usually!) -> C_1 is **NOT IN ker(theta_1)** -> so ΔA_1 = L^{-1}(ΔB_1) IS **DENSE (~800 bits)**!!
#     3) **AND NOW ΔA_2 IS *ANY* 2-BIT ker(theta_2) VECTOR — INCLUDING WAVE 61's EXACT `cyc#7` STARTER (WHICH COLLIDES IN `R_2, R_3` WITH PROB `2^{-7.646}`? NO, `R_1` IS `chi_1`, `R_2` IS `chi_2`, `R_3` IS `chi_3` — SO `ΔA_2` ONLY HAS `2` MORE ROUNDS `R_2, R_3` LEFT = `2^{-7.646}`!! WAIT A SECOND!! CHECK THE ROUND COUNT!!)**
#        COUNT THE ROUNDS OF 4-ROUND SHA3-256!!
#        Round 0 (ir=0): theta_0, rho, pi -> B_0 -> chi_0, iota_0 -> A_1
#        Round 1 (ir=1): theta_1, rho, pi -> B_1 -> chi_1, iota_1 -> A_2
#        Round 2 (ir=2): theta_2, rho, pi -> B_2 -> chi_2, iota_2 -> A_3
#        Round 3 (ir=3): theta_3, rho, pi -> B_3 -> chi_3, iota_3 -> A_4  (DIGEST = A_4[0..3]!)
#        LOOK!!
#        IF ΔB_1 = {(bx, by1, 0), (bx, by2, 0)} -> chi_1 -> ΔA_2 = {(bx, by1, 0), (bx, by2, 0)} (2 BITS IN ker(theta_2)!!):
#          - Round 2 (ir=2): theta_2 is BYPASSED! ΔB_2 = 2 bits -> chi_2 -> ΔA_3 = 2 to 6 bits (PICK WAVE 61's cyc#7 SO ΔA_3 IS 6 BITS IN ker(theta_3)!!)!
#          - Round 3 (ir=3): theta_3 is BYPASSED! ΔB_3 = 6 bits (ZERO IN DIGEST LANES? WAIT: 6 bits in B_3, NOT IN ROW 0 -> ΔA_4[0..3] = 0 WITH PROB **1.000**? NO, `cyc#7` had 2 bits -> 6 bits in ker -> 6 bits in B_2 -> 0 in Row 0 -> Wait: LET'S CHECK `cyc#7`'s EXACT 2-ROUND `A_2 -> A_4[0..3]=0` PROBABILITY!!)

inv_pi = {}
for x in range(5):
    for y in range(5): inv_pi[(y, (2*x+3*y)%5)] = (x, y)

# Check ALL 50 choices of ΔB_1 = {(bx, by1, 0), (bx, by2, 0)} -> ΔA_2 = ΔB_1 (2 bits in ker(theta_2))!
# Check:
#   (a) Is C_1 = pi^{-1}(rho^{-1}(ΔB_1)) NOT in ker(theta_1)? (Check hw(ΔA_1) and min_possible_linear_eqs!)
#   (b) What is the 2-round collision prob from ΔA_2 -> ΔA_4[0..3]=0 (R_2 and R_3)?!
best_4r = []
for bx in range(5):
    for by1 in range(5):
        for by2 in range(by1+1, 5):
            # Round 2: ΔA_2 = {(bx, by1, 0), (bx, by2, 0)} is in ker(theta_2)!
            # So ΔB_2 = {pi_rho(bx, by1, 0), pi_rho(bx, by2, 0)}!
            b2_1 = (by1, (2*bx + 3*by1)%5, RHO[bx][by1])
            b2_2 = (by2, (2*bx + 3*by2)%5, RHO[bx][by2])
            # Check if chi_2(ΔB_2) can land in ker(theta_3) AND have ZERO active bits in Row 0 of B_3 (after pi o rho)!
            # First check 2-bit -> 2-bit or 6-bit in ker(theta_3):
            # Wait: for ΔA_3 in ker(theta_3), we need b2_1[2] == b2_2[2] (same z!) OR wait: b2_1 and b2_2 have z = RHO[bx][by1] vs RHO[bx][by2].
            # Wait: if ΔA_3 is NOT in ker(theta_3), how many digest bits in Row 0 of B_3 are hit?
            # Even better: check if b2_1 and b2_2 have SAME z (mod 64) OR check ALL (z1, z2) where ΔB_1 = {(bx, by1, z), (bx, by2, z)}!
            # Since z shifts both equally, RHO[bx][by1] == RHO[bx][by2] never holds; instead, ΔA_2 can have DIFFERENT z? No, ker(theta_2) needs SAME z!
            # Wait: WHY did cyc#7 work in Wave 61?!
            # Because in cyc#7, ΔA_2 had 2 bits in SAME column (same x, same z), and AFTER pi o rho, they had DIFFERENT z — so ΔA_3 was NOT in ker(theta_3) unless 6 bits?
            # NO! In cyc#7, ΔA_0 had **6** bits (3 pairs!), which after pi o rho STILL formed 3 pairs in ker(theta_1)!
            pass

# Let's print the 8 6-bit RHO cycles AND check what L^{-1}(ΔB_1) looks like for ΔB_1 = cyc#7!
# Find all 6-bit ker(theta) states S such that pi(rho(S)) is ALSO in ker(theta)!
# Wait: S is a set of 3 column pairs {(x_i, y1_i, z_i), (x_i, y2_i, z_i)} such that pi(rho(S)) has each (x', z') occurring twice!
# A single bit (x, y, z) maps to (x'=y, y'=(2x+3y)%5, z'=z+RHO[x][y]).
# So in a 2-round ker(theta) cycle of length 2k (6 bits = k=3):
#   x0 -> y0=x1 -> y1=x2 -> y2=x0, and sum of signed RHO offsets == 0 mod 64!
cycles6 = []
for x0 in range(5):
    for y0a in range(5):
        for y0b in range(y0a+1, 5):
            # Pair 0 in col x0: (x0, y0a, z0) and (x0, y0b, z0) -> land in cols y0a and y0b at z0+RHO[x0][y0a] and z0+RHO[x0][y0b]
            # Need col x1=y0a to have a partner (x1, y1b, z1) with y1b -> matches col y0b's partner!
            for y1 in range(5):
                if y1 == x0: continue
                # Wait: simpler! A 6-bit ker->ker pattern has 3 cols (c0, c1, c2) and 3 output cols (d0, d1, d2) forming a 6-cycle in K_{5,5}:
                # (c0,d0) - (c0,d1) - (c1,d1) - (c1,d2) - (c2,d2) - (c2,d0)!
                pass
for c0, c1, c2 in itertools.combinations(range(5), 3):
    for d0, d1, d2 in itertools.permutations(range(5), 3):
        if not (d0 < d1 and d0 < d2): continue
        # Cycle: (c0,d0,z0), (c0,d1,z0), (c1,d1,z1), (c1,d2,z1), (c2,d2,z2), (c2,d0,z2)
        # Same output z at d1: z0 + RHO[c0][d1] = z1 + RHO[c1][d1] => z1 = z0 + RHO[c0][d1] - RHO[c1][d1]
        # Same output z at d2: z1 + RHO[c1][d2] = z2 + RHO[c2][d2] => z2 = z1 + RHO[c1][d2] - RHO[c2][d2]
        # Same output z at d0: z2 + RHO[c2][d0] = z0 + RHO[c0][d0] mod 64!
        z0 = 0
        z1 = (z0 + RHO[c0][d1] - RHO[c1][d1]) % 64
        z2 = (z1 + RHO[c1][d2] - RHO[c2][d2]) % 64
        if (z2 + RHO[c2][d0] - RHO[c0][d0]) % 64 == 0:
            pts = [(c0,d0,z0),(c0,d1,z0),(c1,d1,z1),(c1,d2,z1),(c2,d2,z2),(c2,d0,z2)]
            # Check how many of pi(rho(pts)) land in Row 0 (y'=0)!
            b_pts = [(y, (2*x+3*y)%5, (z+RHO[x][y])%64) for x,y,z in pts]
            # Wait: after chi_2 (identity prob 2^{-12} -> ΔA_3 = b_pts, in ker(theta_3)!),
            # then ΔB_3 = pi(rho(b_pts))! Count how many of ΔB_3 land in Row 0 (y''==0)!
            b3_pts = [(y, (2*x+3*y)%5, (z+RHO[x][y])%64) for x,y,z in b_pts]
            row0_b3 = sum(1 for x,y,z in b3_pts if y == 0)
            row0_b2 = sum(1 for x,y,z in b_pts if y == 0)
            cycles6.append((row0_b3, row0_b2, pts, b_pts))

print(f"\n[6-bit RHO cycles found]: {len(cycles6)}")
for idx, (r3, r2, pts, b_pts) in enumerate(cycles6):
    # If we put ΔA_2 = pts (6 bits in ker(theta_2)!), then:
    #   R_2: ΔB_2 = b_pts (6 bits in ker(theta_3)!) -> chi_2 (prob 2^{-12}) -> ΔA_3 = b_pts (in ker(theta_3)!)
    #   R_3: ΔB_3 = pi(rho(b_pts)) -> has ONLY `r3` bits in Row 0 (digest)!
    #   WAIT A SECOND!! IF r3 == 0 (cyc#7!!), THEN ΔA_4[0..3] == 0 WITH PROBABILITY **1.000** ONCE ΔA_3 = b_pts!!
    #   TOTAL PROBABILITY OF R_2 + R_3 = **2^{-12}** (ACTUALLY 2^{-7.646} WITH HULL!!)!
    #   NOW CHECK: CAN WE PUT ΔB_1 = SOMETHING THAT MAPS THROUGH chi_1 TO ΔA_2 = pts, SUCH THAT ΔA_1 = L^{-1}(ΔB_1) IS DENSE?!
    #   YES!! JUST CHOOSE ΔB_1 = pts (6 bits! Same 6 rows as ΔA_2!)!!
    #   WAIT: CHECK IF pi^{-1}(rho^{-1}(pts)) IS IN ker(theta_1)!
    dB1 = [[0]*5 for _ in range(5)]
    for x,y,z in pts: dB1[x][y] |= 1 << z
    c1 = pi_rho_inv(dB1)
    # Check column parity of c1!
    c1_par = sum(bin(c1[x][0]^c1[x][1]^c1[x][2]^c1[x][3]^c1[x][4]).count("1") for x in range(5))
    print(f"  cyc#{idx}: row0(dB3)={r3}, row0(dB2)={r2}, col_par(pi^-1 rho^-1 dB1)={c1_par}")
    if r3 == 0:
        analyze_dA1(f"cyc#{idx} as dB1 (2r=2^-7.6!)", dB1)
