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
static uint8_t INV_DDT[32][32]; // preimages dx such that DDT[dx][dy] > 0!
static int INV_CNT[32];
static uint8_t DDT_LIST[32][32];
static int DDT_CNT[32];
static uint64_t THETA_INV[320][5]; // exact 320x320 inverse of theta on column parities C[0..4]!

static inline uint64_t rol64(uint64_t x, int r) { return r ? ((x << r) | (x >> (64 - r))) : x; }
static inline uint64_t ror64(uint64_t x, int r) { return r ? ((x >> r) | (x << (64 - r))) : x; }

static void init_tables(void) {
    uint8_t chi[32];
    for (int x = 0; x < 32; ++x) {
        int y = 0;
        for (int i = 0; i < 5; ++i)
            y |= ((((x>>i)&1) ^ ((((~x)>>((i+1)%5))&1) & ((x>>((i+2)%5))&1))) << i);
        chi[x] = (uint8_t)y;
    }
    uint32_t ddt_mask[32] = {0};
    for (int dx = 0; dx < 32; ++dx)
        for (int x = 0; x < 32; ++x) ddt_mask[dx] |= (1u << (chi[x] ^ chi[x ^ dx]));
    for (int dx = 0; dx < 32; ++dx) {
        int c = 0;
        for (int dy = 0; dy < 32; ++dy) if ((ddt_mask[dx] >> dy) & 1u) DDT_LIST[dx][c++] = (uint8_t)dy;
        DDT_CNT[dx] = c;
    }
    for (int dy = 0; dy < 32; ++dy) {
        int c = 0;
        for (int dx = 0; dx < 32; ++dx) if ((ddt_mask[dx] >> dy) & 1u) INV_DDT[dy][c++] = (uint8_t)dx;
        INV_CNT[dy] = c;
    }
    // Invert 320x320 theta parity matrix: M[x*64+z] -> bits (x,z), (x-1,z), (x+1,z-1)
    static uint64_t mat[320][5], inv[320][5];
    memset(mat, 0, sizeof(mat)); memset(inv, 0, sizeof(inv));
    for (int x = 0; x < 5; ++x)
        for (int z = 0; z < 64; ++z) {
            int r = x*64 + z;
            mat[r][x] |= 1ULL << z;
            mat[r][(x+4)%5] |= 1ULL << z;
            mat[r][(x+1)%5] |= 1ULL << ((z+63)&63);
            inv[r][x] |= 1ULL << z;
        }
    for (int col = 0; col < 320; ++col) {
        int cx = col / 64, cz = col % 64, piv = -1;
        for (int r = col; r < 320; ++r) if ((mat[r][cx] >> cz) & 1ULL) { piv = r; break; }
        if (piv != col) {
            for (int k = 0; k < 5; ++k) {
                uint64_t t = mat[col][k]; mat[col][k] = mat[piv][k]; mat[piv][k] = t;
                t = inv[col][k]; inv[col][k] = inv[piv][k]; inv[piv][k] = t;
            }
        }
        for (int r = 0; r < 320; ++r) {
            if (r != col && ((mat[r][cx] >> cz) & 1ULL)) {
                for (int k = 0; k < 5; ++k) { mat[r][k] ^= mat[col][k]; inv[r][k] ^= inv[col][k]; }
            }
        }
    }
    // Store columns of inv so CA = XOR_{(x,z) in CT} THETA_INV[x*64+z]!
    memset(THETA_INV, 0, sizeof(THETA_INV));
    for (int r = 0; r < 320; ++r)
        for (int x = 0; x < 5; ++x)
            for (int z = 0; z < 64; ++z)
                if ((inv[r][x] >> z) & 1ULL) THETA_INV[x*64+z][r/64] |= 1ULL << (r%64);
}

static int inv_lin_hw(const uint64_t B[5][5]) {
    uint64_t T[5][5], CT[5], CA[5] = {0}, DA[5];
    for (int x = 0; x < 5; ++x)
        for (int y = 0; y < 5; ++y)
            T[x][y] = ror64(B[y][(2*x+3*y)%5], RHO[x][y]);
    for (int x = 0; x < 5; ++x) CT[x] = T[x][0]^T[x][1]^T[x][2]^T[x][3]^T[x][4];
    for (int x = 0; x < 5; ++x) {
        uint64_t m = CT[x];
        while (m) {
            int z = __builtin_ctzll(m); m &= m - 1;
            int idx = x*64 + z;
            for (int k = 0; k < 5; ++k) CA[k] ^= THETA_INV[idx][k];
        }
    }
    for (int x = 0; x < 5; ++x) DA[x] = CA[(x+4)%5] ^ rol64(CA[(x+1)%5], 1);
    int hw = 0;
    for (int x = 0; x < 5; ++x)
        for (int y = 0; y < 5; ++y) hw += __builtin_popcountll(T[x][y] ^ DA[x]);
    return hw;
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

int main(void) {
    init_tables();
    // Enumerate ALL 8 6-bit RHO-cycles A4 (in ker(theta_4) with B4 = pi(rho(A4)) ALSO in ker(theta_5)!):
    int cyc_idx = 0;
    uint64_t seen_B4[64][5][5]; int nseen = 0;
    for (int c0 = 0; c0 < 5; ++c0)
     for (int c1 = c0+1; c1 < 5; ++c1)
      for (int c2 = c1+1; c2 < 5; ++c2)
       for (int d0 = 0; d0 < 5; ++d0)
        for (int d1 = 0; d1 < 5; ++d1) if (d1 != d0)
         for (int d2 = 0; d2 < 5; ++d2) if (d2 != d0 && d2 != d1) {
             int z0 = 0;
             int z1 = (z0 + RHO[c0][d1] - RHO[c1][d1] + 640) & 63;
             int z2 = (z1 + RHO[c1][d2] - RHO[c2][d2] + 640) & 63;
             if (((z2 + RHO[c2][d0] - RHO[c0][d0] + 640) & 63) != 0) continue;
             uint64_t A4[5][5] = {{0}}, B4[5][5] = {{0}};
             int pts[6][3] = {{c0,d0,z0},{c0,d1,z0},{c1,d1,z1},{c1,d2,z1},{c2,d2,z2},{c2,d0,z2}};
             for (int p = 0; p < 6; ++p) {
                 int x=pts[p][0], y=pts[p][1], z=pts[p][2];
                 A4[x][y] ^= 1ULL << z;
                 B4[y][(2*x+3*y)%5] ^= 1ULL << ((z + RHO[x][y]) & 63);
             }
             // Dedup up to z-rot on A4
             int dup = 0;
             for (int s = 0; s < nseen && !dup; ++s)
                 for (int sh = 0; sh < 64 && !dup; ++sh) {
                     int same = 1;
                     for (int x = 0; x < 5 && same; ++x)
                         for (int y = 0; y < 5 && same; ++y)
                             if (rol64(A4[x][y], sh) != seen_B4[s][x][y]) same = 0;
                     if (same) dup = 1;
                 }
             if (dup) continue;
             memcpy(seen_B4[nseen++], A4, sizeof(A4));
             int w5 = min_w5_of_B4(B4);
             // Now enumerate ALL chi_3^-1(A4) -> B3, compute exact min hw(A3 = L_3^-1(B3)) AND check W3!
             int ry[6], rz[6], rdy[6], nr = 0;
             for (int y = 0; y < 5; ++y) {
                 uint64_t any = A4[0][y]|A4[1][y]|A4[2][y]|A4[3][y]|A4[4][y];
                 while (any) {
                     int z = __builtin_ctzll(any); any &= any - 1;
                     int dy = (int)(((A4[0][y]>>z)&1ULL)|(((A4[1][y]>>z)&1ULL)<<1)|(((A4[2][y]>>z)&1ULL)<<2)|(((A4[3][y]>>z)&1ULL)<<3)|(((A4[4][y]>>z)&1ULL)<<4));
                     ry[nr] = y; rz[nr] = z; rdy[nr] = dy; ++nr;
                 }
             }
             int ncomb = 1;
             for (int i = 0; i < nr; ++i) ncomb *= INV_CNT[rdy[i]];
             int min_hwa3 = 999999, best_w3 = 999999, best_hwb3 = 999999;
             #pragma omp parallel for reduction(min:min_hwa3) schedule(static)
             for (int c = 0; c < ncomb; ++c) {
                 uint64_t B3[5][5] = {{0}};
                 int tmp = c;
                 for (int i = 0; i < nr; ++i) {
                     int cnt = INV_CNT[rdy[i]];
                     uint8_t dx = INV_DDT[rdy[i]][tmp % cnt]; tmp /= cnt;
                     uint64_t bit = 1ULL << rz[i];
                     for (int x = 0; x < 5; ++x) if ((dx >> x) & 1) B3[x][ry[i]] |= bit;
                 }
                 int h = inv_lin_hw(B3);
                 if (h < min_hwa3) min_hwa3 = h;
             }
             // Re-scan for best_w3 at min_hwa3
             for (int c = 0; c < ncomb; ++c) {
                 uint64_t B3[5][5] = {{0}};
                 int tmp = c, w3 = 0, hb3 = 0;
                 for (int i = 0; i < nr; ++i) {
                     int cnt = INV_CNT[rdy[i]];
                     uint8_t dx = INV_DDT[rdy[i]][tmp % cnt]; tmp /= cnt;
                     uint64_t bit = 1ULL << rz[i];
                     for (int x = 0; x < 5; ++x) if ((dx >> x) & 1) { B3[x][ry[i]] |= bit; ++hb3; }
                     int pop = __builtin_popcount(dx);
                     w3 += (pop == 1) ? 2 : ((pop == 2) ? 3 : 4); // wait exact W_DX!
                 }
                 int h = inv_lin_hw(B3);
                 if (h == min_hwa3 && w3 < best_w3) { best_w3 = w3; best_hwb3 = hb3; }
             }
             printf("[6-bit RHO-cyc #%d] nr=%d ncomb=%d | min_W5=%d (W4=12) | min hw(ΔA_3 = L_3^-1(B3)) = %d (at hw(B3)=%d, W3~%d)\n",
                    cyc_idx++, nr, ncomb, w5, min_hwa3, best_hwb3, best_w3);
         }
    return 0;
}
