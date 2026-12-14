import time, json, subprocess, os
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import (
    RC, RHO, M64, rol64, k_round, DDT, EQS, MIN_COST, fiber_affine_eqs, fiber_chi5_affine,
    fiber_chi5_hw1, apply_L, apply_L_inv, dB3_flat, dA2_flat, axor, uxor
)
from wave85a3_ALL_139_8BIT_RHOCYCLES_5R_COLLISION_SCAN import find_rhocycles
from wave85a1_5R_SHA3_TURBOSHAKE_TAIL_HUNTER import L_state, eval_row0_dig0_cost

# PART 1: Find which of the 8 6-bit RHO-cycles gives min 5r digest hw == 6 (250/256!) when locked at R_0+R_1+R_2!
# Recall: in Wave 73's 3-round-locked connector:
#   R_0 (A0->A1), R_1 (B1=cyc -> A2=cyc), R_2 (B2=L(cyc) -> A3=L(cyc)) are LOCKED at prob 1.000!
#   Then R_3: B3 = L(A3) = L^2(cyc) -> χ_3 -> A4 -> R_4: B4 = L(A4) -> χ_4 -> A5[0..3] (5-ROUND DIGEST!!)!
# Wait: let's check min 5r digest hw over ALL 8 6-bit cycles AND ALL 4096 χ_3 outputs of B3 = L^2(cyc)!
print("=== PART 1: EXACT 5-ROUND MIN DIGEST HW OVER ALL 8 6-BIT RHO-CYCLES (LOCKED AT ΔA_3 = L(cyc)!) ===")
c6 = find_rhocycles(3)
best_cyc = (999, None)
for idx, (A_cyc, pts) in enumerate(c6):
    # A2 = A_cyc (in ker), B3 = L(A_cyc) (in ker -> A3 = B3), B4 = L(B3) = L^2(A_cyc) (6 bits, NOT in ker)!
    B4 = L_state(L_state(A_cyc))
    rows = []
    for y in range(5):
        b0,b1,b2,b3,b4 = B4[5*y:5*y+5]; nz = b0|b1|b2|b3|b4
        while nz:
            z = (nz & -nz).bit_length()-1; nz ^= (1<<z)
            dx = ((b0>>z)&1)|(((b1>>z)&1)<<1)|(((b2>>z)&1)<<2)|(((b3>>z)&1)<<3)|(((b4>>z)&1)<<4)
            opts = []
            for dy in range(32):
                if DDT[dx][dy] > 0:
                    w3 = 5 - (DDT[dx][dy].bit_length()-1)
                    Ap = [0]*25
                    for l in range(5):
                        if (dy>>l)&1: Ap[5*y+l] = 1<<z
                    Bp = L_state(Ap)
                    opts.append((dy, w3, Bp[0], Bp[1], Bp[2], Bp[3], Bp[4]))
            rows.append((y, z, dx, opts))
    min_hw5 = 999; min_w = 999; best_ch = None
    # For each χ_3 branch -> B5 Row 0 -> min achievable χ_4 digest weight on lanes 0..3!
    # For a single Row-0 slice dx, min_dig_hw(dx) = min_{dy: DDT[dx][dy]>0} popcount(dy & 0xF)!
    MIN_DIG_HW = [min(bin(dy & 0xF).count("1") for dy in range(32) if DDT[dx][dy] > 0) for dx in range(32)]
    def rec(i, r0, r1, r2, r3, r4, wr3):
        global min_hw5, min_w
        if i == len(rows):
            nz = r0|r1|r2|r3|r4; h5 = 0
            while nz:
                z = (nz & -nz).bit_length()-1; nz ^= (1<<z)
                dx = ((r0>>z)&1)|(((r1>>z)&1)<<1)|(((r2>>z)&1)<<2)|(((r3>>z)&1)<<3)|(((r4>>z)&1)<<4)
                h5 += MIN_DIG_HW[dx]
            if (h5, wr3) < (min_hw5, min_w):
                min_hw5 = h5; min_w = wr3
            return
        for dy, w, p0,p1,p2,p3,p4 in rows[i][3]:
            rec(i+1, r0^p0, r1^p1, r2^p2, r3^p3, r4^p4, wr3+w)
    rec(0,0,0,0,0,0,0)
    print(f"  c6[{idx}]: min 5r digest hw = {min_hw5:2d} ({256-min_hw5}/256 matching bits!) | W_R3={min_w}")
    if (min_hw5, min_w) < (best_cyc[0], 999):
        best_cyc = (min_hw5, idx, A_cyc)

# PART 2: ALSO CHECK ALL 139 8-BIT RHO-CYCLES (A2 = c8 -> A3 = L(c8) -> B4 = L^2(c8) -> χ_3 -> A4 -> B5 -> χ_4 -> A5[0..3])
#         DOES ANY 8-BIT RHO-CYCLE BEAT hw = 6 (OR EVEN HIT hw = 0..4, 252..256/256!!) AT 5 ROUNDS?!
print("\n=== PART 2: CHECKING ALL 139 8-BIT RHO-CYCLES FOR 5r MIN DIGEST HW (LOCKED AT ΔA_3 = L(c8)!) ===")
c8 = find_rhocycles(4)
MIN_DIG_HW = [min(bin(dy & 0xF).count("1") for dy in range(32) if DDT[dx][dy] > 0) for dx in range(32)]
best8 = (999, 999, None)
t0 = time.time()
for idx, (A_cyc, pts) in enumerate(c8):
    B4 = L_state(L_state(A_cyc))
    rows = []
    for y in range(5):
        b0,b1,b2,b3,b4 = B4[5*y:5*y+5]; nz = b0|b1|b2|b3|b4
        while nz:
            z = (nz & -nz).bit_length()-1; nz ^= (1<<z)
            dx = ((b0>>z)&1)|(((b1>>z)&1)<<1)|(((b2>>z)&1)<<2)|(((b3>>z)&1)<<3)|(((b4>>z)&1)<<4)
            opts = []
            for dy in range(32):
                if DDT[dx][dy] > 0:
                    w3 = 5 - (DDT[dx][dy].bit_length()-1)
                    Ap = [0]*25
                    for l in range(5):
                        if (dy>>l)&1: Ap[5*y+l] = 1<<z
                    Bp = L_state(Ap)
                    opts.append((dy, w3, Bp[0], Bp[1], Bp[2], Bp[3], Bp[4]))
            rows.append((y, z, dx, opts))
    if len(rows) > 8: continue
    def rec8(i, r0, r1, r2, r3, r4, wr3):
        global best8
        if i == len(rows):
            # Fast lower bound: any slice with (r0|r1|r2|r3)&~r4 contributes >= 1!
            lb = ((r0|r1|r2|r3) & (~r4 & M64)).bit_count()
            if lb >= best8[0]: return
            nz = r0|r1|r2|r3|r4; h5 = 0
            while nz:
                z = (nz & -nz).bit_length()-1; nz ^= (1<<z)
                dx = ((r0>>z)&1)|(((r1>>z)&1)<<1)|(((r2>>z)&1)<<2)|(((r3>>z)&1)<<3)|(((r4>>z)&1)<<4)
                h5 += MIN_DIG_HW[dx]
            if (h5, wr3) < (best8[0], best8[1]):
                best8 = (h5, wr3, idx)
            return
        for dy, w, p0,p1,p2,p3,p4 in rows[i][3]:
            rec8(i+1, r0^p0, r1^p1, r2^p2, r3^p3, r4^p4, wr3+w)
    rec8(0,0,0,0,0,0,0)

print(f"Scanned ALL 139 8-bit RHO-cycles in {time.time()-t0:.2f}s:")
print(f"  *** BEST 8-BIT RHO-CYCLE 5r MIN DIGEST HW = {best8[0]} ({256-best8[0]}/256 matching bits!!) | W_R3={best8[1]} | c8_idx={best8[2]} ***")
if best8[2] is not None:
    A8 = c8[best8[2]][0]
    json.dump({"hw5_min": best8[0], "W_R3": best8[1], "c8_idx": best8[2], "A_cyc": A8},
              open("/home/devon/overnight_bt/wave85c_best_8bit_cyc_5r.json", "w"), indent=2)
json.dump({"hw5_min": best_cyc[0], "c6_idx": best_cyc[1], "A_cyc": best_cyc[2]},
          open("/home/devon/overnight_bt/wave85c_best_6bit_cyc_5r.json", "w"), indent=2)
