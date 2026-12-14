import time, itertools, json
from wave85a1_5R_SHA3_TURBOSHAKE_TAIL_HUNTER import RHO, M64, rol64, DDT, W_DIG0, L_state, eval_row0_dig0_cost

# Check ALL 800 2-bit ker(theta) ΔA_3 branches and their EXACT B_5 Row-0 (lanes 0..4) vectors!
# Also check 1-bit ΔB_4 (non-kernel ΔA_3? No, ΔA_3 = L^{-1}(ΔB_4) only needs ΔB_3 -> ΔA_3!).
# Wait: for our 3-round-locked connector, we lock R_0 + R_1 + R_2 => ΔA_3 = χ_2(ΔB_3)!
# If ΔA_3 has hw == 4 (in ker(theta)), then ΔB_4 = pi(rho(ΔA_3)) ALSO has hw == 4!
# And ΔB_5 = L(ΔA_4) is LINEAR in ΔA_4!
# So for ANY two 2-bit ker(theta) branches (b1, b2 shifted by dz), ΔB_5(b1 ^ shift(b2, dz)) == ΔB_5(b1) ^ shift(ΔB_5(b2), dz)!!
# Notice: a Row-0 slice is VALID iff (lanes 0..3 == 0) OR (lane 4 == 1 AND dx in VALID_ROW0)!
# In particular, if lanes 0..3 of ΔB_5(b1) == lanes 0..3 of shift(ΔB_5(b2), dz), then ALL 256 digest bits of B_5 are ZERO (prob 1.000 at R_4!!)!

t0 = time.time()
branches = []
for x in range(5):
    for y1, y2 in itertools.combinations(range(5), 2):
        bx1, by1, z1 = y1, (2*x+3*y1)%5, RHO[x][y1]
        bx2, by2, z2 = y2, (2*x+3*y2)%5, RHO[x][y2]
        for dy1 in [d for d in range(32) if DDT[1<<bx1][d] > 0]:
            for dy2 in [d for d in range(32) if DDT[1<<bx2][d] > 0]:
                A4 = [0]*25
                for l in range(5):
                    if (dy1>>l)&1: A4[5*by1 + l] ^= (1 << z1)
                    if (dy2>>l)&1: A4[5*by2 + l] ^= (1 << z2)
                B5 = L_state(A4)
                r0 = tuple(B5[:5]) # (w0, w1, w2, w3, w4)
                bad, cr4 = eval_row0_dig0_cost(B5)
                hw_dig = sum(bin(B5[i]).count("1") for i in range(4))
                branches.append((x, y1, y2, dy1, dy2, r0, bad, cr4, hw_dig))

branches.sort(key=lambda b: (b[6], b[8]))
print(f"Computed all {len(branches)} 2-bit ker(theta) branches in {time.time()-t0:.3f}s!")
print("Top 8 single 2-bit branches (min bad forbidden slices, min hw_dig on B5[0..3]):")
for b in branches[:8]:
    x,y1,y2,dy1,dy2,r0,bad,cr4,hwd = b
    print(f"  x={x} y=({y1},{y2}) dy=({dy1:2d},{dy2:2d}) | bad_slices={bad:2d} hw_B5[0..3]={hwd:2d} W_R4={cr4:2d} | B5[0..4]={[hex(w) for w in r0]}")

# Check ALL pairs (i, j, dz) of the 800 branches (only check pairs with bad1 + bad2 <= 12 first, PLUS exact hash on B5[0..3]!)
# 1. Exact MITM hash on B5[0..3] (ZERO digest diff in B5 -> W_R4 == 0, FULL 256/256-bit 5r collision!!):
dig_map = {}
for idx, b in enumerate(branches):
    r0 = b[5]
    nz = r0[0] | r0[1] | r0[2] | r0[3]
    if nz == 0:
        print("  *** IMPOSSIBLE?! 2-bit with 0 dig bits:", b)
        continue
    # Canonicalize by shifting every set bit of nz to 0
    tmp = nz
    while tmp:
        z0 = (tmp & -tmp).bit_length() - 1
        tmp ^= (1 << z0)
        key = tuple(rol64(r0[k], -z0) for k in range(4))
        dig_map.setdefault(key, []).append((idx, z0))

exact_zero_hits = []
for key, lst in dig_map.items():
    if len(lst) < 2: continue
    for a in range(len(lst)):
        i1, z1 = lst[a]
        for b in range(a+1, len(lst)):
            i2, z2 = lst[b]
            dz = (z1 - z2) % 64
            if i1 == i2 and dz == 0: continue
            exact_zero_hits.append((i1, i2, dz))
print(f"\nExact B5[0..3]==0 4-bit ker(theta) pairs: {len(exact_zero_hits)}")

# 2. Check ALL pairs among the top 200 lowest-bad branches (200*200*64 = 2.56M checks -> ~2s!) for bad == 0 (via L4=1!) OR bad == 1!!
top_b = branches[:160]
best_4 = (999, 999, None)
zero_bad_4 = []
t1 = time.time()
for i in range(len(top_b)):
    b1 = top_b[i]
    w10, w11, w12, w13, w14 = b1[5]
    for j in range(i, len(top_b)):
        b2 = top_b[j]
        w20, w21, w22, w23, w24 = b2[5]
        # Only dz where at least one forbidden slice of b1 overlaps a nonzero slice of b2 can improve bad!
        # Wait: checking all 64 dz for 160*160/2 = 12,800 pairs is 819,200 checks! Fast enough if we filter by popcount first!
        for dz in range(64):
            if i == j and dz == 0: continue
            r0 = w10 ^ rol64(w20, dz)
            r1 = w11 ^ rol64(w21, dz)
            r2 = w12 ^ rol64(w22, dz)
            r3 = w13 ^ rol64(w23, dz)
            r4 = w14 ^ rol64(w24, dz)
            # Fast lower bound on bad: any slice with (r0|r1|r2|r3) == 1 and r4 == 0 is AUTOMATICALLY forbidden!
            fb_mask = (r0 | r1 | r2 | r3) & (~r4 & M64)
            fb_cnt = fb_mask.bit_count()
            if fb_cnt > best_4[0] and fb_cnt > 2: continue
            # Exact check on all nonzero slices!
            nz = r0 | r1 | r2 | r3 | r4
            bad = fb_cnt; cost = 0
            # Check slices where r4 == 1!
            r4nz = r4
            while r4nz:
                z = (r4nz & -r4nz).bit_length() - 1; r4nz ^= (1 << z)
                dx = ((r0>>z)&1)|(((r1>>z)&1)<<1)|(((r2>>z)&1)<<2)|(((r3>>z)&1)<<3)|16
                w = W_DIG0[dx]
                if w is None: bad += 1
                else: cost += w
            if bad == 0:
                zero_bad_4.append((cost, i, j, dz))
            if (bad, cost) < (best_4[0], best_4[1]):
                best_4 = (bad, cost, (i, j, dz))

print(f"Scanned 160x160x64 = 819k 4-bit ker(theta) combinations in {time.time()-t1:.2f}s:")
print(f"  *** ZERO-FORBIDDEN-SLICE 5r FULL COLLISION HITS (bad==0): {len(zero_bad_4)}!! ***")
print(f"  *** BEST 4-BIT (min bad forbidden slices, W_R4): bad={best_4[0]}, W_R4={best_4[1]} ***")
if zero_bad_4:
    zero_bad_4.sort()
    for c, i, j, dz in zero_bad_4[:10]:
        print(f"    FULL 5r COLLISION!! W_R4={c} (W_R3<=8 => W_tot<={c+8}!!): b1={top_b[i][:5]} + shift(b2={top_b[j][:5]}, dz={dz})")
elif best_4[2] is not None:
    i, j, dz = best_4[2]
    print(f"    BEST NEAR-COLLISION: bad={best_4[0]}, W_R4={best_4[1]} | b1={top_b[i][:5]} + shift(b2={top_b[j][:5]}, dz={dz})")
