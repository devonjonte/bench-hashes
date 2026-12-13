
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
static inline uint32_t naf32(uint32_t d){ return min(__builtin_popcount(d), __builtin_popcount((uint32_t)(0U-d))); }

int main(){
    // 1. Official FIPS 180-4 SHA-256("abc") KAT
    { uint32_t W[16]={0x61626380U,0,0,0,0,0,0,0,0,0,0,0,0,0,0,24}, H[8]; sha256_hash(W,64,H); assert(H[0]==0xba7816bfU && H[7]==0xf20015adU); printf("OFFICIAL FIPS 180-4 SHA-256('abc') KAT PASSED!\n"); }

    // Depth-3 winning tuple:
    const uint32_t W0=0xf8e51b66U, W1=0x462d732fU, W2=0xea381abdU, W3=0xef621c8dU, DELTA=0x11200400U;
    const uint32_t W4=0xa5ec374cU, dW4=0xa4b4e3c4U, W5=0x6c4687a5U, dW5=0x70348929U, W6=0x7772137aU, dW6=0x0a9f7c44U;
    uint32_t P1[8]={W0,W1,W2,W3,W4,W5,W6,0}, P2[8]={W0,W1,W2,W3+DELTA,W4+dW4,W5+dW5,W6+dW6,0};
    uint32_t ST1[8], ST2[8]; memcpy(ST1, IV32, 32); memcpy(ST2, IV32, 32);
    for(int i=0;i<7;++i){ step32(ST1,K32[i],P1[i]); step32(ST2,K32[i],P2[i]); }
    // Exhaustive 2^32 W[7] sweep to minimize dW[22] = (s0(w7+dW7)-s0(w7)) + dW6, while enforcing ((e_8)&DELTA)==0!
    uint32_t b1_7=ST1[7]+S1(ST1[4])+Ch(ST1[4],ST1[5],ST1[6])+K32[7];
    uint32_t b2_7=ST2[7]+S1(ST2[4])+Ch(ST2[4],ST2[5],ST2[6])+K32[7];
    uint32_t dW7 = b1_7 - b2_7;
    uint32_t base_e8 = ST1[3] + b1_7;
    uint32_t G7=0, bw22=99, bdw22=0xffffffffU;
    #pragma omp parallel
    {
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t lo=(uint64_t)tid*((1ULL<<32)/nt), hi=(tid==nt-1)?(1ULL<<32):(uint64_t)(tid+1)*((1ULL<<32)/nt);
        uint32_t lnw=99, ldw=0xffffffffU, lw7=0;
        for(uint64_t v=lo; v<hi; ++v){
            uint32_t w7=(uint32_t)v;
            if(((base_e8 + w7) & DELTA) != 0) continue;
            uint32_t dw22 = (s0(w7+dW7) - s0(w7)) + dW6;
            uint32_t nw = (dw22==0U)?0U:((dw22==0x80000000U)?1U:(naf32(dw22)+1U));
            if(nw < lnw){ lnw=nw; ldw=dw22; lw7=w7; }
        }
        #pragma omp critical
        if(lnw < bw22){ bw22=lnw; bdw22=ldw; G7=lw7; }
    }
    P1[7]=G7; P2[7]=G7+dW7;
    step32(ST1,K32[7],P1[7]); step32(ST2,K32[7],P2[7]);
    printf("EXHAUSTIVE W7 SWEEP: W7=%08x dW7=%08x -> EXACT dW[22]=0x%08x (naf_w=%u!)\n", G7, dW7, bdw22, naf32(bdw22));

    // Also exhaustively sweep W8 to minimize dW[23] = (s0(w8+dW8)-s0(w8)) + dW7 while enforcing ((e_9)&DELTA)==0!
    uint32_t b1_8=ST1[7]+S1(ST1[4])+Ch(ST1[4],ST1[5],ST1[6])+K32[8];
    uint32_t b2_8=ST2[7]+S1(ST2[4])+Ch(ST2[4],ST2[5],ST2[6])+K32[8];
    uint32_t dW8 = b1_8 - b2_8;
    uint32_t base_e9 = ST1[3] + b1_8;
    uint32_t G8=0, bw23=99, bdw23=0xffffffffU;
    #pragma omp parallel
    {
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t lo=(uint64_t)tid*((1ULL<<32)/nt), hi=(tid==nt-1)?(1ULL<<32):(uint64_t)(tid+1)*((1ULL<<32)/nt);
        uint32_t lnw=99, ldw=0xffffffffU, lw8=0;
        for(uint64_t v=lo; v<hi; ++v){
            uint32_t w8=(uint32_t)v;
            if(((base_e9 + w8) & DELTA) != 0) continue;
            uint32_t dw23 = (s0(w8+dW8) - s0(w8)) + dW7;
            uint32_t nw = (dw23==0U)?0U:((dw23==0x80000000U)?1U:(naf32(dw23)+1U));
            if(nw < lnw){ lnw=nw; ldw=dw23; lw8=w8; }
        }
        #pragma omp critical
        if(lnw < bw23){ bw23=lnw; bdw23=ldw; G8=lw8; }
    }
    uint32_t Q1[9]={W0,W1,W2,W3,W4,W5,W6,G7,G8}, Q2[9]={W0,W1,W2,W3+DELTA,W4+dW4,W5+dW5,W6+dW6,G7+dW7,G8+dW8};
    step32(ST1,K32[8],Q1[8]); step32(ST2,K32[8],Q2[8]);
    printf("EXHAUSTIVE W8 SWEEP: W8=%08x dW8=%08x -> EXACT dW[23]=0x%08x (naf_w=%u!)\n", G8, dW8, bdw23, naf32(bdw23));

    auto gen = [&](uint64_t &r, uint32_t A1[16], uint32_t A2[16]){
        for(int i=0;i<9;++i){ A1[i]=Q1[i]; A2[i]=Q2[i]; }
        for(int i=9;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
        uint32_t st1[8], st2[8]; memcpy(st1,ST1,32); memcpy(st2,ST2,32);
        for(int t=0;t<256;++t){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&DELTA)==DELTA) break; A1[9]=(uint32_t)splitmix64(r); }
        for(int i=9;i<=11;++i){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }
    };

    // Print message schedule diffs dW[16..24] and verify FULL 256-bit collisions!
    {
        uint64_t r=0xC01122ULL; uint32_t A1[16], A2[16], H1[8], H2[8];
        gen(r, A1, A2);
        uint32_t X1[32], X2[32]; for(int i=0;i<16;++i){ X1[i]=A1[i]; X2[i]=A2[i]; }
        for(int i=16;i<26;++i){ X1[i]=s1(X1[i-2])+X1[i-7]+s0(X1[i-15])+X1[i-16]; X2[i]=s1(X2[i-2])+X2[i-7]+s0(X2[i-15])+X2[i-16]; }
        printf("Message schedule diffs dW[16..24]:");
        for(int i=16;i<=24;++i) printf(" [%d]=%08x", i, X2[i]-X1[i]);
        printf("\n");
        sha256_hash(A1, 22, H1); sha256_hash(A2, 22, H2);
        assert(memcmp(A1, A2, 64) != 0 && memcmp(H1, H2, 32) == 0);
        printf("\n*** CONCRETE VERIFIED 22-STEP (34.4%%!!) REAL FIXED-IV FIPS 180-4 SHA-256 FULL 256-BIT COLLISION (O(1), 2^220 FAMILY!!) ***\n");
        printf("  M1 ="); for(int i=0;i<16;++i) printf(" %08x", A1[i]); printf("\n");
        printf("  M2 ="); for(int i=0;i<16;++i) printf(" %08x", A2[i]); printf("\n");
        printf("  H22="); for(int i=0;i<8;++i)  printf("%08x", H1[i]); printf(" (EXACT 256-BIT MATCH!!)\n");
    }
    int c22=0, c23=0; uint64_t cr=0x33C22ULL;
    for(int it=0;it<1000;++it){
        uint32_t A1[16], A2[16], H1[8], H2[8]; gen(cr, A1, A2);
        sha256_hash(A1,22,H1); sha256_hash(A2,22,H2); if(memcmp(H1,H2,32)==0) c22++;
        sha256_hash(A1,23,H1); sha256_hash(A2,23,H2); if(memcmp(H1,H2,32)==0) c23++;
    }
    printf("CAUSAL FULL-256b COLLISIONS (/1000): 22-step=%d | 23-step=%d\n\n", c22, c23);

    for(int nr : {30, 31, 32, 33, 34}){
        uint64_t N = (nr<=32)?(1ULL<<24):(1ULL<<26);
        int64_t cnt[32]={0}; double ts=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t r=(0x33C3250ULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            r = splitmix64(r);
            int64_t lc[32]={0}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t A1[16], A2[16]; gen(r, A1, A2);
                uint32_t d = peel32(A1, nr) ^ peel32(A2, nr);
                for(int b=0;b<32;++b) lc[b] += (d>>b)&1;
            }
            #pragma omp critical
            for(int b=0;b<32;++b) cnt[b]+=lc[b];
        }
        double bz=0, bc=0; int bb=-1, n6=0;
        for(int b=0;b<32;++b){ double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N); if(z>=6) n6++; if(z>bz){ bz=z; bc=cor; bb=b; } }
        printf("*** REAL FIXED-IV %d-STEP (%.1f%%!!) FIPS 180-4 SHA-256 a_%d (N=2^%d, %.2fs): %2d/32 >=6s | BEST: b%2d corr=%+.7f (2^%.2f, %8.1f SIGMA!!) ***\n",
               nr, 100.0*nr/64.0, nr-7, (int)log2((double)N), omp_get_wtime()-ts, n6, bb, bc, log2(max(fabs(bc),1e-18)), bz);
    }
    return 0;
}
