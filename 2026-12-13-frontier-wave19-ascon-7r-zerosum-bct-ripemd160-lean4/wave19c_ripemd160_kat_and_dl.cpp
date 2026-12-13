/*
 * WAVE 19C — NEW 11TH INTERNATIONAL STANDARD `H11`: ISO/IEC 10118-3 `RIPEMD-160` (Bitcoin `HASH160`, Dual-Parallel-Line `80`-Step ARX!)
 *   1) Exact KAT check on `RIPEMD-160("") = 9c1185a5c5e9fc54612808977ee8f548b2258d31`!
 *   2) Exhaustive all-16-word `ΔM[w] = MSB` dual-line `DL` scan across Steps `20..26` (`N = 2^24`/word)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

static const uint32_t RMD_IV[5] = {0x67452301u,0xefcdab89u,0x98badcfeu,0x10325476u,0xc3d2e1f0u};
static const uint8_t RL[80] = {
    0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15, 7,4,13,1,10,6,15,3,12,0,9,5,2,14,11,8,
    3,10,14,4,9,15,8,1,2,7,0,6,13,11,5,12, 1,9,11,10,0,8,12,4,13,3,7,15,14,5,6,2,
    4,0,5,9,7,12,2,10,14,1,3,8,11,6,15,13
};
static const uint8_t RR[80] = {
    5,14,7,0,9,2,11,4,13,6,15,8,1,10,3,12, 6,11,3,7,0,13,5,10,14,15,8,12,4,9,1,2,
    15,5,1,3,7,14,6,9,11,8,12,2,10,0,4,13, 8,6,4,1,3,11,15,0,5,12,2,13,9,7,10,14,
    12,15,10,4,1,5,8,7,6,2,13,14,0,3,9,11
};
static const uint8_t SL[80] = {
    11,14,15,12,5,8,7,9,11,13,14,15,6,7,9,8, 7,6,8,13,11,9,7,15,7,12,15,9,11,7,13,12,
    11,13,6,7,14,9,13,15,14,8,13,6,5,12,7,5, 11,12,14,15,14,15,9,8,9,14,5,6,8,6,5,12,
    9,15,5,11,6,8,13,12,5,12,13,14,11,8,5,6
};
static const uint8_t SR[80] = {
    8,9,9,11,13,15,15,5,7,7,8,11,14,14,12,6, 9,13,15,7,12,8,9,11,7,7,12,7,6,15,13,11,
    9,7,15,11,8,6,6,14,12,13,5,14,13,13,7,5, 15,5,8,11,14,14,6,14,6,9,12,9,12,5,15,8,
    8,5,12,9,12,5,14,6,8,13,6,5,15,13,11,11
};
static inline uint32_t f_rmd(int j, uint32_t x, uint32_t y, uint32_t z){
    if(j<16) return x^y^z;
    if(j<32) return (x&y)|((~x)&z);
    if(j<48) return (x|(~y))^z;
    if(j<64) return (x&z)|(y&(~z));
    return x^(y|(~z));
}
static inline uint32_t KL(int j){ static const uint32_t k[5]={0x00000000u,0x5a827999u,0x6ed9eba1u,0x8f1bbcdcu,0xa953fd4eu}; return k[j/16]; }
static inline uint32_t KR(int j){ static const uint32_t k[5]={0x50a28be6u,0x5c4dd124u,0x6d703ef3u,0x7a6d76e9u,0x00000000u}; return k[j/16]; }

static inline void ripemd160_compress(const uint32_t X[16], uint32_t out[5], int nr){
    uint32_t al=RMD_IV[0],bl=RMD_IV[1],cl=RMD_IV[2],dl=RMD_IV[3],el=RMD_IV[4];
    uint32_t ar=RMD_IV[0],br=RMD_IV[1],cr=RMD_IV[2],dr=RMD_IV[3],er=RMD_IV[4];
    for(int j=0; j<nr; j++){
        uint32_t t = rol32(al + f_rmd(j, bl, cl, dl) + X[RL[j]] + KL(j), SL[j]) + el;
        al=el; el=dl; dl=rol32(cl, 10); cl=bl; bl=t;
        t = rol32(ar + f_rmd(79-j, br, cr, dr) + X[RR[j]] + KR(j), SR[j]) + er;
        ar=er; er=dr; dr=rol32(cr, 10); cr=br; br=t;
    }
    uint32_t t = RMD_IV[1] + cl + dr;
    out[1] = RMD_IV[2] + dl + er;
    out[2] = RMD_IV[3] + el + ar;
    out[3] = RMD_IV[4] + al + br;
    out[4] = RMD_IV[0] + bl + cr;
    out[0] = t;
}

int main(){
    {
        uint32_t X[16]={0}; X[0]=0x00000080u; uint32_t o[5];
        ripemd160_compress(X, o, 80);
        printf("=== KAT RIPEMD-160(\"\"): ");
        for(int i=0;i<5;i++) for(int j=0;j<4;j++) printf("%02x", (o[i]>>(8*j))&0xff);
        printf(" (expect 9c1185a5c5e9fc54612808977ee8f548b2258d31) ===\n");
        assert(o[0]==0xa585119cu && o[4]==0x318d25b2u);
    }
    printf("\n=== WAVE 19C: LIVE FIXED-IV ISO `RIPEMD-160` DUAL-LINE `DL` (ALL 16 WORDS SCAN AT r=20..26, N=2^24) ===\n");
    uint64_t N = 1ULL << 24;
    for(int nr : {20, 22, 23, 24, 25, 26}){
        double best=0; int bw=-1, bbit=-1, nsig_w=0; double t0=omp_get_wtime();
        for(int mw=0; mw<16; mw++){
            uint64_t cnt[160]={0};
            #pragma omp parallel
            {
                uint64_t lc[160]={0};
                uint64_t seed = 0x19c02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nr*1009 + mw*37);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint32_t X1[16], X2[16], o1[5], o2[5];
                    for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); X1[i]=(uint32_t)r; X1[i+1]=(uint32_t)(r>>32); }
                    memcpy(X2, X1, 64); X2[mw]^=0x80000000u;
                    ripemd160_compress(X1, o1, nr); ripemd160_compress(X2, o2, nr);
                    for(int w=0;w<5;w++){ uint32_t d=o1[w]^o2[w]; while(d){ lc[32*w+__builtin_ctz(d)]++; d&=d-1; } }
                }
                #pragma omp critical
                for(int i=0;i<160;i++) cnt[i]+=lc[i];
            }
            double m=0; int bb=0;
            for(int i=0;i<160;i++){ double v=fabs(1.0-2.0*(double)cnt[i]/N); if(v>m){m=v;bb=i;} }
            if(m*sqrt((double)N)>=6.0) nsig_w++;
            if(m>best){best=m;bw=mw;bbit=bb;}
        }
        printf("  RIPEMD-160 r=%2d (%4.2fs): %2d/16 words >=6σ | best X[%2d] -> max|corr|=2^%6.2f (%7.1fσ, w%d.b%02d) %s\n",
               nr, omp_get_wtime()-t0, nsig_w, bw, log2(max(1e-12,best)), best*sqrt((double)N), bbit/32, bbit%32,
               best*sqrt((double)N)>=6.0 ? "*** LIVE RIPEMD-160 DL!! ***" : "");
    }
    return 0;
}
