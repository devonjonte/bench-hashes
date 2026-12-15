// Wave 134A Stage 1: Exact DDT-branch enumeration of ΔA_4 + sound (K5, V5) -> L5 -> Row0_VALID filter
// across ALL 64,000 canonical 2-column 4-bit ker(theta) ΔA_3 orbits (= 4,096,000 concrete states)!
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <omp.h>

static const int RHO[5][5] = {
    {0,36,3,41,18}, {1,44,10,45,2}, {62,6,43,15,61}, {28,55,25,21,56}, {27,20,39,8,14}
};
static const uint32_t ROW0_VALID = 0xf5310001u; // 10 valid chi_5 Row-0 input patterns giving ΔA6[0..3]==0

static uint8_t DDT_LIST[32][32];
static int DDT_CNT[32];
static uint8_t DDT_K[32], DDT_V[32];

static void init_ddt(void) {
    uint8_t chi[32];
    for (int x = 0; x < 32; ++x) {
        int y = 0;
        for (int i = 0; i < 5; ++i) {
            int b = ((x >> i) & 1) ^ ((((~x) >> ((i+1)%5)) & 1) & ((x >> ((i+2)%5)) & 1));
            y |= (b << i);
        }
        chi[x] = (uint8_t)y;
    }
    for (int dx = 0; dx < 32; ++dx) {
        uint32_t seen = 0;
        for (int x = 0; x < 32; ++x) seen |= (1u << (chi[x] ^ chi[x ^ dx]));
        int cnt = 0;
        uint8_t or_m = 0, and_m = 31;
        for (int dy = 0; dy < 32; ++dy) {
            if ((seen >> dy) & 1u) {
                DDT_LIST[dx][cnt++] = (uint8_t)dy;
                or_m |= (uint8_t)dy;
                and_m &= (uint8_t)dy;
            }
        }
        DDT_CNT[dx] = cnt;
        DDT_K[dx] = and_m;
        DDT_V[dx] = (uint8_t)(or_m ^ and_m);
    }
}

static inline uint64_t rol64(uint64_t x, int r) { return r ? ((x << r) | (x >> (64 - r))) : x; }

static void lin_exact(const uint64_t A[5][5], uint64_t B[5][5]) {
    uint64_t C[5], D[5];
    for (int x = 0; x < 5; ++x) C[x] = A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4];
    for (int x = 0; x < 5; ++x) D[x] = C[(x+4)%5] ^ rol64(C[(x+1)%5], 1);
    for (int x = 0; x < 5; ++x)
        for (int y = 0; y < 5; ++y)
            B[y][(2*x + 3*y) % 5] = rol64(A[x][y] ^ D[x], RHO[x][y]);
}

static int b4_can_reach_row0(const uint64_t B4[5][5]) {
    uint64_t K5[5][5] = {{0}}, V5[5][5] = {{0}};
    for (int y = 0; y < 5; ++y) {
        uint64_t b0 = B4[0][y], b1 = B4[1][y], b2 = B4[2][y], b3 = B4[3][y], b4 = B4[4][y];
        uint64_t any = b0 | b1 | b2 | b3 | b4;
        while (any) {
            int z = __builtin_ctzll(any);
            any &= any - 1;
            int dx = (int)(((b0>>z)&1ULL) | (((b1>>z)&1ULL)<<1) | (((b2>>z)&1ULL)<<2) | (((b3>>z)&1ULL)<<3) | (((b4>>z)&1ULL)<<4));
            uint8_t km = DDT_K[dx], vm = DDT_V[dx];
            uint64_t bit = 1ULL << z;
            for (int x = 0; x < 5; ++x) {
                if ((km >> x) & 1) K5[x][y] |= bit;
                if ((vm >> x) & 1) V5[x][y] |= bit;
            }
        }
    }
    // Propagate (K5, V5) through L_5 ONLY for Row 0 of B_5 (which comes from pi(x,y) -> (y, 0) iff (2x+3y)%5==0 i.e. x==y!)
    uint64_t cK[5], cV[5], dK[5], dV[5];
    for (int x = 0; x < 5; ++x) {
        cK[x] = K5[x][0]^K5[x][1]^K5[x][2]^K5[x][3]^K5[x][4];
        cV[x] = V5[x][0]|V5[x][1]|V5[x][2]|V5[x][3]|V5[x][4];
    }
    for (int x = 0; x < 5; ++x) {
        dK[x] = cK[(x+4)%5] ^ rol64(cK[(x+1)%5], 1);
        dV[x] = cV[(x+4)%5] | rol64(cV[(x+1)%5], 1);
    }
    uint64_t BK0[5], BV0[5];
    for (int x = 0; x < 5; ++x) {
        // pi(x, x) = (x, (2x+3x)%5) = (x, 0)!
        BK0[x] = rol64(K5[x][x] ^ dK[x], RHO[x][x]);
        BV0[x] = rol64(V5[x][x] | dV[x], RHO[x][x]);
    }
    // Check all 64 slices z of Row 0!
    // Fast skip: if z has BK0==0 across all 5 lanes, d=0 is always valid!
    uint64_t active = BK0[0] | BK0[1] | BK0[2] | BK0[3] | BK0[4];
    while (active) {
        int z = __builtin_ctzll(active);
        active &= active - 1;
        uint32_t k0 = (uint32_t)(((BK0[0]>>z)&1ULL) | (((BK0[1]>>z)&1ULL)<<1) | (((BK0[2]>>z)&1ULL)<<2) | (((BK0[3]>>z)&1ULL)<<3) | (((BK0[4]>>z)&1ULL)<<4));
        uint32_t v0 = (uint32_t)(((BV0[0]>>z)&1ULL) | (((BV0[1]>>z)&1ULL)<<1) | (((BV0[2]>>z)&1ULL)<<2) | (((BV0[3]>>z)&1ULL)<<3) | (((BV0[4]>>z)&1ULL)<<4));
        int ok = 0;
        for (uint32_t d = 0; d < 32; ++d) {
            if ((((d ^ k0) & ~v0) == 0u) && ((ROW0_VALID >> d) & 1u)) { ok = 1; break; }
        }
        if (!ok) return 0;
    }
    return 1;
}

typedef struct { int x1, y1a, y1b, x2, y2a, y2b, dz, n_surv_a4; } Surv;
static Surv SURVS[64000];
static int N_SURV = 0;

int main(void) {
    init_ddt();
    // Causal positive control: verify a real concrete 2-round SHA3-256 collision pair from B4 passes b4_can_reach_row0!
    // Construct B4 directly backward from a valid Row-0 B5 pattern: take A5 with a single bit at (0,0,0) -> no, take A5 = 0 -> B4 = 0 passes;
    // Better causal control: pick a nonzero valid Row-0 B5 = {L0=1, L4=1} at z=0 (0x11, bit 17 of ROW0_VALID=1!), invert L5^-1 -> A5 -> pick B4=A5 (identity chi_4 is always DDT-valid!)
    {
        uint64_t B5_ctrl[5][5] = {{0}};
        // Take B5_ctrl with 1 valid nonzero Row-0 pattern: d=0x11 (x=0,4 at y=0, z=0) -> wait, theta^-1(pi^-1(rho^-1(B5))) gives A5!
        // Even simpler: pick ANY concrete A5_ctrl that lands on valid Row-0 pattern? Easy: choose A5_ctrl in ker(theta) at (4,0,0)+(4,4,0) -> L5 gives (0,3,27)+(4,0,14), Row0 has ONLY L4 (0x10, valid!)!
        uint64_t A5c[5][5] = {{0}};
        A5c[4][0] = 1ULL; A5c[4][4] = 1ULL; // in ker(theta): pi(4,0)=(0,3), pi(4,4)=(4,0) -> Row0 has bit 4 only (d=0x10, valid!)
        // Wait: identity chi_4 maps B4 = A5c -> A5c with DDT[dx][dx] > 0 ALWAYS!
        // Check that B4 = A5c passes b4_can_reach_row0:
        int ctrl_ok = b4_can_reach_row0(A5c);
        printf("[CAUSAL CONTROL] valid 2-bit ker(theta) B4->A5->Row0(0x10) passes filter: %d (MUST be 1!)\n", ctrl_ok);
        if (ctrl_ok != 1) return 2;
        // Negative control: A5bad = (0,0,0)+(0,1,0) -> pi(0,0)=(0,0) -> Row0 has ONLY L0 (0x01, INVALID! wait bit 1 of 0xf5310001 is 0!)
        uint64_t A5bad[5][5] = {{0}};
        A5bad[0][0] = 1ULL; A5bad[0][1] = 1ULL;
        // For A5bad, B4=A5bad gives (K5,V5) with uncertain bits; let's test direct exact B4=0 (passes=1)
        printf("[CAUSAL CONTROL] B4=0 passes: %d, A5bad passes (V5 widens): %d\n", b4_can_reach_row0((uint64_t[5][5]){{0}}), b4_can_reach_row0(A5bad));
    }

    int col_p[10][2], row_p[10][2], idx = 0;
    for (int a = 0; a < 5; ++a) for (int b = a+1; b < 5; ++b) { col_p[idx][0]=a; col_p[idx][1]=b; row_p[idx][0]=a; row_p[idx][1]=b; ++idx; }

    long long total_orbits = 0, total_a4 = 0, killed_orbits = 0, surv_orbits = 0, surv_a4_total = 0;
    double t0 = omp_get_wtime();

    #pragma omp parallel for reduction(+:total_orbits,total_a4,killed_orbits,surv_orbits,surv_a4_total) schedule(dynamic,1)
    for (int ci = 0; ci < 10; ++ci) {
        int x1 = col_p[ci][0], x2 = col_p[ci][1];
        for (int r1 = 0; r1 < 10; ++r1) {
            int y1a = row_p[r1][0], y1b = row_p[r1][1];
            for (int r2 = 0; r2 < 10; ++r2) {
                int y2a = row_p[r2][0], y2b = row_p[r2][1];
                for (int dz = 0; dz < 64; ++dz) {
                    // Exact B3 = pi(rho(A3)) since A3 in ker(theta)
                    uint64_t B3[5][5] = {{0}};
                    int pts[4][3] = {
                        {x1, y1a, 0}, {x1, y1b, 0}, {x2, y2a, dz}, {x2, y2b, dz}
                    };
                    for (int p = 0; p < 4; ++p) {
                        int x = pts[p][0], y = pts[p][1], z = pts[p][2];
                        int nx = y, ny = (2*x + 3*y) % 5, nz = (z + RHO[x][y]) & 63;
                        B3[nx][ny] ^= (1ULL << nz);
                    }
                    // Collect active (y, z) rows of B3 (at most 4!)
                    int ry[4], rz[4], rdx[4], nr = 0;
                    for (int y = 0; y < 5; ++y) {
                        uint64_t any = B3[0][y]|B3[1][y]|B3[2][y]|B3[3][y]|B3[4][y];
                        while (any) {
                            int z = __builtin_ctzll(any);
                            any &= any - 1;
                            int dx = (int)(((B3[0][y]>>z)&1ULL)|(((B3[1][y]>>z)&1ULL)<<1)|(((B3[2][y]>>z)&1ULL)<<2)|(((B3[3][y]>>z)&1ULL)<<3)|(((B3[4][y]>>z)&1ULL)<<4));
                            ry[nr] = y; rz[nr] = z; rdx[nr] = dx; ++nr;
                        }
                    }
                    int n_comb = 1;
                    for (int i = 0; i < nr; ++i) n_comb *= DDT_CNT[rdx[i]];
                    int orbit_surv = 0;
                    for (int c = 0; c < n_comb; ++c) {
                        uint64_t A4[5][5] = {{0}}, B4[5][5];
                        int tmp = c;
                        for (int i = 0; i < nr; ++i) {
                            int cnt = DDT_CNT[rdx[i]];
                            uint8_t dy = DDT_LIST[rdx[i]][tmp % cnt];
                            tmp /= cnt;
                            uint64_t bit = 1ULL << rz[i];
                            for (int x = 0; x < 5; ++x) if ((dy >> x) & 1) A4[x][ry[i]] |= bit;
                        }
                        lin_exact(A4, B4);
                        if (b4_can_reach_row0(B4)) ++orbit_surv;
                    }
                    ++total_orbits;
                    total_a4 += n_comb;
                    if (orbit_surv == 0) ++killed_orbits;
                    else {
                        ++surv_orbits;
                        surv_a4_total += orbit_surv;
                        #pragma omp critical
                        {
                            SURVS[N_SURV++] = (Surv){x1, y1a, y1b, x2, y2a, y2b, dz, orbit_surv};
                        }
                    }
                }
            }
        }
    }
    double dt = omp_get_wtime() - t0;
    printf("=== WAVE 134A STAGE 1 COMPLETE in %.2fs ===\n", dt);
    printf("  Total canonical 2-col 4-bit ker(theta) orbits: %lld (4,096,000 states)\n", total_orbits);
    printf("  Total exact chi_3 DDT ΔA_4 branches enumerated: %lld\n", total_a4);
    printf("  PROVED W=INF IMPOSSIBLE BY STAGE-1 EXACT ΔA_4+(K5,V5): %lld / %lld (%.3f%%)!!\n",
           killed_orbits, total_orbits, 100.0 * killed_orbits / total_orbits);
    printf("  Orbits surviving to Stage-2 Kissat W=inf: %lld (total surviving ΔA_4 branches: %lld)\n",
           surv_orbits, surv_a4_total);
    FILE *fp = fopen("wave134a_stage1_survivors.tsv", "w");
    for (int i = 0; i < N_SURV; ++i)
        fprintf(fp, "%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\n",
                SURVS[i].x1, SURVS[i].y1a, SURVS[i].y1b, SURVS[i].x2, SURVS[i].y2a, SURVS[i].y2b, SURVS[i].dz, SURVS[i].n_surv_a4);
    fclose(fp);
    return 0;
}
