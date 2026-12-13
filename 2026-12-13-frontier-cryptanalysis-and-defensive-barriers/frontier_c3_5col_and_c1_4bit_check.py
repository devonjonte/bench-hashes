#!/usr/bin/env python3
"""
1) Complete the 5-column (10-lane) check on `C3` (`Keccak[r=1440, c=160]`) so our 3-Round Linear-Structure
   Impossibility Theorem covers ALL k in {1, 2, 3, 4, 5} columns!
2) On `C1` (`Keccak[r=40, c=160, n_r=3]` nominal preimage), check the EXACT algebraic degree of `A_1`, `A_2`,
   `B_2[row 0]`, and `A_3[row 0]` on our two 4-bit 1-round-linear subspaces (`Lane (1,0) bits [0,1,2,3]` and
   `Lane (4,0) bits [0,2,4,6]`) across 200 random capacities!
"""
import itertools, random

RHO = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
def pi_fwd(x, y): return y, (2*x + 3*y) % 5

# 5-column (10-lane) check on `Keccak[r=1440, c=160]`:
# 10 active lanes across 5 rows of `B_0` => EVERY SINGLE ONE of the 5 rows MUST have EXACTLY 2 active lanes at distance 2 mod 5!
# And in `A_1`, ALL 10 lanes stay active -> `B_1 = pi_1(A_1)` ALSO has 10 active lanes across 5 rows (2 per row, distance 2)!
col_pairs = [[(ys[i], ys[j]) for i in range(len(ys)) for j in range(i+1, len(ys))]
             for x in range(5) for ys in [[y for y in range(5) if (x + 5*y) < 22]]]
n_c0 = n_c1 = 0; best_d2 = 0; best_d3 = 0; best_c2 = 0
for q0 in col_pairs[0]:
    for q1 in col_pairs[1]:
        for q2 in col_pairs[2]:
            for q3 in col_pairs[3]:
                for q4 in col_pairs[4]:
                    cfg = [(0,q0),(1,q1),(2,q2),(3,q3),(4,q4)]
                    pos = [(pi_fwd(x,y)[0], pi_fwd(x,y)[1], vid, RHO[x][y]) for vid,(x,(ya,yb)) in enumerate(cfg) for y in (ya,yb)]
                    by_r = {}; bad = False
                    for c, rw, vid, sh in pos:
                        for c2, _, _ in by_r.get(rw, []):
                            if (c - c2) % 5 in (0, 1, 4): bad = True; break
                        if bad: break
                        by_r.setdefault(rw, []).append((c, vid, sh))
                    if bad: continue
                    n_c0 += 1
                    b1_r = {}; c1q = False
                    for c, rw, _, _ in pos:
                        nx, ny = pi_fwd(c, rw)
                        for c2 in b1_r.get(ny, []):
                            if (nx - c2) % 5 in (0, 1, 4): c1q = True
                        b1_r.setdefault(ny, []).append(nx)
                    if c1q: continue
                    n_c1 += 1
                    # Compute dim_2r (320 bits minus P_1==0) and check `chi_2`-lin `P_2==0`!
                    a1_terms = {}
                    for by, lst in by_r.items():
                        (ca, va, sa), (cb, vb, sb) = lst
                        if (cb - ca) % 5 == 3: ca, va, sa, cb, vb, sb = cb, vb, sb, ca, va, sa
                        a1_terms[(ca, by)] = [(va, sa), (vb, sb)]; a1_terms[(cb, by)] = [(vb, sb)]
                    pivs = {}
                    for col in range(5):
                        terms = [t for (ax, ay), tl in a1_terms.items() if ax == col for t in tl]
                        for z in range(64):
                            eq = 0
                            for vid, sh in terms: eq ^= (1 << (64*vid + ((z - sh) & 63)))
                            while eq:
                                piv = eq.bit_length() - 1
                                if piv in pivs: eq ^= pivs[piv]
                                else: pivs[piv] = eq; break
                    dim_2r = 320 - len(pivs)
                    # Check ALL 5-row `chi_1` leak combos where `chi_2` stays linear (`B_2` has <= 2 non-adj per row => ONLY 0-leak in each row keeps <= 10 lanes!! Wait: ANY extra leak gives >= 11 active lanes in A_2 -> PIGEONHOLE FORCES >= 3 LANES IN SOME ROW OF B_2 => ADJACENT => QUADRATIC IN chi_2!!)!
                    # WAIT A SECOND!! WHAT A 1-LINE PIGEONHOLE PROOF!!
                    # In a 5x5 Keccak state, ANY row with >= 3 active lanes MUST contain 2 adjacent lanes (independent set of C_5 has size 2!!)!
                    # Therefore, ANY `chi_2`-linear state `B_2` can have AT MOST `5 * 2 = 10` ACTIVE LANES!
                    # Since 5-column `A_1` ALREADY has 10 active lanes, `B_1` has 10 active lanes, and ANY `c_3=1` or `c_4=0` or `c_m=1` leak
                    # increases `|A_2| >= 11` -> GUARANTEED QUADRATIC IN `chi_2`!!
                    # So the UNIQUE `chi_2`-linear choice on `B_1` is `c_m=0, c_3=0, c_4=1` on ALL 5 rows!
                    b1_terms = {}
                    for (ax, ay), tl in a1_terms.items():
                        nx, ny = pi_fwd(ax, ay); rsh = RHO[ax][ay]
                        b1_terms[(nx, ny)] = [(vid, (sh + rsh) & 63) for vid, sh in tl]
                    p2 = dict(pivs)
                    for col in range(5):
                        terms = []
                        for ny, cols in b1_r.items():
                            ca, cb = cols[0], cols[1]
                            if (cb - ca) % 5 == 3: ca, cb = cb, ca
                            if col == ca: terms.extend(b1_terms[(ca, ny)] + b1_terms[(cb, ny)])
                            elif col == cb: terms.extend(b1_terms[(cb, ny)])
                        for z in range(64):
                            eq = 0
                            for vid, sh in terms: eq ^= (1 << (64*vid + ((z - sh) & 63)))
                            while eq:
                                piv = eq.bit_length() - 1
                                if piv in p2: eq ^= p2[piv]
                                else: p2[piv] = eq; break
                    dim_3r = 320 - len(p2)
                    best_d2 = max(best_d2, dim_2r); best_c2 = max(best_c2, dim_3r)
                    print(f"  5-col hit: cfg={cfg} | dim_2r={dim_2r} | unique chi2-lin P_2=0 dim_3r={dim_3r}!!")
print(f"=== 5-COLUMN C3 SUMMARY: chi0_ok={n_c0}, chi1_ok={n_c1}, MAX dim_2r={best_d2}, MAX chi2-lin dim_3r={best_c2} ===")

# PART 2: C1 `Keccak[r=40, c=160, n_r=3]` exact degree on our 4-bit 1R-linear subsets!
RHO8 = [[0,4,3,1,2],[1,4,2,5,2],[6,6,3,7,5],[4,7,1,5,0],[3,4,7,0,6]]
def rol8(x, n): n &= 7; return ((x << n) | (x >> (8 - n))) & 0xFF if n else x
R = 1; RC8 = []
for _ in range(18):
    c = 0
    for j in range(7):
        if R & 1: c |= (1 << ((1 << j) - 1))
        R <<= 1
        if R & 0x100: R ^= 0x171
    RC8.append(c & 0xFF)
def keccak_f200(A_in, nrounds):
    A = [list(row) for row in A_in]
    for r in range(nrounds):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x+4)%5] ^ rol8(C[(x+1)%5], 1) for x in range(5)]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rol8(A[x][y] ^ D[x], RHO8[x][y])
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y] & 0xFF) & B[(x+2)%5][y])
        A[0][0] ^= RC8[r]
    return A

print("\n=== C1 `Keccak[r=40, c=160, n_r=3]` EXACT DEGREE ON 4-BIT 1R-LINEAR SUBSPACES (100 random capacities) ===")
rng = random.Random(2026)
for name, lane, bits in [("Lane(1,0) [0,1,2,3]", 1, [0,1,2,3]), ("Lane(4,0) [0,2,4,6]", 4, [0,2,4,6])]:
    mins = [99, 99, 99, 99]
    for _ in range(100):
        A0 = [[rng.getrandbits(8) for _ in range(5)] for _ in range(5)]
        v1, v2, vb2, v3 = [], [], [], []
        for t in range(16):
            val = sum(((t >> k) & 1) << bits[k] for k in range(4))
            st = [list(r) for r in A0]; st[lane][0] ^= val
            s1 = keccak_f200(st, 1); s2 = keccak_f200(st, 2); s3 = keccak_f200(st, 3)
            C = [s2[x][0]^s2[x][1]^s2[x][2]^s2[x][3]^s2[x][4] for x in range(5)]
            D = [C[(x+4)%5] ^ rol8(C[(x+1)%5], 1) for x in range(5)]
            b2r0 = 0
            for x in range(5):
                for y in range(5):
                    if (2*x + 3*y) % 5 == 0: b2r0 |= rol8(s2[x][y] ^ D[x], RHO8[x][y]) << (8*y)
            v1.append(sum(s1[x][y] << (8*(x+5*y)) for x in range(5) for y in range(5)))
            v2.append(sum(s2[x][y] << (8*(x+5*y)) for x in range(5) for y in range(5)))
            vb2.append(b2r0)
            v3.append(sum(s3[x][0] << (8*x) for x in range(5)))
        def md4(arr):
            a = list(arr)
            for b in range(4):
                step = 1 << b
                for i in range(0, 16, 2*step):
                    for j in range(step): a[i+j+step] ^= a[i+j]
            return max((i.bit_count() for i in range(16) if a[i] != 0), default=0)
        for idx, arr in enumerate((v1, v2, vb2, v3)): mins[idx] = min(mins[idx], md4(arr))
    print(f"  {name}: min deg(A_1)={mins[0]}, deg(A_2)={mins[1]}, deg(B_2[row0])={mins[2]}, deg(A_3[row0])={mins[3]}")
