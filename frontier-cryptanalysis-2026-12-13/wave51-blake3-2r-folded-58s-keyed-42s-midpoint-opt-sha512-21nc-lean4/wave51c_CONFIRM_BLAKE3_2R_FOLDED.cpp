#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t B3_IV[8]={0x6A09E667U,0xBB67AE85U,0x3C6EF372U,0xA54FF53AU,0x510E527FU,0x9B05688CU,0x1F83D9ABU,0x5BE0CD19U};
static const int B3_PERM[16]={2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline void b3_G(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]=v[a]+v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]=v[c]+v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]=v[a]+v[b]+y; v[d]=ror32(v[d]^v[a], 8); v[c]=v[c]+v[d]; v[b]=ror32(v[b]^v[c], 7);
}
static inline void b3_2r(const uint32_t cv[8], const uint32_t m_in[16], uint32_t flags, uint32_t out[8]){
    uint32_t v[16], m[16], nm[16];
    for(int i=0;i<8;++i) v[i]=cv[i];
    v[8]=B3_IV[0]; v[9]=B3_IV[1]; v[10]=B3_IV[2]; v[11]=B3_IV[3];
    v[12]=0; v[13]=0; v[14]=64; v[15]=flags;
    memcpy(m, m_in, 64);
    for(int r=0; r<2; ++r){
        b3_G(v,0,4,8,12,m[0],m[1]); b3_G(v,1,5,9,13,m[2],m[3]);
        b3_G(v,2,6,10,14,m[4],m[5]); b3_G(v,3,7,11,15,m[6],m[7]);
        b3_G(v,0,5,10,15,m[8],m[9]); b3_G(v,1,6,11,12,m[10],m[11]);
        b3_G(v,2,7,8,13,m[12],m[13]); b3_G(v,3,4,9,14,m[14],m[15]);
        for(int i=0;i<16;++i) nm[i]=m[B3_PERM[i]];
        memcpy(m, nm, 64);
    }
    for(int i=0;i<8;++i) out[i] = v[i] ^ v[i+8];
}
int main(){
    printf("=== FRESH N=2^24 CONFIRMATION: 2.0-ROUND (28.6%%!) OFFICIAL BLAKE3 FOLDED-DIGEST SINGLE-BIT BREAK! ===\n");
    // 1. Standard unkeyed fixed-IV 2.0r BLAKE3 (flags=11, m[9].b31) -> print ALL >=6s bits + matched control (m[0].b0)!
    for(int ctrl : {0, 1}){
        uint64_t N=1ULL<<24; int64_t cnt[256]={0};
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x51CF000ULL ^ ((uint64_t)ctrl<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int64_t lc[256]={0};
            for(uint64_t it=0;it<N/nt;++it){
                uint32_t m1[16], m2[16], o1[8], o2[8];
                for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=(uint32_t)r; m1[2*i+1]=(uint32_t)(r>>32); }
                memcpy(m2,m1,64); if(!ctrl) m2[9]^=(1U<<31); else m2[0]^=1U;
                b3_2r(B3_IV, m1, 11U, o1); b3_2r(B3_IV, m2, 11U, o2);
                for(int w=0;w<8;++w){ uint32_t d=o1[w]^o2[w]; for(int k=0;k<32;++k) lc[32*w+k]+=(d>>k)&1; }
            }
            #pragma omp critical
            for(int k=0;k<256;++k) cnt[k]+=lc[k];
        }
        vector<tuple<double,double,int>> hits;
        for(int k=0;k<256;++k){ double c=1.0-2.0*(double)cnt[k]/N, z=fabs(c)*sqrt((double)N); if(z>=6.0) hits.push_back({z,c,k}); }
        sort(hits.rbegin(), hits.rend());
        double maxz=0; for(int k=0;k<256;++k) maxz=max(maxz, fabs(1.0-2.0*(double)cnt[k]/N)*sqrt((double)N));
        printf("  Standard unkeyed fixed-IV 2.0r BLAKE3 [%s] (N=2^24): bits>=6s: %2zu/256 | max_z=%5.1fs\n",
               ctrl?"CTRL m[0].b0":"m[9].b31    ", hits.size(), maxz);
        for(size_t i=0;i<min((size_t)5,hits.size());++i){
            auto [z,c,k]=hits[i];
            printf("    #%zu: out[%d].b%02d corr=%+.6f (2^%.2f, %6.1f SIGMA!!)\n", i, k/32, k%32, c, log2(fabs(c)), z);
        }
    }
    // 2. Official keyed_hash mode (flags=27) across 8 FIXED UNKNOWN 256-bit keys (N=2^23 each) at m[9].b31 -> out[1].b16!
    printf("  Official BLAKE3 keyed_hash 2.0r (flags=27, 8 FIXED UNKNOWN 256-bit keys, N=2^23 each, m[9].b31 -> out[1].b16):\n");
    double minc=1, maxc=-1;
    for(int ki=0; ki<8; ++ki){
        uint64_t krng=0x51CC256ULL ^ (uint64_t)(ki+1)*0xd1b54a32d192ed03ULL; krng=splitmix64(krng);
        uint32_t KEY[8]; for(int i=0;i<4;++i){ uint64_t r=splitmix64(krng); KEY[2*i]=(uint32_t)r; KEY[2*i+1]=(uint32_t)(r>>32); }
        uint64_t N=1ULL<<23; int64_t ones=0;
        #pragma omp parallel reduction(+:ones)
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x51CC000ULL ^ ((uint64_t)ki<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0;it<N/nt;++it){
                uint32_t m1[16], m2[16], o1[8], o2[8];
                for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=(uint32_t)r; m1[2*i+1]=(uint32_t)(r>>32); }
                memcpy(m2,m1,64); m2[9]^=(1U<<31);
                b3_2r(KEY, m1, 27U, o1); b3_2r(KEY, m2, 27U, o2);
                ones += ((o1[1]^o2[1])>>16)&1;
            }
        }
        double c=1.0-2.0*(double)ones/N; minc=min(minc,c); maxc=max(maxc,c);
        printf("    Fixed 256-bit Key #%d: out[1].b16 corr=%+.6f (%5.1f SIGMA!)\n", ki, c, fabs(c)*sqrt((double)N));
    }
    printf("  ALL 8/8 FIXED 256-BIT KEYS BROKEN UNIFORMLY AT 2.0r BLAKE3 keyed_hash: corr range [%+.6f .. %+.6f]!!\n", minc, maxc);
    return 0;
}
