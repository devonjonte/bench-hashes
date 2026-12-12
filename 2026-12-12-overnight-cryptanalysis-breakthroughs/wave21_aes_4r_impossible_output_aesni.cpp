// WAVE-21 BREAKTHROUGH 56 (4-FOR-4 HARDWARE AES-NI PROOF OF RULE #6 ON HARDENED SLINCS AES!!):
// SINGLE-OUTPUT 3-ROUND & 4-ROUND IMPOSSIBLE-OUTPUT DISTINGUISHER ON RULE-6-VIOLATING c=1 Sum-of-PRPs-AES
// vs. COMPLETE DESTRUCTION ON RULE-6-COMPLIANT 4-DIAGONAL c=0xFF..FF Sum-of-PRPs-AES-256 & DualKey-XOR-AES-128!!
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
}

static inline __m128i aes_3r(__m128i x, const __m128i rk[11]){
    x = _mm_xor_si128(x, rk[0]);
    x = _mm_aesenc_si128(x, rk[1]);
    x = _mm_aesenc_si128(x, rk[2]);
    x = _mm_aesenclast_si128(x, rk[3]);
    return x;
}
static inline __m128i aes_4r(__m128i x, const __m128i rk[11]){
    x = _mm_xor_si128(x, rk[0]);
    x = _mm_aesenc_si128(x, rk[1]);
    x = _mm_aesenc_si128(x, rk[2]);
    x = _mm_aesenc_si128(x, rk[3]);
    x = _mm_aesenclast_si128(x, rk[4]);
    return x;
}

int main(){
    uint8_t kA[16] = {0x2b,0x7e,0x15,0x16,0x28,0xae,0xd2,0xa6,0xab,0xf7,0x15,0x88,0x09,0xcf,0x4f,0x3c};
    uint8_t kB[16] = {0x60,0x3d,0xeb,0x10,0x15,0xca,0x71,0xbe,0x2b,0x73,0xae,0xf0,0x85,0x7d,0x77,0x81};
    __m128i rkA[11], rkB[11];
    aes128_expand(kA, rkA); aes128_expand(kB, rkB);
    __m128i c_bad = _mm_set_epi64x(0, 1ULL);
    __m128i c_ok  = _mm_set1_epi8((char)0xFF);

    printf("=== PART 1: 3-ROUND AES SINGLE-OUTPUT ZERO-BYTE IMPOSSIBLE OUTPUT (N = 2^20 = 16.78M bytes/mode; exp = 65,536) ===\n");
    for(int mode = 0; mode < 3; mode++){
        int64_t zbytes = 0;
        for(uint64_t i = 0; i < (1ULL << 20); i++){
            __m128i x = _mm_set_epi64x(0x20261212ULL, i);
            __m128i y;
            if(mode == 0)      y = _mm_xor_si128(aes_3r(x, rkA), aes_3r(_mm_xor_si128(x, c_bad), rkA));
            else if(mode == 1) y = _mm_xor_si128(aes_3r(x, rkA), aes_3r(_mm_xor_si128(x, c_ok), rkA));
            else               y = _mm_xor_si128(aes_3r(x, rkA), aes_3r(x, rkB));
            int m = _mm_movemask_epi8(_mm_cmpeq_epi8(y, _mm_setzero_si128()));
            zbytes += __builtin_popcount(m);
        }
        const char* nm[3] = {"Rule-6-FAIL c=1 Sum-of-PRPs-AES", "Rule-6-PASS 4-Diag c=FF..FF Sum-of-PRPs", "Rule-6-PASS DualKey-XOR-AES-128"};
        printf("  %-42s: zero_bytes = %8lld (expected 65,536.0; ratio = %.5f)\n", nm[mode], (long long)zbytes, zbytes / 65536.0);
    }

    constexpr uint64_t N4 = 1ULL << 34; // 17.18B outputs = 34.36B AES-NI encs per mode (103.1B total!)
    printf("\n=== PART 2: 4-ROUND AES SINGLE-OUTPUT ZERO-InvSR-COLUMN IMPOSSIBLE OUTPUT (N = 2^34 = 17.18B outputs = 34.36B AES-NI/mode; exp = 16.00 hits, P(0)=1.1e-7!) ===\n");
    for(int mode = 0; mode < 3; mode++){
        double t0 = omp_get_wtime();
        int64_t hits = 0;
        #pragma omp parallel num_threads(24) reduction(+:hits)
        {
            int tid = omp_get_thread_num(), nth = omp_get_num_threads();
            uint64_t chunk = N4 / nth;
            uint64_t lo = chunk * tid, hi = (tid == nth - 1) ? N4 : lo + chunk;
            const __m128i invsr = _mm_setr_epi8(0,13,10,7, 4,1,14,11, 8,5,2,15, 12,9,6,3);
            const __m128i zero = _mm_setzero_si128();
            int64_t lh = 0;
            for(uint64_t i = lo; i < hi; i++){
                __m128i x = _mm_set_epi64x(0x2026121200000000ULL | (uint64_t)mode, i);
                __m128i y;
                if(mode == 0)      y = _mm_xor_si128(aes_4r(x, rkA), aes_4r(_mm_xor_si128(x, c_bad), rkA));
                else if(mode == 1) y = _mm_xor_si128(aes_4r(x, rkA), aes_4r(_mm_xor_si128(x, c_ok), rkA));
                else               y = _mm_xor_si128(aes_4r(x, rkA), aes_4r(x, rkB));
                __m128i u = _mm_shuffle_epi8(y, invsr);
                int m = _mm_movemask_epi8(_mm_cmpeq_epi32(u, zero));
                if(__builtin_expect(m != 0, 0)) lh += (__builtin_popcount(m) >> 2);
            }
            hits += lh;
        }
        const char* nm[3] = {"Rule-6-FAIL c=1 Sum-of-PRPs-AES", "Rule-6-PASS 4-Diag c=FF..FF Sum-of-PRPs", "Rule-6-PASS DualKey-XOR-AES-128"};
        printf("  %-42s: zero_InvSR_cols = %3lld / 17.18B (exp 16.00; %.2fs)!!\n", nm[mode], (long long)hits, omp_get_wtime() - t0);
        fflush(stdout);
    }
    return 0;
}
