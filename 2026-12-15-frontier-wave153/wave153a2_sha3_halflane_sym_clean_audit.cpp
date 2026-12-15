#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <omp.h>

using U64 = uint64_t;
static constexpr int RHO[5][5] = {
    {0, 36, 3, 41, 18}, {1, 44, 10, 45, 2}, {62, 6, 43, 15, 61},
    {28, 55, 25, 21, 56}, {27, 20, 39, 8, 14}
};
static U64 RC[24];
static void init_rc() {
    uint8_t r = 1;
    for (int i = 0; i < 24; ++i) {
        U64 c = 0;
        for (int j = 0; j < 7; ++j) {
            if (r & 1) c ^= (1ULL << ((1 << j) - 1));
            r = (uint8_t)((r << 1) ^ ((r & 0x80) ? 0x71 : 0));
        }
        RC[i] = c;
    }
}
static inline U64 sm64(U64 &s) {
    s += 0x9e3779b97f4a7c15ULL;
    U64 z = s;
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static inline void keccak_round(U64 A[5][5], int ir) {
    U64 C[5], D[5], B[5][5];
    for (int x = 0; x < 5; ++x) C[x] = A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4];
    for (int x = 0; x < 5; ++x) D[x] = C[(x+4)%5] ^ std::rotl(C[(x+1)%5], 1);
    for (int x = 0; x < 5; ++x)
        for (int y = 0; y < 5; ++y)
            B[y][(2*x+3*y)%5] = RHO[x][y] ? std::rotl(A[x][y] ^ D[x], RHO[x][y]) : (A[x][y] ^ D[x]);
    for (int x = 0; x < 5; ++x)
        for (int y = 0; y < 5; ++y)
            A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y]) & B[(x+2)%5][y]);
    A[0][0] ^= RC[ir];
}

int main() {
    init_rc();
    const uint64_t N = 1ULL << 25; // 33,554,432 completely independent samples!
    for (int start_r : {2, 3}) {
        uint64_t bit_eq[4][32] = {};
        double sum_a = 0.0;
        int min_a = 128;
        #pragma omp parallel num_threads(64)
        {
            uint64_t lbeq[4][32] = {};
            double lsum = 0.0;
            int lmin = 128;
            // PROPER non-overlapping splitmix64 seeding!
            U64 seed = (0x517cc1b727220a95ULL + 1000003ULL * (U64)start_r)
                     ^ ((U64)(omp_get_thread_num() + 1) * 0xd1b54a32d192ed03ULL);
            seed = sm64(seed); seed = sm64(seed);
            #pragma omp for schedule(static)
            for (uint64_t i = 0; i < N; ++i) {
                U64 A[5][5];
                for (int x = 0; x < 5; ++x)
                    for (int y = 0; y < 5; ++y) {
                        uint32_t v = (uint32_t)sm64(seed);
                        A[x][y] = (U64)v | ((U64)v << 32);
                    }
                for (int r = start_r; r < 6; ++r) keccak_round(A, r);
                int da = 0;
                for (int x = 0; x < 4; ++x) {
                    uint32_t df = (uint32_t)((A[x][0] ^ (A[x][0] >> 32)) & 0xFFFFFFFFULL);
                    da += std::popcount(df);
                    for (int b = 0; b < 32; ++b) if (!((df >> b) & 1)) lbeq[x][b]++;
                }
                lsum += da;
                if (da < lmin) lmin = da;
            }
            #pragma omp critical
            {
                sum_a += lsum;
                if (lmin < min_a) min_a = lmin;
                for (int x = 0; x < 4; ++x) for (int b = 0; b < 32; ++b) bit_eq[x][b] += lbeq[x][b];
            }
        }
        int det_sym = 0, det_anti = 0, sig5 = 0;
        double best_z = 0.0; int bx = 0, bb = 0;
        printf("\n=== CLEAN RNG 100%%-SYM A_%d -> 6r SHA3-256 (N = 2^25 = %llu) ===\n", start_r, (unsigned long long)N);
        printf("  A_6 digest mean_asym = %.4f / 128 | min_asym = %d / 128\n", sum_a / N, min_a);
        for (int x = 0; x < 4; ++x) for (int b = 0; b < 32; ++b) {
            double p = (double)bit_eq[x][b] / N;
            double z = std::fabs(p - 0.5) * 2.0 * std::sqrt((double)N);
            if (bit_eq[x][b] == N) det_sym++;
            if (bit_eq[x][b] == 0) det_anti++;
            if (z >= 5.0) sig5++;
            if (z > best_z) { best_z = z; bx = x; bb = b; }
        }
        printf("  det_sym(p=1)=%d | det_anti(p=0)=%d | total_det=%d/128 | sig(>=5s)=%d/128\n",
               det_sym, det_anti, det_sym + det_anti, sig5);
        printf("  strongest bit: lane(%d,0).b%02d p=%.6f (|Z|=%.2f sigma)\n",
               bx, bb, (double)bit_eq[bx][bb]/N, best_z);
        if (start_r == 3) {
            printf("  ALL deterministic A_6 bits from 100%%-sym A_3:\n");
            for (int x = 0; x < 4; ++x) for (int b = 0; b < 32; ++b) {
                if (bit_eq[x][b] == N) printf("    SYM  (%d,0).b%02d (bit_low == bit_high)\n", x, b);
                if (bit_eq[x][b] == 0) printf("    ANTI (%d,0).b%02d (bit_low != bit_high)\n", x, b);
            }
        }
    }
    return 0;
}
