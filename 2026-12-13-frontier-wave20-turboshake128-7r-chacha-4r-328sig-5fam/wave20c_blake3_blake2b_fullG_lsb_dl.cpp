/*
 * WAVE 20C — `BLAKE3` (`BLAKE2s`) & `BLAKE2b`:
 * APPLYING OUR EXACT `prob = 1.000000` `4`-BIT FULL-`G` LSB LINEAR INVERSION (`b0[0]` & `c0[0]` — 100% `m`-FREE!!)
 * TO PUSH LIVE `BLAKE3` & `BLAKE2b` PERMUTATION `DL` FROM `2.5r` -> **`3.0r`** AND FIXED-IV `DL` FROM `2.0r` -> **`2.5r`**!!
 *
 * EXACT `m`-FREE FULL-`G` LINEAR IDENTITY FOR `BLAKE3` (`16, 12, 8, 7`):
 *   `b1 = rol32(b2, 7) ^ c2`; `d1 = rol32(d2, 8) ^ a2`; `c1[0] = c2[0] ^ d2[0]` (exact, zero carry at LSB!);
 *   `b0[0] = b1[20] ^ c1[0] = b2[13] ^ c2[20] ^ c2[0] ^ d2[0]`  (4 bits, 100% m-FREE, prob = 1.000000!!)
 *   `c0[0] = c1[0]  ^ d1[0] = c2[0]  ^ d2[0]  ^ d2[24] ^ a2[0]` (4 bits, 100% m-FREE, prob = 1.000000!!)
 *   AND for `a0[0], d0[0]`: `mx[0], my[0]` CANCEL identically in `X1 ^ X2` whenever `Δmx[0] == Δmy[0] == 0`!!
 * EXACT SAME IDENTITY FOR `64`-BIT `BLAKE2b` (`32, 24, 16, 63`):
 *   `b1 = rol64(b2, 63) ^ c2`; `d1 = rol64(d2, 16) ^ a2`; `c1[0] = c2[0] ^ d2[0]`;
 *   `b0[0] = b1[40] ^ c1[0]`; `c0[0] = c1[0] ^ d1[0]` (BOTH 100% m-FREE, prob = 1.000000!!)!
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
    uint32_t b1 = rol32(b2, 7) ^ c2;
    uint32_t d1 = rol32(d2, 8) ^ a2;
    int c1_0 = (c2 ^ d2) & 1;
    int a1_0 = (a2 ^ b1) & 1; // up to my[0] (cancels in diff!)
    int b0_0 = ((b1 >> 20) ^ c1_0) & 1; // 100% m-FREE!
    int c0_0 = (c1_0 ^ d1) & 1;         // 100% m-FREE!
    int d0_0 = ((d1 >> 16) ^ a1_0) & 1; // cancels my[0] in diff!
    int a0_0 = (a1_0 ^ b0_0) & 1;       // cancels mx[0]^my[0] in diff!
    return (which==0)?a0_0 : (which==1)?b0_0 : (which==2)?c0_0 : d0_0;
}
static inline void B2B_G(uint64_t s[16], int a, int b, int c, int d, uint64_t mx, uint64_t my){
    s[a]+=s[b]+mx; s[d]=ror64(s[d]^s[a],32); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],24);
    s[a]+=s[b]+my; s[d]=ror64(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],63);
}
static inline int B2B_inv_G_lsb(uint64_t a2, uint64_t b2, uint64_t c2, uint64_t d2, int which){
    uint64_t b1 = rol64(b2, 63) ^ c2;
    uint64_t d1 = rol64(d2, 16) ^ a2;
    int c1_0 = (c2 ^ d2) & 1;
    int a1_0 = (a2 ^ b1) & 1;
    int b0_0 = ((b1 >> 40) ^ c1_0) & 1; // 100% m-FREE! (rol(b1,24) bit 0 = b1 bit 40!)
    int c0_0 = (c1_0 ^ d1) & 1;         // 100% m-FREE!
    int d0_0 = ((d1 >> 32) ^ a1_0) & 1;
    int a0_0 = (a1_0 ^ b0_0) & 1;
    return (which==0)?a0_0 : (which==1)?b0_0 : (which==2)?c0_0 : d0_0;
}

int main(){
    // 0. CAUSAL VERIFICATION: verify BOTH BLAKE3 & BLAKE2b 4-bit m-FREE full-G LSB inversions 10,000/10,000 on random (s, m)!
    {
        uint64_t seed=200; int ok3=0, ok2b=0;
        for(int t=0;t<10000;t++){
            uint32_t s[16]={0}, mx=(uint32_t)splitmix64(seed), my=(uint32_t)splitmix64(seed);
            for(int i=0;i<4;i++) s[i]=(uint32_t)splitmix64(seed);
            uint32_t ob=s[1], oc=s[2]; B3_G(s,0,1,2,3,mx,my);
            if(B3_inv_G_lsb(s[0],s[1],s[2],s[3],1)==(int)(ob&1) && B3_inv_G_lsb(s[0],s[1],s[2],s[3],2)==(int)(oc&1)) ok3++;
            uint64_t v[16]={0}, mx6=splitmix64(seed), my6=splitmix64(seed);
            for(int i=0;i<4;i++) v[i]=splitmix64(seed);
            uint64_t vb=v[1], vc=v[2]; B2B_G(v,0,1,2,3,mx6,my6);
            if(B2B_inv_G_lsb(v[0],v[1],v[2],v[3],1)==(int)(vb&1) && B2B_inv_G_lsb(v[0],v[1],v[2],v[3],2)==(int)(vc&1)) ok2b++;
        }
        printf("=== CAUSAL CHECK: m-FREE 4-bit full-G LSB inversion: BLAKE3=%d/10000, BLAKE2b=%d/10000!! ===\n", ok3, ok2b);
        assert(ok3==10000 && ok2b==10000);
    }

    const int G_COL[4][4]={{0,4,8,12},{1,5,9,13},{2,6,10,14},{3,7,11,15}};
    const int G_DIG[4][4]={{0,5,10,15},{1,6,11,12},{2,7,8,13},{3,4,9,14}};
    uint64_t N = 1ULL << 26;

    // 1. LIVE `BLAKE3` PERMUTATION (`m = 0`) AT `2.5r` (`5` hr) AND **`3.0r` (`6` hr!!)** WITH FULL-G 4/5-BIT LINEAR MASKS!
    //    Test optimal input diff `Δs[12] = MSB` AND `Δs[0] = MSB` AND `Δs[8] = MSB`!
    printf("\n=== WAVE 20C-1: LIVE `BLAKE3` PERMUTATION `2.5r` & **`3.0r`** VIA `4/5`-BIT FULL-`G` LSB LINEAR MASKS (N=2^26) ===\n");
    for(int nhr : {5, 6}){
        const auto &GL = ((nhr-1)&1) ? G_DIG : G_COL;
        for(int iw : {0, 8, 12}){
            uint64_t cnt[16]={0}; double t0=omp_get_wtime();
            #pragma omp parallel
            {
                uint64_t lc[16]={0};
                uint64_t seed = 0x20c12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nhr*997 + iw*31);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint32_t s1[16], s2[16];
                    for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }
                    memcpy(s2, s1, 64); s2[iw]^=0x80000000u;
                    for(int r=0;r<nhr;r++){
                        const auto &GR = (r&1) ? G_DIG : G_COL;
                        for(int g=0;g<4;g++){
                            B3_G(s1,GR[g][0],GR[g][1],GR[g][2],GR[g][3],0,0);
                            B3_G(s2,GR[g][0],GR[g][1],GR[g][2],GR[g][3],0,0);
                        }
                    }
                    for(int g=0;g<4;g++){
                        int ia=GL[g][0], ib=GL[g][1], ic=GL[g][2], id=GL[g][3];
                        for(int w=0;w<4;w++)
                            if(B3_inv_G_lsb(s1[ia],s1[ib],s1[ic],s1[id],w) ^ B3_inv_G_lsb(s2[ia],s2[ib],s2[ic],s2[id],w))
                                lc[GL[g][w]]++;
                    }
                }
                #pragma omp critical
                for(int i=0;i<16;i++) cnt[i]+=lc[i];
            }
            double mb=0; int bi=0, ns=0;
            for(int i=0;i<16;i++){ double v=fabs(1.0-2.0*(double)cnt[i]/N); if(v*sqrt((double)N)>=6.0) ns++; if(v>mb){mb=v;bi=i;} }
            printf("  BLAKE3-perm %.1fr Δs[%2d]=MSB (%.2fs): 4/5b-FULL-G max=2^%6.2f (%7.1fσ, w%02d, %2d/16>=6σ) %s\n",
                   nhr*0.5, iw, omp_get_wtime()-t0, log2(max(1e-12,mb)), mb*sqrt((double)N), bi, ns,
                   mb*sqrt((double)N)>=6.0 ? "*** LIVE BLAKE3 FULL-G DL!! ***" : "");
        }
    }

    // 2. LIVE `BLAKE2b` PERMUTATION (`64`-BIT ARX!) AT `2.5r` (`5` hr) AND **`3.0r` (`6` hr!!)** WITH FULL-G 4/5-BIT LINEAR MASKS!
    printf("\n=== WAVE 20C-2: LIVE `BLAKE2b` PERMUTATION `2.5r` & **`3.0r`** VIA `4/5`-BIT FULL-`G` LSB LINEAR MASKS (N=2^26) ===\n");
    for(int nhr : {5, 6}){
        const auto &GL = ((nhr-1)&1) ? G_DIG : G_COL;
        for(int iw : {0, 8, 12}){
            uint64_t cnt[16]={0}; double t0=omp_get_wtime();
            #pragma omp parallel
            {
                uint64_t lc[16]={0};
                uint64_t seed = 0x20c22026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nhr*997 + iw*31);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint64_t s1[16], s2[16];
                    for(int i=0;i<16;i++) s1[i]=splitmix64(seed);
                    memcpy(s2, s1, 128); s2[iw]^=(1ULL<<63);
                    for(int r=0;r<nhr;r++){
                        const auto &GR = (r&1) ? G_DIG : G_COL;
                        for(int g=0;g<4;g++){
                            B2B_G(s1,GR[g][0],GR[g][1],GR[g][2],GR[g][3],0,0);
                            B2B_G(s2,GR[g][0],GR[g][1],GR[g][2],GR[g][3],0,0);
                        }
                    }
                    for(int g=0;g<4;g++){
                        int ia=GL[g][0], ib=GL[g][1], ic=GL[g][2], id=GL[g][3];
                        for(int w=0;w<4;w++)
                            if(B2B_inv_G_lsb(s1[ia],s1[ib],s1[ic],s1[id],w) ^ B2B_inv_G_lsb(s2[ia],s2[ib],s2[ic],s2[id],w))
                                lc[GL[g][w]]++;
                    }
                }
                #pragma omp critical
                for(int i=0;i<16;i++) cnt[i]+=lc[i];
            }
            double mb=0; int bi=0, ns=0;
            for(int i=0;i<16;i++){ double v=fabs(1.0-2.0*(double)cnt[i]/N); if(v*sqrt((double)N)>=6.0) ns++; if(v>mb){mb=v;bi=i;} }
            printf("  BLAKE2b-perm %.1fr Δs[%2d]=MSB (%.2fs): 4/5b-FULL-G max=2^%6.2f (%7.1fσ, w%02d, %2d/16>=6σ) %s\n",
                   nhr*0.5, iw, omp_get_wtime()-t0, log2(max(1e-12,mb)), mb*sqrt((double)N), bi, ns,
                   mb*sqrt((double)N)>=6.0 ? "*** LIVE BLAKE2b FULL-G DL!! ***" : "");
        }
    }
    return 0;
}
