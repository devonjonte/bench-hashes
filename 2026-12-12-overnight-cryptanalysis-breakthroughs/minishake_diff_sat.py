#!/usr/bin/env python3
"""Exact SAT search (CaDiCaL) for minimum-weight 3-round & 4-round MiniSHAKE128 (Keccak-p[800, nr]) collision trails!
Input diff strictly in rate A[0..16] (lanes 17..24 == 0, lane 16 top byte == 0 for 0x1F pad),
Output diff strictly ZERO in 256-bit digest A[0..7] (and even stronger: before final chi, B_{N-1}[0..7]==0!).
Wait: in the final round R_{N-1}, A_N[0..7] == 0 iff ΔB_{N-1}[0..4]==0 AND ΔB_{N-1}[5..9] produces 0 on bits 0,1,2 of row 1!
We encode EXACT 5-bit chi DDT (all 32x32 transitions with exact weights w in {0,2,3,4}!) and minimize total R1..R_{N-1} weight (R0 is linearized / connected for free in 1-round connector, or include R0 too!)."""
import subprocess, sys, time

RHO = [0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14]

def chi5(v):
    o = 0
    for i in range(5):
        bi=(v>>i)&1; b1=(v>>((i+1)%5))&1; b2=(v>>((i+2)%5))&1
        o |= (bi ^ ((1^b1)&b2)) << i
    return o

# Exact 5-bit chi DDT: (din, dout) -> weight in {0, 2, 3, 4} (or None if impossible!)
DDT = {}
for din in range(32):
    cnt = {}
    for x in range(32):
        d = chi5(x) ^ chi5(x ^ din)
        cnt[d] = cnt.get(d, 0) + 1
    for dout, c in cnt.items():
        # prob = c / 32 => weight = 5 - log2(c)
        w = 5 - (c.bit_length() - 1)
        assert (1 << (5 - w)) == c
        DDT[(din, dout)] = w

# Also encode minimal CNF for exact 5-bit chi DDT (10 vars din[0..4], dout[0..4] + 4 weight-bit vars w[0..3] in unary:
# w=0 -> 0000, w=2 -> 1100, w=3 -> 1110, w=4 -> 1111)!
# Wait: for fast CNF generation, compute prime implicates / forbidden tuples over (din, dout, w_bits)!
# Even faster: there are only 32x32 = 1024 (din, dout) pairs; for each valid pair, we know exact w!
# Let's use simple exact row encoding with 3 weight-bits (w0,w1,w2,w3) where sum(w_k) == w:
# Actually: for ANY 5-bit row, valid (din, dout) is checked by blocking invalid (din, dout) OR using standard Keccak-chi CNF (only ~40 clauses per row!!)!
# Let's build the exact prime-implicate CNF for the 10+4=14-bit relation once via Quine-McCluskey / fast greedy Espresso in 0.2s!
def build_chi_cnf_template():
    # Encode valid (din[0..4], dout[0..4], w[0..3]) where w is unary (0000, 1100, 1110, 1111)!
    # Notice: if we split into (a) validity of (din, dout) [10 vars] and (b) weight lower-bound clauses:
    #   - w0 = 1 whenever din != 0  (since every din != 0 has w >= 2!)
    #   - w1 = w0                   (so w0 + w1 = 2 whenever din != 0 -> ONLY NEED 3 VARS: a0 (= din!=0, weight 2!), a1 (weight +1 if w>=3!), a2 (weight +1 if w==4!)!)
    # WHOA!! THAT'S SO CLEAN!!
    # Weight of a row = 2*a0 + a1 + a2 where:
    #   a0 = 1 iff din != 0
    #   a1 = 1 iff w(din, dout) >= 3
    #   a2 = 1 iff w(din, dout) == 4
    # Let's verify exact CNF clauses for:
    #   1. Invalid (din, dout) pairs -> block directly (only ~750? Wait: we can minimize 10-var boolean function in 0.1s!)
    #   2. (din, dout) with w>=3 => a1=1
    #   3. (din, dout) with w==4 => a2=1
    # Quick exact minimization for 10-var truth table (only 1024 entries!):
    def minimize_10(bad_set):
        # Simple iterative consensus / greedy cover over cubes of size <= 10 (takes 0.05s for 1024 entries!)
        # Actually represent cube as (val, mask) where bit i in mask means bit i is fixed to (val>>i)&1.
        # Find all prime implicants by expanding each bad point greedily:
        bad = set(bad_set)
        uncov = set(bad)
        clauses = []
        while uncov:
            x = next(iter(uncov))
            # Try dropping variables one by one to grow largest cube inside `bad`:
            mask = (1 << 10) - 1
            for bit in range(10):
                nmask = mask ^ (1 << bit)
                # Check if ALL points matching (x, nmask) are in `bad`:
                free_bits = [i for i in range(10) if not ((nmask >> i) & 1)]
                base = x & nmask
                ok = True
                for m in range(1 << len(free_bits)):
                    pt = base
                    for k, fb in enumerate(free_bits):
                        if (m >> k) & 1: pt |= (1 << fb)
                    if pt not in bad: ok = False; break
                if ok: mask = nmask
            # Remove all covered points:
            free_bits = [i for i in range(10) if not ((mask >> i) & 1)]
            base = x & mask
            for m in range(1 << len(free_bits)):
                pt = base
                for k, fb in enumerate(free_bits):
                    if (m >> k) & 1: pt |= (1 << fb)
                uncov.discard(pt)
            # Clause blocking (x, mask): for each fixed bit i, literal is -(i+1) if bit=1 else +(i+1)
            cl = [(-(i+1) if ((x >> i) & 1) else (i+1)) for i in range(10) if (mask >> i) & 1]
            clauses.append(cl)
        return clauses

    invalid = {din | (dout << 5) for din in range(32) for dout in range(32) if (din, dout) not in DDT}
    ge3 = {din | (dout << 5) for (din, dout), w in DDT.items() if w >= 3}
    eq4 = {din | (dout << 5) for (din, dout), w in DDT.items() if w == 4}
    # For w>=3 => a1, we can treat `invalid` as don't-cares (add `invalid` to bad_set for smaller cover!)!
    c_inv = minimize_10(invalid)
    c_ge3 = minimize_10(ge3 | invalid) # wait: only keep cubes that actually touch ge3!
    # Re-run cover targeting only ge3 while allowing `invalid` as don't-cares:
    def minimize_dc(target, dc):
        allowed = target | dc
        uncov = set(target)
        clauses = []
        while uncov:
            x = next(iter(uncov))
            mask = (1 << 10) - 1
            for bit in range(10):
                nmask = mask ^ (1 << bit)
                free_bits = [i for i in range(10) if not ((nmask >> i) & 1)]
                base = x & nmask
                ok = True
                for m in range(1 << len(free_bits)):
                    pt = base
                    for k, fb in enumerate(free_bits):
                        if (m >> k) & 1: pt |= (1 << fb)
                    if pt not in allowed: ok = False; break
                if ok: mask = nmask
            free_bits = [i for i in range(10) if not ((mask >> i) & 1)]
            base = x & mask
            for m in range(1 << len(free_bits)):
                pt = base
                for k, fb in enumerate(free_bits):
                    if (m >> k) & 1: pt |= (1 << fb)
                uncov.discard(pt)
            cl = [(-(i+1) if ((x >> i) & 1) else (i+1)) for i in range(10) if (mask >> i) & 1]
            clauses.append(cl)
        return clauses

    c_ge3 = minimize_dc(ge3, invalid)
    c_eq4 = minimize_dc(eq4, invalid)
    return c_inv, c_ge3, c_eq4

C_INV, C_GE3, C_EQ4 = build_chi_cnf_template()
print(f"Exact 5-bit chi DDT CNF template: {len(C_INV)} inv + {len(C_GE3)} ge3 + {len(C_EQ4)} eq4 clauses/row!")

def solve_minishake_trail(nr, max_tail_w, free_r0=True, w_bits=32, timeout_s=30):
    # Variables:
    #   A[r][x][y][z] for r=0..nr (after round r-1; r=0 is input diff Δ0 in rate!), x,y in 0..4, z in 0..w_bits-1
    #   B[r][x][y][z] for r=0..nr-1 (after theta+rho+pi of round r, before chi_r!)
    #   C[r][x][z]    for r=0..nr-1 (column parity of A[r])
    #   Row weight vars for rounds r = (1 if free_r0 else 0) .. nr-1 (note: in final round nr-1, only rows 0..1 matter for output A[0..7]!)
    nv = 0
    def new_v():
        nonlocal nv; nv += 1; return nv
    clauses = []
    def add_xor(lits):
        # Exact XOR(lits) == 0 via Tseitin chain of 3-XORs!
        if len(lits) == 2:
            a, b = lits; clauses.append([-a, b]); clauses.append([a, -b]); return
        if len(lits) == 3:
            a, b, c = lits
            clauses.append([-a,-b,-c]); clauses.append([-a,b,c]); clauses.append([a,-b,c]); clauses.append([a,b,-c])
            return
        t = new_v()
        add_xor([lits[0], lits[1], t])
        add_xor([t] + lits[2:])

    A = [[[[new_v() for z in range(w_bits)] for y in range(5)] for x in range(5)] for r in range(nr+1)]
    B = [[[[new_v() for z in range(w_bits)] for y in range(5)] for x in range(5)] for r in range(nr)]

    # Constraint 1: Δ0 in rate A[0..16] (capacity A[17..24] == 0, lane 16 top byte 24..31 == 0 for 0x1F pad!), nonzero!
    rate_vars = []
    for y in range(5):
        for x in range(5):
            idx = x + 5*y
            for z in range(w_bits):
                if idx >= 17 or (idx == 16 and z >= 24):
                    clauses.append([-A[0][x][y][z]])
                else:
                    rate_vars.append(A[0][x][y][z])
    clauses.append(rate_vars) # nonzero input diff!

    # Constraint 2: Output diff A[nr][0..7] == 0 (256-bit MiniSHAKE128 collision!!)!
    for idx in range(8):
        x, y = idx % 5, idx // 5
        for z in range(w_bits):
            clauses.append([-A[nr][x][y][z]])

    # Rounds 0..nr-1:
    w_lits = [] # each literal has weight 1 in Sinz sequential counter!
    for r in range(nr):
        # C[x][z] = XOR_y A[r][x][y][z]
        C = [[new_v() for z in range(w_bits)] for x in range(5)]
        D = [[new_v() for z in range(w_bits)] for x in range(5)]
        for x in range(5):
            for z in range(w_bits):
                add_xor([A[r][x][0][z], A[r][x][1][z], A[r][x][2][z], A[r][x][3][z], A[r][x][4][z], C[x][z]])
        for x in range(5):
            for z in range(w_bits):
                add_xor([C[(x+4)%5][z], C[(x+1)%5][(z-1)%w_bits], D[x][z]])
        for y in range(5):
            for x in range(5):
                idx = x + 5*y
                nx, ny = y, (2*x + 3*y) % 5
                sh = RHO[idx] & (w_bits - 1)
                for z in range(w_bits):
                    nz = (z + sh) & (w_bits - 1)
                    add_xor([A[r][x][y][z], D[x][z], B[r][nx][ny][nz]])
        # Chi_r on every row (ny, z):
        count_w = (r >= 1) if free_r0 else True
        for ny in range(5):
            for z in range(w_bits):
                in5  = [B[r][x][ny][z] for x in range(5)]
                out5 = [A[r+1][x][ny][z] for x in range(5)]
                v10 = in5 + out5
                for cl in C_INV:
                    clauses.append([(v10[abs(l)-1] if l > 0 else -v10[abs(l)-1]) for l in cl])
                if count_w:
                    # In the FINAL round (r == nr-1), rows ny in {2,3,4} have ZERO constraints on A_nr, so cost = 0!!
                    if r == nr - 1 and ny >= 2: continue
                    # Even on row ny == 1 of final round, only bits 0,1,2 are constrained to 0 (bits 3,4 are free)!
                    # Still count exact chi weight on rows 0, 1 (upper bound on true cost, very tight!).
                    a0 = new_v(); a1 = new_v(); a2 = new_v()
                    for v in in5: clauses.append([-v, a0]) # any active input -> a0=1
                    for cl in C_GE3:
                        clauses.append([(v10[abs(l)-1] if l > 0 else -v10[abs(l)-1]) for l in cl] + [a1])
                    for cl in C_EQ4:
                        clauses.append([(v10[abs(l)-1] if l > 0 else -v10[abs(l)-1]) for l in cl] + [a2])
                    # a0 counts as weight 2!
                    w_lits.extend([a0, a0, a1, a2])

    # Sinz sequential counter: sum(w_lits) <= max_tail_w!
    K = max_tail_w
    if K == 0:
        for l in w_lits: clauses.append([-l])
    else:
        n = len(w_lits)
        s = [[new_v() for _ in range(K)] for _ in range(n)]
        clauses.append([-w_lits[0], s[0][0]])
        for j in range(1, K): clauses.append([-s[0][j]])
        for i in range(1, n):
            clauses.append([-w_lits[i], s[i][0]])
            clauses.append([-s[i-1][0], s[i][0]])
            for j in range(1, K):
                clauses.append([-w_lits[i], -s[i-1][j-1], s[i][j]])
                clauses.append([-s[i-1][j], s[i][j]])
            clauses.append([-w_lits[i], -s[i-1][K-1]])

    cnf_path = f"/tmp/mini_r{nr}_w{K}.cnf"
    with open(cnf_path, "w") as f:
        f.write(f"p cnf {nv} {len(clauses)}\n")
        for cl in clauses:
            f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/cadical", "-t", str(timeout_s), cnf_path], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        # Parse assignment and print active bit counts per round!
        vals = {}
        for line in p.stdout.splitlines():
            if line.startswith("v "):
                for tok in line.split()[1:]:
                    v = int(tok)
                    if v != 0: vals[abs(v)] = (v > 0)
        wts = []
        for r in range(nr+1):
            wts.append(sum(1 for x in range(5) for y in range(5) for z in range(w_bits) if vals.get(A[r][x][y][z], False)))
        print(f"  [SAT!!] MiniSHAKE128 nr={nr} (free_r0={free_r0}) tail_w<={K:2d} in {dt:.2f}s! Active bits per round Δ0..Δ{nr} = {wts}")
        return True, vals, A
    elif p.returncode == 20:
        print(f"  [UNSAT] MiniSHAKE128 nr={nr} (free_r0={free_r0}) tail_w<={K:2d} in {dt:.2f}s")
        return False, None, None
    else:
        print(f"  [TIMEOUT {dt:.1f}s] MiniSHAKE128 nr={nr} (free_r0={free_r0}) tail_w<={K:2d}")
        return None, None, None

if __name__ == "__main__":
 print("=== CaDiCaL EXACT COLLISION-TRAIL SEARCH ON MiniSHAKE128 (Keccak-p[800, nr], r=544, c=256) ===")
# Test 3-round MiniSHAKE128 (nr=3, free_r0=True: R0 connected algebraically -> minimize R1+R2 weight!!):
 for K in [12, 16, 20, 24, 30, 36]:
     ok, vals, A = solve_minishake_trail(3, K, free_r0=True, timeout_s=25)
     if ok: break
# Test 4-round MiniSHAKE128 (nr=4, free_r0=True: R0 connected -> minimize R1+R2+R3 weight!!):
 for K in [40, 50, 60, 72]:
     ok, vals, A = solve_minishake_trail(4, K, free_r0=True, timeout_s=30)
     if ok: break
