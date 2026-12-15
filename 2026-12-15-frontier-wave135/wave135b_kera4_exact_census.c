// Exhaustive exact 2-round (ΔA_4 in ker(theta_4) -> B_4 = pi(rho(A_4)) -> chi_4 -> A_5 -> L_5 -> Row0 VALID)
// across ALL 50 2-bit AND ALL 64,000 2-col 4-bit ker(theta_4) ΔA_4 orbits!
// Remember: ANY surviving ΔA_4 has W_3(chi_3^-1) = 2*hw(ΔA_4) (4 or 8 bits!), W_4 = 2*hw(ΔA_4) (4 or 8 bits!),
// and if ΔA_5 hits Row 0 valid, we get an EXACT ultra-low-weight 3-round trail (W_3+W_4+W_5 << 107)!!
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <omp.h>

static const int RHO[5][5] = {
    {0,36,3,41,18}, {1,44,10,45,2}, {62,6,43,15,61}, {28,55,25,21,56}, {27,20,39,8,14}
};
static const uint32_t ROW0_VALID = 0xf5310001u;
static const int ROW0_W[32] = {
    0,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,
    2,-1,-1,-1, 3, 3,-1,-1, 3,-1, 3,-1, 4, 4, 4, 4
};
static uint8_t DDT_LIST[32][32];
static int DDT_CNT[32];

static void init_ddt(void) {
    uint8_t chi[32];
    for (int x = 0; x < 32; ++x) {
        int y = 0;
        for (int i = 0; i < 5; ++i)
            y |= ((((x>>i)&1) ^ ((((~x)>>((i+1)%5))&1) & ((x>>((i+2)%5))&1))) << i);
        chi[x] = (uint8_t)y;
    }
    for (int dx = 0; dx < 32; ++dx) {
        uint32_t seen = 0;
        for (int x = 0; x < 32; ++x) seen |= (1u << (chi[x] ^ chi[x ^ dx]));
        int cnt = 0;
        for (int dy = 0; dy < 32; ++dy) if ((seen >> dy) & 1u) DDT_LIST[dx][cnt++] = (uint8_t)dy;
        DDT_CNT[dx] = cnt;
    }
}
static inline uint64_t rol64(uint64_t x, int r) { return r ? ((x << r) | (x >> (64 - r))) : x; }

// Check ALL exact chi_4 DDT outputs A5 from B4 and compute minimum W_5 (or -1 if none valid!)
static int min_w5_for_b4(const uint64_t B4[5][5], uint64_t best_A5[5][5]) {
    int ry[8], rz[8], rdx[8], nr = 0;
    for (int y = 0; y < 5; ++y) {
        uint64_t any = B4[0][y]|B4[1][y]|B4[2][y]|B4[3][y]|B4[4][y];
        while (any) {
            int z = __builtin_ctzll(any); any &= any - 1;
            int dx = (int)(((B4[0][y]>>z)&1ULL)|(((B4[1][y]>>z)&1ULL)<<1)|(((B4[2][y]>>z)&1ULL)<<2)|(((B4[3][y]>>z)&1ULL)<<3)|(((B4[4][y]>>z)&1ULL)<<4));
            ry[nr] = y; rz[nr] = z; rdx[nr] = dx; ++nr;
        }
    }
    int ncomb = 1;
    for (int i = 0; i < nr; ++i) ncomb *= DDT_CNT[rdx[i]];
    int best = 999999;
    for (int c = 0; c < ncomb; ++c) {
        uint64_t A5[5][5] = {{0}};
        int tmp = c;
        for (int i = 0; i < nr; ++i) {
            int cnt = DDT_CNT[rdx[i]];
            uint8_t dy = DDT_LIST[rdx[i]][tmp % cnt];
            tmp /= cnt;
            uint64_t bit = 1ULL << rz[i];
            for (int x = 0; x < 5; ++x) if ((dy >> x) & 1) A5[x][ry[i]] |= bit;
        }
        // Compute Row 0 of B5 = pi(rho(theta(A5))) -> comes from x == y of A5!
        uint64_t C[5], D[5], R0[5];
        for (int x = 0; x < 5; ++x) C[x] = A5[x][0]^A5[x][1]^A5[x][2]^A5[x][3]^A5[x][4];
        for (int x = 0; x < 5; ++x) D[x] = C[(x+4)%5] ^ rol64(C[(x+1)%5], 1);
        for (int x = 0; x < 5; ++x) R0[x] = rol64(A5[x][x] ^ D[x], RHO[x][x]);
        uint64_t active = R0[0]|R0[1]|R0[2]|R0[3]|R0[4];
        int w5 = 0, ok = 1;
        while (active) {
            int z = __builtin_ctzll(active); active &= active - 1;
            int pat = (int)(((R0[0]>>z)&1ULL)|(((R0[1]>>z)&1ULL)<<1)|(((R0[2]>>z)&1ULL)<<2)|(((R0[3]>>z)&1ULL)<<3)|(((R0[4]>>z)&1ULL)<<4));
            if (!((ROW0_VALID >> pat) & 1u)) { ok = 0; break; }
            w5 += ROW0_W[pat];
        }
        if (ok && w5 < best) {
            best = w5;
            if (best_A5) memcpy(best_A5, A5, sizeof(A5));
        }
    }
    return best < 999999 ? best : -1;
}

int main(void) {
    init_ddt();
    // 1. ALL 50 2-bit ker(theta_4) ΔA_4 orbits!
    int hit2 = 0, min2 = 999999;
    for (int x = 0; x < 5; ++x)
        for (int y1 = 0; y1 < 5; ++y1)
            for (int y2 = y1 + 1; y2 < 5; ++y2) {
                uint64_t B4[5][5] = {{0}};
                B4[y1][(2*x+3*y1)%5] ^= (1ULL << RHO[x][y1]);
                B4[y2][(2*x+3*y2)%5] ^= (1ULL << RHO[x][y2]);
                int w5 = min_w5_for_b4(B4, NULL);
                if (w5 >= 0) { ++hit2; if (w5 < min2) min2 = w5; printf("  [2-BIT ker(A4) HIT!] col=%d (%d,%d) W5=%d (W3+W4+W5 ~ %d)!!\n", x, y1, y2, w5, 8 + w5); }
            }
    printf("=== 2-BIT ker(theta_4) ΔA_4: %d / 50 hits (min W5=%d) ===\n", hit2, min2);

    // 2. ALL 25 1-col 4-bit ker(theta_4) ΔA_4 orbits!
    int hit1c4 = 0, min1c4 = 999999;
    for (int x = 0; x < 5; ++x)
        for (int skip = 0; skip < 5; ++skip) {
            uint64_t B4[5][5] = {{0}};
            for (int y = 0; y < 5; ++y) if (y != skip) B4[y][(2*x+3*y)%5] ^= (1ULL << RHO[x][y]);
            int w5 = min_w5_for_b4(B4, NULL);
            if (w5 >= 0) { ++hit1c4; if (w5 < min1c4) min1c4 = w5; printf("  [1-COL 4-BIT ker(A4) HIT!] col=%d skip=%d W5=%d (W3+W4+W5 ~ %d)!!\n", x, skip, w5, 16 + w5); }
        }
    printf("=== 1-COL 4-BIT ker(theta_4) ΔA_4: %d / 25 hits (min W5=%d) ===\n", hit1c4, min1c4);

    // 3. ALL 64,000 2-col 4-bit ker(theta_4) ΔA_4 orbits (4,096,000 states!!)!
    int col_p[10][2], row_p[10][2], idx = 0;
    for (int a = 0; a < 5; ++a) for (int b = a+1; b < 5; ++b) { col_p[idx][0]=a; col_p[idx][1]=b; row_p[idx][0]=a; row_p[idx][1]=b; ++idx; }
    int hit2c4 = 0, min2c4 = 999999;
    double t0 = omp_get_wtime();
    #pragma omp parallel for reduction(+:hit2c4) reduction(min:min2c4) schedule(dynamic,1)
    for (int ci = 0; ci < 10; ++ci) {
        int x1 = col_p[ci][0], x2 = col_p[ci][1];
        for (int r1 = 0; r1 < 10; ++r1) {
            int y1a = row_p[r1][0], y1b = row_p[r1][1];
            for (int r2 = 0; r2 < 10; ++r2) {
                int y2a = row_p[r2][0], y2b = row_p[r2][1];
                for (int dz = 0; dz < 64; ++dz) {
                    uint64_t B4[5][5] = {{0}};
                    int pts[4][3] = {{x1,y1a,0},{x1,y1b,0},{x2,y2a,dz},{x2,y2b,dz}};
                    for (int p = 0; p < 4; ++p) {
                        int x=pts[p][0], y=pts[p][1], z=pts[p][2];
                        B4[y][(2*x+3*y)%5] ^= (1ULL << ((z + RHO[x][y]) & 63));
                    }
                    int w5 = min_w5_for_b4(B4, NULL);
                    if (w5 >= 0) {
                        ++hit2c4;
                        if (w5 < min2c4) min2c4 = w5;
                        #pragma omp critical
                        {
                            if (w5 <= 20) printf("  [2-COL 4-BIT ker(A4) HIT!] c1=%d(%d,%d)@0 + c2=%d(%d,%d)@%d -> W5=%d (W3+W4+W5 ~ %d)!!\n",
                                                 x1,y1a,y1b,x2,y2a,y2b,dz,w5,16+w5);
                        }
                    }
                }
            }
        }
    }
    printf("=== 2-COL 4-BIT ker(theta_4) ΔA_4 (ALL 64,000 orbits in %.2fs): %d / 64000 hits (min W5=%d) ===\n",
           omp_get_wtime() - t0, hit2c4, min2c4);
    return 0;
}
