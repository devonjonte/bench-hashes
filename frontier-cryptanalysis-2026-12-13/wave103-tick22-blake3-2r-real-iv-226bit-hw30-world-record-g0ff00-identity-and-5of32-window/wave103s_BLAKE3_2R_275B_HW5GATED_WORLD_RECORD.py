import time, subprocess, json, re, math
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m

rec = json.load(open("/home/devon/overnight_bt/wave103r_BLAKE3_2R_C7FF_C15Z_RECORD.json"))
MA = [int(x,16) for x in rec["MA"]]; MB = [int(x,16) for x in rec["MB"]]
v3, v7, v11, v15, m4, m13 = rec["g3_in"]
oA, oB = rec["oA"], rec["oB"]

# Recompute C0 and D0_base from MA
s0 = IV + IV[:4] + [0, 0, 62, 11]
C0 = list(s0)
for (i0,i1,i2,i3,mx_,my_) in [(0,4,8,12,MA[0],MA[1]),(1,5,9,13,MA[2],MA[3]),(2,6,10,14,MA[4],MA[5]),(3,7,11,15,MA[6],MA[7])]:
    C0[i0],C0[i1],C0[i2],C0[i3] = g_py(C0[i0],C0[i1],C0[i2],C0[i3],mx_,my_)
D0_base = list(C0)
for (i0,i1,i2,i3,mx_,my_) in [(0,5,10,15,MA[8],MA[9]),(1,6,11,12,MA[10],MA[11]),(2,7,8,13,MA[12],MA[13]),(3,4,9,14,MA[14],MA[15])]:
    D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3] = g_py(D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3],mx_,my_)
assert (D0_base[3], D0_base[7], D0_base[11], D0_base[15]) == (v3, v7, v11, v15)

# Inspect our 225/256 winner's G_4 and G_6 internals!
def inspect_winner():
    stA = b3_round_py(s0, MA); stB = b3_round_py(IV + IV[:4] + [0, 0, 63, 11], MB)
    assert stA == stB
    pmA = perm_m(MA); pmB = perm_m(MB)
    # R1_Col
    cA = list(stA); cB = list(stB)
    for (i0,i1,i2,i3,mx,my) in [(0,4,8,12,pmA[0],pmA[1]),(1,5,9,13,pmA[2],pmA[3]),(2,6,10,14,pmA[4],pmA[5]),(3,7,11,15,pmA[6],pmA[7])]:
        cA[i0],cA[i1],cA[i2],cA[i3] = g_py(cA[i0],cA[i1],cA[i2],cA[i3],mx,my)
    for (i0,i1,i2,i3,mx,my) in [(0,4,8,12,pmB[0],pmB[1]),(1,5,9,13,pmB[2],pmB[3]),(2,6,10,14,pmB[4],pmB[5]),(3,7,11,15,pmB[6],pmB[7])]:
        cB[i0],cB[i1],cB[i2],cB[i3] = g_py(cB[i0],cB[i1],cB[i2],cB[i3],mx,my)
    a1_g4 = (cA[0] + cA[5] + pmA[8]) & M32
    d1_g4 = ror32(cA[15] ^ a1_g4, 16)
    a1_g6A = (cA[2] + cA[7] + pmA[12]) & M32
    a1_g6B = (cB[2] + cB[7] + pmB[12]) & M32
    print(f"[225/256 ANATOMY] G_4: a1=0x{a1_g4:08x}, d1=0x{d1_g4:08x} | G_6: a1A=0x{a1_g6A:08x}, a1B=0x{a1_g6B:08x} (Δa1_g6=0x{a1_g6A^a1_g6B:08x}, hw={(a1_g6A^a1_g6B).bit_count()})", flush=True)
inspect_winner()

# Fast hw5==4-gated 2^38 (274.88B pairs) 64-core C sweep!
# Trick: compute G_5 FIRST and reject unless hw5 <= 4 (only ~1/16 survive -> skips G_4 AND G_6 on 94% of pairs = ~4.5B pairs/s!!),
# AND even faster: in R1_Col G_2, only v6 enters G_5; in R1_Col G_0, only v12 enters G_5; in R1_Col G_1, only v1 enters G_5!
csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <omp.h>
static const uint32_t C0[16]  = {{{",".join(f"0x{x:08x}U" for x in C0)}}};
static const uint32_t D0B[16] = {{{",".join(f"0x{x:08x}U" for x in D0_base)}}};
static const uint32_t MA0[16] = {{{",".join(f"0x{x:08x}U" for x in MA)}}};
static const uint32_t T11 = 0x{v11:08x}U, T15 = 0x{v15:08x}U;
static const uint32_t C7A = 0x{oA[1]:08x}U, C11A = 0x{oA[2]:08x}U, C15A = 0x{oA[3]:08x}U;
static const uint32_t C7B = 0x{oB[1]:08x}U, C15B = 0x{oB[3]:08x}U;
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
    int best_hw = 31; uint32_t best_m8=0, best_m9=0, best_m10=0, best_m11=0;
    uint64_t total = 1ULL << 38; // 274.88 BILLION pairs!!
    double t0 = omp_get_wtime();
    uint64_t passed_g5 = 0;
    #pragma omp parallel reduction(+:passed_g5)
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = total / (uint64_t)nth;
        uint64_t seed = 0x1035275b2026ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&seed); rng = sm(&rng);
        int lbest = 31;
        for (uint64_t it = 0; it < per; it++) {{
            if ((it & 0x3fffffULL) == 0 && (omp_get_wtime() - t0) > 65.0) break;
            uint64_t rv = sm(&rng);
            uint32_t m8 = (uint32_t)rv, m10 = (uint32_t)(rv >> 32);
            // R0_Diag G_4 -> D0_0, D0_5, D0_10, m9
            uint32_t a=C0[0], b=C0[5], c=C0[10], d=C0[15];
            a += b + m8; d = ror32(d ^ a, 16); c += d; b = ror32(b ^ c, 12);
            uint32_t a2 = d ^ rol32(T15, 8);
            uint32_t m9 = a2 - a - b;
            a = a2; d = T15; c += d; b = ror32(b ^ c, 7);
            uint32_t D0_0=a, D0_5=b, D0_10=c;
            // R0_Diag G_5 -> D0_1, D0_6, D0_12, m11
            uint32_t pa=C0[1], pb=C0[6], pc=C0[11], pd=C0[12];
            pa += pb + m10; pd = ror32(pd ^ pa, 16); pc += pd; pb = ror32(pb ^ pc, 12);
            uint32_t pd2 = T11 - pc;
            uint32_t pa2 = pd ^ rol32(pd2, 8);
            uint32_t m11 = pa2 - pa - pb;
            pa = pa2; pd = pd2; pc = T11; pb = ror32(pb ^ pc, 7);
            uint32_t D0_1=pa, D0_6=pb, D0_12=pd;
            // R1_Col G_0, G_1, G_2
            uint32_t v0=D0_0, v4=D0B[4], v8=D0B[8], v12=D0_12;
            G(&v0, &v4, &v8, &v12, MA0[2], MA0[6]);
            uint32_t v1=D0_1, v5=D0_5, v9=D0B[9], v13=D0B[13];
            G(&v1, &v5, &v9, &v13, MA0[3], m10);
            uint32_t v2=D0B[2], v6=D0_6, v10=D0_10, v14=D0B[14];
            G(&v2, &v6, &v10, &v14, MA0[7], MA0[0]);
            // ULTRA-FAST G_5 half-1 shared + half-2 hw5==4 check!
            uint32_t g5a = v1 + v6 + MA0[12];
            uint32_t g5d = ror32(v12 ^ g5a, 16);
            uint32_t g5c = C11A + g5d;
            uint32_t g5b = ror32(v6 ^ g5c, 12);
            uint32_t g5aA = g5a + g5b + MA0[5];
            // For hw5 == 4: aA ^ (aA - 1) MUST have hw == 1 -> aA MUST BE ODD!! (Kills 50% in 1 cycle!!)
            if ((g5aA & 1U) == 0U) continue;
            uint32_t g5dA = ror32(g5d ^ g5aA, 8);
            uint32_t g5dB = g5dA ^ 0x01000000U; // exact because aA ^ (aA-1) == 1 -> ror(1,8) == 1<<24!
            uint32_t g5cA = g5c + g5dA, g5cB = g5c + g5dB;
            uint32_t dc5 = g5cA ^ g5cB;
            // For hw5 == 4: dc5 MUST have hw == 1 (only bit 24 -> kills another 50% in 1 cycle!!)
            if (dc5 != 0x01000000U) continue;
            // Now g5bA ^ g5bB = ror(1<<24, 7) = 1<<17 -> EXACT hw5 == 4 GUARANTEED!!
            passed_g5++;
            // Run G_4 + G_6 ONLY on the 25% exact hw5 == 4 pairs!!
            uint32_t g4aA=v0, g4bA=v5, g4cA=v10, g4dA=C15A;
            uint32_t g4aB=v0, g4bB=v5, g4cB=v10, g4dB=C15B;
            G(&g4aA, &g4bA, &g4cA, &g4dA, MA0[1], m11);
            G(&g4aB, &g4bB, &g4cB, &g4dB, MA0[1], m11);
            uint32_t g6aA=v2, g6bA=C7A, g6cA=v8, g6dA=v13;
            uint32_t g6aB=v2, g6bB=C7B, g6cB=v8, g6dB=v13;
            G(&g6aA, &g6bA, &g6cA, &g6dA, m9, MA0[14]);
            G(&g6aB, &g6bB, &g6cB, &g6dB, m9, MA0[14]);
            int hw46 = __builtin_popcount((g4aA ^ g6cA) ^ (g4aB ^ g6cB))
                     + __builtin_popcount((g6aA ^ g4cA) ^ (g6aB ^ g4cB))
                     + __builtin_popcount((g4bA ^ g6dA) ^ (g4bB ^ g6dB))
                     + __builtin_popcount((g6bA ^ g4dA) ^ (g6bB ^ g4dB));
            int hw = 4 + hw46;
            if (hw < lbest) {{
                lbest = hw;
                #pragma omp critical
                {{
                    if (hw < best_hw) {{
                        best_hw = hw; best_m8 = m8; best_m9 = m9; best_m10 = m10; best_m11 = m11;
                        printf("  [%.2fs tid=%d] *** NEW WORLD RECORD hw=%d (%d/256! hw5=4, hw46=%d) m8=0x%08x m9=0x%08x m10=0x%08x m11=0x%08x ***\\n",
                               omp_get_wtime()-t0, tid, hw, 256-hw, hw46, m8, m9, m10, m11);
                        fflush(stdout);
                    }}
                }}
            }}
        }}
    }}
    double dt = omp_get_wtime() - t0;
    printf("DONE in %.2fs: exact hw5==4 evaluated=%llu (total equiv=%.2fB, %.2fB/s) | BEST hw=%d (%d/256!) m8=0x%08x m9=0x%08x m10=0x%08x m11=0x%08x\\n",
           dt, (unsigned long long)passed_g5, (double)passed_g5 * 4.0 / 1e9, (double)passed_g5 * 4.0 / (dt * 1e9),
           best_hw, 256-best_hw, best_m8, best_m9, best_m10, best_m11);
    return 0;
}}
"""
open("/tmp/w103s_b3.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w103s_b3.c", "-o", "/tmp/w103s_b3"], check=True)
out = subprocess.check_output(["/tmp/w103s_b3"], text=True)
print(out, flush=True)

m = re.search(r"BEST hw=(\d+) \((\d+)/256!\) m8=0x([0-9a-f]+) m9=0x([0-9a-f]+) m10=0x([0-9a-f]+) m11=0x([0-9a-f]+)", out)
if m and int(m.group(1)) < 31:
    hw, mb, m8, m9, m10, m11 = int(m.group(1)), int(m.group(2)), int(m.group(3),16), int(m.group(4),16), int(m.group(5),16), int(m.group(6),16)
    MA2 = list(MA); MA2[8], MA2[9], MA2[10], MA2[11] = m8, m9, m10, m11
    MB2 = list(MA2); MB2[4] = (MB2[4] + 1) & M32; MB2[5] = (MB2[5] - 1) & M32
    def b3_2r(msg, blen):
        st = IV + IV[:4] + [0, 0, blen, 11]
        st = b3_round_py(st, msg)
        st = b3_round_py(st, perm_m(msg))
        return [st[i] ^ st[i+8] for i in range(8)]
    hA = b3_2r(MA2, 62); hB = b3_2r(MB2, 63)
    vhw = sum((hA[i]^hB[i]).bit_count() for i in range(8))
    whw = [(hA[i]^hB[i]).bit_count() for i in range(8)]
    assert vhw == hw and (MA2[15] >> 16) == 0 and (MB2[15] >> 16) == 0
    log2p = math.log2(sum(math.comb(256, k) for k in range(vhw+1))) - 256
    print(f"[INDEPENDENT FULL-2.0r REAL-IV VERIFIED!!] hw={vhw} ({256-vhw}/256!), word_hws={whw}, prob=2^{log2p:.2f}!", flush=True)
    json.dump({"hw":vhw, "matching_bits":256-vhw, "word_hws":whw, "log2p":round(log2p,2),
               "g3_in":[v3,v7,v11,v15,m4,m13], "oA":list(oA), "oB":list(oB),
               "MA":[hex(x) for x in MA2], "MB":[hex(x) for x in MB2],
               "hA":[hex(x) for x in hA], "hB":[hex(x) for x in hB]},
              open("/home/devon/overnight_bt/wave103s_BLAKE3_2R_WORLD_RECORD.json", "w"), indent=2)
