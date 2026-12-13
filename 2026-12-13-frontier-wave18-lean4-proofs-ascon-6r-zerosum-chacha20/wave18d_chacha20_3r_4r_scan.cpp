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
static inline void chacha_block_hr(const uint32_t in[16], uint32_t out[16], int nhr){
    uint32_t s[16]; memcpy(s, in, 64);
    for(int r=0; r<nhr; r++){
        if((r&1)==0){ chacha_QR(s,0,4,8,12); chacha_QR(s,1,5,9,13); chacha_QR(s,2,6,10,14); chacha_QR(s,3,7,11,15); }
        else        { chacha_QR(s,0,5,10,15); chacha_QR(s,1,6,11,12); chacha_QR(s,2,7,8,13); chacha_QR(s,3,4,9,14); }
    }
    for(int i=0;i<16;i++) out[i] = s[i] + in[i];
}
int main(){
    const uint32_t C_CHACHA[4] = {0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u};
    const int G_COL[4][4]={{0,4,8,12},{1,5,9,13},{2,6,10,14},{3,7,11,15}};
    const int G_DIG[4][4]={{0,5,10,15},{1,6,11,12},{2,7,8,13},{3,4,9,14}};
    uint64_t N = 1ULL << 25;
    printf("=== WAVE 18D-1b: LIVE RFC 8439 `ChaCha20` `Δin[12] = MSB` (`2, 3, 4, 5` SINGLE ROUNDS, N=2^25) ===\n");
    for(int nhr = 2; nhr <= 5; nhr++){
        uint64_t cnt_r[512]={0}, cnt_p[128]={0}; double t0=omp_get_wtime();
        const auto &GL = ((nhr-1)&1) ? G_DIG : G_COL;
        #pragma omp parallel
        {
            uint64_t lr[512]={0}, lp[128]={0};
            uint64_t seed = 0x18d32026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nhr*97);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint32_t in1[16], in2[16], o1[16], o2[16];
                for(int i=0;i<4;i++) in1[i]=C_CHACHA[i];
                for(int i=4;i<16;i+=2){ uint64_t r=splitmix64(seed); in1[i]=(uint32_t)r; in1[i+1]=(uint32_t)(r>>32); }
                memcpy(in2, in1, 64); in2[12] ^= 0x80000000u; // counter MSB!
                chacha_block_hr(in1, o1, nhr); chacha_block_hr(in2, o2, nhr);
                for(int w=0;w<16;w++){ uint32_t d=o1[w]^o2[w]; while(d){ lr[32*w+__builtin_ctz(d)]++; d&=d-1; } }
                for(int g=0;g<4;g++){
                    int ia = GL[g][0], id = GL[g][3];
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
        printf("  ChaCha %d-rd (%.1f d-rd, %.2fs): raw max=2^%6.2f (%7.1fσ, %3d>=6σ) | KEY-FREE peel=2^%6.2f (%7.1fσ, %3d>=6σ) %s\n",
               nhr, nhr*0.5, omp_get_wtime()-t0, log2(max(1e-12,mr)), mr*sqrt((double)N), nr_s,
               log2(max(1e-12,mp)), mp*sqrt((double)N), np_s,
               (mr*sqrt((double)N)>=6.0 || mp*sqrt((double)N)>=6.0) ? "*** LIVE ChaCha20 DL!! ***" : "");
    }
    return 0;
}
