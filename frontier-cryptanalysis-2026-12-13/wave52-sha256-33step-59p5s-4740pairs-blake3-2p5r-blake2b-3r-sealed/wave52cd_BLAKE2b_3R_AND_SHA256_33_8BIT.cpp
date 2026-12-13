#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
// BLAKE2b
static const uint64_t B2B_IV[8]={
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const int SIG2B[3][16]={
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}
};
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}
static inline void b2b_3r(const uint64_t m[16], uint64_t out[8]){
    uint64_t v[16]; for(int i=0;i<8;++i){ v[i]=B2B_IV[i]; v[i+8]=B2B_IV[i]; }
    v[0]^=0x01010040ULL; v[12]^=128ULL; v[14]=~v[14];
    for(int r=0;r<3;++r){
        const int *s=SIG2B[r];
        G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]); G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]);
        G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]); G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]);
    }
    for(int i=0;i<8;++i) out[i]=B2B_IV[i]^((i==0)?0x01010040ULL:0ULL)^v[i]^v[i+8];
}
// SHA-256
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
static inline uint32_t peel_a_m7(const uint32_t H[8]){
    uint32_t a=H[0]-IV32[0],b=H[1]-IV32[1],c=H[2]-IV32[2],d=H[3]-IV32[3];
    uint32_t e=H[4]-IV32[4],f=H[5]-IV32[5],g=H[6]-IV32[6],h=H[7]-IV32[7];
    uint32_t a_m4=e-(a-(S0(b)+Maj(b,c,d)));
    uint32_t a_m5=f-(b-(S0(c)+Maj(c,d,a_m4)));
    uint32_t a_m6=g-(c-(S0(d)+Maj(d,a_m4,a_m5)));
    return h-(d-(S0(a_m4)+Maj(a_m4,a_m5,a_m6)));
}

int main(){
    // 1. WAVE 52C: EXHAUSTIVE 16 x 512 = 8,192 SINGLE-BIT FOLDED-DIGEST SCAN OF 3.0r RFC 7693 BLAKE2b (N=2^23)!
    printf("=== 1. WAVE 52C: EXHAUSTIVE 16 x 512 = 8,192 SINGLE-BIT FOLDED-DIGEST SCAN OF 3.0r BLAKE2b (N=2^23) ===\n");
    {
        uint64_t N=1ULL<<23; double bz=0, bc=0; int bmw=0, bk=0, n6=0;
        for(int mw=0; mw<16; ++mw){
            int64_t cnt[512]={0};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x52C3000ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                int64_t lc[512]={0};
                for(uint64_t it=0;it<N/nt;++it){
                    uint64_t m1[16], m2[16], o1[8], o2[8];
                    for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                    m2[mw]^=(1ULL<<63);
                    b2b_3r(m1,o1); b2b_3r(m2,o2);
                    for(int w=0;w<8;++w){ uint64_t d=o1[w]^o2[w]; for(int b=0;b<64;++b) lc[64*w+b]+=(d>>b)&1; }
                }
                #pragma omp critical
                for(int k=0;k<512;++k) cnt[k]+=lc[k];
            }
            for(int k=0;k<512;++k){
                double c=1.0-2.0*(double)cnt[k]/N, z=fabs(c)*sqrt((double)N);
                if(z>=6.0) n6++;
                if(z>bz){ bz=z; bc=c; bmw=mw; bk=k; }
            }
        }
        printf("  3.0r FOLDED BLAKE2b (8,192 single-bit tests, N=2^23): hits>=6s=%d | PEAK m[%2d].b63 H[%d].b%02d corr=%+.6f (%5.1f SIGMA!)\n",
               n6, bmw, bk/64, bk%64, bc, bz);
    }

    // 2. WAVE 52D: 8-BIT W[12..15] CONDITIONING ON 33/64-STEP (51.6%!) REAL FIXED-IV SHA-256 (EXACT STEP-23 + STEP-24 ZERO-CARRY!)
    printf("\n=== 2. WAVE 52D: DEEPER W[12..15] CONDITIONING ON 33/64-STEP (51.6%%!) REAL FIXED-IV SHA-256 ===\n");
    {
        const uint32_t Q1[9]={0x3869349bU,0xea7c8130U,0x4ea18232U,0x6bed576bU,0x90524510U,0x31c2f77fU,0x06902e9aU,0x3ee03404U,0x160b24ceU};
        const uint32_t Q2[9]={0x3869349bU,0xea7c8130U,0x4ea18232U,0x6c019773U,0x5a9d26f0U,0x1845c004U,0x90fc3f22U,0x090d041cU,0x9fb115edU};
        uint32_t ST1[8], ST2[8]; memcpy(ST1,IV32,32); memcpy(ST2,IV32,32);
        for(int i=0;i<8;++i){ step32(ST1,K32[i],Q1[i]); step32(ST2,K32[i],Q2[i]); }
        uint32_t M8 = ST1[4] ^ ST2[4];
        step32(ST1,K32[8],Q1[8]); step32(ST2,K32[8],Q2[8]);
        uint32_t P1[12], P2[12]; for(int i=0;i<9;++i){ P1[i]=Q1[i]; P2[i]=Q2[i]; }
        uint64_t r0=0x47A001ULL; for(int i=9;i<12;++i) P1[i]=P2[i]=(uint32_t)splitmix64(r0);
        for(int t=0;t<4096;++t){ uint32_t t1=ST1[7]+S1(ST1[4])+Ch(ST1[4],ST1[5],ST1[6])+K32[9]+P1[9]; if(((ST1[3]+t1)&M8)==M8) break; P1[9]=(uint32_t)splitmix64(r0); }
        for(int i=9;i<=11;++i){ uint32_t t1=ST1[7]+S1(ST1[4])+Ch(ST1[4],ST1[5],ST1[6])+K32[i]+P1[i], b2=ST2[7]+S1(ST2[4])+Ch(ST2[4],ST2[5],ST2[6])+K32[i]; P2[i]=t1-b2; step32(ST1,K32[i],P1[i]); step32(ST2,K32[i],P2[i]); }
        assert(memcmp(ST1,ST2,32)==0);

        // Remember dW23 = 0x40, S0(0x40) = {b4, b25, b16}, S1(0x40) = {b0, b27, b13}!
        // Condition 1 (4b, Wave 47A -> 53.0s): zero carry on a24,e24 + zero Ch24,Maj24 -> exact da24=de24=0x40, dS1=S1(0x40), dS0=S0(0x40)!
        // Condition 2 (+3b -> 7b total, leaves 2^121 valid pairs!): ALSO require exact ZERO carry on S1(e24^2)-S1(e24^1) = +S1(0x40) & S0(a24^2)-S0(a24^1) = +S0(0x40)
        //   i.e., (S1(e24_1) & S1(0x40)) == 0 AND (S0(a24_1) & S0(0x40)) == 0 -> fixes exact modular Δt1_24 AND Δt2_24 to CONSTANT!!
        uint32_t S0_40 = S0(0x40U), S1_40 = S1(0x40U);
        uint64_t N = 1ULL<<24;
        for(int nr : {33, 34}){
            int64_t cnt[32]={0}; double ts=omp_get_wtime();
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t r=(0x52D3300ULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; r=splitmix64(r);
                int64_t lc[32]={0};
                for(uint64_t it=0; it<N/nt; ){
                    uint32_t A1[16], A2[16], W1[25], W2[25];
                    for(int i=0;i<12;++i){ A1[i]=P1[i]; A2[i]=P2[i]; W1[i]=P1[i]; W2[i]=P2[i]; }
                    for(int i=12;i<16;++i) A1[i]=A2[i]=W1[i]=W2[i]=(uint32_t)splitmix64(r);
                    for(int i=16;i<24;++i){ W1[i]=s1(W1[i-2])+W1[i-7]+s0(W1[i-15])+W1[i-16]; W2[i]=s1(W2[i-2])+W2[i-7]+s0(W2[i-15])+W2[i-16]; }
                    uint32_t f1[8], f2[8]; memcpy(f1,ST1,32); memcpy(f2,ST2,32);
                    for(int i=12;i<24;++i){ step32(f1,K32[i],W1[i]); step32(f2,K32[i],W2[i]); }
                    if(((f1[0]^f2[0])!=0x40U) || ((f1[4]^f2[4])!=0x40U)) continue;
                    if(((f1[5]^f1[6])&0x40U) || ((f1[1]^f1[2])&0x40U)) continue;
                    // +6b exact S0/S1 sign-lock at Step 24 (leaves 2^118 valid pairs!):
                    if((S1(f1[4]) & S1_40) != 0 || (S0(f1[0]) & S0_40) != 0) continue;
                    uint32_t H1[8], H2[8]; sha256_hash(A1, nr, H1); sha256_hash(A2, nr, H2);
                    uint32_t da = peel_a_m7(H1) ^ peel_a_m7(H2);
                    for(int b=0;b<32;++b) lc[b]+=(da>>b)&1;
                    ++it;
                }
                #pragma omp critical
                for(int b=0;b<32;++b) cnt[b]+=lc[b];
            }
            double bz=0, bc=0; int bb=0, n6=0;
            for(int b=0;b<32;++b){ double c=1.0-2.0*(double)cnt[b]/N, z=fabs(c)*sqrt((double)N); if(z>=6.0) n6++; if(z>bz){ bz=z; bc=c; bb=b; } }
            printf("  10-bit S0/S1-locked W[12..15] | %d-STEP (%.1f%%!) SHA-256 (N=2^24, %.2fs): bits>=6s=%2d/32 | PEAK a_%d.b%02d = %+.6f (2^%.2f, %7.1f SIGMA!!)\n",
                   nr, 100.0*nr/64.0, omp_get_wtime()-ts, n6, nr-7, bb, bc, log2(max(fabs(bc),1e-18)), bz);
            fflush(stdout);
        }
    }
    return 0;
}
