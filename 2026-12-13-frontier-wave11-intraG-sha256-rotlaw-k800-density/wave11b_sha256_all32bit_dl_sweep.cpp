/*
 * WAVE 11B — EXHAUSTIVE ALL-32-BIT `ΔW[15] = 1 << b` (`b = 0..31`) `DL` SWEEP ON REAL FIXED-IV `SHA-256` STEPS `23` & `24`!!
 * Tests every single bit position `b = 0..31` at `N = 2^25` pairs each (~4.5s total on 64 threads, 6σ = 2^-9.9)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t IV[8] = {0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u};
static const uint32_t K[25] = {
    0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
    0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
    0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau,
    0x983e5152u
};
static inline uint32_t ror(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t S0(uint32_t x){ return ror(x,2)^ror(x,13)^ror(x,22); }
static inline uint32_t S1(uint32_t x){ return ror(x,6)^ror(x,11)^ror(x,25); }
static inline uint32_t s0(uint32_t x){ return ror(x,7)^ror(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x){ return ror(x,17)^ror(x,19)^(x>>10); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    uint64_t N = 1ULL << 25;
    printf("=== WAVE 11B: EXHAUSTIVE ALL-32-BIT `ΔW[15] = 1<<b` `DL` SWEEP ON REAL FIXED-IV `SHA-256` STEPS 23 & 24 (N=2^25/bit) ===\n");
    double best23=0, best24=0; int b23=-1, b24=-1;
    double t0 = omp_get_wtime();
    for(int b=0; b<32; b++){
        uint32_t mask = 1u << b;
        uint64_t c23[256]={0}, c24[256]={0};
        #pragma omp parallel
        {
            uint64_t l23[256]={0}, l24[256]={0};
            uint64_t seed = 0x11b02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + b*9973);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){
                uint32_t W1[24], W2[24];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); W1[i]=(uint32_t)r; W1[i+1]=(uint32_t)(r>>32); }
                memcpy(W2, W1, 64); W2[15] ^= mask;
                for(int i=16;i<24;i++){
                    W1[i] = s1(W1[i-2])+W1[i-7]+s0(W1[i-15])+W1[i-16];
                    W2[i] = s1(W2[i-2])+W2[i-7]+s0(W2[i-15])+W2[i-16];
                }
                uint32_t s1s[8], s2s[8]; memcpy(s1s, IV, 32); memcpy(s2s, IV, 32);
                for(int i=0; i<24; i++){
                    auto step = [&](uint32_t st[8], uint32_t wi){
                        uint32_t t1 = st[7]+S1(st[4])+((st[4]&st[5])^((~st[4])&st[6]))+K[i]+wi;
                        uint32_t t2 = S0(st[0])+((st[0]&st[1])^(st[0]&st[2])^(st[1]&st[2]));
                        st[7]=st[6]; st[6]=st[5]; st[5]=st[4]; st[4]=st[3]+t1;
                        st[3]=st[2]; st[2]=st[1]; st[1]=st[0]; st[0]=t1+t2;
                    };
                    step(s1s, W1[i]); step(s2s, W2[i]);
                    if(i == 22) for(int w=0;w<8;w++){ uint32_t d=s1s[w]^s2s[w]; while(d){ l23[32*w+__builtin_ctz(d)]++; d&=d-1; } }
                    if(i == 23) for(int w=0;w<8;w++){ uint32_t d=s1s[w]^s2s[w]; while(d){ l24[32*w+__builtin_ctz(d)]++; d&=d-1; } }
                }
            }
            #pragma omp critical
            for(int i=0;i<256;i++){ c23[i]+=l23[i]; c24[i]+=l24[i]; }
        }
        double m23=0, m24=0; int i23=0, i24=0, n23=0, n24=0;
        for(int i=0;i<256;i++){
            double v1=fabs(1.0-2.0*(double)c23[i]/N), v2=fabs(1.0-2.0*(double)c24[i]/N);
            if(v1*sqrt((double)N)>=6.0) n23++; if(v1>m23){m23=v1;i23=i;}
            if(v2*sqrt((double)N)>=6.0) n24++; if(v2>m24){m24=v2;i24=i;}
        }
        if(m23 > best23){ best23=m23; b23=b; }
        if(m24 > best24){ best24=m24; b24=b; }
        if(m23*sqrt((double)N) >= 6.0 || m24*sqrt((double)N) >= 5.0 || b==0 || b==9 || b==31){
            printf("  bit %2d (0x%08x): step23 max=2^%6.2f (%6.1fσ, %2d>=6σ, w%d.b%02d) | step24 max=2^%6.2f (%5.1fσ, %2d>=6σ)\n",
                   b, mask, log2(max(1e-12,m23)), m23*sqrt((double)N), n23, i23/32, i23%32,
                   log2(max(1e-12,m24)), m24*sqrt((double)N), n24);
        }
    }
    printf("  GLOBAL BEST across ALL 32 bits (%.2fs): step23 bit=%d (2^%.2f, %.1fσ) | step24 bit=%d (2^%.2f, %.1fσ)\n",
           omp_get_wtime()-t0, b23, log2(max(1e-12,best23)), best23*sqrt((double)N),
           b24, log2(max(1e-12,best24)), best24*sqrt((double)N));
    return 0;
}
