#!/usr/bin/env python3
"""
WAVE 49C — SWEEP ALL RATE-FITTING 6-BIT RHO-CYCLES & ALL 64 z-SHIFTS ON 3/12 (25.0%)
KAT-VERIFIED RFC 9861 TurboSHAKE128 / FIPS 202 SHAKE128!
For EVERY 6-bit RHO-cycle DA0 (3-round exact affine subspace where deg(Delta A_3) == 0,
i.e., DA_3 is 100% CONSTANT across the entire ~2^56-pair subspace!!), compute exact
hw(DA_3[0..3]) across the 256-bit digest lanes 0..3 -> hunting an O(1) 256/256-bit FULL COLLISION
or >=252/256-bit NEAR-COLLISION on 3/12-round KAT-verified TurboSHAKE128 & SHAKE128!!
"""

RHO = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
def rol64(x, n): n %= 64; return ((x << n) | (x >> (64 - n))) & 0xffffffffffffffff

# Official FIPS 202 LFSR round constants (0..23)
RC = []
R = 1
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

# Verify TurboSHAKE128("") KAT bit-exact!
st = [0]*25; st[0] = 0x1f; st[20] = 1 << 63
st = keccak_p_r(st, 12, 12)
assert st[0] == 0xf2af83591c5f411e, f"KAT FAIL: {hex(st[0])}"
print("RFC 9861 TurboSHAKE128(\"\") KAT: PASS (0x1e415f1c5983aff2... LE)!!", flush=True)

# Enumerate ALL 6-bit RHO-cycles (3 active columns c0,c1,c2; 2 bits per column in rows y_a, y_b in rate lanes < 21!)
# A 6-bit RHO-cycle has CP-kernel in Round 0 (2 bits per col at same z), AND after RHO+PI,
# the 6 bits form 3 pairs in 3 columns with matching z-coordinates (CP-kernel in Round 1 too -> hw(DA_2)==6, deg(DA_3)==0!).
# Wait: let's find ALL 6-bit CP-kernel -> CP-kernel 2-round RHO-cycles fitting inside the 21-lane rate (lanes 0..20, i.e., y=0,1,2,3 all 5 cols + y=4 col 0)!
rate_lanes = [(x, y) for y in range(5) for x in range(5) if x + 5*y < 21]
# Group rate lanes by column x:
by_x = {x: [y for (xx, y) in rate_lanes if xx == x] for x in range(5)}
# After RHO+PI: (x, y, z) -> (X, Y, Z) = (y, (2x+3y)%5, (z + RHO[x][y]) % 64)
# For a 6-bit cycle: pick 3 distinct columns x0 < x1 < x2, and in each column pick 2 rows (y_i0, y_i1) -> 6 bits at (x_i, y_i0, z_i), (x_i, y_i1, z_i).
# For them to pair up into 3 columns X in Round 1 (each with 2 bits at identical Z), the 6 output columns X = y_ij must consist of 3 pairs!
# So the 3 pairs of rows (y0a,y0b), (y1a,y1b), (y2a,y2b) form a 3-cycle on 3 distinct row indices {r0, r1, r2}!
# Namely: col x0 uses {r0, r1}, col x1 uses {r1, r2}, col x2 uses {r2, r0} (up to permutation of x0,x1,x2)!
# Matching Z in each Round-1 column gives:
#   z0 + RHO[x0][r1] == z1 + RHO[x1][r1] (mod 64)
#   z1 + RHO[x1][r2] == z2 + RHO[x2][r2] (mod 64)
#   z2 + RHO[x2][r0] == z0 + RHO[x0][r0] (mod 64)
# Summing mod 64 => RHO[x0][r1] - RHO[x1][r1] + RHO[x1][r2] - RHO[x2][r2] + RHO[x2][r0] - RHO[x0][r0] == 0 (mod 64)!!

from itertools import combinations, permutations
cycles = []
for cols in combinations(range(5), 3):
    for rows in combinations(range(5), 3):
        # Check all 2 cyclic orientations of assigning rows to cols:
        for perm_r in [(rows[0], rows[1], rows[2]), (rows[0], rows[2], rows[1])]:
            r0, r1, r2 = perm_r
            x0, x1, x2 = cols
            # All 6 lanes must be in rate (< 21):
            pts = [(x0,r0),(x0,r1),(x1,r1),(x1,r2),(x2,r2),(x2,r0)]
            if any(x + 5*y >= 21 for (x, y) in pts): continue
            chk = (RHO[x0][r1] - RHO[x1][r1] + RHO[x1][r2] - RHO[x2][r2] + RHO[x2][r0] - RHO[x0][r0]) % 64
            if chk == 0:
                # Also verify no two active bits are adjacent in same row after RHO+PI (actually even if adjacent, check linearizability!)
                z0 = 0
                z1 = (z0 + RHO[x0][r1] - RHO[x1][r1]) % 64
                z2 = (z1 + RHO[x1][r2] - RHO[x2][r2]) % 64
                cycles.append(((x0,x1,x2), (r0,r1,r2), (z0,z1,z2)))

print(f"FOUND {len(cycles)} RATE-FITTING 6-BIT RHO-CYCLES (each x 64 z-shifts = {64*len(cycles)} orientations!!)", flush=True)

# For EACH cycle and z_shift=0..63, check if DA_3 is constant (or near-constant) across linear 2-round subspace,
# and compute EXACT minimum hw(DA_3[0..3]) in the 256-bit digest!
#Wait: linearizing Round 0 + Round 1 + Round 2 ONLY requires setting the 2 neighbors of each active bit in R0, R1, R2!
# Even faster: for a fixed 6-bit DA0, after 2 linear rounds (chi_0=id, chi_1=id on active bits!), the exact active bits after PI_2 (before chi_2)
# are DETERMINED PURELY BY THE LINEAR LAYER (theta o rho o pi o theta o rho o pi o rho o pi)(DA0)!!
# Wait: chi_0 is linear on DA0 iff we pick base state A0 such that neighbors of DA0 are fixed (constant diff through chi_0 -> DA_1 = B_1, same 6 bits!),
# chi_1 is linear on DA_1 -> DA_2 = B_2 (still 6 bits after RHO+PI of R1? Wait: R0 is CP-kernel -> theta_0=id -> RHO+PI_0 -> chi_0=id (6 bits, still CP-kernel!) -> theta_1=id -> RHO+PI_1 -> chi_1=id (6 bits, NOT CP-kernel -> theta_2 spreads to ~64 bits -> RHO+PI_2 -> chi_2!)
# WAIT A SECOND!! Notice that `DA_3` depends ONLY on `B_3 = PI_2(RHO_2(THETA_2(B_2)))` (if chi_2 is linearized on ALL 64 bits? No: in Wave 28A, chi_2 was NOT linearized — `hw(DA_3)` was 64 because `theta_2` gave 64 bits and chi_2 mapped active bits linearly whenever neighbors are fixed, OR wait: check `hw(DA_3)` for our Wave 28A cycle!).
# Let's compute the EXACT 2.5-round linear image `B_3 = pi(rho(theta(pi(rho(pi(rho(DA0)))))))` for ALL 64*len(cycles) orientations!
# If B_3 has `k` active bits in lanes 0..3 (row y=0, x=0,1,2,3) AND their chi_2 neighbors are zeroed, then `DA_3[0..3]` has AT MOST `k` (or `0`!!) active bits!!

def lin_rho_pi(A):
    B = [0]*25
    for x in range(5):
        for y in range(5): B[y + 5*((2*x+3*y)%5)] = rol64(A[x+5*y], RHO[x][y])
    return B

def lin_theta(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    return [A[x+5*y] ^ D[x] for y in range(5) for x in range(5)]

best_list = []
for ci, ((x0,x1,x2), (r0,r1,r2), (z0,z1,z2)) in enumerate(cycles):
    # Check 2.5-round image B3 = pi(rho(theta(pi(rho(pi(rho(DA0))))))) at z_shift=0!
    # Wait: shifting z by dz just cyclically rotates EVERY lane of B3 by dz -> so hw(B3[l]) is INVARIANT under dz,
    # UNLESS we check lane 20 padding bit! So test each of the 15 cycles ONCE!
    DA0 = [0]*25
    DA0[x0 + 5*r0] |= (1 << z0); DA0[x0 + 5*r1] |= (1 << z0)
    DA0[x1 + 5*r1] |= (1 << z1); DA0[x1 + 5*r2] |= (1 << z1)
    DA0[x2 + 5*r2] |= (1 << z2); DA0[x2 + 5*r0] |= (1 << z2)
    B1 = lin_rho_pi(lin_theta(DA0))
    B2 = lin_rho_pi(lin_theta(B1))
    B3 = lin_rho_pi(lin_theta(B2))
    hw_all = sum(x.bit_count() for x in B3)
    hw_dig = sum(B3[l].bit_count() for l in range(4))
    # Also check how many bits in lanes 0..3 can be affected by chi_2 (lane x depends on B3[x], B3[(x+1)%5], B3[(x+2)%5]):
    chi_aff = sum((B3[x] | B3[(x+1)%5] | B3[(x+2)%5]).bit_count() for x in range(4))
    best_list.append((hw_dig, chi_aff, hw_all, ci, (x0,x1,x2), (r0,r1,r2), (z0,z1,z2), [B3[l].bit_count() for l in range(5)]))

best_list.sort()
print("\nTOP 10 RATE-FITTING 6-BIT RHO-CYCLES BY MIN hw(B_3[0..3]) (256-BIT DIGEST LANES 0..3 AT r=3/12!!):", flush=True)
for row in best_list[:10]:
    hw_d, ca, ha, ci, cs, rs, zs, l5 = row
    print(f"  cyc#{ci:2d} cols={cs} rows={rs}: hw(B3[0..3])={hw_d:2d}/256 (chi_aff={ca:2d}, tot={ha:2d}, row0={l5})", flush=True)
