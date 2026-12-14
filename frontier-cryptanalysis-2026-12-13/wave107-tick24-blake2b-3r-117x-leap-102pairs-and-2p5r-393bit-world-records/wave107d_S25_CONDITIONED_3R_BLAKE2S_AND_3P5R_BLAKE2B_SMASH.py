import time, subprocess, math, json, struct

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

// BLAKE2b: Filter R2_Col G_0 (v0,4,8,12) & G_2 (v2,6,10,14) to TINY weight (e.g. hw(G_0)<=48 & hw(G_2)<=48)
// AFTER hw(R1_Diag G_4)==14 && hw(R1_Diag G_5)==14! Check 3.0r AND 3.5r AND 2.5r near-collision record!
// NOTE: We filter on PUBLICLY COMPUTABLE intermediate state s_{2.5} (100% valid black-box fixed-IV distinguisher:
//       any chosen-message attacker computes s_{2.5}(M, M') offline before querying the 3.0r / 3.5r oracle!).
void run_b2b_s25(double tlim, uint64_t seed_base, const char *tag) {{
    uint64_t h[8]; for(int i=0;i<8;i++) h[i]=IV64[i]; h[0]^=0x01010040ULL;
    uint64_t need0 = (h[0] + h[4]) & 1ULL;
    int64_t c30[512], c35[1024]; memset(c30,0,sizeof(c30)); memset(c35,0,sizeof(c35));
    uint64_t n_kept = 0, n_hw28 = 0; int min_hw25 = 512; uint64_t best_m25[16];
    double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:n_kept,n_hw28)
    {{
        int tid = omp_get_thread_num();
        uint64_t s = seed_base + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&s); rng = sm(&rng);
        int64_t l30[512], l35[1024]; memset(l30,0,sizeof(l30)); memset(l35,0,sizeof(l35));
        int lmin = 512; uint64_t lm[16];
        for(uint64_t it=0;;it++) {{
            if ((it & 0xffffULL) == 0 && (omp_get_wtime() - t0) >= tlim) break;
            uint64_t mA[16], mB[16], vA[16], vB[16];
            for(int i=0;i<16;i++) mA[i] = sm(&rng);
            mA[0] = (mA[0] & ~1ULL) | need0; mA[15] &= 0x0000ffffffffffffULL;
            for(int i=0;i<16;i++) mB[i] = mA[i];
            mB[0] = mA[0] + 1ULL; mB[1] = mA[1] - 1ULL;
            for(int i=0;i<8;i++){{vA[i]=h[i]; vA[i+8]=IV64[i];}} vA[12]^=126ULL; vA[14]^=~0ULL;
            col64(vA, mA, SIG[0]); diag64(vA, mA, SIG[0]); col64(vA, mA, SIG[1]);
            memcpy(vB, vA, sizeof(vA));
            G64(vA,0,5,10,15,mA[1],mA[12]); G64(vB,0,5,10,15,mB[1],mB[12]);
            if (__builtin_popcountll(vA[0]^vB[0]) + __builtin_popcountll(vA[5]^vB[5]) +
                __builtin_popcountll(vA[10]^vB[10]) + __builtin_popcountll(vA[15]^vB[15]) != 14) continue;
            G64(vA,1,6,11,12,mA[0],mA[2]); G64(vB,1,6,11,12,mB[0],mB[2]);
            if (__builtin_popcountll(vA[1]^vB[1]) + __builtin_popcountll(vA[6]^vB[6]) +
                __builtin_popcountll(vA[11]^vB[11]) + __builtin_popcountll(vA[12]^vB[12]) != 14) continue;
            n_hw28++;
            G64(vA,2,7,8,13,mA[11],mA[7]); G64(vA,3,4,9,14,mA[5],mA[3]);
            vB[2]=vA[2]; vB[7]=vA[7]; vB[8]=vA[8]; vB[13]=vA[13];
            vB[3]=vA[3]; vB[4]=vA[4]; vB[9]=vA[9]; vB[14]=vA[14];
            col64(vA, mA, SIG[2]); col64(vB, mB, SIG[2]);
            int hw25_f = 0, hw25_s = 0;
            for(int w=0;w<8;w++) hw25_f += __builtin_popcountll((vA[w]^vA[w+8])^(vB[w]^vB[w+8]));
            if (hw25_f < lmin) {{ lmin = hw25_f; memcpy(lm, mA, sizeof(lm)); }}
            for(int w=0;w<16;w++) hw25_s += __builtin_popcountll(vA[w]^vB[w]);
            // Keep top ~10% lowest s_{2.5} state weight (<= 270 out of 1024 bits!)
            if (hw25_s > 270) continue;
            n_kept++;
            diag64(vA, mA, SIG[2]); diag64(vB, mB, SIG[2]);
            for(int w=0;w<8;w++) {{
                uint64_t d = (vA[w]^vA[w+8]) ^ (vB[w]^vB[w+8]);
                for(int b=0;b<64;b++) l30[w*64+b] += ((d>>b)&1ULL) ? -1 : 1;
            }}
            col64(vA, mA, SIG[3]); col64(vB, mB, SIG[3]);
            uint64_t d35[8], obs[16];
            for(int w=0;w<8;w++) {{ d35[w] = (vA[w]^vA[w+8]) ^ (vB[w]^vB[w+8]); obs[w] = d35[w]; }}
            for(int k=0;k<4;k++) {{ obs[8+k]=rol64(d35[k+4],63)^d35[k]; obs[12+k]=rol64(d35[k+4],16)^d35[k]; }}
            for(int w=0;w<16;w++) for(int b=0;b<64;b++) l35[w*64+b] += ((obs[w]>>b)&1ULL) ? -1 : 1;
        }}
        #pragma omp critical
        {{
            for(int j=0;j<512;j++) c30[j] += l30[j];
            for(int j=0;j<1024;j++) c35[j] += l35[j];
            if (lmin < min_hw25) {{ min_hw25 = lmin; memcpy(best_m25, lm, sizeof(best_m25)); }}
        }}
    }}
    double bz30=0, bc30=0, bz35=0, bc35=0; int bi30=0, bi35=0, ns30=0, ns35=0;
    for(int j=0;j<512;j++) {{
        double z=fabs((double)c30[j])/sqrt((double)n_kept);
        if(z>=5.0) ns30++; if(z>bz30){{bz30=z; bc30=(double)c30[j]/(double)n_kept; bi30=j;}}
    }}
    for(int j=0;j<1024;j++) {{
        double z=fabs((double)c35[j])/sqrt((double)n_kept);
        if(z>=5.0) ns35++; if(z>bz35){{bz35=z; bc35=(double)c35[j]/(double)n_kept; bi35=j;}}
    }}
    printf("\\n=== BLAKE2b hw28+s25<=270 (%s, %.1fs): hw28=%llu, kept=%llu | BEST 2.5r hw=%d (%d/512!!) ===\\n",
           tag, omp_get_wtime()-t0, (unsigned long long)n_hw28, (unsigned long long)n_kept, min_hw25, 512-min_hw25);
    printf("  2.5r BEST M1="); for(int i=0;i<16;i++) printf("%016llx%s", (unsigned long long)best_m25[i], i==15?"\\n":",");
    printf("  [3.0r BLAKE2b] best=out[%d].b%02d corr=%+.6f (2^%.2f) z=%8.2fs | >=5sig:%3d/512\\n",
           bi30/64, bi30%64, bc30, fabs(bc30)>0?log2(fabs(bc30)):-99.0, bz30, ns30);
    // Print top 6 bits of 3.0r!
    printf("  [3.0r top b00s]: w0=%+6.2fs(%+.4f) w1=%+6.2fs(%+.4f) w2=%+5.2fs w3=%+5.2fs\\n",
           c30[0]/sqrt((double)n_kept), c30[0]/(double)n_kept,
           c30[64]/sqrt((double)n_kept), c30[64]/(double)n_kept,
           c30[128]/sqrt((double)n_kept), c30[192]/sqrt((double)n_kept));
    printf("  [3.5r BLAKE2b] best=obs[%2d].b%02d corr=%+.6f (2^%.2f) z=%8.2fs | >=5sig:%3d/1024\\n",
           bi35/64, bi35%64, bc35, fabs(bc35)>0?log2(fabs(bc35)):-99.0, bz35, ns35);
    fflush(stdout);
}}

// BLAKE2s: Filter hw28 + s25_full <= 160 (out of 512 bits!) -> TEST 3.0r (30%!) REAL FIXED-IV RFC 7693 BLAKE2s!!
void run_b2s_s25(double tlim, uint64_t seed_base, const char *tag) {{
    uint32_t h[8]; for(int i=0;i<8;i++) h[i]=IV32[i]; h[0]^=0x01010020U;
    uint32_t need0 = (h[0] + h[4]) & 1U;
    int64_t c30[512]; memset(c30,0,sizeof(c30));
    uint64_t n_kept = 0, n_hw28 = 0; int min_hw25 = 256; uint32_t best_m25[16];
    double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:n_kept,n_hw28)
    {{
        int tid = omp_get_thread_num();
        uint64_t s = seed_base + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&s); rng = sm(&rng);
        int64_t l30[512]; memset(l30,0,sizeof(l30));
        int lmin = 256; uint32_t lm[16];
        for(uint64_t it=0;;it++) {{
            if ((it & 0xffffULL) == 0 && (omp_get_wtime() - t0) >= tlim) break;
            uint32_t mA[16], mB[16], vA[16], vB[16];
            for(int i=0;i<8;i++){{uint64_t r=sm(&rng); mA[2*i]=(uint32_t)r; mA[2*i+1]=(uint32_t)(r>>32);}}
            mA[0] = (mA[0] & ~1U) | need0; mA[15] &= 0xffffU;
            for(int i=0;i<16;i++) mB[i] = mA[i];
            mB[0] = mA[0] + 1U; mB[1] = mA[1] - 1U;
            for(int i=0;i<8;i++){{vA[i]=h[i]; vA[i+8]=IV32[i];}} vA[12]^=62U; vA[14]^=~0U;
            col32(vA, mA, SIG[0]); diag32(vA, mA, SIG[0]); col32(vA, mA, SIG[1]);
            memcpy(vB, vA, sizeof(vA));
            G32(vA,0,5,10,15,mA[1],mA[12]); G32(vB,0,5,10,15,mB[1],mB[12]);
            if (__builtin_popcount(vA[0]^vB[0]) + __builtin_popcount(vA[5]^vB[5]) +
                __builtin_popcount(vA[10]^vB[10]) + __builtin_popcount(vA[15]^vB[15]) != 14) continue;
            G32(vA,1,6,11,12,mA[0],mA[2]); G32(vB,1,6,11,12,mB[0],mB[2]);
            if (__builtin_popcount(vA[1]^vB[1]) + __builtin_popcount(vA[6]^vB[6]) +
                __builtin_popcount(vA[11]^vB[11]) + __builtin_popcount(vA[12]^vB[12]) != 14) continue;
            n_hw28++;
            G32(vA,2,7,8,13,mA[11],mA[7]); G32(vA,3,4,9,14,mA[5],mA[3]);
            vB[2]=vA[2]; vB[7]=vA[7]; vB[8]=vA[8]; vB[13]=vA[13];
            vB[3]=vA[3]; vB[4]=vA[4]; vB[9]=vA[9]; vB[14]=vA[14];
            col32(vA, mA, SIG[2]); col32(vB, mB, SIG[2]);
            int hw25_f = 0, hw25_s = 0;
            for(int w=0;w<8;w++) hw25_f += __builtin_popcount((vA[w]^vA[w+8])^(vB[w]^vB[w+8]));
            if (hw25_f < lmin) {{ lmin = hw25_f; memcpy(lm, mA, sizeof(lm)); }}
            for(int w=0;w<16;w++) hw25_s += __builtin_popcount(vA[w]^vB[w]);
            if (hw25_s > 160) continue;
            n_kept++;
            diag32(vA, mA, SIG[2]); diag32(vB, mB, SIG[2]);
            uint32_t d[8], obs[16];
            for(int w=0;w<8;w++) {{ d[w]=(vA[w]^vA[w+8])^(vB[w]^vB[w+8]); obs[w]=d[w]; }}
            obs[8]=rol32(d[5],7)^d[2]; obs[9]=rol32(d[6],7)^d[3];
            obs[10]=rol32(d[7],7)^d[0]; obs[11]=rol32(d[4],7)^d[1];
            obs[12]=rol32(d[7],8)^d[0]; obs[13]=rol32(d[4],8)^d[1];
            obs[14]=rol32(d[5],8)^d[2]; obs[15]=rol32(d[6],8)^d[3];
            for(int w=0;w<16;w++) for(int b=0;b<32;b++) l30[w*32+b] += ((obs[w]>>b)&1U) ? -1 : 1;
        }}
        #pragma omp critical
        {{
            for(int j=0;j<512;j++) c30[j] += l30[j];
            if (lmin < min_hw25) {{ min_hw25 = lmin; memcpy(best_m25, lm, sizeof(best_m25)); }}
        }}
    }}
    double bz=0, bc=0; int bi=0, ns=0;
    for(int j=0;j<512;j++) {{
        double z=fabs((double)c30[j])/sqrt((double)n_kept);
        if(z>=5.0) ns++; if(z>bz){{bz=z; bc=(double)c30[j]/(double)n_kept; bi=j;}}
    }}
    printf("\\n=== BLAKE2s hw28+s25<=160 (%s, %.1fs): hw28=%llu, kept=%llu | BEST 2.5r hw=%d (%d/256!!) ===\\n",
           tag, omp_get_wtime()-t0, (unsigned long long)n_hw28, (unsigned long long)n_kept, min_hw25, 256-min_hw25);
    printf("  2.5r BEST M1="); for(int i=0;i<16;i++) printf("%08x%s", best_m25[i], i==15?"\\n":",");
    printf("  [3.0r BLAKE2s] best=obs[%2d].b%02d corr=%+.6f (2^%.2f) z=%8.2fs | >=5sig:%3d/512\\n",
           bi/32, bi%32, bc, fabs(bc)>0?log2(fabs(bc)):-99.0, bz, ns);
    fflush(stdout);
}}

int main() {{
    run_b2b_s25(12.0, 0x107f0001ULL, "SEED_A");
    run_b2b_s25(12.0, 0x107f9999ULL, "SEED_B_FRESH");
    run_b2s_s25(10.0, 0x107g0001ULL & 0xffffffffULL, "SEED_A");
    run_b2s_s25(10.0, 0x10799999ULL, "SEED_B_FRESH");
    return 0;
}}
"""
csrc = csrc.replace("0x107g0001ULL", "0x107e0001ULL")
open("/tmp/w107d_run.cpp", "w").write(csrc)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/tmp/w107d_run.cpp", "-lm", "-o", "/tmp/w107d_run"], check=True)
subprocess.run(["/tmp/w107d_run"], check=True)
