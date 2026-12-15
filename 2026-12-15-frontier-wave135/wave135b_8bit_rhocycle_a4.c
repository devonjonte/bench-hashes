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
static inline uint64_t rol64(uint64_t x, int r) { return r ? ((x << r) | (x >> (64 - r))) : x; }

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

static int min_w5_of_B4(const uint64_t B4[5][5]) {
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
    #pragma omp parallel for reduction(min:best) schedule(static)
    for (int c = 0; c < ncomb; ++c) {
        uint64_t A5[5][5] = {{0}};
        int tmp = c;
        for (int i = 0; i < nr; ++i) {
            int cnt = DDT_CNT[rdx[i]];
            uint8_t dy = DDT_LIST[rdx[i]][tmp % cnt]; tmp /= cnt;
            uint64_t bit = 1ULL << rz[i];
            for (int x = 0; x < 5; ++x) if ((dy >> x) & 1) A5[x][ry[i]] |= bit;
        }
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
        if (ok && w5 < best) best = w5;
    }
    return best < 999999 ? best : -1;
}

static uint64_t SEEN[256][5][5];
static int NSEEN = 0;

int main(void) {
    init_ddt();
    int hits = 0, w5_0 = 0, min_w5 = 999999;
    // Enumerate all simple 4-column 8-bit RHO-cycles: 4 distinct columns c0<c1<c2<c3 (5 choices) x 4-cycles in y (5*4*3*2=120)
    // Order columns as (c0, ca, cb, cc) up to cycle direction
    int cols_all[5][4] = {{0,1,2,3},{0,1,2,4},{0,1,3,4},{0,2,3,4},{1,2,3,4}};
    int perms3[6][3] = {{1,2,3},{1,3,2},{2,1,3},{2,3,1},{3,1,2},{3,2,1}};
    for (int ci = 0; ci < 5; ++ci) {
      for (int pi = 0; pi < 6; ++pi) {
        int c[4] = {cols_all[ci][0], cols_all[ci][perms3[pi][0]], cols_all[ci][perms3[pi][1]], cols_all[ci][perms3[pi][2]]};
        for (int d0 = 0; d0 < 5; ++d0)
         for (int d1 = 0; d1 < 5; ++d1) if (d1 != d0)
          for (int d2 = 0; d2 < 5; ++d2) if (d2 != d0 && d2 != d1)
           for (int d3 = 0; d3 < 5; ++d3) if (d3 != d0 && d3 != d1 && d3 != d2) {
               int z0 = 0;
               int z1 = (z0 + RHO[c[0]][d1] - RHO[c[1]][d1] + 640) & 63;
               int z2 = (z1 + RHO[c[1]][d2] - RHO[c[2]][d2] + 640) & 63;
               int z3 = (z2 + RHO[c[2]][d3] - RHO[c[3]][d3] + 640) & 63;
               if (((z3 + RHO[c[3]][d0] - RHO[c[0]][d0] + 640) & 63) != 0) continue;
               uint64_t A4[5][5] = {{0}}, B4[5][5] = {{0}};
               int pts[8][3] = {{c[0],d0,z0},{c[0],d1,z0},{c[1],d1,z1},{c[1],d2,z1},
                                {c[2],d2,z2},{c[2],d3,z2},{c[3],d3,z3},{c[3],d0,z3}};
               for (int p = 0; p < 8; ++p) {
                   int x=pts[p][0], y=pts[p][1], z=pts[p][2];
                   A4[x][y] ^= 1ULL << z;
                   B4[y][(2*x+3*y)%5] ^= 1ULL << ((z + RHO[x][y]) & 63);
               }
               int dup = 0;
               for (int s = 0; s < NSEEN && !dup; ++s)
                   for (int sh = 0; sh < 64 && !dup; ++sh) {
                       int same = 1;
                       for (int x = 0; x < 5 && same; ++x)
                           for (int y = 0; y < 5 && same; ++y)
                               if (rol64(A4[x][y], sh) != SEEN[s][x][y]) same = 0;
                       if (same) dup = 1;
                   }
               if (dup) continue;
               memcpy(SEEN[NSEEN++], A4, sizeof(A4));
               int w5 = min_w5_of_B4(B4);
               if (w5 >= 0) {
                   ++hits;
                   if (w5 == 0) ++w5_0;
                   if (w5 < min_w5) min_w5 = w5;
                   printf("  [8-bit RHO-cyc #%d HIT!] W4=16, min_W5=%d (W4+W5=%d)!!\n", NSEEN-1, w5, 16+w5);
               }
           }
      }
    }
    printf("=== ALL %d SIMPLE 4-COL 8-BIT RHO-CYCLES AT ΔA_4: hits=%d/%d (W5==0: %d, min_W5=%d) ===\n",
           NSEEN, hits, NSEEN, w5_0, min_w5);
    return 0;
}
