#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint64_t IV64[8]={
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const int SIG[3][16]={
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},
    {14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}
};
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}
int main(){
    printf("=== WAVE 45B-3: REAL 2.5r STANDARD KEYED BLAKE2b (m[0..7]=FIXED SECRET 512-BIT KEY, m[8..15]=PUBLIC NONCE!) ===\n");
    double min_c=1, max_c=-1; int64_t tot_o=0; uint64_t N=1ULL<<24;
    for(int ki=0; ki<8; ++ki){
        uint64_t krng=0x45B2512ULL ^ (uint64_t)(ki+1)*0xd1b54a32d192ed03ULL; krng=splitmix64(krng);
        uint64_t KEY[8]; for(int i=0;i<8;++i) KEY[i]=splitmix64(krng);
        int64_t ones=0;
        #pragma omp parallel reduction(+:ones)
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x45B2501ULL ^ ((uint64_t)ki<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0;it<N/nt;++it){
                uint64_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<8;++i) m1[i]=m2[i]=KEY[i];
                for(int i=8;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                m2[11]^=(1ULL<<63);
                for(int i=0;i<8;++i){ v1[i]=IV64[i]; v1[i+8]=IV64[i]; }
                v1[0]^=0x01010040ULL; v1[12]^=128ULL; v1[14]=~v1[14]; memcpy(v2,v1,128);
                for(int hr=0;hr<5;++hr){
                    const int *s=SIG[hr/2];
                    if((hr&1)==0){ G64(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G64(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G64(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G64(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                   G64(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G64(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G64(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G64(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }
                    else         { G64(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G64(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G64(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G64(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                   G64(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G64(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G64(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G64(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }
                }
                ones += __builtin_parityll(((v1[3]^v1[11])^(v2[3]^v2[11]))&0x38001ULL)
                      ^ __builtin_parityll(((v1[7]^v1[15])^(v2[7]^v2[15]))&0x30002ULL);
            }
        }
        double c=1.0-2.0*(double)ones/N; tot_o+=ones;
        min_c=min(min_c,c); max_c=max(max_c,c);
        printf("  Fixed 512-bit Key #%d (m[0..7]=KEY, flip public m[11].b63): corr=%+.6f (%5.1f SIGMA!)\n", ki, c, fabs(c)*sqrt((double)N));
    }
    double cc=1.0-2.0*(double)tot_o/(8.0*N);
    printf("  COMBINED 8 KEYS (N=2^27): corr=%+.6f (2^%.2f, %5.1f SIGMA!) | range [%+.6f .. %+.6f]\n",
           cc, log2(fabs(cc)), fabs(cc)*sqrt(8.0*N), min_c, max_c);
    return 0;
}
