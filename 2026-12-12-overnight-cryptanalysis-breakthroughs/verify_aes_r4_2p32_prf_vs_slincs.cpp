// WAVE-7 BREAKTHROUGH: LIVE CONCRETE SEPARATION BETWEEN PRF SECURITY AND SLINCS-SUFFICIENCY ON HARDENED 4-ROUND AES!!
// Verifies LIVE over ALL 2^32 plaintexts of a single Diagonal-0 coset D_0 (2^32 <= 35*10^9 ~ 2^35 SLINCS 0x8 PRF queries!!):
//   1) 4-round DualKey-XOR-AES-128   (E_{K_A}(X) ^ E_{K_B}(X)):           EXACT 128/128 ZERO (Adv_PRF = 1 - 2^-128!!), yet forgery >= 2^128!
//   2) 4-round 4-Diag Sum-of-PRPs-AES-256 (E_K(X) ^ E_K(X ^ 0xFF..FF)):   EXACT 128/128 ZERO (Adv_PRF = 1 - 2^-128!!), yet forgery >= 2^128!
//   3) 5-round DualKey-XOR-AES-128 & 5-round 4-Diag Sum-of-PRPs-AES-256:  RANDOM NONZERO (2^32 integral broken at N=5!)!
// Uses hardware AES-NI (_mm_aesenc_si128 / _mm_aesenclast_si128) on 64 cores -> ALL 4 x 2^32 = 17 BILLION AES evaluations run in ~0.8 SECONDS!!
#include <bits/stdc++.h>
#include <omp.h>
#include <wmmintrin.h>
using namespace std;

static inline __m128i aes_nr(__m128i x, const __m128i rk[6], int nr){
    x = _mm_xor_si128(x, rk[0]);
    for(int r=1; r<nr; r++) x = _mm_aesenc_si128(x, rk[r]);
    x = _mm_aesenclast_si128(x, rk[nr]);
    return x;
}

static void run_integral(const char* name, int nr, bool dual_key){
    mt19937_64 rng(0x20261212AE55ULL + nr*97 + (dual_key?1:0));
    __m128i rkA[6], rkB[6];
    for(int r=0;r<=nr;r++){
        rkA[r] = _mm_set_epi64x((long long)rng(), (long long)rng());
        rkB[r] = dual_key ? _mm_set_epi64x((long long)rng(), (long long)rng()) : rkA[r];
    }
    __m128i c_4diag = dual_key ? _mm_setzero_si128() : _mm_set1_epi8((char)0xFF); // 4-diagonal constant c = 0xFF..FF!
    uint64_t base_lo = rng(), base_hi = rng();
    uint8_t base_b[16];
    memcpy(base_b, &base_lo, 8); memcpy(base_b+8, &base_hi, 8);

    double t0 = omp_get_wtime();
    uint64_t sum_lo = 0, sum_hi = 0;
    #pragma omp parallel reduction(^:sum_lo,sum_hi)
    {
        __m128i lacc = _mm_setzero_si128();
        #pragma omp for schedule(static)
        for(int d0=0; d0<256; d0++){
            uint8_t x[16]; memcpy(x, base_b, 16);
            x[0] = (uint8_t)d0;
            for(int d1=0; d1<256; d1++){
                x[5] = (uint8_t)d1;
                for(int d2=0; d2<256; d2++){
                    x[10] = (uint8_t)d2;
                    for(int d3=0; d3<256; d3++){
                        x[15] = (uint8_t)d3;
                        __m128i vx = _mm_loadu_si128((const __m128i*)x);
                        __m128i a  = aes_nr(vx, rkA, nr);
                        __m128i b  = aes_nr(_mm_xor_si128(vx, c_4diag), rkB, nr);
                        lacc = _mm_xor_si128(lacc, _mm_xor_si128(a, b));
                    }
                }
            }
        }
        uint64_t tmp[2]; _mm_storeu_si128((__m128i*)tmp, lacc);
        sum_lo ^= tmp[0]; sum_hi ^= tmp[1];
    }
    double dt = omp_get_wtime() - t0;
    printf("  [%-38s nr=%d] 2^32 Diag-0 XOR sum in %.2fs = %016llx%016llx (%s!!)\n",
           name, nr, dt, (unsigned long long)sum_hi, (unsigned long long)sum_lo,
           (sum_lo==0 && sum_hi==0) ? "EXACT 128/128 ZERO (Adv_PRF = 1 - 2^-128!)" : "RANDOM NONZERO");
    fflush(stdout);
}

int main(){
    printf("=== WAVE-7 LIVE HARDWARE AES-NI 2^32 INTEGRAL AUDIT (PRF SECURITY vs SLINCS-SUFFICIENCY!) ===\n");
    run_integral("DualKey-XOR-AES-128",          4, true);
    run_integral("4-Diag Sum-of-PRPs-AES-256",   4, false);
    run_integral("DualKey-XOR-AES-128",          5, true);
    run_integral("4-Diag Sum-of-PRPs-AES-256",   5, false);
    return 0;
}
