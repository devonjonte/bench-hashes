#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static const uint64_t IV512[8] = {
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const uint64_t K512[32] = {
    0x428a2f98d728ae22ULL,0x7137449123ef65cdULL,0xb5c0fbcfec4d3b2fULL,0xe9b5dba58189dbbcULL,
    0x3956c25bf348b538ULL,0x59f111f1b605d019ULL,0x923f82a4af194f9bULL,0xab1c5ed5da6d8118ULL,
    0xd807aa98a3030242ULL,0x12835b0145706fbeULL,0x243185be4ee4b28cULL,0x550c7dc3d5ffb4e2ULL,
    0x72be5d74f27b896fULL,0x80deb1fe3b1696b1ULL,0x9bdc06a725c71235ULL,0xc19bf174cf692694ULL,
    0xe49b69c19ef14ad2ULL,0xefbe4786384f25e3ULL,0x0fc19dc68b8cd5b5ULL,0x240ca1cc77ac9c65ULL,
    0x2de92c6f592b0275ULL,0x4a7484aa6ea6e483ULL,0x5cb0a9dcbd41fbd4ULL,0x76f988da831153b5ULL,
    0x983e5152ee66dfabULL,0xa831c66d2db43210ULL,0xb00327c898fb213fULL,0xbf597fc7beef0ee4ULL,
    0xc6e00bf33da88fc2ULL,0xd5a79147930aa725ULL,0x06ca6351e003826fULL,0x142929670a0e6e70ULL
};
static inline uint64_t S0(uint64_t x){ return ror64(x,28)^ror64(x,34)^ror64(x,39); }
static inline uint64_t S1(uint64_t x){ return ror64(x,14)^ror64(x,18)^ror64(x,41); }
static inline uint64_t s0(uint64_t x){ return ror64(x,1)^ror64(x,8)^(x>>7); }
static inline uint64_t s1(uint64_t x){ return ror64(x,19)^ror64(x,61)^(x>>6); }
static inline uint64_t Ch(uint64_t x, uint64_t y, uint64_t z){ return (x&y)^((~x)&z); }
static inline uint64_t Maj(uint64_t x, uint64_t y, uint64_t z){ return (x&y)^(x&z)^(y&z); }
static inline void step64(uint64_t s[8], uint64_t k, uint64_t w){
    uint64_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+k+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}
static inline void gen_w2_sha512(uint64_t &rng, uint64_t W1[16], uint64_t W2[16]){
    const uint64_t diff = 1ULL << 63;
    for(int i=0;i<16;++i) W1[i]=splitmix64(rng);
    uint64_t s1[8], s2[8]; memcpy(s1, IV512, 64);
    step64(s1, K512[0], W1[0]);
    for(int t=0;t<16;++t){
        uint64_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K512[1]+W1[1], t2=S0(s1[0])+Maj(s1[0],s1[1],s1[2]);
        if((((t1+t2)^s1[0])&diff)==0 && (((s1[3]+t1)^s1[4])&diff)==0) break;
        W1[1]=splitmix64(rng);
    }
    step64(s1, K512[1], W1[1]);
    W1[2] &= ~diff;
    memcpy(W2, W1, 128); memcpy(s2, s1, 64);
    uint64_t a_2 = s1[0];
    W2[2] = W1[2] + diff;
    step64(s1, K512[2], W1[2]); step64(s2, K512[2], W2[2]);
    for(int t=0;t<16;++t){
        uint64_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K512[3]+W1[3], t2=S0(s1[0])+Maj(s1[0],s1[1],s1[2]);
        if((((t1+t2)^a_2)&diff)==0) break;
        W1[3]=splitmix64(rng);
    }
    {
        uint64_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K512[3]+W1[3], t2=S0(s1[0])+Maj(s1[0],s1[1],s1[2]);
        uint64_t t2_2=S0(s2[0])+Maj(s2[0],s2[1],s2[2]), base2=s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K512[3];
        W2[3] = (t1 + t2 - t2_2) - base2;
        step64(s1, K512[3], W1[3]); step64(s2, K512[3], W2[3]);
    }
    for(int t=0;t<16;++t){
        uint64_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K512[4]+W1[4], t2=S0(s1[0])+Maj(s1[0],s1[1],s1[2]);
        if((((t1+t2)^s1[0])&diff)==0) break;
        W1[4]=splitmix64(rng);
    }
    for(int i=4;i<=5;++i){
        uint64_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K512[i]+W1[i], t2=S0(s1[0])+Maj(s1[0],s1[1],s1[2]);
        uint64_t t2_2=S0(s2[0])+Maj(s2[0],s2[1],s2[2]), base2=s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K512[i];
        W2[i] = (t1 + t2 - t2_2) - base2;
        step64(s1, K512[i], W1[i]); step64(s2, K512[i], W2[i]);
    }
    for(int i=6;i<=7;++i){
        uint64_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K512[i]+W1[i];
        uint64_t base2=s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K512[i];
        W2[i] = t1 - base2;
        step64(s1, K512[i], W1[i]); step64(s2, K512[i], W2[i]);
    }
    for(int t=0;t<16;++t){
        uint64_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K512[8]+W1[8];
        if(((s1[3]+t1)&diff)!=0) break;
        W1[8]=splitmix64(rng);
    }
    for(int i=8;i<=10;++i){
        uint64_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K512[i]+W1[i];
        uint64_t base2=s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K512[i];
        W2[i] = t1 - base2;
        step64(s1, K512[i], W1[i]); step64(s2, K512[i], W2[i]);
    }
}
static inline uint64_t peel_a20(const uint64_t W_in[16]){
    uint64_t W[27]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<27;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint64_t s[8]; memcpy(s, IV512, 64);
    for(int i=0;i<27;++i) step64(s, K512[i], W[i]);
    uint64_t H[8]; for(int i=0;i<8;++i) H[i]=s[i]+IV512[i];
    uint64_t a=H[0]-IV512[0],b=H[1]-IV512[1],c=H[2]-IV512[2],d=H[3]-IV512[3];
    uint64_t e=H[4]-IV512[4],f=H[5]-IV512[5],g=H[6]-IV512[6],h=H[7]-IV512[7];
    uint64_t a_m4=e-(a-(S0(b)+Maj(b,c,d)));
    uint64_t a_m5=f-(b-(S0(c)+Maj(c,d,a_m4)));
    uint64_t a_m6=g-(c-(S0(d)+Maj(d,a_m4,a_m5)));
    return h-(d-(S0(a_m4)+Maj(a_m4,a_m5,a_m6)));
}
int main(){
    uint64_t N = 1ULL<<26;
    int64_t cnt[64]={0}; double t0=omp_get_wtime();
    #pragma omp parallel
    {
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t rng = 0x51227C0F29AULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
        rng = splitmix64(rng);
        int64_t lc[64]={0}; uint64_t chunk = N/nt;
        for(uint64_t it=0;it<chunk;++it){
            uint64_t W1[16], W2[16];
            gen_w2_sha512(rng, W1, W2);
            uint64_t d = peel_a20(W1) ^ peel_a20(W2);
            for(int b=0;b<64;++b) lc[b] += (d>>b)&1;
        }
        #pragma omp critical
        for(int b=0;b<64;++b) cnt[b]+=lc[b];
    }
    printf("=== FRESH CONFIRMATION: REAL FIXED-IV 27-STEP SHA-512 BLACK-BOX W-FREE a_20 (N=2^26, %.2fs) ===\n", omp_get_wtime()-t0);
    for(int b=0;b<64;++b){
        double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N);
        if(z>=6.0) printf("  a_20.b%2d: corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\n", b, cor, log2(fabs(cor)), z);
    }
    return 0;
}
