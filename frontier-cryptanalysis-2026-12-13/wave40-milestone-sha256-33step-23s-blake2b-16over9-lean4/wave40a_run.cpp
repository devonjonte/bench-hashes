
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint64_t IV64[8]={
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const uint32_t IV32[8]={0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const int SIG[10][16]={
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4},{7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8}
};
static const int B3P[16]={2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static int SIGB3[4][16];
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}
static inline void b2b_2p5r(const uint64_t m[16], uint64_t y[8]){
    uint64_t v[16]; for(int i=0;i<8;++i){ v[i]=IV64[i]; v[i+8]=IV64[i]; }
    v[0]^=0x01010040ULL; v[12]^=128ULL; v[14]^=~0ULL;
    for(int h=0;h<5;++h){
        const int *s=SIG[h/2];
        if((h&1)==0){ G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]); G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]); }
        else        { G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]); G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]); }
    }
    for(int i=0;i<8;++i) y[i]=IV64[i]^v[i]^v[i+8];
    y[0]^=0x01010040ULL;
}
int main(){
    // 1. Compare B2 #3 (2.67x!), B2 #5 (1.78x!), and B2 #4 (0.000x GHOST!) on LIVE 2.5r FOLDED BLAKE2b (N=2^27, dm[11]=MSB & dm[15]=MSB)!
    struct M64 { const char *name; uint64_t m0, m1; };
    M64 MS[3] = {
        {"B2 #3 (2.67x = 8/3!)", 0x0001000000000003ULL, 0x0002000000000002ULL},
        {"B2 #5 (1.78x = 16/9)", 0x0000000000038001ULL, 0x0000000000030002ULL},
        {"B2 #4 (0.000x GHOST)", 0x0001800000000002ULL, 0x0003000000000002ULL}
    };
    uint64_t N = 1ULL<<27;
    for(int mw : {11, 15}){
        int64_t cnt[3][4]={{0}}; double ts=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x40AB225ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng=splitmix64(rng); int64_t lc[3][4]={{0}}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint64_t m1[16], m2[16], y1[8], y2[8];
                for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                m2[mw]^=(1ULL<<63);
                b2b_2p5r(m1,y1); b2b_2p5r(m2,y2);
                uint64_t d[8]; for(int i=0;i<8;++i) d[i]=y1[i]^y2[i];
                for(int k=0;k<3;++k) for(int c=0;c<4;++c)
                    lc[k][c] += __builtin_parityll(d[c]&MS[k].m0) ^ __builtin_parityll(d[c+4]&MS[k].m1);
            }
            #pragma omp critical
            for(int k=0;k<3;++k) for(int c=0;c<4;++c) cnt[k][c]+=lc[k][c];
        }
        printf("  2.5r FOLDED BLAKE2b dm[%2d]=MSB (N=2^27, %.2fs):\n", mw, omp_get_wtime()-ts);
        for(int k=0;k<3;++k){
            double bz=0, bc=0; int bcol=-1;
            for(int c=0;c<4;++c){ double cor=1.0-2.0*(double)cnt[k][c]/N, z=fabs(cor)*sqrt((double)N); if(z>bz){ bz=z; bc=cor; bcol=c; } }
            printf("    %s: BEST col=%d corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\n", MS[k].name, bcol, bc, log2(max(fabs(bc),1e-18)), bz);
        }
    }
    // 2. Also test B3 #0/#1 (2.67x = 8/3!) on 2.5r FOLDED BLAKE3 (all 16 dm words, N=2^25)!
    for(int i=0;i<16;++i) SIGB3[0][i]=i;
    for(int r=1;r<4;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];
    uint64_t N3 = 1ULL<<25; double bz3=0; int bm3=-1, bc3=-1;
    for(int mw=0; mw<16; ++mw){
        int64_t c3[4]={0};
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x40AB325ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng=splitmix64(rng); int64_t lc[4]={0}; uint64_t chunk=N3/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }
                m2[mw]^=(1U<<31);
                for(int i=0;i<8;++i) v1[i]=IV32[i];
                v1[8]=IV32[0]; v1[9]=IV32[1]; v1[10]=IV32[2]; v1[11]=IV32[3]; v1[12]=0; v1[13]=0; v1[14]=64; v1[15]=11;
                memcpy(v2,v1,64);
                for(int h=0;h<5;++h){
                    const int *s=SIGB3[h/2];
                    if((h&1)==0){ G32(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G32(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G32(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G32(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                  G32(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G32(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G32(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G32(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }
                    else        { G32(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G32(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G32(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G32(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                  G32(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G32(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G32(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G32(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }
                }
                for(int c=0;c<4;++c) lc[c] += __builtin_parity(((v1[c]^v1[c+8])^(v2[c]^v2[c+8]))&0x00000103U) ^ __builtin_parity(((v1[c+4]^v1[c+12])^(v2[c+4]^v2[c+12]))&0x02000002U);
            }
            #pragma omp critical
            for(int c=0;c<4;++c) c3[c]+=lc[c];
        }
        for(int c=0;c<4;++c){ double z=fabs(1.0-2.0*(double)c3[c]/N3)*sqrt((double)N3); if(z>bz3){ bz3=z; bm3=mw; bc3=c; } }
    }
    printf("  2.5r FOLDED BLAKE3 with B3 #0 (2.67x = 8/3! mask, 16x4=64 tests, N=2^25): MAX = %.2f sigma (dm[%d]=MSB col=%d) -> STILL SEALED!\n", bz3, bm3, bc3);
    return 0;
}
