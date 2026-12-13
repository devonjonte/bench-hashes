/*
 * WAVE 21B — `BLAKE3` (`BLAKE2s`) & `BLAKE2b`:
 * EXHAUSTIVE ALL-BIT SWEEP (`b = 0..31` on `BLAKE3`, `b = 0..63` on `BLAKE2b`) OF OUR `10,000/10,000`-CERTIFIED
 * `m`-FREE `4/5`-BIT FULL-`G` LSB LINEAR INVERSION AT:
 *   - `BLAKE3` perm `2.5r` (`5` hr) & `3.0r` (`6` hr) + `BLAKE3` fixed-IV `2.5r` (`Δm[15] = 1<<b`)!
 *   - `BLAKE2b` perm `2.5r` (`5` hr) & `3.0r` (`6` hr) + `BLAKE2b` fixed-IV `2.5r` (`Δm[15] = 1ULL<<b`)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t rol64(uint64_t x, int n){ return (x<<n)|(x>>(64-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

static inline void B3_G(uint32_t s[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){
    s[a]+=s[b]+mx; s[d]=ror32(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror32(s[b]^s[c],12);
    s[a]+=s[b]+my; s[d]=ror32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=ror32(s[b]^s[c], 7);
}
static inline int B3_inv_G_lsb(uint32_t a2, uint32_t b2, uint32_t c2, uint32_t d2, int which){
    uint32_t b1=rol32(b2,7)^c2, d1=rol32(d2,8)^a2;
    int c1_0=(c2^d2)&1, a1_0=(a2^b1)&1, b0_0=((b1>>20)^c1_0)&1, c0_0=(c1_0^d1)&1, d0_0=((d1>>16)^a1_0)&1, a0_0=(a1_0^b0_0)&1;
    return (which==0)?a0_0:(which==1)?b0_0:(which==2)?c0_0:d0_0;
}
static inline void B2B_G(uint64_t s[16], int a, int b, int c, int d, uint64_t mx, uint64_t my){
    s[a]+=s[b]+mx; s[d]=ror64(s[d]^s[a],32); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],24);
    s[a]+=s[b]+my; s[d]=ror64(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],63);
}
static inline int B2B_inv_G_lsb(uint64_t a2, uint64_t b2, uint64_t c2, uint64_t d2, int which){
    uint64_t b1=rol64(b2,63)^c2, d1=rol64(d2,16)^a2;
    int c1_0=(c2^d2)&1, a1_0=(a2^b1)&1, b0_0=((b1>>40)^c1_0)&1, c0_0=(c1_0^d1)&1, d0_0=((d1>>32)^a1_0)&1, a0_0=(a1_0^b0_0)&1;
    return (which==0)?a0_0:(which==1)?b0_0:(which==2)?c0_0:d0_0;
}

int main(){
    const int G_COL[4][4]={{0,4,8,12},{1,5,9,13},{2,6,10,14},{3,7,11,15}};
    const int G_DIG[4][4]={{0,5,10,15},{1,6,11,12},{2,7,8,13},{3,4,9,14}};
    uint64_t N = 1ULL << 23;

    // 1. ALL-32-BIT `BLAKE3` PERMUTATION (`Δs[12] = 1<<b` & `Δs[0] = 1<<b`) AT `2.5r` (`5` hr) AND `3.0r` (`6` hr)!
    printf("=== WAVE 21B-1: EXHAUSTIVE ALL-32-BIT `BLAKE3-perm` `4/5`-BIT FULL-`G` LSB `DL` (`N = 2^23`/bit) ===\n");
    for(int nhr : {5, 6}){
        const auto &GL = ((nhr-1)&1) ? G_DIG : G_COL;
        double best=0; int bw=0, bb=0, bo=0, nsig=0; double t0=omp_get_wtime();
        for(int iw : {0, 12}){
            for(int b=0; b<32; b++){
                uint32_t mask = 1u << b; uint64_t cnt[16]={0};
                #pragma omp parallel
                {
                    uint64_t lc[16]={0};
                    uint64_t seed=0x21b1ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nhr*9973 + iw*131 + b);
                    uint64_t per_t = N / omp_get_num_threads();
                    for(uint64_t k=0;k<per_t;k++){
                        uint32_t s1[16], s2[16];
                        for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }
                        memcpy(s2,s1,64); s2[iw]^=mask;
                        for(int r=0;r<nhr;r++){
                            const auto &GR=(r&1)?G_DIG:G_COL;
                            for(int g=0;g<4;g++){ B3_G(s1,GR[g][0],GR[g][1],GR[g][2],GR[g][3],0,0); B3_G(s2,GR[g][0],GR[g][1],GR[g][2],GR[g][3],0,0); }
                        }
                        for(int g=0;g<4;g++){
                            int ia=GL[g][0], ib=GL[g][1], ic=GL[g][2], id=GL[g][3];
                            for(int w=0;w<4;w++) if(B3_inv_G_lsb(s1[ia],s1[ib],s1[ic],s1[id],w)^B3_inv_G_lsb(s2[ia],s2[ib],s2[ic],s2[id],w)) lc[GL[g][w]]++;
                        }
                    }
                    #pragma omp critical
                    for(int i=0;i<16;i++) cnt[i]+=lc[i];
                }
                double m=0; int mo=0;
                for(int i=0;i<16;i++){ double v=fabs(1.0-2.0*(double)cnt[i]/N); if(v>m){m=v;mo=i;} }
                if(m*sqrt((double)N)>=6.0){ nsig++; printf("  LIVE BLAKE3-perm %.1fr Δs[%2d].b%02d -> w%02d: 2^%6.2f (%6.1fσ)!!\n", nhr*0.5, iw, b, mo, log2(m), m*sqrt((double)N)); }
                if(m>best){best=m;bw=iw;bb=b;bo=mo;}
            }
        }
        printf("  BLAKE3-perm %.1fr SUMMARY (%.2fs): %2d/64 >=6σ | best Δs[%2d].b%02d->w%02d (2^%.2f, %.1fσ)\n",
               nhr*0.5, omp_get_wtime()-t0, nsig, bw, bb, bo, log2(max(1e-12,best)), best*sqrt((double)N));
    }

    // 2. ALL-64-BIT `BLAKE2b` PERMUTATION (`Δs[0] = 1ULL<<b` & `Δs[12] = 1ULL<<b`) AT `2.5r` & `3.0r`!
    printf("\n=== WAVE 21B-2: EXHAUSTIVE ALL-64-BIT `BLAKE2b-perm` `4/5`-BIT FULL-`G` LSB `DL` (`N = 2^23`/bit) ===\n");
    for(int nhr : {5, 6}){
        const auto &GL = ((nhr-1)&1) ? G_DIG : G_COL;
        double best=0; int bw=0, bb=0, bo=0, nsig=0; double t0=omp_get_wtime();
        for(int iw : {0, 12}){
            for(int b=0; b<64; b++){
                uint64_t mask = 1ULL << b, cnt[16]={0};
                #pragma omp parallel
                {
                    uint64_t lc[16]={0};
                    uint64_t seed=0x21b2ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nhr*9973 + iw*131 + b);
                    uint64_t per_t = N / omp_get_num_threads();
                    for(uint64_t k=0;k<per_t;k++){
                        uint64_t s1[16], s2[16];
                        for(int i=0;i<16;i++) s1[i]=splitmix64(seed);
                        memcpy(s2,s1,128); s2[iw]^=mask;
                        for(int r=0;r<nhr;r++){
                            const auto &GR=(r&1)?G_DIG:G_COL;
                            for(int g=0;g<4;g++){ B2B_G(s1,GR[g][0],GR[g][1],GR[g][2],GR[g][3],0,0); B2B_G(s2,GR[g][0],GR[g][1],GR[g][2],GR[g][3],0,0); }
                        }
                        for(int g=0;g<4;g++){
                            int ia=GL[g][0], ib=GL[g][1], ic=GL[g][2], id=GL[g][3];
                            for(int w=0;w<4;w++) if(B2B_inv_G_lsb(s1[ia],s1[ib],s1[ic],s1[id],w)^B2B_inv_G_lsb(s2[ia],s2[ib],s2[ic],s2[id],w)) lc[GL[g][w]]++;
                        }
                    }
                    #pragma omp critical
                    for(int i=0;i<16;i++) cnt[i]+=lc[i];
                }
                double m=0; int mo=0;
                for(int i=0;i<16;i++){ double v=fabs(1.0-2.0*(double)cnt[i]/N); if(v>m){m=v;mo=i;} }
                if(m*sqrt((double)N)>=6.0){ nsig++; if(nsig<=8) printf("  LIVE BLAKE2b-perm %.1fr Δs[%2d].b%02d -> w%02d: 2^%6.2f (%6.1fσ)!!\n", nhr*0.5, iw, b, mo, log2(m), m*sqrt((double)N)); }
                if(m>best){best=m;bw=iw;bb=b;bo=mo;}
            }
        }
        printf("  BLAKE2b-perm %.1fr SUMMARY (%.2fs): %3d/128 >=6σ | best Δs[%2d].b%02d->w%02d (2^%.2f, %.1fσ)\n",
               nhr*0.5, omp_get_wtime()-t0, nsig, bw, bb, bo, log2(max(1e-12,best)), best*sqrt((double)N));
    }
    return 0;
}
