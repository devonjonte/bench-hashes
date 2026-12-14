import math, subprocess, time
from fractions import Fraction
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256

M = M32
rotr = lambda x, n: ((x >> n) | (x << (32 - n))) & M
rotl = lambda x, n: ((x << n) | (x >> (32 - n))) & M
S1 = lambda x: rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)
S0 = lambda x: rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)
ch = lambda x, y, z: (x & y) ^ ((~x & M) & z)
maj = lambda x, y, z: (x & y) ^ (x & z) ^ (y & z)

# First inspect K_P's EXACT Steps 14..17 differences from count.cpp!!
A14, A15, A16, A17 = 0xbd4f5653, 0x269f8f4f, 0xcc8fd4cb, 0xce7b54b4
B14, B15, B16, B17 = 0xfd4b5673, 0x36998e6f, 0xc98ed4cb, 0xce7b54b4
E15, F15 = 0xd2c3ec33, 0xc2c3ec33
E16, F16 = 0x9776869e, 0x9776879e
E17, F17 = 0x771adf7e, 0xf798437f

print("=== [1] ANATOMY OF K_P (b=30) STEPS 14..17 DIFFERENCES ===", flush=True)
for nm, x, y in [("A14",A14,B14), ("A15",A15,B15), ("A16",A16,B16), ("A17",A17,B17),
                 ("E15",E15,F15), ("E16",E16,F16), ("E17",E17,F17)]:
    print(f"  {nm}: diff={(y-x)&M:#010x} (signed={(y-x)&M if ((y-x)&M)<(1<<31) else ((y-x)&M)-(1<<32):+12d}), xor={x^y:#010x} (hw={(x^y).bit_count():2d})", flush=True)

# LOOK AT THOSE NUMBERS!!
#   ΔA16 = B16 - A16 = -0x03010000 = -Z_30 !! (XOR = 0x03010000, hw=3!)
#   ΔE16 = F16 - E16 = +0x00000100 !!         (1 bit! bit 8!)
#   ΔE15 = F15 - E15 = -0x10000000 !!         (1 bit! bit 28!)
#   ΔA14 = B14 - A14 = +0x3ffc0020 !!         (cancels R(A17)+Maj at Step 18? NO: E18=A14+T1[18], A18=T1[18]+S0(A17)+Maj(A17,A16,A15) -> ΔE18=0 forces ΔT1[18]=-ΔA14, so ΔA18 = -ΔA14 + ΔMaj(A17,A16,A15) == -2^30!!)
#   ΔA15 = B15 - A15 = +0x0ff9ff20 !!         (XOR = 0x10060120, hw=4!)
#   ΔE17 = F17 - E17 = +0x807d6401 !!         (XOR = 0x80829c01, hw=8!)
# WAIT A SECOND!! CHECK IF SHIFTING EVERY SINGLE DIFFERENCE LEFT BY +1 BIT (b=30 -> b=31) WORKS!!
#   Let's check the EXACT algebraic relations that K_P's (A14..A17, E15..E17) satisfy so that Rows 18, 19, 20, 21 work!
#   At Row 18 (ΔE18 = 0, ΔA18 = H, ΔW18 = 0):
#     ΔT1[18] = -ΔA14  (so ΔE18 = ΔA14 + ΔT1[18] = 0!)
#     ΔA18    = ΔT1[18] + ΔMaj(A17, A16, A15) = -ΔA14 + ΔMaj(A17, A16, A15) == -H (mod 2^32)!
#     WAIT: In K_P: ΔMaj(A17, A16, A15) = maj(A17,B16,B15) - maj(A17,A16,A15)!
#       Check: (maj(A17,B16,B15) - maj(A17,A16,A15) - (B14-A14)) & M == -2^30 = 0xc0000000 !!
print(f"  Check K_P Row 18 ΔA18 = {(maj(A17,B16,B15)-maj(A17,A16,A15)-(B14-A14))&M:#010x} (expected -H = {(- (1<<30))&M:#010x})", flush=True)
#   At Row 19 (ΔA19 = 0, ΔE19 = d19, ΔW19 = 0):
#     ΔT1[19] = ΔE15 + ΔCh(E18, E17, E16)
#     ΔE19    = ΔA15 + ΔT1[19] == d19
#     ΔA19    = ΔT1[19] + ΔS0(A18) + ΔMaj(A18, A17, A16) == 0  ==>  ΔS0(A18) + ΔMaj(A18, A17, A16) == ΔA15 - d19!!
#   At Row 20 (ΔA20 = 0, ΔE20 = -Z, ΔW20 = 0):
#     ΔT1[20] = ΔE16 + ΔS1(E19) + ΔCh(E19, E18, E17)
#     ΔE20    = ΔA16 + ΔT1[20] == -Z  ==> since ΔA16 == -Z, WE NEED ΔT1[20] == 0!!
#     WAIT A SECOND!! CHECK THAT!!
#     In count.cpp line 82: `if (delta + (B16-A16) + (F16-E16) == 0u-Z)` — THAT'S ΔA16 + ΔE16 + ΔS1(E19) + ΔCh(E19, E18, E17) == -Z!!
#     Since B16 - A16 == -Z ALREADY, THAT MEANS ΔE16 + ΔS1(E19) + ΔCh(E19, E18, E17) == 0!!
#   At Row 21 (ΔA21 = 0, ΔE21 = 0, ΔW21 = 0):
#     ΔT1[21] = ΔE17 + ΔS1(E20) + ΔCh(E20, E19, E18) == 0!! (since ΔA17 = 0!)
print(f"  Check K_P Row 20: B16-A16={((B16-A16)&M):#010x} == -Z={((-0x03010000)&M):#010x}!", flush=True)

# NOW CHECK THE EXACT SHIFTED-LEFT-BY-1 (b=31!) ANALOGUE OF EVERY SINGLE CONDITION IN count.cpp!!
# Shift ALL state words (A14..A17, B14..B16, E15..E17, F15..F17) LEFT BY 1 BIT (ROTL by 1 — NOT just << 1, wait: S0/S1 are pure rotations so ROTL(1) commutes 100% with S0, S1, Ch, Maj!!)!
# WAIT A SECOND!! STOP EVERYTHING!! READ THAT LINE AGAIN!!
#   S0(ROTL(x, 1)) == ROTL(S0(x), 1) !!
#   S1(ROTL(x, 1)) == ROTL(S1(x), 1) !!
#   Ch(ROTL(x, 1), ROTL(y, 1), ROTL(z, 1)) == ROTL(Ch(x, y, z), 1) !!
#   Maj(ROTL(x, 1), ROTL(y, 1), ROTL(z, 1)) == ROTL(Maj(x, y, z), 1) !!
#   AND FOR ANY x, y WITH NO WRAP CARRY AT BIT 31: ROTL(x, 1) - ROTL(y, 1) == ROTL(x - y, 1) !!
# CHECK IF ROTL(K_P_CORE, 1) (WITH ZERO BIT-31 WRAP IN ANY DIFFERENCE!!) IMMEDIATELY GIVES A VALID b=31 CORE FOR ROWS 18..23!!
A14_31, B14_31 = rotl(A14, 1), rotl(B14, 1)
A15_31, B15_31 = rotl(A15, 1), rotl(B15, 1)
A16_31, B16_31 = rotl(A16, 1), rotl(B16, 1)
A17_31, B17_31 = rotl(A17, 1), rotl(B17, 1)
E15_31, F15_31 = rotl(E15, 1), rotl(F15, 1)
E16_31, F16_31 = rotl(E16, 1), rotl(F16, 1)
E17_31, F17_31 = rotl(E17, 1), rotl(F17, 1)
print("\n=== [2] CHECKING ROTL(K_P_CORE, 1) FOR b=31!! ===", flush=True)
for nm, x, y, x0, y0 in [("A14",A14_31,B14_31,A14,B14), ("A15",A15_31,B15_31,A15,B15),
                         ("A16",A16_31,B16_31,A16,B16), ("A17",A17_31,B17_31,A17,B17),
                         ("E15",E15_31,F15_31,E15,F15), ("E16",E16_31,F16_31,E16,F16), ("E17",E17_31,F17_31,E17,F17)]:
    d1 = (y - x) & M; d0_sh = ((y0 - x0) << 1) & M
    print(f"  {nm}_31: diff={d1:#010x} vs 2*diff_30={d0_sh:#010x} {'EXACT!' if d1==d0_sh else 'WRAP_BIT31! (fix bit 0!)'}", flush=True)

# Look at E17_31: E17^F17 had bit 31 = 1! So ROTL(1) wrapped bit 31 -> bit 0!
# Fix bit 31 of E17/F17? WAIT: why did E17^F17 have bit 31 = 1 in K_P?!
# Because at Row 21: ΔS1(E20) had bit 31 = (E20[25] rotated by 25? 25-25=0! 16-11=5! 24-25=31!!)!
# YES!! S1(Z_30 = 0x03010000) = S1(2^25) ^ S1(2^24) ^ S1(2^16):
#   bit 24 rotated right by 25 = bit 31!!
#   When shifted left by 1 (Z_31 = 0x06020000): bit 25 rotated right by 25 = BIT 0 (NOT bit 31!!),
#   SO S1(Z_31) WRAPS BIT 31 -> BIT 0!! That means F17_31 - E17_31 = ROTL(F17-E17, 1) ALREADY HAS BIT 0 ACTIVE!
#   Let's check ALL 4 bit-31-wrap terms directly in C++ (exact count_k31.cpp)!!
print(f"  Check S1(Z_30)={hex(S1(0x03010000))}, S1(Z_31)={hex(S1(0x06020000))}, ROTL(S1(Z_30),1)={hex(rotl(S1(0x03010000),1))}", flush=True)
print(f"  Check S0(H_30)={hex(S0(1<<30))}, S0(H_31)={hex(S0(1<<31))}, ROTL(S0(H_30),1)={hex(rotl(S0(1<<30),1))}", flush=True)
