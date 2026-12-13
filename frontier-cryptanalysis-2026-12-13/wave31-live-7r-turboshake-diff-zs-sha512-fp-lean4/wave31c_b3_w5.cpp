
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
static const uint32_t IV32[8] = {0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const int B3P[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static int SIGB3[7][16];
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}
static const int NM = 40;
static const uint32_t M[40][2] = { {131072U, 1024U}, {1U, 33554432U}, {2U, 67108864U}, {3U, 100663296U}, {536870912U, 4194304U}, {268435456U, 2097152U}, {4U, 134217728U}, {2147483648U, 16777216U}, {512U, 4U}, {1048576U, 8192U}, {134217728U, 1048576U}, {1073741824U, 8388608U}, {3221225472U, 25165824U}, {129U, 1U}, {8192U, 64U}, {67108864U, 524288U}, {16384U, 128U}, {33554432U, 262144U}, {524296U, 268439552U}, {65536U, 512U}, {128U, 1U}, {64U, 2147483648U}, {16U, 536870912U}, {256U, 2U}, {4096U, 32U}, {1024U, 8U}, {32U, 1073741824U}, {16777216U, 131072U}, {2097152U, 16384U}, {8388608U, 65536U}, {4194304U, 32768U}, {4128U, 536870944U}, {262144U, 2048U}, {2048U, 16U}, {6176U, 536870960U}, {58720257U, 33685504U}, {404750336U, 3153920U}, {270532608U, 2105344U}, {50331649U, 33751040U}, {33554433U, 33751040U} };
int main(){
    for(int i=0;i<16;++i) SIGB3[0][i]=i;
    for(int r=1;r<7;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];
    uint64_t N = 1ULL<<24; double bz=0, bc=0; int bm=-1, bcol=-1, bk=-1, n6=0; double t0=omp_get_wtime();
    for(int mw=0; mw<16; ++mw){
        vector<int64_t> cnt(4*NM, 0);
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng = (0x31CB35ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            vector<int64_t> lc(4*NM, 0); uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }
                m2[mw] ^= (1U<<31);
                for(int i=0;i<8;++i) v1[i]=IV32[i];
                v1[8]=IV32[0]; v1[9]=IV32[1]; v1[10]=IV32[2]; v1[11]=IV32[3]; v1[12]=0; v1[13]=0; v1[14]=64; v1[15]=11;
                memcpy(v2, v1, 64);
                for(int r=0;r<3;++r){
                    const int *s=SIGB3[r];
                    G32(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G32(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G32(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G32(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                    G32(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G32(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G32(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G32(v2,3,7,11,15,m2[s[6]],m2[s[7]]);
                    if(r==2) break;
                    G32(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G32(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G32(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G32(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                    G32(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G32(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G32(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G32(v2,3,4,9,14,m2[s[14]],m2[s[15]]);
                }
                uint32_t dy[8]; for(int i=0;i<8;++i) dy[i]=(v1[i]^v1[i+8])^(v2[i]^v2[i+8]);
                for(int c=0;c<4;++c) for(int k=0;k<NM;++k)
                    lc[c*NM+k] += (__builtin_parity(dy[c]&M[k][0]) ^ __builtin_parity(dy[c+4]&M[k][1]));
            }
            #pragma omp critical
            for(int i=0;i<4*NM;++i) cnt[i]+=lc[i];
        }
        for(int c=0;c<4;++c) for(int k=0;k<NM;++k){
            double cor=1.0-2.0*(double)cnt[c*NM+k]/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>=6.0) n6++;
            if(z>bz){ bz=z; bc=cor; bm=mw; bcol=c; bk=k; }
        }
    }
    printf("  *** FOLDED 2.5r BLAKE3 W_ff==5 (%d masks x 4 cols x 16 inputs = %d tests, N=2^24, %.2fs): %d >=6s | BEST: dm[%d] col=%d mask#%d corr=%+.7f (%.2f SIGMA) ***\n",
           NM, NM*64, omp_get_wtime()-t0, n6, bm, bcol, bk, bc, bz);
    return 0;
}
