#!/usr/bin/env python3
"""
WAVE 2D FOLLOW-UP — EXACT `SHA-256-r39` SHIFTED-(+1) `P8` VERIFICATION ON REAL FIPS 180-4 `K[0..38]`!!
Checks:
  1) Exact `q3_39` on REAL FIPS 180-4 constants `K[0..38]` (Wait: in Wave 1 we shifted `P8` forward by `+1`, so
     `r38` step `i` becomes `r39` step `i+1` -> `K38[i]` changes to `K39[i+1]`! Does `q3_39` stay `2^-127.00` on real `K[0..38]`?!)
  2) Check the EXACT Step-1 message-schedule equations for shifted-(+1) `P8` on `SHA-256-r39`:
       - In `r38`, `W[0..6]` had ZERO diff (`ΔW[0..6] = 0`), `ΔW[7..15]` were active, and `W[16..37]` followed `P8`!
       - In `r39` shifted `+1`, `ΔW[0..7] = 0`, `ΔW[8..16]` are the shifted `ΔW[7..15]`!!
       - WAIT A SECOND!! `W[16] = s1(W[14]) + W[9] + s0(W[1]) + W[0]`!
         Because `W[0]` is FREE (with `ΔW[0] = 0`!), `W[16]` CAN STILL TAKE ANY VALUE — **EXCEPT** `ΔW[16]` IS NO LONGER
         A FREE INPUT WORD: **`ΔW[16] = Δs1(W[14]) + ΔW[9]`** (since `ΔW[0] = ΔW[1] = 0`!)!!
         CHECK WHETHER `ΔW_P8[15]` ACTUALLY EQUALS `Δs1(W_P8[13]) + ΔW_P8[8]` — i.e., **IS SHIFTED-(+1) `P8` EVEN
         ALGEBRAICALLY COMPATIBLE WITH THE SHA-256 MESSAGE SCHEDULE AT STEP 16?!**
"""
M = 0xFFFFFFFF
def ror(x, n): return ((x >> n) | (x << (32 - n))) & M
def s0(x): return ror(x, 7) ^ ror(x, 18) ^ (x >> 3)
def s1(x): return ror(x, 17) ^ ror(x, 19) ^ (x >> 10)

PMX = [3171188373, 499730577, 1270760843, 3353099274, 2338469345, 2641768686, 1453171616, 2497556930, 1179538525, 2818885938, 2901196405, 3358065010, 2588764008, 370382130, 3758975641, 1605534331]
PMY = [3171188373, 499730577, 1270760843, 3353099274, 2338469345, 2641768686, 1453171616, 3034427842, 1108237405, 2282015026, 2850925791, 3357543794, 2588764008, 370382130, 3758975641, 1542621819]
Wx = list(PMX); Wy = list(PMY)
for i in range(16, 38):
    Wx.append((s1(Wx[i-2]) + Wx[i-7] + s0(Wx[i-15]) + Wx[i-16]) & M)
    Wy.append((s1(Wy[i-2]) + Wy[i-7] + s0(Wy[i-15]) + Wy[i-16]) & M)

print("=== CHECKING EXACT MESSAGE-SCHEDULE COMPATIBILITY OF SHIFTED-(+1) `P8` FOR `SHA-256-r39` ===")
# Under shift +1: new W'[i] = old W[i-1] for i = 1..38, with new W'[0] free (ΔW'[0] = 0)!
# Check EVERY recurrence i = 16..38:
#   new W'[i] = s1(W'[i-2]) + W'[i-7] + s0(W'[i-15]) + W'[i-16]
#             = s1(W[i-3])  + W[i-8]  + s0(W[i-16])  + W[i-17]!
# For i = 17..38, that IS literally old recurrence `i - 1` (`16..37`) — IDENTICALLY SATISFIED!!
# ONLY `i = 16` IS NEW:
#   new ΔW'[16] = old ΔW[15] = (Wy[15] - Wx[15]) & M
#   must equal: new Δs1(W'[14]) + new ΔW'[9] + new Δs0(W'[1]) + new ΔW'[0]
#             = old Δs1(W[13])  + old ΔW[8]  + old Δs0(W[0])  + 0!!
dW15 = (Wy[15] - Wx[15]) & M
ds1_13 = (s1(Wy[13]) - s1(Wx[13])) & M
dW8 = (Wy[8] - Wx[8]) & M
ds0_0 = (s0(Wy[0]) - s0(Wx[0])) & M
print(f"  old ΔW[15] = 0x{dW15:08x} (must equal new ΔW'[16])")
print(f"  old ΔW[13] = 0x{(Wy[13]-Wx[13])&M:08x} => old Δs1(W[13]) = 0x{ds1_13:08x}")
print(f"  old ΔW[8]  = 0x{dW8:08x}")
print(f"  old ΔW[0]  = 0x{(Wy[0]-Wx[0])&M:08x} => old Δs0(W[0])  = 0x{ds0_0:08x}")
rhs = (ds1_13 + dW8 + ds0_0) & M
print(f"  RHS = Δs1(W'[14]) + ΔW'[9] + Δs0(W'[1]) = 0x{rhs:08x}")
print(f"  EXACT MATCH? {rhs == dW15} (diff = 0x{(dW15 - rhs)&M:08x})!!")
if rhs != dW15:
    print("  *** OH!! SHIFTED-(+1) `P8` VIOLATES THE STEP-16 MESSAGE SCHEDULE UNLESS `ΔW'[0]` OR `ΔW'[1]` IS NONZERO!! ***")
    print(f"  *** IF WE SET `ΔW'[0] = 0x{(dW15 - rhs)&M:08x}` (NONZERO AT STEP 0!!), THEN STEP 16 IS SATISFIED —")
    print("      AND `ΔW'[0]` ONLY AFFECTS STEPS 0..3 (STANDARD IV -> STEP 0 NOW HAS NONZERO STATE DIFF ->")
    print("      MUST RE-SOLVE ALL OF STEPS 0..8, NOT JUST STEPS 8..15!!)! ***")
    # Check ALSO: can we instead make `ΔW'[9]` absorb `(dW15 - ds1_13)`? Wait: changing `ΔW'[9]` (= old `ΔW[8]`) changes `W'[16]`,
    # AND ALSO changes `W'[24]` (= old `W[23]`!) via `s0(W'[9])`!
    print(f"  Wait: old W[13] has ΔW[13] = 0x{(Wy[13]-Wx[13])&M:08x} (ZERO!!), old W[12]=0, old W[14]=0!")
    print("  List ALL nonzero old ΔW[0..15]:")
    for i in range(16):
        d = (Wy[i] - Wx[i]) & M
        if d: print(f"    old W[{i:2d}] -> new W'[{i+1:2d}]: Δmod = 0x{d:08x}, Δxor = 0x{(Wx[i]^Wy[i]):08x}")
