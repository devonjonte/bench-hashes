
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static const uint64_t IV64[8] = {
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const uint32_t IV32[8] = {
    0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U
};
static const int SIG2B[10][16] = {
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},
    {14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4},
    {7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8},
    {9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13},
    {2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9},
    {12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11},
    {13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10},
    {6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5},
    {10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0}
};
static const int B3P[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static int SIGB3[7][16];

static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}
static inline void blake2b_2p5r_folded(const uint64_t m[16], uint64_t y[8]){
    uint64_t v[16];
    for(int i=0;i<8;++i){ v[i]=IV64[i]; v[i+8]=IV64[i]; }
    v[0]^=0x01010040ULL; v[12]^=128ULL; v[14]=~v[14];
    for(int r=0;r<3;++r){
        const int *s = SIG2B[r];
        G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]);
        G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]);
        if(r==2) break; // 2.5r = Col0,Diag0,Col1,Diag1,Col2!
        G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]);
        G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]);
    }
    for(int i=0;i<8;++i) y[i] = IV64[i] ^ v[i] ^ v[i+8];
    y[0] ^= 0x01010040ULL;
}
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}
static inline void blake3_2p5r_folded(const uint32_t m[16], uint32_t y[8]){
    uint32_t v[16];
    for(int i=0;i<8;++i) v[i]=IV32[i];
    v[8]=IV32[0]; v[9]=IV32[1]; v[10]=IV32[2]; v[11]=IV32[3];
    v[12]=0; v[13]=0; v[14]=64; v[15]=11; // CHUNK_START|CHUNK_END|ROOT
    for(int r=0;r<3;++r){
        const int *s = SIGB3[r];
        G32(v,0,4,8,12,m[s[0]],m[s[1]]); G32(v,1,5,9,13,m[s[2]],m[s[3]]);
        G32(v,2,6,10,14,m[s[4]],m[s[5]]); G32(v,3,7,11,15,m[s[6]],m[s[7]]);
        if(r==2) break; // 2.5r!
        G32(v,0,5,10,15,m[s[8]],m[s[9]]); G32(v,1,6,11,12,m[s[10]],m[s[11]]);
        G32(v,2,7,8,13,m[s[12]],m[s[13]]); G32(v,3,4,9,14,m[s[14]],m[s[15]]);
    }
    for(int i=0;i<8;++i) y[i] = v[i] ^ v[i+8];
}
static const int NM64 = 6;
static const uint64_t M64[6][2] = { {196609ULL, 131074ULL}, {9223512774343131137ULL, 281474976710657ULL}, {131073ULL, 131074ULL}, {281474976710659ULL, 562949953421314ULL}, {422212465065986ULL, 844424930131970ULL}, {229377ULL, 196610ULL} };
static const int NM32 = 9;
static const uint32_t M32[9][2] = { {259U, 33554434U}, {387U, 33554435U}, {32768U, 256U}, {8U, 268435456U}, {2147483777U, 16777217U}, {50331649U, 33685504U}, {524288U, 4096U}, {33554433U, 33685504U}, {41943041U, 33751040U} };

int main(){
    for(int i=0;i<16;++i) SIGB3[0][i]=i;
    for(int r=1;r<7;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];

    // 1. SCAN ALL 16 single-word MSB diffs x ALL 4 cols x ALL NM64 W_ff=4 masks on FOLDED 2.5r BLAKE2b (N=2^24)!
    {
        uint64_t N = 1ULL<<24;
        double best_z = 0, best_c = 0; int bm=-1, bc=-1, bk=-1;
        printf("\n=== TRUE BLACK-BOX FOLDED-DIGEST 2.5r BLAKE2b SCAN (16 inputs x 4 cols x %d W_ff=4 masks, N=2^24) ===\n", NM64);
        vector<tuple<double,double,int,int,int>> hits;
        for(int mw=0; mw<16; ++mw){
            vector<int64_t> cnt(4*NM64, 0);
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x28b2bULL ^ ((uint64_t)mw<<40)) + (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng = splitmix64(rng);
                vector<int64_t> lcnt(4*NM64, 0);
                uint64_t chunk = N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint64_t m1[16], m2[16], y1[8], y2[8];
                    for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                    m2[mw] ^= (1ULL<<63);
                    blake2b_2p5r_folded(m1, y1); blake2b_2p5r_folded(m2, y2);
                    uint64_t dy[8]; for(int i=0;i<8;++i) dy[i]=y1[i]^y2[i];
                    for(int c=0;c<4;++c) for(int k=0;k<NM64;++k){
                        int par = __builtin_parityll(dy[c]&M64[k][0]) ^ __builtin_parityll(dy[c+4]&M64[k][1]);
                        lcnt[c*NM64+k] += par;
                    }
                }
                #pragma omp critical
                for(int i=0;i<4*NM64;++i) cnt[i]+=lcnt[i];
            }
            for(int c=0;c<4;++c) for(int k=0;k<NM64;++k){
                double cor=1.0-2.0*(double)cnt[c*NM64+k]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) hits.push_back({z, cor, mw, c, k});
                if(z>best_z){ best_z=z; best_c=cor; bm=mw; bc=c; bk=k; }
            }
        }
        sort(hits.begin(), hits.end(), [](auto&a, auto&b){ return get<0>(a)>get<0>(b); });
        printf("  FOUND %zu >=6s HITS on TRUE BLACK-BOX FOLDED 2.5r BLAKE2b!! Top 8:\n", hits.size());
        for(size_t i=0;i<min(hits.size(),(size_t)8);++i){
            auto [z,cor,mw,c,k] = hits[i];
            printf("    #%zu: dm[%2d]=MSB, col=%d, mask#%2d (0x%016llx, 0x%016llx): corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\n",
                   i, mw, c, k, (unsigned long long)M64[k][0], (unsigned long long)M64[k][1], cor, log2(fabs(cor)), z);
        }
        // CONFIRM TOP BLAKE2b WINNER AT N = 2^29 WITH MATCHED CONTROL COLUMNS!
        if(bm>=0){
            uint64_t NC = 1ULL<<29;
            int64_t cntc[4]={0}; double t0=omp_get_wtime();
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = 0xCAFEBABE28B2BULL + (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng = splitmix64(rng);
                int64_t lc[4]={0}; uint64_t chunk = NC/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint64_t m1[16], m2[16], y1[8], y2[8];
                    for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                    m2[bm] ^= (1ULL<<63);
                    blake2b_2p5r_folded(m1, y1); blake2b_2p5r_folded(m2, y2);
                    for(int c=0;c<4;++c)
                        lc[c] += (__builtin_parityll((y1[c]^y2[c])&M64[bk][0]) ^ __builtin_parityll((y1[c+4]^y2[c+4])&M64[bk][1]));
                }
                #pragma omp critical
                for(int c=0;c<4;++c) cntc[c]+=lc[c];
            }
            printf("  *** FRESH CONFIRMATION BLAKE2b 2.5r FOLDED (N=2^29, %.2fs, dm[%d]=MSB, mask#%d):\n", omp_get_wtime()-t0, bm, bk);
            for(int c=0;c<4;++c){
                double cor=1.0-2.0*(double)cntc[c]/(double)NC, z=fabs(cor)*sqrt((double)NC);
                printf("      col %d%s: corr=%+.7f (2^%.2f, %6.1f SIGMA)\n", c, c==bc?" [TARGET]":" [ctrl]  ", cor, log2(max(fabs(cor),1e-18)), z);
            }
        }
    }

    // 2. SCAN ALL 16 single-word MSB diffs x ALL 4 cols x ALL NM32 W_ff=4 masks on FOLDED 2.5r BLAKE3 (35.7% OF FULL!!) (N=2^26)!
    {
        uint64_t N = 1ULL<<26;
        double best_z = 0, best_c = 0; int bm=-1, bc=-1, bk=-1;
        printf("\n=== TRUE BLACK-BOX FOLDED-DIGEST 2.5r BLAKE3 (35.7%%!!) SCAN (16 inputs x 4 cols x %d W_ff=4 masks, N=2^26) ===\n", NM32);
        vector<tuple<double,double,int,int,int>> hits;
        for(int mw=0; mw<16; ++mw){
            vector<int64_t> cnt(4*NM32, 0);
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x28b33ULL ^ ((uint64_t)mw<<40)) + (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng = splitmix64(rng);
                vector<int64_t> lcnt(4*NM32, 0);
                uint64_t chunk = N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t m1[16], m2[16], y1[8], y2[8];
                    for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }
                    m2[mw] ^= (1U<<31);
                    blake3_2p5r_folded(m1, y1); blake3_2p5r_folded(m2, y2);
                    uint32_t dy[8]; for(int i=0;i<8;++i) dy[i]=y1[i]^y2[i];
                    for(int c=0;c<4;++c) for(int k=0;k<NM32;++k){
                        int par = __builtin_parity(dy[c]&M32[k][0]) ^ __builtin_parity(dy[c+4]&M32[k][1]);
                        lcnt[c*NM32+k] += par;
                    }
                }
                #pragma omp critical
                for(int i=0;i<4*NM32;++i) cnt[i]+=lcnt[i];
            }
            for(int c=0;c<4;++c) for(int k=0;k<NM32;++k){
                double cor=1.0-2.0*(double)cnt[c*NM32+k]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) hits.push_back({z, cor, mw, c, k});
                if(z>best_z){ best_z=z; best_c=cor; bm=mw; bc=c; bk=k; }
            }
        }
        sort(hits.begin(), hits.end(), [](auto&a, auto&b){ return get<0>(a)>get<0>(b); });
        printf("  FOUND %zu >=6s HITS on TRUE BLACK-BOX FOLDED 2.5r BLAKE3 (35.7%%!!) | MAX z=%.2f sigma (dm[%d], col=%d, mask#%d, corr=%+.7f)!!\n",
               hits.size(), best_z, bm, bc, bk, best_c);
        for(size_t i=0;i<min(hits.size(),(size_t)8);++i){
            auto [z,cor,mw,c,k] = hits[i];
            printf("    #%zu: dm[%2d]=MSB, col=%d, mask#%2d (0x%08x, 0x%08x): corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\n",
                   i, mw, c, k, M32[k][0], M32[k][1], cor, log2(fabs(cor)), z);
        }
        if(best_z >= 5.0){
            uint64_t NC = 1ULL<<30;
            int64_t cntc[4]={0}; double t0=omp_get_wtime();
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = 0xDEADBEEF28B3ULL + (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng = splitmix64(rng);
                int64_t lc[4]={0}; uint64_t chunk = NC/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t m1[16], m2[16], y1[8], y2[8];
                    for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }
                    m2[bm] ^= (1U<<31);
                    blake3_2p5r_folded(m1, y1); blake3_2p5r_folded(m2, y2);
                    for(int c=0;c<4;++c)
                        lc[c] += (__builtin_parity((y1[c]^y2[c])&M32[bk][0]) ^ __builtin_parity((y1[c+4]^y2[c+4])&M32[bk][1]));
                }
                #pragma omp critical
                for(int c=0;c<4;++c) cntc[c]+=lc[c];
            }
            printf("  *** FRESH CONFIRMATION BLAKE3 2.5r FOLDED (N=2^30 = 1.07B, %.2fs, dm[%d]=MSB, mask#%d):\n", omp_get_wtime()-t0, bm, bk);
            for(int c=0;c<4;++c){
                double cor=1.0-2.0*(double)cntc[c]/(double)NC, z=fabs(cor)*sqrt((double)NC);
                printf("      col %d%s: corr=%+.7f (2^%.2f, %6.1f SIGMA)\n", c, c==bc?" [TARGET]":" [ctrl]  ", cor, log2(max(fabs(cor),1e-18)), z);
            }
        }
    }
    return 0;
}
