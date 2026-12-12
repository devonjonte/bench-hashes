# 1. Exact Round-1 conflict graph check for Conditional Cube Attack at N = 5!
#    Check BOTH BLINCS lane 4 (bits {0..4, 6..19}) AND best-case lane 10 (bits 0..18) AND FIPS-205 (lane4[32..45] + lane5[0..4]):
#    If we kill ALL Round-0 chi-diffusion of a candidate conditional variable v0 (so v0 enters Round 1 with ONLY its 11 direct L(v0) bits),
#    how many OTHER R0-linear bits v_j avoid multiplying v0 in Round-1 chi?!
RHO = [
    [ 0, 36,  3, 41, 18],
    [ 1, 44, 10, 45,  2],
    [62,  6, 43, 15, 61],
    [28, 55, 25, 21, 56],
    [27, 20, 39,  8, 14],
]
M64 = (1 << 64) - 1
rotl64 = lambda x, n: ((x << n) | (x >> (64 - n))) & M64 if n else x

def linear_layer(lanes):
    A = [[lanes[x + 5*y] for y in range(5)] for x in range(5)]
    C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
    D = [C[(x-1)%5] ^ rotl64(C[(x+1)%5], 1) for x in range(5)]
    B = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5):
            B[y][(2*x + 3*y) % 5] = rotl64(A[x][y] ^ D[x], RHO[x][y])
    return [B[x][y] for y in range(5) for x in range(5)]

def bits_of(lanes):
    pts = set()
    for y in range(5):
        for x in range(5):
            v = lanes[x + 5*y]
            while v:
                lsb = v & -v; pts.add((x, y, lsb.bit_length()-1)); v ^= lsb
    return pts

def check_r1_compat(name, var_pool):
    # For each candidate v0 in var_pool:
    #   Suppose ALL R0 chi-diffusion of v0 is killed -> after R0, v0 is ONLY at L(v0) (11 bits).
    #   After R1 linear_layer, v0 is at L(L(v0)) (~121 bits!).
    #   For another variable vj in var_pool (NOT conflicting with v0 in R0!):
    #     After R0 (even if vj ALSO had all R0 chi-diffusion killed!), vj is at least at L(vj), so after R1 L, vj is at L(L(vj))!
    #     (Without killing vj R0 diffusion, vj is at L(L(vj) + 2 neighbors) — even MORE conflicts!)
    #   Check: how many vj in var_pool have ZERO Round-1 chi adjacency with L(L(v0)) EVEN OPTIMISTICALLY assuming vj ALSO killed R0 chi?!
    L1 = []
    L2 = []
    for ln, b in var_pool:
        st = [0]*25; st[ln] = 1 << b
        b1 = linear_layer(st)
        b2 = linear_layer(b1)
        L1.append(bits_of(b1))
        L2.append(bits_of(b2))
    best_compat = 0
    best_v0 = None
    best_list = []
    for i in range(len(var_pool)):
        # Adjacent bits to L2[i] in Round-1 chi:
        adj_L2 = {((x+dx)%5, y, z) for (x, y, z) in L2[i] for dx in (-1, 1)}
        adj_L1 = {((x+dx)%5, y, z) for (x, y, z) in L1[i] for dx in (-1, 1)}
        compat = []
        for j in range(len(var_pool)):
            if i == j: continue
            if L1[j] & adj_L1: continue # R0 conflict!
            if L2[j] & adj_L2: continue # R1 conflict even under optimistic R0-chi-kill of vj!
            compat.append(var_pool[j])
        if len(compat) > best_compat:
            best_compat = len(compat); best_v0 = var_pool[i]; best_list = compat
    print(f"[{name}] |L2(v0)|={len(L2[0])} bits -> MAX optimistically R1-compatible other bits with ANY v0 = {best_compat} (v0={best_v0}, need >= 15 for N=5!)")

check_r1_compat("BLINCS lane 4 (19 bits)", [(4, b) for b in list(range(5)) + list(range(6, 20))])
check_r1_compat("Best-case lane 10 (19 bits)", [(10, b) for b in range(19)])
check_r1_compat("FIPS-205 (lane4[32..45]+lane5[0..4])", [(4, b) for b in range(32, 46)] + [(5, b) for b in range(5)])
check_r1_compat("Even ALL 64 bits of lane 4!", [(4, b) for b in range(64)])
