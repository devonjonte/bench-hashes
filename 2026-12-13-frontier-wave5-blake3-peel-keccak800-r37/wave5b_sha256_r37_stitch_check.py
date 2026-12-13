#!/usr/bin/env python3
"""
WAVE 5B — INSPECT `sha256_r37_6STEP_REAL_K37_f0_s{1..12}.json` AND TEST THE STEP-1 STEPS `6..9` STITCH
TO COMPLETE A FULL END-TO-END `sha256-r37` (`hashsma.sh` LIVE EXPLORATORY TRACK!) SEMI-FREE-START WITNESS!!
"""
import json, glob

M = 0xFFFFFFFF
K37 = [0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
       0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
       0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
       0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
       0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354]
def ror(x, n): return ((x >> n) | (x << (32 - n))) & M
def S0(x): return ror(x, 2) ^ ror(x, 13) ^ ror(x, 22)
def S1(x): return ror(x, 6) ^ ror(x, 11) ^ ror(x, 25)
def s0(x): return ror(x, 7) ^ ror(x, 18) ^ (x >> 3)
def s1(x): return ror(x, 17) ^ ror(x, 19) ^ (x >> 10)
def CH(x, y, z): return (x & y) ^ ((~x & M) & z)
def MAJ(x, y, z): return (x & y) ^ (x & z) ^ (y & z)

d = json.load(open("/home/devon/overnight_bt/sha256_r37_6STEP_REAL_K37_f0_s1.json"))
A1 = {int(k): v for k, v in d["A1"].items()}; A2 = {int(k): v for k, v in d["A2"].items()}
E1 = {int(k): v for k, v in d["E1"].items()}; E2 = {int(k): v for k, v in d["E2"].items()}

print("=== INSPECTING `sha256_r37_6STEP_REAL_K37_f0_s1.json` ===")
for i in range(6, 16):
    dA = (A2[i] - A1[i]) & M; dE = (E2[i] - E1[i]) & M
    w1_s = w2_s = dW_s = ""
    if i >= 10:
        w1 = (E1[i] - A1[i-4] - E1[i-4] - S1(E1[i-1]) - CH(E1[i-1], E1[i-2], E1[i-3]) - K37[i]) & M
        w2 = (E2[i] - A2[i-4] - E2[i-4] - S1(E2[i-1]) - CH(E2[i-1], E2[i-2], E2[i-3]) - K37[i]) & M
        okA1 = ((E1[i] - A1[i-4] + S0(A1[i-1]) + MAJ(A1[i-1], A1[i-2], A1[i-3])) & M) == A1[i]
        okA2 = ((E2[i] - A2[i-4] + S0(A2[i-1]) + MAJ(A2[i-1], A2[i-2], A2[i-3])) & M) == A2[i]
        w1_s = f"W1=0x{w1:08x} W2=0x{w2:08x} ΔW=0x{(w2-w1)&M:08x} okA=({okA1},{okA2})"
    print(f"  step {i:2d}: ΔA=0x{dA:08x} (hw={(A1[i]^A2[i]).bit_count():2d}) | ΔE=0x{dE:08x} (hw={(E1[i]^E2[i]).bit_count():2d}) | {w1_s}")

# WAIT A SECOND!! CHECK STEPS `6, 7, 8, 9` RIGHT NOW!!
# In `r37` shifted `-1`, we want `A1[2..5] == A2[2..5]` AND `E1[2..5] == E2[2..5]` (ZERO diff entering step 6!!)!
# Look at the SHA-256 `A`-equation at steps `i = 6, 7, 8, 9`:
#   `A[i] - E[i] = -A[i-4] + S0(A[i-1]) + MAJ(A[i-1], A[i-2], A[i-3])`
# Rearranging for `A[i-4]` (`i = 6, 7, 8, 9` => `A[2], A[3], A[4], A[5]`!!):
#   `A1[i-4] = E1[i] - A1[i] + S0(A1[i-1]) + MAJ(A1[i-1], A1[i-2], A1[i-3])`
#   `A2[i-4] = E2[i] - A2[i] + S0(A2[i-1]) + MAJ(A2[i-1], A2[i-2], A2[i-3])`
# HOLY MOLY!! CHECK WHETHER `A1[2..5] == A2[2..5]` IS ALREADY DETERMINED BY `A[6..9]` AND `E[6..9]`!!
# Look at `i = 9`: `A1[5] == A2[5]` requires:
#   `(E2[9] - A2[9] + S0(A2[8]) + MAJ(A2[8], A2[7], A2[6])) == (E1[9] - A1[9] + S0(A1[8]) + MAJ(A1[8], A1[7], A1[6]))`!
# Check on ALL 12 bridges how close `A1[5]` and `A2[5]` are!
for fn in sorted(glob.glob("/home/devon/overnight_bt/sha256_r37_6STEP_REAL_K37_f0_s*.json"))[:4]:
    dd = json.load(open(fn))
    a1 = {int(k): v for k, v in dd["A1"].items()}; a2 = {int(k): v for k, v in dd["A2"].items()}
    e1 = {int(k): v for k, v in dd["E1"].items()}; e2 = {int(k): v for k, v in dd["E2"].items()}
    A5_1 = (e1[9] - a1[9] + S0(a1[8]) + MAJ(a1[8], a1[7], a1[6])) & M
    A5_2 = (e2[9] - a2[9] + S0(a2[8]) + MAJ(a2[8], a2[7], a2[6])) & M
    print(f"  {fn.split('/')[-1]}: implied A1[5]=0x{A5_1:08x}, A2[5]=0x{A5_2:08x}, diff=0x{(A5_2-A5_1)&M:08x}")

# ALSO check: WHY did `s1` solve steps `10..15`? Because we ONLY fixed steps `10..15` (`6` steps!) and left `A[6..9], E[6..9]`
# free in the SAT solver — SO IF WE JUST ADD THE 4 EQUATIONS `A1[2..5] == A2[2..5]` (steps 6..9 `A`-eqs!) + `ΔE[2..5] == 0`
# DIRECTLY INTO THE EXACT SAME `kissat` BRIDGE SOLVER (extending from 6 steps `10..15` to 10 steps `6..15`!!),
# `E1[2..5] == E2[2..5]` IS AUTOMATICALLY FREE VIA `W[6..9]` (4 FREE MESSAGE WORDS `W[6], W[7], W[8], W[9]`!!)!
# WAIT A SECOND!! CHECK WHICH `W[6..9]` ARE CONSTRAINED BY `W[15..24]`!!
# Remember `W[16] = s1(W[14]) + W[9] + s0(W[1]) + W[0]` (`W[0]` free -> `W[16]` free, `ΔW[16] = Δs1(W[14]) + ΔW[9]`)!
# `W[17] = s1(W[15]) + W[10] + s0(W[2]) + W[1]` (only `ΔW[10]` + `Δs1(W[15])`!)
# `W[18] = s1(W[16]) + W[11] + s0(W[3]) + W[2]` ...
# `W[21] = s1(W[19]) + W[14] + s0(W[6]) + W[5]` -> **`Δs0(W[6])` enters `W[21]`!**
# `W[22] = s1(W[20]) + W[15] + s0(W[7]) + W[6]` -> **`ΔW[6]` & `Δs0(W[7])` enter `W[22]`!**
# `W[23] = s1(W[21]) + W[16] + s0(W[8]) + W[7]` -> **`ΔW[7]` & `Δs0(W[8])` enter `W[23]`!**
# `W[24] = s1(W[22]) + W[17] + s0(W[9]) + W[8]` -> **`ΔW[8]` & `Δs0(W[9])` enter `W[24]`!**
# `W[25] = s1(W[23]) + W[18] + s0(W[10]) + W[9]` -> **`ΔW[9]` enters `W[25]`!**
# SO IN SHIFTED-(-1) `P8` ON 37 STEPS (`W[6..14]` = old `W[7..15]`!), THE EXACT `W[6..15]` DIFFERENCES ARE ALREADY KNOWN
# FROM `P8` (`PMX, PMY` SHIFTED `-1`!!)!!
# CHECK RIGHT NOW IF WE ALREADY HAVE THE ORIGINAL `sha256_r37` 6-STEP SOLVER SCRIPT ON `x86-workhorse`!
import glob as gl
print("Existing r37 scripts:", sorted(gl.glob("/home/devon/overnight_bt/*r37*")))
