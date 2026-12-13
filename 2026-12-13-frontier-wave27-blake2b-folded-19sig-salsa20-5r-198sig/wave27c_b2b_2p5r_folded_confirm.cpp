#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint64_t IV64[8] = {0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL};
static const uint8_t B2_SIG[3][16] = {{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}};
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void G64(uint64_t s[16], int a, int b, int c, int d, uint64_t mx, uint64_t my){
    s[a]+=s[b]+mx; s[d]=ror64(s[d]^s[a],32); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],24);
    s[a]+=s[b]+my; s[d]=ror64(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],63);
}
static inline void b2b_2p5r_folded(uint64_t y[8], const uint64_t m[16]){
    uint64_t s[16];
    for(int i=0;i<8;++i) s[i]=IV64[i];
    s[0]^=0x01010040ULL;
    s[8]=IV64[0]; s[9]=IV64[1]; s[10]=IV64[2]; s[11]=IV64[3];
    s[12]=IV64[4]^128ULL; s[13]=IV64[5]; s[14]=IV64[6]^~0ULL; s[15]=IV64[7];
    for(int r=0; r<2; ++r){
        G64(s,0,4,8,12,m[B2_SIG[r][0]],m[B2_SIG[r][1]]); G64(s,1,5,9,13,m[B2_SIG[r][2]],m[B2_SIG[r][3]]);
        G64(s,2,6,10,14,m[B2_SIG[r][4]],m[B2_SIG[r][5]]); G64(s,3,7,11,15,m[B2_SIG[r][6]],m[B2_SIG[r][7]]);
        G64(s,0,5,10,15,m[B2_SIG[r][8]],m[B2_SIG[r][9]]); G64(s,1,6,11,12,m[B2_SIG[r][10]],m[B2_SIG[r][11]]);
        G64(s,2,7,8,13,m[B2_SIG[r][12]],m[B2_SIG[r][13]]); G64(s,3,4,9,14,m[B2_SIG[r][14]],m[B2_SIG[r][15]]);
    }
    G64(s,0,4,8,12,m[B2_SIG[2][0]],m[B2_SIG[2][1]]); G64(s,1,5,9,13,m[B2_SIG[2][2]],m[B2_SIG[2][3]]);
    G64(s,2,6,10,14,m[B2_SIG[2][4]],m[B2_SIG[2][5]]); G64(s,3,7,11,15,m[B2_SIG[2][6]],m[B2_SIG[2][7]]);
    for(int i=0;i<8;++i) y[i] = s[i] ^ s[i+8] ^ (i==0?(IV64[0]^0x01010040ULL):IV64[i]);
}
int main(){
    // Confirm dm[15]=MSB across all 4 columns at N=2^29 (536M pairs, fresh independent seed!)
    uint64_t N = 1ULL << 29;
    int64_t cnt[4] = {0};
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        int tid = omp_get_thread_num(), nt = omp_get_num_threads();
        uint64_t rng = 0x777788889999aaaaULL ^ (uint64_t)(tid+1)*0x9e3779b97f4a7c15ULL;
        int64_t lcnt[4] = {0};
        uint64_t chunk = N / nt;
        for(uint64_t it=0; it<chunk; ++it){
            uint64_t m1[16], m2[16], y1[8], y2[8];
            for(int i=0;i<16;++i) m1[i]=splitmix64(rng);
            memcpy(m2, m1, 128); m2[15] ^= (1ULL<<63);
            b2b_2p5r_folded(y1, m1); b2b_2p5r_folded(y2, m2);
            for(int c=0;c<4;++c)
                lcnt[c] += __builtin_parityll(((y1[c]^y2[c]) & 0x0001000000000003ULL) ^ ((y1[c+4]^y2[c+4]) & 0x0002000000000002ULL));
        }
        #pragma omp critical
        for(int c=0;c<4;++c) cnt[c] += lcnt[c];
    }
    double dt = omp_get_wtime() - t0;
    printf("=== WAVE 27C CONFIRM: TRUE BLACK-BOX FOLDED-DIGEST 2.5r BLAKE2b (dm[15]=MSB, N=2^29=536M, %.2fs) ===\n", dt);
    for(int c=0;c<4;++c){
        double cr = 1.0 - 2.0*(double)cnt[c]/(double)N;
        double z = fabs(cr)*sqrt((double)N);
        printf("  col %d: corr=%+.7f (2^%.2f, %6.1f SIGMA)%s\n", c, cr, log2(max(fabs(cr),1e-18)), z, z>=6.0?"  *** LIVE CONFIRMED BREAK!! ***":"");
    }
    return 0;
}
