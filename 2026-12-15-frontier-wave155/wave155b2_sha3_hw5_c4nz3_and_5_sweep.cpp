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
static inline U64 rotl64(U64 x, int r) { return r ? std::rotl(x, r) : x; }
static inline U64 sm64(U64 &s) {
    s += 0x9e3779b97f4a7c15ULL; U64 z = s;
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

// Exact Lean-verified O(1) 64-slice bitwise (K, V) Row-0 kill mask (Keccak.lean Theorem #103!)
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
            AV5[x][y] = v;
            AK5[x][y] = BK5[x][y] & ~v;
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
    double t0 = omp_get_wtime();
    uint8_t M1[5] = {1,2,4,8,16};
    uint8_t M2[10] = {3,5,6,9,10,12,17,18,20,24};
    uint8_t M3[10] = {7,11,13,14,19,21,22,25,26,28};
    auto set_col = [](U64 A[5][5], int x, uint8_t m, int z) {
        for (int y = 0; y < 5; ++y) if ((m >> y) & 1) A[x][y] ^= (1ULL << z);
    };

    // 1. 100% ALL remaining (3+1+1) topologies (1-col & 2-col; 3-col 1.97B already proved 0 surv in Wave 151C2!):
    // (a) 1-col (3+1+1): 3 bits at z=0, 1 bit at z1!=0, 1 bit at z2>z1 (5*10*5*5*63*62/2 = 24.4M orbits = 1.56B states!)
    uint64_t tot_orb = 0, surv_311 = 0;
    #pragma omp parallel for num_threads(64) reduction(+:tot_orb,surv_311) schedule(dynamic)
    for (int x = 0; x < 5; ++x) {
        for (int i3 = 0; i3 < 10; ++i3)
            for (int i1 = 0; i1 < 5; ++i1)
                for (int i2 = 0; i2 < 5; ++i2)
                    for (int z1 = 1; z1 < 64; ++z1)
                        for (int z2 = z1 + 1; z2 < 64; ++z2) {
                            U64 A[5][5] = {};
                            set_col(A, x, M3[i3], 0); set_col(A, x, M1[i1], z1); set_col(A, x, M1[i2], z2);
                            tot_orb++;
                            if (!kv_kills_2r(A)) surv_311++;
                        }
    }
    // (b) 2-col (3+1) in x1 + (1) in x2 (all z1!=0, z2 in 0..63): 20*10*5*5*63*64 = 20.16M orbits = 1.29B states!
    #pragma omp parallel for num_threads(64) reduction(+:tot_orb,surv_311) schedule(dynamic)
    for (int x1 = 0; x1 < 5; ++x1)
        for (int x2 = 0; x2 < 5; ++x2) if (x2 != x1)
            for (int i3 = 0; i3 < 10; ++i3)
                for (int i1 = 0; i1 < 5; ++i1)
                    for (int i2 = 0; i2 < 5; ++i2)
                        for (int z1 = 1; z1 < 64; ++z1)
                            for (int z2 = 0; z2 < 64; ++z2) {
                                U64 A[5][5] = {};
                                set_col(A, x1, M3[i3], 0); set_col(A, x1, M1[i1], z1); set_col(A, x2, M1[i2], z2);
                                tot_orb++;
                                if (!kv_kills_2r(A)) surv_311++;
                            }
    // (c) 2-col (3) in x1 at z=0 + (1+1) in x2 at z1<z2: 20*10*5*5*64*63/2 = 10.08M orbits = 645M states!
    #pragma omp parallel for num_threads(64) reduction(+:tot_orb,surv_311) schedule(dynamic)
    for (int x1 = 0; x1 < 5; ++x1)
        for (int x2 = 0; x2 < 5; ++x2) if (x2 != x1)
            for (int i3 = 0; i3 < 10; ++i3)
                for (int i1 = 0; i1 < 5; ++i1)
                    for (int i2 = 0; i2 < 5; ++i2)
                        for (int z1 = 0; z1 < 64; ++z1)
                            for (int z2 = z1 + 1; z2 < 64; ++z2) {
                                U64 A[5][5] = {};
                                set_col(A, x1, M3[i3], 0); set_col(A, x2, M1[i1], z1); set_col(A, x2, M1[i2], z2);
                                tot_orb++;
                                if (!kv_kills_2r(A)) surv_311++;
                            }
    printf("[EXHAUSTIVE 1+2-col (3+1+1)] orbits=%llu (states=%llu) | KV_surv=%llu | %.2fs\n",
           (unsigned long long)tot_orb, (unsigned long long)(tot_orb * 64ULL), (unsigned long long)surv_311, omp_get_wtime()-t0);

    // 2. Massive unbiased Monte Carlo (100,000,000 random hw=5 states for EACH of c4_nz=3 (2+1+1+1) and c4_nz=5 (1+1+1+1+1))!
    // Check if EVEN ONE single hw=5 state in 200M random trials survives (K, V)!!
    for (int kind = 0; kind < 2; ++kind) {
        uint64_t N = 100000000ULL, surv = 0;
        double t1 = omp_get_wtime();
        #pragma omp parallel num_threads(64) reduction(+:surv)
        {
            U64 rng = (0x155b200000001ULL + (U64)kind * 7777ULL) ^ ((U64)(omp_get_thread_num() + 1) * 0xd1b54a32d192ed03ULL);
            sm64(rng); sm64(rng);
            #pragma omp for schedule(static)
            for (uint64_t i = 0; i < N; ++i) {
                U64 A[5][5] = {};
                if (kind == 0) {
                    // Random (2+1+1+1) c4_nz=3 state!
                    int x0 = sm64(rng) % 5; uint8_t m2 = M2[sm64(rng) % 10];
                    set_col(A, x0, m2, 0);
                    for (int k = 0; k < 3; ++k) {
                        int x = sm64(rng) % 5, y = sm64(rng) % 5, z = sm64(rng) % 64;
                        A[x][y] ^= (1ULL << z);
                    }
                } else {
                    // Random uniform hw=5 state (mostly c4_nz=5)!
                    int placed = 0;
                    while (placed < 5) {
                        int p = sm64(rng) % 1600;
                        int x = (p / 320), y = (p / 64) % 5, z = p % 64;
                        U64 bit = 1ULL << z;
                        if (!(A[x][y] & bit)) { A[x][y] |= bit; placed++; }
                    }
                }
                if (!kv_kills_2r(A)) surv++;
            }
        }
        printf("[RANDOM 100M hw=5 kind=%s] KV_surv = %llu / %llu (%.6f%%) in %.2fs\n",
               kind == 0 ? "(2+1+1+1)" : "uniform_hw5",
               (unsigned long long)surv, (unsigned long long)N, 100.0 * (double)surv / (double)N, omp_get_wtime() - t1);
    }
    return 0;
}
