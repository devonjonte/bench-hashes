import math
from fractions import Fraction
from collections import Counter

M = (1 << 32) - 1
rotr = lambda x, n: ((x >> n) | (x << (32 - n))) & M
rotl = lambda x, n: ((x << n) | (x >> (32 - n))) & M
S1 = lambda x: rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)
S0 = lambda x: rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)
ch = lambda x, y, z: (x & y) ^ ((~x & M) & z)

def exact_rows_21_23_25(label, H, Y, Z, d19_sign_flip=False):
    """Exact rational enumeration of Rows 21, 22, 23, 25 (independent of Steps 14..17!) for K_P (b=30) vs K_31 (b=31)."""
    # At Row 22: ΔT1[22] = ΔE[18](=0) + ΔS1(E[21])(=0) + ΔCh(E[21], E[20], E[19]) + ΔW[22](=0) == 0!
    #   WAIT: E[21] has ΔE[21]=0, E[20] has XOR Z (mod -Z), E[19] has XOR Y (mod d19)!
    #   For ΔCh(E21, E20, E19) == 0 (since Y & Z == 0!):
    #     At bit b in Z: Ch(e21, e20', e19) - Ch(e21, e20, e19) = 0 iff e21[b] == 0! (3 bits -> 1/8!)
    #     At bit b in Y: Ch(e21, e20, e19') - Ch(e21, e20, e19) = 0 iff e21[b] == 1! (2 bits -> 1/4!)
    #     WAIT: That's 5 bits (Pr = 1/32 = 2^-5.000000) — THAT'S ROW 21 IN count.cpp? Let's check exact Ch(e21, e20, e19)!
    #   AND at Row 23: ΔT1[23] = ΔE[19] + ΔS1(E[22]) + ΔCh(E[22], E[21], E[20]) == 0!
    #     Here E[22]' = E[22] ^ H (for b=31: +H == -H ALWAYS! For b=30: MUST have E[22][30]=1 so ΔE[22]=-2^30 -> 1/2!).
    #     S1(E[22]^H) - S1(E[22]) has 3 active bits: bits of S1(H)!
    #       Notice one bit of S1(H) (bit 24 for b=30, bit 25 for b=31) lies INSIDE Z!
    #       Let z_hit = S1(H) & Z (single bit!), and y_bits = S1(H) & ~Z (2 bits = Y!).
    #       In Ch(E[22]^H, E[21], E[20]^Z) - Ch(E[22], E[21], E[20]):
    #         - At bit h = log2(H): E[22][h] flips; ΔCh[h] == 0 iff E[21][h] == E[20][h] (1 bit -> 1/2)!
    #         - At bit b in Z (3 bits): E[22][b] does NOT flip! So ΔCh[b] = (1 - E[22][b]) * ΔE20[b].
    #           * For the 2 bits of Z NOT equal to z_hit: need E[22][b] == 1 (absorbs ΔE20[b] -> 1/4)!
    #           * For b == z_hit: need E[22][z_hit] == 0 so ΔCh[z_hit] = ΔE20[z_hit] = -2^{z_hit} cancels +2^{z_hit} of ΔS1(E[22])!
    #     WAIT A SECOND!! CHECK ALL 2^k BIT VALUES OF (E21, E22) FOR ROWS 22 & 23 EXACTLY!
    assert (Y & Z) == 0 and (H & (Y | Z)) == 0
    sh = S1(H)
    z_hit = sh & Z
    assert (sh ^ z_hit) == Y, f"S1(H)={hex(sh)}, Z={hex(Z)}, Y={hex(Y)}"
    # Exact check of Row 22 (over E21 bits in Y|Z) and Row 23 (over E22 bits in H|Z|reads(H), E21 bit H, E20 bit H):
    # Wait: E22[h] for b=30 must make ΔE22 == -H (so E22[30]=1 if ΔE22=-2^30, OR E22[30]=0 if ΔE22=+2^30 -> wait: ΔE22 = ΔA18!
    #   In K_P (b=30): ΔA18 = -2^30 (fixed by A18[30]=1), so ΔE22 = ΔA18 + ΔT1[22] = -2^30 -> FORCES E22[30] = 1 (1/2)!!
    #   WAIT A SECOND!! WHAT ABOUT b=31?!
    #   At b=31: ΔA18 = 2^31 == -2^31 (BOTH A18[31]=0 AND A18[31]=1!!), AND ΔE22 = 2^31 == -2^31 (BOTH E22[31]=0 AND E22[31]=1!!)!!
    #   HOLD EVERYTHING!! CHECK THAT!!
    #   At Row 22: E22 = A18 + T1[22], E22' = A18' + T1'[22]. If T1'[22] == T1[22] and A18' = A18 ^ 2^31,
    #   then E22' = (A18 ^ 2^31) + T1[22] = (A18 + T1[22]) ^ 2^31 = E22 ^ 2^31 WITH PROBABILITY 1.000000 (ZERO CARRY AT BIT 31!)!
    #   Wait: at b=30, E22' = (A18 - 2^30) + T1[22] = E22 - 2^30; for E22'^E22 == 2^30 (no carry into bit 31!), YOU HAD TO PAY 1/2 (E22[30]=1)!!
    #   AT b=31, THERE IS NO BIT 32 TO CARRY INTO — SO E22[31] COSTS ZERO BITS (PROBABILITY 1 INSTEAD OF 1/2)!!
    #   AND AT ROW 18: A18' = A18 ^ 2^31 ALSO HAS NO BIT 32 TO CARRY INTO — SO A18[31] COSTS ZERO BITS (PROBABILITY 1 INSTEAD OF 1/2)!!

    # Let's verify Row 22 + Row 23 + Row 24 + Row 25 EXACTLY by enumerating ALL relevant bits!
    # Relevant bits of E22 for Row 23: bits read by S1(E22^H)-S1(E22), which are {rotl(S1(H),6), rotl(S1(H),11), rotl(S1(H),25)}, PLUS Z, PLUS H!
    rH = rotl(sh, 6) | rotl(sh, 11) | rotl(sh, 25)
    # Wait: S1(x ^ H) ^ S1(x) == S1(H) ALWAYS (linear!), and the SIGN of each bit b in S1(H) is:
    #   +2^b if S1(x)[b] == 0, -2^b if S1(x)[b] == 1!
    #   So S1(E22^H) - S1(E22) depends ONLY on the 3 bits S1(E22) & S1(H)!
    #   Wait: in Row 23, E22' = E22 ^ H (always true at b=31; true iff E22[30]==1 at b=30!).
    #   Let's check ALL 2^{popcount(rH | Z | H)} values of E22 (and E21 bit H, E20 bit H) for fixed ΔE19 = d19, ΔE20 = -Z!
    e22_mask = rH | Z | H
    e22_bits = [b for b in range(32) if (e22_mask >> b) & 1]
    # Also check ALL 4 sign choices of d19 = ±2^{y_hi} ± 2^{y_lo}!
    y_pos = [b for b in range(32) if (Y >> b) & 1]
    print(f"\n=== {label}: H={hex(H)}, Y={hex(Y)} (bits {y_pos}), Z={hex(Z)}, S1(H)={hex(sh)}, z_hit={hex(z_hit)}, |e22_bits|={len(e22_bits)} ===", flush=True)
    # Row 21 (ΔT1[22] == 0 via Ch(E21, E20, E19)): check ALL 2^5 values of E21 on Y|Z (since E21 is uniform on Y|Z)!
    yz_bits = [b for b in range(32) if ((Y | Z) >> b) & 1]
    # Also allow E21 to have carry-cancelling Ch?! Check over all 32 values of E21 on Y|Z for EACH d19 sign!
    for s0 in (1, -1):
        for s1 in (1, -1):
            d19 = (s0*(1<<y_pos[0]) + s1*(1<<y_pos[1])) & M
            # Concrete E19 matching d19 with E19'^E19 == Y: bit b is 0 if +2^b, 1 if -2^b!
            e19 = (0 if s0>0 else (1<<y_pos[0])) | (0 if s1>0 else (1<<y_pos[1]))
            e19p = e19 ^ Y
            assert ((e19p - e19) & M) == d19
            # Concrete E20 matching -Z with E20'^E20 == Z: all bits of Z are 1 in E20, 0 in E20'!
            e20 = Z; e20p = 0
            assert ((e20p - e20) & M) == ((-Z) & M)
            # Row 21 (actually Row 22 T1[22] == 0): count E21 on Y|Z making Ch(E21, e20p, e19p) == Ch(E21, e20, e19)!
            c21 = 0
            for m in range(1 << len(yz_bits)):
                e21 = sum(((1<<yz_bits[i]) if ((m>>i)&1) else 0) for i in range(len(yz_bits)))
                if ch(e21, e20p, e19p) == ch(e21, e20, e19): c21 += 1
            p21 = Fraction(c21, 1 << len(yz_bits))
            # Row 22+23: count E22 on e22_mask AND (e21_H, e20_H) making:
            #   1) E22' = (E22 - H) & M == E22 ^ H  [ALWAYS true for H=2^31! 1/2 for H=2^30!]
            #   2) d19 + (S1(E22') - S1(E22)) + (Ch(E22', E21, E20') - Ch(E22, E21, E20)) == 0 (mod 2^32)
            #   Wait: also include Row 25? No, Row 25 is E24[h]==1 (independent 1/2!).
            #   At bit h: e21[h] and e20[h] can be (0,0),(0,1),(1,0),(1,1) -> 4 combos!
            c22_23 = 0; tot22_23 = (1 << len(e22_bits)) * 4
            for m in range(1 << len(e22_bits)):
                e22 = sum(((1<<e22_bits[i]) if ((m>>i)&1) else 0) for i in range(len(e22_bits)))
                e22p = (e22 - H) & M
                # Allow BOTH no-carry (e22p == e22^H) AND carry (for b=30: e22[30]==0 -> e22p = e22 ^ 0xc0000000!)
                ds1 = (S1(e22p) - S1(e22)) & M
                for b21h in (0, 1):
                    for b20h in (0, 1):
                        e21_h = H if b21h else 0
                        e20_a = e20 | (H if b20h else 0)
                        e20_b = e20p | (H if b20h else 0)
                        dch = (ch(e22p, e21_h, e20_b) - ch(e22, e21_h, e20_a)) & M
                        if ((d19 + ds1 + dch) & M) == 0:
                            # Also check Row 24 (E24 absorbs E22' - E22 = -H at Row 25):
                            # Wait: if e22p == e22 ^ H (no carry into bit 31), Row 25 needs E24[h]==1 (Pr=1/2).
                            # If b=30 and e22[30]==0 (carry into bit 31!), e22p^e22 = 0xc0000000 -> Row 25 needs E24[31,30]=11 (Pr=1/4)!
                            if e22p == (e22 ^ H):
                                c22_23 += 2  # weight 1/2 at Row 25 -> scale by 4
                            else:
                                c22_23 += 1  # weight 1/4 at Row 25
            p22_23_25 = Fraction(c22_23, tot22_23 * 4)
            p_21_25 = p21 * p22_23_25
            print(f"  d19={'+' if s0>0 else '-'}2^{y_pos[0]}{'+' if s1>0 else '-'}2^{y_pos[1]} ({hex(d19):10s}): Pr[R21]={str(p21):5s} | Pr[R22..25]={str(p22_23_25):10s} (2^{math.log2(float(p22_23_25)) if p22_23_25 else -999:.6f}) | PROD R21..25 = {p_21_25} = 2^{math.log2(float(p_21_25)) if p_21_25 else -999:.6f}", flush=True)

exact_rows_21_23_25("K_P  (b=30, LIVE 86.36b RECORD)", 1<<30, 0x00080020, 0x03010000)
exact_rows_21_23_25("K_31 (b=31, UNIQUE DOUBLE-COMM)", 1<<31, 0x00100040, 0x06020000)
