/*
 * WAVE 5A — `BLAKE3` 2-BIT LINEAR-PEEL DIFFERENTIAL-LINEAR (`DL`) SCANNER ON 64 CORES!!
 * Key algebraic identity inside EVERY BLAKE3 `G(a, b, c, d, mx, my)`:
 *   - `b1 = rol(b2, 7) ^ c2`   (EXACT prob 1.0 peel of final `c2` + `ror7`!!)
 *   - `d1 = rol(d2, 8) ^ a2`   (EXACT prob 1.0 peel of final `a2` + `ror8`!!)
 *   - `c1[0] = c2[0] ^ d2[0]`  (EXACT prob 1.0 LSB peel of `c2 = c1 + d2`!!)
 *   - `b_in = rol(b1, 12) ^ c1` -> approximated at prob 1.0 at bit 0 by `rol(rol(b2,7)^c2, 12) ^ c2 ^ d2`!!
 * Tests:
 *   1) PERMUTATION `e[0] + 2.0r (= 3.0r TOTAL BLAKE3!!)` and `e[0] + 2.5r (= 3.5r TOTAL BLAKE3!!)`
 *      across ALL 256 exact 2-bit peeled bits (`b1` and `d1`) AND 128 `c1`-approx bits (`c2 ^ d2`)!
 *      N = 2^26 (67M pairs, ~2s on 64 cores, 1 sigma = 2^-13, 6 sigma = 2^-10.4!!)!
 *   2) REAL FIXED-IV `BLAKE3-r3` HASHING (`ΔIV = 0`, 256-bit digest `out[0..7]`):
 *      Tests `R0-bypass` (`Δblen=1, Δm4=+1, Δm5=-1`) AND `Δm15=MSB` across ALL `rol(out[i], r) ^ out[j]`
 *      for `r in {0, 7, 8, 12, 16}` and `0 <= i < j < 8` (4,480 2-bit output masks, N = 2^23 pairs)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t IV[8] = {
    0x6A09E667u,0xBB67AE85u,0x3C6EF372u,0xA54FF53Au,
    0x510E527Fu,0x9B05688Cu,0x1F83D9ABu,0x5BE0CD19u
};
static const int SIGMA[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline uint32_t ror(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rol(uint32_t x, int n){ return n ? ((x<<n)|(x>>(32-n))) : x; }
static inline void G(uint32_t v[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){
    v[a]+=v[b]+mx; v[d]=ror(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror(v[b]^v[c],12);
    v[a]+=v[b]+my; v[d]=ror(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror(v[b]^v[c],7);
}
static inline void col_fwd(uint32_t v[16], const uint32_t m[16]){
    G(v,0,4,8,12,m[0],m[1]); G(v,1,5,9,13,m[2],m[3]); G(v,2,6,10,14,m[4],m[5]); G(v,3,7,11,15,m[6],m[7]);
}
static inline void diag_fwd(uint32_t v[16], const uint32_t m[16]){
    G(v,0,5,10,15,m[8],m[9]); G(v,1,6,11,12,m[10],m[11]); G(v,2,7,8,13,m[12],m[13]); G(v,3,4,9,14,m[14],m[15]);
}
static inline void perm_m(uint32_t m[16]){
    uint32_t t[16]; for(int i=0;i<16;i++) t[i]=m[SIGMA[i]]; memcpy(m,t,sizeof(t));
}
static inline uint64_t splitmix64(uint64_t &x){
    uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}

// Peel final quarter-round of Diag (is_diag=true) or Col (is_diag=false):
// Produces 12 words (384 peeled bits!):
//   0..3:  b1 = rol(b2, 7) ^ c2    (EXACT 2-bit linear peel!)
//   4..7:  d1 = rol(d2, 8) ^ a2    (EXACT 2-bit linear peel!)
//   8..11: c1_lin = c2 ^ d2        (2-bit linear approx of c1 = c2 - d2, EXACT at LSB!)
static inline void peel_half(const uint32_t v[16], bool is_diag, uint32_t out[12]){
    static const int COL[4][4]  = {{0,4,8,12},{1,5,9,13},{2,6,10,14},{3,7,11,15}};
    static const int DIAG[4][4] = {{0,5,10,15},{1,6,11,12},{2,7,8,13},{3,4,9,14}};
    const int (*P)[4] = is_diag ? DIAG : COL;
    for(int g=0; g<4; g++){
        int a=P[g][0], b=P[g][1], c=P[g][2], d=P[g][3];
        out[g]   = rol(v[b], 7) ^ v[c];
        out[4+g] = rol(v[d], 8) ^ v[a];
        out[8+g] = v[c] ^ v[d];
    }
}

int main(){
    // PART 1: PERMUTATION `e[0] + 1.5r (= 2.5r)`, `e[0] + 2.0r (= 3.0r!!)`, `e[0] + 2.5r (= 3.5r!!)` WITH 2-BIT LINEAR PEELS!
    printf("=== PART 1: BLAKE3 PERMUTATION 2-BIT LINEAR-PEEL `DL` FROM `e[0]` (`+1.0r` top `p=2^-6` => `2.5r / 3.0r / 3.5r`!!), N=2^26 ===\n");
    uint64_t N = 1ULL << 26;
    uint64_t cnt[3][384]; memset(cnt, 0, sizeof(cnt));
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        uint64_t lc[3][384]; memset(lc, 0, sizeof(lc));
        uint64_t seed = 0x20261213abcdef01ULL ^ (uint64_t)(omp_get_thread_num()*1000039);
        uint32_t ms[4][16];
        for(int i=0;i<16;i++) ms[0][i]=(uint32_t)splitmix64(seed);
        for(int r=1;r<4;r++){ memcpy(ms[r],ms[r-1],64); perm_m(ms[r]); }
        uint64_t per_t = N / omp_get_num_threads();
        for(uint64_t k=0; k<per_t; k++){
            uint32_t v1[16], v2[16];
            for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); v1[i]=(uint32_t)r; v1[i+1]=(uint32_t)(r>>32); }
            memcpy(v2, v1, 64); v2[0] ^= 0x80000000u;
            for(int h=0; h<5; h++){ // h=0(Col), 1(Diag), 2(Col=1.5r), 3(Diag=2.0r!), 4(Col=2.5r!)
                if((h&1)==0){ col_fwd(v1, ms[h/2]); col_fwd(v2, ms[h/2]); }
                else        { diag_fwd(v1, ms[h/2]); diag_fwd(v2, ms[h/2]); }
                if(h >= 2){
                    int idx = h - 2;
                    uint32_t p1[12], p2[12];
                    peel_half(v1, (h&1)==1, p1);
                    peel_half(v2, (h&1)==1, p2);
                    for(int w=0; w<12; w++){
                        uint32_t d = p1[w] ^ p2[w];
                        while(d){ int b=__builtin_ctz(d); lc[idx][32*w+b]++; d&=d-1; }
                    }
                }
            }
        }
        #pragma omp critical
        for(int idx=0;idx<3;idx++) for(int i=0;i<384;i++) cnt[idx][i] += lc[idx][i];
    }
    double dt = omp_get_wtime() - t0;
    const char* kind[3] = {"b1=rol(b2,7)^c2", "d1=rol(d2,8)^a2", "c1~c2^d2       "};
    for(int idx=0; idx<3; idx++){
        double mb=0; int bi=0; int nsig=0;
        for(int i=0;i<384;i++){
            double corr = fabs(1.0 - 2.0 * (double)cnt[idx][i] / N);
            if(corr * sqrt((double)N) >= 6.0) nsig++;
            if(corr > mb){ mb=corr; bi=i; }
        }
        double sig = mb * sqrt((double)N);
        double mid_r = 1.5 + 0.5*idx, tot_r = 1.0 + mid_r;
        double dl_log2 = -6.0 + log2(max(1e-12, mb));
        printf("  e[0]+%.1fr (= %.1fr TOTAL!!): max|corr_mid|=2^%6.2f (%s g%d.b%02d, %7.1fσ, %3d bits>=6σ) => TOTAL %.1fr DL |corr|=2^%6.2f (data≈2^%4.1f) [%.2fs] %s\n",
               mid_r, tot_r, log2(max(1e-12,mb)), kind[(bi/32)/4], (bi/32)%4, bi%32, sig, nsig, tot_r, dl_log2, -2.0*dl_log2, dt,
               sig >= 6.0 ? "*** LIVE CHOSEN-PLAINTEXT DL!! ***" : "");
    }

    // PART 2: REAL FIXED-IV `BLAKE3-r3` HASHING (`ΔIV=0`) — TEST ALL 2-BIT DIGEST MASKS `rol(out[i], r) ^ out[j]`!
    printf("\n=== PART 2: REAL FIXED-IV `BLAKE3-r3` HASH 2-BIT OUTPUT MASKS `rol(out[i],r)^out[j]` (N=2^23, 6σ=2^-8.9) ===\n");
    uint64_t N2 = 1ULL << 23;
    const int rots[5] = {0, 7, 8, 12, 16};
    for(int mode=0; mode<2; mode++){
        // 28 pairs (i<j) * 5 rots * 32 bits = 4480 masks!
        vector<uint64_t> cnt2(28 * 5 * 32, 0);
        #pragma omp parallel
        {
            vector<uint64_t> lc(28 * 5 * 32, 0);
            uint64_t seed = 0xfeed123456789abcULL ^ (uint64_t)(omp_get_thread_num()*999979 + mode*1337);
            uint64_t per_t = N2 / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){
                uint32_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); m1[i]=(uint32_t)r; m1[i+1]=(uint32_t)(r>>32); }
                memcpy(m2, m1, 64);
                for(int i=0;i<8;i++){ v1[i]=IV[i]; v2[i]=IV[i]; }
                for(int i=0;i<4;i++){ v1[8+i]=IV[i]; v2[8+i]=IV[i]; }
                v1[12]=v2[12]=0; v1[13]=v2[13]=0; v1[15]=v2[15]=11;
                if(mode == 0){ v1[14]=24; v2[14]=25; m2[4]=m1[4]+1u; m2[5]=m1[5]-1u; }
                else         { v1[14]=64; v2[14]=64; m2[15]^=0x80000000u; }
                for(int r=0; r<3; r++){
                    col_fwd(v1,m1); diag_fwd(v1,m1); col_fwd(v2,m2); diag_fwd(v2,m2);
                    if(r < 2){ perm_m(m1); perm_m(m2); }
                }
                uint32_t do8[8];
                for(int w=0;w<8;w++) do8[w] = (v1[w]^v1[w+8]) ^ (v2[w]^v2[w+8]);
                int pidx = 0;
                for(int i=0;i<8;i++) for(int j=i+1;j<8;j++){
                    for(int ri=0;ri<5;ri++){
                        uint32_t d = rol(do8[i], rots[ri]) ^ do8[j];
                        int base = (pidx*5 + ri)*32;
                        while(d){ int b=__builtin_ctz(d); lc[base+b]++; d&=d-1; }
                    }
                    pidx++;
                }
            }
            #pragma omp critical
            for(size_t i=0;i<cnt2.size();i++) cnt2[i] += lc[i];
        }
        double mb=0; int bi=0;
        for(size_t i=0;i<cnt2.size();i++){
            double corr = fabs(1.0 - 2.0 * (double)cnt2[i] / N2);
            if(corr > mb){ mb=corr; bi=(int)i; }
        }
        double sig = mb * sqrt((double)N2);
        printf("  %-22s (4,480 2-bit masks on real BLAKE3-r3 digest): max|corr|=2^%6.2f (%.1f sigma) %s\n",
               mode==0 ? "R0-bypass(blen+m4,m5)" : "Δm[15]=MSB", log2(max(1e-12,mb)), sig,
               sig >= 6.0 ? "*** LIVE r3 2-BIT HASH DL!! ***" : "(pure noise!)");
    }
    return 0;
}
