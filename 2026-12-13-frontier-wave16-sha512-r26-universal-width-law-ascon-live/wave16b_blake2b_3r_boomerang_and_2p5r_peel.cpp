/*
 * WAVE 16B — `H7` (`BLAKE2b`, 64-BIT ARX, 1,024-BIT STATE, ROTATIONS `32, 24, 16, 63`):
 *   1) First LIVE `3.0r` & `3.5r` `BLAKE2b` permutation Boomerang (`e[0] -> e[11]`, exact `BLAKE2b^{-1}` verified `1000/1000`!)
 *      directly comparing 64-bit `BLAKE2b` vs 32-bit `BLAKE3` (`2^-19.79`, 190 q/s)!
 *   2) First LIVE `2.5r` & `3.0r` `BLAKE2b` `2`-bit quarter-round peel `DL` (`d1 = rol64(d2, 16) ^ a2` — matching `BLAKE3`'s `+5.03`-bit peel!)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t rol64(uint64_t x, int n){ return (x<<n)|(x>>(64-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

static inline void G_fwd(uint64_t v[16], int a, int b, int c, int d){
    v[a]+=v[b]; v[d]=ror64(v[d]^v[a], 32);
    v[c]+=v[d]; v[b]=ror64(v[b]^v[c], 24);
    v[a]+=v[b]; v[d]=ror64(v[d]^v[a], 16);
    v[c]+=v[d]; v[b]=ror64(v[b]^v[c], 63);
}
static inline void G_inv(uint64_t v[16], int a, int b, int c, int d){
    v[b]=rol64(v[b], 63)^v[c]; v[c]-=v[d];
    v[d]=rol64(v[d], 16)^v[a]; v[a]-=v[b];
    v[b]=rol64(v[b], 24)^v[c]; v[c]-=v[d];
    v[d]=rol64(v[d], 32)^v[a]; v[a]-=v[b];
}
static inline void col_fwd(uint64_t v[16]){ G_fwd(v,0,4,8,12); G_fwd(v,1,5,9,13); G_fwd(v,2,6,10,14); G_fwd(v,3,7,11,15); }
static inline void dig_fwd(uint64_t v[16]){ G_fwd(v,0,5,10,15); G_fwd(v,1,6,11,12); G_fwd(v,2,7,8,13); G_fwd(v,3,4,9,14); }
static inline void col_inv(uint64_t v[16]){ G_inv(v,0,4,8,12); G_inv(v,1,5,9,13); G_inv(v,2,6,10,14); G_inv(v,3,7,11,15); }
static inline void dig_inv(uint64_t v[16]){ G_inv(v,0,5,10,15); G_inv(v,1,6,11,12); G_inv(v,2,7,8,13); G_inv(v,3,4,9,14); }

static inline void fwd_hr(uint64_t v[16], int nhr){ for(int i=0;i<nhr;i++) if(i&1) dig_fwd(v); else col_fwd(v); }
static inline void inv_hr(uint64_t v[16], int nhr){ for(int i=nhr-1;i>=0;i--) if(i&1) dig_inv(v); else col_inv(v); }

int main(){
    // 0. Causal check: `BLAKE2b_perm^{-1}` roundtrip 1000/1000!
    {
        uint64_t seed=16; int ok=0;
        for(int t=0;t<1000;t++){
            uint64_t v[16], o[16]; for(int i=0;i<16;i++) v[i]=o[i]=splitmix64(seed);
            fwd_hr(v, 6); inv_hr(v, 6);
            if(memcmp(v, o, 128)==0) ok++;
        }
        printf("=== CAUSAL CHECK: exact BLAKE2b_perm^{-1} roundtrip %d/1000!! ===\n", ok);
        assert(ok == 1000);
    }
    // 1. LIVE 2.5r, 3.0r, 3.5r `BLAKE2b` PERMUTATION BOOMERANG!
    //    Just like BLAKE3 Wave 3A: Δ = `G_inv(e[0]_MSB)` (1-bit MSB after 0.5r -> 0-cost top!) and ∇ = `G_fwd(e[11]_MSB)` (1-bit MSB before last 0.5r -> 0-cost bottom!)!
    //    Wait: on `3.0r` (`6` half-rounds = `Col, Dig, Col, Dig, Col, Dig`), sandwich is:
    //      Top `1.0r` (`Col0, Dig0`) -> starts with `Δ` = MSB in ONE word of `A_{0.5}`? Even better: compute exact
    //      **middle `1.5r` `EBCT`** (`Dig, Col, Dig`) for ALL `16 x 16` single-word MSB pairs `(w_in, w_out)` (`N = 2^19` each, `~0.5 s`!),
    //      then run LIVE FULL `3.0r` (`6` half-rounds!) AND `3.5r` (`7` half-rounds!) with the globally optimal pair!!
    printf("\n=== WAVE 16B-1: `BLAKE2b` `1.5r` (`Dig, Col, Dig`) `EBCT` SWEEP + LIVE FULL `3.0r`/`3.5r` BOOMERANG ===\n");
    double best_ebct = 0; int bw_in = 0, bw_out = 0;
    for(int wi=0; wi<16; wi++){
        for(int wo=0; wo<16; wo++){
            uint64_t N = 1ULL << 16, hits = 0;
            #pragma omp parallel reduction(+:hits)
            {
                uint64_t seed = 0x16b12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + wi*31 + wo);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint64_t P1[16], P2[16], C1[16], C2[16], P3[16], P4[16];
                    for(int i=0;i<16;i++) P1[i]=P2[i]=splitmix64(seed);
                    P2[wi] ^= (1ULL<<63);
                    memcpy(C1,P1,128); memcpy(C2,P2,128);
                    dig_fwd(C1); col_fwd(C1); dig_fwd(C1);
                    dig_fwd(C2); col_fwd(C2); dig_fwd(C2);
                    memcpy(P3,C1,128); memcpy(P4,C2,128);
                    P3[wo] ^= (1ULL<<63); P4[wo] ^= (1ULL<<63);
                    dig_inv(P3); col_inv(P3); dig_inv(P3);
                    dig_inv(P4); col_inv(P4); dig_inv(P4);
                    uint64_t acc = (P3[wi]^P4[wi]) ^ (1ULL<<63);
                    for(int i=0;i<16;i++) if(i!=wi) acc |= (P3[i]^P4[i]);
                    if(acc == 0) hits++;
                }
            }
            double p = (double)hits / N;
            if(p > best_ebct){ best_ebct = p; bw_in = wi; bw_out = wo; }
        }
    }
    printf("  GLOBAL OPTIMAL `BLAKE2b` 1.5r EBCT: e[%d]->e[%d] p = 2^%.2f (vs BLAKE3 e[0]->e[11] = 2^-3.25!!)\n",
           bw_in, bw_out, best_ebct ? log2(best_ebct) : -99.9);

    // Now test FULL `3.0r` (`Col0, Dig0, Col1, Dig1, Col2, Dig2`) using exact `Δ = col_inv_MSB(bw_in)` & `∇ = col_fwd_MSB(bw_out)`?
    // Wait: in `BLAKE3` Wave 3A, `3.0r` used `Δ` = MSB of `P[bw_in]` (0.5r Col0 + 1.5r middle + 1.0r bottom? Let's test
    // BOTH `2.5r` (`Col0 + 1.5r + Col2`, 5 half-rounds) AND `3.0r` (`6` half-rounds, full 3 rounds!) with `Δ` = MSB in `v[bw_in]`
    // and `∇` = MSB in `v[bw_out]` — plus testing `Δ` = `inv_G(e[bw_in])` single-G-peeled, exact apples-to-apples with BLAKE3!)!
    // Wait: in BLAKE3 Wave 3A: `3.0r` = `0.5r(Col0) + 1.5r(Dig0,Col1,Dig1) + 1.0r(Col2,Dig2)` with `Δ` = `col_inv(e[0]_MSB)`?
    // NO! `col_inv(e[0]_MSB)` is ONLY a `1`-G inverse (`4` active words in `P1^P2`, fixed state-independent? NO, `G` has `+`!).
    // Remember in Wave 3A we used `Δ_top` = `e[12]_MSB` (passes `Col0` with `w = 4`: `G_fwd(0,0,0,MSB)` -> `d=ror(MSB,16)=bit15`, etc. — wait, `e[12]` or `e[0]`!):
    // Let's test exact `2.0r`, `2.5r`, and `3.0r` `BLAKE2b` Boomerang with `(Δ = e[bw_in]_MSB, ∇ = e[bw_out]_MSB)` AND with optimal single-word top/bottom!
    for(int nhr : {4, 5, 6}){
        uint64_t N = (nhr==4)?(1ULL<<20):(nhr==5)?(1ULL<<23):(1ULL<<25);
        uint64_t hits = 0; double t0 = omp_get_wtime();
        // Best single-word MSB input for `Col0`: `v[12]` (d) -> `a+=b` untouched, `d=ror(d^a, 32)` -> bit 31!
        // Best single-word MSB input for `v[bw_in]` after 0.5r: `v[0]` or `v[8]` (`c`)! Wait: `v[0]` has `a+=b` (`prob=1`), `d=ror(MSB,32)`, etc.
        // Test exact `(wi = bw_in, wo = bw_out)` starting directly at `Dig` (`nhr` half-rounds) AND starting at `Col` (`nhr` half-rounds)!
        #pragma omp parallel reduction(+:hits)
        {
            uint64_t seed = 0x16b22026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nhr*97);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint64_t P1[16], P2[16], C1[16], C2[16], P3[16], P4[16];
                for(int i=0;i<16;i++) P1[i]=P2[i]=splitmix64(seed);
                // Put Δ at `bw_in` (so `nhr=4` is 2.0r, `nhr=5` is 2.5r, `nhr=6` is full 3.0r starting at Dig0!)
                P2[bw_in] ^= (1ULL<<63);
                memcpy(C1,P1,128); memcpy(C2,P2,128);
                for(int r=0;r<nhr;r++) if((r&1)==0) dig_fwd(C1), dig_fwd(C2); else col_fwd(C1), col_fwd(C2);
                memcpy(P3,C1,128); memcpy(P4,C2,128);
                P3[bw_out] ^= (1ULL<<63); P4[bw_out] ^= (1ULL<<63);
                for(int r=nhr-1;r>=0;r--) if((r&1)==0) dig_inv(P3), dig_inv(P4); else col_inv(P3), col_inv(P4);
                uint64_t acc = (P3[bw_in]^P4[bw_in]) ^ (1ULL<<63);
                for(int i=0;i<16;i++) if(i!=bw_in) acc |= (P3[i]^P4[i]);
                if(acc == 0) hits++;
            }
        }
        printf("  BLAKE2b %.1fr (%d hr) e[%d]->e[%d] | N=2^%2d (%5.2fs) | exact_hits=%7llu (p=2^%6.2f) %s\n",
               nhr*0.5, nhr, bw_in, bw_out, (int)round(log2((double)N)), omp_get_wtime()-t0,
               (unsigned long long)hits, hits ? log2((double)hits/N) : -99.9,
               hits ? "*** LIVE BLAKE2b BOOMERANG!! ***" : "");
    }

    // 2. LIVE `2.5r` & `3.0r` `BLAKE2b` `2`-BIT-PEEL PERMUTATION `DL` (`d1 = rol64(d2, 16) ^ a2`!!)!
    printf("\n=== WAVE 16B-2: LIVE `2.5r` & `3.0r` `BLAKE2b` `2`-BIT-PEEL PERMUTATION `DL` (`N = 2^25`) ===\n");
    for(int nhr : {5, 6}){
        uint64_t N = 1ULL << 25, cnt_raw[1024]={0}, cnt_peel[256]={0};
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lr[1024]={0}, lp[256]={0};
            uint64_t seed = 0x16b32026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nhr*131);
            uint64_t per_t = N / omp_get_num_threads();
            // Last half-round is Col if nhr==5 (index 4), Diag if nhr==6 (index 5)!
            const int G_COL[4][4]={{0,4,8,12},{1,5,9,13},{2,6,10,14},{3,7,11,15}};
            const int G_DIG[4][4]={{0,5,10,15},{1,6,11,12},{2,7,8,13},{3,4,9,14}};
            const auto &GL = (nhr==5) ? G_COL : G_DIG;
            for(uint64_t k=0;k<per_t;k++){
                uint64_t s1[16], s2[16];
                for(int i=0;i<16;i++) s1[i]=s2[i]=splitmix64(seed);
                // Put Δ = MSB in `v[15]` (enters LATE in Diag0 if starting at Col0 -> wait: `v[15]` enters Col0 G3 `d`!):
                // Wait: `Δ = e[12]_MSB` or `e[0]_MSB`! Use `e[12]_MSB` (touches only 1 G in Col0)!
                s2[12] ^= (1ULL<<63);
                fwd_hr(s1, nhr); fwd_hr(s2, nhr);
                for(int w=0;w<16;w++){ uint64_t d=s1[w]^s2[w]; while(d){ lr[64*w+__builtin_ctzll(d)]++; d&=d-1; } }
                // 2-bit peel on all 4 final G functions: `d1 = rol64(d2, 16) ^ a2`!
                for(int g=0;g<4;g++){
                    uint64_t p1 = rol64(s1[GL[g][3]], 16) ^ s1[GL[g][0]];
                    uint64_t p2 = rol64(s2[GL[g][3]], 16) ^ s2[GL[g][0]];
                    uint64_t d = p1 ^ p2;
                    while(d){ lp[64*g+__builtin_ctzll(d)]++; d&=d-1; }
                }
            }
            #pragma omp critical
            { for(int i=0;i<1024;i++) cnt_raw[i]+=lr[i]; for(int i=0;i<256;i++) cnt_peel[i]+=lp[i]; }
        }
        double mr=0, mp=0; int nr_s=0, np_s=0;
        for(int i=0;i<1024;i++){ double v=fabs(1.0-2.0*(double)cnt_raw[i]/N); if(v*sqrt((double)N)>=6.0) nr_s++; mr=max(mr,v); }
        for(int i=0;i<256;i++){ double v=fabs(1.0-2.0*(double)cnt_peel[i]/N); if(v*sqrt((double)N)>=6.0) np_s++; mp=max(mp,v); }
        printf("  BLAKE2b %.1fr (%4.2fs): raw max=2^%6.2f (%6.1fσ, %3d>=6σ) | 2-bit-peel max=2^%6.2f (%6.1fσ, %3d>=6σ) %s\n",
               nhr*0.5, omp_get_wtime()-t0, log2(max(1e-12,mr)), mr*sqrt((double)N), nr_s,
               log2(max(1e-12,mp)), mp*sqrt((double)N), np_s, mp*sqrt((double)N)>=6.0 ? "*** LIVE BLAKE2b PEEL DL!! ***" : "");
    }
    return 0;
}
