
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint32_t IV32[8] = {0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u};
static const uint64_t IV64[8] = {0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL};
static const uint8_t B3_SIG[3][16] = {{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8},{3,4,10,12,13,2,7,14,6,5,9,0,11,15,8,1}};
static const uint8_t B2_SIG[3][16] = {{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}};
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void G32(uint32_t s[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){
    s[a]+=s[b]+mx; s[d]=ror32(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror32(s[b]^s[c],12);
    s[a]+=s[b]+my; s[d]=ror32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=ror32(s[b]^s[c], 7);
}
static inline void G64(uint64_t s[16], int a, int b, int c, int d, uint64_t mx, uint64_t my){
    s[a]+=s[b]+mx; s[d]=ror64(s[d]^s[a],32); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],24);
    s[a]+=s[b]+my; s[d]=ror64(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],63);
}
static inline void b3_2p5r_folded(uint32_t y[8], const uint32_t m[16], bool is_b2s){
    uint32_t s[16];
    for(int i=0;i<8;++i) s[i]=IV32[i];
    if(is_b2s) s[0]^=0x01010020u;
    s[8]=IV32[0]; s[9]=IV32[1]; s[10]=IV32[2]; s[11]=IV32[3];
    s[12]=is_b2s?(IV32[4]^64u):0u; s[13]=is_b2s?IV32[5]:0u; s[14]=is_b2s?(IV32[6]^0xffffffffu):64u; s[15]=is_b2s?IV32[7]:11u;
    const uint8_t (*SIG)[16] = is_b2s ? B2_SIG : B3_SIG;
    for(int r=0; r<2; ++r){
        G32(s,0,4,8,12,m[SIG[r][0]],m[SIG[r][1]]); G32(s,1,5,9,13,m[SIG[r][2]],m[SIG[r][3]]);
        G32(s,2,6,10,14,m[SIG[r][4]],m[SIG[r][5]]); G32(s,3,7,11,15,m[SIG[r][6]],m[SIG[r][7]]);
        G32(s,0,5,10,15,m[SIG[r][8]],m[SIG[r][9]]); G32(s,1,6,11,12,m[SIG[r][10]],m[SIG[r][11]]);
        G32(s,2,7,8,13,m[SIG[r][12]],m[SIG[r][13]]); G32(s,3,4,9,14,m[SIG[r][14]],m[SIG[r][15]]);
    }
    // Final 0.5r Col2
    G32(s,0,4,8,12,m[SIG[2][0]],m[SIG[2][1]]); G32(s,1,5,9,13,m[SIG[2][2]],m[SIG[2][3]]);
    G32(s,2,6,10,14,m[SIG[2][4]],m[SIG[2][5]]); G32(s,3,7,11,15,m[SIG[2][6]],m[SIG[2][7]]);
    for(int i=0;i<8;++i) y[i] = s[i] ^ s[i+8] ^ (is_b2s ? (i==0?(IV32[0]^0x01010020u):IV32[i]) : 0u);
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
    // 1. Causal check of W_ff=4 masks on standalone 0.5r Col (N=2^20)!
    {
        uint64_t rng = 12345; int64_t s32=0, s64=0; uint64_t Nc = 1ULL<<20;
        for(uint64_t it=0; it<Nc; ++it){
            uint32_t v[16]; for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(rng); v[i]=r; v[i+1]=r>>32; }
            int pin = __builtin_parity((v[0]&0x180001u)^(v[4]&0x180011u)^(v[8]&0x3000010u)^(v[12]&0x180000u));
            G32(v,0,4,8,12,0,0);
            int pout = __builtin_parity(((v[0]^v[8])&0x2000001u) ^ ((v[4]^v[12])&0x2020000u));
            s32 += (pin^pout) ? -1 : 1;
        }
        printf("  Causal 0.5r Col W_ff=4 BLAKE3 (N=2^20): emp=%+.6f vs pred=±0.062500 (2^-4)\n", (double)s32/Nc);
    }
    // 2. Test ALL 16 single-word dm[w]=MSB x ALL 4 column-symmetric W_ff=4 masks on TRUE FOLDED 2.5r BLAKE3, BLAKE2s, BLAKE2b!
    uint64_t N = 1ULL << 25;
    for(int mode=0; mode<3; ++mode){
        const char* nm = (mode==0) ? "BLAKE3 (2.5r FOLDED)" : ((mode==1) ? "BLAKE2s (2.5r FOLDED)" : "BLAKE2b (2.5r FOLDED)");
        double best_z=0, best_c=0; int best_w=-1, best_col=-1, n6=0;
        double t0 = omp_get_wtime();
        for(int mw=0; mw<16; ++mw){
            int64_t cnt[4] = {0};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = 0x27c000ULL ^ (uint64_t)(mode*100+mw)*0x9e3779b97f4a7c15ULL ^ (uint64_t)(tid+1)*0xbf58476d1ce4e5b9ULL;
                int64_t lcnt[4] = {0};
                uint64_t chunk = N / nt;
                for(uint64_t it=0; it<chunk; ++it){
                    if(mode < 2){
                        uint32_t m1[16], m2[16], y1[8], y2[8];
                        for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(rng); m1[i]=r; m1[i+1]=r>>32; }
                        memcpy(m2, m1, 64); m2[mw] ^= 0x80000000u;
                        b3_2p5r_folded(y1, m1, mode==1); b3_2p5r_folded(y2, m2, mode==1);
                        for(int c=0;c<4;++c){
                            int p = __builtin_parity(((y1[c]^y2[c]) & 0x02000001u) ^ ((y1[c+4]^y2[c+4]) & 0x02020000u));
                            lcnt[c] += p;
                        }
                    } else {
                        uint64_t m1[16], m2[16], y1[8], y2[8];
                        for(int i=0;i<16;++i) m1[i]=splitmix64(rng);
                        memcpy(m2, m1, 128); m2[mw] ^= (1ULL<<63);
                        b2b_2p5r_folded(y1, m1); b2b_2p5r_folded(y2, m2);
                        for(int c=0;c<4;++c){
                            int p = __builtin_parityll(((y1[c]^y2[c]) & 0x0001000000000003ULL) ^ ((y1[c+4]^y2[c+4]) & 0x0002000000000002ULL));
                            lcnt[c] += p;
                        }
                    }
                }
                #pragma omp critical
                for(int c=0;c<4;++c) cnt[c] += lcnt[c];
            }
            for(int c=0;c<4;++c){
                double cr = 1.0 - 2.0*(double)cnt[c]/(double)N;
                double z = fabs(cr)*sqrt((double)N);
                if(z >= 6.0) n6++;
                if(z > best_z){ best_z=z; best_c=cr; best_w=mw; best_col=c; }
            }
        }
        printf("  %s (N=2^25/w, %.2fs): %2d/64 >=6s | BEST: dm[%d]=MSB col%d => corr=%+.6f (2^%.2f, %.1f sigma)\n",
               nm, omp_get_wtime()-t0, n6, best_w, best_col, best_c, log2(max(fabs(best_c),1e-18)), best_z);
        fflush(stdout);
    }
    return 0;
}
