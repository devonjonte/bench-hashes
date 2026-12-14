import time, subprocess, json, re, math
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m
from wave87d_2R_REAL_IV_BLAKE3_CLOSED_FORM_300M_SWEEP import connect_r0_real_iv

def rol32(x, r): return ((x << r) | (x >> (32 - r))) & M32

# Verify our breathtaking algebraic identity G(0, -1, 0, 0; 0, 0) vs G(0, -1, 0, 0; 1, 0)!
v3, v7, v11, v15, m4, m13 = 0, M32, 0, 0, 0, 0
oA = g_py(v3, v7, v11, v15, m4, m13)
oB = g_py(v3, v7, v11, v15, (m4+1)&M32, m13)
print(f"G(0,-1,0,0; 0,0) = {[hex(x) for x in oA]}", flush=True)
print(f"G(0,-1,0,0; 1,0) = {[hex(x) for x in oB]}", flush=True)
assert oA[0] == oB[0] and oA[2] == oB[2] and oA[1] == M32 and oB[1] == 0 and oA[3] == 0 and oB[3] == M32

# Connect to REAL OFFICIAL FIXED-IV BLAKE3 (62v63B, d=1)!
mA = connect_r0_real_iv(v3, v7, v11, v15, m4, m13, lenA=62, d_val=1)
s0 = IV + IV[:4] + [0, 0, 62, 11]
C0 = list(s0)
for (i0,i1,i2,i3,mx,my) in [(0,4,8,12,mA[0],mA[1]),(1,5,9,13,mA[2],mA[3]),(2,6,10,14,mA[4],mA[5]),(3,7,11,15,mA[6],mA[7])]:
    C0[i0],C0[i1],C0[i2],C0[i3] = g_py(C0[i0],C0[i1],C0[i2],C0[i3],mx,my)
D0_base = list(C0)
for (i0,i1,i2,i3,mx,my) in [(0,5,10,15,mA[8],mA[9]),(1,6,11,12,mA[10],mA[11]),(2,7,8,13,mA[12],mA[13]),(3,4,9,14,mA[14],mA[15])]:
    D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3] = g_py(D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3],mx,my)
assert (D0_base[3], D0_base[7], D0_base[11], D0_base[15]) == (v3, v7, v11, v15)

# Also check: in G_5(v1, v6, C11A, v12; m12, m5 vs m5-1), we want hw(G_5) == 4!
# AND in G_4(v0, v5, v10, 0 vs -1; m1, m11) + G_6(v2, -1 vs 0, v8, v13; m9, m14),
# Notice m8, m10 are 64 FREE bits AND m15 (16 free bits!) ALSO varies m14 & D0[4,9,14]!
# Even faster: just sweep 2^36 = 68.72B pairs of (m8, m10) in ~40s on 64 cores!
csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <omp.h>
static const uint32_t C0[16]  = {{{",".join(f"0x{x:08x}U" for x in C0)}}};
static const uint32_t D0B[16] = {{{",".join(f"0x{x:08x}U" for x in D0_base)}}};
static const uint32_t MA0[16] = {{{",".join(f"0x{x:08x}U" for x in mA)}}};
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
    int best_hw = 256; uint32_t best_m8=0, best_m9=0, best_m10=0, best_m11=0;
    uint64_t total = 1ULL << 36;
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = total / (uint64_t)nth;
        uint64_t seed = 0x103a0ff002026ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&seed); rng = sm(&rng);
        int lbest = 256; uint32_t lm8=0, lm9=0, lm10=0, lm11=0;
        for (uint64_t it = 0; it < per; it++) {{
            uint64_t rv = sm(&rng);
            uint32_t m8 = (uint32_t)rv, m10 = (uint32_t)(rv >> 32);
            // R0_Diag G_4 -> D0[15] == T15
            uint32_t a=C0[0], b=C0[5], c=C0[10], d=C0[15];
            a += b + m8; d = ror32(d ^ a, 16); c += d; b = ror32(b ^ c, 12);
            uint32_t a2 = d ^ rol32(T15, 8);
            uint32_t m9 = a2 - a - b;
            a = a2; d = T15; c += d; b = ror32(b ^ c, 7);
            uint32_t D0_0=a, D0_5=b, D0_10=c;
            // R0_Diag G_5 -> D0[11] == T11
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
            // R1_Diag G_5 (odd words 1,3,4,6): FAST REJECT if hw5 > 12 (we want hw5 == 4..8!)
            uint32_t g5aA=v1, g5bA=v6, g5cA=C11A, g5dA=v12;
            uint32_t g5aB=v1, g5bB=v6, g5cB=C11A, g5dB=v12;
            G(&g5aA, &g5bA, &g5cA, &g5dA, MA0[12], MA0[5]);
            G(&g5aB, &g5bB, &g5cB, &g5dB, MA0[12], MA0[5] - 1U);
            int hw5 = __builtin_popcount(g5aA ^ g5aB) + __builtin_popcount(g5bA ^ g5bB)
                    + __builtin_popcount(g5cA ^ g5cB) + __builtin_popcount(g5dA ^ g5dB);
            if (hw5 >= lbest) continue;
            // R1_Diag G_4 (0, 5, 10, 15; m1, m11) + G_6 (2, 7, 8, 13; m9, m14) -> folded {0, 2, 5, 7}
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
            int hw = hw5 + hw46;
            if (hw < lbest) {{
                lbest = hw; lm8 = m8; lm9 = m9; lm10 = m10; lm11 = m11;
                #pragma omp critical
                {{
                    if (hw < best_hw) {{
                        best_hw = hw; best_m8 = m8; best_m9 = m9; best_m10 = m10; best_m11 = m11;
                        printf("  [%.2fs tid=%d] NEW BEST hw=%d (%d/256! hw5=%d, hw46=%d) m8=0x%08x m9=0x%08x m10=0x%08x m11=0x%08x\\n",
                               omp_get_wtime()-t0, tid, hw, 256-hw, hw5, hw46, m8, m9, m10, m11);
                        fflush(stdout);
                    }}
                }}
            }}
        }}
    }}
    double dt = omp_get_wtime() - t0;
    printf("DONE 68.72B pairs in %.2fs (%.2fB/s): BEST hw=%d (%d/256!) m8=0x%08x m9=0x%08x m10=0x%08x m11=0x%08x\\n",
           dt, (double)total / (dt * 1e9), best_hw, 256-best_hw, best_m8, best_m9, best_m10, best_m11);
    return 0;
}}
"""
open("/tmp/w103q_b3.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w103q_b3.c", "-o", "/tmp/w103q_b3"], check=True)
out = subprocess.check_output(["/tmp/w103q_b3"], text=True)
print(out, flush=True)

m = re.search(r"BEST hw=(\d+) \((\d+)/256!\) m8=0x([0-9a-f]+) m9=0x([0-9a-f]+) m10=0x([0-9a-f]+) m11=0x([0-9a-f]+)", out)
if m:
    hw, mb, m8, m9, m10, m11 = int(m.group(1)), int(m.group(2)), int(m.group(3),16), int(m.group(4),16), int(m.group(5),16), int(m.group(6),16)
    MA = list(mA); MA[8], MA[9], MA[10], MA[11] = m8, m9, m10, m11
    MB = list(MA); MB[4] = (MB[4] + 1) & M32; MB[5] = (MB[5] - 1) & M32
    def b3_2r(msg, blen):
        st = IV + IV[:4] + [0, 0, blen, 11]
        st = b3_round_py(st, msg)
        st = b3_round_py(st, perm_m(msg))
        return [st[i] ^ st[i+8] for i in range(8)]
    hA = b3_2r(MA, 62); hB = b3_2r(MB, 63)
    vhw = sum((hA[i]^hB[i]).bit_count() for i in range(8))
    whw = [(hA[i]^hB[i]).bit_count() for i in range(8)]
    assert vhw == hw and (MA[15] >> 16) == 0 and (MB[15] >> 16) == 0
    log2p = math.log2(sum(math.comb(256, k) for k in range(vhw+1))) - 256
    print(f"[INDEPENDENT FULL-2.0r REAL-IV VERIFIED!!] hw={vhw} ({256-vhw}/256!), word_hws={whw}, prob=2^{log2p:.2f}!", flush=True)
    json.dump({"hw":vhw, "matching_bits":256-vhw, "word_hws":whw, "log2p":round(log2p,2),
               "g3_in":[v3,v7,v11,v15,m4,m13], "MA":[hex(x) for x in MA], "MB":[hex(x) for x in MB],
               "hA":[hex(x) for x in hA], "hB":[hex(x) for x in hB]},
              open("/home/devon/overnight_bt/wave103q_BLAKE3_2R_G0FF00_RECORD.json", "w"), indent=2)
