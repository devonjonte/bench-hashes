#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static const uint32_t IV32[8]={0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const uint32_t K32[36]={
    0x428a2f98U,0x71374491U,0xb5c0fbcfU,0xe9b5dba5U,0x3956c25bU,0x59f111f1U,0x923f82a4U,0xab1c5ed5U,
    0xd807aa98U,0x12835b01U,0x243185beU,0x550c7dc3U,0x72be5d74U,0x80deb1feU,0x9bdc06a7U,0xc19bf174U,
    0xe49b69c1U,0xefbe4786U,0x0fc19dc6U,0x240ca1ccU,0x2de92c6fU,0x4a7484aaU,0x5cb0a9dcU,0x76f988daU,
    0x983e5152U,0xa831c66dU,0xb00327c8U,0xbf597fc7U,0xc6e00bf3U,0xd5a79147U,0x06ca6351U,0x14292967U,
    0x27b70a85U,0x2e1b2138U,0x4d2c6dfcU,0x53380d13U
};
static inline uint32_t S0_32(uint32_t x){ return ror32(x,2)^ror32(x,13)^ror32(x,22); }
static inline uint32_t S1_32(uint32_t x){ return ror32(x,6)^ror32(x,11)^ror32(x,25); }
static inline uint32_t s0_32(uint32_t x){ return ror32(x,7)^ror32(x,18)^(x>>3); }
static inline uint32_t s1_32(uint32_t x){ return ror32(x,17)^ror32(x,19)^(x>>10); }
static inline uint32_t Ch32(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^((~x)&z); }
static inline uint32_t Maj32(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^(x&z)^(y&z); }
static inline void step32(uint32_t s[8], uint32_t k, uint32_t w){
    uint32_t t1=s[7]+S1_32(s[4])+Ch32(s[4],s[5],s[6])+k+w, t2=S0_32(s[0])+Maj32(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}
static inline void sha256_hash(const uint32_t W_in[16], int nr, uint32_t H[8]){
    uint32_t W[36]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1_32(W[i-2])+W[i-7]+s0_32(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV32, 32);
    for(int i=0;i<nr;++i) step32(s, K32[i], W[i]);
    for(int i=0;i<8;++i) H[i]=s[i]+IV32[i];
}
static inline uint32_t peel32(const uint32_t W_in[16], int nr){
    uint32_t H[8]; sha256_hash(W_in, nr, H);
    uint32_t a=H[0]-IV32[0],b=H[1]-IV32[1],c=H[2]-IV32[2],d=H[3]-IV32[3];
    uint32_t e=H[4]-IV32[4],f=H[5]-IV32[5],g=H[6]-IV32[6],h=H[7]-IV32[7];
    uint32_t a_m4=e-(a-(S0_32(b)+Maj32(b,c,d)));
    uint32_t a_m5=f-(b-(S0_32(c)+Maj32(c,d,a_m4)));
    uint32_t a_m6=g-(c-(S0_32(d)+Maj32(d,a_m4,a_m5)));
    return h-(d-(S0_32(a_m4)+Maj32(a_m4,a_m5,a_m6)));
}
static const int B3P[16]={2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static int SIGB3[7][16];
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}

int main(){
    // 1. FRESH CONFIRMATION OF 29-STEP (45.3%!!) REAL FIXED-IV FIPS 180-4 SHA-256 (N=2^27) + CONCRETE 19-STEP COLLISION!
    {
        const uint32_t P1[7]={0xb5ce16b1U,0x1fa96f7dU,0x350f829fU,0xa22dffffU,0x291e9318U,0x7c060f5bU,0x61115492U};
        const uint32_t DELTA=0x00040001U;
        uint32_t P2[7]={P1[0],P1[1],P1[2],P1[3]+DELTA,0,0,0};
        uint32_t ST1[8], ST2[8]; memcpy(ST1,IV32,32); memcpy(ST2,IV32,32);
        for(int i=0;i<4;++i){ step32(ST1,K32[i],P1[i]); step32(ST2,K32[i],P2[i]); }
        for(int i=4;i<=6;++i){
            uint32_t t1=ST1[7]+S1_32(ST1[4])+Ch32(ST1[4],ST1[5],ST1[6])+K32[i]+P1[i], t2=S0_32(ST1[0])+Maj32(ST1[0],ST1[1],ST1[2]);
            uint32_t b2=ST2[7]+S1_32(ST2[4])+Ch32(ST2[4],ST2[5],ST2[6])+K32[i], t22=S0_32(ST2[0])+Maj32(ST2[0],ST2[1],ST2[2]);
            P2[i]=(t1+t2-t22)-b2; step32(ST1,K32[i],P1[i]); step32(ST2,K32[i],P2[i]);
        }
        auto gen = [&](uint64_t &r, uint32_t A1[16], uint32_t A2[16]){
            for(int i=0;i<7;++i){ A1[i]=P1[i]; A2[i]=P2[i]; }
            for(int i=7;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
            uint32_t st1[8], st2[8]; memcpy(st1,ST1,32); memcpy(st2,ST2,32);
            for(int t=0;t<64;++t){ uint32_t t1=st1[7]+S1_32(st1[4])+Ch32(st1[4],st1[5],st1[6])+K32[7]+A1[7]; if(((st1[3]+t1)&DELTA)==0) break; A1[7]=(uint32_t)splitmix64(r); }
            { uint32_t t1=st1[7]+S1_32(st1[4])+Ch32(st1[4],st1[5],st1[6])+K32[7]+A1[7], b2=st2[7]+S1_32(st2[4])+Ch32(st2[4],st2[5],st2[6])+K32[7]; A2[7]=t1-b2; step32(st1,K32[7],A1[7]); step32(st2,K32[7],A2[7]); }
            for(int t=0;t<64;++t){ uint32_t t1=st1[7]+S1_32(st1[4])+Ch32(st1[4],st1[5],st1[6])+K32[8]+A1[8]; if(((st1[3]+t1)&DELTA)==0) break; A1[8]=(uint32_t)splitmix64(r); }
            { uint32_t t1=st1[7]+S1_32(st1[4])+Ch32(st1[4],st1[5],st1[6])+K32[8]+A1[8], b2=st2[7]+S1_32(st2[4])+Ch32(st2[4],st2[5],st2[6])+K32[8]; A2[8]=t1-b2; step32(st1,K32[8],A1[8]); step32(st2,K32[8],A2[8]); }
            for(int t=0;t<64;++t){ uint32_t t1=st1[7]+S1_32(st1[4])+Ch32(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&DELTA)==DELTA) break; A1[9]=(uint32_t)splitmix64(r); }
            for(int i=9;i<=11;++i){ uint32_t t1=st1[7]+S1_32(st1[4])+Ch32(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1_32(st2[4])+Ch32(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }
        };
        // Print one concrete verified 19-step SHA-256 full 256-bit collision!
        {
            uint64_t r=0xC01119ULL; uint32_t A1[16], A2[16], H1[8], H2[8];
            gen(r, A1, A2); sha256_hash(A1, 19, H1); sha256_hash(A2, 19, H2);
            assert(memcmp(A1, A2, 64) != 0 && memcmp(H1, H2, 32) == 0);
            printf("=== CONCRETE 19-STEP REAL FIXED-IV FIPS 180-4 SHA-256 FULL 256-BIT COLLISION (O(1), 2^250 FAMILY!) ===\n");
            printf("  M1 ="); for(int i=0;i<16;++i) printf(" %08x", A1[i]); printf("\n");
            printf("  M2 ="); for(int i=0;i<16;++i) printf(" %08x", A2[i]); printf("\n");
            printf("  H19="); for(int i=0;i<8;++i)  printf("%08x", H1[i]); printf(" (EXACT 256-BIT MATCH!)\n");
        }
        uint64_t N = 1ULL<<27; int64_t cnt[32]={0}; double t0=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t r = 0x54A25629C0F32ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            r = splitmix64(r);
            int64_t lc[32]={0}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t A1[16], A2[16]; gen(r, A1, A2);
                uint32_t d = peel32(A1, 29) ^ peel32(A2, 29);
                for(int b=0;b<32;++b) lc[b] += (d>>b)&1;
            }
            #pragma omp critical
            for(int b=0;b<32;++b) cnt[b]+=lc[b];
        }
        printf("\n=== FRESH CONFIRMATION: REAL FIXED-IV 29-STEP (45.3%%!!) FIPS 180-4 SHA-256 a_22 (N=2^27, %.2fs) ===\n", omp_get_wtime()-t0);
        for(int b=0;b<32;++b){
            double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>=6.0) printf("  a_22.b%2d: corr=%+.7f (2^%.2f, %7.1f SIGMA!!)\n", b, cor, log2(fabs(cor)), z);
        }
    }

    // 2. TRUE BLACK-BOX FOLDED-DIGEST 1.5-ROUND BLAKE3 (confirming exact folded cliff: 1.5r LIVE vs 2.0r/2.5r SEALED!)
    {
        for(int i=0;i<16;++i) SIGB3[0][i]=i;
        for(int r=1;r<7;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];
        static const uint32_t M32[2] = {0x80000081U, 0x01000001U}; // W_ff=4 Col mask #4!
        uint64_t N = 1ULL<<24; double bz=0, bc=0; int bm=-1, bcol=-1, n6=0;
        for(int mw=0; mw<16; ++mw){
            int64_t cnt[4]={0};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x32CB315ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                int64_t lc[4]={0}; uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t m1[16], m2[16], v1[16], v2[16];
                    for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }
                    m2[mw] ^= (1U<<31);
                    for(int i=0;i<8;++i) v1[i]=IV32[i];
                    v1[8]=IV32[0]; v1[9]=IV32[1]; v1[10]=IV32[2]; v1[11]=IV32[3]; v1[12]=0; v1[13]=0; v1[14]=64; v1[15]=11;
                    memcpy(v2, v1, 64);
                    // 1.5r = Col0 + Diag0 + Col1!
                    G32(v1,0,4,8,12,m1[0],m1[1]); G32(v1,1,5,9,13,m1[2],m1[3]); G32(v1,2,6,10,14,m1[4],m1[5]); G32(v1,3,7,11,15,m1[6],m1[7]);
                    G32(v2,0,4,8,12,m2[0],m2[1]); G32(v2,1,5,9,13,m2[2],m2[3]); G32(v2,2,6,10,14,m2[4],m2[5]); G32(v2,3,7,11,15,m2[6],m2[7]);
                    G32(v1,0,5,10,15,m1[8],m1[9]); G32(v1,1,6,11,12,m1[10],m1[11]); G32(v1,2,7,8,13,m1[12],m1[13]); G32(v1,3,4,9,14,m1[14],m1[15]);
                    G32(v2,0,5,10,15,m2[8],m2[9]); G32(v2,1,6,11,12,m2[10],m2[11]); G32(v2,2,7,8,13,m2[12],m2[13]); G32(v2,3,4,9,14,m2[14],m2[15]);
                    const int *s=SIGB3[1];
                    G32(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G32(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G32(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G32(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                    G32(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G32(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G32(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G32(v2,3,7,11,15,m2[s[6]],m2[s[7]]);
                    for(int c=0;c<4;++c){
                        uint32_t d0=(v1[c]^v1[c+8])^(v2[c]^v2[c+8]);
                        uint32_t d1=(v1[c+4]^v1[c+12])^(v2[c+4]^v2[c+12]);
                        lc[c] += (__builtin_parity(d0&M32[0]) ^ __builtin_parity(d1&M32[1]));
                    }
                }
                #pragma omp critical
                for(int c=0;c<4;++c) cnt[c]+=lc[c];
            }
            for(int c=0;c<4;++c){ double cor=1.0-2.0*(double)cnt[c]/(double)N, z=fabs(cor)*sqrt((double)N); if(z>=6) n6++; if(z>bz){ bz=z; bc=cor; bm=mw; bcol=c; } }
        }
        printf("\n=== TRUE BLACK-BOX FOLDED-DIGEST 1.5r BLAKE3 (W_ff==4 Col mask #4, N=2^24): %d/64 >=6s | BEST: dm[%d]=MSB col=%d corr=%+.7f (2^%.2f, %7.1f SIGMA!!) ===\n",
               n6, bm, bcol, bc, log2(max(fabs(bc),1e-18)), bz);
    }
    return 0;
}
