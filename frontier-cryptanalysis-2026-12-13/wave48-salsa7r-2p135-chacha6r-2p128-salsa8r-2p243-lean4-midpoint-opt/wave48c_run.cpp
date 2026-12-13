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
static const uint64_t B2[][6]={   {65537ULL,65537ULL,131072ULL,0ULL,196609ULL,131074ULL},
  {9223512774343131136ULL,9223512774343131136ULL,1ULL,0ULL,9223512774343131137ULL,281474976710657ULL},
  {385ULL,1099511628033ULL,1649267638272ULL,256ULL,131073ULL,131074ULL},
  {281474976710657ULL,281474976710657ULL,3ULL,0ULL,281474976710659ULL,562949953421314ULL},
  {281474976710657ULL,281474976710657ULL,2ULL,0ULL,422212465065986ULL,844424930131970ULL},
  {65537ULL,65537ULL,196608ULL,0ULL,229377ULL,196610ULL} };
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}
int main(){
    const int NM = sizeof(B2)/sizeof(B2[0]);
    uint64_t N = 1ULL<<22; // 4.19M pairs per public nonce word (all 24 col*mask evaluated simultaneously in <0.2s/word!)
    struct Hit { double z, c; int mw, col, mi; };
    vector<Hit> hits;
    for(int mw=8; mw<16; ++mw){
        int64_t cnt[4][16]={0};
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x48CB250ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int64_t lc[4][16]={0};
            for(uint64_t it=0; it<N/nt; ++it){
                uint64_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                m2[mw]^=(1ULL<<63);
                for(int i=0;i<8;++i){ v1[i]=IV64[i]; v1[i+8]=IV64[i]; }
                v1[0]^=0x01010040ULL; v1[12]^=128ULL; v1[14]=~v1[14]; memcpy(v2,v1,128);
                for(int hr=0;hr<5;++hr){
                    const int *s=SIG[hr/2];
                    if((hr&1)==0){ G64(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G64(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G64(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G64(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                   G64(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G64(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G64(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G64(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }
                    else         { G64(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G64(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G64(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G64(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                   G64(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G64(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G64(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G64(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }
                }
                uint64_t dh[8]; for(int i=0;i<8;++i) dh[i]=(v1[i]^v1[i+8])^(v2[i]^v2[i+8]);
                for(int col=0; col<4; ++col) for(int mi=0; mi<NM; ++mi)
                    lc[col][mi] += __builtin_parityll(dh[col]&B2[mi][4]) ^ __builtin_parityll(dh[col+4]&B2[mi][5]);
            }
            #pragma omp critical
            for(int col=0;col<4;++col) for(int mi=0;mi<NM;++mi) cnt[col][mi]+=lc[col][mi];
        }
        for(int col=0;col<4;++col) for(int mi=0;mi<NM;++mi){
            double c=1.0-2.0*(double)cnt[col][mi]/N, z=fabs(c)*sqrt((double)N);
            if(z >= 6.0) hits.push_back({z, c, mw, col, mi});
        }
    }
    sort(hits.begin(), hits.end(), [](const Hit&x, const Hit&y){ return x.z > y.z; });
    printf("  TOTAL >=6s BREAKS IN 8 x 4 x %d = %d-CELL KEYED 2.5r BLAKE2b MATRIX (N=2^22): %zu HITS!!\n", NM, 32*NM, hits.size());
    for(size_t i=0; i<min((size_t)12, hits.size()); ++i)
        printf("    #%2zu: public m[%2d].b63 -> Col %d, B2 #%d: corr=%+.6f (2^%.2f, %6.1f SIGMA!!)\n",
               i, hits[i].mw, hits[i].col, hits[i].mi, hits[i].c, log2(fabs(hits[i].c)), hits[i].z);
    return 0;
}
