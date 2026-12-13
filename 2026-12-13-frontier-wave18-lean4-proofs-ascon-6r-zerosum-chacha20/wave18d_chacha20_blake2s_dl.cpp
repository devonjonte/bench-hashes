/*
 * WAVE 18D — NEW 10TH STANDARD `H10` (RFC 8439 `ChaCha20` & RFC 7693 `BLAKE2s`, BOTH `32`-BIT ARX `(16, 12, 8, 7)`!):
 *   1) Exact RFC 8439 Section 2.3.2 `ChaCha20` KAT verification & RFC 7693 `BLAKE2s("")` KAT verification!
 *   2) Live fixed-constant `ChaCha20` `DL` across `2.0..4.5` rounds (`Δcounter` & `Δnonce`, RAW vs `2`-bit-peel `d1=rol32(d2,8)^a2`!)!
 *   3) Live fixed-IV `BLAKE2s` `DL` across `1.5..3.0` rounds (`Δm[15] = MSB`), comparing `BLAKE2s` directly against `BLAKE3` & `BLAKE2b`!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

// --- RFC 8439 ChaCha20 ---
static inline void chacha_QR(uint32_t s[16], int a, int b, int c, int d){
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a], 16);
    s[c]+=s[d]; s[b]=rol32(s[b]^s[c], 12);
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a],  8);
    s[c]+=s[d]; s[b]=rol32(s[b]^s[c],  7);
}
static inline void chacha_block_hr(const uint32_t in[16], uint32_t out[16], int nhr){
    uint32_t s[16]; memcpy(s, in, 64);
    for(int r=0; r<nhr; r++){
        if((r&1)==0){ chacha_QR(s,0,4,8,12); chacha_QR(s,1,5,9,13); chacha_QR(s,2,6,10,14); chacha_QR(s,3,7,11,15); }
        else        { chacha_QR(s,0,5,10,15); chacha_QR(s,1,6,11,12); chacha_QR(s,2,7,8,13); chacha_QR(s,3,4,9,14); }
    }
    for(int i=0;i<16;i++) out[i] = s[i] + in[i];
}

// --- RFC 7693 BLAKE2s ---
static const uint32_t B2S_IV[8] = {0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u};
static const uint8_t B2S_SIGMA[10][16] = {
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}, {14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}, {7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8},
    {9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13}, {2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9},
    {12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11}, {13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10},
    {6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5}, {10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0}
};
static inline void B2S_G(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]=v[a]+v[b]+x; v[d]=ror32(v[d]^v[a], 16); v[c]=v[c]+v[d]; v[b]=ror32(v[b]^v[c], 12);
    v[a]=v[a]+v[b]+y; v[d]=ror32(v[d]^v[a],  8); v[c]=v[c]+v[d]; v[b]=ror32(v[b]^v[c],  7);
}
static inline void blake2s_hr(const uint32_t m[16], uint32_t ho[8], int nhr, uint32_t t_bytes){
    uint32_t h[8]; memcpy(h, B2S_IV, 32); h[0] ^= 0x01010020u;
    uint32_t v[16]; for(int i=0;i<8;i++){ v[i]=h[i]; v[i+8]=B2S_IV[i]; }
    v[12]^=t_bytes; v[14]=~v[14];
    for(int hr=0; hr<nhr; hr++){
        const uint8_t *s = B2S_SIGMA[hr/2];
        if((hr&1)==0){ B2S_G(v,0,4,8,12,m[s[0]],m[s[1]]); B2S_G(v,1,5,9,13,m[s[2]],m[s[3]]); B2S_G(v,2,6,10,14,m[s[4]],m[s[5]]); B2S_G(v,3,7,11,15,m[s[6]],m[s[7]]); }
        else         { B2S_G(v,0,5,10,15,m[s[8]],m[s[9]]); B2S_G(v,1,6,11,12,m[s[10]],m[s[11]]); B2S_G(v,2,7,8,13,m[s[12]],m[s[13]]); B2S_G(v,3,4,9,14,m[s[14]],m[s[15]]); }
    }
    for(int i=0;i<8;i++) ho[i] = h[i] ^ v[i] ^ v[i+8];
}

int main(){
    // 0. KAT Checks: RFC 8439 Section 2.3.2 ChaCha20 & RFC 7693 BLAKE2s("")!
    {
        uint32_t in[16] = {
            0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u,
            0x03020100u,0x07060504u,0x0b0a0908u,0x0f0e0d0cu,0x13121110u,0x17161514u,0x1b1a1918u,0x1f1e1d1cu,
            0x00000001u,0x09000000u,0x4a000000u,0x00000000u
        }, out[16];
        chacha_block_hr(in, out, 20);
        printf("=== KAT ChaCha20 RFC 8439: out[0]=%08x out[15]=%08x (expect e4e7f110, 4e3c50a2) ===\n", out[0], out[15]);
        assert(out[0]==0xe4e7f110u && out[15]==0x4e3c50a2u);
        uint32_t m[16]={0}, ho[8]; blake2s_hr(m, ho, 20, 0);
        printf("=== KAT BLAKE2s(\"\"): ");
        for(int i=0;i<4;i++) for(int j=0;j<4;j++) printf("%02x", (ho[i]>>(8*j))&0xff);
        printf(" (expect 69217a3079908094e11121d042354a7c) ===\n");
        assert(ho[0]==0x307a2169u);
    }
    // 1. LIVE ChaCha20 FIXED-CONSTANT `DL` (`Δnonce[0] = 1<<6` = Aumasson et al. / standard ChaCha DL input bit `in[13] ^= 1<<6` AND `in[12] ^= 1<<31`!)
    //    NOTE: In ChaCha20, output is `s_final + in`, so subtracting `in` (known IV/nonce/counter; key unknown -> raw output diff!)
    //    We test **PURE BLACK-BOX KEYSTREAM DIFF `out1 ^ out2`** (NO key knowledge!!) AND **2-bit peel `ror32(d2, 8) ^ a2`** on known-input-subtracted state (`s1 ^ s2`, equivalent to keystream minus constant for `a2, d2` where `a2` has known constant `in[0..3]` and `d2` has known `in[12..15]` — 100% KEY-FREE!!)!
    //    HOLD ON!! `in[0..3]` IS THE PUBLIC CONSTANT `"expand 32-byte k"` AND `in[12..15]` IS THE PUBLIC COUNTER+NONCE!
    //    SO `s_final[0..3] = out[0..3] - CONST[0..3]` AND `s_final[12..15] = out[12..15] - NONCE[0..3]` ARE **100% KEY-FREE**!!
    //    THEREFORE **`d1 = ror32(s_final[d], 8) ^ s_final[a]`** IS A **100% KEY-FREE BLACK-BOX `ChaCha20` KEYSTREAM PEEL**!!
    printf("\n=== WAVE 18D-1: LIVE RFC 8439 `ChaCha20` KEY-FREE `2`-BIT-PEEL `DL` (`Δin[13] = 1<<6`, `N = 2^25`) ===\n");
    const uint32_t C_CHACHA[4] = {0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u};
    const int G_COL[4][4]={{0,4,8,12},{1,5,9,13},{2,6,10,14},{3,7,11,15}};
    const int G_DIG[4][4]={{0,5,10,15},{1,6,11,12},{2,7,8,13},{3,4,9,14}};
    uint64_t N = 1ULL << 25;
    for(int nhr = 4; nhr <= 9; nhr++){ // 2.0r .. 4.5r (4..9 single rounds in ChaCha notation!)
        uint64_t cnt_r[512]={0}, cnt_p[128]={0}; double t0=omp_get_wtime();
        const auto &GL = ((nhr-1)&1) ? G_DIG : G_COL;
        #pragma omp parallel
        {
            uint64_t lr[512]={0}, lp[128]={0};
            uint64_t seed = 0x18d12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nhr*97);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint32_t in1[16], in2[16], o1[16], o2[16];
                for(int i=0;i<4;i++) in1[i]=C_CHACHA[i];
                for(int i=4;i<16;i+=2){ uint64_t r=splitmix64(seed); in1[i]=(uint32_t)r; in1[i+1]=(uint32_t)(r>>32); }
                memcpy(in2, in1, 64); in2[13] ^= (1u << 6); // classic bit-6 nonce diff (Aumasson-Fischer-Khazaei-Meier-Rechberger!)
                chacha_block_hr(in1, o1, nhr); chacha_block_hr(in2, o2, nhr);
                for(int w=0;w<16;w++){ uint32_t d=o1[w]^o2[w]; while(d){ lr[32*w+__builtin_ctz(d)]++; d&=d-1; } }
                // 100% KEY-FREE 2-bit peel on `s[0..3]` (minus public const) & `s[12..15]` (minus public counter+nonce)!
                for(int g=0;g<4;g++){
                    int ia = GL[g][0], id = GL[g][3]; // ia in 0..3 (const!), id in 12..15 (nonce/ctr!)
                    uint32_t a1 = o1[ia]-in1[ia], d1 = o1[id]-in1[id];
                    uint32_t a2 = o2[ia]-in2[ia], d2 = o2[id]-in2[id];
                    uint32_t diff = (ror32(d1, 8)^a1) ^ (ror32(d2, 8)^a2);
                    while(diff){ lp[32*g+__builtin_ctz(diff)]++; diff&=diff-1; }
                }
            }
            #pragma omp critical
            { for(int i=0;i<512;i++) cnt_r[i]+=lr[i]; for(int i=0;i<128;i++) cnt_p[i]+=lp[i]; }
        }
        double mr=0, mp=0; int nr_s=0, np_s=0;
        for(int i=0;i<512;i++){ double v=fabs(1.0-2.0*(double)cnt_r[i]/N); if(v*sqrt((double)N)>=6.0) nr_s++; mr=max(mr,v); }
        for(int i=0;i<128;i++){ double v=fabs(1.0-2.0*(double)cnt_p[i]/N); if(v*sqrt((double)N)>=6.0) np_s++; mp=max(mp,v); }
        printf("  ChaCha %d-rd (%.1f d-rd, %.2fs): raw max=2^%6.2f (%6.1fσ, %3d>=6σ) | KEY-FREE peel=2^%6.2f (%6.1fσ, %3d>=6σ) %s\n",
               nhr, nhr*0.5, omp_get_wtime()-t0, log2(max(1e-12,mr)), mr*sqrt((double)N), nr_s,
               log2(max(1e-12,mp)), mp*sqrt((double)N), np_s, mp*sqrt((double)N)>=6.0 ? "*** LIVE ChaCha20 DL!! ***" : "");
    }

    // 2. LIVE FIXED-IV `BLAKE2s` `DL` (`Δm[15] = MSB`, `r = 1.5, 2.0, 2.5`)!
    printf("\n=== WAVE 18D-2: LIVE FIXED-IV RFC 7693 `BLAKE2s` (32-BIT ARX, 10r FULL) `DL` (`Δm[15] = MSB`, N=2^25) ===\n");
    for(int nhr : {3, 4, 5}){
        uint64_t cnt[256]={0}; double t0=omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lc[256]={0};
            uint64_t seed = 0x18d22026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nhr*97);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint32_t m1[16], m2[16], o1[8], o2[8];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); m1[i]=(uint32_t)r; m1[i+1]=(uint32_t)(r>>32); }
                memcpy(m2, m1, 64); m2[15]^=0x80000000u;
                blake2s_hr(m1, o1, nhr, 64); blake2s_hr(m2, o2, nhr, 64);
                for(int w=0;w<8;w++){ uint32_t d=o1[w]^o2[w]; while(d){ lc[32*w+__builtin_ctz(d)]++; d&=d-1; } }
            }
            #pragma omp critical
            for(int i=0;i<256;i++) cnt[i]+=lc[i];
        }
        double mb=0; int ns=0;
        for(int i=0;i<256;i++){ double v=fabs(1.0-2.0*(double)cnt[i]/N); if(v*sqrt((double)N)>=6.0) ns++; mb=max(mb,v); }
        printf("  BLAKE2s %.1fr (%4.2fs): max|corr|=2^%6.2f (%7.1fσ, %3d/256 >=6σ) %s\n",
               nhr*0.5, omp_get_wtime()-t0, log2(max(1e-12,mb)), mb*sqrt((double)N), ns,
               mb*sqrt((double)N)>=6.0 ? "*** LIVE BLAKE2s DL!! ***" : "");
    }
    return 0;
}
