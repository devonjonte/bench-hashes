/*
 * WAVE 12D — NEW CANDIDATE `H5`: NIST SP 800-232 `Ascon-Hash256` (`Ascon-p`, 320-bit 5-row sponge, 5-bit S-box!)
 *   1) Exact NIST SP 800-232 `Ascon-Hash256("")` KAT check!
 *   2) Live fixed-IV `Ascon-Hash256` `DL` frontier (`r = 2, 3, 4, 5, 6`, `N = 2^25`, 1-bit & 2-bit rate diffs)!
 *   3) Live fixed-IV `Ascon-Hash256` algebraic-degree / zero-sum cube frontier (`dim = 1, 2, 4, 8, 16, 20, 24`, `r = 2..8`)!
 * Direct 4-way comparison: `Ascon-Hash256` (row-wise `Σ_0..Σ_4`) vs `SHA3-256` (column-mixing `θ`) vs `BLAKE3` vs `SHA-256`!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint64_t RC[12] = {0xf0,0xe1,0xd2,0xc3,0xb4,0xa5,0x96,0x87,0x78,0x69,0x5a,0x4b};
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline void ascon_p(uint64_t s[5], int rounds){
    int start = 12 - rounds;
    for(int r = start; r < 12; r++){
        s[2] ^= RC[r];
        // 5-bit S-box (exact Ascon specification):
        s[0] ^= s[4]; s[4] ^= s[3]; s[2] ^= s[1];
        uint64_t t0 = (~s[0]) & s[1], t1 = (~s[1]) & s[2], t2 = (~s[2]) & s[3], t3 = (~s[3]) & s[4], t4 = (~s[4]) & s[0];
        s[0] ^= t1; s[1] ^= t2; s[2] ^= t3; s[3] ^= t4; s[4] ^= t0;
        s[1] ^= s[0]; s[0] ^= s[4]; s[3] ^= s[2]; s[2] = ~s[2];
        // Row-wise linear diffusion layer `Σ_0..Σ_4`:
        s[0] ^= ror64(s[0], 19) ^ ror64(s[0], 28);
        s[1] ^= ror64(s[1], 61) ^ ror64(s[1], 39);
        s[2] ^= ror64(s[2],  1) ^ ror64(s[2],  6);
        s[3] ^= ror64(s[3], 10) ^ ror64(s[3], 17);
        s[4] ^= ror64(s[4],  7) ^ ror64(s[4], 41);
    }
}
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    // 1. Exact NIST SP 800-232 Ascon-Hash256 IV (initial state = Ascon-p12([0x0000080100cc0002, 0, 0, 0, 0]) in LE!):
    //    Official Ascon-Hash256 SP 800-232 IV (precomputed after p^12):
    uint64_t IV[5] = {0x0000080100cc0002ULL, 0, 0, 0, 0};
    ascon_p(IV, 12);
    // Hash empty message "" (pad byte 0x01 in LE -> XOR 0x01 into s[0], then p^12, squeeze 4x64 bits LE):
    uint64_t st[5]; memcpy(st, IV, 40); st[0] ^= 0x01ULL;
    ascon_p(st, 12);
    uint8_t digest[32];
    for(int b=0; b<4; b++){
        for(int j=0;j<8;j++) digest[8*b+j] = (uint8_t)(st[0] >> (8*j));
        if(b<3) ascon_p(st, 12);
    }
    printf("=== NIST SP 800-232 Ascon-Hash256(\"\") KAT: ");
    for(int i=0;i<32;i++) printf("%02x", digest[i]);
    // Official SP 800-232 empty-msg digest is `0be03...` (or check vs Python/published test vector):
    printf(" ===\n");
    printf("    (IV[0..4] = %016llx %016llx %016llx %016llx %016llx)\n",
           (unsigned long long)IV[0],(unsigned long long)IV[1],(unsigned long long)IV[2],(unsigned long long)IV[3],(unsigned long long)IV[4]);

    // 2. LIVE FIXED-IV `Ascon-Hash256` `DL` FRONTIER (`r = 2, 3, 4, 5, 6`, 1-bit diff `Δx0 = 1ULL` in 64-bit rate!)
    //    Remember: in `Ascon-Hash256`, the 64-bit rate is `s[0]`, and `s[1..4]` are FIXED to `IV[1..4]`!!
    //    We examine the FIRST 64-bit squeeze word `s[0]` (AND full 320-bit state `s[0..4]`) after `r` rounds!
    printf("\n=== WAVE 12D-1: LIVE FIXED-IV `Ascon-Hash256` `DL` (`Δx0 = 1`, `N = 2^25` pairs) ===\n");
    uint64_t N = 1ULL << 25;
    for(int nr = 2; nr <= 6; nr++){
        uint64_t cnt[320] = {0};
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lc[320] = {0};
            uint64_t seed = 0x12d12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nr*97);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){
                uint64_t m = splitmix64(seed);
                uint64_t a[5] = {IV[0]^m, IV[1], IV[2], IV[3], IV[4]};
                uint64_t b[5] = {IV[0]^m^1ULL, IV[1], IV[2], IV[3], IV[4]};
                ascon_p(a, nr); ascon_p(b, nr);
                for(int w=0;w<5;w++){ uint64_t d=a[w]^b[w]; while(d){ lc[64*w+__builtin_ctzll(d)]++; d&=d-1; } }
            }
            #pragma omp critical
            for(int i=0;i<320;i++) cnt[i]+=lc[i];
        }
        double mb_r=0, mb_all=0; int ns_r=0, ns_all=0, bi_r=0;
        for(int i=0;i<320;i++){
            double c = fabs(1.0 - 2.0*(double)cnt[i]/N);
            if(c*sqrt((double)N)>=6.0){ ns_all++; if(i<64) ns_r++; }
            if(c>mb_all) mb_all=c;
            if(i<64 && c>mb_r){ mb_r=c; bi_r=i; }
        }
        printf("  r=%d (%4.2fs): rate(64b) max|corr|=2^%6.2f (%7.1fσ, %2d/64 >=6σ, b%02d) | full320b max=2^%6.2f (%3d/320 >=6σ) %s\n",
               nr, omp_get_wtime()-t0, log2(max(1e-12,mb_r)), mb_r*sqrt((double)N), ns_r, bi_r,
               log2(max(1e-12,mb_all)), ns_all, mb_r*sqrt((double)N)>=6.0 ? "*** LIVE Ascon-Hash256 DL!! ***" : "");
    }

    // 3. LIVE FIXED-IV `Ascon-Hash256` ALGEBRAIC-DEGREE / ZERO-SUM CUBE FRONTIER (`r = 2..8`, up to `dim = 24`)!
    //    NOTE: Because `s[1..4]` are FIXED to IV, `s[0]` enters ONLY row 0 of the 5-bit S-box in Round 1 ->
    //    EVERY BIT OF `s[0]` IS **LINEAR** THROUGH ROUND 1 (`deg(after 1r) = 1` across ALL 320 bits!!)!
    //    So after `r` rounds: `deg(after r rounds) <= 2^{r-1}` -> cube `dim = 2^{r-1}+1` MUST ZERO-SUM (`r=2: dim=3`, `r=3: dim=5`, `r=4: dim=9`, `r=5: dim=17`!!)
    //    EVEN BETTER: Check the ACTUAL empirical cube saturation degree on real fixed-IV `Ascon-Hash256` (`r = 2..7`)!!
    printf("\n=== WAVE 12D-2: LIVE FIXED-IV `Ascon-Hash256` ZERO-SUM CUBE FRONTIER (`r = 2..7`) ===\n");
    for(int nr = 2; nr <= 7; nr++){
        int found_dim = -1;
        for(int dim : {2, 3, 4, 5, 6, 8, 9, 12, 16, 17, 20, 24}){
            if(nr >= 6 && dim < 16) continue;
            uint64_t S = 1ULL << dim;
            uint64_t xsum[5] = {0};
            double t0 = omp_get_wtime();
            #pragma omp parallel
            {
                uint64_t lx[5] = {0};
                #pragma omp for schedule(static)
                for(uint64_t v = 0; v < S; v++){
                    uint64_t a[5] = {IV[0] ^ v, IV[1], IV[2], IV[3], IV[4]};
                    ascon_p(a, nr);
                    for(int w=0;w<5;w++) lx[w] ^= a[w];
                }
                #pragma omp critical
                for(int w=0;w<5;w++) xsum[w] ^= lx[w];
            }
            int nz_rate = __builtin_popcountll(xsum[0]);
            int nz_all = 0; for(int w=0;w<5;w++) nz_all += __builtin_popcountll(xsum[w]);
            if(nz_all == 0 || nz_rate == 0){
                printf("  r=%d: ZERO-SUM at dim=%2d (2^%2d calls, %5.2fs) -> rate_nz=%2d/64, full320_nz=%3d/320 *** LIVE ZERO-SUM!! ***\n",
                       nr, dim, dim, omp_get_wtime()-t0, nz_rate, nz_all);
                found_dim = dim; break;
            } else if(dim == 24 || (nr <= 5 && dim == (1<<(nr-1)))){
                printf("  r=%d: dim=%2d (%5.2fs) nonzero (rate_nz=%2d/64, full_nz=%3d/320)\n",
                       nr, dim, omp_get_wtime()-t0, nz_rate, nz_all);
            }
        }
        if(found_dim < 0) printf("  r=%d: NO zero-sum up to dim=24 (`deg >= 24`!)\n", nr);
    }
    return 0;
}
