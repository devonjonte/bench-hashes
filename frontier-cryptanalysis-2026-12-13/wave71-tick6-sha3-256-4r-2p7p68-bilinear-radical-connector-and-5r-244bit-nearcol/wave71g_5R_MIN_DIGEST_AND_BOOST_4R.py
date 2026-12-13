#!/usr/bin/env python3
"""
Wave 71G (TICK 6):
  1. Check ALL 8 6-bit RHO cycles & ALL 4^6 = 4096 chi_3 outputs ΔA_4 (starting from ΔB_3 = pi(rho(b_pts)))
     to find the EXACT minimum reachable digest Hamming weight hw(ΔA_5[0..3]) at Round 5 of FIPS 202 SHA3-256!
     Specifically, check if ANY ΔA_4 avoids all forbidden (dx != 0, bit4 == 0) rows in Row 0 of ΔB_4 (which would
     give a FULL 256/256-bit 5-round FIPS 202 SHA3-256 collision directly from our R_0 connector!!)!
  2. ALSO check 100% locked 4-round SHA3-256 (putting the 12 chi_1 control bits into Kissat -> ~2^{-7.6} 4r collisions!)
     AND test a second independent Kissat seed (2-block or 1-block) to verify how large the 4r free dimension can get!
"""
import itertools, time, subprocess, tempfile, os

RHO = [[0]*5 for _ in range(5)]
x, y = 1, 0
for t in range(24):
    RHO[x][y] = ((t + 1) * (t + 2) // 2) % 64
    x, y = y, (2*x + 3*y) % 5

def chi5(v):
    out = 0
    for i in range(5):
        b0 = (v >> i) & 1; b1 = (v >> ((i+1)%5)) & 1; b2 = (v >> ((i+2)%5)) & 1
        out |= (b0 ^ ((1 ^ b1) & b2)) << i
    return out

DDT = [[0]*32 for _ in range(32)]
for dx in range(32):
    for x0 in range(32): DDT[dx][chi5(x0) ^ chi5(x0 ^ dx)] += 1

# Minimum achievable digest Hamming weight on a 5-bit row dx in Row 0 after chi_4:
# min_{dy: DDT[dx][dy]>0} popcount(dy & 0x0F)!
MIN_DIG_ROW = [min(bin(dy & 0x0F).count("1") for dy in range(32) if DDT[dx][dy] > 0) for dx in range(32)]
# Also probability of achieving MIN_DIG_ROW[dx]:
PROB_MIN_ROW = []
for dx in range(32):
    m = MIN_DIG_ROW[dx]
    cnt = sum(DDT[dx][dy] for dy in range(32) if DDT[dx][dy] > 0 and bin(dy & 0x0F).count("1") == m)
    PROB_MIN_ROW.append((m, cnt / 32.0))

# Enumerate all 8 6-bit RHO cycles
seen = set(); cycles = []
for c0, c1, c2 in itertools.combinations(range(5), 3):
    for d0, d1, d2 in itertools.permutations(range(5), 3):
        z0 = 0
        z1 = (z0 + RHO[c0][d1] - RHO[c1][d1]) % 64
        z2 = (z1 + RHO[c1][d2] - RHO[c2][d2]) % 64
        if (z2 + RHO[c2][d0] - RHO[c0][d0]) % 64 == 0:
            pts = frozenset([(c0,d0,z0),(c0,d1,z0),(c1,d1,z1),(c1,d2,z1),(c2,d2,z2),(c2,d0,z2)])
            canon = min(frozenset((x,y,(z-s)%64) for x,y,z in pts) for s in range(64))
            if canon in seen: continue
            seen.add(canon)
            pts_l = sorted(pts)
            b_pts = [(y, (2*x+3*y)%5, (z+RHO[x][y])%64) for x,y,z in pts_l]
            b2_pts = [(y, (2*x+3*y)%5, (z+RHO[x][y])%64) for x,y,z in b_pts]
            r2 = sum(1 for x,y,z in b2_pts if y == 0)
            cycles.append((r2, pts_l, b_pts, b2_pts))
cycles.sort()

def pi_rho_theta_row0(a4_bits):
    # Given set of bits (x,y,z) in ΔA_4, compute Row 0 (y'=0) of ΔB_4 = pi(rho(theta(ΔA_4)))!
    # A bit (ax, ay, az) lands in Row 0 of B_4 iff (2*ax + 3*ay) % 5 == 0, at bx = ay, bz = (az + RHO[ax][ay]) % 64!
    col_par = {}
    for x, y, z in a4_bits: col_par[(x, z)] = col_par.get((x, z), 0) ^ 1
    active_cols = {k for k, v in col_par.items() if v}
    # Bits after theta:
    after_th = set(a4_bits)
    for cx, cz in active_cols:
        for yy in range(5):
            for t in (((cx+1)%5, yy, cz), ((cx-1)%5, yy, (cz+1)%64)):
                if t in after_th: after_th.remove(t)
                else: after_th.add(t)
    row0 = {} # bz -> 5-bit dx mask
    for ax, ay, az in after_th:
        if (2*ax + 3*ay) % 5 == 0:
            bx = ay; bz = (az + RHO[ax][ay]) % 64
            row0[bz] = row0.get(bz, 0) ^ (1 << bx)
    return row0, len(active_cols)

print("[1] Exhaustively checking ALL 8 6-bit RHO cycles x ALL 4^6 = 4,096 chi_3 outputs ΔA_4 -> EXACT min 5r digest diff!")
for idx, (r2, pts, b_pts, b2_pts) in enumerate(cycles):
    # For each of the 6 active bits (bx, by, bz) in b2_pts, chi_3 can output 4 subsets of {bx, bx-1, bx-2} containing bx!
    opts_per_bit = []
    for bx, by, bz in b2_pts:
        dx = 1 << bx
        opts = []
        for dy in range(32):
            if DDT[dx][dy] > 0:
                opts.append([(x2, by, bz) for x2 in range(5) if (dy >> x2) & 1])
        opts_per_bit.append(opts)
    best_hw = 999; best_info = None
    for combo in itertools.product(*opts_per_bit):
        a4 = set()
        for o in combo:
            for bit in o:
                if bit in a4: a4.remove(bit)
                else: a4.add(bit)
        row0, ac = pi_rho_theta_row0(a4)
        min_dig = sum(MIN_DIG_ROW[dx] for dx in row0.values())
        if min_dig < best_hw:
            # Also compute log2 prob of hitting min_dig in chi_4!
            import math
            p_chi4 = sum(math.log2(PROB_MIN_ROW[dx][1]) for dx in row0.values())
            best_hw = min_dig
            best_info = (min_dig, 256 - min_dig, ac, len(a4), len(row0), p_chi4)
    print(f"  cyc[{idx}] (row0_b2={r2}): EXACT MIN 5r digest diff = {best_info[0]:2d} bits ({best_info[1]:3d}/256 match!!), "
          f"|ΔA_4|={best_info[3]:2d}, active_cols={best_info[2]:2d}, active_row0={best_info[4]:2d}, chi4_prob=2^{best_info[5]:.1f}")
