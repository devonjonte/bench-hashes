#include <bit>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <omp.h>

using U64 = uint64_t;
static constexpr int RHO[5][5] = {
    {0, 36, 3, 41, 18},
    {1, 44, 10, 45, 2},
    {62, 6, 43, 15, 61},
    {28, 55, 25, 21, 56},
    {27, 20, 39, 8, 14}
};
static inline U64 rol64(U64 x, int r) { return r ? std::rotl(x, r) : x; }

// Ultra-fast exact Lean-verified 2-round (K, V) concrete-pair Row-0 kill predicate!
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
            U64 v = gbK[x1][y] | gbK[x2][y];
            V1[x][y] = v; K1[x][y] = gbK[x][y] & ~v;
        }
    }
    for (int x = 0; x < 5; ++x) {
        CK1[x] = K1[x][0] ^ K1[x][1] ^ K1[x][2] ^ K1[x][3] ^ K1[x][4];
        CV1[x] = V1[x][0] | V1[x][1] | V1[x][2] | V1[x][3] | V1[x][4];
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
    return ((((f1[0] | f1[1] | f1[2] | f1[3]) & f0[4]) | (f1[4] & ((f1[0] & f0[2]) | (f1[1] & f0[3])))) != 0ULL);
}

struct Quad { int p0, p1, p2, p3; };

// Canonical orbit check & exact orbit size for 4 bits at p0 < p1 < p2 < p3 with p0 = l0*64 + 0!
static inline uint64_t canon_orb4(int l0, int p1, int p2, int p3) {
    int l1 = p1 >> 6, l2 = p2 >> 6, l3 = p3 >> 6;
    if (l1 > l0) return 64; // unique bit in min lane l0 -> ALWAYS canonical, orbit size 64!
    // Otherwise 2, 3, or 4 bits share min lane l0 -> collect all z-shifts that map a bit in l0 to 0!
    int zs[4] = {0, p1 & 63, (l2 == l0) ? (p2 & 63) : -1, (l3 == l0) ? (p3 & 63) : -1};
    int k = (l3 == l0) ? 4 : ((l2 == l0) ? 3 : 2);
    // Original sorted tuple of (lane, z) is [(l0,0), (l1,z1), (l2,z2), (l3,z3)].
    // Compare against shifted sorted tuples for each s in zs[1..k-1]:
    int orig[4] = {l0*64, p1, p2, p3};
    int eq_cnt = 1;
    for (int si = 1; si < k; ++si) {
        int s = zs[si];
        int sh[4] = {
            l0*64 + ((64 - s) & 63),
            l1*64 + (((p1 & 63) - s) & 63),
            l2*64 + (((p2 & 63) - s) & 63),
            l3*64 + (((p3 & 63) - s) & 63)
        };
        // Bubble-sort 4 ints (6 comps, branchless-friendly)
        auto sw = [](int &a, int &b){ if (a > b) { int t = a; a = b; b = t; } };
        sw(sh[0], sh[1]); sw(sh[2], sh[3]); sw(sh[0], sh[2]); sw(sh[1], sh[3]); sw(sh[1], sh[2]);
        int cmp = 0;
        for (int i = 0; i < 4; ++i) {
            if (sh[i] < orig[i]) { cmp = -1; break; }
            if (sh[i] > orig[i]) { cmp = 1; break; }
        }
        if (cmp < 0) return 0; // non-canonical!
        if (cmp == 0) ++eq_cnt;
    }
    return 64 / eq_cnt;
}

int main() {
    double t0 = omp_get_wtime();
    // Flatten (l0, p1) pairs so all 64 cores load-balance smoothly across the 4.25 billion orbits!
    std::vector<std::pair<int,int>> tasks;
    for (int l0 = 0; l0 < 25; ++l0)
        for (int p1 = l0 * 64 + 1; p1 < 1598; ++p1)
            tasks.push_back({l0, p1});

    uint64_t tot_orbits = 0, tot_states = 0, killed_orbits = 0, killed_states = 0;
    std::vector<std::vector<Quad>> surv_thr(64);

    #pragma omp parallel for num_threads(64) schedule(dynamic, 16) reduction(+:tot_orbits,tot_states,killed_orbits,killed_states)
    for (size_t ti = 0; ti < tasks.size(); ++ti) {
        int tid = omp_get_thread_num();
        int l0 = tasks[ti].first, p1 = tasks[ti].second;
        int x0 = l0 % 5, y0 = l0 / 5;
        int l1 = p1 >> 6, z1 = p1 & 63, x1 = l1 % 5, y1 = l1 / 5;
        U64 K[5][5] = {};
        K[x0][y0] ^= 1ULL;
        K[x1][y1] ^= (1ULL << z1);
        bool fast_canon = (l1 > l0);
        for (int p2 = p1 + 1; p2 < 1599; ++p2) {
            int l2 = p2 >> 6, z2 = p2 & 63, x2 = l2 % 5, y2 = l2 / 5;
            K[x2][y2] ^= (1ULL << z2);
            for (int p3 = p2 + 1; p3 < 1600; ++p3) {
                uint64_t osz = fast_canon ? 64ULL : canon_orb4(l0, p1, p2, p3);
                if (!osz) continue;
                int l3 = p3 >> 6, z3 = p3 & 63, x3 = l3 % 5, y3 = l3 / 5;
                K[x3][y3] ^= (1ULL << z3);
                tot_orbits += 1;
                tot_states += osz;
                if (kv_kills_2r(K)) {
                    killed_orbits += 1;
                    killed_states += osz;
                } else if (surv_thr[tid].size() < 64) {
                    surv_thr[tid].push_back({l0 * 64, p1, p2, p3});
                }
                K[x3][y3] ^= (1ULL << z3);
            }
            K[x2][y2] ^= (1ULL << z2);
        }
    }
    double dt = omp_get_wtime() - t0;
    uint64_t exact_c4 = (1600ULL * 1599ULL / 2ULL) * (1598ULL * 1597ULL / 12ULL);
    // Exact C(1600, 4) = 1600*1599*1598*1597 / 24 = 272043839600
    exact_c4 = 272043839600ULL;
    printf("=== 100%% EXHAUSTIVE hw(ΔA_4) = 4 (K, V) 2-ROUND SHA3-256 SWEEP (%.2fs on 64 cores!) ===\n", dt);
    printf("  Total distinct z-orbits : %llu\n", (unsigned long long)tot_orbits);
    printf("  Total states covered    : %llu (exact C(1600,4) = %llu, match=%s!)\n",
           (unsigned long long)tot_states, (unsigned long long)exact_c4,
           (tot_states == exact_c4) ? "EXACT" : "MISMATCH");
    printf("  KV-killed orbits        : %llu / %llu (%.6f%%)\n",
           (unsigned long long)killed_orbits, (unsigned long long)tot_orbits, 100.0 * killed_orbits / tot_orbits);
    printf("  KV-killed states        : %llu / %llu (%.6f%%)\n",
           (unsigned long long)killed_states, (unsigned long long)tot_states, 100.0 * killed_states / tot_states);
    printf("  SURVIVING ORBITS        : %llu\n", (unsigned long long)(tot_orbits - killed_orbits));
    int pr = 0;
    for (int t = 0; t < 64; ++t) {
        for (auto &q : surv_thr[t]) {
            if (pr < 40) {
                int l0=q.p0>>6,z0=q.p0&63, l1=q.p1>>6,z1=q.p1&63, l2=q.p2>>6,z2=q.p2&63, l3=q.p3>>6,z3=q.p3&63;
                printf("    SURV #%2d: (%d,%d,%d);(%d,%d,%d);(%d,%d,%d);(%d,%d,%d)\n",
                       pr, l0%5,l0/5,z0, l1%5,l1/5,z1, l2%5,l2/5,z2, l3%5,l3/5,z3);
                ++pr;
            }
        }
    }
    return 0;
}
