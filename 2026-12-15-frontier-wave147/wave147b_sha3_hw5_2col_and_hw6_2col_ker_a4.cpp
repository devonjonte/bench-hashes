#include <bit>
#include <cstdint>
#include <cstdio>
#include <string>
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

int main() {
    double t0 = omp_get_wtime();
    // 1. ALL 6-bit 2-column ker(theta_4) ΔA_4 orbits: (4-bit col1 at z=0) + (2-bit col2 at dz in 0..63)
    //    5*5 (4-bit col1) * 4*10 (2-bit col2, x2!=x1) * 64 + 5*5*10*63 (same col x2==x1, dz!=0) = 64,000 + 15,750 = 79,750 orbits!
    uint64_t tot6 = 0, kill6 = 0;
    std::vector<std::string> surv6;
    std::vector<int> m2, m4;
    for (int m = 1; m < 32; ++m) {
        if (std::popcount((unsigned)m) == 2) m2.push_back(m);
        if (std::popcount((unsigned)m) == 4) m4.push_back(m);
    }
    // 2-col (4+2) ker(theta_4):
    #pragma omp parallel for schedule(dynamic) reduction(+:tot6,kill6)
    for (int x1 = 0; x1 < 5; ++x1) {
        for (int a : m4) for (int x2 = 0; x2 < 5; ++x2) for (int b : m2) {
            int d0 = (x1 == x2) ? 1 : 0;
            for (int dz = d0; dz < 64; ++dz) {
                U64 K[5][5] = {};
                for (int y = 0; y < 5; ++y) {
                    if ((a >> y) & 1) K[x1][y] ^= 1ULL;
                    if ((b >> y) & 1) K[x2][y] ^= (1ULL << dz);
                }
                tot6 += 1;
                if (kv_kills_2r(K)) kill6 += 1;
            }
        }
    }
    // 2. ALL 6-bit 3-column (2+2+2) ker(theta_4) ΔA_4 orbits:
    //    (x1,m1,z=0) + (x2,m2,dz1) + (x3,m3,dz2), x1<=x2<=x3 -> ~320M orbits! Test x1<x2<x3 (10 * 1000 * 4096 = 40.96M orbits, ~0.2s!!)!
    uint64_t tot3c = 0, kill3c = 0;
    struct S6 { int x1,a,x2,b,z1,x3,c,z2; };
    std::vector<S6> surv3c;
    #pragma omp parallel for schedule(dynamic) reduction(+:tot3c,kill3c)
    for (int x1 = 0; x1 < 5; ++x1) {
        for (int x2 = x1 + 1; x2 < 5; ++x2) {
            for (int x3 = x2 + 1; x3 < 5; ++x3) {
                for (int a : m2) for (int b : m2) for (int c : m2) {
                    for (int z1 = 0; z1 < 64; ++z1) for (int z2 = 0; z2 < 64; ++z2) {
                        U64 K[5][5] = {};
                        for (int y = 0; y < 5; ++y) {
                            if ((a >> y) & 1) K[x1][y] ^= 1ULL;
                            if ((b >> y) & 1) K[x2][y] ^= (1ULL << z1);
                            if ((c >> y) & 1) K[x3][y] ^= (1ULL << z2);
                        }
                        tot3c += 1;
                        if (kv_kills_2r(K)) kill3c += 1;
                        else {
                            #pragma omp critical
                            if (surv3c.size() < 200) surv3c.push_back({x1,a,x2,b,z1,x3,c,z2});
                        }
                    }
                }
            }
        }
    }
    double dt = omp_get_wtime() - t0;
    printf("=== WAVE 147B 6-BIT ker(theta_4) ΔA_4 (K, V) SWEEP (%.3fs on 64 cores!) ===\n", dt);
    printf("  [6-bit (4+2) ker(theta_4) ΔA_4]: killed = %llu / %llu (surv = %llu)\n",
           (unsigned long long)kill6, (unsigned long long)tot6, (unsigned long long)(tot6 - kill6));
    printf("  [6-bit (2+2+2) 3-col ker(theta_4) ΔA_4 (2.62 BILLION states!)]: killed = %llu / %llu (%.6f%%), surv = %llu\n",
           (unsigned long long)kill3c, (unsigned long long)tot3c, 100.0 * kill3c / tot3c, (unsigned long long)(tot3c - kill3c));
    for (size_t i = 0; i < std::min<size_t>(20, surv3c.size()); ++i) {
        auto &s = surv3c[i];
        printf("    SURV3C #%2zu: x=(%d,%d,%d) m=(%d,%d,%d) z=(0,%d,%d)\n", i, s.x1,s.x2,s.x3,s.a,s.b,s.c,s.z1,s.z2);
    }
    return 0;
}
