// Wave 83F (TICK 12): 64-core disjoint-seeded sweep of our 2^{510} 1.0r-cancelled
// 62 B vs 63 B OFFICIAL REAL FIXED-IV BLAKE3 family hunting record 2.0r folded near-collisions!
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <omp.h>

static uint32_t B3_IV[8];
static const int PERM[16] = {2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8};
static inline uint32_t ror32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline void G(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d, uint32_t mx, uint32_t my) {
    a = a + b + mx; d = ror32(d ^ a, 16);
    c = c + d;      b = ror32(b ^ c, 12);
    a = a + b + my; d = ror32(d ^ a, 8);
    c = c + d;      b = ror32(b ^ c, 7);
}
static inline void half_round(uint32_t s[16], const uint32_t m[16], bool diag) {
    if (!diag) {
        G(s[0],s[4],s[8],s[12],  m[0],m[1]); G(s[1],s[5],s[9],s[13],  m[2],m[3]);
        G(s[2],s[6],s[10],s[14], m[4],m[5]); G(s[3],s[7],s[11],s[15], m[6],m[7]);
    } else {
        G(s[0],s[5],s[10],s[15], m[8],m[9]);  G(s[1],s[6],s[11],s[12], m[10],m[11]);
        G(s[2],s[7],s[8],s[13],  m[12],m[13]); G(s[3],s[4],s[9],s[14], m[14],m[15]);
    }
}
static inline void compress(const uint32_t m_in[16], uint32_t blen, int hrs, uint32_t out[8]) {
    uint32_t s[16] = {B3_IV[0],B3_IV[1],B3_IV[2],B3_IV[3],B3_IV[4],B3_IV[5],B3_IV[6],B3_IV[7],
                      B3_IV[0],B3_IV[1],B3_IV[2],B3_IV[3],0,0,blen,11};
    uint32_t m[16], nm[16];
    std::memcpy(m, m_in, sizeof(m));
    for (int hr = 0; hr < hrs; hr++) {
        half_round(s, m, hr & 1);
        if ((hr & 1) && hr + 1 < hrs) {
            for (int i = 0; i < 16; i++) nm[i] = m[PERM[i]];
            std::memcpy(m, nm, sizeof(m));
        }
    }
    for (int i = 0; i < 8; i++) out[i] = s[i] ^ s[i + 8];
}
static void init_iv() {
    std::vector<int> p;
    for (int x = 2; (int)p.size() < 8; x++) {
        bool ok = true; for (int q : p) if (x % q == 0) { ok = false; break; }
        if (ok) p.push_back(x);
    }
    for (int i = 0; i < 8; i++) {
        long double r = std::sqrt((long double)p[i]);
        B3_IV[i] = (uint32_t)std::floor((r - std::floor(r)) * 4294967296.0L);
    }
}
static inline uint64_t sm(uint64_t &x) {
    uint64_t z = (x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
int main(int argc, char **argv) {
    init_iv();
    uint32_t z16[16] = {0}, kat[8];
    compress(z16, 0, 14, kat);
    if (kat[0] != 0xb94913afU) { std::fprintf(stderr, "KAT FAIL %08x\n", kat[0]); return 1; }
    uint32_t need_lsb = (B3_IV[2] + B3_IV[6]) & 1U;
    uint64_t total = 1ULL << std::atoi(argv[1]);
    std::printf("[KAT PASS] BLAKE3('')=%08x | need_lsb=%u | sweeping 2^%s (%llu) 1.0r-cancelled 62v63B pairs...\n",
                kat[0], need_lsb, argv[1], (unsigned long long)total);

    int best_hw = 256;
    uint32_t best_m[16] = {0};
    double t0 = omp_get_wtime();

    #pragma omp parallel
    {
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = total / (uint64_t)nth;
        uint64_t seed = 0x83f0202612140000ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(seed); rng = sm(rng);
        int lbest = 256; uint32_t lm[16] = {0};

        for (uint64_t it = 0; it < per; it++) {
            uint32_t mA[16];
            for (int i = 0; i < 16; i += 2) {
                uint64_t r = sm(rng);
                mA[i] = (uint32_t)r; mA[i+1] = (uint32_t)(r >> 32);
            }
            mA[15] &= 0x0000FFFFU;
            // Enforce exact R0_Col 1.0r cancellation AND minimal carry on mA[4]+1 and mA[5]-1!
            mA[4] = (mA[4] & ~3U) | need_lsb; // minimal carry (1 bit if need_lsb==0, 2 bits if 1!)
            mA[5] = (mA[5] & ~1U) | 1U;       // odd -> mA[5]-1 flips ONLY bit 0 (ZERO borrow!)
            // Compute R0 once (identical on A and B!), then R1_Col cols 0..2 once, then ONLY G_3 + R1_Diag x2!
            uint32_t s[16] = {B3_IV[0],B3_IV[1],B3_IV[2],B3_IV[3],B3_IV[4],B3_IV[5],B3_IV[6],B3_IV[7],
                              B3_IV[0],B3_IV[1],B3_IV[2],B3_IV[3],0,0,62,11};
            half_round(s, mA, false);
            half_round(s, mA, true);
            uint32_t pmA[16];
            for (int i = 0; i < 16; i++) pmA[i] = mA[PERM[i]];
            uint32_t sA[16], sB[16];
            std::memcpy(sA, s, sizeof(s));
            G(sA[0],sA[4],sA[8],sA[12],  pmA[0],pmA[1]);
            G(sA[1],sA[5],sA[9],sA[13],  pmA[2],pmA[3]);
            G(sA[2],sA[6],sA[10],sA[14], pmA[4],pmA[5]);
            std::memcpy(sB, sA, sizeof(sA));
            G(sA[3],sA[7],sA[11],sA[15], pmA[6],     pmA[7]);
            G(sB[3],sB[7],sB[11],sB[15], pmA[6] + 1, pmA[7]);
            half_round(sA, pmA, true);
            pmA[11] -= 1U;
            half_round(sB, pmA, true);
            int hw = 0;
            for (int i = 0; i < 8; i++) hw += __builtin_popcount((sA[i]^sA[i+8]) ^ (sB[i]^sB[i+8]));
            if (hw < lbest) { lbest = hw; std::memcpy(lm, mA, sizeof(lm)); }
        }
        #pragma omp critical
        {
            if (lbest < best_hw) { best_hw = lbest; std::memcpy(best_m, lm, sizeof(best_m)); }
        }
    }
    double dt = omp_get_wtime() - t0;
    // Full independent verify of best_m!
    uint32_t mB[16]; std::memcpy(mB, best_m, sizeof(mB)); mB[4] += 1; mB[5] -= 1;
    uint32_t oA1[8], oB1[8], oA2[8], oB2[8];
    compress(best_m, 62, 2, oA1); compress(mB, 63, 2, oB1);
    compress(best_m, 62, 4, oA2); compress(mB, 63, 4, oB2);
    int hw1 = 0, hw2 = 0;
    for (int i = 0; i < 8; i++) { hw1 += __builtin_popcount(oA1[i]^oB1[i]); hw2 += __builtin_popcount(oA2[i]^oB2[i]); }
    std::printf("DONE in %.2fs: best 2.0r REAL FIXED-IV 62v63B hw = %d (%d/256 matching bits!!) | 1.0r diff=%d\n",
                dt, hw2, 256 - hw2, hw1);
    std::printf("BEST_M_A: ");
    for (int i = 0; i < 16; i++) std::printf("%08x%s", best_m[i], i < 15 ? " " : "\n");
    return 0;
}
