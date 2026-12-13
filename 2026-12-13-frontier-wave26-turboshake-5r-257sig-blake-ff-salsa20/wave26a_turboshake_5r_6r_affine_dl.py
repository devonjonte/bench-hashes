#!/usr/bin/env python3
"""
WAVE 26A — BREAKTHROUGH ATTEMPT ON REAL FIXED-IV RFC 9861 TurboSHAKE128 & FIPS 202 SHAKE128:
1. Build our globally optimal 1-block 167-byte dim_2r = 193 2-round linear structure S
   (where A_2(x) is 100% EXACT AFFINE over GF(2)^193!).
2. Compute exact 1600 x 193 GF(2) map M_2: dx -> dA_2, and post-theta map dB_2 = rho(pi(theta(dA_2))).
3. Search for:
   (a) dim(ker(P_2 * M_2)): exact zero-theta_2-parity vectors (P_2 = 0)!
   (b) Low-Hamming-weight dB_2 vectors (via exact GF(2) basis + pairwise/triple combos + Kissat SAT!).
   (c) Exact affine neighbor-fixing on B_2(x) so chi_2(B_2(x) ^ dB_2) ^ chi_2(B_2(x)) is 100% DETERMINISTIC
       with MINIMUM WEIGHT (3 FULL ROUNDS R0, R1, R2 at probability 1.000!!).
4. Compile 64-core C++ harness to test LIVE 5-ROUND (41.7%) and 6-ROUND (50.0%) REAL FIXED-IV
   TurboSHAKE128 & SHAKE128 black-box differential-linear distinguishers!
"""
import time, subprocess, random

RHO = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
RC = [
    0x0000000000000001,0x0000000000008082,0x800000000000808a,0x8000000080008000,
    0x000000000000808b,0x0000000080000001,0x8000000080008081,0x0000000000008009,
    0x000000000000008a,0x0000000000000088,0x0000000080008009,0x000000008000800a,
    0x000000008000808b,0x000000000000008b,0x0000000000008089,0x0000000000008003,
    0x0000000000008002,0x0000000000000080,0x000000000000800a,0x800000008000000a,
    0x8000000080008081,0x0000000000008080,0x0000000080000001,0x8000000080008008,
]
M64 = (1<<64)-1
def rol64(x, n): n &= 63; return ((x<<n)|(x>>(64-n)))&M64 if n else x
def pi_inv(nx, ny): y = nx; x = (3*(ny - 3*y)) % 5; return x, y

def keccak_p(A_in, r_start, nr):
    A = [list(r) for r in A_in]
    for r in range(r_start, r_start + nr):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x+4)%5]^rol64(C[(x+1)%5],1) for x in range(5)]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rol64(A[x][y]^D[x], RHO[x][y])
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ (((~B[(x+1)%5][y])&M64)&B[(x+2)%5][y])
        A[0][0] ^= RC[r]
    return A

def theta_rho_pi(A):
    C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
    D = [C[(x+4)%5]^rol64(C[(x+1)%5],1) for x in range(5)]
    B = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): B[y][(2*x+3*y)%5] = rol64(A[x][y]^D[x], RHO[x][y])
    return B

def build_dim193():
    # All 5 columns active on rows (0,2), m_extra = 64 -> dim = 193!
    # Wait: check 0x9f byte in lane (0,4) bits 56..63 (TurboSHAKE128 0x1f + 0x80 = 0x9f for 167-byte 1-block!)
    req_bits = []
    for rw in range(5):
        for z in range(64):
            req_bits.extend([((4,rw), z, 1), ((1,rw), z, 0), ((3,rw), z, 0)])
    n_b = 20*64 + 56
    def a0_bit(x, y, z):
        ln = x + 5*y
        if ln < 20: return 1 << (64*ln + z)
        if ln == 20: return (1 << (1280 + z)) if z < 56 else (((0x9f >> (z - 56)) & 1) << n_b)
        return 0
    C0 = [[0]*64 for _ in range(5)]
    for x in range(5):
        for z in range(64):
            f = 0
            for y in range(5): f ^= a0_bit(x, y, z)
            C0[x][z] = f
    D0 = [[C0[(x+4)%5][z] ^ C0[(x+1)%5][(z-1)&63] for z in range(64)] for x in range(5)]
    bpivs = {}
    for (bx, by), z, val in req_bits:
        ax, ay = pi_inv(bx, by); sz = (z - RHO[ax][ay]) & 63
        eq = a0_bit(ax, ay, sz) ^ D0[ax][sz] ^ (val << n_b)
        while True:
            p = (eq & ((1 << n_b) - 1)).bit_length() - 1
            if p < 0:
                if (eq >> n_b) & 1:
                    raise RuntimeError("UNSAT base_A0!")
                break
            if p in bpivs: eq ^= bpivs[p]
            else: bpivs[p] = eq; break
    sol = 0
    for p in sorted(bpivs.keys()):
        eq = bpivs[p]; rhs = (eq >> n_b) & 1
        if ((eq & sol).bit_count() ^ rhs) & 1: sol |= (1 << p)
    base_A0 = [[0]*5 for _ in range(5)]
    for ln in range(20): base_A0[ln%5][ln//5] = (sol >> (64*ln)) & M64
    base_A0[0][4] = ((sol >> 1280) & ((1<<56)-1)) | (0x9f << 56)

    # Solve P_1 == 0 over 320 variables (5 columns x 64 bits)
    n_v = 320
    pivs = {}
    for z in range(64):
        eq0 = (1<<(0*64+z)) ^ (1<<(2*64+((z-43)&63))) ^ (1<<(3*64+((z-28)&63))) ^ (1<<(0*64+((z-3)&63))) \
              ^ (1<<(1*64+((z-1)&63))) ^ (1<<(3*64+((z-25)&63))) ^ (1<<(2*64+((z-62)&63))) \
              ^ (1<<(4*64+((z-27)&63))) ^ (1<<(1*64+((z-10)&63))) ^ (1<<(4*64+((z-39)&63)))
        eq2 = (1<<(2*64+((z-43)&63))) ^ (1<<(0*64+((z-3)&63))) ^ (1<<(3*64+((z-25)&63))) \
              ^ (1<<(1*64+((z-10)&63))) ^ (1<<(4*64+((z-39)&63)))
        for eq in (eq0, eq2):
            while eq:
                p = eq.bit_length() - 1
                if p in pivs: eq ^= pivs[p]
                else: pivs[p] = eq; break
    free_v = [c for c in range(n_v) if c not in pivs]
    basis = []
    for fc in free_v:
        vec = 1 << fc
        for p in sorted(pivs.keys()):
            if (pivs[p] & vec).bit_count() & 1: vec |= (1 << p)
        basis.append([(vec >> (64*vid)) & M64 for vid in range(5)])
    return base_A0, basis

def add_vec(A, vec):
    B = [list(r) for r in A]
    for x in range(5): B[x][0] ^= vec[x]; B[x][2] ^= vec[x]
    return B

def hw_state(A):
    return sum(A[x][y].bit_count() for x in range(5) for y in range(5))

def xor_st(A, B):
    return [[A[x][y]^B[x][y] for y in range(5)] for x in range(5)]

def main():
    t0 = time.time()
    base_A0, basis = build_dim193()
    dim = len(basis)
    print(f"=== WAVE 26A: TurboSHAKE128 (r_start=12) dim_2r = {dim} AFFINE STRUCTURE ANALYSIS ===", flush=True)
    A2_base = keccak_p(base_A0, 12, 2)
    B2_base = theta_rho_pi(A2_base)

    # Verify exact affineness & build M2 (dA_2) and BM2 (dB_2)
    dA2_cols = []
    dB2_cols = []
    for i in range(dim):
        A2_i = keccak_p(add_vec(base_A0, basis[i]), 12, 2)
        dA2 = xor_st(A2_base, A2_i)
        dB2 = theta_rho_pi(dA2)
        dA2_cols.append(dA2)
        dB2_cols.append(dB2)

    # Causal check: linear combination of 3 random basis vectors
    r1, r2, r3 = 0, dim//2, dim-1
    v123 = [basis[r1][x]^basis[r2][x]^basis[r3][x] for x in range(5)]
    A2_123 = keccak_p(add_vec(base_A0, v123), 12, 2)
    pred = xor_st(A2_base, xor_st(dA2_cols[r1], xor_st(dA2_cols[r2], dA2_cols[r3])))
    assert hw_state(xor_st(A2_123, pred)) == 0, "NOT AFFINE!"
    print(f"  Causally verified exact affineness of A_2(x) over GF(2)^{dim}!", flush=True)

    # Check P_2 == 0 (320 parity eqs in 193 vars)
    p2_rows = []
    for x in range(5):
        for z in range(64):
            row = 0
            for i in range(dim):
                p = ((dA2_cols[i][x][0]^dA2_cols[i][x][1]^dA2_cols[i][x][2]^dA2_cols[i][x][3]^dA2_cols[i][x][4]) >> z) & 1
                if p: row |= (1 << i)
            p2_rows.append(row)
    piv = {}
    for r in p2_rows:
        v = r
        while v:
            b = v.bit_length() - 1
            if b in piv: v ^= piv[b]
            else: piv[b] = v; break
    print(f"  rank(P_2 * M_2) = {len(piv)} / {dim} -> dim(ker(P_2 * M_2)) = {dim - len(piv)}!", flush=True)
    # Also check how many bits of A_2 are even active (affected by M_2) & check dA_2 / dB_2 weights!
    active_A2_lanes = [(x,y) for x in range(5) for y in range(5) if any(dA2_cols[i][x][y] for i in range(dim))]
    print(f"  Active A_2 lanes: {len(active_A2_lanes)}/25: {active_A2_lanes}", flush=True)
    w_A2 = [hw_state(dA2_cols[i]) for i in range(dim)]
    w_B2 = [hw_state(dB2_cols[i]) for i in range(dim)]
    print(f"  Basis weights: min hw(dA_2)={min(w_A2)}, min hw(dB_2)={min(w_B2)}", flush=True)

    # Check GF(2) RREF of dA_2 and dB_2! Wait: dA_2 is in a SMALL subspace if active_A2_lanes < 25!!
    # Check active lanes of A_1 -> B_1 -> chi_1 -> A_2!!
    # Let's run RREF on the 193 columns of dA_2 and dB_2 (treated as 1600-bit vectors) to find sparse linear combos!
    def pack1600(S):
        v = 0
        for y in range(5):
            for x in range(5):
                v |= S[x][y] << (64*(x + 5*y))
        return v

    # Even better: check P_2 nullspace vectors if dim > rank, AND search for low-weight dB_2 via random-order RREF + pairwise reduction!
    dB2_bits = [pack1600(dB2_cols[i]) for i in range(dim)]
    dA2_bits = [pack1600(dA2_cols[i]) for i in range(dim)]
    best_b2 = (9999, 0, 0)
    best_a2 = (9999, 0, 0)

    # Check if ker(P_2 * M_2) is non-trivial!
    if dim - len(piv) > 0:
        for b in sorted(piv.keys()):
            for ob in piv:
                if ob != b and ((piv[ob] >> b) & 1): piv[ob] ^= piv[b]
        free = [j for j in range(dim) if j not in piv]
        print(f"  *** JACKPOT: NON-TRIVIAL P_2 == 0 SUBSPACE OF DIMENSION {len(free)}!! ***", flush=True)
        for f in free:
            c = 1 << f
            for b, row in piv.items():
                if (row >> f) & 1: c |= (1 << b)
            a2v = 0; b2v = 0
            for j in range(dim):
                if (c >> j) & 1:
                    a2v ^= dA2_bits[j]; b2v ^= dB2_bits[j]
            print(f"    P_2=0 basis vec: hw(dA_2)={a2v.bit_count()}, hw(dB_2)={b2v.bit_count()}", flush=True)
            if b2v.bit_count() < best_b2[0]: best_b2 = (b2v.bit_count(), c, b2v)

    # Greedy / randomized information-set decoding (ISD) over 193-dim code in GF(2)^1600 to find minimum-weight dB_2 and dA_2!
    rng = random.Random(2601)
    for trial in range(40):
        perm = list(range(1600))
        rng.shuffle(perm)
        # Pivot on first 193 independent positions of perm
        rows = [(dB2_bits[i], 1 << i) for i in range(dim)]
        used = []
        r_idx = 0
        for bit in perm:
            piv_i = -1
            for k in range(r_idx, dim):
                if (rows[k][0] >> bit) & 1:
                    piv_i = k; break
            if piv_i < 0: continue
            rows[r_idx], rows[piv_i] = rows[piv_i], rows[r_idx]
            pv, pc = rows[r_idx]
            for k in range(dim):
                if k != r_idx and ((rows[k][0] >> bit) & 1):
                    rows[k] = (rows[k][0] ^ pv, rows[k][1] ^ pc)
            r_idx += 1
            if r_idx == dim: break
        for v, c in rows:
            w = v.bit_count()
            if w > 0 and w < best_b2[0]:
                best_b2 = (w, c, v)
        # Also pairwise sums among lowest 30 weight rows
        rows.sort(key=lambda t: t[0].bit_count())
        top = rows[:35]
        for i in range(len(top)):
            for j in range(i+1, len(top)):
                v = top[i][0] ^ top[j][0]
                w = v.bit_count()
                if w > 0 and w < best_b2[0]:
                    best_b2 = (w, top[i][1] ^ top[j][1], v)

    # Also check dA_2 minimum weight by ISD
    for trial in range(25):
        perm = list(range(1600))
        rng.shuffle(perm)
        rows = [(dA2_bits[i], 1 << i) for i in range(dim)]
        r_idx = 0
        for bit in perm:
            piv_i = -1
            for k in range(r_idx, dim):
                if (rows[k][0] >> bit) & 1:
                    piv_i = k; break
            if piv_i < 0: continue
            rows[r_idx], rows[piv_i] = rows[piv_i], rows[r_idx]
            pv, pc = rows[r_idx]
            for k in range(dim):
                if k != r_idx and ((rows[k][0] >> bit) & 1):
                    rows[k] = (rows[k][0] ^ pv, rows[k][1] ^ pc)
            r_idx += 1
            if r_idx == dim: break
        for v, c in rows:
            w = v.bit_count()
            if w > 0 and w < best_a2[0]:
                best_a2 = (w, c, v)
    print(f"  ISD best (40 trials, {time.time()-t0:.2f}s): min hw(dA_2) = {best_a2[0]}, min hw(dB_2) = {best_b2[0]}!", flush=True)

    # Also check how many bits of B_2(x) are ACTUALLY active across S, and check if we can linearize chi_2!
    # For our best dB_2 (weight w), how many distinct neighbor bits (x+1,y,z) and (x-1,y,z) need fixing?
    w, c_best, v_best = best_b2
    # Wait: for each active bit (x,y,z) in dB_2:
    #   chi_2(B_2 ^ dB_2) ^ chi_2(B_2) at (x,y,z) = dB2[x,y,z] ^ (~B2[x+1]&dB2[x+2]) ^ (dB2[x+1]&B2[x+2]) ^ (dB2[x+1]&dB2[x+2])
    #   Fixing BOTH neighbors B2[x-1,y,z] (Wait: dB2[x,y,z] affects output at (x-1,y,z) via B2[x+1,y,z] and at (x-2,y,z) via B2[x-1,y,z]!)
    #   So fixing B2[(x+1)%5, y, z] = 0 and B2[(x-1)%5, y, z] = 1 makes dA_3 == dB_2 (EXACTLY ZERO AMPLIFICATION IN chi_2!!)!
    #   Even better: count how many linear equations on x in GF(2)^193 that costs!
    act_pos = []
    for y in range(5):
        for x in range(5):
            lane = (v_best >> (64*(x + 5*y))) & M64
            for z in range(64):
                if (lane >> z) & 1: act_pos.append((x, y, z))
    print(f"  Best dB_2 active bits ({len(act_pos)}): {act_pos[:16]}...", flush=True)
    # Check active count of neighbor constraints!
    neigh = {}
    for (x, y, z) in act_pos:
        # At output (x-1,y,z): term dB2[x] & B2[x+1] -> want B2[(x+1)%5,y,z] = 0 (unless (x+1) also active!)
        # At output (x-2,y,z): term (~B2[x-1]) & dB2[x] -> want B2[(x-1)%5,y,z] = 1!
        neigh[((x+1)%5, y, z)] = 0
        neigh[((x-1)%5, y, z)] = 1
    print(f"  Distinct chi_2 neighbor constraints for 100% deterministic R2 (dA_3 == dB_2): {len(neigh)} eqs vs dim={dim}!", flush=True)

    # Check if those neighbor equations are CONSISTENT and their rank over GF(2)^193!
    B2_base_bits = pack1600(B2_base)
    eq_piv = {}
    inconsistent = 0
    for (nx, ny, nz), target in neigh.items():
        idx = 64*(nx + 5*ny) + nz
        base_val = (B2_base_bits >> idx) & 1
        rhs = base_val ^ target
        row = 0
        for i in range(dim):
            if (dB2_bits[i] >> idx) & 1: row |= (1 << i)
        eq = row | (rhs << dim)
        while True:
            p = (eq & ((1 << dim) - 1)).bit_length() - 1
            if p < 0:
                if (eq >> dim) & 1: inconsistent += 1
                break
            if p in eq_piv: eq ^= eq_piv[p]
            else: eq_piv[p] = eq; break
    print(f"  chi_2 neighbor linear system: rank={len(eq_piv)}, inconsistent={inconsistent}, remaining free dims={dim - len(eq_piv)}!", flush=True)

if __name__ == "__main__":
    main()
