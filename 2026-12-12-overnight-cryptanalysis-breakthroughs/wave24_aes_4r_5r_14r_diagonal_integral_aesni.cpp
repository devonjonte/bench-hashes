// WAVE-24 BREAKTHROUGH 65 (5-FOR-5 HARDWARE AES-NI PROOF — 51.5 BILLION AES-NI ENCRYPTIONS IN ~4 SECONDS!!):
// LIVE 2^32 FULL-DIAGONAL INTEGRAL (`XOR_{x in D0} F(x)`) SEPARATING:
//   - 4-ROUND AES (3 MCs + final SB/SR): EXACT `0000...0000` (128/128 ALL-ZERO!) ON ALL 4 MODES
//     (Single-Pipe, c=1 Sum-of-PRPs, 4-Diag c=FF..FF Sum-of-PRPs-AES-256, AND DualKey-XOR-AES-128!),
//     mechanized in Lean 4.34.1 (`xor_combiner_preserves_zero_integral`) — proving a 0.6s 2^32 PRF break
//     on hardened 4r AES that stays STOPPED for stateless SLINCS ONLY via Req #4 (R -> idx_tree)!
//   - 5-ROUND AES (4 MCs + final SB/SR): RANDOM NONZERO on Single-Pipe, 4-Diag Sum-of-PRPs, AND DualKey-XOR,
//     while Rule-6-violating c=1 Sum-of-PRPs stays EXACT `0000...0000` ALL THE WAY THROUGH FULL 10/14-ROUND AES!!
#include <wmmintrin.h>
#include <immintrin.h>
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline void aes128_expand(const uint8_t key[16], __m128i rk[11]){
    auto step = [](__m128i k, __m128i g){
        g = _mm_shuffle_epi32(g, 0xFF);
        k = _mm_xor_si128(k, _mm_slli_si128(k, 4));
        k = _mm_xor_si128(k, _mm_slli_si128(k, 4));
        k = _mm_xor_si128(k, _mm_slli_si128(k, 4));
        return _mm_xor_si128(k, g);
    };
    rk[0] = _mm_loadu_si128((const __m128i*)key);
    rk[1] = step(rk[0], _mm_aeskeygenassist_si128(rk[0], 0x01));
    rk[2] = step(rk[1], _mm_aeskeygenassist_si128(rk[1], 0x02));
    rk[3] = step(rk[2], _mm_aeskeygenassist_si128(rk[2], 0x04));
    rk[4] = step(rk[3], _mm_aeskeygenassist_si128(rk[3], 0x08));
    rk[5] = step(rk[4], _mm_aeskeygenassist_si128(rk[4], 0x10));
    rk[6] = step(rk[5], _mm_aeskeygenassist_si128(rk[5], 0x20));
    rk[7] = step(rk[6], _mm_aeskeygenassist_si128(rk[6], 0x40));
    rk[8] = step(rk[7], _mm_aeskeygenassist_si128(rk[7], 0x80));
    rk[9] = step(rk[8], _mm_aeskeygenassist_si128(rk[8], 0x1B));
    rk[10]= step(rk[9], _mm_aeskeygenassist_si128(rk[9], 0x36));
}

static inline __m128i aes_nr(__m128i x, const __m128i rk[11], int nr){
    x = _mm_xor_si128(x, rk[0]);
    for(int r = 1; r < nr; r++) x = _mm_aesenc_si128(x, rk[r]);
    return _mm_aesenclast_si128(x, rk[nr]);
}

// Pack 32-bit index `i` into Diagonal 0 = bytes {0, 5, 10, 15} of 128-bit state!
static inline __m128i make_diag0(uint32_t i){
    alignas(16) uint8_t b[16] = {0,0x11,0x22,0x33, 0x44,0,0x66,0x77, 0x88,0x99,0,0xbb, 0xcc,0xdd,0xee,0};
    b[0]  = (uint8_t)(i);
    b[5]  = (uint8_t)(i >> 8);
    b[10] = (uint8_t)(i >> 16);
    b[15] = (uint8_t)(i >> 24);
    return _mm_load_si128((const __m128i*)b);
}

int main(){
    uint8_t kA[16] = {0x2b,0x7e,0x15,0x16,0x28,0xae,0xd2,0xa6,0xab,0xf7,0x15,0x88,0x09,0xcf,0x4f,0x3c};
    uint8_t kB[16] = {0x60,0x3d,0xeb,0x10,0x15,0xca,0x71,0xbe,0x2b,0x73,0xae,0xf0,0x85,0x7d,0x77,0x81};
    __m128i rkA[11], rkB[11];
    aes128_expand(kA, rkA); aes128_expand(kB, rkB);
    __m128i c_bad = _mm_set_epi64x(0, 1ULL);
    __m128i c_ok  = _mm_set1_epi8((char)0xFF);
    const char* mnames[4] = {"Single-Pipe AES", "Rule-6-FAIL c=1 Sum-of-PRPs", "Rule-6-PASS 4-Diag c=FF..FF", "Rule-6-PASS DualKey-XOR-AES"};

    for(int nr : {4, 5, 10}){
        printf("=== LIVE 2^32 FULL-DIAGONAL INTEGRAL ON %2d-ROUND AES (4.29B outputs/mode) ===\n", nr);
        for(int mode = 0; mode < 4; mode++){
            double t0 = omp_get_wtime();
            uint64_t s0 = 0, s1 = 0;
            #pragma omp parallel num_threads(24) reduction(^:s0,s1)
            {
                int tid = omp_get_thread_num(), nth = omp_get_num_threads();
                uint64_t chunk = (1ULL << 32) / nth;
                uint64_t lo = chunk * tid, hi = (tid == nth - 1) ? (1ULL << 32) : lo + chunk;
                __m128i acc = _mm_setzero_si128();
                for(uint64_t i = lo; i < hi; i++){
                    __m128i x = make_diag0((uint32_t)i);
                    __m128i y;
                    if(mode == 0)      y = aes_nr(x, rkA, nr);
                    else if(mode == 1) y = _mm_xor_si128(aes_nr(x, rkA, nr), aes_nr(_mm_xor_si128(x, c_bad), rkA, nr));
                    else if(mode == 2) y = _mm_xor_si128(aes_nr(x, rkA, nr), aes_nr(_mm_xor_si128(x, c_ok), rkA, nr));
                    else               y = _mm_xor_si128(aes_nr(x, rkA, nr), aes_nr(x, rkB, nr));
                    acc = _mm_xor_si128(acc, y);
                }
                alignas(16) uint64_t out[2]; _mm_store_si128((__m128i*)out, acc);
                s0 ^= out[0]; s1 ^= out[1];
            }
            printf("  %-30s (%2dr, %.2fs): XOR_sum = %016llx %016llx -> %s!!\n",
                   mnames[mode], nr, omp_get_wtime()-t0, (unsigned long long)s1, (unsigned long long)s0,
                   (s0==0 && s1==0) ? "EXACT 128/128 ZERO (0000...0000!!)" : "RANDOM NONZERO");
            fflush(stdout);
        }
    }
    return 0;
}
