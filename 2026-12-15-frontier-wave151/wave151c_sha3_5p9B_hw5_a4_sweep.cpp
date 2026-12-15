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

struct S5 { int kind, x1,a,z1, x2,b,z2, x3,c; };

int main() {
    double t0 = omp_get_wtime();
    std::vector<int> m1, m2, m3, m4;
    for (int m = 1; m < 32; ++m) {
        int pc = std::popcount((unsigned)m);
        if (pc == 1) m1.push_back(m); else if (pc == 2) m2.push_back(m);
        else if (pc == 3) m3.push_back(m); else if (pc == 4) m4.push_back(m);
    }
    std::vector<S5> surv;

    // 1. (4 + 1) and (3 + 2) across <= 2 columns (all z-offsets):
    uint64_t t41 = 0, k41 = 0, t32 = 0, k32 = 0;
    for (int x1 = 0; x1 < 5; ++x1) for (int x2 = 0; x2 < 5; ++x2) {
        int d0 = (x1 == x2) ? 1 : 0;
        for (int a : m4) for (int b : m1) for (int dz = d0; dz < 64; ++dz) {
            U64 K[5][5] = {};
            for (int y = 0; y < 5; ++y) { if ((a>>y)&1) K[x1][y]^=1ULL; if ((b>>y)&1) K[x2][y]^=(1ULL<<dz); }
            t41++; if (kv_kills_2r(K)) k41++; else surv.push_back({1, x1,a,0, x2,b,dz, 0,0});
        }
        for (int a : m3) for (int b : m2) for (int dz = d0; dz < 64; ++dz) {
            U64 K[5][5] = {};
            for (int y = 0; y < 5; ++y) { if ((a>>y)&1) K[x1][y]^=1ULL; if ((b>>y)&1) K[x2][y]^=(1ULL<<dz); }
            t32++; if (kv_kills_2r(K)) k32++; else surv.push_back({2, x1,a,0, x2,b,dz, 0,0});
        }
    }

    // 2. (2 + 2 + 1) across 3 distinct columns (ONLY 1 non-kernel column c4_nz = 1 -> MINIMAL theta_4 expansion!!):
    //    61,440,000 orbits = 3.93 BILLION states!
    uint64_t t221 = 0, k221 = 0;
    #pragma omp parallel for schedule(dynamic) reduction(+:t221,k221)
    for (int x3 = 0; x3 < 5; ++x3) {
        for (int x1 = 0; x1 < 5; ++x1) {
            if (x1 == x3) continue;
            for (int x2 = x1 + 1; x2 < 5; ++x2) {
                if (x2 == x3) continue;
                for (int c : m1) for (int a : m2) for (int b : m2) {
                    for (int z1 = 0; z1 < 64; ++z1) for (int z2 = 0; z2 < 64; ++z2) {
                        U64 K[5][5] = {};
                        for (int y = 0; y < 5; ++y) {
                            if ((c>>y)&1) K[x3][y] ^= 1ULL;
                            if ((a>>y)&1) K[x1][y] ^= (1ULL << z1);
                            if ((b>>y)&1) K[x2][y] ^= (1ULL << z2);
                        }
                        t221++;
                        if (kv_kills_2r(K)) k221++;
                        else {
                            #pragma omp critical
                            if (surv.size() < 500) surv.push_back({3, x1,a,z1, x2,b,z2, x3,c});
                        }
                    }
                }
            }
        }
    }

    // 3. (3 + 1 + 1) across 3 distinct columns (30,720,000 orbits = 1.97 BILLION states!):
    uint64_t t311 = 0, k311 = 0;
    #pragma omp parallel for schedule(dynamic) reduction(+:t311,k311)
    for (int x3 = 0; x3 < 5; ++x3) {
        for (int x1 = 0; x1 < 5; ++x1) {
            if (x1 == x3) continue;
            for (int x2 = x1 + 1; x2 < 5; ++x2) {
                if (x2 == x3) continue;
                for (int c : m3) for (int a : m1) for (int b : m1) {
                    for (int z1 = 0; z1 < 64; ++z1) for (int z2 = 0; z2 < 64; ++z2) {
                        U64 K[5][5] = {};
                        for (int y = 0; y < 5; ++y) {
                            if ((c>>y)&1) K[x3][y] ^= 1ULL;
                            if ((a>>y)&1) K[x1][y] ^= (1ULL << z1);
                            if ((b>>y)&1) K[x2][y] ^= (1ULL << z2);
                        }
                        t311++;
                        if (kv_kills_2r(K)) k311++;
                        else {
                            #pragma omp critical
                            if (surv.size() < 500) surv.push_back({4, x1,a,z1, x2,b,z2, x3,c});
                        }
                    }
                }
            }
        }
    }

    double dt = omp_get_wtime() - t0;
    printf("=== WAVE 151C 5.91-BILLION-STATE hw(ΔA_4)=5 STRUCTURED (K,V) SWEEP (%.3fs on 64c!) ===\n", dt);
    printf("  [(4+1) <=2-col]: killed=%llu/%llu (surv=%llu)\n", (unsigned long long)k41, (unsigned long long)t41, (unsigned long long)(t41-k41));
    printf("  [(3+2) <=2-col]: killed=%llu/%llu (surv=%llu)\n", (unsigned long long)k32, (unsigned long long)t32, (unsigned long long)(t32-k32));
    printf("  [(2+2+1) 3-col c4_nz=1 (3.93B st)]: killed=%llu/%llu (%.6f%%), surv=%llu\n",
           (unsigned long long)k221, (unsigned long long)t221, 100.0*k221/t221, (unsigned long long)(t221-k221));
    printf("  [(3+1+1) 3-col (1.97B st)]: killed=%llu/%llu (%.6f%%), surv=%llu\n",
           (unsigned long long)k311, (unsigned long long)t311, 100.0*k311/t311, (unsigned long long)(t311-k311));
    printf("  TOTAL SURVIVORS CAPTURED: %zu (total actual=%llu)\n", surv.size(),
           (unsigned long long)((t41-k41)+(t32-k32)+(t221-k221)+(t311-k311)));
    for (size_t i = 0; i < std::min<size_t>(40, surv.size()); ++i) {
        auto &r = surv[i];
        printf("    SURV #%2zu kind=%d (%d,%d,%d) (%d,%d,%d) (%d,%d)\n", i, r.kind, r.x1,r.a,r.z1, r.x2,r.b,r.z2, r.x3,r.c);
    }
    return 0;
}
