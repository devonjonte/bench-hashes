// WAVE-17 BREAKTHROUGH 48: HARDWARE AES-NI LIVE TEST OF GRASSI-RECHBERGER-RONJOM (EUROCRYPT 2017)
// 5-ROUND AES "MULTIPLE-OF-8" DISTINGUISHER ACROSS:
//   (1) Single-pipe 5-round AES-128/256 (ground truth: MUST be 100% ≡ 0 mod 8 on every key!!),
//   (2) Rule-6-violating 1-byte c=1 Sum-of-PRPs 5-round AES (c ∈ Diag 0!),
//   (3) Rule-6-compliant 4-Diag c=0xFF..FF Sum-of-PRPs 5-round AES-256,
//   (4) Rule-6-compliant DualKey-XOR 5-round AES-128 (E_{k1}(x) ^ E_{k2}(x))!!
//
// Recall Grassi-Rechberger-Ronjom (EUROCRYPT 2017, Thm. 3):
//   Take a diagonal subspace D_0 (2^32 plaintexts varying bytes 0,5,10,15; other 12 bytes fixed).
//   After 5 full AES rounds (no final MixColumns? Wait: 4 full rounds + 5th round WITHOUT MixColumns = standard 5r AES
//   where final MC is omitted, so inverse-MC maps mixed column M_0 back to inverse-ShiftRows column C_0 = bytes 0,13,10,7!!
//   Equivalently, with 5 FULL rounds INCLUDING MixColumns at R5, apply InvMixColumns to ciphertext and count collisions
//   on ANY inverse-ShiftRows column (e.g. bytes {0, 13, 10, 7} -> 32-bit hash bucket!!)!
//   Wait: in standard 5-round AES (AK0 -> [SB,SR,MC,AK]*4 -> [SB,SR,AK5], NO MC in R5!), a mixed column M_0
//   is simply the 4 bytes of ShiftRows(Col 0) = bytes {0, 13, 10, 7} (or inverse-SR of Col 0 = {0, 1, 2, 3} before SR -> after SR = {0, 13, 10, 7})!
//   Even simpler: take 1 byte of Diag 0 (2^8)?? NO — Multiple-of-8 requires ALL 4 bytes of ONE diagonal D_0 (2^32 plaintexts!),
//   wait: counting colliding pairs on a 32-bit column among 2^32 plaintexts only needs a 2^32-entry uint8_t histogram (4 GiB RAM —
//   x86-workhorse has 754 GiB RAM!!) and takes ONLY ~1.5 SECONDS PER KEY on 24 AES-NI cores!!
//   Wait: let's verify Multiple-of-8 on 1 single-pipe 5r AES key FIRST (takes ~1.5s!), then run 16 keys across ALL 4 modes!!
#include <wmmintrin.h>
#include <tmmintrin.h>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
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
static void expand_aes128(const uint8_t key[16], __m128i rk[11]) {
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
    x = _mm_aesenclast_si128(x, rk[5]); // Standard 5-round AES (4 full rounds + final SB,SR,AK5, no final MC!)
    return x;
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

// Extract the 96-bit complement of an inverse-ShiftRows column? NO!
// Recall Grassi-Rechberger-Ronjom EUROCRYPT 2017 Theorem 3:
//   Let x vary over ONE full diagonal D_0 (2^32 plaintexts: bytes 0, 5, 10, 15).
//   Count unordered pairs {x, y} in D_0 (x != y) whose 5-round ciphertexts c(x), c(y) differ ONLY inside
//   ONE inverse-ShiftRows column — i.e., agree on the OTHER THREE inverse-ShiftRows columns (96 bits!),
//   OR equivalently count pairs that COLLIDE on ONE inverse-ShiftRows column (32 bits: bytes {0, 13, 10, 7})!
//   WAIT A SECOND!! CHECK THEOREM 3 OF GRASSI-RECHBERGER-RONJOM (EUROCRYPT 2017):
//     The number of pairs {x, y} in D_0 such that c(x) ^ c(y) ∈ M_J (for ANY subset J of 1, 2, or 3 mixed columns!)
//     is ALWAYS A MULTIPLE OF 8!
//     - For |J| = 3 (colliding on 1 inverse-SR column = 32 bits = bytes {0, 13, 10, 7}!!):
//       Every bucket h ∈ {0..2^32-1} has count n_h, and the TOTAL number of unordered colliding pairs
//       is N_pairs = sum_h n_h*(n_h - 1)/2 (~2^31 pairs, EXACTLY computable in 1.2s with a 4 GiB uint8_t array!!)!
//     - Let's verify N_pairs % 8 == 0 on 5-round single-pipe AES FIRST!!

int main() {
    printf("=== WAVE-17 BREAKTHROUGH 48: HARDWARE AES-NI 5-ROUND MULTIPLE-OF-8 (EUROCRYPT 2017) ===\n");
    printf("=== Single-Pipe 5r AES vs. c=1 Sum-of-PRPs vs. 4-Diag Sum-of-PRPs vs. DualKey-XOR!! ===\n\n");

    // Allocate 4 GiB bucket table once (tiny on 754 GiB x86-workhorse!) using uint8_t (max Poisson count on 2^32/2^32 is ~14 << 255!)
    const size_t NB = 1ULL << 32;
    uint8_t *hist = (uint8_t*)std::malloc(NB);
    if (!hist) { printf("malloc failed!\n"); return 1; }

    // Wait: to avoid atomic contention on 24 threads, partition by outer byte b0 ∈ {0..255}?!
    // No! The hash bucket h = bytes {0, 13, 10, 7} is random across threads!
    // Even cleaner & ZERO lock contention: 24 threads write to 16 radix partitions or simply use atomic fetch_add on 4 GiB
    // (collision rate per cache line is ~1/2^26 -> ZERO contention, ~2.5s per full 2^32 sweep on 24 cores!!)!
    const char* mode_names[4] = {
        "Single-Pipe 5r AES-128 (Grassi 2017 baseline)",
        "c=1 (1-byte, Rule-6 FAIL!) 5r Sum-of-PRPs",
        "4-Diag c=0xFF..FF (Rule-6 OK) 5r Sum-of-PRPs",
        "DualKey-XOR (Rule-6 OK) 5r AES-128"
    };
    const int NKEYS = 8; // 8 independent random keys per mode (32 full 2^32 sweeps total, ~60s total? Let's time 1 key first -> ~2s!)

    for (int mode = 0; mode < 4; ++mode) {
        int cnt_mod8[8] = {0};
        double t0 = omp_get_wtime();
        for (int ki = 0; ki < NKEYS; ++ki) {
            std::memset(hist, 0, NB);
            uint64_t ks = 0x2026AE550000ULL ^ (uint64_t)(mode * 1000 + ki + 1) * 0x9e3779b97f4a7c15ULL;
            uint8_t k1[16], k2[16], base[16];
            for (int i=0;i<16;i+=8) {
                uint64_t a=sm(ks), b=sm(ks), c=sm(ks);
                std::memcpy(k1+i, &a, 8); std::memcpy(k2+i, &b, 8); std::memcpy(base+i, &c, 8);
            }
            __m128i rk1[11], rk2[11];
            expand_aes128(k1, rk1); expand_aes128(k2, rk2);
            __m128i c_off = (mode == 1) ? _mm_set_epi32(0, 0, 0, 1)
                          : (mode == 2) ? _mm_set1_epi32(-1)
                          : _mm_setzero_si128();
            // Shuffle mask to pack inverse-ShiftRows Column 0 = bytes {0, 13, 10, 7} into low 32 bits!
            // Wait: verify ShiftRows on column 0:
            //   In AES state (col-major: idx = 4*col + row):
            //     Col 0 before SR = {0, 1, 2, 3}.
            //     ShiftRows shifts row r LEFT by r cols:
            //       (0,0)->(0,0)=0, (0,1)->(3,1)=13, (0,2)->(2,2)=10, (0,3)->(1,3)=7!!
            //     YES!! Bytes {0, 13, 10, 7} are EXACTLY ShiftRows(Col 0) = 1 inverse-ShiftRows column!!
            //   And Diag 0 = {0, 5, 10, 15} (row 0 col 0, row 1 col 1, row 2 col 2, row 3 col 3)!
            const __m128i shuf_c0 = _mm_set_epi8(-1,-1,-1,-1, -1,-1,-1,-1, -1,-1,-1,-1, 7, 10, 13, 0);

            #pragma omp parallel for num_threads(24) schedule(static)
            for (int b0 = 0; b0 < 256; ++b0) {
                uint8_t pt[16]; std::memcpy(pt, base, 16);
                pt[0] = (uint8_t)b0;
                for (int b5 = 0; b5 < 256; ++b5) {
                    pt[5] = (uint8_t)b5;
                    for (int b10 = 0; b10 < 256; ++b10) {
                        pt[10] = (uint8_t)b10;
                        // Unroll inner b15 = 0..255!
                        for (int b15 = 0; b15 < 256; ++b15) {
                            pt[15] = (uint8_t)b15;
                            __m128i x = _mm_loadu_si128((const __m128i*)pt);
                            __m128i y;
                            if (mode == 0) {
                                y = aes5_enc(x, rk1);
                            } else if (mode == 1 || mode == 2) {
                                y = _mm_xor_si128(aes5_enc(x, rk1), aes5_enc(_mm_xor_si128(x, c_off), rk1));
                            } else {
                                y = _mm_xor_si128(aes5_enc(x, rk1), aes5_enc(x, rk2));
                            }
                            uint32_t h = (uint32_t)_mm_cvtsi128_si32(_mm_shuffle_epi8(y, shuf_c0));
                            __atomic_fetch_add(&hist[h], 1, __ATOMIC_RELAXED);
                        }
                    }
                }
            }
            // Sum unordered colliding pairs N_pairs = sum_h n_h*(n_h - 1)/2!!
            uint64_t npairs = 0;
            #pragma omp parallel for num_threads(24) reduction(+:npairs)
            for (size_t i = 0; i < NB; ++i) {
                uint64_t c = hist[i];
                if (c >= 2) npairs += (c * (c - 1)) >> 1;
            }
            cnt_mod8[npairs & 7]++;
            if (ki < 3) printf("    [mode %d key %d] N_pairs = %llu (mod 8 = %llu!)\n",
                               mode, ki, (unsigned long long)npairs, (unsigned long long)(npairs & 7));
            fflush(stdout);
        }
        printf("  >>> %-46s (%.1fs): mod-8 hist = [%d,%d,%d,%d,%d,%d,%d,%d] | 0 mod 8: %d/%d, even: %d/%d!! <<<\n\n",
               mode_names[mode], omp_get_wtime() - t0,
               cnt_mod8[0], cnt_mod8[1], cnt_mod8[2], cnt_mod8[3],
               cnt_mod8[4], cnt_mod8[5], cnt_mod8[6], cnt_mod8[7],
               cnt_mod8[0], NKEYS, cnt_mod8[0]+cnt_mod8[2]+cnt_mod8[4]+cnt_mod8[6], NKEYS);
        fflush(stdout);
    }
    std::free(hist);
    return 0;
}
