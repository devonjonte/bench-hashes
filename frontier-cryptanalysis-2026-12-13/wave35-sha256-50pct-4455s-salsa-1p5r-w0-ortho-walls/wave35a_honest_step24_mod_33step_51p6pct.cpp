#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t IV32[8]={0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const uint32_t K32[64]={
    0x428a2f98U,0x71374491U,0xb5c0fbcfU,0xe9b5dba5U,0x3956c25bU,0x59f111f1U,0x923f82a4U,0xab1c5ed5U,
    0xd807aa98U,0x12835b01U,0x243185beU,0x550c7dc3U,0x72be5d74U,0x80deb1feU,0x9bdc06a7U,0xc19bf174U,
    0xe49b69c1U,0xefbe4786U,0x0fc19dc6U,0x240ca1ccU,0x2de92c6fU,0x4a7484aaU,0x5cb0a9dcU,0x76f988daU,
    0x983e5152U,0xa831c66dU,0xb00327c8U,0xbf597fc7U,0xc6e00bf3U,0xd5a79147U,0x06ca6351U,0x14292967U,
    0x27b70a85U,0x2e1b2138U,0x4d2c6dfcU,0x53380d13U,0x650a7354U,0x766a0abbU,0x81c2c92eU,0x92722c85U,
    0xa2bfe8a1U,0xa81a664bU,0xc24b8b70U,0xc76c51a3U,0xd192e819U,0xd6990624U,0xf40e3585U,0x106aa070U,
    0x19a4c116U,0x1e376c08U,0x2748774cU,0x34b0bcb5U,0x391c0cb3U,0x4ed8aa4aU,0x5b9cca4fU,0x682e6ff3U,
    0x748f82eeU,0x78a5636fU,0x84c87814U,0x8cc70208U,0x90befffaU,0xa4506cebU,0xbef9a3f7U,0xc67178f2U
};
static inline uint32_t S0(uint32_t x){ return ror32(x,2)^ror32(x,13)^ror32(x,22); }
static inline uint32_t S1(uint32_t x){ return ror32(x,6)^ror32(x,11)^ror32(x,25); }
static inline uint32_t s0(uint32_t x){ return ror32(x,7)^ror32(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x){ return ror32(x,17)^ror32(x,19)^(x>>10); }
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^((~x)&z); }
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^(x&z)^(y&z); }
static inline void step32(uint32_t s[8], uint32_t k, uint32_t w){
    uint32_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+k+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}
static inline void sha256_hash(const uint32_t W_in[16], int nr, uint32_t H[8]){
    uint32_t W[64]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV32, 32);
    for(int i=0;i<nr;++i) step32(s, K32[i], W[i]);
    for(int i=0;i<8;++i) H[i]=s[i]+IV32[i];
}
static inline uint32_t peel32(const uint32_t W_in[16], int nr){
    uint32_t H[8]; sha256_hash(W_in, nr, H);
    uint32_t a=H[0]-IV32[0],b=H[1]-IV32[1],c=H[2]-IV32[2],d=H[3]-IV32[3];
    uint32_t e=H[4]-IV32[4],f=H[5]-IV32[5],g=H[6]-IV32[6],h=H[7]-IV32[7];
    uint32_t a_m4=e-(a-(S0(b)+Maj(b,c,d)));
    uint32_t a_m5=f-(b-(S0(c)+Maj(c,d,a_m4)));
    uint32_t a_m6=g-(c-(S0(d)+Maj(d,a_m4,a_m5)));
    return h-(d-(S0(a_m4)+Maj(a_m4,a_m5,a_m6)));
}
int main(){
    // Official FIPS 180-4 SHA-256("abc") KAT
    { uint32_t W[16]={0x61626380U,0,0,0,0,0,0,0,0,0,0,0,0,0,0,24}, H[8]; sha256_hash(W,64,H); assert(H[0]==0xba7816bfU && H[7]==0xf20015adU); }
    const uint32_t DELTA = 0x02880100U;
    const uint32_t Q1[9] = {0xcb35cc33U,0xcb8fde04U,0x7fa3e06cU,0x7dcc0500U,0x614b77a2U,0x4908bccdU,0xeabfc2ceU,0xbce96b21U,0x2616bb25U};
    const uint32_t Q2[9] = {0xcb35cc33U,0xcb8fde04U,0x7fa3e06cU,0x80540600U,0xae6f53a9U,0x4e250812U,0x8317e9c0U,0x02a37e15U,0x1bfedf16U};
    uint32_t ST1[8], ST2[8]; memcpy(ST1,IV32,32); memcpy(ST2,IV32,32);
    for(int i=0;i<9;++i){ step32(ST1,K32[i],Q1[i]); step32(ST2,K32[i],Q2[i]); }

    // 1. Fresh-seed confirmation of UNMODIFIED W[12..15] 32-STEP (50.0%!!) SHA-256 (N=2^27)!
    {
        uint64_t N=1ULL<<27; int64_t cnt[32]={0}; double ts=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t r = 0x35A32F54ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; r=splitmix64(r);
            int64_t lc[32]={0}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t A1[16], A2[16];
                for(int i=0;i<9;++i){ A1[i]=Q1[i]; A2[i]=Q2[i]; }
                for(int i=9;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
                uint32_t st1[8], st2[8]; memcpy(st1,ST1,32); memcpy(st2,ST2,32);
                for(int t=0;t<256;++t){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&DELTA)==DELTA) break; A1[9]=(uint32_t)splitmix64(r); }
                for(int i=9;i<=11;++i){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }
                uint32_t d = peel32(A1, 32) ^ peel32(A2, 32);
                for(int b=0;b<32;++b) lc[b]+=(d>>b)&1;
            }
            #pragma omp critical
            for(int b=0;b<32;++b) cnt[b]+=lc[b];
        }
        printf("=== FRESH CONFIRMATION: UNMODIFIED W[12..15] 32-STEP (50.0%%!!) SHA-256 a_25 (N=2^27, %.2fs) ===\n", omp_get_wtime()-ts);
        double bz=0, bc=0; int bb=-1, n6=0;
        for(int b=0;b<32;++b){ double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N); if(z>=6){ n6++; printf("  a_25.b%2d: corr=%+.7f (2^%.2f, %7.1f SIGMA!!)\n", b, cor, log2(fabs(cor)), z); } if(z>bz){ bz=z; bc=cor; bb=b; } }
        printf("  SUMMARY: %d/32 bits >= 6s | PEAK: a_25.b%d corr=%+.7f (2^%.2f, %.1f SIGMA!!)\n\n", n6, bb, bc, log2(fabs(bc)), bz);
    }

    // 2. HONEST <=Step-24 MESSAGE-SCHEDULE OPTIMIZATION ON W[15] (dW[15]==0!):
    // Notice W[22] = s1(W[20]) + W[15] + s0(W[7]) + W[6], AND dW[22] = 0x80000000 (MSB!) ->
    // s1(W[22]^MSB) ^ s1(W[22]) = s1(MSB) = (1<<14)|(1<<12)|(1<<21) = 0x00205000 (3 bits! ZERO CARRY!)
    // WAIT A SECOND!! Check dW[24] = (s1(W[22]+MSB) - s1(W[22])) + dW[8]!!
    // Because dW[8] = Q2[8]-Q1[8] = 0xf5e823f1 is FIXED, wait: s1(W[22]^MSB) - s1(W[22]) ONLY flips bits 12,14,21!
    // What about W[12..15] conditioning STRICTLY on Step 23 (t1_23, t2_23) & Step 24 (a_24, e_24) — NEVER peeking at Step 25+!
    // Test: fix A1[0..11], pick A1[12..14], sweep A1[15] to minimize hw(a_24^a'_24) + hw(e_24^e'_24) + hw(a_25^a'_25) [WAIT: a_25 is Step 24's output!]
    // Check 33-STEP (a_26 = Step 25 output, 1 full unobserved step + 7 more steps = 8 steps AFTER Step 24!!)
    {
        // First inspect exact active bits at steps 22, 23, 24, 25 on one pair!
        uint64_t r=0x35D1A6ULL; uint32_t A1[16], A2[16];
        for(int i=0;i<9;++i){ A1[i]=Q1[i]; A2[i]=Q2[i]; }
        for(int i=9;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
        uint32_t st1[8], st2[8]; memcpy(st1,ST1,32); memcpy(st2,ST2,32);
        for(int t=0;t<256;++t){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&DELTA)==DELTA) break; A1[9]=(uint32_t)splitmix64(r); }
        for(int i=9;i<=11;++i){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }
        uint32_t W1[28], W2[28]; for(int i=0;i<16;++i){ W1[i]=A1[i]; W2[i]=A2[i]; }
        for(int i=16;i<28;++i){ W1[i]=s1(W1[i-2])+W1[i-7]+s0(W1[i-15])+W1[i-16]; W2[i]=s1(W2[i-2])+W2[i-7]+s0(W2[i-15])+W2[i-16]; }
        uint32_t u1[8], u2[8]; memcpy(u1,st1,32); memcpy(u2,st2,32);
        printf("=== STEP-BY-STEP DIFF ANATOMY (Steps 21..26) ===\n");
        for(int i=12;i<26;++i){
            step32(u1,K32[i],W1[i]); step32(u2,K32[i],W2[i]);
            if(i>=21) printf("  after step %2d: dW[%2d]=%08x | da_%2d=%08x (hw=%2d) | de_%2d=%08x (hw=%2d)\n",
                             i, i, W2[i]-W1[i], i+1, u1[0]^u2[0], __builtin_popcount(u1[0]^u2[0]), i+1, u1[4]^u2[4], __builtin_popcount(u1[4]^u2[4]));
        }
    }
    return 0;
}
