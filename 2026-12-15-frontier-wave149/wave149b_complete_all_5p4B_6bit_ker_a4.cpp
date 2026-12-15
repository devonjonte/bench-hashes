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
    for (int x = 0; x < 5; ++x) CK[x] = K[x][0] ^ K[x][1] ^ K[x][2] ^ K[x][3] ^ K[x][4];
    for (int x = 0; x < 5; ++x) DK[x] = CK[(x + 4) % 5] ^ std::rotl(CK[(x + 1) % 5], 1);
    for (int x = 0; x < 5; ++x)
        for (int y = 0; y < 5; ++y)
            gbK[y][(2 * x + 3 * y) % 5] = rol64(K[x][y] ^ DK[x], RHO[x][y]);
    for (int x = 0; x < 5; ++x) {
        int x1 = (x + 1) % 5, x2 = (x + 2) % 5;
        for (int y = 0; y < 5; ++y) {
            U64 v = gbK[x1][y] | gbK[x2][y]; V1[x][y] = v; K1[x][y] = gbK[x][y] & ~v;
        }
    }
    for (int x = 0; x < 5; ++x) {
        CK1[x] = K1[x][0]^K1[x][1]^K1[x][2]^K1[x][3]^K1[x][4];
        CV1[x] = V1[x][0]|V1[x][1]|V1[x][2]|V1[x][3]|V1[x][4];
    }
    for (int x = 0; x < 5; ++x) {
        int xm = (x + 4) % 5, xp = (x + 1) % 5;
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

struct Rec { int kind, x1, a, z1, x2, b, z2, x3, c; };

int main() {
    double t0 = omp_get_wtime();
    std::vector<int> m2, m4;
    for (int m = 1; m < 32; ++m) {
        if (std::popcount((unsigned)m) == 2) m2.push_back(m);
        if (std::popcount((unsigned)m) == 4) m4.push_back(m);
    }
    std::vector<Rec> surv;

    // 1. 6-bit (2+2)+2 across 2 distinct columns (x1 has 2 slices at z=0 and z1 in 1..63; x2!=x1 has 1 slice at z2 in 0..63):
    //    Canonical representative: z2 = 0 (unique slice in x2 -> EVERY orbit has exact size 64, ZERO duplicates!!):
    //    Wait: even cleaner! Fix unique slice in x2 to z = 0, then x1 (!= x2) has 2 distinct slices 0 <= z1 < z2 < 64!
    //    Total orbits = 5 * 4 * 10 * 10 * 10 * C(64,2) = 20,000 * 2,016 = 40,320,000 orbits = 2,580,480,000 states!!
    uint64_t tot_2c = 0, kill_2c = 0;
    #pragma omp parallel for schedule(dynamic) reduction(+:tot_2c,kill_2c)
    for (int x2 = 0; x2 < 5; ++x2) {
        for (int x1 = 0; x1 < 5; ++x1) {
            if (x1 == x2) continue;
            for (int c : m2) for (int a : m2) for (int b : m2) {
                for (int z1 = 0; z1 < 64; ++z1) {
                    for (int z2 = z1 + 1; z2 < 64; ++z2) {
                        U64 K[5][5] = {};
                        for (int y = 0; y < 5; ++y) {
                            if ((c >> y) & 1) K[x2][y] ^= 1ULL;
                            if ((a >> y) & 1) K[x1][y] ^= (1ULL << z1);
                            if ((b >> y) & 1) K[x1][y] ^= (1ULL << z2);
                        }
                        tot_2c += 1;
                        if (kv_kills_2r(K)) kill_2c += 1;
                        else {
                            #pragma omp critical
                            surv.push_back({1, x1, a, z1, x1, b, z2, x2, c});
                        }
                    }
                }
            }
        }
    }

    // 2. 6-bit (2+2+2) all in 1 column x (3 distinct slices 0 < z1 < z2 < 64; covers all 1-col 3-slice states):
    uint64_t tot_1c = 0, kill_1c = 0;
    #pragma omp parallel for schedule(dynamic) reduction(+:tot_1c,kill_1c)
    for (int x = 0; x < 5; ++x) {
        for (int a : m2) for (int b : m2) for (int c : m2) {
            for (int z1 = 1; z1 < 64; ++z1) {
                for (int z2 = z1 + 1; z2 < 64; ++z2) {
                    U64 K[5][5] = {};
                    for (int y = 0; y < 5; ++y) {
                        if ((a >> y) & 1) K[x][y] ^= 1ULL;
                        if ((b >> y) & 1) K[x][y] ^= (1ULL << z1);
                        if ((c >> y) & 1) K[x][y] ^= (1ULL << z2);
                    }
                    tot_1c += 1;
                    if (kv_kills_2r(K)) kill_1c += 1;
                    else {
                        #pragma omp critical
                        surv.push_back({2, x, a, 0, x, b, z1, z2, c});
                    }
                }
            }
        }
    }

    // 3. 8-bit (4+4) 2-column ker(theta_4) ΔA_4 (x1 at z=0, x2 at dz; if x1==x2 then dz in 1..32, if x1<x2 dz in 0..63):
    uint64_t tot_44 = 0, kill_44 = 0;
    #pragma omp parallel for schedule(dynamic) reduction(+:tot_44,kill_44)
    for (int x1 = 0; x1 < 5; ++x1) {
        for (int x2 = x1; x2 < 5; ++x2) {
            for (int a : m4) for (int b : m4) {
                int dlo = (x1 == x2) ? 1 : 0;
                int dhi = (x1 == x2) ? 33 : 64;
                for (int dz = dlo; dz < dhi; ++dz) {
                    U64 K[5][5] = {};
                    for (int y = 0; y < 5; ++y) {
                        if ((a >> y) & 1) K[x1][y] ^= 1ULL;
                        if ((b >> y) & 1) K[x2][y] ^= (1ULL << dz);
                    }
                    tot_44 += 1;
                    if (kv_kills_2r(K)) kill_44 += 1;
                    else {
                        #pragma omp critical
                        surv.push_back({3, x1, a, 0, x2, b, dz, 0, 0});
                    }
                }
            }
        }
    }

    double dt = omp_get_wtime() - t0;
    printf("=== WAVE 149B COMPLETE 6-BIT & 8-BIT (4+4) ker(theta_4) ΔA_4 SWEEP (%.3fs on 64 cores!) ===\n", dt);
    printf("  [6-bit (2+2)+2 2-col (2.58B states)]: killed = %llu / %llu (%.6f%%), surv = %llu\n",
           (unsigned long long)kill_2c, (unsigned long long)tot_2c, 100.0 * kill_2c / tot_2c, (unsigned long long)(tot_2c - kill_2c));
    printf("  [6-bit (2+2+2) 1-col (208M states) ]: killed = %llu / %llu (%.6f%%), surv = %llu\n",
           (unsigned long long)kill_1c, (unsigned long long)tot_1c, 100.0 * kill_1c / tot_1c, (unsigned long long)(tot_1c - kill_1c));
    printf("  [8-bit (4+4) ker(theta_4)          ]: killed = %llu / %llu (%.6f%%), surv = %llu\n",
           (unsigned long long)kill_44, (unsigned long long)tot_44, 100.0 * kill_44 / tot_44, (unsigned long long)(tot_44 - kill_44));
    printf("  TOTAL SURVIVORS ACROSS ALL 3 FAMILIES: %zu\n", surv.size());
    for (size_t i = 0; i < std::min<size_t>(30, surv.size()); ++i) {
        auto &r = surv[i];
        printf("    SURV #%2zu kind=%d (%d,%d,%d) (%d,%d,%d) (%d,%d)\n", i, r.kind, r.x1,r.a,r.z1, r.x2,r.b,r.z2, r.x3,r.c);
    }
    return 0;
}
