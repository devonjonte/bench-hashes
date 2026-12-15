#include <bit>
#include <cstdint>
#include <cstdio>
#include <omp.h>
using U64 = uint64_t;
static constexpr int RHO[5][5] = {
    {0, 36, 3, 41, 18}, {1, 44, 10, 45, 2}, {62, 6, 43, 15, 61},
    {28, 55, 25, 21, 56}, {27, 20, 39, 8, 14}
};
static inline U64 rotl64(U64 x, int r) { return r ? std::rotl(x, r) : x; }
static inline U64 sm64(U64 &s) {
    s += 0x9e3779b97f4a7c15ULL; U64 z = s;
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static inline bool kv_kills_2r(const U64 A4[5][5]) {
    U64 C4[5], D4[5], BK5[5][5], AK5[5][5], AV5[5][5];
    for (int x = 0; x < 5; ++x) C4[x] = A4[x][0]^A4[x][1]^A4[x][2]^A4[x][3]^A4[x][4];
    for (int x = 0; x < 5; ++x) D4[x] = C4[(x+4)%5] ^ rotl64(C4[(x+1)%5], 1);
    for (int x = 0; x < 5; ++x)
        for (int y = 0; y < 5; ++y)
            BK5[y][(2*x+3*y)%5] = rotl64(A4[x][y] ^ D4[x], RHO[x][y]);
    for (int x = 0; x < 5; ++x)
        for (int y = 0; y < 5; ++y) {
            U64 v = BK5[(x+1)%5][y] | BK5[(x+2)%5][y];
            AV5[x][y] = v; AK5[x][y] = BK5[x][y] & ~v;
        }
    U64 CK[5], CV[5], DK[5], DV[5], rk[5], rv[5];
    for (int x = 0; x < 5; ++x) {
        CK[x] = AK5[x][0]^AK5[x][1]^AK5[x][2]^AK5[x][3]^AK5[x][4];
        CV[x] = AV5[x][0]|AV5[x][1]|AV5[x][2]|AV5[x][3]|AV5[x][4];
    }
    for (int x = 0; x < 5; ++x) {
        DK[x] = CK[(x+4)%5] ^ rotl64(CK[(x+1)%5], 1);
        DV[x] = CV[(x+4)%5] | rotl64(CV[(x+1)%5], 1);
    }
    for (int x = 0; x < 5; ++x) {
        rk[x] = rotl64(AK5[x][x] ^ DK[x], RHO[x][x]);
        rv[x] = rotl64(AV5[x][x] | DV[x], RHO[x][x]);
    }
    U64 k0=rk[0]&~rv[0], k1=rk[1]&~rv[1], k2=rk[2]&~rv[2], k3=rk[3]&~rv[3], k4=rk[4]&~rv[4];
    U64 v0=rv[0], v1=rv[1], v2=rv[2], v3=rv[3], v4=rv[4];
    U64 dead0 = (k0 | k1 | k2 | k3) & ~(k4 | v4);
    U64 dead1 = k1 & ~(k2 | v2) & ~(k3 | v3);
    U64 dead2 = k0 & ~(k1 | v1) & ~(k2 | v2);
    U64 dead3 = k3 & ~(v2 | k2) & (k1 & ~v1);
    U64 dead4 = k2 & ~(k3 | v3) & ~(k4 | v4);
    return (dead0 | dead1 | dead2 | dead3 | dead4) != 0ULL;
}

int main() {
    int found = 0;
    #pragma omp parallel num_threads(64)
    {
        U64 rng = 0x155b30000001ULL ^ ((U64)(omp_get_thread_num() + 1) * 0xd1b54a32d192ed03ULL);
        sm64(rng); sm64(rng);
        for (uint64_t i = 0; i < 20000000ULL && found < 200; ++i) {
            U64 A[5][5] = {};
            int pts[5][3]; int placed = 0;
            while (placed < 5) {
                int p = sm64(rng) % 1600;
                int x = p / 320, y = (p / 64) % 5, z = p % 64;
                U64 bit = 1ULL << z;
                if (!(A[x][y] & bit)) { A[x][y] |= bit; pts[placed][0]=x; pts[placed][1]=y; pts[placed][2]=z; placed++; }
            }
            if (!kv_kills_2r(A)) {
                #pragma omp critical
                {
                    if (found < 200) {
                        found++;
                        printf("SURV %d:", found);
                        for (int k = 0; k < 5; ++k) printf(" %d,%d,%d", pts[k][0], pts[k][1], pts[k][2]);
                        printf("\n");
                    }
                }
            }
        }
    }
    return 0;
}
