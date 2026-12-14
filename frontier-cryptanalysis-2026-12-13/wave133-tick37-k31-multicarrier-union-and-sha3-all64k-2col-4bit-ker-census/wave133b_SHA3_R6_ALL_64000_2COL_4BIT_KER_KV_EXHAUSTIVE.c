// Exhaustive 64-core (K, V) concrete-pair impossibility census across ALL 64,000 2-column 4-bit ker(theta) ΔA_3 states
// for 3-round SHA3-256 (R3 -> R4 -> R5 -> ΔA6[0..3]==0, all 2^1600 concrete states, any RC)!
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <omp.h>

static const int RHO[5][5] = {
    {0,36,3,41,18}, {1,44,10,45,2}, {62,6,43,15,61}, {28,55,25,21,56}, {27,20,39,8,14}
};
static const uint32_t ROW0_VALID = 0xf5310001u; // exact 10 valid chi_5 Row-0 patterns

static inline uint64_t rol64(uint64_t x, int r) { return r ? ((x << r) | (x >> (64 - r))) : x; }

static void lin_kv(const uint64_t K[5][5], const uint64_t V[5][5], uint64_t BK[5][5], uint64_t BV[5][5]) {
    uint64_t cK[5], cV[5], dK[5], dV[5];
    for (int x = 0; x < 5; ++x) {
        cK[x] = K[x][0]^K[x][1]^K[x][2]^K[x][3]^K[x][4];
        cV[x] = V[x][0]|V[x][1]|V[x][2]|V[x][3]|V[x][4];
    }
    for (int x = 0; x < 5; ++x) {
        dK[x] = cK[(x+4)%5] ^ rol64(cK[(x+1)%5], 1);
        dV[x] = cV[(x+4)%5] | rol64(cV[(x+1)%5], 1);
    }
    for (int x = 0; x < 5; ++x)
        for (int y = 0; y < 5; ++y) {
            int bx = y, by = (2*x + 3*y) % 5;
            BK[bx][by] = rol64(K[x][y] ^ dK[x], RHO[x][y]);
            BV[bx][by] = rol64(V[x][y] | dV[x], RHO[x][y]);
        }
}

static void step_kv(const uint64_t K[5][5], const uint64_t V[5][5], uint64_t K2[5][5], uint64_t V2[5][5]) {
    uint64_t BK[5][5], BV[5][5];
    lin_kv(K, V, BK, BV);
    for (int x = 0; x < 5; ++x) {
        int x1 = (x+1)%5, x2 = (x+2)%5;
        for (int y = 0; y < 5; ++y) {
            uint64_t vn = BV[x][y] | BK[x1][y] | BV[x1][y] | BK[x2][y] | BV[x2][y];
            V2[x][y] = vn;
            K2[x][y] = BK[x][y] & ~vn;
        }
    }
}

static int kv_kills_3r(const uint64_t D[5][5]) {
    uint64_t Z[5][5] = {{0}}, K4[5][5], V4[5][5], K5[5][5], V5[5][5], BK5[5][5], BV5[5][5];
    step_kv(D, Z, K4, V4);
    step_kv(K4, V4, K5, V5);
    lin_kv(K5, V5, BK5, BV5);
    int kills = 0;
    for (int z = 0; z < 64; ++z) {
        uint32_t k0 = 0, v0 = 0;
        for (int x = 0; x < 5; ++x) {
            k0 |= (uint32_t)(((BK5[x][0] >> z) & 1ULL) << x);
            v0 |= (uint32_t)(((BV5[x][0] >> z) & 1ULL) << x);
        }
        int ok = 0;
        for (uint32_t d = 0; d < 32; ++d) {
            if ((((d ^ k0) & ~v0) == 0u) && ((ROW0_VALID >> d) & 1u)) { ok = 1; break; }
        }
        if (!ok) ++kills;
    }
    return kills;
}

int main(void) {
    // 10 pairs of columns (x1<x2) * 10 row-pairs in x1 * 10 row-pairs in x2 * 64 relative shifts dz = 64,000 states!
    int col_p[10][2], row_p[10][2], idx = 0;
    for (int a = 0; a < 5; ++a) for (int b = a+1; b < 5; ++b) { col_p[idx][0]=a; col_p[idx][1]=b; row_p[idx][0]=a; row_p[idx][1]=b; ++idx; }

    long long total = 0, killed = 0, surv = 0;
    int surv_samples[20][7], n_samp = 0;

    #pragma omp parallel for reduction(+:total,killed,surv) schedule(static)
    for (int ci = 0; ci < 10; ++ci) {
        int x1 = col_p[ci][0], x2 = col_p[ci][1];
        for (int r1 = 0; r1 < 10; ++r1) {
            int y1a = row_p[r1][0], y1b = row_p[r1][1];
            for (int r2 = 0; r2 < 10; ++r2) {
                int y2a = row_p[r2][0], y2b = row_p[r2][1];
                for (int dz = 0; dz < 64; ++dz) {
                    uint64_t D[5][5] = {{0}};
                    D[x1][y1a] ^= 1ULL; D[x1][y1b] ^= 1ULL;
                    D[x2][y2a] ^= (1ULL << dz); D[x2][y2b] ^= (1ULL << dz);
                    int k = kv_kills_3r(D);
                    ++total;
                    if (k > 0) ++killed;
                    else {
                        ++surv;
                        #pragma omp critical
                        {
                            if (n_samp < 20) {
                                surv_samples[n_samp][0]=x1; surv_samples[n_samp][1]=y1a; surv_samples[n_samp][2]=y1b;
                                surv_samples[n_samp][3]=x2; surv_samples[n_samp][4]=y2a; surv_samples[n_samp][5]=y2b;
                                surv_samples[n_samp][6]=dz; ++n_samp;
                            }
                        }
                    }
                }
            }
        }
    }
    printf("=== WAVE 133B: EXHAUSTIVE (K,V) CONCRETE-PAIR CENSUS OF ALL 64,000 2-COL 4-BIT ker(theta) ΔA_3 STATES ===\n");
    printf("  Total canonical 2-col 4-bit ker(theta) orbits (×64 z-rot = 4,096,000 states!): %lld\n", total);
    printf("  CONCRETE-PAIR (K,V) IMPOSSIBLE (ALL 2^1600 STATES, ANY RC!): %lld / %lld (%.2f%%)!!\n", killed, total, 100.0*killed/total);
    printf("  Surviving (K,V) filter: %lld / %lld (%.2f%%)\n", surv, total, 100.0*surv/total);
    for (int i = 0; i < n_samp && i < 10; ++i)
        printf("    surv[%d]: col %d(%d,%d)@0 + col %d(%d,%d)@%d\n", i,
               surv_samples[i][0],surv_samples[i][1],surv_samples[i][2],
               surv_samples[i][3],surv_samples[i][4],surv_samples[i][5],surv_samples[i][6]);
    return 0;
}
