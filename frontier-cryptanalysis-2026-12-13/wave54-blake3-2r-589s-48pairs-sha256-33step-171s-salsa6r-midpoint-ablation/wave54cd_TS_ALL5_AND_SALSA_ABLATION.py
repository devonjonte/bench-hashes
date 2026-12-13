#!/usr/bin/env python3
"""
1. Wave 54C: Exact hw(B_3) and 256-bit digest hw(B_3[0..3]) across ALL 5/5 Lean-certified
   rate-fitting 6-bit RHO-cycles in Keccak-f[1600] (Wave50C.turboshake128_exact_5_rate_cycles)!
2. Wave 54D: Live 0.14s/key 6-round Salsa20 blind secret-key recovery ablation across 16 random
   256-bit keys comparing ZERO-PNB (0x0000) vs Lean-proved MIDPOINT-PNB (0x8000)!
"""
import subprocess

RHO = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
def rol64(x, n): n %= 64; return ((x << n) | (x >> (64 - n))) & 0xffffffffffffffff
def lin_rho_pi(A):
    B = [0]*25
    for x in range(5):
        for y in range(5): B[y + 5*((2*x+3*y)%5)] = rol64(A[x+5*y], RHO[x][y])
    return B
def lin_theta(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    return [A[x+5*y] ^ D[x] for y in range(5) for x in range(5)]

print("=== 1. WAVE 54C: COMPLETE 5/5 LEAN-CERTIFIED 6-BIT RHO-CYCLE B_3 DIGEST SPARSITY TABLE ===", flush=True)
cycles5 = [
    ("Wave 28A!", (0,1,2), (1,0,2)),
    ("cyc#0 CAP-FREE!", (0,1,3), (1,3,2)),
    ("cyc#A", (0,2,3), (3,0,2)),
    ("cyc#B", (0,2,4), (0,1,3)),
    ("cyc#C", (1,2,4), (0,2,3)),
]
for lbl, (x0,x1,x2), (r0,r1,r2) in cycles5:
    z0 = 0; z1 = (z0 + RHO[x0][r1] - RHO[x1][r1]) % 64; z2 = (z1 + RHO[x1][r2] - RHO[x2][r2]) % 64
    DA0 = [0]*25
    DA0[x0+5*r0]|=1<<z0; DA0[x0+5*r1]|=1<<z0
    DA0[x1+5*r1]|=1<<z1; DA0[x1+5*r2]|=1<<z1
    DA0[x2+5*r2]|=1<<z2; DA0[x2+5*r0]|=1<<z2
    B1 = lin_rho_pi(lin_theta(DA0)); B2 = lin_rho_pi(lin_theta(B1)); B3 = lin_rho_pi(lin_theta(B2))
    hw_all = sum(x.bit_count() for x in B3); hw_dig = sum(B3[l].bit_count() for l in range(4))
    print(f"  {lbl:16s} cols={(x0,x1,x2)} rows={(r0,r1,r2)}: hw(B3)={hw_all:2d}/1600 | hw(B3[0..3])={hw_dig:2d}/256 | row0={[B3[l].bit_count() for l in range(5)]}", flush=True)

# 2. Wave 54D: Zero-PNB vs Midpoint-PNB head-to-head on Wave 41B's 16-key live blind 6r Salsa20 recovery!
src41 = open("/home/devon/overnight_bt/wave41b_VERIFY_6R_SALSA20_SUM_COLLAPSED_BLIND_RECOVERY.cpp").read()
# Build a zero-PNB version by stripping the midpoint constants `(1U << 19)`, `| 1U`, `(1U << 15)`, `| 2U`, `(1U << 14)`!
src_zero = src41.replace("| (1U << 19)", "").replace("| 1U", "").replace("| (1U << 15) ", "").replace("| 2U", "").replace("| (1U << 14)", "")
open("/home/devon/overnight_bt/wave54d_salsa6r_zero_pnb.cpp", "w").write(src_zero)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave54d_salsa6r_zero_pnb.cpp", "-o", "/home/devon/overnight_bt/wave54d_zero"], check=True)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave41b_VERIFY_6R_SALSA20_SUM_COLLAPSED_BLIND_RECOVERY.cpp", "-o", "/home/devon/overnight_bt/wave54d_mid"], check=True)
print("\n=== 2. WAVE 54D-ZERO: LIVE 6r SALSA20 BLIND RECOVERY WITH STANDARD ZERO-PNB (0x0000) ===", flush=True)
out_z = subprocess.run(["/home/devon/overnight_bt/wave54d_zero"], capture_output=True, text=True, check=True).stdout
print("\n".join(out_z.splitlines()[-7:]), flush=True)
print("\n=== 2. WAVE 54D-MID:  LIVE 6r SALSA20 BLIND RECOVERY WITH LEAN-PROVED MIDPOINT-PNB (0x8000) ===", flush=True)
out_m = subprocess.run(["/home/devon/overnight_bt/wave54d_mid"], capture_output=True, text=True, check=True).stdout
print("\n".join(out_m.splitlines()[-7:]), flush=True)
