#!/usr/bin/env python3
"""
FRONTIER C1 (`Keccak[r=40, c=160, n_r=3]` nominal-round 80-bit preimage) & C2 (`160-bit collision`):
Exact structural analysis on REAL `Keccak-f[200]` (`w=8`, `r=40` bits = 5 lanes `y=0`, `c=160` bits = 20 lanes `y=1..4`!):
  1) What is the EXACT maximum dimension `d_max` of an affine subspace inside the 40-bit rate (`y=0`) that keeps:
       - `deg(A_1) == 1` (1 full round linear -> `deg(A_2) <= 2`, `deg(A_3) <= 4`)?!
       - Remember `P_0[x] = M[x]` NEVER cancels inside `y=0`! So `θ_0` turns any variable bit at `(x, 0)` into 3 active columns
         `{x, x+1, x-1}` (`x` unshifted, `x-1` unshifted, `x+1` shifted by 1)!
       - Can we set ALL `160` bits of the capacity `y=1..4` (via a prefix block `M_0`!) to block `chi_0` quadratic terms, OR
         does `θ_0` force unavoidable adjacent-column quadratic terms INSIDE `chi_0`?!
  2) Check exact algebraic degree of `Keccak-f[200]` (`n_r = 1, 2, 3`) on single-lane (`8`-bit) and multi-bit rate subspaces!
  3) Check exact `n_r = 3` preimage algebraic system (`40` input bits -> `80` output bits = `10` bytes, `deg <= 8` on 3 rounds,
     and how `deg` drops when fixing `y=0` linear bits or using `chi_2^-1` backward inversion of the 10-byte target!!):
       WAIT A SECOND!! STOP EVERYTHING!!
       THE 80-BIT TARGET `H = d8 ed 85 69 2a fb ee 4c 99 ce` IS `10` BYTES = `2` SQUEEZE BLOCKS OF `40` BITS!!
       BLOCK 1 SQUEEZE = `A_3[0..4, 0]` (`40` bits = ENTIRE ROW `y = 0` OF `A_3`!!)!
       WE CAN INVERT `chi_2` COMPLETELY ON ROW `y = 0` OF `A_3` (`chi_2^-1(A_3[*, 0]) = B_2[*, 0]`), GIVING **EXACT `40` BITS OF `B_2[*, 0]` (= `5` LANES BEFORE `chi_2` = *ONLY `2` NONLINEAR ROUNDS `chi_0, chi_1` AWAY FROM THE INPUT*!!)**!!
"""
RHO8 = [[0,4,3,1,2],[1,4,2,5,2],[6,6,3,7,5],[4,7,1,5,0],[3,4,7,0,6]]
def rol8(x, n): n &= 7; return ((x << n) | (x >> (8 - n))) & 0xFF if n else x
# Exact Keccak-f[200] RC[0..17]:
R = 1; RC8 = []
for _ in range(18):
    c = 0
    for j in range(7):
        if R & 1: c |= (1 << ((1 << j) - 1))
        R <<= 1
        if R & 0x100: R ^= 0x171
    RC8.append(c & 0xFF)

def keccak_f200(A_in, nrounds, start=0):
    A = [list(row) for row in A_in]
    for r in range(start, start + nrounds):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x+4)%5] ^ rol8(C[(x+1)%5], 1) for x in range(5)]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rol8(A[x][y] ^ D[x], RHO8[x][y])
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y] & 0xFF) & B[(x+2)%5][y])
        A[0][0] ^= RC8[r]
    return A

# TEST 1: For EVERY subset of the 5 rate lanes `(x, 0)` (only 1-lane, 2-lane, ...), check which rows of `B_0` have
# ADJACENT active lanes (quadratic in `chi_0`!) AND check whether ANY bit-level subspace `V ⊂ GF(2)^{38}` avoids ALL
# quadratic terms in `chi_0` (`deg(A_1) == 1`)!
print("=== C1 Keccak[r=40, c=160, n_r=3]: EXACT 1-ROUND LINEAR STRUCTURE DIMENSION INSIDE 40-BIT RATE (`y=0`) ===")
# Every input bit `(x_in, z_in)` (`x_in in 0..4, z_in in 0..7`) activates in `B_0 = pi(rho(theta(A_0)))`:
#   - In col `x_in`: `(x_in, 0)` (from A_0 itself!) -> `B_0[0, 2*x_in % 5]` at bit `(z_in + RHO8[x_in][0]) % 8`!
#   - In col `(x_in - 1)%5` (from D[(x_in-1)%5] = C[x_in-2] ^ rol1(C[x_in])): ALL 5 rows `y=0..4` ->
#     `B_0[y, (2*(x_in-1)+3*y)%5]` at bit `(z_in + 1 + RHO8[(x_in-1)%5][y]) % 8`!
#   - In col `(x_in + 1)%5` (from D[(x_in+1)%5] = C[x_in] ^ ...): ALL 5 rows `y=0..4` ->
#     `B_0[y, (2*(x_in+1)+3*y)%5]` at bit `(z_in + RHO8[(x_in+1)%5][y]) % 8`!
# Build the exact 40x40 compatibility graph G: two input bits `i, j` in `0..39` are COMPATIBLE (`deg(A_1) == 1` on `{i, j}`)
# iff `B_0(e_i)` and `B_0(e_j)` NEVER hit adjacent positions `(bx, by, z)` and `((bx+1)%5, by, z)`!
def b0_support(x_in, z_in):
    s = set()
    # A_0[x_in, 0]:
    s.add((0, (2*x_in)%5, (z_in + RHO8[x_in][0]) & 7))
    # D[(x_in - 1)%5] gets rol(C[x_in], 1):
    xm = (x_in - 1) % 5
    for y in range(5): s.add((y, (2*xm + 3*y)%5, (z_in + 1 + RHO8[xm][y]) & 7))
    # D[(x_in + 1)%5] gets C[x_in]:
    xp = (x_in + 1) % 5
    for y in range(5): s.add((y, (2*xp + 3*y)%5, (z_in + RHO8[xp][y]) & 7))
    return s

sups = [b0_support(i // 8, i % 8) for i in range(40)]
# Check self-compatibility (`B_0(e_i)` has adjacent active bits? No, 1 bit is always linear, wait: `e_i` alone can't be quad,
# ONLY pairs `(i, j)` have `t_i * t_j` terms!).
# Wait: for a linear combination `v_1, v_2`, `t_1 * t_2` vanishes iff NO `(bx, by, z) in sup(v_1)` has `((bx+1)%5, by, z)`
# OR `((bx-1)%5, by, z)` in `sup(v_2)`!
adj = [[0]*40 for _ in range(40)]
for i in range(40):
    for j in range(i+1, 40):
        clash = False
        for bx, by, z in sups[i]:
            if ((bx+1)%5, by, z) in sups[j] or ((bx-1)%5, by, z) in sups[j]:
                clash = True; break
        if not clash: adj[i][j] = adj[j][i] = 1

# Find maximum clique in this 40-vertex graph (exact branch & bound)!
best_clq = []
def bronk(R, P, X):
    global best_clq
    if not P and not X:
        if len(R) > len(best_clq): best_clq = list(R)
        return
    if len(R) + len(P) <= len(best_clq): return
    u = next(iter(P | X))
    for v in list(P - {w for w in range(40) if adj[u][w]}):
        nbrs = {w for w in range(40) if adj[v][w]}
        bronk(R + [v], P & nbrs, X & nbrs)
        P.remove(v); X.add(v)
bronk([], set(range(40)), set())
print(f"  EXACT MAX CLIQUE OF COMPATIBLE SINGLE-BIT VARIABLES FOR `deg(A_1) == 1` IN 40-BIT RATE: {len(best_clq)} bits -> {[(v//8, v%8) for v in best_clq]}")

# CHECK EVEN BETTER: What if we ONLY require `deg(B_2[*, 0])` (the 40 inverted target bits of Round 2!) to be LOW-DEGREE,
# OR use `2` bits of the SAME lane / LINEAR COMBINATIONS `v` (like `A_0[x,0] = u`, `A_0[x+2,0] = u` -> DOES `θ_0` CANCEL?)!
# Check EVERY nonzero 40-bit vector `v`? Wait: check single-lane degree after 1, 2, 3 rounds of REAL `Keccak-f[200]`!
A0 = [[0]*5 for _ in range(5)]
for lane in range(5):
    # Compute exact algebraic degree of `B_2[*, 0]` (after 2 rounds + theta2 + rho2 + pi2, right before chi_2!)
    # as a function of the 8 bits of `A_0[lane, 0]` (only 256 evaluations!!)!
    # Use exact Mobius transform over GF(2)^8!
    vals_r1 = [0]*256; vals_b2_row0 = [0]*256; vals_r2 = [0]*256; vals_r3_row0 = [0]*256
    for t in range(256):
        st = [list(r) for r in A0]; st[lane][0] = t
        s1 = keccak_f200(st, 1)
        s2 = keccak_f200(st, 2)
        s3 = keccak_f200(st, 3)
        # Pack 40 bits of row 0:
        w1 = sum(s1[x][0] << (8*x) for x in range(5))
        # Compute B_2[*, 0] from s2 (= A_2) via theta_2, rho_2, pi_2:
        C = [s2[x][0]^s2[x][1]^s2[x][2]^s2[x][3]^s2[x][4] for x in range(5)]
        D = [C[(x+4)%5] ^ rol8(C[(x+1)%5], 1) for x in range(5)]
        B2_row0 = 0
        for x in range(5):
            for y in range(5):
                if (2*x + 3*y) % 5 == 0: B2_row0 |= rol8(s2[x][y] ^ D[x], RHO8[x][y]) << (8*y)
        w2 = sum(s2[x][0] << (8*x) for x in range(5))
        w3 = sum(s3[x][0] << (8*x) for x in range(5))
        vals_r1[t] = w1; vals_b2_row0[t] = B2_row0; vals_r2[t] = w2; vals_r3_row0[t] = w3
    def max_deg(arr):
        a = list(arr)
        for b in range(8):
            step = 1 << b
            for i in range(0, 256, 2*step):
                for j in range(step): a[i+j+step] ^= a[i+j]
        return max((i.bit_count() for i in range(256) if a[i] != 0), default=0)
    print(f"  Lane ({lane},0) 8-bit cube: deg(A_1[row0])={max_deg(vals_r1)}, deg(A_2[row0])={max_deg(vals_r2)}, deg(B_2[row0])={max_deg(vals_b2_row0)}, deg(A_3[row0])={max_deg(vals_r3_row0)}")
