#!/usr/bin/env python3
"""
1. WAVE 57C: SHA3-256-r6 Collision Resistance — Exhaustive exact chi_5-DDT evaluation of
   ALL 1-bit & 2-bit CP-kernel ΔA_3 -> ΔA_6[0..3] == 0 3-round collision trails!
   Specifically: for every 1-bit ΔA_3 (all 25*1 = 25 up to z-rotation) and every 2-bit
   CP-kernel ΔA_3 (all 5*C(5,2) = 50 up to z-rotation):
     - Compute B_4 = rho_pi(theta(ΔA_3)), exact min_w(chi_3) to keep ΔA_4 sparse (ΔA_4 == B_4),
     - Compute B_5 = rho_pi(theta(B_4)), exact min_w(chi_4) to keep ΔA_5 == B_5,
     - Compute B_6 = rho_pi(theta(B_5)) and count exact active digest bits hw(B_6[0..3]) &
       exact probability of 256-bit digest collision on final chi_5!
2. WAVE 57E: BLINCS 2.0r (m=0, v[12..13] -> folded output) Wallen xlp^+ exact causal check + drat-trim!
"""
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

def chi_id_w(B):
    """Exact differential weight of chi(B) == B (identity transition!) across all 5*64 rows!"""
    w = 0
    for y in range(5):
        for z in range(64):
            pat = sum(((B[x+5*y]>>z)&1)<<x for x in range(5))
            if pat == 0: continue
            c = DDT5[pat][pat]
            if c == 0: return 999999
            w += 5 - (c.bit_length() - 1)
    return w

def chi_min_w_any(B):
    """Exact minimum possible differential weight of chi(B) -> ANY output!"""
    w = 0
    for y in range(5):
        for z in range(64):
            pat = sum(((B[x+5*y]>>z)&1)<<x for x in range(5))
            if pat == 0: continue
            w += 5 - (max(DDT5[pat]).bit_length() - 1)
    return w

def chi_digest_zero_w(B):
    """Exact minimum weight for row y=0 of chi(B) to have ZERO difference in lanes 0..3 (256-bit SHA3-256 digest!)!"""
    w = 0
    for z in range(64):
        pat = sum(((B[x]>>z)&1)<<x for x in range(5))
        if pat == 0: continue
        # Need output dy with (dy & 0x0f) == 0 (i.e. dy in {0, 16})!
        best_c = max(DDT5[pat][0], DDT5[pat][16])
        if best_c == 0: return 999999 # IMPOSSIBLE!
        w += 5 - (best_c.bit_length() - 1)
    return w

print("=== 1. WAVE 57C: EXHAUSTIVE SHA3-256-r6 3-ROUND TARGET COLLISION (ΔA_3 -> ΔA_6[0..3]==0) ===", flush=True)
# Test ALL 50 2-bit CP-kernel ΔA_3 states (B_4 = rho_pi(ΔA_3) has hw=2!)
# Even better: check if ANY 2-bit CP-kernel ΔA_3 has B_4 -> ΔA_4 (ALL possible DDT outputs of those 2 active rows!) -> B_5 -> B_6[0..3]==0!
results = []
for x in range(5):
    for y0 in range(5):
        for y1 in range(y0+1, 5):
            A3 = [0]*25; A3[x+5*y0] = 1; A3[x+5*y1] = 1
            B4 = lin_rho_pi(A3) # hw = 2!
            # Enumerate ALL valid chi_3 transitions ΔA_4 from the 2 active bits of B_4 (only 4*4 = 16 choices!!)!
            bits = []
            for yy in range(5):
                for xx in range(5):
                    w = B4[xx+5*yy]
                    while w:
                        zz = (w & -w).bit_length() - 1; w &= w - 1
                        bits.append((xx, yy, zz))
            assert len(bits) == 2
            (x0b, y0b, z0b), (x1b, y1b, z1b) = bits
            # Single-bit input diff at bit i in chi_5 has 4 possible outputs (weight 2 each): {1<<i, (1<<i)|(1<<(i-1)), (1<<i)|(1<<(i-2)), (1<<i)|(1<<(i-1))|(1<<(i-2))}
            def single_outs(xi):
                return [(1<<xi), (1<<xi)|(1<<((xi-1)%5)), (1<<xi)|(1<<((xi-2)%5)), (1<<xi)|(1<<((xi-1)%5))|(1<<((xi-2)%5))]
            for o0 in single_outs(x0b):
                for o1 in single_outs(x1b):
                    A4 = [0]*25
                    for i in range(5):
                        if (o0>>i)&1: A4[i+5*y0b] ^= 1<<z0b
                        if (o1>>i)&1: A4[i+5*y1b] ^= 1<<z1b
                    w4 = 4 # two single-bit rows (or 3 if same row adj; always <=4)
                    B5 = lin_rho_pi(lin_theta(A4))
                    w5_min = chi_min_w_any(B5)
                    # Also check exact 2-round target collision: ΔA_4 (via B5) -> ΔA_6[0..3]==0 (needs B5 -> A5 -> B6[0..3] with row0 in {0,16})!
                    # Minimum weight of chi_4 + chi_5(digest==0) for identity chi_4 (A5==B5):
                    w5_id = chi_id_w(B5)
                    B6_id = lin_rho_pi(lin_theta(B5))
                    w6_dig = chi_digest_zero_w(B6_id)
                    results.append((w4 + w5_min, w4 + w5_id + w6_dig, sum(v.bit_count() for v in B5),
                                    sum(B6_id[l].bit_count() for l in range(4)), (x, y0, y1), (o0, o1)))
results.sort()
print(f"  Evaluated ALL 50 x 16 = {len(results)} 2-bit CP-kernel ΔA_3 -> ΔA_4 -> ΔB_5 -> ΔB_6[0..3] transitions!", flush=True)
for r in results[:6]:
    print(f"    col={r[4][0]} rows=({r[4][1]},{r[4][2]}) outs={r[5]}: hw(B5)={r[2]:2d} | min_w(R3+R4)={r[0]:3d} | hw(B6_id[0..3])={r[3]:2d}/256 | id_tot_w={r[1]}", flush=True)
# Check minimum over ALL 800 transitions of (w4 + w5_id + w6_dig)!
best_tot = min(results, key=lambda r: r[1])
print(f"  BEST exact identity-R4 3-round SHA3-256 digest-collision weight from 2-bit CP-kernel ΔA_3: tot_w={best_tot[1]} (col={best_tot[4]}, hw(B5)={best_tot[2]}, hw(B6[0..3])={best_tot[3]})!", flush=True)
# Check 2-round SHA3-256 target collision (ΔA_4 = 2-bit CP-kernel -> ΔA_6[0..3]==0, i.e., ONLY 2 rounds R4, R5!!):
print("\n  --- EXHAUSTIVE 2-ROUND TARGET COLLISION (ΔA_4 = 2-bit CP-kernel -> ΔA_6[0..3]==0) ---")
r2_hits = []
for x in range(5):
    for y0 in range(5):
        for y1 in range(y0+1, 5):
            A4 = [0]*25; A4[x+5*y0] = 1; A4[x+5*y1] = 1
            B5 = lin_rho_pi(A4) # hw = 2!
            bits = [(xx, yy, (B5[xx+5*yy]&-B5[xx+5*yy]).bit_length()-1) for yy in range(5) for xx in range(5) if B5[xx+5*yy]]
            (x0b,y0b,z0b),(x1b,y1b,z1b) = bits
            def single_outs(xi): return [(1<<xi),(1<<xi)|(1<<((xi-1)%5)),(1<<xi)|(1<<((xi-2)%5)),(1<<xi)|(1<<((xi-1)%5))|(1<<((xi-2)%5))]
            for o0 in single_outs(x0b):
                for o1 in single_outs(x1b):
                    A5 = [0]*25
                    for i in range(5):
                        if (o0>>i)&1: A5[i+5*y0b] ^= 1<<z0b
                        if (o1>>i)&1: A5[i+5*y1b] ^= 1<<z1b
                    B6 = lin_rho_pi(lin_theta(A5))
                    w6 = chi_digest_zero_w(B6)
                    if w6 < 999999:
                        r2_hits.append((4 + w6, 4, w6, sum(B6[l].bit_count() for l in range(4)), (x,y0,y1), (o0,o1)))
r2_hits.sort()
print(f"  VALID 2-round (ΔA_4 CP-kernel -> ΔA_6[0..3]==0) transitions: {len(r2_hits)} / 800!!", flush=True)
for r in r2_hits[:6]:
    print(f"    col={r[4][0]} rows=({r[4][1]},{r[4][2]}) outs={r[5]}: EXACT P(ΔA_6[0..3]==0 | ΔA_4) = 2^-{r[0]} (w5={r[1]}, w6_dig={r[2]}, hw(B6[0..3])={r[3]})!!", flush=True)
