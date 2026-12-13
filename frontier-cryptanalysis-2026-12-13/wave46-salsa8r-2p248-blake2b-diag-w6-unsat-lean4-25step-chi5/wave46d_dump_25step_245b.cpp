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
int main(){
    const uint32_t Q1[9]={0x3869349bU,0xea7c8130U,0x4ea18232U,0x6bed576bU,0x90524510U,0x31c2f77fU,0x06902e9aU,0x3ee03404U,0x160b24ceU};
    const uint32_t Q2[9]={0x3869349bU,0xea7c8130U,0x4ea18232U,0x6c019773U,0x5a9d26f0U,0x1845c004U,0x90fc3f22U,0x090d041cU,0x9fb115edU};
    uint32_t ST1[8], ST2[8]; memcpy(ST1,IV32,32); memcpy(ST2,IV32,32);
    for(int i=0;i<8;++i){ step32(ST1,K32[i],Q1[i]); step32(ST2,K32[i],Q2[i]); }
    uint32_t M8 = ST1[4] ^ ST2[4];
    step32(ST1,K32[8],Q1[8]); step32(ST2,K32[8],Q2[8]);
    int best_hw = 999; uint32_t BM1[16], BM2[16], BH1[8], BH2[8]; uint64_t N = 1ULL<<25;
    #pragma omp parallel
    {
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t r=(0x44D2500ULL ^ (25ULL<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; r=splitmix64(r);
        int lb=999; uint32_t lm1[16], lm2[16], lh1[8], lh2[8];
        for(uint64_t it=0; it<N/nt; ++it){
            uint32_t A1[16], A2[16], H1[8], H2[8];
            for(int i=0;i<9;++i){ A1[i]=Q1[i]; A2[i]=Q2[i]; }
            for(int i=9;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
            uint32_t st1[8], st2[8]; memcpy(st1,ST1,32); memcpy(st2,ST2,32);
            for(int t=0;t<4096;++t){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&M8)==M8) break; A1[9]=(uint32_t)splitmix64(r); }
            for(int i=9;i<=11;++i){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }
            sha256_hash(A1, 25, H1); sha256_hash(A2, 25, H2);
            int hw=0; for(int i=0;i<8;++i) hw+=__builtin_popcount(H1[i]^H2[i]);
            if(hw < lb){ lb=hw; memcpy(lm1,A1,64); memcpy(lm2,A2,64); memcpy(lh1,H1,32); memcpy(lh2,H2,32); }
        }
        #pragma omp critical
        if(lb < best_hw){ best_hw=lb; memcpy(BM1,lm1,64); memcpy(BM2,lm2,64); memcpy(BH1,lh1,32); memcpy(BH2,lh2,32); }
    }
    printf("BEST 25-STEP SHA-256 NEAR-COLLISION (N=2^26): hw=%d/256 (%d/256 MATCHING BITS!!)\n", best_hw, 256-best_hw);
    printf("M1 = ["); for(int i=0;i<16;++i) printf("0x%08x%s", BM1[i], i<15?", ":""); printf("]\n");
    printf("M2 = ["); for(int i=0;i<16;++i) printf("0x%08x%s", BM2[i], i<15?", ":""); printf("]\n");
    printf("dH = ["); for(int i=0;i<8;++i)  printf("0x%08x%s", BH1[i]^BH2[i], i<7?", ":""); printf("]\n");
    return 0;
}
