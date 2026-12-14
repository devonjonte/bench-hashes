import time, json
from itertools import product
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    best_dB2, apply_L, RC, RHO, M64, DDT, EQS
)

# For ANY 5-bit Row-0 slice dx at Round 4 (ΔB_4[0..4] at bit z):
# Check which output masks (mask on bits 0..3 -> 0xF for 256b, 0x7 for 192b, 0x3 for 128b, or 0x7 for z>=32 & 0xF for z<32 for 224b!)
# can be reached with hw == 0, 1, ... via χ_4!
def min_hw_mask(dx, mask4):
    return min(bin(dy & mask4).count("1") for dy in range(32) if DDT[dx][dy] > 0)

def best_w4_for_mask(dx, mask4, tgt_hw):
    return min(5 - (DDT[dx][dy].bit_length() - 1) for dy in range(32) if DDT[dx][dy] > 0 and bin(dy & mask4).count("1") == tgt_hw)

# Precompute for dx=0..31 and mask4 in {0x3 (128b), 0x7 (192b), 0xF (256b)}
MH = {m: [min_hw_mask(dx, m) for dx in range(32)] for m in (0x3, 0x7, 0xF)}
MW = {m: [best_w4_for_mask(dx, m, MH[m][dx]) for dx in range(32)] for m in (0x3, 0x7, 0xF)}

print("=== STRIKE 109A: EXHAUSTIVE 50 x 16 x 64 = 51,200-BRANCH 2-BIT ker(θ) 5r TRUNCATION SCAN ===", flush=True)
# Check exact global minimum hw across:
#   - 256b (SHA3-256 / TurboSHAKE128-256): all 64 bits of L0..L3
#   - 224b (FIPS 202 SHA3-224!!):          all 64 bits of L0..L2 + lo32 of L3 (z in 0..31 -> mask 0xF, z in 32..63 -> mask 0x7!)
#   - 192b (SHAKE128-192 / TurboSHAKE-192):all 64 bits of L0..L2 (mask 0x7!)
#   - 160b (SHAKE128-160 / TurboSHAKE-160):all 64 bits of L0..L1 + lo32 of L2 (z<32 -> 0x7, z>=32 -> 0x3!)
#   - 128b (SHAKE128-128 / TurboSHAKE-128):all 64 bits of L0..L1 (mask 0x3!)
best = {nb: (999, 999, None) for nb in (256, 224, 192, 160, 128)}
hits_224_le1 = []
hits_192_0 = []
hits_160_0 = []
hits_128_0 = []

for x in range(5):
    for y1 in range(5):
        for y2 in range(y1+1, 5):
            A3 = [0]*25; A3[x+5*y1]=1; A3[x+5*y2]=1
            B3 = apply_L(A3)
            act = []
            for y in range(5):
                m = B3[5*y]|B3[5*y+1]|B3[5*y+2]|B3[5*y+3]|B3[5*y+4]
                while m:
                    z = (m&-m).bit_length()-1; m &= m-1
                    dx = sum(((B3[5*y+l]>>z)&1)<<l for l in range(5))
                    act.append((y, z, [dy for dy in range(1,32) if DDT[dx][dy]>0]))
            # Compute eq1 once for this (x, y1, y2)!
            eq1_val = best_dB2(x, y1, y2)[0]
            for ch in product(*(a[2] for a in act)):
                A4 = [0]*25
                for (y, z, _), dy in zip(act, ch):
                    for l in range(5):
                        if (dy>>l)&1: A4[5*y+l] |= (1<<z)
                B4 = apply_L(A4)
                # Extract active Row-0 slices (z, dx)
                m0 = B4[0]|B4[1]|B4[2]|B4[3]|B4[4]
                slices = []
                while m0:
                    z = (m0&-m0).bit_length()-1; m0 &= m0-1
                    dx = sum(((B4[l]>>z)&1)<<l for l in range(5))
                    slices.append((z, dx))
                # Shift-invariant targets (256b, 192b, 128b)
                for nb, mk in ((256, 0xF), (192, 0x7), (128, 0x3)):
                    hw = sum(MH[mk][dx] for _, dx in slices)
                    w4 = sum(MW[mk][dx] for _, dx in slices)
                    if (hw, eq1_val, w4) < (best[nb][0], best[nb][1], 999):
                        best[nb] = (hw, eq1_val, (x, y1, y2, 0, w4, ch))
                    if nb == 192 and hw == 0: hits_192_0.append((eq1_val, w4, x, y1, y2, ch))
                    if nb == 128 and hw == 0: hits_128_0.append((eq1_val, w4, x, y1, y2, ch))
                # Shift-dependent targets (224b: L3[32..63] free; 160b: L2[32..63] free!)
                for dz in range(64):
                    hw224 = 0; w224 = 0; hw160 = 0; w160 = 0
                    for z, dx in slices:
                        zr = (z + dz) & 63
                        mk224 = 0xF if zr < 32 else 0x7
                        hw224 += MH[mk224][dx]; w224 += MW[mk224][dx]
                        mk160 = 0x7 if zr < 32 else 0x3
                        hw160 += MH[mk160][dx]; w160 += MW[mk160][dx]
                    if (hw224, eq1_val, w224) < (best[224][0], best[224][1], 999):
                        best[224] = (hw224, eq1_val, (x, y1, y2, dz, w224, ch))
                    if hw224 <= 1:
                        hits_224_le1.append((hw224, eq1_val, w224, x, y1, y2, dz, ch))
                    if (hw160, eq1_val, w160) < (best[160][0], best[160][1], 999):
                        best[160] = (hw160, eq1_val, (x, y1, y2, dz, w160, ch))
                    if hw160 == 0:
                        hits_160_0.append((eq1_val, w160, x, y1, y2, dz, ch))

print("\n=== EXACT GLOBAL OPTIMA ACROSS ALL 51,200 2-BIT ker(θ) 5r BRANCHES ===", flush=True)
for nb in (256, 224, 192, 160, 128):
    hw, eq1v, info = best[nb]
    x, y1, y2, dz, w4, ch = info
    print(f"  {nb:3d}-bit digest: min_hw = {hw} ({nb-hw}/{nb}!!) | eq1={eq1v:3d}, W_R4={w4:2d}, ΔA_3=({x},{y1})+({x},{y2}), dz={dz:2d}", flush=True)

hits_224_le1.sort(); hits_192_0.sort(); hits_160_0.sort(); hits_128_0.sort()
print(f"\nCOUNTS: hw224<=1: {len(hits_224_le1)} | hw192==0: {len(hits_192_0)} | hw160==0: {len(hits_160_0)} | hw128==0: {len(hits_128_0)}", flush=True)
for label, arr in [("TOP hw224<=1 (FIPS 202 SHA3-224!!)", hits_224_le1[:8]),
                   ("TOP hw192==0 (192-bit FULL 5r COLLISION!!)", hits_192_0[:8]),
                   ("TOP hw160==0 (160-bit FULL 5r COLLISION!!)", hits_160_0[:8]),
                   ("TOP hw128==0 (128-bit FULL 5r COLLISION!!)", hits_128_0[:8])]:
    print(f"\n  {label}:", flush=True)
    for row in arr: print("   ", row, flush=True)
