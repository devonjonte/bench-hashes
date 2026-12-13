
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
static const uint32_t M32[4][16] = { {0x00000001u,0x01810101u,0x00000001u,0x00000000u,0x00000000u,0x02020000u,0x02002000u,0x00000000u,0x00000001u,0x01000001u,0x00100000u,0x00000000u,0x01000001u,0x00000101u,0x00000001u,0x00000000u},{0x00000000u,0x00000001u,0x01810101u,0x00000001u,0x00000000u,0x00000000u,0x02020000u,0x02002000u,0x00000000u,0x00000001u,0x01000001u,0x00100000u,0x00000000u,0x01000001u,0x00000101u,0x00000001u},{0x00000001u,0x00000000u,0x00000001u,0x01810101u,0x02002000u,0x00000000u,0x00000000u,0x02020000u,0x00100000u,0x00000000u,0x00000001u,0x01000001u,0x00000001u,0x00000000u,0x01000001u,0x00000101u},{0x01810101u,0x00000001u,0x00000000u,0x00000001u,0x02020000u,0x02002000u,0x00000000u,0x00000000u,0x01000001u,0x00100000u,0x00000000u,0x00000001u,0x00000101u,0x00000001u,0x00000000u,0x01000001u} };
static const uint64_t M64[4][16] = { {0x0000000000000001ULL,0x0001800100010001ULL,0x0000000000000001ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000020000000002ULL,0x0002000000000002ULL,0x0000000000000000ULL,0x0000000000000001ULL,0x0000000000000000ULL,0x0000010000000000ULL,0x0001000000000001ULL,0x0000000000010001ULL,0x0001000000000001ULL,0x0000000000000000ULL,0x0000000000000001ULL},{0x0000000000000000ULL,0x0000000000000001ULL,0x0001800100010001ULL,0x0000000000000001ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000020000000002ULL,0x0002000000000002ULL,0x0001000000000001ULL,0x0000000000000001ULL,0x0000000000000000ULL,0x0000010000000000ULL,0x0000000000000001ULL,0x0000000000010001ULL,0x0001000000000001ULL,0x0000000000000000ULL},{0x0000000000000001ULL,0x0000000000000000ULL,0x0000000000000001ULL,0x0001800100010001ULL,0x0002000000000002ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000020000000002ULL,0x0000010000000000ULL,0x0001000000000001ULL,0x0000000000000001ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000001ULL,0x0000000000010001ULL,0x0001000000000001ULL},{0x0001800100010001ULL,0x0000000000000001ULL,0x0000000000000000ULL,0x0000000000000001ULL,0x0000020000000002ULL,0x0002000000000002ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000010000000000ULL,0x0001000000000001ULL,0x0000000000000001ULL,0x0001000000000001ULL,0x0000000000000000ULL,0x0000000000000001ULL,0x0000000000010001ULL} };

int main(){
    uint64_t N = 1ULL << 25;
    // 1. REAL FIXED-IV `BLAKE3` `2.5r` (35.7% OF FULL 7-ROUND BLAKE3!!) across ALL 16 `Δm[w]=MSB` x ALL 4 `LAT_w=1` masks!
    printf("=== WAVE 25A-1: LIVE REAL FIXED-IV `BLAKE3` `2.5r` (`35.7%%` OF FULL!) ALL-16-WORD `LAT_w=1` `20`-BIT MASKS (N=2^25) ===\n");
    double b3_best=0; int b3_w=0, b3_m=0, b3_sig=0;
    for(int mw=0; mw<16; mw++){
        int64_t bias[4]={0};
        #pragma omp parallel
        {
            int64_t lb[4]={0};
            uint64_t seed=0x25a1ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + mw*997);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint32_t m1[16], m2[16];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); m1[i]=(uint32_t)r; m1[i+1]=(uint32_t)(r>>32); }
                memcpy(m2,m1,64); m2[mw]^=0x80000000u;
                uint32_t v1[16]={IV32[0],IV32[1],IV32[2],IV32[3],IV32[4],IV32[5],IV32[6],IV32[7],IV32[0],IV32[1],IV32[2],IV32[3],0,0,64,11};
                uint32_t v2[16]; memcpy(v2,v1,64);
                for(int hr=0; hr<5; hr++){
                    const uint8_t *s=B3_SIG[hr/2];
                    if((hr&1)==0){ G32(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G32(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G32(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G32(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                    G32(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G32(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G32(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G32(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }
                    else         { G32(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G32(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G32(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G32(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                    G32(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G32(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G32(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G32(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }
                }
                for(int mi=0;mi<4;mi++){ int p=0; for(int i=0;i<16;i++) if(M32[mi][i]) p^=__builtin_popcount((v1[i]^v2[i])&M32[mi][i]); lb[mi]+=(p&1)?-1:1; }
            }
            #pragma omp critical
            for(int mi=0;mi<4;mi++) bias[mi]+=lb[mi];
        }
        double mm=0; int bm=0;
        for(int mi=0;mi<4;mi++){ double v=fabs((double)bias[mi]/N); if(v>mm){mm=v;bm=mi;} }
        if(mm*sqrt((double)N)>=6.0){ b3_sig++; printf("  FIXED-IV BLAKE3 2.5r Δm[%2d]=MSB (c%d): |corr|=2^%6.2f (%7.1fσ!!) *** LIVE 2.5r FIXED-IV BLAKE3 DL!! ***\n", mw, 8+bm, log2(mm), mm*sqrt((double)N)); }
        if(mm>b3_best){b3_best=mm;b3_w=mw;b3_m=bm;}
    }
    printf("  BLAKE3 FIXED-IV 2.5r SUMMARY: %2d/16 words >=6σ | best Δm[%2d] (c%d) = 2^%.2f (%.1fσ)\n", b3_sig, b3_w, 8+b3_m, log2(max(1e-12,b3_best)), b3_best*sqrt((double)N));

    // 2. REAL FIXED-IV `BLAKE2s` `2.5r` across ALL 16 `Δm[w]=MSB`!
    printf("\n=== WAVE 25A-2: LIVE REAL FIXED-IV RFC 7693 `BLAKE2s` `2.5r` ALL-16-WORD `LAT_w=1` `20`-BIT MASKS (N=2^25) ===\n");
    double b2s_best=0; int b2s_w=0, b2s_m=0, b2s_sig=0;
    for(int mw=0; mw<16; mw++){
        int64_t bias[4]={0};
        #pragma omp parallel
        {
            int64_t lb[4]={0};
            uint64_t seed=0x25a2ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + mw*997);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint32_t m1[16], m2[16];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); m1[i]=(uint32_t)r; m1[i+1]=(uint32_t)(r>>32); }
                memcpy(m2,m1,64); m2[mw]^=0x80000000u;
                uint32_t v1[16]={IV32[0]^0x01010020u,IV32[1],IV32[2],IV32[3],IV32[4],IV32[5],IV32[6],IV32[7],IV32[0],IV32[1],IV32[2],IV32[3],IV32[4]^64u,IV32[5],~IV32[6],IV32[7]};
                uint32_t v2[16]; memcpy(v2,v1,64);
                for(int hr=0; hr<5; hr++){
                    const uint8_t *s=B2_SIG[hr/2];
                    if((hr&1)==0){ G32(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G32(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G32(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G32(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                    G32(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G32(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G32(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G32(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }
                    else         { G32(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G32(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G32(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G32(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                    G32(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G32(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G32(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G32(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }
                }
                for(int mi=0;mi<4;mi++){ int p=0; for(int i=0;i<16;i++) if(M32[mi][i]) p^=__builtin_popcount((v1[i]^v2[i])&M32[mi][i]); lb[mi]+=(p&1)?-1:1; }
            }
            #pragma omp critical
            for(int mi=0;mi<4;mi++) bias[mi]+=lb[mi];
        }
        double mm=0; int bm=0;
        for(int mi=0;mi<4;mi++){ double v=fabs((double)bias[mi]/N); if(v>mm){mm=v;bm=mi;} }
        if(mm*sqrt((double)N)>=6.0){ b2s_sig++; printf("  FIXED-IV BLAKE2s 2.5r Δm[%2d]=MSB (c%d): |corr|=2^%6.2f (%7.1fσ!!) *** LIVE 2.5r FIXED-IV BLAKE2s DL!! ***\n", mw, 8+bm, log2(mm), mm*sqrt((double)N)); }
        if(mm>b2s_best){b2s_best=mm;b2s_w=mw;b2s_m=bm;}
    }
    printf("  BLAKE2s FIXED-IV 2.5r SUMMARY: %2d/16 words >=6σ | best Δm[%2d] (c%d) = 2^%.2f (%.1fσ)\n", b2s_sig, b2s_w, 8+b2s_m, log2(max(1e-12,b2s_best)), b2s_best*sqrt((double)N));

    // 3. REAL FIXED-IV `BLAKE2b` **`3.0r` (`6` HALF-ROUNDS!!)** across ALL 16 `Δm[w]=MSB`!
    printf("\n=== WAVE 25A-3: LIVE REAL FIXED-IV RFC 7693 `BLAKE2b` **`3.0r` (`6` HR!)** ALL-16-WORD `LAT_w=1` `20`-BIT MASKS (N=2^25) ===\n");
    double b2b_best=0; int b2b_w=0, b2b_m=0, b2b_sig=0;
    for(int mw=0; mw<16; mw++){
        int64_t bias[4]={0};
        #pragma omp parallel
        {
            int64_t lb[4]={0};
            uint64_t seed=0x25a3ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + mw*997);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint64_t m1[16], m2[16]; for(int i=0;i<16;i++) m1[i]=splitmix64(seed);
                memcpy(m2,m1,128); m2[mw]^=(1ULL<<63);
                uint64_t v1[16], v2[16];
                for(int i=0;i<8;i++){ v1[i]=IV64[i]; v1[i+8]=IV64[i]; }
                v1[0]^=0x01010040ULL; v1[12]^=128ULL; v1[14]=~v1[14]; memcpy(v2,v1,128);
                for(int hr=0; hr<6; hr++){
                    const uint8_t *s=B2_SIG[hr/2];
                    if((hr&1)==0){ G64(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G64(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G64(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G64(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                    G64(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G64(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G64(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G64(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }
                    else         { G64(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G64(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G64(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G64(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                    G64(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G64(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G64(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G64(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }
                }
                for(int mi=0;mi<4;mi++){ int p=0; for(int i=0;i<16;i++) if(M64[mi][i]) p^=__builtin_popcountll((v1[i]^v2[i])&M64[mi][i]); lb[mi]+=(p&1)?-1:1; }
            }
            #pragma omp critical
            for(int mi=0;mi<4;mi++) bias[mi]+=lb[mi];
        }
        double mm=0; int bm=0;
        for(int mi=0;mi<4;mi++){ double v=fabs((double)bias[mi]/N); if(v>mm){mm=v;bm=mi;} }
        if(mm*sqrt((double)N)>=6.0){ b2b_sig++; printf("  FIXED-IV BLAKE2b 3.0r Δm[%2d]=MSB (c%d): |corr|=2^%6.2f (%7.1fσ!!) *** LIVE 3.0r FIXED-IV BLAKE2b DL!! ***\n", mw, 8+bm, log2(mm), mm*sqrt((double)N)); }
        if(mm>b2b_best){b2b_best=mm;b2b_w=mw;b2b_m=bm;}
    }
    printf("  BLAKE2b FIXED-IV 3.0r SUMMARY: %2d/16 words >=6σ | best Δm[%2d] (c%d) = 2^%.2f (%.1fσ)\n", b2b_sig, b2b_w, 8+b2b_m, log2(max(1e-12,b2b_best)), b2b_best*sqrt((double)N));
    return 0;
}
