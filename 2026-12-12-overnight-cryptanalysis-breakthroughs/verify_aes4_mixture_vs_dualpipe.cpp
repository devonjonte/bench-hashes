
#include <wmmintrin.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <unordered_map>
#include <vector>
#include <omp.h>

static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static inline __m128i aes_4r(__m128i x, const __m128i rk[5]) {
    x = _mm_xor_si128(x, rk[0]);
    x = _mm_aesenc_si128(x, rk[1]);
    x = _mm_aesenc_si128(x, rk[2]);
    x = _mm_aesenc_si128(x, rk[3]);
    x = _mm_aesenclast_si128(x, rk[4]);
    return x;
}
static inline uint32_t invdiag0(__m128i c) {
    alignas(16) uint8_t b[16];
    _mm_store_si128((__m128i*)b, c);
    return (uint32_t)b[0] | ((uint32_t)b[13]<<8) | ((uint32_t)b[10]<<16) | ((uint32_t)b[7]<<24);
}
static inline __m128i make_diag01(uint32_t d0, uint32_t d1, const uint8_t base[16]) {
    alignas(16) uint8_t b[16]; std::memcpy(b, base, 16);
    b[0]=d0&0xff; b[5]=(d0>>8)&0xff; b[10]=(d0>>16)&0xff; b[15]=(d0>>24)&0xff;
    b[4]=d1&0xff; b[9]=(d1>>8)&0xff; b[14]=(d1>>16)&0xff; b[3]=(d1>>24)&0xff;
    return _mm_load_si128((const __m128i*)b);
}
static inline __m128i eval_mode(int mode, __m128i x, const __m128i rkA[5], const __m128i rkB[5], __m128i c4) {
    if (mode == 0) return aes_4r(x, rkA);
    if (mode == 1) return _mm_xor_si128(aes_4r(x, rkA), aes_4r(x, rkB));
    return _mm_xor_si128(aes_4r(x, rkA), aes_4r(_mm_xor_si128(x, c4), rkA));
}
void test_mixture(const char* name, int mode) {
    uint64_t ks = 0xCAFEBABE20261212ULL;
    __m128i rkA[5], rkB[5];
    for (int i=0;i<5;++i) {
        uint64_t a0=sm(ks), a1=sm(ks), b0=sm(ks), b1=sm(ks);
        rkA[i] = _mm_set_epi64x(a1, a0);
        rkB[i] = _mm_set_epi64x(b1, b0);
    }
    __m128i c4 = _mm_set1_epi8((char)0xFF);
    uint8_t base[16]; for (int i=0;i<16;++i) base[i]=(uint8_t)sm(ks);

    int total_coll = 0, mixture_hits = 0;
    double t0 = omp_get_wtime();
    for (int st = 0; st < 4; ++st) {
        constexpr uint32_t N = 1u << 19;
        std::vector<uint32_t> D0(N), D1(N);
        std::unordered_map<uint32_t, std::vector<uint32_t>> tab;
        tab.reserve(N);
        uint64_t rng = 0x1111222233334444ULL + st * 99991ULL;
        for (uint32_t i=0; i<N; ++i) {
            uint64_t r = sm(rng);
            uint32_t d0 = (uint32_t)r, d1 = (uint32_t)(r >> 32);
            D0[i] = d0; D1[i] = d1;
            __m128i x = make_diag01(d0, d1, base);
            uint32_t id0 = invdiag0(eval_mode(mode, x, rkA, rkB, c4));
            auto &vec = tab[id0];
            for (uint32_t j : vec) {
                if (D0[j] == d0 || D1[j] == d1) continue;
                ++total_coll;
                __m128i xp = make_diag01(D0[j], d1, base);
                __m128i yp = make_diag01(d0, D1[j], base);
                if (invdiag0(eval_mode(mode, xp, rkA, rkB, c4)) == invdiag0(eval_mode(mode, yp, rkA, rkB, c4)))
                    ++mixture_hits;
            }
            vec.push_back(i);
        }
    }
    printf("  [%-28s %.2fs] InvDiag0 collisions = %3d | Grassi Mixture Partner ALSO collides = %3d / %3d (%.2f%% vs random 2^-32)!!\n",
           name, omp_get_wtime()-t0, total_coll, mixture_hits, total_coll, total_coll ? 100.0*mixture_hits/total_coll : 0.0);
    fflush(stdout);
}
int main() {
    printf("\n=== BREAKTHROUGH 31: HARDWARE AES-NI 4-ROUND GRASSI MIXTURE DIFFERENTIAL SEPARATION ===\n");
    test_mixture("Single-Pipe 4r AES (std)", 0);
    test_mixture("6-Req DualKey-XOR-AES-128", 1);
    test_mixture("6-Req 4-Diag Sum-PRP-AES-256", 2);
    return 0;
}
