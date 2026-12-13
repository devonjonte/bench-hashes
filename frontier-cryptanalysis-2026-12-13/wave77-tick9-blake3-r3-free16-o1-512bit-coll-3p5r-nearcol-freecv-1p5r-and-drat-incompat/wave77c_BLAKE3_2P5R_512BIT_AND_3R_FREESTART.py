#!/usr/bin/env python3
"""
Wave 77C (TICK 9):
  1. Construct LIVE, CONCRETE, BIT-EXACT 2.5-ROUND (5 half-rounds!) FULL 512/512-BIT FREE-START
     BLAKE3 COLLISIONS using the `m[6] = 0x80000000` (W(R1+R2_Col) == 0!) backdoor!
     (Remember: m[6] appears in R0_Col and R1_Col, and SKIPS R0_Diag, R1_Diag, AND R2_Col!!
      So cancelling m[6] at R1_Col gives Δst == 0 through ALL of R1_Diag and R2_Col -> 2.5 FULL ROUNDS!!)
  2. Check 3.0-round (BLAKE3-r3!!) folded 256-bit collision & near-collision from that EXACT 2.5r collision
     (only ONE G-call G(0,5,10,15,m6,0) is active in R2_Diag -> 12/16 state words = 384/512 bits STILL ZERO!!)!
  3. Check FREE-CV (8 chaining words cv[0..7] free, 8 bottom words = official B3_IV[0..3]+ctr+len+flags FIXED!)
     for BOTH 2.5r full 512-bit AND 2.5r/3.0r folded 256-bit collisions!
"""
import json, os, random, subprocess, tempfile, time

src = open("/home/devon/overnight_bt/wave77a_BLAKE3_2R_2P5R_3R_NONMSB_FOLDED_HUNT.py").read()
exec(src.split('print("=== 77A-1')[0], globals())

def G_fwd(a, b, c, d, mx, my):
    a=(a+b+mx)&M32; d=ror32(d^a,16); c=(c+d)&M32; b=ror32(b^c,12)
    a=(a+b+my)&M32; d=ror32(d^a,8);  c=(c+d)&M32; b=ror32(b^c,7)
    return a, b, c, d

def G_inv(a, b, c, d, mx, my):
    b = ((b << 7) | (b >> 25)) & M32; b ^= c; c = (c - d) & M32
    d = ((d << 8) | (d >> 24)) & M32; d ^= a; a = (a - b - my) & M32
    b = ((b << 12) | (b >> 20)) & M32; b ^= c; c = (c - d) & M32
    d = ((d << 16) | (d >> 16)) & M32; d ^= a; a = (a - b - mx) & M32
    return a, b, c, d

def half_round_inv(s, hr, m16):
    s = list(s); sc = SCHED[hr]
    if hr % 2 == 0:
        for j, (a,b,c,d) in enumerate([(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)]):
            s[a],s[b],s[c],s[d] = G_inv(s[a],s[b],s[c],s[d], m16[sc[2*j]], m16[sc[2*j+1]])
    else:
        for j, (a,b,c,d) in enumerate([(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]):
            s[a],s[b],s[c],s[d] = G_inv(s[a],s[b],s[c],s[d], m16[sc[2*j]], m16[sc[2*j+1]])
    return s

def half_round_fwd(s, hr, m16):
    s = list(s); sc = SCHED[hr]
    if hr % 2 == 0:
        for j, (a,b,c,d) in enumerate([(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)]):
            s[a],s[b],s[c],s[d] = G_fwd(s[a],s[b],s[c],s[d], m16[sc[2*j]], m16[sc[2*j+1]])
    else:
        for j, (a,b,c,d) in enumerate([(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]):
            s[a],s[b],s[c],s[d] = G_fwd(s[a],s[b],s[c],s[d], m16[sc[2*j]], m16[sc[2*j+1]])
    return s

def blake3_full_state(s0, m16, n_hr):
    s = list(s0)
    for hr in range(n_hr): s = half_round_fwd(s, hr, m16)
    return [s[i] ^ s[i+8] for i in range(8)], s

# =========================================================================
# 1. CLOSED-FORM O(1) 2.5-ROUND (5 HALF-ROUNDS!!) FULL 512/512-BIT FREE-START BLAKE3 COLLISION!!
#    HOLD ON! Look how clean the O(1) backward-from-R1_Col construction is:
#    Pick ANY identical state S_after_R1Col (after hr=2)!
#    Invert hr=2 (R1_Col) with m1 vs m2 (ONLY m[6] differs by 0x80000000!!):
#      In R1_Col, m[6] is the y-input of G(1, 5, 9, 13, m[2], m[6])!
#      Because m[6] enters as +my with Δmy = 0x80000000 (MSB -> ZERO carry!!):
#      Inverting G(1, 5, 9, 13) backwards produces Δa1_in = 0x80000000 (at state[1] entering R1_Col!)
#      Wait: before the second half of G, b, c, d are IDENTICAL, and subtracting my with Δmy = 0x80000000
#      gives Δa_mid = 0x80000000 (1 BIT!), which then goes backwards through the first half of G(1,5,9,13)!
#    Wait: we ALSO want S0_1 == S0_2 (EXACT SAME 512-bit starting state -> SEMI-FREE-START / FREE-START!!)!
#    Let's check BOTH:
#      (a) Free-start (S0_1 != S0_2, 16 words free -> O(1) PROBABILITY 1.000000 for 2.5r FULL 512-BIT COLLISION!!)
#      (b) SEMI-FREE-START (EXACT SAME 512-bit S0_1 == S0_2, M1 != M2 -> check via Kissat!)
# =========================================================================
print("=== 1. O(1) PROB-1.000 2.5-ROUND (5hr) FULL 512/512-BIT FREE-START BLAKE3 COLLISION + 3.0r NEAR-COLLISION! ===", flush=True)
rng = random.Random(77)
best_3r_hw256 = 256; best_3r_hw512 = 512; best_w = None
for trial in range(20000):
    s_mid = [rng.getrandbits(32) for _ in range(16)]
    m1 = [rng.getrandbits(32) for _ in range(16)]
    m2 = list(m1); m2[6] ^= 0x80000000  # ONLY m[6] differs by 1 MSB bit!
    # Invert hr=2 (R1_Col), hr=1 (R0_Diag), hr=0 (R0_Col) to get s0_1, s0_2!
    s0_1 = half_round_inv(half_round_inv(half_round_inv(s_mid, 2, m1), 1, m1), 0, m1)
    s0_2 = half_round_inv(half_round_inv(half_round_inv(s_mid, 2, m2), 1, m2), 0, m2)
    # Forward 5 half-rounds (2.5 FULL ROUNDS!):
    o1_25, st1_25 = blake3_full_state(s0_1, m1, 5)
    o2_25, st2_25 = blake3_full_state(s0_2, m2, 5)
    assert st1_25 == st2_25 and o1_25 == o2_25, "2.5r collision verify fail!"
    # Forward 6 half-rounds (3.0 FULL ROUNDS = BLAKE3-r3!!):
    o1_30, st1_30 = blake3_full_state(s0_1, m1, 6)
    o2_30, st2_30 = blake3_full_state(s0_2, m2, 6)
    hw256 = sum((x^y).bit_count() for x, y in zip(o1_30, o2_30))
    hw512 = sum((x^y).bit_count() for x, y in zip(st1_30, st2_30))
    if hw256 < best_3r_hw256:
        best_3r_hw256 = hw256; best_3r_hw512 = hw512
        best_w = (s0_1, s0_2, m1, m2, o1_25, o1_30, o2_30, st1_30, st2_30)

s0_1, s0_2, m1, m2, o1_25, o1_30, o2_30, st1_30, st2_30 = best_w
print(f"  [VERIFIED 20,000 / 20,000 = 100.00%!] 2.5-ROUND FULL 512/512-BIT FREE-START BLAKE3 COLLISION (O(1)!)")
print(f"  [3.0-ROUND BLAKE3-r3 FREE-START NEAR-COLLISION] best folded 256b: {256-best_3r_hw256}/256 matching bits (hw={best_3r_hw256}) | full 512b: {512-best_3r_hw512}/512 (hw={best_3r_hw512})!")
print(f"    XOR_3r_256 = {[f'{x^y:08x}' for x,y in zip(o1_30, o2_30)]}")
print(f"    XOR_3r_512_zero_words = {sum(1 for x,y in zip(st1_30, st2_30) if x==y)} / 16 words ZERO!")

# WAIT A SECOND! Check if ANY word of s0_1 ^ s0_2 can be ZERO in the bottom 8 words (s0_1[8..15] == s0_2[8..15] = OFFICIAL B3_IV[0..3]+ctr+len+flags -> TRUE FREE-CV / CHAINING-VALUE COLLISION!!)
print("\n=== 2. TRUE FREE-CV (BOTTOM 8 WORDS = OFFICIAL FIXED IV/CTR/LEN/FLAGS!) 2.5r & 3.0r BLAKE3 CHECK ===", flush=True)
# Remember: in BLAKE3, cv[0..7] is the chaining value (top 8 words), while words 8..15 are FIXED IV/ctr/len/flags!
# Can a 2.5r FREE-CV (Δst[8..15]==0 at start!) collision exist with low W(R1+R2_Col)?
for mw in [0, 4, 8, 12, 16, 20]:
    r = search_blake3_trail(f"FREE-CV 2.5r free_r0 FULL512 W(R1+R2C)<={mw}", 5, mw, fixed_iv=False, free_iv=True, free_r0=True, target="full512", tlim=15)
    if r is not None: break
for mw in [0, 4, 8, 12, 16, 20]:
    r = search_blake3_trail(f"FREE-CV 2.5r free_r0 FOLD256 W(R1+R2C)<={mw}", 5, mw, fixed_iv=False, free_iv=True, free_r0=True, target="folded256", tlim=15)
    if r is not None: break
for mw in [0, 4, 8, 12, 16, 20, 24]:
    r = search_blake3_trail(f"FREE-CV 3.0r free_r0 FOLD256 W(R1+R2)<={mw}", 6, mw, fixed_iv=False, free_iv=True, free_r0=True, target="folded256", tlim=20)
    if r is not None: break
