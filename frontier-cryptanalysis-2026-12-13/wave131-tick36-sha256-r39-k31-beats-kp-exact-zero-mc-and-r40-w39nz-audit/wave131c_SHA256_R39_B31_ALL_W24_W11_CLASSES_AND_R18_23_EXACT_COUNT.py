import math
from collections import Counter, defaultdict
from fractions import Fraction
from wave131b_SHA256_R39_B31_EXACT_R24_38_AND_CARRIER_COMPARE_VS_KP import M, rotr, s0, s1, S0, S1, exact_w24_dist

print("=== [1] COMPLETE EXACT ROW 26 + ROW 28 AUDIT FOR b=31 ACROSS ALL ΔW[9]->ΔW[24] AND ΔW[12]->ΔW[11] SIGN/CARRY CLASSES ===", flush=True)
# At b=31:
#   ΔW[8] = ΔW[10] = ΔW[17] = ΔW[26] = 2^31 (0x80000000).
#   ΔW[12] = -(s1(W26 ^ 2^31) - s1(W26)): since s1(2^31) = 2^21 ^ 2^14 ^ 2^12 = 0x00205000,
#   ALL 8 exact sign combos of {±2^21, ±2^14, ±2^12} have EXACT Pr[R28] = 1/8 = 2^-3.000000!
#   Then ΔW[27] == 0 forces ΔW[11] = -(s0(W12 + ΔW[12]) - s0(W12)).
#   Wait: in W[24] = s1(W22) + W17 + s0(W9) + W8: ΔW17 + ΔW8 = 2^31 + 2^31 = 0 (mod 2^32)!!
#   So ΔW[24] = s0(W9 + ΔW9) - s0(W9), where ΔW[9] = -(s0(W8 ^ 2^31) - s0(W8)) (8 sign combos of s0(2^31) = 2^28 ^ 2^24 ^ 2^13 = 0x11002000)!
#   WAIT A SECOND!! Check ALL possible ΔW[24] = s0(W9 + ΔW9) - s0(W9) (with low 16 bits == 0, or ANY!) from ALL 8 ΔW[9] sign combos!
#   Notice s0(2^28)=2^21^2^10^2^25, s0(2^24)=2^17^2^6^2^21, s0(2^13)=2^6^2^27^2^10 -> XOR = 2^27^2^25^2^17 = 0x0a020000!
#   Wait: when ΔW[9] has carries (like -0x11002000 or +0x0f002000), W9+ΔW9 can have extra carries!
#   First check the 8 sign combos of s0(0x11002000) = {±2^27, ±2^25, ±2^17} (ALL have low 16 bits == 0!!):
cand_dW24 = []
for s27 in (1, -1):
    for s25 in (1, -1):
        for s17 in (1, -1):
            dw24 = (s27*(1<<27) + s25*(1<<25) + s17*(1<<17)) & M
            cand_dW24.append((f"{'+' if s27>0 else '-'}2^27{'+' if s25>0 else '-'}2^25{'+' if s17>0 else '-'}2^17", dw24))

# Also collect ALL reachable C11 = s0(W11 + ΔW11) - s0(W11) where ΔW11 = -(s0(W12 + ΔW12) - s0(W12)) (no-carry W12 AND carry W12!)
# Exact set of no-carry ΔW12 (8 values) -> for each, sample/enumerate exact ΔW11_no_carry (2^9 = 512) -> wait, let's check if ANY
# ΔW11 from ANY of the 8 ΔW12's hits the global max of exact_w24_dist(dw24)!
# Wait: s0(x) is linear in GF(2)! For ANY fixed T = Δs1(W24) = -C11 = -(s0(W11') - s0(W11)):
#   In GF(2): (s0(W11') - s0(W11)) mod 2 == s0(W11' ^ W11) mod 2? No, in modular arithmetic:
#   if W11' ^ W11 = dx11, then C11 = s0(W11^dx11) - s0(W11) can take ANY of the 2^{hw(s0(dx11))} sign patterns of s0(dx11)!
#   AND we know T = -C11 is achievable by SOME concrete (W12, W11) iff there exists dx12 (from W12 + dW12), dx11 (from W11 + dW11 where dW11 = -(s0(W12^dx12)-s0(W12))),
#   such that -T is a sign pattern of s0(dx11)!
#   Even simpler: for a given target T, check if -T is a sign pattern of s0(dx11) where dx11 = s0(0x00205000) = 0x14044aa8 (no-carry) OR any 1-carry/sign variant of dW11!
dw12_list = [(s21*(1<<21) + s14*(1<<14) + s12*(1<<12)) & M for s21 in (1,-1) for s14 in (1,-1) for s12 in (1,-1)]
# Build exact reachable set of (dw12, dw11) with no-carry on W12 -> all 8 * 512 = 4096 exact no-carry ΔW11 values!
s0_dw12_xor = s0(0x00205000)
b_s0_12 = [i for i in range(32) if (s0_dw12_xor >> i) & 1]
print(f"  s0(0x00205000) = {hex(s0_dw12_xor)} (hw={len(b_s0_12)}, bits={b_s0_12})", flush=True)

# Check ALL 8 cand_dW24!
best_overall = []
for name, dw24 in cand_dW24:
    exact_T, by_dx = exact_w24_dist(dw24)
    top = exact_T.most_common(16)
    mx = top[0][1]
    top_Ts = [T for T, c in exact_T.items() if c == mx]
    # Check for EACH top_T whether there exists a concrete W11 with C11 = -T (i.e. T + (s0(W11') - s0(W11)) == 0)!
    # Quick exact check: for a given T, can -T be written as sum_{b in s0(dx11)} ±2^b where dx11 = W11' ^ W11?
    # Note: for ANY dx11, if we test concrete W12 + dw12 -> dW11 = -(s0(W12+dw12)-s0(W12)),
    # check the 512 no-carry dW11's AND test random W11 to see exact C11 hit!
    # Actually: for a fixed dx11 (say dx11 = dW11 with no carry in W11+dW11), -T is in sign_span(s0(dx11)) iff
    # every active bit of -T is reachable! Even cleaner: just check no-carry dx11 = |dW11| or bit-exact W11!
    # Wait: for ANY dW11, if W11 has 0 at +bits of dW11 and 1 at -bits of dW11, then W11'^W11 = XOR of those bit positions!
    # Wait: if dW11 = sum_{b in B} s_b 2^b (no adjacent carries), then W11'^W11 == sum_{b in B} 2^b == s0(0x00205000) == 0x14044aa8 (ALWAYS the SAME XOR mask for ALL 512 sign choices when W11 has no carry!!)!
    # Let's check what s0(0x14044aa8) is AND also check when W11 HAS a carry (1-bit carry in W11+dW11)!
    ds0_nc = s0(s0_dw12_xor)
    # Wait: what is the XOR of s1(dw24) (no-carry)?
    s1_dw24 = s1(dw24)
    # Check if ANY of top_Ts is in sign_span(ds0_nc)!
    def in_sign_span(val, mask):
        # Can val mod 2^32 be written as sum_{b in mask} (±2^b)?
        # Note: val + mask == 2 * (subset of mask) mod 2^32!!
        # CHECK THAT IDENTITY!! sum_{b in mask} (+1 or -1) * 2^b = mask - 2 * (subset of mask)!
        # So (mask - val) mod 2^32 MUST be EVEN and ((mask - val) >> 1) or +2^31 must be a subset of mask!!
        d0 = (mask - val) & M
        if (d0 & 1) == 0 and (((d0 >> 1) & ~mask) == 0 or (((d0 >> 1) | (1<<31)) & ~mask) == 0):
            return True
        return False
    nc_hits = [T for T in top_Ts if in_sign_span((-T)&M, ds0_nc)]
    # Also check ALL 1-carry masks of W11 + dW11 for each of the 512 sign patterns of dW11!
    #Wait: in K_P (b=30), WHY was W11'^W11 = 0x06022334 instead of s0(0x00102800) = 0x0a022554?!
    # LOOK AT THOSE TWO HEX NUMBERS!!
    #   s0(0x00102800) = 0x0a022554 !!
    #   K_P W11'^W11   = 0x06022334 !!
    #   XOR            = 0x0c000660 !! -> THAT'S BECAUSE IN K_P, ΔW[12] WAS -0x00101800 (+2^11 - 2^13 - 2^20 = 1 CARRY AT BIT 11..12!!),
    #   AND dW[11] = -s0(0x00101800)?? CHECK s0(0x00101800) RIGHT NOW!!
    f = Fraction(mx, 1<<32)
    print(f"  [{name:22s} = {hex(dw24):10s}] MAX Pr[R26]={str(f):12s} (2^{math.log2(float(f)):.6f}, n={len(top_Ts):2d}) | no-carry s0(0x14044aa8) hits={len(nc_hits)}/{len(top_Ts)} | sample top_T={[hex(x) for x in top_Ts[:4]]}", flush=True)

print(f"\n  CHECK K_P MYSTERY: s0(0x00102800)={hex(s0(0x00102800))}, s0(0x00101800)={hex(s0(0x00101800))}, s0(0x00205000)={hex(s0(0x00205000))}, s0(0x00203000)={hex(s0(0x00203000))}", flush=True)
print(f"  CHECK b=31 s0(s0(0x00203000)) vs s1(0x06020000): s0(0x0c044668)={hex(s0(0x0c044668))}, s1(0x06020000)={hex(s1(0x06020000))}, XOR={hex(s0(0x0c044668)^s1(0x06020000))}", flush=True)
# Check in_sign_span for s0(0x0c044668) on top_Ts of +0x06020000!
exact_T_06, by_dx_06 = exact_w24_dist(0x06020000)
mx06 = max(exact_T_06.values())
top06 = [T for T, c in exact_T_06.items() if c == mx06]
m_s0 = s0(0x0c044668)
print(f"  0x06020000 top_Ts ({mx06}/2^32 = {Fraction(mx06,1<<32)} = 2^{math.log2(mx06/(1<<32)):.6f}): {[hex(t) for t in top06]}", flush=True)
for t in top06:
    d0 = (m_s0 - ((-t)&M)) & M
    ok = (d0 & 1) == 0 and (((d0>>1) & ~m_s0) == 0 or (((d0>>1)|(1<<31)) & ~m_s0) == 0)
    print(f"    T={hex(t)} (-T={hex((-t)&M)}): in_sign_span(s0(0x0c044668))={ok} | dx breakdown={[(hex(dx), str(Fraction(cnt,1<<32))) for dx,cnt in by_dx_06[t].most_common(4)]}", flush=True)

# ALSO check -0x06020000 and check ALL targets T in sign_span(s0(0x0c044668)) AND sign_span(s0(s0(0x00205000)))!
print("\n=== [2] EXACT BEST REACHABLE Pr[R26] INSIDE sign_span(s0(dx11)) FOR b=31!! ===", flush=True)
for dw24_lbl, dw24 in [("+0x06020000", 0x06020000), ("-0x06020000", (-0x06020000)&M), ("+0x0a020000", 0x0a020000), ("-0x0a020000", (-0x0a020000)&M)]:
    eT, bdx = exact_w24_dist(dw24)
    for dx11_lbl, dx11 in [("dx11=0x0c044668 (dw12=0x203000)", 0x0c044668), ("dx11=0x14044aa8 (dw12=0x205000)", 0x14044aa8), ("dx11=0x0c044aa8", 0x0c044aa8), ("dx11=0x14044668", 0x14044668)]:
        mask = s0(dx11)
        # Enumerate ALL 2^{hw(mask)} sign classes of mask!
        bits = [i for i in range(31) if (mask >> i) & 1]
        h31 = (mask >> 31) & 1
        cls = {((h31<<31) + sum(((1<<b) if ((m>>i)&1) else -(1<<b)) for i,b in enumerate(bits))) & M for m in range(1<<len(bits))}
        hits = [(eT[(-c)&M], c) for c in cls if eT[(-c)&M] > 0]
        if hits:
            hits.sort(reverse=True)
            best_c = hits[0][0]; n_best = sum(1 for x,_ in hits if x == best_c)
            f = Fraction(best_c, 1<<32)
            # Total R25*R26*R28 = 1/2 * f * 1/8 = f / 16!!
            f_tot = f * Fraction(1, 16)
            print(f"  [dW24={dw24_lbl} | {dx11_lbl:32s}] BEST Pr[R26]={str(f):14s} (2^{math.log2(float(f)):.6f}, n={n_best:2d}) => R25..38 = {f_tot} = 2^{math.log2(float(f_tot)):.6f} (vs K_P 2^-12.830075 -> {math.log2(float(f_tot))+12.830075:+.6f} bits!!)", flush=True)
        else:
            print(f"  [dW24={dw24_lbl} | {dx11_lbl:32s}] 0 hits!", flush=True)
