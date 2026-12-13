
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
static inline uint32_t score_dw(uint32_t d){
    if(d==0U) return 0U;
    if(d==0x80000000U) return 1U;
    uint32_t nw = min(__builtin_popcount(d), __builtin_popcount((uint32_t)(0U-d)));
    if(nw==1U) return 2U + (31U - (uint32_t)__builtin_ctz(d));
    return 100U + nw;
}
struct Cand { uint32_t w7, m8; };
static const Cand CANDS[] = {{0x3c686f69U, 0x0d880100U}, {0x3c6c2f63U, 0x0d980100U}, {0x3ce86f49U, 0x02880100U}, {0x3c6c2f43U, 0x0d980100U}, {0x3c686f49U, 0x0d880100U}, {0x3cec2f43U, 0x02980100U}};
static const int NC = sizeof(CANDS)/sizeof(CANDS[0]);
int main(){
    const uint32_t P1[7]={0xcb35cc33U,0xcb8fde04U,0x7fa3e06cU,0x7dcc0500U,0x614b77a2U,0x4908bccdU,0xeabfcaceU};
    const uint32_t P2[7]={0xcb35cc33U,0xcb8fde04U,0x7fa3e06cU,0x80540600U,0xae6f53a9U,0x4e250812U,0x8317f1c0U};
    const uint32_t dW7 = 0x45ba0af4U;
    uint32_t B1[8], B2[8]; memcpy(B1,IV32,32); memcpy(B2,IV32,32);
    for(int i=0;i<7;++i){ step32(B1,K32[i],P1[i]); step32(B2,K32[i],P2[i]); }
    uint32_t bsc=999999U, bw7=0, bw8=0, bm8=0, bdw8=0, bdw23=0;
    for(int ci=0; ci<NC; ++ci){
        uint32_t ST1[8], ST2[8]; memcpy(ST1,B1,32); memcpy(ST2,B2,32);
        step32(ST1,K32[7],CANDS[ci].w7); step32(ST2,K32[7],CANDS[ci].w7+dW7);
        uint32_t M8 = CANDS[ci].m8;
        uint32_t b1_8=ST1[7]+S1(ST1[4])+Ch(ST1[4],ST1[5],ST1[6])+K32[8];
        uint32_t b2_8=ST2[7]+S1(ST2[4])+Ch(ST2[4],ST2[5],ST2[6])+K32[8];
        uint32_t dW8=b1_8-b2_8, base_e9=ST1[3]+b1_8;
        uint32_t lsc=999999U, lw8=0, ldw23=0;
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t lo=(uint64_t)tid*((1ULL<<32)/nt), hi=(tid==nt-1)?(1ULL<<32):(uint64_t)(tid+1)*((1ULL<<32)/nt);
            uint32_t tsc=999999U, tw8=0, tdw=0;
            for(uint64_t v=lo; v<hi; ++v){
                uint32_t w8=(uint32_t)v;
                if(((base_e9+w8)&M8)!=0) continue;
                uint32_t dw23=(s0(w8+dW8)-s0(w8))+dW7;
                uint32_t sc=score_dw(dw23);
                if(sc<tsc){ tsc=sc; tw8=w8; tdw=dw23; }
            }
            #pragma omp critical
            if(tsc<lsc){ lsc=tsc; lw8=tw8; ldw23=tdw; }
        }
        if(lsc < bsc){
            bsc=lsc; bw7=CANDS[ci].w7; bm8=M8; bw8=lw8; bdw8=dW8; bdw23=ldw23;
            printf("  [w7=%08x hw(M8)=%d] NEW BEST dW[23]=0x%08x (score=%u, naf_w=%u, W8=%08x)!!\n",
                   bw7, __builtin_popcount(bm8), bdw23, bsc, min(__builtin_popcount(bdw23), __builtin_popcount(0U-bdw23)), bw8);
        }
    }
    // Test winning candidate at 32 (50%), 33 (51.6%!!), 34 (53.1%!!) steps!
    uint32_t Q1[9]={P1[0],P1[1],P1[2],P1[3],P1[4],P1[5],P1[6],bw7,bw8};
    uint32_t Q2[9]={P2[0],P2[1],P2[2],P2[3],P2[4],P2[5],P2[6],bw7+dW7,bw8+bdw8};
    uint32_t ST1[8], ST2[8]; memcpy(ST1,IV32,32); memcpy(ST2,IV32,32);
    for(int i=0;i<9;++i){ step32(ST1,K32[i],Q1[i]); step32(ST2,K32[i],Q2[i]); }
    for(int nr : {32, 33, 34}){
        uint64_t N = (nr==32)?(1ULL<<24):(1ULL<<27);
        int64_t cnt[32]={0}; double ts=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t r=(0x38A33CFULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            r=splitmix64(r); int64_t lc[32]={0}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t A1[16], A2[16]; for(int i=0;i<9;++i){ A1[i]=Q1[i]; A2[i]=Q2[i]; }
                for(int i=9;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
                uint32_t st1[8], st2[8]; memcpy(st1,ST1,32); memcpy(st2,ST2,32);
                for(int t=0;t<512;++t){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&bm8)==bm8) break; A1[9]=(uint32_t)splitmix64(r); }
                for(int i=9;i<=11;++i){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }
                uint32_t d = peel32(A1, nr) ^ peel32(A2, nr);
                for(int b=0;b<32;++b) lc[b]+=(d>>b)&1;
            }
            #pragma omp critical
            for(int b=0;b<32;++b) cnt[b]+=lc[b];
        }
        double bz=0, bc=0; int bb=-1, n6=0;
        for(int b=0;b<32;++b){ double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N); if(z>=6) n6++; if(z>bz){ bz=z; bc=cor; bb=b; } }
        printf("  *** AMPLIFIED DEPTH-4 %d-STEP (%.1f%%!!) SHA-256 a_%d (N=2^%d, %.2fs): %2d/32 >=6s | BEST: b%2d corr=%+.7f (2^%.2f, %8.1f SIGMA!!) ***\n",
               nr, 100.0*nr/64.0, nr-7, (int)log2((double)N), omp_get_wtime()-ts, n6, bb, bc, log2(max(fabs(bc),1e-18)), bz);
    }
    return 0;
}
