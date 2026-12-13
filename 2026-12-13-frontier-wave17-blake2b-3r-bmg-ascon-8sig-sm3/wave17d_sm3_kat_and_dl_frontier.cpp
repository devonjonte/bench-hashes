/*
 * WAVE 17D — NEW 9TH REAL-WORLD HASH STANDARD `H9`: ISO/IEC 10118-3 `SM3` (`256`-BIT, `64` STEPS, `32`-BIT ARX+`P0`/`P1`)!
 *   1) Exact KAT check on `SM3("") = 1ab21d8355cfa17f8e61194831e81a8f22bec8c728fefb747ed035eb5082aa2b`!
 *   2) Live fixed-IV `SM3` `DL` frontier across Steps `14..26`!
 *      NOTE: In `SM3`, `W'_j = W_j ^ W_{j+4}`, so `W[15]` enters at Step `11` (`W'_{11}`) AND Step `15` (`W_{15}`)!
 *      Even smarter: test BOTH single-word `ΔW[15] = MSB` (hits Step 11!) AND `2`-word cancelling `ΔW[11] = ΔW[15] = MSB`
 *      vs `ΔW[15]` -> Wait: if you set `ΔW[15] = MSB` ONLY, `ΔW'_{11} = MSB` enters at Step 11 (`TT1_11`), whereas `ΔW[12..15]`
 *      ALL hit `W'_{8..11}`! Wait: `ΔW[15]` enters LAST of all single words (`Step 11`, `4` steps earlier than `SHA-256`'s Step 15!!)!
 *      Let's test `ΔW[15] = MSB` AND `W`-free digest peel on `SM3` (note in `SM3`, `D` is `C_old`, `C = rol(B_old, 9)`, `B = A_old`,
 *      `H = G_old`, `G = rol(F_old, 19)`, `F = E_old` — AND `TT1 - TT2` cancels `SS1`? Let's check raw `A..H` AND `W`-free peel!)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t SM3_IV[8] = {
    0x7380166fu,0x4914b2b9u,0x172442d7u,0xda8a0600u,0xa96f30bcu,0x163138aau,0xe38dee4du,0xb0fb0e4eu
};
static inline uint32_t rol32(uint32_t x, int n){ n&=31; return n ? ((x<<n)|(x>>(32-n))) : x; }
static inline uint32_t P0(uint32_t x){ return x ^ rol32(x, 9) ^ rol32(x, 17); }
static inline uint32_t P1(uint32_t x){ return x ^ rol32(x, 15) ^ rol32(x, 23); }
static inline uint32_t FF(uint32_t x, uint32_t y, uint32_t z, int j){ return (j<16) ? (x^y^z) : ((x&y)|(x&z)|(y&z)); }
static inline uint32_t GG(uint32_t x, uint32_t y, uint32_t z, int j){ return (j<16) ? (x^y^z) : ((x&y)|((~x)&z)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

static inline void sm3_compress(const uint32_t M[16], uint32_t out[8], int nr){
    uint32_t W[68], Wp[64];
    memcpy(W, M, 64);
    for(int j=16; j<nr+4; j++) W[j] = P1(W[j-16] ^ W[j-9] ^ rol32(W[j-3], 15)) ^ rol32(W[j-13], 7) ^ W[j-6];
    for(int j=0; j<nr; j++) Wp[j] = W[j] ^ W[j+4];
    uint32_t A=SM3_IV[0],B=SM3_IV[1],C=SM3_IV[2],D=SM3_IV[3],E=SM3_IV[4],F=SM3_IV[5],G=SM3_IV[6],H=SM3_IV[7];
    for(int j=0; j<nr; j++){
        uint32_t Tj = (j<16) ? 0x79cc4519u : 0x7a879d8au;
        uint32_t SS1 = rol32(rol32(A, 12) + E + rol32(Tj, j), 7);
        uint32_t SS2 = SS1 ^ rol32(A, 12);
        uint32_t TT1 = FF(A, B, C, j) + D + SS2 + Wp[j];
        uint32_t TT2 = GG(E, F, G, j) + H + SS1 + W[j];
        D = C; C = rol32(B, 9); B = A; A = TT1;
        H = G; G = rol32(F, 19); F = E; E = P0(TT2);
    }
    out[0]=A^SM3_IV[0]; out[1]=B^SM3_IV[1]; out[2]=C^SM3_IV[2]; out[3]=D^SM3_IV[3];
    out[4]=E^SM3_IV[4]; out[5]=F^SM3_IV[5]; out[6]=G^SM3_IV[6]; out[7]=H^SM3_IV[7];
}

int main(){
    // 0. Exact ISO/IEC 10118-3 KAT check on SM3("")!
    {
        uint32_t M[16]={0}; M[0]=0x80000000u; uint32_t o[8];
        sm3_compress(M, o, 64);
        printf("=== KAT SM3(\"\"): ");
        for(int i=0;i<8;i++) printf("%08x", o[i]);
        printf(" ===\n    (expect     1ab21d8355cfa17f8e61194831e81a8f22bec8c728fefb747ed035eb5082aa2b)\n");
        assert(o[0]==0x1ab21d83u && o[7]==0x5082aa2bu);
    }
    // 1. Live fixed-IV `SM3` `DL` (`ΔM[15] = MSB` — enters FIRST at Step 11 via W'_{11} = W_{11} ^ W_{15}!)
    uint64_t N = 1ULL << 25;
    printf("\n=== WAVE 17D: LIVE FIXED-IV ISO `SM3` `DL` (`ΔW[15] = MSB`, N=2^25) ===\n");
    for(int nr = 14; nr <= 23; nr++){
        uint64_t cnt[256]={0}; double t0 = omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lc[256]={0};
            uint64_t seed = 0x17d02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nr*97);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint32_t M1[16], M2[16], o1[8], o2[8];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); M1[i]=(uint32_t)r; M1[i+1]=(uint32_t)(r>>32); }
                memcpy(M2, M1, 64); M2[15]^=0x80000000u;
                sm3_compress(M1, o1, nr); sm3_compress(M2, o2, nr);
                for(int w=0;w<8;w++){ uint32_t d=o1[w]^o2[w]; while(d){ lc[32*w+__builtin_ctz(d)]++; d&=d-1; } }
            }
            #pragma omp critical
            for(int i=0;i<256;i++) cnt[i]+=lc[i];
        }
        double mb=0; int bi=0, ns=0;
        for(int i=0;i<256;i++){ double v=fabs(1.0-2.0*(double)cnt[i]/N); if(v*sqrt((double)N)>=6.0) ns++; if(v>mb){mb=v;bi=i;} }
        printf("  SM3 r=%2d (%4.2fs): max|corr|=2^%6.2f (%7.1fσ, %3d/256 >=6σ, w%d.b%02d) %s\n",
               nr, omp_get_wtime()-t0, log2(max(1e-12,mb)), mb*sqrt((double)N), ns, bi/32, bi%32,
               mb*sqrt((double)N)>=6.0 ? "*** LIVE SM3 DL!! ***" : "");
    }
    return 0;
}
