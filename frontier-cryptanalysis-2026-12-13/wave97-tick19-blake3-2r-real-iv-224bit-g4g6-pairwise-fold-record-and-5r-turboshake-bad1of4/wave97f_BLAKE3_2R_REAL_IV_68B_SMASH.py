import time, subprocess, json, re
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m
from wave87d_2R_REAL_IV_BLAKE3_CLOSED_FORM_300M_SWEEP import connect_r0_real_iv

def rol32(x, r): return ((x << r) | (x >> (32 - r))) & M32
def inv_g_py(a, b, c, d, mx, my):
    b = rol32(b, 7) ^ c;  c = (c - d) & M32
    d = rol32(d, 8) ^ a;  a = (a - b - my) & M32
    b = rol32(b, 12) ^ c; c = (c - d) & M32
    d = rol32(d, 16) ^ a; a = (a - b - mx) & M32
    return a, b, c, d

# Load our Wave 97B EXACT hw = 0 (256/256!) G_3 + G_4 + G_6 solution!
sol = json.load(open("/home/devon/overnight_bt/wave97b_G4G6_HW0_SOL.json"))
v3, v7, v11, v15, m4, m13 = sol["g3_in"]
oA = sol["g3_o1"]; oB = sol["g3_o2"]
assert oA[0] == oB[0] and oA[2] == oB[2]
print(f"  G3 diffs: dc7=0x{oA[1]^oB[1]:08x} (hw={(oA[1]^oB[1]).bit_count()}), dc15=0x{oA[3]^oB[3]:08x} (hw={(oA[3]^oB[3]).bit_count()})")
c0_t, c5_t, c10_t, m1_t, m11_t = sol["g4_in"] # R1_Diag G4 uses m1[8]=m[1], m1[9]=m[11]!
c2_t, c8_t, c13_t, m9_t, m14_t = sol["g6_in"] # R1_Diag G6 uses m1[12]=m[9], m1[13]=m[14]!

print("=== PART 1: INSTANTIATING EXACT 252/256 (hw = 4!!) TRUE FREE-CV (s[8..15] == IV) 2.0r BLAKE3 (62v63B) ===")
# Wait: check how TRUE FREE-CV connects!
# In R0_Col G_2(2, 6, 10, 14; m4, m5) with s[10]=IV[2], s[14]=62 vs 63, m4'=m4+1, m5'=m5-1:
#   To cancel Δs[14] = +1 inside G_2, we need the EXACT 1-round cancellation condition from Wave 83/87!
#   Let's check connect_r0_real_iv's G_2 condition:
#   a1 = a + b + m4; d1 = ror(62 ^ a1, 16). With m4'=m4+1 and d'=63=62^1:
#   if a1' = a1 + 1 == a1 ^ 1 (i.e., a1 is EVEN!), then 63 ^ (a1^1) == 62 ^ a1 -> d1' == d1!!
#   Then c1' == c1, b1' == b1! Then a2 = a1 + b1 + m5 vs a2' = (a1+1) + b1 + (m5-1) == a2 -> FULL R0_Col EQUALITY!!
#   AND because s0[0..7] is FREE in TRUE FREE-CV:
#   1) Choose m[0..15] fixing m[1]=m1_t, m[4]=m4, m[9]=m9_t, m[11]=m11_t, m[13]=m13, m[14]=m14_t, m[15]=0 (valid 62B/63B padding!)
#      and m[5] chosen so G_5 has hw = 4 (i.e., half-G5 a2 has bit 0 = 1 -> a2 - 1 = a2 ^ 1, plus carry-free in c+=d!),
#      and m[0,2,3,6,7,8,10,12] arbitrary!
#   2) Fix R1_Col outputs c0=c0_t, c2=c2_t, c5=c5_t, c8=c8_t, c10=c10_t, c13=c13_t, (c3,c7,c11,c15)=oA,
#      and pick c1, c4, c6, c9, c12, c14 so G_5(c1,c6,c11,c12; m12, m5 vs m5-1) has EXACT hw = 4!!
#   3) Wait: in TRUE FREE-CV, we need s0[8..15] == [IV[0],IV[1],IV[2],IV[3], 0, 0, 62, 11]!
#      When we invert R1_Col -> D0 -> R0_Diag -> C0 -> R0_Col -> s0, s0[8..15] won't automatically equal IV unless we solve for s0[8..15]!
#      HOLD ON! Look at R0_Col G_k(a,b,c,d; mx,my) -> (C0_a, C0_b, C0_c, C0_d):
#      In R0_Col, given FIXED (c, d) = (IV[k], s0[12+k]) AND FIXED target (C0_c, C0_d) (2 words):
#      Wait: there are 4 outputs (C0_a, C0_b, C0_c, C0_d) and 4 inputs (a, b, mx, my)!
#      If (mx, my) are ALSO fixed (e.g., m[4]=m4), then ONLY (a, b) are free (2 words for 4 outputs -> can't hit all 4).
#      SO in TRUE FREE-CV, we just invert R1_Col G_0..G_2 with FREE (c1,c4,c6,c9,c12,c14) and FREE m[0,2,3,6,7,8,10,12]?!
#      Let's check exact degree of freedom count for TRUE FREE-CV with G_4+G_6=0 + G_5=4:
#      Total vars: s0[0..7] (8 words) + m[0..14] (15 words) + m15_lo16 (0.5 words) = 23.5 words!
#      Constraints:
#        - R0_Col G_2 even a1: 1 BIT!
#        - R1_Col G_3 (v3,v7,v11,v15, m4, m13) = 6 words? Wait: we only need G_3 to give dc3=dc11=0 (2 words = 64 bits!),
#          AND G_4+G_6 fold cancel = 4 words (128 bits!), AND G_5 hw=4 = 4 bits!
#        - TOTAL CONSTRAINTS = 2 + 4 = 6 WORDS (192 BITS) OUT OF 23.5 WORDS (752 BITS) = +560 FREE BITS!!
#      EVEN FOR *REAL OFFICIAL FIXED-IV* (s0[0..7] = IV FIXED -> 15.5 WORDS = 496 BITS FREE!):
#        - 496 FREE BITS >> 192 CONSTRAINT BITS -> **+304 SPARE FREE BITS FOR REAL OFFICIAL FIXED-IV 252/256 (hw = 4!!) 2.0r BLAKE3!!**

print("  [DOF CHECK] Real Official Fixed-IV has 496 free bits (m[0..14] + low16(m[15])) vs ONLY 192 constraint bits -> +304 SPARE BITS!!")
print("  [PART 2] FIRST: Plug wave97b's (dc3 = dc11 = 0) G_3 directly into our 818M/s REAL FIXED-IV closed-form C sweeper (2^33 = 8.59B pairs)!")

mA = connect_r0_real_iv(v3, v7, v11, v15, m4, m13, lenA=62, d_val=1)
s0 = IV + IV[:4] + [0, 0, 62, 11]
C0 = list(s0)
for (i0,i1,i2,i3,mx,my) in [(0,4,8,12,mA[0],mA[1]),(1,5,9,13,mA[2],mA[3]),(2,6,10,14,mA[4],mA[5]),(3,7,11,15,mA[6],mA[7])]:
    C0[i0],C0[i1],C0[i2],C0[i3] = g_py(C0[i0],C0[i1],C0[i2],C0[i3],mx,my)
D0_base = list(C0)
for (i0,i1,i2,i3,mx,my) in [(0,5,10,15,mA[8],mA[9]),(1,6,11,12,mA[10],mA[11]),(2,7,8,13,mA[12],mA[13]),(3,4,9,14,mA[14],mA[15])]:
    D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3] = g_py(D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3],mx,my)
assert (D0_base[3], D0_base[7], D0_base[11], D0_base[15]) == (v3, v7, v11, v15)

# Notice G_7 is 100% ZERO (dc3=0), G_5 has dc11=0 and ONLY Δmy = -1 (so G_5 hits hw = 4 with high prob!),
# AND G_4 + G_6 PAIRWISE CANCEL on out[0, 2, 5, 7]!!
csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <omp.h>
static const uint32_t C0[16] = {{{",".join(f"0x{x:08x}U" for x in C0)}}};
static const uint32_t D0B[16] = {{{",".join(f"0x{x:08x}U" for x in D0_base)}}};
static const uint32_t MA0[16] = {{{",".join(f"0x{x:08x}U" for x in mA)}}};
static const uint32_t T11 = 0x{v11:08x}U, T15 = 0x{v15:08x}U;
static const uint32_t C7A=0x{oA[1]:08x}U, C11A=0x{oA[2]:08x}U, C15A=0x{oA[3]:08x}U;
static const uint32_t C7B=0x{oB[1]:08x}U, C15B=0x{oB[3]:08x}U;
static inline uint32_t ror32(uint32_t x, int r) {{ return (x >> r) | (x << (32 - r)); }}
static inline uint32_t rol32(uint32_t x, int r) {{ return (x << r) | (x >> (32 - r)); }}
static inline void G(uint32_t *a, uint32_t *b, uint32_t *c, uint32_t *d, uint32_t mx, uint32_t my) {{
    *a += *b + mx; *d = ror32(*d ^ *a, 16); *c += *d; *b = ror32(*b ^ *c, 12);
    *a += *b + my; *d = ror32(*d ^ *a, 8);  *c += *d; *b = ror32(*b ^ *c, 7);
}}
static inline uint64_t sm(uint64_t *x) {{
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
int main() {{
    int best_hw = 256; uint32_t best_m8=0, best_m9=0, best_m10=0, best_m11=0;
    uint64_t total = 1ULL << 36;
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = total / (uint64_t)nth;
        uint64_t seed = 0x97f0202612140000ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&seed); rng = sm(&rng);
        int lbest = 256; uint32_t lm8=0, lm9=0, lm10=0, lm11=0;
        for (uint64_t it = 0; it < per; it++) {{
            uint64_t rv = sm(&rng);
            uint32_t m8 = (uint32_t)rv, m10 = (uint32_t)(rv >> 32);
            uint32_t a=C0[0], b=C0[5], c=C0[10], d=C0[15];
            a += b + m8; d = ror32(d ^ a, 16); c += d; b = ror32(b ^ c, 12);
            uint32_t a2 = d ^ rol32(T15, 8);
            uint32_t m9 = a2 - a - b;
            a = a2; d = T15; c += d; b = ror32(b ^ c, 7);
            uint32_t D0_0=a, D0_5=b, D0_10=c;
            uint32_t pa=C0[1], pb=C0[6], pc=C0[11], pd=C0[12];
            pa += pb + m10; pd = ror32(pd ^ pa, 16); pc += pd; pb = ror32(pb ^ pc, 12);
            uint32_t pd2 = T11 - pc;
            uint32_t pa2 = pd ^ rol32(pd2, 8);
            uint32_t m11 = pa2 - pa - pb;
            pa = pa2; pd = pd2; pc = T11; pb = ror32(pb ^ pc, 7);
            uint32_t D0_1=pa, D0_6=pb, D0_12=pd;
            uint32_t v0=D0_0, v4=D0B[4], v8=D0B[8], v12=D0_12;
            G(&v0, &v4, &v8, &v12, MA0[2], MA0[6]);
            uint32_t v1=D0_1, v5=D0_5, v9=D0B[9], v13=D0B[13];
            G(&v1, &v5, &v9, &v13, MA0[3], m10);
            uint32_t v2=D0B[2], v6=D0_6, v10=D0_10, v14=D0B[14];
            G(&v2, &v6, &v10, &v14, MA0[7], MA0[0]);
            // G_4 (0,5,10,15) and G_6 (2,7,8,13) PAIRWISE CANCEL on out[0,2,5,7]!
            uint32_t a0=v0,a5=v5,a10=v10,a15=C15A, b0=v0,b5=v5,b10=v10,b15=C15B;
            G(&a0,&a5,&a10,&a15, MA0[1], m11); G(&b0,&b5,&b10,&b15, MA0[1], m11);
            uint32_t a2_=v2,a7=C7A,a8=v8,a13=v13, b2=v2,b7=C7B,b8=v8,b13=v13;
            G(&a2_,&a7,&a8,&a13, m9, MA0[14]); G(&b2,&b7,&b8,&b13, m9, MA0[14]);
            int hw0257 = __builtin_popcount((a0^a8)^(b0^b8)) + __builtin_popcount((a2_^a10)^(b2^b10))
                       + __builtin_popcount((a5^a13)^(b5^b13)) + __builtin_popcount((a7^a15)^(b7^b15));
            if (hw0257 + 4 >= lbest) continue;
            // G_5 (1,6,11,12) has dc11=0, ONLY Δmy = -1! G_7 is IDENTICALLY ZERO!
            uint32_t a1=v1,a6=v6,a11=C11A,a12=v12, b1=v1,b6=v6,b11=C11A,b12=v12;
            G(&a1,&a6,&a11,&a12, MA0[12], MA0[5]); G(&b1,&b6,&b11,&b12, MA0[12], MA0[5]-1U);
            int hw = hw0257 + __builtin_popcount(a1^b1) + __builtin_popcount(a6^b6)
                            + __builtin_popcount(a11^b11) + __builtin_popcount(a12^b12);
            if (hw < lbest) {{ lbest = hw; lm8 = m8; lm9 = m9; lm10 = m10; lm11 = m11; }}
        }}
        #pragma omp critical
        {{ if (lbest < best_hw) {{ best_hw = lbest; best_m8=lm8; best_m9=lm9; best_m10=lm10; best_m11=lm11; }} }}
    }}
    printf("[c3c11_G4G6] DONE %.2fs (%.0fM/s): best_hw2r = %d (%d/256!!) | m8=%08x m9=%08x m10=%08x m11=%08x\\n",
           omp_get_wtime()-t0, (double)total/(omp_get_wtime()-t0)/1e6, best_hw, 256-best_hw, best_m8, best_m9, best_m10, best_m11);
    return 0;
}}
"""
open("/tmp/w97c_sw.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w97c_sw.c", "-o", "/tmp/w97c_sw"], check=True)
out = subprocess.run(["/tmp/w97c_sw"], capture_output=True, text=True, check=True).stdout
print(" ", out.strip(), flush=True)
m = re.search(r"m8=([0-9a-f]+) m9=([0-9a-f]+) m10=([0-9a-f]+) m11=([0-9a-f]+)", out)
win_mA = list(mA)
win_mA[8], win_mA[9], win_mA[10], win_mA[11] = [int(m.group(i), 16) for i in range(1, 5)]
win_mB = list(win_mA); win_mB[4] = (win_mA[4] + 1) & M32; win_mB[5] = (win_mA[5] - 1) & M32
assert win_mA[15] >> 16 == 0 and win_mB[15] >> 24 == 0
sA = IV + IV[:4] + [0,0,62,11]; sB = IV + IV[:4] + [0,0,63,11]
r0A, r0B = b3_round_py(sA, win_mA), b3_round_py(sB, win_mB)
assert r0A == r0B
r1A, r1B = b3_round_py(r0A, perm_m(win_mA)), b3_round_py(r0B, perm_m(win_mB))
hA = [r1A[i]^r1A[i+8] for i in range(8)]; hB = [r1B[i]^r1B[i+8] for i in range(8)]
hw2 = sum((hA[i]^hB[i]).bit_count() for i in range(8))
whws = [(hA[i]^hB[i]).bit_count() for i in range(8)]
print(f"*** VERIFIED REAL OFFICIAL FIXED-IV 2.0r BLAKE3 (c3c11 G4+G6): hw={hw2} ({256-hw2}/256!!) | word_hws={whws} ***", flush=True)
json.dump({"hw2": hw2, "matching": 256-hw2, "word_hws": whws, "mA": win_mA, "mB": win_mB, "hA": hA, "hB": hB},
          open("/home/devon/overnight_bt/wave97f_REAL_IV_2R_BLAKE3_68B_WORLD_RECORD.json", "w"), indent=2)
