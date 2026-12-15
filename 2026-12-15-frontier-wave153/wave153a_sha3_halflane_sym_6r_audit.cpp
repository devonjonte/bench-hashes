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
static inline int dig_asym(const U64 A[5][5]) {
    int s = 0;
    for (int x = 0; x < 4; ++x) s += std::popcount((uint32_t)((A[x][0] ^ (A[x][0] >> 32)) & 0xFFFFFFFFULL));
    return s; // 0..128 (0 = 100% half-lane symmetric digest!)
}

int main() {
    init_rc();
    for (int r = 0; r < 6; ++r) {
        uint32_t a = (uint32_t)((RC[r] ^ (RC[r] >> 32)) & 0xFFFFFFFFULL);
        printf("  RC[%d] = 0x%016llx | half-lane asym = %d bits (mask 0x%08x)\n", r, (unsigned long long)RC[r], std::popcount(a), a);
    }
    // Measure exact half-lane asymmetry distribution across 16,777,216 (2^24) random 100%-symmetric A_2 states
    // AND across 2^24 random 100%-symmetric A_3 states (testing 2-block / 3-block symmetric reachability -> R_3..R_5)!
    const uint64_t N = 1ULL << 24;
    for (int start_r : {2, 3}) {
        int min_a[7] = {128,128,128,128,128,128,128};
        double sum_a[7] = {};
        uint64_t bit_eq[4][32] = {};
        #pragma omp parallel num_threads(64)
        {
            int lmin[7] = {128,128,128,128,128,128,128};
            double lsum[7] = {};
            uint64_t lbeq[4][32] = {};
            uint64_t s = 0x9e3779b97f4a7c15ULL * (uint64_t)(omp_get_thread_num() + 1 + 100*start_r);
            auto next64 = [&]() { s += 0x9e3779b97f4a7c15ULL; U64 z = s; z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); };
            #pragma omp for schedule(static)
            for (uint64_t i = 0; i < N; ++i) {
                U64 A[5][5];
                for (int x = 0; x < 5; ++x)
                    for (int y = 0; y < 5; ++y) {
                        uint32_t v = (uint32_t)next64();
                        A[x][y] = (U64)v | ((U64)v << 32); // 100% half-lane symmetric!
                    }
                for (int r = start_r; r < 6; ++r) {
                    keccak_round(A, r);
                    int da = dig_asym(A);
                    if (da < lmin[r + 1]) lmin[r + 1] = da;
                    lsum[r + 1] += da;
                }
                // Record per-bit symmetry bias at A_6 (6-round SHA3-256!)
                for (int x = 0; x < 4; ++x) {
                    uint32_t df = (uint32_t)((A[x][0] ^ (A[x][0] >> 32)) & 0xFFFFFFFFULL);
                    for (int b = 0; b < 32; ++b) if (!((df >> b) & 1)) lbeq[x][b]++;
                }
            }
            #pragma omp critical
            {
                for (int r = start_r + 1; r <= 6; ++r) {
                    if (lmin[r] < min_a[r]) min_a[r] = lmin[r];
                    sum_a[r] += lsum[r];
                }
                for (int x = 0; x < 4; ++x) for (int b = 0; b < 32; ++b) bit_eq[x][b] += lbeq[x][b];
            }
        }
        printf("\n=== 100%%-SYMMETRIC A_%d -> 6-ROUND SHA3-256 (N = 2^24 = %llu) ===\n", start_r, (unsigned long long)N);
        for (int r = start_r + 1; r <= 6; ++r)
            printf("  After R_%d (A_%d): mean_asym = %6.3f / 128 | min_asym = %2d / 128\n", r-1, r, sum_a[r]/N, min_a[r]);
        double best_z = 0.0; int bx = 0, bb = 0;
        for (int x = 0; x < 4; ++x) for (int b = 0; b < 32; ++b) {
            double p = (double)bit_eq[x][b] / N;
            double z = std::fabs(p - 0.5) * 2.0 * std::sqrt((double)N);
            if (z > best_z) { best_z = z; bx = x; bb = b; }
        }
        printf("  A_6 (6r SHA3-256) strongest half-lane symmetry bit: lane(%d,0).b%02d p=%.6f (|Z|=%.2f sigma!)\n",
               bx, bb, (double)bit_eq[bx][bb]/N, best_z);
    }
    return 0;
}
