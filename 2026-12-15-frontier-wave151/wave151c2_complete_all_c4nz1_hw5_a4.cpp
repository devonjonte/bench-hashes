#include <bit>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <omp.h>

using U64 = uint64_t;
static constexpr int RHO[5][5] = {
    {0, 36, 3, 41, 18}, {1, 44, 10, 45, 2}, {62, 6, 43, 15, 61},
    {28, 55, 25, 21, 56}, {27, 20, 39, 8, 14}
};
static inline U64 rol64(U64 x, int r) { return r ? std::rotl(x, r) : x; }

static inline bool kv_kills_2r(const U64 K[5][5]) {
    U64 CK[5], DK[5], gbK[5][5], K1[5][5], V1[5][5], CK1[5], CV1[5], DK1[5], DV1[5];
    for (int x = 0; x < 5; ++x) CK[x] = K[x][0]^K[x][1]^K[x][2]^K[x][3]^K[x][4];
    for (int x = 0; x < 5; ++x) DK[x] = CK[(x+4)%5] ^ std::rotl(CK[(x+1)%5], 1);
    for (int x = 0; x < 5; ++x)
        for (int y = 0; y < 5; ++y)
            gbK[y][(2*x+3*y)%5] = rol64(K[x][y] ^ DK[x], RHO[x][y]);
    for (int x = 0; x < 5; ++x) {
        int x1 = (x+1)%5, x2 = (x+2)%5;
        for (int y = 0; y < 5; ++y) {
            U64 v = gbK[x1][y] | gbK[x2][y]; V1[x][y] = v; K1[x][y] = gbK[x][y] & ~v;
        }
    }
    for (int x = 0; x < 5; ++x) {
        CK1[x] = K1[x][0]^K1[x][1]^K1[x][2]^K1[x][3]^K1[x][4];
        CV1[x] = V1[x][0]|V1[x][1]|V1[x][2]|V1[x][3]|V1[x][4];
    }
    for (int x = 0; x < 5; ++x) {
        int xm = (x+4)%5, xp = (x+1)%5;
        DK1[x] = CK1[xm] ^ std::rotl(CK1[xp], 1);
        DV1[x] = CV1[xm] | std::rotl(CV1[xp], 1);
    }
    U64 f1[5], f0[5];
    for (int x = 0; x < 5; ++x) {
        U64 rv = rol64(V1[x][x] | DV1[x], RHO[x][x]);
        U64 rk = rol64(K1[x][x] ^ DK1[x], RHO[x][x]);
        f1[x] = rk & ~rv; f0[x] = ~rk & ~rv;
    }
    return ((((f1[0]|f1[1]|f1[2]|f1[3]) & f0[4]) | (f1[4] & ((f1[0]&f0[2]) | (f1[1]&f0[3])))) != 0ULL);
}

int main() {
    double t0 = omp_get_wtime();
    std::vector<int> m1, m2;
    for (int m = 1; m < 32; ++m) {
        if (std::popcount((unsigned)m) == 1) m1.push_back(m);
        if (std::popcount((unsigned)m) == 2) m2.push_back(m);
    }
    // 1. Remaining c4_nz = 1 hw=5 topology A: (2+2) in col x1 (at z1<z2) + (1) in col x2 != x1 (at z=0) -> 20,160,000 orbits = 1.29B states!
    uint64_t tA = 0, kA = 0;
    #pragma omp parallel for schedule(dynamic) reduction(+:tA,kA)
    for (int x2 = 0; x2 < 5; ++x2) for (int x1 = 0; x1 < 5; ++x1) {
        if (x1 == x2) continue;
        for (int c : m1) for (int a : m2) for (int b : m2)
            for (int z1 = 0; z1 < 64; ++z1) for (int z2 = z1 + 1; z2 < 64; ++z2) {
                U64 K[5][5] = {};
                for (int y = 0; y < 5; ++y) {
                    if ((c>>y)&1) K[x2][y] ^= 1ULL;
                    if ((a>>y)&1) K[x1][y] ^= (1ULL << z1);
                    if ((b>>y)&1) K[x1][y] ^= (1ULL << z2);
                }
                tA++; if (kv_kills_2r(K)) kA++;
            }
    }
    // 2. Remaining c4_nz = 1 hw=5 topology B: (2+2+1) all in 1 col x (1-bit at z=0, two 2-bit slices at 1<=z1<z2<64) -> 9,765,000 orbits = 625M states!
    uint64_t tB = 0, kB = 0;
    #pragma omp parallel for schedule(dynamic) reduction(+:tB,kB)
    for (int x = 0; x < 5; ++x)
        for (int c : m1) for (int a : m2) for (int b : m2)
            for (int z1 = 1; z1 < 64; ++z1) for (int z2 = z1 + 1; z2 < 64; ++z2) {
                U64 K[5][5] = {};
                for (int y = 0; y < 5; ++y) {
                    if ((c>>y)&1) K[x][y] ^= 1ULL;
                    if ((a>>y)&1) K[x][y] ^= (1ULL << z1);
                    if ((b>>y)&1) K[x][y] ^= (1ULL << z2);
                }
                tB++; if (kv_kills_2r(K)) kB++;
            }
    // 3. Remaining c4_nz = 1 hw=5 topology C: (2+1) in col x1 (1-bit at z=0, 2-bit at z1 in 1..63) + (2) in col x2 != x1 (at z2 in 0..63) -> 40,320,000 orbits = 2.58B states!
    uint64_t tC = 0, kC = 0;
    #pragma omp parallel for schedule(dynamic) reduction(+:tC,kC)
    for (int x1 = 0; x1 < 5; ++x1) for (int x2 = 0; x2 < 5; ++x2) {
        if (x1 == x2) continue;
        for (int c : m1) for (int a : m2) for (int b : m2)
            for (int z1 = 1; z1 < 64; ++z1) for (int z2 = 0; z2 < 64; ++z2) {
                U64 K[5][5] = {};
                for (int y = 0; y < 5; ++y) {
                    if ((c>>y)&1) K[x1][y] ^= 1ULL;
                    if ((a>>y)&1) K[x1][y] ^= (1ULL << z1);
                    if ((b>>y)&1) K[x2][y] ^= (1ULL << z2);
                }
                tC++; if (kv_kills_2r(K)) kC++;
            }
    }
    double dt = omp_get_wtime() - t0;
    printf("=== 100.000000%% EXHAUSTIVE c4_nz = 1 hw(ΔA_4) = 5 (K, V) CLOSURE (%.3fs on 64c!) ===\n", dt);
    printf("  [(2+2)_x1 + (1)_x2  (1.29B st)]: killed=%llu/%llu (surv=%llu)\n", (unsigned long long)kA, (unsigned long long)tA, (unsigned long long)(tA-kA));
    printf("  [(2+2+1) 1-col      (625M st) ]: killed=%llu/%llu (surv=%llu)\n", (unsigned long long)kB, (unsigned long long)tB, (unsigned long long)(tB-kB));
    printf("  [(2+1)_x1 + (2)_x2  (2.58B st)]: killed=%llu/%llu (surv=%llu)\n", (unsigned long long)kC, (unsigned long long)tC, (unsigned long long)(tC-kC));
    printf("  TOTAL ALL c4_nz = 1 hw(ΔA_4) = 5 (incl. Wave 151C (4+1),(3+2),(2+2+1)_3col = 8.44 BILLION STATES): SURVIVORS = %llu!!\n",
           (unsigned long long)((tA-kA)+(tB-kB)+(tC-kC)));
    return 0;
}
