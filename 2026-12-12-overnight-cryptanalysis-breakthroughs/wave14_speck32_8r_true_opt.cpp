
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <vector>
#include <omp.h>
static inline uint16_t rotr16(uint16_t x, int n) { return (uint16_t)((x >> n) | (x << (16 - n))); }
static inline uint16_t rotl16(uint16_t x, int n) { return (uint16_t)((x << n) | (x >> (16 - n))); }
static inline void speck32_enc8(uint16_t &x, uint16_t &y, const uint16_t rk[8]) {
    for (int r = 0; r < 8; ++r) {
        x = (uint16_t)((uint16_t)(rotr16(x, 7) + y) ^ rk[r]);
        y = (uint16_t)(rotl16(y, 2) ^ x);
    }
}
static inline void speck32_ks8(const uint16_t mk[4], uint16_t rk[8]) {
    uint16_t k = mk[0], l[3] = {mk[1], mk[2], mk[3]}; rk[0] = k;
    for (int r = 0; r < 7; ++r) {
        uint16_t nl = (uint16_t)((uint16_t)(rotr16(l[r % 3], 7) + k) ^ (uint16_t)r);
        k = (uint16_t)(rotl16(k, 2) ^ nl); l[r % 3] = nl; rk[r + 1] = k;
    }
}
static inline uint64_t sm(uint64_t &s) { uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
uint64_t exact_8r(const uint16_t rk[8]) {
    uint64_t hits = 0;
    #pragma omp parallel for num_threads(24) reduction(+:hits) schedule(static)
    for (uint32_t x0 = 0; x0 < 65536; ++x0) {
        uint64_t loc = 0;
        uint16_t xa0 = (uint16_t)x0, xb0 = (uint16_t)(x0 ^ 0xa20u);
        for (uint32_t y0 = 0; y0 < 65536; ++y0) {
            uint16_t xa=xa0, ya=(uint16_t)y0, xb=xb0, yb=(uint16_t)(y0 ^ 0x4205u);
            speck32_enc8(xa, ya, rk); speck32_enc8(xb, yb, rk);
            if ((uint16_t)(xa^xb)==0x8e2au && (uint16_t)(ya^yb)==0xd2a8u) ++loc;
        }
        hits += loc;
    }
    return hits;
}
int main() {
    constexpr int NK = 64;
    uint16_t rks[NK][8], mks[NK][4]; uint64_t cnts[NK];
    uint64_t ks = 0x20260808CAFEBABEULL;
    double t0 = omp_get_wtime();
    int nz = 0; uint64_t sum = 0, mx = 0;
    uint64_t s0=0, s1=0; int n0=0, n1=0, z0=0, z1=0;
    for (int ki=0; ki<NK; ++ki) {
        for (int i=0;i<4;++i) mks[ki][i]=(uint16_t)sm(ks);
        speck32_ks8(mks[ki], rks[ki]);
        cnts[ki] = exact_8r(rks[ki]);
        sum += cnts[ki]; if (cnts[ki]==0) ++nz; if (cnts[ki]>mx) mx=cnts[ki];
        int sw = ((rks[ki][6]>>8) ^ (rks[ki][6]>>9)) & 1; // shifted +1 round => rk[6][8]^rk[6][9]!!
        if (sw) { s1+=cnts[ki]; ++n1; if (cnts[ki]==0) ++z1; }
        else    { s0+=cnts[ki]; ++n0; if (cnts[ki]==0) ++z0; }
    }
    printf("=== REAL 8-ROUND SPECK-32/64 (0xa20,0x4205)->(8e2a,d2a8): EXACT 2^32 x 64 KEYS = 274.9B ENCS (%.2fs) ===\n", omp_get_wtime()-t0);
    printf("  Mean = %.1f (2^-%.2f) | Max = %llu (2^-%.2f, %.2fx boost!) | EXACT 0/2^32 GHOST KEYS = %d / %d (%.1f%%)!!\n",
           (double)sum/NK, -std::log2((double)sum/NK/4294967296.0), (unsigned long long)mx, -std::log2((double)mx/4294967296.0),
           (double)mx/((double)sum/NK), nz, NK, 100.0*nz/NK);
    printf("  SHIFTED SWITCH rk[6][8]^rk[6][9]: mean(0)=%.1f (z=%d/%d) vs mean(1)=%.1f (z=%d/%d) | RATIO = %.2fx!!\n",
           n0?(double)s0/n0:0, z0, n0, n1?(double)s1/n1:0, z1, n1, (n0&&n1)?((double)s0/n0)/((double)s1/n1+0.1):0);
    return 0;
}
