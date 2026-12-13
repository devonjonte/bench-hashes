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
    const uint32_t DELTA=0x11200400U;
    const uint32_t Q1[9]={0xf8e51b66U,0x462d732fU,0xea381abdU,0xef621c8dU,0xa5ec374cU,0x6c4687a5U,0x7772137aU,0xa2699487U,0x103d0464U};
    const uint32_t Q2[9]={0xf8e51b66U,0x462d732fU,0xea381abdU,0x0082208dU,0x4aa11b10U,0xdc7b10ceU,0x82118fbeU,0xb9518c83U,0x8b6020b0U};
    uint32_t ST1[8], ST2[8]; memcpy(ST1,IV32,32); memcpy(ST2,IV32,32);
    for(int i=0;i<9;++i){ step32(ST1,K32[i],Q1[i]); step32(ST2,K32[i],Q2[i]); }
    auto gen = [&](uint64_t &r, uint32_t A1[16], uint32_t A2[16]){
        for(int i=0;i<9;++i){ A1[i]=Q1[i]; A2[i]=Q2[i]; }
        for(int i=9;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
        uint32_t st1[8], st2[8]; memcpy(st1,ST1,32); memcpy(st2,ST2,32);
        for(int t=0;t<256;++t){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&DELTA)==DELTA) break; A1[9]=(uint32_t)splitmix64(r); }
        for(int i=9;i<=11;++i){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }
    };

    // Fresh-seed N=2^28 confirmation of 32-STEP (50.0% OF FULL FIPS 180-4 SHA-256!!) + matched random-pair control!
    for(int mode = 0; mode < 2; ++mode){
        uint64_t N = (mode==0)?(1ULL<<28):(1ULL<<27);
        int64_t cnt[32]={0}; double ts=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t r=(mode==0 ? 0x54A3250C0F01ULL : 0x54A3250C7219ULL) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            r = splitmix64(r);
            int64_t lc[32]={0}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t A1[16], A2[16];
                if(mode==0){
                    gen(r, A1, A2);
                } else {
                    for(int i=0;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
                    A2[3] ^= 1U;
                }
                uint32_t d = peel32(A1, 32) ^ peel32(A2, 32);
                for(int b=0;b<32;++b) lc[b] += (d>>b)&1;
            }
            #pragma omp critical
            for(int b=0;b<32;++b) cnt[b]+=lc[b];
        }
        printf("\n=== %s: REAL FIXED-IV 32-STEP (50.0%% OF FULL!!) FIPS 180-4 SHA-256 a_25 (N=2^%d, %.2fs) ===\n",
               mode==0?"FRESH CONFIRMATION (DEPTH-3 22-ZERO-STEP)":"MATCHED RANDOM-PAIR CONTROL", (int)log2((double)N), omp_get_wtime()-ts);
        double bz=0; int bb=-1, n6=0;
        for(int b=0;b<32;++b){
            double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>=6.0){ n6++; printf("  a_25.b%2d: corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\n", b, cor, log2(fabs(cor)), z); }
            if(z>bz){ bz=z; bb=b; }
        }
        printf("  SUMMARY: %d/32 bits >= 6s | MAX: a_25.b%d (%.2f sigma)\n", n6, bb, bz);
    }
    return 0;
}
