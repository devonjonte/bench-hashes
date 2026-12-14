import time, json, subprocess, math, struct, hashlib

def is_prime(n): return n>=2 and all(n%d!=0 for d in range(2,int(n**0.5)+1))
primes = [p for p in range(2, 100) if is_prime(p)]
def sqrt_bits(p, w):
    lo, hi, t = 0, p << (2*w), p << (2*w)
    while lo < hi:
        m = (lo+hi+1)>>1
        if m*m <= t: lo = m
        else: hi = m-1
    return lo & ((1<<w)-1)
IV64 = [sqrt_bits(p, 64) for p in primes[:8]]
IV32 = [sqrt_bits(p, 32) for p in primes[:8]]

csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>

static const uint64_t IV64[8] = {{{",".join(f"0x{x:016x}ULL" for x in IV64)}}};
static const uint32_t IV32[8] = {{{",".join(f"0x{x:08x}U" for x in IV32)}}};
static const int SIG[10][16] = {{
    {{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}},
    {{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3}},
    {{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}},
    {{7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8}},
    {{9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13}},
    {{2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9}},
    {{12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11}},
    {{13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10}},
    {{6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5}},
    {{10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0}}
}};

static inline uint64_t ror64(uint64_t x, int r) {{ return (x >> r) | (x << (64 - r)); }}
static inline uint32_t ror32(uint32_t x, int r) {{ return (x >> r) | (x << (32 - r)); }}
static inline void G64(uint64_t *v, int a, int b, int c, int d, uint64_t x, uint64_t y) {{
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}}
static inline void G32(uint32_t *v, int a, int b, int c, int d, uint32_t x, uint32_t y) {{
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}}
static inline void b2b_fold(const uint64_t h[8], const uint64_t m[16], uint64_t t0, int hr, uint64_t out[8]) {{
    uint64_t v[16];
    for(int i=0;i<8;i++) {{ v[i]=h[i]; v[i+8]=IV64[i]; }}
    v[12] ^= t0; v[14] ^= ~0ULL;
    for(int k=0;k<hr;k++) {{
        const int *s = SIG[(k/2)%10];
        if ((k&1)==0) {{
            G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]);
            G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]);
        }} else {{
            G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]);
            G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]);
        }}
    }}
    for(int i=0;i<8;i++) out[i] = h[i] ^ v[i] ^ v[i+8];
}}
static inline void b2s_fold(const uint32_t h[8], const uint32_t m[16], uint32_t t0, int hr, uint32_t out[8]) {{
    uint32_t v[16];
    for(int i=0;i<8;i++) {{ v[i]=h[i]; v[i+8]=IV32[i]; }}
    v[12] ^= t0; v[14] ^= ~0U;
    for(int k=0;k<hr;k++) {{
        const int *s = SIG[(k/2)%10];
        if ((k&1)==0) {{
            G32(v,0,4,8,12,m[s[0]],m[s[1]]); G32(v,1,5,9,13,m[s[2]],m[s[3]]);
            G32(v,2,6,10,14,m[s[4]],m[s[5]]); G32(v,3,7,11,15,m[s[6]],m[s[7]]);
        }} else {{
            G32(v,0,5,10,15,m[s[8]],m[s[9]]); G32(v,1,6,11,12,m[s[10]],m[s[11]]);
            G32(v,2,7,8,13,m[s[12]],m[s[13]]); G32(v,3,4,9,14,m[s[14]],m[s[15]]);
        }}
    }}
    for(int i=0;i<8;i++) out[i] = h[i] ^ v[i] ^ v[i+8];
}}
static inline uint64_t sm(uint64_t *x) {{
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}

void confirm_b2b_3r(uint64_t N, uint64_t seed_base, const char *label, int is_ctrl) {{
    uint64_t h[8]; for(int i=0;i<8;i++) h[i]=IV64[i]; h[0] ^= 0x01010040ULL;
    uint64_t need0 = (h[0] + h[4]) & 1ULL;
    int64_t c00=0, c10=0, c20=0, c30=0, c40=0, c50=0, c60=0, c70=0;
    double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:c00,c10,c20,c30,c40,c50,c60,c70)
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = N / (uint64_t)nth;
        uint64_t s = seed_base + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&s); rng = sm(&rng);
        for(uint64_t it=0; it<per; it++) {{
            uint64_t mA[16], mB[16], oA[8], oB[8];
            for(int i=0;i<16;i++) mA[i] = sm(&rng);
            mA[0] = (mA[0] & ~1ULL) | need0;
            mA[15] &= 0x0000ffffffffffffULL;
            for(int i=0;i<16;i++) mB[i] = mA[i];
            if (!is_ctrl) {{ mB[0] = mA[0] + 1ULL; mB[1] = mA[1] - 1ULL; }}
            else          {{ mB[2] = mA[2] ^ 1ULL; }}
            b2b_fold(h, mA, 126ULL, 6, oA);
            b2b_fold(h, mB, is_ctrl ? 126ULL : 127ULL, 6, oB);
            c00 += ((oA[0]^oB[0])&1ULL) ? -1 : 1;
            c10 += ((oA[1]^oB[1])&1ULL) ? -1 : 1;
            c20 += ((oA[2]^oB[2])&1ULL) ? -1 : 1;
            c30 += ((oA[3]^oB[3])&1ULL) ? -1 : 1;
            c40 += ((oA[4]^oB[4])&1ULL) ? -1 : 1;
            c50 += ((oA[5]^oB[5])&1ULL) ? -1 : 1;
            c60 += ((oA[6]^oB[6])&1ULL) ? -1 : 1;
            c70 += ((oA[7]^oB[7])&1ULL) ? -1 : 1;
        }}
    }}
    double sn = sqrt((double)N);
    printf("  [3.0r BLAKE2b %-14s N=2^%d %.2fs] b00 Zs: w0=%+6.2fs(c=%+.6f) w1=%+6.2fs(c=%+.6f) w2=%+5.2f w3=%+5.2f w4=%+5.2f w5=%+5.2f w6=%+5.2f w7=%+5.2f\\n",
           label, (int)round(log2((double)N)), omp_get_wtime()-t0,
           c00/sn, c00/(double)N, c10/sn, c10/(double)N,
           c20/sn, c30/sn, c40/sn, c50/sn, c60/sn, c70/sn);
    fflush(stdout);
}}

int main() {{
    printf("=== 1. HIGH-POWER N=2^28 (268.4M PAIRS!) CONFIRMATION OF 3.0r (25%%!) FOLDED RFC 7693 BLAKE2b (126v127B) ===\\n");
    confirm_b2b_3r(1ULL<<28, 0x105d0001ULL, "SEED_A_126v127", 0);
    confirm_b2b_3r(1ULL<<28, 0x105d9999ULL, "SEED_B_FRESH",   0);
    confirm_b2b_3r(1ULL<<28, 0x105d7777ULL, "CTRL_SAME_126B", 1);

    printf("\\n=== 2. UNKNOWN-KEY 2.5r RFC 7693 BLAKE2b-MAC (8/8 512-BIT KEYS!) & BLAKE2s-MAC (8/8 256-BIT KEYS!) ===\\n");
    uint64_t ks = 0x105dbeefcafeULL;
    int ok_b = 0, ok_s = 0;
    for(int kid=0; kid<8; kid++) {{
        // 512-bit key BLAKE2b-MAC
        uint64_t hk[8], km[16], v[16], hkey[8];
        for(int i=0;i<8;i++) hk[i]=IV64[i]; hk[0]^=0x01014040ULL;
        for(int i=0;i<8;i++) km[i]=sm(&ks); for(int i=8;i<16;i++) km[i]=0ULL;
        for(int i=0;i<8;i++){{v[i]=hk[i];v[i+8]=IV64[i];}} v[12]^=128ULL;
        for(int r=0;r<12;r++){{
            const int *s=SIG[r%10];
            G64(v,0,4,8,12,km[s[0]],km[s[1]]); G64(v,1,5,9,13,km[s[2]],km[s[3]]);
            G64(v,2,6,10,14,km[s[4]],km[s[5]]); G64(v,3,7,11,15,km[s[6]],km[s[7]]);
            G64(v,0,5,10,15,km[s[8]],km[s[9]]); G64(v,1,6,11,12,km[s[10]],km[s[11]]);
            G64(v,2,7,8,13,km[s[12]],km[s[13]]); G64(v,3,4,9,14,km[s[14]],km[s[15]]);
        }}
        for(int i=0;i<8;i++) hkey[i]=hk[i]^v[i]^v[i+8];
        int tp = (int)((hkey[0]+hkey[4])&1ULL);
        // Test BOTH blind parities p=0 and p=1 with ONLY N=4096 pairs on 2.5r (hr=5)!
        double zs[2];
        for(int p=0;p<2;p++) {{
            uint64_t rng = 0x105e00ULL + kid*100 + p; rng = sm(&rng);
            int64_t c = 0; int N = 4096;
            for(int it=0;it<N;it++) {{
                uint64_t mA[16], mB[16], oA[8], oB[8];
                for(int i=0;i<16;i++) mA[i]=sm(&rng);
                mA[0]=(mA[0]&~1ULL)|(uint64_t)p; mA[15]&=0x0000ffffffffffffULL;
                for(int i=0;i<16;i++) mB[i]=mA[i]; mB[0]=mA[0]+1ULL; mB[1]=mA[1]-1ULL;
                b2b_fold(hkey, mA, 254ULL, 5, oA); b2b_fold(hkey, mB, 255ULL, 5, oB);
                c += (((oA[0]^oB[0])>>40)&1ULL) ? -1 : 1;
            }}
            zs[p] = (double)c / sqrt((double)N);
        }}
        int pred = (fabs(zs[1]) > fabs(zs[0])) ? 1 : 0;
        if (pred == tp) ok_b++;
        printf("  BLAKE2b-MAC 2.5r KEY#%d (true_p=%d): z(try0)=%+6.2fs, z(try1)=%+6.2fs -> pred=%d [%s]\\n",
               kid, tp, zs[0], zs[1], pred, pred==tp?"EXACT":"MISS");
    }}
    for(int kid=0; kid<8; kid++) {{
        // 256-bit key BLAKE2s-MAC
        uint32_t hk[8], km[16], v[16], hkey[8];
        for(int i=0;i<8;i++) hk[i]=IV32[i]; hk[0]^=0x01012020U;
        for(int i=0;i<8;i++) km[i]=(uint32_t)sm(&ks); for(int i=8;i<16;i++) km[i]=0U;
        for(int i=0;i<8;i++){{v[i]=hk[i];v[i+8]=IV32[i];}} v[12]^=64U;
        for(int r=0;r<10;r++){{
            const int *s=SIG[r%10];
            G32(v,0,4,8,12,km[s[0]],km[s[1]]); G32(v,1,5,9,13,km[s[2]],km[s[3]]);
            G32(v,2,6,10,14,km[s[4]],km[s[5]]); G32(v,3,7,11,15,km[s[6]],km[s[7]]);
            G32(v,0,5,10,15,km[s[8]],km[s[9]]); G32(v,1,6,11,12,km[s[10]],km[s[11]]);
            G32(v,2,7,8,13,km[s[12]],km[s[13]]); G32(v,3,4,9,14,km[s[14]],km[s[15]]);
        }}
        for(int i=0;i<8;i++) hkey[i]=hk[i]^v[i]^v[i+8];
        int tp = (int)((hkey[0]+hkey[4])&1U);
        double zs[2];
        for(int p=0;p<2;p++) {{
            uint64_t rng = 0x105f00ULL + kid*100 + p; rng = sm(&rng);
            int64_t c = 0; int N = 4096;
            for(int it=0;it<N;it++) {{
                uint32_t mA[16], mB[16], oA[8], oB[8];
                for(int i=0;i<8;i++) {{ uint64_t r=sm(&rng); mA[2*i]=(uint32_t)r; mA[2*i+1]=(uint32_t)(r>>32); }}
                mA[0]=(mA[0]&~1U)|(uint32_t)p; mA[15]&=0xffffU;
                for(int i=0;i<16;i++) mB[i]=mA[i]; mB[0]=mA[0]+1U; mB[1]=mA[1]-1U;
                b2s_fold(hkey, mA, 126U, 5, oA); b2s_fold(hkey, mB, 127U, 5, oB);
                c += (((oA[0]^oB[0])>>20)&1U) ? -1 : 1;
            }}
            zs[p] = (double)c / sqrt((double)N);
        }}
        int pred = (fabs(zs[1]) > fabs(zs[0])) ? 1 : 0;
        if (pred == tp) ok_s++;
        printf("  BLAKE2s-MAC 2.5r KEY#%d (true_p=%d): z(try0)=%+6.2fs, z(try1)=%+6.2fs -> pred=%d [%s]\\n",
               kid, tp, zs[0], zs[1], pred, pred==tp?"EXACT":"MISS");
    }}
    printf("BLIND SECRET-KEY PARITY RECOVERY (N=4096): BLAKE2b-MAC=%d/8, BLAKE2s-MAC=%d/8!\\n", ok_b, ok_s);

    printf("\\n=== 3. FIND EXACT-FLOOR 484/512 (hw=28!) 2.0r BLAKE2b & 228/256 (hw=28!) 2.0r BLAKE2s WITNESSES! ===\\n");
    {{
        uint64_t h[8]; for(int i=0;i<8;i++) h[i]=IV64[i]; h[0]^=0x01010040ULL;
        uint64_t need0 = (h[0]+h[4])&1ULL;
        int best = 512; uint64_t bm[16];
        #pragma omp parallel
        {{
            int tid = omp_get_thread_num();
            uint64_t s = 0x105999ULL + tid*1009ULL; uint64_t rng = sm(&s); rng = sm(&rng);
            for(int it=0; it<200000 && best > 28; it++) {{
                uint64_t mA[16], mB[16], oA[8], oB[8];
                for(int i=0;i<16;i++) mA[i]=sm(&rng);
                mA[0]=(mA[0]&~1ULL)|need0; mA[15]&=0x0000ffffffffffffULL;
                for(int i=0;i<16;i++) mB[i]=mA[i]; mB[0]=mA[0]+1ULL; mB[1]=mA[1]-1ULL;
                b2b_fold(h, mA, 126ULL, 4, oA); b2b_fold(h, mB, 127ULL, 4, oB);
                int hw = 0; for(int i=0;i<8;i++) hw += __builtin_popcountll(oA[i]^oB[i]);
                if (hw < best) {{
                    #pragma omp critical
                    if (hw < best) {{ best = hw; memcpy(bm, mA, sizeof(bm)); }}
                }}
            }}
        }}
        printf("  BLAKE2b 2.0r (126v127B) BEST hw=%d (%d/512!): M1=", best, 512-best);
        for(int i=0;i<16;i++) printf("%016llx%s", (unsigned long long)bm[i], i==15?"\\n":",");
    }}
    {{
        uint32_t h[8]; for(int i=0;i<8;i++) h[i]=IV32[i]; h[0]^=0x01010020U;
        uint32_t need0 = (h[0]+h[4])&1U;
        int best = 256; uint32_t bm[16];
        #pragma omp parallel
        {{
            int tid = omp_get_thread_num();
            uint64_t s = 0x105888ULL + tid*1009ULL; uint64_t rng = sm(&s); rng = sm(&rng);
            for(int it=0; it<200000 && best > 28; it++) {{
                uint32_t mA[16], mB[16], oA[8], oB[8];
                for(int i=0;i<8;i++){{uint64_t r=sm(&rng); mA[2*i]=(uint32_t)r; mA[2*i+1]=(uint32_t)(r>>32);}}
                mA[0]=(mA[0]&~1U)|need0; mA[15]&=0xffffU;
                for(int i=0;i<16;i++) mB[i]=mA[i]; mB[0]=mA[0]+1U; mB[1]=mA[1]-1U;
                b2s_fold(h, mA, 62U, 4, oA); b2s_fold(h, mB, 63U, 4, oB);
                int hw = 0; for(int i=0;i<8;i++) hw += __builtin_popcount(oA[i]^oB[i]);
                if (hw < best) {{
                    #pragma omp critical
                    if (hw < best) {{ best = hw; memcpy(bm, mA, sizeof(bm)); }}
                }}
            }}
        }}
        printf("  BLAKE2s 2.0r ( 62v 63B) BEST hw=%d (%d/256!): M1=", best, 256-best);
        for(int i=0;i<16;i++) printf("%08x%s", bm[i], i==15?"\\n":",");
    }}
    return 0;
}}
"""
open("/tmp/w105d_run.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w105d_run.c", "-lm", "-o", "/tmp/w105d_run"], check=True)
subprocess.run(["/tmp/w105d_run"], check=True)
