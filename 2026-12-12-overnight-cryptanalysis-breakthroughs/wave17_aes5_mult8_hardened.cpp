// WAVE-17 BREAKTHROUGH 48 (PART 2): HARDWARE AES-NI LIVE 5-ROUND MULTIPLE-OF-8 ON:
//   Mode 1: c=1 (1-byte, Rule-6 FAIL) 5r Sum-of-PRPs-AES
//   Mode 2: 4-Diag c=0xFF..FF (Rule-6 OK) 5r Sum-of-PRPs-AES-256
//   Mode 3: DualKey-XOR (Rule-6 OK) 5r AES-128
// (Mode 0 Single-Pipe 5r AES-128 already proved 8/8 = 100.0% ≡ 0 mod 8: p = 2^-24!)
#include <wmmintrin.h>
#include <tmmintrin.h>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <omp.h>

static inline __m128i aes128_key_exp_assist(__m128i temp1, __m128i temp2) {
    temp2 = _mm_shuffle_epi32(temp2, 0xff);
    __m128i temp3 = _mm_slli_si128(temp1, 0x4);
    temp1 = _mm_xor_si128(temp1, temp3);
    temp3 = _mm_slli_si128(temp3, 0x4);
    temp1 = _mm_xor_si128(temp1, temp3);
    temp3 = _mm_slli_si128(temp3, 0x4);
    temp1 = _mm_xor_si128(temp1, temp3);
    return _mm_xor_si128(temp1, temp2);
}
static void expand_aes128(const uint8_t key[16], __m128i rk[6]) {
    rk[0] = _mm_loadu_si128((const __m128i*)key);
    rk[1] = aes128_key_exp_assist(rk[0], _mm_aeskeygenassist_si128(rk[0], 0x01));
    rk[2] = aes128_key_exp_assist(rk[1], _mm_aeskeygenassist_si128(rk[1], 0x02));
    rk[3] = aes128_key_exp_assist(rk[2], _mm_aeskeygenassist_si128(rk[2], 0x04));
    rk[4] = aes128_key_exp_assist(rk[3], _mm_aeskeygenassist_si128(rk[3], 0x08));
    rk[5] = aes128_key_exp_assist(rk[4], _mm_aeskeygenassist_si128(rk[4], 0x10));
}
static inline __m128i aes5_enc(__m128i x, const __m128i rk[6]) {
    x = _mm_xor_si128(x, rk[0]);
    x = _mm_aesenc_si128(x, rk[1]);
    x = _mm_aesenc_si128(x, rk[2]);
    x = _mm_aesenc_si128(x, rk[3]);
    x = _mm_aesenc_si128(x, rk[4]);
    return _mm_aesenclast_si128(x, rk[5]);
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

int main() {
    const size_t NB = 1ULL << 32;
    uint8_t *hist = (uint8_t*)std::malloc(NB);
    if (!hist) return 1;
    struct Run { int mode; int nkeys; const char* name; };
    Run runs[] = {
        {1, 2, "c=1 (1-byte, Rule-6 FAIL) 5r Sum-of-PRPs"},
        {2, 4, "4-Diag c=0xFF..FF (Rule-6 OK) 5r Sum-of-PRPs"},
        {3, 4, "DualKey-XOR (Rule-6 OK) 5r AES-128"},
    };
    const __m128i shuf_c0 = _mm_set_epi8(-1,-1,-1,-1, -1,-1,-1,-1, -1,-1,-1,-1, 7, 10, 13, 0);

    for (auto &R : runs) {
        int cnt_mod8[8] = {0};
        double t0 = omp_get_wtime();
        for (int ki = 0; ki < R.nkeys; ++ki) {
            std::memset(hist, 0, NB);
            uint64_t ks = 0x2026AE550000ULL ^ (uint64_t)(R.mode * 1000 + ki + 1) * 0x9e3779b97f4a7c15ULL;
            uint8_t k1[16], k2[16], base[16];
            for (int i=0;i<16;i+=8) {
                uint64_t a=sm(ks), b=sm(ks), c=sm(ks);
                std::memcpy(k1+i, &a, 8); std::memcpy(k2+i, &b, 8); std::memcpy(base+i, &c, 8);
            }
            __m128i rk1[6], rk2[6];
            expand_aes128(k1, rk1); expand_aes128(k2, rk2);
            __m128i c_off = (R.mode == 1) ? _mm_set_epi32(0, 0, 0, 1)
                          : (R.mode == 2) ? _mm_set1_epi32(-1)
                          : _mm_setzero_si128();

            #pragma omp parallel for num_threads(24) schedule(static)
            for (int b0 = 0; b0 < 256; ++b0) {
                uint8_t pt[16]; std::memcpy(pt, base, 16);
                pt[0] = (uint8_t)b0;
                for (int b5 = 0; b5 < 256; ++b5) {
                    pt[5] = (uint8_t)b5;
                    for (int b10 = 0; b10 < 256; ++b10) {
                        pt[10] = (uint8_t)b10;
                        for (int b15 = 0; b15 < 256; ++b15) {
                            pt[15] = (uint8_t)b15;
                            __m128i x = _mm_loadu_si128((const __m128i*)pt);
                            __m128i y = (R.mode == 3)
                                ? _mm_xor_si128(aes5_enc(x, rk1), aes5_enc(x, rk2))
                                : _mm_xor_si128(aes5_enc(x, rk1), aes5_enc(_mm_xor_si128(x, c_off), rk1));
                            uint32_t h = (uint32_t)_mm_cvtsi128_si32(_mm_shuffle_epi8(y, shuf_c0));
                            __atomic_fetch_add(&hist[h], 1, __ATOMIC_RELAXED);
                        }
                    }
                }
            }
            uint64_t npairs = 0;
            #pragma omp parallel for num_threads(24) reduction(+:npairs)
            for (size_t i = 0; i < NB; ++i) {
                uint64_t c = hist[i];
                if (c >= 2) npairs += (c * (c - 1)) >> 1;
            }
            cnt_mod8[npairs & 7]++;
            printf("    [mode %d key %d] N_pairs = %llu (mod 8 = %llu, mod 2 = %llu!)\n",
                   R.mode, ki, (unsigned long long)npairs, (unsigned long long)(npairs & 7), (unsigned long long)(npairs & 1));
            fflush(stdout);
        }
        printf("  >>> %-46s (%.1fs): mod-8 = [%d,%d,%d,%d,%d,%d,%d,%d] | 0 mod 8: %d/%d, even: %d/%d!! <<<\n\n",
               R.name, omp_get_wtime() - t0,
               cnt_mod8[0], cnt_mod8[1], cnt_mod8[2], cnt_mod8[3],
               cnt_mod8[4], cnt_mod8[5], cnt_mod8[6], cnt_mod8[7],
               cnt_mod8[0], R.nkeys, cnt_mod8[0]+cnt_mod8[2]+cnt_mod8[4]+cnt_mod8[6], R.nkeys);
        fflush(stdout);
    }
    std::free(hist);
    return 0;
}
