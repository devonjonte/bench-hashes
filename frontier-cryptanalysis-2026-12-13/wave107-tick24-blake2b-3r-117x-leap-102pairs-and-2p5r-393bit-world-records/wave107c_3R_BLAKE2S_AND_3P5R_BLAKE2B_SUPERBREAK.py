import time, subprocess, math

def is_prime(n): return n>=2 and all(n%d!=0 for d in range(2,int(n**0.5)+1))
primes = [p for p in range(2, 100) if is_prime(p)]
def sq(p, w):
    lo, hi, t = 0, p<<(2*w), p<<(2*w)
    while lo < hi:
        m = (lo+hi+1)>>1
        if m*m <= t: lo = m
        else: hi = m-1
    return lo & ((1<<w)-1)
IV64 = [sq(p,64) for p in primes[:8]]; IV32 = [sq(p,32) for p in primes[:8]]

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
static inline uint64_t rol64(uint64_t x, int r) {{ return (x << r) | (x >> (64 - r)); }}
static inline uint32_t ror32(uint32_t x, int r) {{ return (x >> r) | (x << (32 - r)); }}
static inline uint32_t rol32(uint32_t x, int r) {{ return (x << r) | (x >> (32 - r)); }}
static inline void G64(uint64_t *v, int a, int b, int c, int d, uint64_t x, uint64_t y) {{
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}}
static inline void G32(uint32_t *v, int a, int b, int c, int d, uint32_t x, uint32_t y) {{
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}}
static inline void col64(uint64_t *v, const uint64_t *m, const int *s) {{
    G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]);
    G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]);
}}
static inline void diag64(uint64_t *v, const uint64_t *m, const int *s) {{
    G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]);
    G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]);
}}
static inline void col32(uint32_t *v, const uint32_t *m, const int *s) {{
    G32(v,0,4,8,12,m[s[0]],m[s[1]]); G32(v,1,5,9,13,m[s[2]],m[s[3]]);
    G32(v,2,6,10,14,m[s[4]],m[s[5]]); G32(v,3,7,11,15,m[s[6]],m[s[7]]);
}}
static inline void diag32(uint32_t *v, const uint32_t *m, const int *s) {{
    G32(v,0,5,10,15,m[s[8]],m[s[9]]); G32(v,1,6,11,12,m[s[10]],m[s[11]]);
    G32(v,2,7,8,13,m[s[12]],m[s[13]]); G32(v,3,4,9,14,m[s[14]],m[s[15]]);
}}
static inline uint64_t sm(uint64_t *x) {{
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}

// 1. BLAKE2b hw4==14 (rate 1/256 -> N = 2^23 = 8.39M pairs in ~4s!) checking 3.0r + 3.5r + hw25 record!
//    ALSO check conditioning on hw(R2_Col G_0 + G_1) for 3.5r BLAKE2b!!
void test_b2b_g4only(uint64_t N, uint64_t seed_base, const char *tag) {{
    uint64_t h[8]; for(int i=0;i<8;i++) h[i]=IV64[i]; h[0]^=0x01010040ULL;
    uint64_t need0 = (h[0] + h[4]) & 1ULL;
    int64_t c30[512], c35[512], c30_lo[512], c35_lo[512];
    memset(c30,0,sizeof(c30)); memset(c35,0,sizeof(c35));
    memset(c30_lo,0,sizeof(c30_lo)); memset(c35_lo,0,sizeof(c35_lo));
    uint64_t n_lo = 0; int min_hw25 = 512; uint64_t best_m25[16];
    double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:n_lo)
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t need_per = N / (uint64_t)nth;
        uint64_t s = seed_base + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&s); rng = sm(&rng);
        int64_t l30[512], l35[512], l30l[512], l35l[512];
        memset(l30,0,sizeof(l30)); memset(l35,0,sizeof(l35));
        memset(l30l,0,sizeof(l30l)); memset(l35l,0,sizeof(l35l));
        int lmin25 = 512; uint64_t lm25[16];
        uint64_t kept = 0;
        while (kept < need_per) {{
            uint64_t mA[16], mB[16], vA[16], vB[16];
            for(int i=0;i<16;i++) mA[i] = sm(&rng);
            mA[0] = (mA[0] & ~1ULL) | need0; mA[15] &= 0x0000ffffffffffffULL;
            for(int i=0;i<16;i++) mB[i] = mA[i];
            mB[0] = mA[0] + 1ULL; mB[1] = mA[1] - 1ULL;
            for(int i=0;i<8;i++){{vA[i]=h[i]; vA[i+8]=IV64[i];}} vA[12]^=126ULL; vA[14]^=~0ULL;
            col64(vA, mA, SIG[0]); diag64(vA, mA, SIG[0]); col64(vA, mA, SIG[1]);
            memcpy(vB, vA, sizeof(vA));
            G64(vA,0,5,10,15,mA[1],mA[12]); G64(vB,0,5,10,15,mB[1],mB[12]);
            int hw4 = __builtin_popcountll(vA[0]^vB[0]) + __builtin_popcountll(vA[5]^vB[5])
                    + __builtin_popcountll(vA[10]^vB[10]) + __builtin_popcountll(vA[15]^vB[15]);
            if (hw4 != 14) continue;
            G64(vA,1,6,11,12,mA[0],mA[2]); G64(vB,1,6,11,12,mB[0],mB[2]);
            G64(vA,2,7,8,13,mA[11],mA[7]); G64(vA,3,4,9,14,mA[5],mA[3]);
            vB[2]=vA[2]; vB[7]=vA[7]; vB[8]=vA[8]; vB[13]=vA[13];
            vB[3]=vA[3]; vB[4]=vA[4]; vB[9]=vA[9]; vB[14]=vA[14];
            col64(vA, mA, SIG[2]); col64(vB, mB, SIG[2]);
            // Measure 2.5r full-state weight (1024 bits) AND folded weight (512 bits)!
            int hw25_f = 0, hw25_s = 0;
            for(int w=0;w<8;w++) hw25_f += __builtin_popcountll((vA[w]^vA[w+8])^(vB[w]^vB[w+8]));
            for(int w=0;w<16;w++) hw25_s += __builtin_popcountll(vA[w]^vB[w]);
            if (hw25_f < lmin25) {{ lmin25 = hw25_f; memcpy(lm25, mA, sizeof(lm25)); }}
            int is_lo = (hw25_s <= 360);
            diag64(vA, mA, SIG[2]); diag64(vB, mB, SIG[2]);
            for(int w=0;w<8;w++) {{
                uint64_t d = (vA[w]^vA[w+8]) ^ (vB[w]^vB[w+8]);
                for(int b=0;b<64;b++) {{
                    int sgn = ((d>>b)&1ULL) ? -1 : 1;
                    l30[w*64+b] += sgn;
                    if (is_lo) l30l[w*64+b] += sgn;
                }}
            }}
            col64(vA, mA, SIG[3]); col64(vB, mB, SIG[3]);
            for(int w=0;w<8;w++) {{
                uint64_t d = (vA[w]^vA[w+8]) ^ (vB[w]^vB[w+8]);
                for(int b=0;b<64;b++) {{
                    int sgn = ((d>>b)&1ULL) ? -1 : 1;
                    l35[w*64+b] += sgn;
                    if (is_lo) l35l[w*64+b] += sgn;
                }}
            }}
            if (is_lo) n_lo++;
            kept++;
        }}
        #pragma omp critical
        {{
            for(int j=0;j<512;j++) {{ c30[j]+=l30[j]; c35[j]+=l35[j]; c30_lo[j]+=l30l[j]; c35_lo[j]+=l35l[j]; }}
            if (lmin25 < min_hw25) {{ min_hw25 = lmin25; memcpy(best_m25, lm25, sizeof(best_m25)); }}
        }}
    }}
    double dt = omp_get_wtime() - t0;
    auto report = [&](const char *nm, int64_t *arr, uint64_t cnt) {{
        if (!cnt) return;
        double bz=0, bc=0; int bi=0, ns=0;
        for(int j=0;j<512;j++) {{
            double z = fabs((double)arr[j])/sqrt((double)cnt);
            if (z>=5.0) ns++;
            if (z>bz) {{ bz=z; bc=(double)arr[j]/(double)cnt; bi=j; }}
        }}
        printf("  [%-24s N=%8llu] best=out[%d].b%02d corr=%+.6f (2^%.2f) z=%8.2fs | >=5sig:%3d/512\\n",
               nm, (unsigned long long)cnt, bi/64, bi%64, bc, fabs(bc)>0?log2(fabs(bc)):-99.0, bz, ns);
    }};
    printf("\\n=== BLAKE2b hw4==14 (%s, N=%llu, %.2fs) | BEST 2.5r hw=%d (%d/512!!) ===\\n",
           tag, (unsigned long long)N, dt, min_hw25, 512-min_hw25);
    printf("  2.5r BEST M1="); for(int i=0;i<16;i++) printf("%016llx%s", (unsigned long long)best_m25[i], i==15?"\\n":",");
    report("3.0r (hw4==14)", c30, N);
    report("3.5r (hw4==14)", c35, N);
    report("3.0r (hw4==14 & s25<=360)", c30_lo, n_lo);
    report("3.5r (hw4==14 & s25<=360)", c35_lo, n_lo);
    fflush(stdout);
}}

// 2. BLAKE2s hw4==14 (rate 1/256 -> N = 2^23 = 8.39M pairs in ~3s!) checking 3.0r (30%!) BLAKE2s!
void test_b2s_g4only(uint64_t N, uint64_t seed_base, const char *tag) {{
    uint32_t h[8]; for(int i=0;i<8;i++) h[i]=IV32[i]; h[0]^=0x01010020U;
    uint32_t need0 = (h[0] + h[4]) & 1U;
    int64_t c30[512], c30_lo[512];
    memset(c30,0,sizeof(c30)); memset(c30_lo,0,sizeof(c30_lo));
    uint64_t n_lo = 0; int min_hw25 = 256; uint32_t best_m25[16];
    double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:n_lo)
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t need_per = N / (uint64_t)nth;
        uint64_t s = seed_base + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&s); rng = sm(&rng);
        int64_t l30[512], l30l[512];
        memset(l30,0,sizeof(l30)); memset(l30l,0,sizeof(l30l));
        int lmin25 = 256; uint32_t lm25[16];
        uint64_t kept = 0;
        while (kept < need_per) {{
            uint32_t mA[16], mB[16], vA[16], vB[16];
            for(int i=0;i<8;i++){{uint64_t r=sm(&rng); mA[2*i]=(uint32_t)r; mA[2*i+1]=(uint32_t)(r>>32);}}
            mA[0] = (mA[0] & ~1U) | need0; mA[15] &= 0xffffU;
            for(int i=0;i<16;i++) mB[i] = mA[i];
            mB[0] = mA[0] + 1U; mB[1] = mA[1] - 1U;
            for(int i=0;i<8;i++){{vA[i]=h[i]; vA[i+8]=IV32[i];}} vA[12]^=62U; vA[14]^=~0U;
            col32(vA, mA, SIG[0]); diag32(vA, mA, SIG[0]); col32(vA, mA, SIG[1]);
            memcpy(vB, vA, sizeof(vA));
            G32(vA,0,5,10,15,mA[1],mA[12]); G32(vB,0,5,10,15,mB[1],mB[12]);
            int hw4 = __builtin_popcount(vA[0]^vB[0]) + __builtin_popcount(vA[5]^vB[5])
                    + __builtin_popcount(vA[10]^vB[10]) + __builtin_popcount(vA[15]^vB[15]);
            if (hw4 != 14) continue;
            G32(vA,1,6,11,12,mA[0],mA[2]); G32(vB,1,6,11,12,mB[0],mB[2]);
            G32(vA,2,7,8,13,mA[11],mA[7]); G32(vA,3,4,9,14,mA[5],mA[3]);
            vB[2]=vA[2]; vB[7]=vA[7]; vB[8]=vA[8]; vB[13]=vA[13];
            vB[3]=vA[3]; vB[4]=vA[4]; vB[9]=vA[9]; vB[14]=vA[14];
            col32(vA, mA, SIG[2]); col32(vB, mB, SIG[2]);
            int hw25_f = 0, hw25_s = 0;
            for(int w=0;w<8;w++) hw25_f += __builtin_popcount((vA[w]^vA[w+8])^(vB[w]^vB[w+8]));
            for(int w=0;w<16;w++) hw25_s += __builtin_popcount(vA[w]^vB[w]);
            if (hw25_f < lmin25) {{ lmin25 = hw25_f; memcpy(lm25, mA, sizeof(lm25)); }}
            int is_lo = (hw25_s <= 190);
            diag32(vA, mA, SIG[2]); diag32(vB, mB, SIG[2]);
            uint32_t d[8], obs[16];
            for(int w=0;w<8;w++) {{ d[w]=(vA[w]^vA[w+8])^(vB[w]^vB[w+8]); obs[w]=d[w]; }}
            obs[8]=rol32(d[5],7)^d[2]; obs[9]=rol32(d[6],7)^d[3];
            obs[10]=rol32(d[7],7)^d[0]; obs[11]=rol32(d[4],7)^d[1];
            obs[12]=rol32(d[7],8)^d[0]; obs[13]=rol32(d[4],8)^d[1];
            obs[14]=rol32(d[5],8)^d[2]; obs[15]=rol32(d[6],8)^d[3];
            for(int w=0;w<16;w++) for(int b=0;b<32;b++) {{
                int sgn = ((obs[w]>>b)&1U) ? -1 : 1;
                l30[w*32+b] += sgn;
                if (is_lo) l30l[w*32+b] += sgn;
            }}
            if (is_lo) n_lo++;
            kept++;
        }}
        #pragma omp critical
        {{
            for(int j=0;j<512;j++) {{ c30[j]+=l30[j]; c30_lo[j]+=l30l[j]; }}
            if (lmin25 < min_hw25) {{ min_hw25 = lmin25; memcpy(best_m25, lm25, sizeof(best_m25)); }}
        }}
    }}
    double dt = omp_get_wtime() - t0;
    auto report = [&](const char *nm, int64_t *arr, uint64_t cnt) {{
        if (!cnt) return;
        double bz=0, bc=0; int bi=0, ns=0;
        for(int j=0;j<512;j++) {{
            double z = fabs((double)arr[j])/sqrt((double)cnt);
            if (z>=5.0) ns++;
            if (z>bz) {{ bz=z; bc=(double)arr[j]/(double)cnt; bi=j; }}
        }}
        printf("  [%-24s N=%8llu] best=obs[%2d].b%02d corr=%+.6f (2^%.2f) z=%8.2fs | >=5sig:%3d/512\\n",
               nm, (unsigned long long)cnt, bi/32, bi%32, bc, fabs(bc)>0?log2(fabs(bc)):-99.0, bz, ns);
    }};
    printf("\\n=== BLAKE2s hw4==14 (%s, N=%llu, %.2fs) | BEST 2.5r hw=%d (%d/256!!) ===\\n",
           tag, (unsigned long long)N, dt, min_hw25, 256-min_hw25);
    printf("  2.5r BEST M1="); for(int i=0;i<16;i++) printf("%08x%s", best_m25[i], i==15?"\\n":",");
    report("3.0r (hw4==14)", c30, N);
    report("3.0r (hw4==14 & s25<=190)", c30_lo, n_lo);
    fflush(stdout);
}}

int main() {{
    test_b2b_g4only(1ULL<<23, 0x107d0001ULL, "SEED_A");
    test_b2b_g4only(1ULL<<23, 0x107d9999ULL, "SEED_B_FRESH");
    test_b2s_g4only(1ULL<<23, 0x107e0001ULL, "SEED_A");
    test_b2s_g4only(1ULL<<23, 0x107e9999ULL, "SEED_B_FRESH");
    return 0;
}}
"""
open("/tmp/w107c_run.cpp", "w").write(csrc)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/tmp/w107c_run.cpp", "-lm", "-o", "/tmp/w107c_run"], check=True)
subprocess.run(["/tmp/w107c_run"], check=True)
