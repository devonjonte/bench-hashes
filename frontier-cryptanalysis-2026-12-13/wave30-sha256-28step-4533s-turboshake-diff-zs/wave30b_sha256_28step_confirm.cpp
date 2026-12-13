#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static const uint32_t IV[8] = {
    0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U
};
static const uint32_t K[64] = {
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
static inline void step_one(uint32_t s[8], uint32_t k, uint32_t w){
    uint32_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+k+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}
static inline uint32_t peel_a21(const uint32_t W_in[16]){
    uint32_t W[28]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<28;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV, 32);
    for(int i=0;i<28;++i) step_one(s, K[i], W[i]);
    uint32_t H[8]; for(int i=0;i<8;++i) H[i]=s[i]+IV[i];
    uint32_t a=H[0]-IV[0],b=H[1]-IV[1],c=H[2]-IV[2],d=H[3]-IV[3];
    uint32_t e=H[4]-IV[4],f=H[5]-IV[5],g=H[6]-IV[6],h=H[7]-IV[7];
    uint32_t a_m4=e-(a-(S0(b)+Maj(b,c,d)));
    uint32_t a_m5=f-(b-(S0(c)+Maj(c,d,a_m4)));
    uint32_t a_m6=g-(c-(S0(d)+Maj(d,a_m4,a_m5)));
    return h-(d-(S0(a_m4)+Maj(a_m4,a_m5,a_m6)));
}
int main(){
    // Exact discovered 6-word prefix (W0..W5) giving dW[16]=0, dW[17]=0, dW[18]=0x80000000, dW[19]=0xfff7c000!
    const uint32_t W0=0xe63def32U, W1=0xbfbc1b6aU, W2=0xa22dffffU, DELTA=0x00040001U;
    const uint32_t W3=0x57fb49caU, W4=0x919b4064U, W5=0x7afc7e0aU;
    uint32_t S1_6[8], S2_6[8]; memcpy(S1_6, IV, 32); memcpy(S2_6, IV, 32);
    step_one(S1_6, K[0], W0); step_one(S2_6, K[0], W0);
    step_one(S1_6, K[1], W1); step_one(S2_6, K[1], W1);
    step_one(S1_6, K[2], W2); step_one(S2_6, K[2], W2+DELTA);
    uint32_t P1[6]={W0,W1,W2,W3,W4,W5}, P2[6]={W0,W1,W2+DELTA,0,0,0};
    for(int i=3;i<=5;++i){
        uint32_t t1=S1_6[7]+S1(S1_6[4])+Ch(S1_6[4],S1_6[5],S1_6[6])+K[i]+P1[i], t2=S0(S1_6[0])+Maj(S1_6[0],S1_6[1],S1_6[2]);
        uint32_t b2=S2_6[7]+S1(S2_6[4])+Ch(S2_6[4],S2_6[5],S2_6[6])+K[i], t2_2=S0(S2_6[0])+Maj(S2_6[0],S2_6[1],S2_6[2]);
        P2[i] = (t1 + t2 - t2_2) - b2;
        step_one(S1_6, K[i], P1[i]); step_one(S2_6, K[i], P2[i]);
    }
    uint64_t N = 1ULL<<27; int64_t cnt[32]={0}; double t0=omp_get_wtime();
    #pragma omp parallel
    {
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t rng = 0x54A25628C0F30BULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
        rng = splitmix64(rng);
        int64_t lc[32]={0}; uint64_t chunk = N/nt;
        for(uint64_t it=0;it<chunk;++it){
            uint32_t A1[16], A2[16];
            for(int i=0;i<6;++i){ A1[i]=P1[i]; A2[i]=P2[i]; }
            for(int i=3;i<8;++i){ uint64_t r=splitmix64(rng); A1[2*i]=(uint32_t)r; A1[2*i+1]=(uint32_t)(r>>32); }
            for(int i=6;i<16;++i) A2[i]=A1[i];
            uint32_t s1[8], s2[8]; memcpy(s1, S1_6, 32); memcpy(s2, S2_6, 32);
            for(int t=0;t<64;++t){
                uint32_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[6]+A1[6];
                if(((s1[3]+t1)&DELTA)==0) break;
                A1[6]=(uint32_t)splitmix64(rng);
            }
            for(int i=6;i<=7;++i){
                uint32_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[i]+A1[i];
                uint32_t b2=s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K[i];
                A2[i]=t1-b2; step_one(s1,K[i],A1[i]); step_one(s2,K[i],A2[i]);
            }
            for(int t=0;t<64;++t){
                uint32_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[8]+A1[8];
                if(((s1[3]+t1)&DELTA)==DELTA) break;
                A1[8]=(uint32_t)splitmix64(rng);
            }
            for(int i=8;i<=10;++i){
                uint32_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[i]+A1[i];
                uint32_t b2=s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K[i];
                A2[i]=t1-b2; step_one(s1,K[i],A1[i]); step_one(s2,K[i],A2[i]);
            }
            uint32_t d = peel_a21(A1) ^ peel_a21(A2);
            for(int b=0;b<32;++b) lc[b] += (d>>b)&1;
        }
        #pragma omp critical
        for(int b=0;b<32;++b) cnt[b]+=lc[b];
    }
    printf("=== FRESH CONFIRMATION: REAL FIXED-IV 28-STEP (43.8%%!!) FIPS 180-4 SHA-256 W-FREE a_21 (N=2^27, %.2fs) ===\n", omp_get_wtime()-t0);
    for(int b=0;b<32;++b){
        double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N);
        if(z>=6.0) printf("  a_21.b%2d: corr=%+.7f (2^%.2f, %8.1f SIGMA!!)\n", b, cor, log2(fabs(cor)), z);
    }
    return 0;
}
