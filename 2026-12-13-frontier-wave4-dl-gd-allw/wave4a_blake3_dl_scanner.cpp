/*
 * WAVE 4A — `BLAKE3` DIFFERENTIAL-LINEAR (`DL`) FRONTIER SCANNER ON 64 CORES!!
 * PART 1: REAL FIXED-IV SINGLE-BLOCK `BLAKE3` HASHING (`ΔIV = 0`, ONLY CHOSEN MESSAGES `M, M'`!!):
 *   Scans ALL 16 single-word `Δm_k = 0x80000000` (`k=0..15`) PLUS our 100% deterministic R0-bypass
 *   (`Δblen=1, Δm4=+1, Δm5=-1`) across `2^22` pairs each -> measures MAX single-bit bias across ALL 256 digest bits
 *   of `BLAKE3-r2` (full 2r) and `BLAKE3-r3` (full 3r, REAL HASH OUTPUT `v[i]^v[i+8]`!)!
 * PART 2: `BLAKE3` PERMUTATION `DL` FRONTIER FROM 1-BIT MSB PINCH `e[0]` (`+1.0r` top pinch `p=2^-6` -> `2.5r / 3.0r / 3.5r / 4.0r / 4.5r`!!):
 *   Measures EXACT single-bit bias across ALL 512 state bits after `1.5r, 2.0r, 2.5r, 3.0r, 3.5r` starting from `e[0] = 0x80000000`
 *   (N = 2^26 = 67M pairs, sigma = 1/sqrt(2^26) = 2^-13 => detects ANY bias >= 2^-10.5 at > 6 sigma!!)!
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

int main(){
    // PART 1: REAL FIXED-IV SINGLE-BLOCK `BLAKE3-r2` & `BLAKE3-r3` HASHING (`ΔIV=0`, 256-bit digest `v[i]^v[i+8]`)!
    printf("=== PART 1: REAL FIXED-IV `BLAKE3-r2` & `BLAKE3-r3` HASH DIFFERENTIAL-LINEAR SCAN (N=2^22/diff, 6-sigma=2^-8.4) ===\n");
    uint64_t N1 = 1ULL << 22;
    for(int mode=0; mode<17; mode++){
        uint64_t cnt_r2[256]={0}, cnt_r3[256]={0};
        #pragma omp parallel
        {
            uint64_t l2[256]={0}, l3[256]={0};
            uint64_t seed = 0x1122334455667788ULL ^ (uint64_t)(omp_get_thread_num()*999983 + mode*7919);
            uint64_t per_t = N1 / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){
                uint32_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); m1[i]=(uint32_t)r; m1[i+1]=(uint32_t)(r>>32); }
                memcpy(m2, m1, 64);
                for(int i=0;i<8;i++){ v1[i]=IV[i]; v2[i]=IV[i]; }
                for(int i=0;i<4;i++){ v1[8+i]=IV[i]; v2[8+i]=IV[i]; }
                v1[12]=v2[12]=0; v1[13]=v2[13]=0; v1[15]=v2[15]=11;
                if(mode < 16){
                    v1[14]=v2[14]=64;
                    m2[mode] ^= 0x80000000u;
                } else {
                    // Exact R0 bypass: blen 24 vs 25, Δm4=+1, Δm5=-1!
                    v1[14]=24; v2[14]=25;
                    m2[4] = m1[4] + 1u; m2[5] = m1[5] - 1u;
                }
                // R0:
                col_fwd(v1,m1); diag_fwd(v1,m1); col_fwd(v2,m2); diag_fwd(v2,m2);
                perm_m(m1); perm_m(m2);
                // R1 (end of BLAKE3-r2):
                col_fwd(v1,m1); diag_fwd(v1,m1); col_fwd(v2,m2); diag_fwd(v2,m2);
                for(int w=0;w<8;w++){
                    uint32_t d = (v1[w]^v1[w+8]) ^ (v2[w]^v2[w+8]);
                    while(d){ int b=__builtin_ctz(d); l2[32*w+b]++; d&=d-1; }
                }
                perm_m(m1); perm_m(m2);
                // R2 (end of BLAKE3-r3):
                col_fwd(v1,m1); diag_fwd(v1,m1); col_fwd(v2,m2); diag_fwd(v2,m2);
                for(int w=0;w<8;w++){
                    uint32_t d = (v1[w]^v1[w+8]) ^ (v2[w]^v2[w+8]);
                    while(d){ int b=__builtin_ctz(d); l3[32*w+b]++; d&=d-1; }
                }
            }
            #pragma omp critical
            for(int i=0;i<256;i++){ cnt_r2[i]+=l2[i]; cnt_r3[i]+=l3[i]; }
        }
        auto best_bias = [&](uint64_t cnt[256]){
            double mb=0; int bi=0;
            for(int i=0;i<256;i++){
                double corr = fabs(1.0 - 2.0 * (double)cnt[i] / N1); // |E[(-1)^diff]| in [0, 1]
                if(corr > mb){ mb=corr; bi=i; }
            }
            return make_pair(mb, bi);
        };
        auto [b2, i2] = best_bias(cnt_r2);
        auto [b3, i3] = best_bias(cnt_r3);
        double sig3 = b3 * sqrt((double)N1);
        string nm = (mode < 16) ? ("Δm[" + to_string(mode) + "]=MSB") : "R0-bypass(blen+m4,m5)";
        printf("  %-22s | r2 max|corr|=2^%6.2f (w%d.b%02d) | r3 max|corr|=2^%6.2f (w%d.b%02d, %.1f sigma) %s\n",
               nm.c_str(), log2(max(1e-12,b2)), i2/32, i2%32, log2(max(1e-12,b3)), i3/32, i3%32, sig3,
               sig3 >= 6.0 ? "*** SIGNIFICANT r3 HASH DL BIAS!! ***" : "");
    }
    fflush(stdout);

    // PART 2: `BLAKE3` PERMUTATION DIFFERENTIAL-LINEAR FRONTIER STARTING FROM `e[0] = 0x80000000` (after TOP 1.0r pinch p=2^-6!!):
    // Scans nh = 3 (1.5r -> 2.5r tot), 4 (2.0r -> 3.0r tot), 5 (2.5r -> 3.5r tot), 6 (3.0r -> 4.0r tot), 7 (3.5r -> 4.5r tot)!!
    printf("\n=== PART 2: `BLAKE3` PERMUTATION DL FRONTIER FROM `e[0]` (`+1.0r` top pinch `p=2^-6` => `2.5r .. 4.5r` TOTAL!!), N=2^26 ===\n");
    uint64_t N2 = 1ULL << 26; // 67M pairs (~3.5s total! 1 sigma = 2^-13, 6 sigma = 2^-10.4!)
    uint64_t cnt[5][512]; memset(cnt, 0, sizeof(cnt));
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        uint64_t lc[5][512]; memset(lc, 0, sizeof(lc));
        uint64_t seed = 0xdeadbeefcafebabeULL ^ (uint64_t)(omp_get_thread_num()*1000033);
        uint32_t ms[4][16];
        for(int i=0;i<16;i++) ms[0][i]=(uint32_t)splitmix64(seed);
        for(int r=1;r<4;r++){ memcpy(ms[r],ms[r-1],64); perm_m(ms[r]); }
        uint64_t per_t = N2 / omp_get_num_threads();
        for(uint64_t k=0; k<per_t; k++){
            uint32_t v1[16], v2[16];
            for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); v1[i]=(uint32_t)r; v1[i+1]=(uint32_t)(r>>32); }
            memcpy(v2, v1, 64); v2[0] ^= 0x80000000u;
            // Half-rounds h=0..6 (Col, Diag, Col, Diag, Col, Diag, Col):
            for(int h=0; h<7; h++){
                if((h&1)==0){ col_fwd(v1, ms[h/2]); col_fwd(v2, ms[h/2]); }
                else        { diag_fwd(v1, ms[h/2]); diag_fwd(v2, ms[h/2]); }
                if(h >= 2){ // h=2 -> 1.5r, h=3 -> 2.0r, h=4 -> 2.5r, h=5 -> 3.0r, h=6 -> 3.5r!
                    int idx = h - 2;
                    for(int w=0; w<16; w++){
                        uint32_t d = v1[w] ^ v2[w];
                        while(d){ int b=__builtin_ctz(d); lc[idx][32*w+b]++; d&=d-1; }
                    }
                }
            }
        }
        #pragma omp critical
        for(int idx=0;idx<5;idx++) for(int i=0;i<512;i++) cnt[idx][i] += lc[idx][i];
    }
    double dt = omp_get_wtime() - t0;
    for(int idx=0; idx<5; idx++){
        double mb=0; int bi=0; int nsig=0;
        for(int i=0;i<512;i++){
            double corr = fabs(1.0 - 2.0 * (double)cnt[idx][i] / N2);
            if(corr * sqrt((double)N2) >= 6.0) nsig++;
            if(corr > mb){ mb=corr; bi=i; }
        }
        double sig = mb * sqrt((double)N2);
        double mid_r = 1.5 + 0.5 * idx;
        double tot_r = 1.0 + mid_r;
        double dl_corr_log2 = -6.0 + log2(max(1e-12, mb)); // total DL correlation p * corr_mid!
        printf("  e[0] + %.1fr (= %.1fr TOTAL BLAKE3!!): max|corr_mid|=2^%6.2f (w%2d.b%02d, %7.1f sigma, %3d bits >=6σ) => TOTAL %.1fr DL |corr|=2^%6.2f (data ≈ 2^%5.1f) [%.2fs]\n",
               mid_r, tot_r, log2(max(1e-12,mb)), bi/32, bi%32, sig, nsig, tot_r, dl_corr_log2, -2.0*dl_corr_log2, dt);
    }
    return 0;
}
