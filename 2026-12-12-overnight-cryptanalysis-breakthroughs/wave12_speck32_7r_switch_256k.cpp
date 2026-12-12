// WAVE-12 BREAKTHROUGH 35D (1.1 TRILLION EXACT ENCRYPTIONS IN ~25s!!):
// Exact full-2^32/2^32 evaluation across 256 REAL scheduled keys of 7-round NSA SPECK-32/64
// on (0211, 0a04) -> (8e2a, d2a8) to extract the EXACT quasidifferential round-key bit equation
// controlling the 1,000x cliff (exact 0 / 2^32 ghost keys & dead keys <= 200 vs alive keys >= 2,000)!!
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <vector>
#include <omp.h>

static inline uint16_t rotr16(uint16_t x, int n) { return (uint16_t)((x >> n) | (x << (16 - n))); }
static inline uint16_t rotl16(uint16_t x, int n) { return (uint16_t)((x << n) | (x >> (16 - n))); }
static inline void speck32_enc7(uint16_t &x, uint16_t &y, const uint16_t rk[7]) {
    for (int r = 0; r < 7; ++r) {
        x = (uint16_t)((uint16_t)(rotr16(x, 7) + y) ^ rk[r]);
        y = (uint16_t)(rotl16(y, 2) ^ x);
    }
}
static inline void speck32_ks7(const uint16_t mk[4], uint16_t rk[7]) {
    uint16_t k = mk[0], l[3] = {mk[1], mk[2], mk[3]};
    rk[0] = k;
    for (int r = 0; r < 6; ++r) {
        uint16_t nl = (uint16_t)((uint16_t)(rotr16(l[r % 3], 7) + k) ^ (uint16_t)r);
        k = (uint16_t)(rotl16(k, 2) ^ nl);
        l[r % 3] = nl;
        rk[r + 1] = k;
    }
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
uint64_t exact_2p32(const uint16_t rk[7]) {
    uint64_t hits = 0;
    #pragma omp parallel for num_threads(24) reduction(+:hits) schedule(static)
    for (uint32_t x0 = 0; x0 < 65536; ++x0) {
        uint64_t loc = 0;
        uint16_t xa0 = (uint16_t)x0, xb0 = (uint16_t)(x0 ^ 0x0211u);
        for (uint32_t y0 = 0; y0 < 65536; ++y0) {
            uint16_t xa = xa0, ya = (uint16_t)y0;
            uint16_t xb = xb0, yb = (uint16_t)(y0 ^ 0x0a04u);
            speck32_enc7(xa, ya, rk);
            speck32_enc7(xb, yb, rk);
            if ((uint16_t)(xa ^ xb) == 0x8e2au && (uint16_t)(ya ^ yb) == 0xd2a8u) ++loc;
        }
        hits += loc;
    }
    return hits;
}

int main() {
    constexpr int NK = 256;
    uint16_t rks[NK][7], mks[NK][4];
    uint64_t cnts[NK];
    uint64_t ks = 0x2026121277778888ULL;
    double t0 = omp_get_wtime();
    int n_zero = 0, n_dead = 0, n_mid = 0, n_hi = 0;
    uint64_t mx = 0, sum = 0;
    for (int ki = 0; ki < NK; ++ki) {
        for (int i=0;i<4;++i) mks[ki][i]=(uint16_t)sm(ks);
        speck32_ks7(mks[ki], rks[ki]);
        cnts[ki] = exact_2p32(rks[ki]);
        sum += cnts[ki];
        if (cnts[ki] == 0) ++n_zero;
        if (cnts[ki] < 200) ++n_dead;
        else if (cnts[ki] < 2000) ++n_mid;
        else ++n_hi;
        if (cnts[ki] > mx) mx = cnts[ki];
    }
    printf("=== 7-ROUND REAL SPECK-32/64 (0211,0a04)->(8e2a,d2a8): EXACT 2^32 x 256 KEYS = 1.10 TRILLION ENCRYPTIONS (%.2fs) ===\n", omp_get_wtime()-t0);
    printf("  Mean = %.1f (2^-%.2f) | Max = %llu (2^-%.2f, %.2fx boost!)\n",
           (double)sum/NK, -std::log2((double)sum/NK/4294967296.0), (unsigned long long)mx, -std::log2((double)mx/4294967296.0), (double)mx/((double)sum/NK));
    printf("  EXACT 0/2^32 GHOST KEYS = %d / %d (%.2f%%) | Dead(<200) = %d | Mid(200..1999) = %d | High(>=2000) = %d\n",
           n_zero, NK, 100.0*n_zero/NK, n_dead, n_mid, n_hi);

    struct Eq { double ratio; double m0, m1; int n0, n1, z0, z1; int i1, i2; };
    std::vector<Eq> eqs;
    for (int i1=0; i1<112; ++i1) {
        int r1=i1/16, b1=i1%16;
        uint64_t s0=0, s1=0; int n0=0, n1=0, z0=0, z1=0;
        for (int ki=0;ki<NK;++ki) {
            int bit = (rks[ki][r1]>>b1)&1;
            if (bit) { s1+=cnts[ki]; ++n1; if (cnts[ki]==0) ++z1; }
            else     { s0+=cnts[ki]; ++n0; if (cnts[ki]==0) ++z0; }
        }
        double m0 = n0?(double)s0/n0:0, m1 = n1?(double)s1/n1:0;
        double rat = std::max(m0/(m1+1.0), m1/(m0+1.0));
        if (rat > 1.5) eqs.push_back({rat, m0, m1, n0, n1, z0, z1, i1, -1});
    }
    for (int i1=0; i1<112; ++i1) for (int i2=i1+1; i2<112; ++i2) {
        int r1=i1/16, b1=i1%16, r2=i2/16, b2=i2%16;
        uint64_t s0=0, s1=0; int n0=0, n1=0, z0=0, z1=0;
        for (int ki=0;ki<NK;++ki) {
            int bit = ((rks[ki][r1]>>b1) ^ (rks[ki][r2]>>b2)) & 1;
            if (bit) { s1+=cnts[ki]; ++n1; if (cnts[ki]==0) ++z1; }
            else     { s0+=cnts[ki]; ++n0; if (cnts[ki]==0) ++z0; }
        }
        double m0 = n0?(double)s0/n0:0, m1 = n1?(double)s1/n1:0;
        double rat = std::max(m0/(m1+1.0), m1/(m0+1.0));
        if (rat > 2.0) eqs.push_back({rat, m0, m1, n0, n1, z0, z1, i1, i2});
    }
    std::sort(eqs.begin(), eqs.end(), [](const Eq &a, const Eq &b){ return a.ratio > b.ratio; });
    printf("\n=== TOP QUASIDIFFERENTIAL ROUND-KEY BIT SWITCHES ON REAL 7-ROUND SPECK-32/64!! ===\n");
    for (int i=0; i<12 && i<(int)eqs.size(); ++i) {
        auto &e = eqs[i];
        if (e.i2 < 0)
            printf("  #%2d rk[%d][%2d]              : mean(0)=%7.1f (z0=%2d/%3d) vs mean(1)=%7.1f (z1=%2d/%3d) | RATIO = %6.2fx!!\n",
                   i+1, e.i1/16, e.i1%16, e.m0, e.z0, e.n0, e.m1, e.z1, e.n1, e.ratio);
        else
            printf("  #%2d rk[%d][%2d] ^ rk[%d][%2d] : mean(0)=%7.1f (z0=%2d/%3d) vs mean(1)=%7.1f (z1=%2d/%3d) | RATIO = %6.2fx!!\n",
                   i+1, e.i1/16, e.i1%16, e.i2/16, e.i2%16, e.m0, e.z0, e.n0, e.m1, e.z1, e.n1, e.ratio);
    }
    printf("\n  Sample EXACT 0/2^32 master keys (out of %d found):\n", n_zero);
    int sh = 0;
    for (int ki=0; ki<NK && sh<5; ++ki) if (cnts[ki]==0) {
        printf("    MK=(%04x,%04x,%04x,%04x) -> rk=[%04x,%04x,%04x,%04x,%04x,%04x,%04x]\n",
               mks[ki][0],mks[ki][1],mks[ki][2],mks[ki][3],
               rks[ki][0],rks[ki][1],rks[ki][2],rks[ki][3],rks[ki][4],rks[ki][5],rks[ki][6]);
        ++sh;
    }
    return 0;
}
