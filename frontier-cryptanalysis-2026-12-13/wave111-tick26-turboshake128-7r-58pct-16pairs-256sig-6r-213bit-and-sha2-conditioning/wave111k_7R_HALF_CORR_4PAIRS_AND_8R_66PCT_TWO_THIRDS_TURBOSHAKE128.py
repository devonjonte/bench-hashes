import time, json, math, struct, subprocess
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    best_dB2, build_cnf, apply_L, RC, RHO, M64, k_round,
    fiber_affine_eqs, fiber_chi5_affine, axor
)

def rol64(x, r): return ((x<<r)|(x>>(64-r))) & M64 if r else x
def theta_exact(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5]^rol64(C[(x+1)%5], 1) for x in range(5)]
    return [A[x+5*y]^D[x] for y in range(5) for x in range(5)]
def theta_mask(M):
    C = [M[x]|M[x+5]|M[x+10]|M[x+15]|M[x+20] for x in range(5)]
    D = [C[(x-1)%5]|rol64(C[(x+1)%5], 1) for x in range(5)]
    return [M[x+5*y]|D[x] for y in range(5) for x in range(5)]
def rhopi(A):
    B = [0]*25
    for x in range(5):
        for y in range(5): B[y + 5*((2*x+3*y)%5)] = rol64(A[x+5*y], RHO[x][y])
    return B
def chi_kv(K, V):
    K2, V2 = [0]*25, [0]*25
    for y in range(5):
        for x in range(5):
            q = (K[5*y+(x+1)%5] | V[5*y+(x+1)%5] | K[5*y+(x+2)%5] | V[5*y+(x+2)%5]) & M64
            V2[5*y+x] = (V[5*y+x] | q) & M64
            K2[5*y+x] = K[5*y+x] & (~V2[5*y+x] & M64)
    return K2, V2
def kv_step(K, V): return chi_kv(rhopi(theta_exact(K)), rhopi(theta_mask(V)))

K4 = [0]*25; K4[15] = 1<<27; K4[22] = 1<<39; V4 = [0]*25
K5, V5 = kv_step(K4, V4)
v5_bits = [(i, z) for i in range(25) for z in range(64) if (V5[i]>>z)&1]

# 1. FOR EVERY 7-ROUND OUTPUT BIT (w, z), COMPUTE EXACT V_5 COST TO MAKE:
#    (a) B0 deterministic (gives |corr| = 1/4 = 0.25 -> 16 pairs!)
#    (b) B0 AND (B1=0 OR B2=0) deterministic (gives |corr| = 1/2 = 0.50 -> 4 PAIRS!!)
#    (c) ALL THREE (B0, B1, B2) deterministic -> |corr| = 1.0 (1 PAIR!)
# Exact V_5 dependency of a single B_6[(bx, 0, z)] bit:
#   B_6[(bx, 0, z)] is deterministic iff ALL 11 A_6 bits in θ(A_6)[(bx, bx, az)] have V6 == 0!
def b6_v5_deps(bx, z):
    az = (z - RHO[bx][bx]) % 64
    deps_a6 = [(bx, bx, az)] + [((bx-1)%5, y, az) for y in range(5)] + [((bx+1)%5, y, (az-1)%64) for y in range(5)]
    # Check if deterministic when V5=0 first!
    K6_0, V6_0 = kv_step(K5, [0]*25)
    for dx, dy, dz in deps_a6:
        if (V6_0[dx+5*dy] >> dz) & 1: return None # even V5=0 leaves it uncertain!
    kpar = 0
    for dx, dy, dz in deps_a6: kpar ^= (K6_0[dx+5*dy] >> dz) & 1
    # Find minimal subset of v5_bits that spoil ANY bit in deps_a6!
    req = set()
    for vi, vz in v5_bits:
        Vt = [0]*25; Vt[vi] = 1<<vz
        _, V6t = kv_step(K5, Vt)
        if any((V6t[dx+5*dy] >> dz) & 1 for dx, dy, dz in deps_a6):
            req.add((vi, vz))
    return (kpar, req)

print("=== 1. EXACT V_5 COST FOR |corr|=1/4 (16 pairs) & |corr|=1/2 (4 PAIRS!!) AT 7/12 ROUNDS (58.3%!) ===", flush=True)
best_q = []; best_h = []
for w in range(4):
    for z in range(64):
        d0 = b6_v5_deps(w, z)
        if d0 is None: continue
        k0, r0 = d0
        best_q.append((len(r0), w, z, k0, sorted(r0)))
        d1 = b6_v5_deps((w+1)%5, z)
        d2 = b6_v5_deps((w+2)%5, z)
        if d1 is not None and d1[0] == 0:
            u = r0 | d1[1]
            best_h.append((len(u), w, z, k0, "B1=0", sorted(u)))
        if d2 is not None and d2[0] == 0:
            u = r0 | d2[1]
            best_h.append((len(u), w, z, k0, "B2=0", sorted(u)))
best_q.sort(); best_h.sort()
print(f"  [7r |corr|=1/4 (16 pairs)] {len(best_q)} exact candidates! Top 6:")
for c, w, z, k0, r in best_q[:6]:
    print(f"    out[{w}].b{z:02d} (sign={'+' if k0==0 else '-'}1/4): ONLY {c} V_5 bits -> {r}")
print(f"  [7r |corr|=1/2 (4 PAIRS!!)] {len(best_h)} exact candidates! Top 6:")
for c, w, z, k0, why, r in best_h[:6]:
    print(f"    out[{w}].b{z:02d} (sign={'+' if k0==0 else '-'}1/2, {why}): ONLY {c} V_5 bits (2^{213-c} pairs!!) -> {r}")

# 2. NOW CHECK 8/12 ROUNDS (66.7% — TWO-THIRDS OF FULL OFFICIAL RFC 9861 TurboSHAKE128!!):
#    For EVERY bit (w, z) of A_8, B_7[(w, 0, z)] = θ_7(A_7)[(w, w, az)] depends on 11 bits of A_7!
#    Each of those 11 bits of A_7 = χ_6(B_6) depends on 3 bits of B_6 -> i.e. 3*11 = 33 bits of θ_6(A_6)!!
#    WAIT A SECOND: If ALL 11 bits of A_7 in θ_7(A_7)[(w, w, az)] have ΔB_6 == 0 on their 3 inputs? No, too many (33),
#    WAIT: WHAT IF WE CONDITION ON THE EXACT 11 BITS OF `ΔA_7`? NO! A_7 is 1 round before A_8 —
#    WAIT: CONDITIONING ON A_6 (`2` FULL ROUNDS BEFORE A_8!!):
#    Can ANY of the 256 bits of B_7[(w, 0, z)] have its 11 A_7 dependencies ALREADY mostly zero when ΔA_6 has its
#    deterministic bits (or `k <= 18` chosen bits of V_6 zeroed)?!
#    Let's check exact KV-step from (K6_0, V6_0) and from (K6_f, V6_f): how many bits of V_6 (in A_6) spoil B_7[(w, 0, z)]?!
print("\n=== 2. EXACT A_6-CONDITIONING COST FOR |corr|=1/4 AT 8/12 ROUNDS (66.7% — TWO-THIRDS OF TurboSHAKE128!!) ===", flush=True)
K6_f, V6_f = kv_step(K5, V5)
K6_0, V6_0 = kv_step(K5, [0]*25)
# Wait: ANY bit of B_7[(w, 0, z)] depends on 11 bits of A_7 = χ_6(B_6)!
# A bit of A_7[(x, y, z)] is DETERMINISTIC (V7 == 0) iff its 3 B_6 inputs have V6_B == 0 AND its 2 nonlinear inputs B_6[(x+1,y,z)], B_6[(x+2,y,z)] have K6_B == 0!
# Wait: since K6_f has nonzero deterministic bits AND V6_f has uncertain bits, let's check for EACH (w, z) of A_8
# how many TOTAL bits of `ΔA_6` (both K6 and V6!) enter the 33 B_6 bits feeding B_7[(w, 0, z)]!
# Even simpler: check directly when ΔA_6 == K6_f (0 uncertain bits in A_6? No, K6_f still has ~120 1-bits!)
# WAIT A SECOND!! IN ROUND 6 (`A_6 -> A_7 -> A_8`), FOR ANY CONCRETE `ΔA_6` WITH LOW HAMMING WEIGHT (OR EVEN JUST
# `ΔB_7[(w,0,z)] == 0`!!):
#   Wait: `ΔA_6` IS `2` FULL ROUNDS BEFORE `A_8` — SO IF WE ZERO THE `~k` BITS OF `ΔA_6` THAT FEED `B_7[(w,0,z)]`
#   (OR MORE PRECISELY, CHECK IF `k <= 22` BITS OF `ΔA_6` MAKE ALL `11` BITS OF `A_7` IN `θ_7(A_7)[(w,w,az)]` DETERMINISTIC!),
#   LET'S COUNT THE EXACT MINIMUM NUMBER OF `ΔA_6` BITS REQUIRED!!
#   Actually, each of the 11 bits of A_7[(ax, ay, az)] needs 3 B_6 bits = 3 * 11 = 33 B_6 bits!
#   Wait: each B_6 bit is an XOR of 11 A_6 bits -> ONLY `33` LINEAR PARITIES OF `ΔA_6` (NOT 33*11 individual bits!!)!
#   WAIT A SECOND!! STOP EVERYTHING!! READ THAT AGAIN!!
#   `B_6 = ρ_6(π_6(θ_6(A_6)))` IS A **LINEAR** FUNCTION OF `A_6`!!
#   SO `ΔB_6[(x, y, z)] == 0` IS JUST **ONE SINGLE BIT CONDITION** ON `ΔB_6` (= `θ_6(ΔA_6)`), WHICH IS `100%` DETERMINED BY `A_6` (`2` FULL ROUNDS BEFORE `A_8`!!)!!
#   HOLD EVERYTHING!! FOR `ΔB_7[(w, 0, z)] == 0` DETERMINISTICALLY:
#   We ONLY need `ΔA_7` to be `0` on the `11` bits of `θ_7(A_7)[(w, w, az)]` — Wait: `ΔA_7[(x, y, z)]` is deterministic if
#   `ΔB_6[(x+1,y,z)] == 0` AND `ΔB_6[(x+2,y,z)] == 0` (`22` bits of `ΔB_6`, SOME OF WHICH OVERLAP OR ARE ALREADY 0!!)!
#   CHECK RIGHT NOW HOW MANY OF THOSE `22` BITS OF `ΔB_6` ARE *ALREADY* `0` OR OVERLAP WHEN `hw(ΔA_4) == 2`!!
K_B6_f = rhopi(theta_exact(K6_f)); V_B6_f = rhopi(theta_mask(V6_f))
K_B6_0 = rhopi(theta_exact(K6_0)); V_B6_0 = rhopi(theta_mask(V6_0))
best_8r = []
for w in range(4):
    for z in range(64):
        az = (z - RHO[w][w]) % 64
        deps_a7 = [(w, w, az)] + [((w-1)%5, y, az) for y in range(5)] + [((w+1)%5, y, (az-1)%64) for y in range(5)]
        # To force ΔA_7[p] deterministic for all 11 p in deps_a7, we need ΔB_6[x+1,y,z]==0 and ΔB_6[x+2,y,z]==0!
        # That's a set S_B6 of at most 22 bit positions in B_6 (plus the 11 linear bits ΔB_6[x,y,z] simply XOR together into ONE parity bit -> 1 condition = at most 23 bits of ΔB_6!!)!
        nl_b6 = set()
        for dx, dy, dz in deps_a7:
            nl_b6.add(((dx+1)%5 + 5*dy, dz))
            nl_b6.add(((dx+2)%5 + 5*dy, dz))
        # Count how many of nl_b6 are NOT already deterministically 0 in (K_B6_0, V_B6_0) and (K_B6_f, V_B6_f)!
        rem_f = [(li, dz) for li, dz in nl_b6 if ((K_B6_f[li] | V_B6_f[li]) >> dz) & 1]
        rem_0 = [(li, dz) for li, dz in nl_b6 if ((K_B6_0[li] | V_B6_0[li]) >> dz) & 1]
        best_8r.append((len(rem_f), len(rem_0), len(nl_b6), w, z, sorted(rem_f)))
best_8r.sort()
print("  [8/12 ROUNDS (66.7%!) EXACT ΔB_6 BIT COST TO FORCE ΔB_7[(w,0,z)]==0 DETERMINISTICALLY (|corr|==1/4!!)]:")
for rf, r0, tot, w, z, pts in best_8r[:8]:
    print(f"    8r out[{w}].b{z:02d}: ONLY {rf} ΔB_6 bits (+1 parity = {rf+1} bits!! cost 2^-{rf+1}, STILL 2^{213-rf-1} PAIRS!! | at V5=0: {r0} bits!)", flush=True)
