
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
static const uint32_t IV32[8] = {0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const uint64_t IV64[8] = {0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL};
static const int B3P[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static int SIGB3[7][16];
static const int SIG2B[10][16] = {
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4},{7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8},
    {9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13},{2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9},
    {12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11},{13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10},
    {6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5},{10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0}
};
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}
static inline void col64(uint64_t v[16], const uint64_t m[16], const int s[16]){
    G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]);
    G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]);
}
static inline void diag64(uint64_t v[16], const uint64_t m[16], const int s[16]){
    G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]);
    G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]);
}
static inline void b2b_init(uint64_t v[16]){
    for(int i=0;i<8;++i){ v[i]=IV64[i]; v[i+8]=IV64[i]; }
    v[0]^=0x01010040ULL; v[12]^=128ULL; v[14]=~v[14];
}
static const int NM32 = 9;
static const uint32_t M32[9][2] = { {259U, 33554434U}, {387U, 33554435U}, {32768U, 256U}, {8U, 268435456U}, {2147483777U, 16777217U}, {50331649U, 33685504U}, {524288U, 4096U}, {33554433U, 33685504U}, {41943041U, 33751040U} };
static const uint64_t DIAG64[8] = {0ULL,1ULL,0ULL,9223372036854775808ULL,0ULL,0ULL,1ULL,0ULL};

int main(){
    for(int i=0;i<16;++i) SIGB3[0][i]=i;
    for(int r=1;r<7;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];

    // A. PURE 1-ROUND-ONLY (hw(ds_1.0)==4, ZERO s_1.5 peeking!) on FOLDED 2.5r BLAKE2b (N=2^28)!
    {
        uint64_t N = 1ULL<<28; int64_t cnt[4]={0}; double t0=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng = 0x29B1F001ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            int64_t lc[4]={0}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint64_t m1[16], m2[16], v1[16], v2[16];
                while(true){
                    for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                    m2[11] ^= (1ULL<<63);
                    b2b_init(v1); col64(v1, m1, SIG2B[0]); memcpy(v2, v1, 128);
                    diag64(v1, m1, SIG2B[0]); diag64(v2, m2, SIG2B[0]);
                    int hw=0; for(int i=0;i<16;++i) hw += __builtin_popcountll(v1[i]^v2[i]);
                    if(hw == 4) break; // 1 bit condition in Diag0!
                }
                col64(v1, m1, SIG2B[1]);  col64(v2, m2, SIG2B[1]);
                diag64(v1, m1, SIG2B[1]); diag64(v2, m2, SIG2B[1]);
                col64(v1, m1, SIG2B[2]);  col64(v2, m2, SIG2B[2]);
                for(int c=0;c<4;++c){
                    uint64_t d0=(v1[c]^v1[c+8])^(v2[c]^v2[c+8]);
                    uint64_t d1=(v1[c+4]^v1[c+12])^(v2[c+4]^v2[c+12]);
                    lc[c] += (__builtin_parityll(d0&0x38001ULL) ^ __builtin_parityll(d1&0x30002ULL));
                }
            }
            #pragma omp critical
            for(int c=0;c<4;++c) cnt[c]+=lc[c];
        }
        printf("\n=== PURE 1-ROUND-ONLY (hw(ds_1.0)==4) FOLDED 2.5r BLAKE2b (N=2^28, %.2fs, dm[11]=MSB, mask#5) ===\n", omp_get_wtime()-t0);
        for(int c=0;c<4;++c){
            double cor=1.0-2.0*(double)cnt[c]/(double)N, z=fabs(cor)*sqrt((double)N);
            printf("  col %d%s: corr=%+.7f (2^%.2f, %6.1f SIGMA)\n", c, c==3?" [TARGET]":" [ctrl]  ", cor, log2(max(fabs(cor),1e-18)), z);
        }
    }

    // B. TEST FOLDED 3.0-ROUND BLAKE2b (with Diag2 W_ff mask) across ALL 16 dm[mw]=MSB (N=2^25)!
    if(1){
        uint64_t N = 1ULL<<25; double bz=0, bc=0; int bmw=-1; double t0=omp_get_wtime();
        for(int mw=0; mw<16; ++mw){
            int64_t ones = 0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x29B302BULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint64_t m1[16], m2[16], v1[16], v2[16];
                    for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                    m2[mw] ^= (1ULL<<63);
                    b2b_init(v1); memcpy(v2, v1, 128);
                    for(int r=0;r<3;++r){
                        col64(v1,m1,SIG2B[r]); diag64(v1,m1,SIG2B[r]);
                        col64(v2,m2,SIG2B[r]); diag64(v2,m2,SIG2B[r]);
                    }
                    int par=0;
                    for(int i=0;i<8;++i) if(DIAG64[i]) par ^= __builtin_parityll(((v1[i]^v1[i+8])^(v2[i]^v2[i+8])) & DIAG64[i]);
                    ones += par;
                }
            }
            double cor=1.0-2.0*(double)ones/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>bz){ bz=z; bc=cor; bmw=mw; }
        }
        printf("\n=== TRUE BLACK-BOX FOLDED 3.0r BLAKE2b (16 inputs, N=2^25, %.2fs): BEST z=%.2f sigma (dm[%d]=MSB, corr=%+.7f, 2^%.2f) ===\n",
               omp_get_wtime()-t0, bz, bmw, bc, log2(max(fabs(bc),1e-18)));
    }

    // C. ALL 32 BIT POSITIONS b=0..31 of dm[15]=2^b on FOLDED 2.5r BLAKE3 (35.7%!) x ALL 36 (col, W_ff=4) masks (N=2^22)!
    {
        uint64_t N = 1ULL<<22; double bz=0, bc=0; int bb=-1, bcol=-1, bk=-1, n6=0; double t0=omp_get_wtime();
        for(int inb=0; inb<32; ++inb){
            vector<int64_t> cnt(4*NM32, 0);
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x29B3332ULL ^ ((uint64_t)inb<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                vector<int64_t> lc(4*NM32, 0); uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t m1[16], m2[16], v1[16], v2[16];
                    for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }
                    m2[15] ^= (1U<<inb);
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
                    for(int c=0;c<4;++c) for(int k=0;k<NM32;++k)
                        lc[c*NM32+k] += (__builtin_parity(dy[c]&M32[k][0]) ^ __builtin_parity(dy[c+4]&M32[k][1]));
                }
                #pragma omp critical
                for(int i=0;i<4*NM32;++i) cnt[i]+=lc[i];
            }
            for(int c=0;c<4;++c) for(int k=0;k<NM32;++k){
                double cor=1.0-2.0*(double)cnt[c*NM32+k]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) n6++;
                if(z>bz){ bz=z; bc=cor; bb=inb; bcol=c; bk=k; }
            }
        }
        printf("\n=== FOLDED 2.5r BLAKE3 ALL 32 BITS dm[15]=2^b x 36 W_ff=4 (N=2^22, %.2fs): %d/1152 >=6s | BEST: b%2d col=%d mask#%d corr=%+.7f (%.2f SIGMA) ===\n",
               omp_get_wtime()-t0, n6, bb, bcol, bk, bc, bz);
    }
    return 0;
}
