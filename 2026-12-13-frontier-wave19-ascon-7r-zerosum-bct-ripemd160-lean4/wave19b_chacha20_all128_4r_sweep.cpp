/*
 * WAVE 19B — `H10` (RFC 8439 `ChaCha20`):
 * EXHAUSTIVE ALL-`128`-BIT PUBLIC `(counter, nonce)` SWEEP (`in[12..15]`, bits `0..31`) AT **`4` SINGLE ROUNDS
 * (`2.0` DOUBLE ROUNDS)** WITH 100% KEY-FREE `2`-BIT PEEL (`N = 2^23`/bit, ~4s total!)!!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void chacha_QR(uint32_t s[16], int a, int b, int c, int d){
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a], 16); s[c]+=s[d]; s[b]=rol32(s[b]^s[c], 12);
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a],  8); s[c]+=s[d]; s[b]=rol32(s[b]^s[c],  7);
}
static inline void chacha_4r(const uint32_t in[16], uint32_t out[16]){
    uint32_t s[16]; memcpy(s, in, 64);
    for(int r=0; r<4; r++){
        if((r&1)==0){ chacha_QR(s,0,4,8,12); chacha_QR(s,1,5,9,13); chacha_QR(s,2,6,10,14); chacha_QR(s,3,7,11,15); }
        else        { chacha_QR(s,0,5,10,15); chacha_QR(s,1,6,11,12); chacha_QR(s,2,7,8,13); chacha_QR(s,3,4,9,14); }
    }
    for(int i=0;i<16;i++) out[i] = s[i] + in[i];
}

int main(){
    const uint32_t C_CHACHA[4] = {0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u};
    const int G_DIG[4][4]={{0,5,10,15},{1,6,11,12},{2,7,8,13},{3,4,9,14}};
    uint64_t N = 1ULL << 23;
    printf("=== WAVE 19B: EXHAUSTIVE ALL-128-BIT PUBLIC `(in[12..15])` SWEEP ON `4`-ROUND `ChaCha20` (`N=2^23`/bit) ===\n");
    double best_r=0, best_p=0; int br_w=0, br_b=0, bp_w=0, bp_b=0, sig_r=0, sig_p=0;
    double t0 = omp_get_wtime();
    for(int iw=12; iw<16; iw++){
        for(int b=0; b<32; b++){
            uint32_t mask = 1u << b;
            uint64_t cnt_r[512]={0}, cnt_p[128]={0};
            #pragma omp parallel
            {
                uint64_t lr[512]={0}, lp[128]={0};
                uint64_t seed = 0x19b02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + iw*9973 + b*97);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint32_t in1[16], in2[16], o1[16], o2[16];
                    for(int i=0;i<4;i++) in1[i]=C_CHACHA[i];
                    for(int i=4;i<16;i+=2){ uint64_t r=splitmix64(seed); in1[i]=(uint32_t)r; in1[i+1]=(uint32_t)(r>>32); }
                    memcpy(in2, in1, 64); in2[iw] ^= mask;
                    chacha_4r(in1, o1); chacha_4r(in2, o2);
                    for(int w=0;w<16;w++){ uint32_t d=o1[w]^o2[w]; while(d){ lr[32*w+__builtin_ctz(d)]++; d&=d-1; } }
                    for(int g=0;g<4;g++){
                        int ia=G_DIG[g][0], id=G_DIG[g][3];
                        uint32_t a1=o1[ia]-in1[ia], d1=o1[id]-in1[id], a2=o2[ia]-in2[ia], d2=o2[id]-in2[id];
                        uint32_t diff=(ror32(d1,8)^a1)^(ror32(d2,8)^a2);
                        while(diff){ lp[32*g+__builtin_ctz(diff)]++; diff&=diff-1; }
                    }
                }
                #pragma omp critical
                { for(int i=0;i<512;i++) cnt_r[i]+=lr[i]; for(int i=0;i<128;i++) cnt_p[i]+=lp[i]; }
            }
            double mr=0, mp=0;
            for(int i=0;i<512;i++) mr=max(mr, fabs(1.0-2.0*(double)cnt_r[i]/N));
            for(int i=0;i<128;i++) mp=max(mp, fabs(1.0-2.0*(double)cnt_p[i]/N));
            if(mr*sqrt((double)N)>=6.0){ sig_r++; printf("  LIVE 4r RAW:  in[%2d].b%02d -> 2^%6.2f (%6.1fσ)!!\n", iw, b, log2(mr), mr*sqrt((double)N)); }
            if(mp*sqrt((double)N)>=6.0){ sig_p++; printf("  LIVE 4r PEEL: in[%2d].b%02d -> 2^%6.2f (%6.1fσ)!!\n", iw, b, log2(mp), mp*sqrt((double)N)); }
            if(mr>best_r){best_r=mr; br_w=iw; br_b=b;}
            if(mp>best_p){best_p=mp; bp_w=iw; bp_b=b;}
        }
    }
    printf("  ALL-128-BIT 4-ROUND `ChaCha20` SUMMARY (%.2fs): sig_raw=%d/128, sig_peel=%d/128 | best_raw in[%d].b%02d (2^%.2f, %.1fσ) | best_peel in[%d].b%02d (2^%.2f, %.1fσ)\n",
           omp_get_wtime()-t0, sig_r, sig_p, br_w, br_b, log2(max(1e-12,best_r)), best_r*sqrt((double)N),
           bp_w, bp_b, log2(max(1e-12,best_p)), best_p*sqrt((double)N));
    return 0;
}
