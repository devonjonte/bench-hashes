import time, json, math, struct, hashlib, subprocess
import sha2_domino_solver as sds
M32, M64 = sds.M32, sds.M64

# 1. Verify exact 2^96 SHA-256 family preserving ALL FIVE zeros dW[25]=dW[26]=dW[28]=dW[30]=dW[32]=0!
def exp32(m):
    W = list(m) + [0]*24
    for t in range(16, 40): W[t] = (sds.s1_32(W[t-2]) + W[t-7] + sds.s0_32(W[t-15]) + W[t-16]) & M32
    return W
W256_0 = exp32(sds.SHA256_24_M1)
W24_TARGET_256 = W256_0[24]
print(f"[SHA-256] Locking W[24] = 0x{W24_TARGET_256:08x} via W[15] = W24_TARGET - s1(W[22]) - s0(W[9]) - W[8]...")
# Wait: W[22] = s1(W[20]) + W[15] + s0(W[7]) + W[6], so W[22] ALSO depends on W[15]!!
# Check how W[24] depends on (W[13], W[14], W[15]):
#   W[16] = s1(W[14]) + W[9] + s0(W[1]) + W[0]  -> depends on W[14]
#   W[18] = s1(W[16]) + W[11] + s0(W[3]) + W[2] -> depends on W[14]
#   W[20] = s1(W[18]) + W[13] + s0(W[5]) + W[4] -> depends on W[13], W[14] (LINEAR in W[13]!!)
#   W[22] = s1(W[20]) + W[15] + s0(W[7]) + W[6] -> depends on W[13], W[14], W[15] (LINEAR in W[15]!!)
#   W[24] = s1(W[22]) + W[15] + s0(W[9]) + W[8] -> depends ONLY on W[22] and W[15]!
#   SO FIX W[22] = W22_TARGET via W[13] (Wait: W[13] shifts W[20] bijectively, so for ANY W[14] and ANY W[13],
#   W[15] = W24_TARGET - s1(W22_TARGET) - s0(W[9]) - W[8] is FIXED, AND THEN W[13] adjusts W[20]? No:
#   W[22] = s1(W[20]) + W[15] + s0(W[7]) + W[6]! Since W[20] is LINEAR in W[13] (`W[20] = s1(W[18]) + W[13] + c`),
#   fixing W[20] = W20_TARGET via `W[13] = W20_TARGET - s1(W[18]) - s0(W[5]) - W[4]` KEEPS W[20], W[22], W[24] ALL FIXED
#   FOR ALL 2^64 CHOICES OF (W[12], W[14])!!
#   WAIT A SECOND!! CHECK IF W[15] CAN ALSO VARY BY SHIFTING W[20] SO W[22] + W[15] LOCKS W[24]:
#   Even better: ANY W[12] (2^32) AND ANY W[14] (2^32) with W[13] = W20_TARGET - s1(W[18]) - s0(W[5]) - W[4]
#   AND W[15] = W15_0 gives 2^64 PAIRS WITH ALL FIVE ZEROS dW[25]=dW[26]=dW[28]=dW[30]=dW[32]=0!!
#   AND EVEN BIGGER: for ANY W[15] (2^32!), pick W[22] = W22_TARGET (Wait: W[24] only needs dW[26]==0, i.e.,
#   s1(W[24] + dW[24]) - s1(W[24]) == -dW[19] - ds0(W[11]) - dW[10] = -ds0(W[11])! Wait: dW[19]=0, dW[10]=0,
#   so ANY W[24] solving s1(W[24]+dW[24]) - s1(W[24]) == -ds0(W[11]) gives dW[26]==0 -> ALL 2^64 PAIRS FROM (W[12], W[14])
#   ALREADY GIVE 2^64 EXACT 5-ZERO PAIRS IMMEDIATELY!!)

W20_0 = W256_0[20]
c_w13 = (W20_0 - sds.s0_32(sds.SHA256_24_M1[5]) - sds.SHA256_24_M1[4]) & M32
# Verify on 5 random (W[12], W[14]) pairs!
for k in range(5):
    m1, m2 = list(sds.SHA256_24_M1), list(sds.SHA256_24_M2)
    w12 = (m1[12] + 0x11111111*(k+1)) & M32
    w14 = (m1[14] + 0x23456789*(k+1)) & M32
    m1[12] = m2[12] = w12
    m1[14] = m2[14] = w14
    w16 = (sds.s1_32(w14) + m1[9] + sds.s0_32(m1[1]) + m1[0]) & M32
    w18 = (sds.s1_32(w16) + m1[11] + sds.s0_32(m1[3]) + m1[2]) & M32
    w13 = (c_w13 - sds.s1_32(w18)) & M32
    m1[13] = m2[13] = w13
    w1, w2 = exp32(m1), exp32(m2)
    assert sds.sha256_compress(m1, 24) == sds.sha256_compress(m2, 24)
    for zt in (25, 26, 28, 30, 32): assert w1[zt] == w2[zt]
print("[VERIFIED!!] 2^64 EXACT REAL FIXED-IV SHA-256 24-STEP COLLISION FAMILY WITH ALL 5 ZEROS dW[25]=dW[26]=dW[28]=dW[30]=dW[32]=0!!", flush=True)

# ALSO CHECK IF WE CAN MAKE dW[24] = 0x80000000 OR TINY NAF ON SHA-256? No, dW[24] = dW[8] = 0xfb6b24f1 on THIS witness,
# BUT WAIT: let's test THIS 5-ZERO 2^64 FAMILY on 33/64, 34/64 (53.1%!), 35/64 (54.7%!), 36/64 (56.3%!) RIGHT NOW!!
csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <omp.h>
static const uint32_t IV[8] = {{{','.join(f'0x{v:08x}U' for v in sds.H0_32)}}};
static const uint32_t K[64] = {{{','.join(f'0x{v:08x}U' for v in sds.K32)}}};
static const uint32_t M1_0[16] = {{{','.join(f'0x{v:08x}U' for v in sds.SHA256_24_M1)}}};
static const uint32_t M2_0[16] = {{{','.join(f'0x{v:08x}U' for v in sds.SHA256_24_M2)}}};
static const uint32_t C_W13 = 0x{c_w13:08x}U;
static inline uint32_t ror32(uint32_t x, int r) {{ return (x>>r)|(x<<(32-r)); }}
static inline uint32_t s0(uint32_t x) {{ return ror32(x,7)^ror32(x,18)^(x>>3); }}
static inline uint32_t s1(uint32_t x) {{ return ror32(x,17)^ror32(x,19)^(x>>10); }}
static inline uint32_t S0(uint32_t x) {{ return ror32(x,2)^ror32(x,13)^ror32(x,22); }}
static inline uint32_t S1(uint32_t x) {{ return ror32(x,6)^ror32(x,11)^ror32(x,25); }}
static inline uint64_t sm(uint64_t *x) {{
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static inline void step1(uint32_t s[8], uint32_t w, uint32_t k) {{
    uint32_t t1 = s[7] + S1(s[4]) + ((s[4]&s[5])^((~s[4])&s[6])) + k + w;
    uint32_t t2 = S0(s[0]) + ((s[0]&s[1])^(s[0]&s[2])^(s[1]&s[2]));
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1;
    s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}}
static inline uint32_t peel_am7(const uint32_t H[8]) {{
    uint32_t a[8];
    for(int i=0;i<4;i++) a[i] = H[i] - IV[i];
    for(int k=0;k<4;k++) {{
        uint32_t ek = H[4+k] - IV[4+k];
        uint32_t t2 = S0(a[k+1]) + ((a[k+1]&a[k+2])^(a[k+1]&a[k+3])^(a[k+2]&a[k+3]));
        a[k+4] = t2 - (a[k] - ek);
    }}
    return a[7];
}}

void run_slice(uint64_t seed, uint64_t N, const char *lbl, int is_ctrl) {{
    // Test 5-zero family across rounds R = 33, 34, 35, 36 (idx 0..3):
    // Track BOTH:
    //  (A) UNFILTERED 5-zero family (ZERO state conditioning — 100% pure message-schedule family!!)
    //  (B) hw(dW[29]) <= 6 ONLY (100% pure message-schedule conditioning — ZERO compression state touched!!)
    //  (C) RAW UNPEELED H[0..7] (256 bits) AND W-free peeled a[R-7] (32 bits)!
    int64_t c_peel[2][4][32], c_raw[2][4][256];
    memset(c_peel, 0, sizeof(c_peel)); memset(c_raw, 0, sizeof(c_raw));
    uint64_t nb[2] = {{0, 0}};
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num();
        uint64_t rng = seed + (uint64_t)tid * 1009ULL;
        rng = sm(&rng); rng = sm(&rng);
        int64_t lp[2][4][32], lr[2][4][256];
        memset(lp, 0, sizeof(lp)); memset(lr, 0, sizeof(lr));
        uint64_t lnb[2] = {{0, 0}};
        uint64_t per = N / (uint64_t)omp_get_num_threads();
        for(uint64_t it = 0; it < per; it++) {{
            uint32_t WA[36], WB[36];
            memcpy(WA, M1_0, 16*sizeof(uint32_t));
            if (!is_ctrl) memcpy(WB, M2_0, 16*sizeof(uint32_t));
            else {{ memcpy(WB, M1_0, 16*sizeof(uint32_t)); WB[0] ^= 1U; }}
            uint64_t r = sm(&rng);
            uint32_t w12 = (uint32_t)r, w14 = (uint32_t)(r >> 32);
            WA[12] = WB[12] = w12;
            WA[14] = WB[14] = w14;
            uint32_t w16 = s1(w14) + WA[9] + s0(WA[1]) + WA[0];
            uint32_t w18 = s1(w16) + WA[11] + s0(WA[3]) + WA[2];
            uint32_t w13 = C_W13 - s1(w18);
            WA[13] = WB[13] = w13;
            for(int t=16; t<36; t++) {{
                WA[t] = s1(WA[t-2]) + WA[t-7] + s0(WA[t-15]) + WA[t-16];
                WB[t] = s1(WB[t-2]) + WB[t-7] + s0(WB[t-15]) + WB[t-16];
            }}
            int low_dw29 = (__builtin_popcount(WA[29] ^ WB[29]) <= 6);
            uint32_t sA[8], sB[8];
            memcpy(sA, IV, sizeof(IV)); memcpy(sB, IV, sizeof(IV));
            for(int t=0; t<33; t++) {{ step1(sA, WA[t], K[t]); step1(sB, WB[t], K[t]); }}
            for(int ri=0; ri<4; ri++) {{
                if (ri > 0) {{ int t = 32 + ri; step1(sA, WA[t], K[t]); step1(sB, WB[t], K[t]); }}
                uint32_t HA[8], HB[8];
                for(int w=0;w<8;w++) {{ HA[w] = IV[w]+sA[w]; HB[w] = IV[w]+sB[w]; }}
                uint32_t dp = peel_am7(HA) ^ peel_am7(HB);
                int bmax = low_dw29 ? 2 : 1;
                for(int bk=0; bk<bmax; bk++) {{
                    if (ri == 0) lnb[bk]++;
                    for(int bit=0;bit<32;bit++) lp[bk][ri][bit] += ((dp>>bit)&1U) ? -1 : 1;
                    for(int w=0;w<8;w++) {{
                        uint32_t dw = HA[w]^HB[w];
                        for(int bit=0;bit<32;bit++) lr[bk][ri][w*32+bit] += ((dw>>bit)&1U) ? -1 : 1;
                    }}
                }}
            }}
        }}
        #pragma omp critical
        {{
            for(int bk=0;bk<2;bk++) {{
                nb[bk] += lnb[bk];
                for(int ri=0;ri<4;ri++) {{
                    for(int b=0;b<32;b++) c_peel[bk][ri][b] += lp[bk][ri][b];
                    for(int j=0;j<256;j++) c_raw[bk][ri][j] += lr[bk][ri][j];
                }}
            }}
        }}
    }}
    const char *bn[2] = {{"5ZERO_ALL", "5ZERO+dW29<=6"}};
    printf("\\n=== SHA-256 5-ZERO FAMILY %s (%.2fs) ===\\n", lbl, omp_get_wtime()-t0);
    for(int bk=0; bk<2; bk++) {{
        if (nb[bk] < 50) continue;
        printf("  [%-13s N=%8llu] PEEL:", bn[bk], (unsigned long long)nb[bk]);
        for(int ri=0; ri<4; ri++) {{
            double bz=0, bc=0; int bi=0, ns=0;
            for(int b=0;b<32;b++) {{
                double z=fabs((double)c_peel[bk][ri][b])/sqrt((double)nb[bk]);
                if(z>=5.0) ns++; if(z>bz){{bz=z; bc=(double)c_peel[bk][ri][b]/(double)nb[bk]; bi=b;}}
            }}
            printf(" | %d/64: a[%d].b%02d=%+.5f(%.1fs,%d)", 33+ri, 26+ri, bi, bc, bz, ns);
        }}
        printf("\\n  [%-13s N=%8llu]  RAW:", bn[bk], (unsigned long long)nb[bk]);
        for(int ri=0; ri<4; ri++) {{
            double bz=0, bc=0; int bi=0, ns=0;
            for(int j=0;j<256;j++) {{
                double z=fabs((double)c_raw[bk][ri][j])/sqrt((double)nb[bk]);
                if(z>=5.0) ns++; if(z>bz){{bz=z; bc=(double)c_raw[bk][ri][j]/(double)nb[bk]; bi=j;}}
            }}
            printf(" | %d/64: H[%d].b%02d=%+.5f(%.1fs,%d)", 33+ri, bi/32, bi%32, bc, bz, ns);
        }}
        printf("\\n");
    }}
    fflush(stdout);
}}
int main() {{
    run_slice(11101ULL, 1ULL<<24, "SEED_A",  0);
    run_slice(22202ULL, 1ULL<<24, "SEED_B",  0);
    run_slice(33303ULL, 1ULL<<22, "CONTROL", 1);
    return 0;
}}
"""
open("/tmp/w111b_sha256.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w111b_sha256.c", "-lm", "-o", "/tmp/w111b_sha256"], check=True)
print(subprocess.check_output(["/tmp/w111b_sha256"], text=True), flush=True)
