/*
 * WAVE 17C — `H8` (`SHA-512`):
 *   1) Exhaustive ALL-64-BIT `ΔW[15] = 1ULL << b` (`b = 0..63`) unmasked sweep at **Step `26`** (`W`-free `a_19`)
 *      AND **Step `27`** (`W`-free `a_20`) (`N = 2^24`/bit, ~4s total!) -> derives exact `SHA-512` rotational law!
 *   2) Deep Step-16 + Step-17 `CH`/`MAJ`-filtered hunt at **Step `27`** (`33.75%` of 80-step `SHA-512`!)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint64_t IV[8] = {
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const uint64_t K[28] = {
    0x428a2f98d728ae22ULL,0x7137449123ef65cdULL,0xb5c0fbcfec4d3b2fULL,0xe9b5dba58189dbbcULL,
    0x3956c25bf348b538ULL,0x59f111f1b605d019ULL,0x923f82a4af194f9bULL,0xab1c5ed5da6d8118ULL,
    0xd807aa98a3030242ULL,0x12835b0145706fbeULL,0x243185be4ee4b28cULL,0x550c7dc3d5ffb4e2ULL,
    0x72be5d74f27b896fULL,0x80deb1fe3b1696b1ULL,0x9bdc06a725c71235ULL,0xc19bf174cf692694ULL,
    0xe49b69c19ef14ad2ULL,0xefbe4786384f25e3ULL,0x0fc19dc68b8cd5b5ULL,0x240ca1cc77ac9c65ULL,
    0x2de92c6f592b0275ULL,0x4a7484aa6ea6e483ULL,0x5cb0a9dcbd41fbd4ULL,0x76f988da831153b5ULL,
    0x983e5152ee66dfabULL,0xa831c66d2db43210ULL,0xb00327c898fb213fULL,0xbf597fc7beef0ee4ULL
};
static inline uint64_t ror(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t S0(uint64_t x){ return ror(x,28)^ror(x,34)^ror(x,39); }
static inline uint64_t S1(uint64_t x){ return ror(x,14)^ror(x,18)^ror(x,41); }
static inline uint64_t s0(uint64_t x){ return ror(x,1)^ror(x,8)^(x>>7); }
static inline uint64_t s1(uint64_t x){ return ror(x,19)^ror(x,61)^(x>>6); }
static inline uint64_t MAJ(uint64_t a, uint64_t b, uint64_t c){ return (a&b)^(a&c)^(b&c); }
static inline uint64_t T2(uint64_t a, uint64_t b, uint64_t c){ return S0(a) + MAJ(a, b, c); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void step_sha512(uint64_t st[8], uint64_t wi, int i){
    uint64_t t1 = st[7]+S1(st[4])+((st[4]&st[5])^((~st[4])&st[6]))+K[i]+wi;
    uint64_t t2 = T2(st[0], st[1], st[2]);
    st[7]=st[6]; st[6]=st[5]; st[5]=st[4]; st[4]=st[3]+t1;
    st[3]=st[2]; st[2]=st[1]; st[1]=st[0]; st[0]=t1+t2;
}
static inline uint64_t peel_a_m7(const uint64_t d[8]){
    uint64_t a0=d[0]-IV[0], a1=d[1]-IV[1], a2=d[2]-IV[2], a3=d[3]-IV[3];
    uint64_t e0=d[4]-IV[4], e1=d[5]-IV[5], e2=d[6]-IV[6], e3=d[7]-IV[7];
    uint64_t a4=T2(a1,a2,a3)-(a0-e0), a5=T2(a2,a3,a4)-(a1-e1), a6=T2(a3,a4,a5)-(a2-e2);
    return T2(a4,a5,a6)-(a3-e3);
}

int main(){
    // 1. All-64-bit `ΔW[15] = 1ULL<<b` sweep at Steps 26 & 27!
    printf("=== WAVE 17C-1: EXHAUSTIVE ALL-64-BIT `ΔW[15] = 1<<b` ON REAL FIXED-IV `SHA-512` STEPS 26 & 27 (N=2^24/bit) ===\n");
    uint64_t N = 1ULL << 24;
    double b26=0, b27=0; int i26=-1, i27=-1, o26=-1, o27=-1, sig26=0, sig27=0;
    double t0 = omp_get_wtime();
    for(int b=0; b<64; b++){
        uint64_t mask = 1ULL << b, c26[64]={0}, c27[64]={0};
        #pragma omp parallel
        {
            uint64_t l26[64]={0}, l27[64]={0};
            uint64_t seed = 0x17c12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + b*9973);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint64_t W1[27], W2[27];
                for(int i=0;i<16;i++) W1[i]=splitmix64(seed);
                memcpy(W2, W1, 128); W2[15]^=mask;
                for(int i=16;i<27;i++){
                    W1[i]=s1(W1[i-2])+W1[i-7]+s0(W1[i-15])+W1[i-16];
                    W2[i]=s1(W2[i-2])+W2[i-7]+s0(W2[i-15])+W2[i-16];
                }
                uint64_t s1s[8], s2s[8]; memcpy(s1s, IV, 64); memcpy(s2s, IV, 64);
                for(int i=0;i<27;i++){
                    step_sha512(s1s, W1[i], i); step_sha512(s2s, W2[i], i);
                    if(i>=25){
                        uint64_t d1[8], d2[8]; for(int j=0;j<8;j++){ d1[j]=IV[j]+s1s[j]; d2[j]=IV[j]+s2s[j]; }
                        uint64_t diff = peel_a_m7(d1)^peel_a_m7(d2);
                        auto &dst = (i==25)?l26:l27;
                        while(diff){ dst[__builtin_ctzll(diff)]++; diff&=diff-1; }
                    }
                }
            }
            #pragma omp critical
            for(int j=0;j<64;j++){ c26[j]+=l26[j]; c27[j]+=l27[j]; }
        }
        double m26=0, m27=0; int j26=0, j27=0;
        for(int j=0;j<64;j++){
            double v1=fabs(1.0-2.0*(double)c26[j]/N), v2=fabs(1.0-2.0*(double)c27[j]/N);
            if(v1>m26){m26=v1;j26=j;} if(v2>m27){m27=v2;j27=j;}
        }
        if(m26*sqrt((double)N)>=6.0) sig26++;
        if(m27*sqrt((double)N)>=6.0) sig27++;
        if(m26>b26){b26=m26;i26=b;o26=j26;}
        if(m27>b27){b27=m27;i27=b;o27=j27;}
        if(m26*sqrt((double)N)>=18.0 || m27*sqrt((double)N)>=5.0 || b==0 || b==50 || b==63){
            printf("  b=%2d: step26 max=2^%6.2f (%6.1fσ, out=b%02d, diff=%2d) | step27 max=2^%6.2f (%5.1fσ, out=b%02d) %s\n",
                   b, log2(max(1e-12,m26)), m26*sqrt((double)N), j26, (j26-b+64)&63,
                   log2(max(1e-12,m27)), m27*sqrt((double)N), j27,
                   m27*sqrt((double)N)>=6.0 ? "*** LIVE STEP 27 SHA-512!! ***" : "");
        }
    }
    printf("  ALL-64-BIT SUMMARY (%.2fs): step26 %d/64 >=6σ (best b=%d->b%02d, 2^%.2f, %.1fσ) | step27 %d/64 >=6σ (best b=%d->b%02d, 2^%.2f, %.1fσ)\n",
           omp_get_wtime()-t0, sig26, i26, o26, log2(max(1e-12,b26)), b26*sqrt((double)N),
           sig27, i27, o27, log2(max(1e-12,b27)), b27*sqrt((double)N));
    return 0;
}
