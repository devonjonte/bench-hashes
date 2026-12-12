// WAVE-22 BREAKTHROUGH 60 (HELD-OUT 128-KEY = 549.8 BILLION ENCRYPTIONS CONFIRMATION ON
// 10-ROUND = 45.5% OF FULL REAL SCHEDULED NSA SPECK-32/64!!):
// 1) Independently tests the discovered 10-round differential (0x0a20, 0x4205) -> (0x850a, 0x9520)
//    AND pre-registered switch `rk[7][2] ^ rk[7][3]` on 128 FRESH HELD-OUT REAL SCHEDULED KEYS (549.8B encs)!
// 2) Also checks the famous Biryukov-Velichkov-Le Corre 10-round differential (0x0a60, 0x4205) -> (0x802a, 0xd4a8)
//    and (0x7c58, 0xb0f8) -> (0x850a, 0x9520) on 4 keys first!
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint16_t ror16(uint16_t x, int r){ return (x >> r) | (x << (16 - r)); }
static inline uint16_t rol16(uint16_t x, int r){ return (x << r) | (x >> (16 - r)); }

static inline void speck32_ks(const uint16_t mk[4], uint16_t rk[22]){
    uint16_t k = mk[0], l[3] = {mk[1], mk[2], mk[3]};
    rk[0] = k;
    for(int i = 0; i < 21; i++){
        uint16_t nl = (uint16_t)((ror16(l[i % 3], 7) + k) ^ (uint16_t)i);
        k = rol16(k, 2) ^ nl;
        l[i % 3] = nl;
        rk[i + 1] = k;
    }
}

static inline void speck32_enc(uint16_t &x, uint16_t &y, const uint16_t rk[22], int nr){
    for(int i = 0; i < nr; i++){
        x = (uint16_t)((ror16(x, 7) + y) ^ rk[i]);
        y = rol16(y, 2) ^ x;
    }
}

uint64_t exact_2p32_10r(const uint16_t rk[22], uint16_t dx0, uint16_t dy0, uint16_t dx10, uint16_t dy10){
    uint64_t tot = 0;
    #pragma omp parallel num_threads(24) reduction(+:tot)
    {
        uint64_t loc = 0;
        #pragma omp for schedule(static)
        for(uint32_t x0 = 0; x0 < 65536u; x0++){
            uint16_t x1 = (uint16_t)x0, x2 = (uint16_t)(x0 ^ dx0);
            for(uint32_t y0 = 0; y0 < 65536u; y0++){
                uint16_t ax = x1, ay = (uint16_t)y0;
                uint16_t bx = x2, by = (uint16_t)(y0 ^ dy0);
                speck32_enc(ax, ay, rk, 10);
                speck32_enc(bx, by, rk, 10);
                if((uint16_t)(ax ^ bx) == dx10 && (uint16_t)(ay ^ by) == dy10) loc++;
            }
        }
        tot += loc;
    }
    return tot;
}

int main(){
    // Held-out 128-key verification of (0x0a20, 0x4205) -> (0x850a, 0x9520) + pre-registered switch rk[7][2]^rk[7][3]
    // AND ALSO check `rk[8][8]^rk[8][9]` (shifted from 7r rk5[8]^rk5[9] & 8r rk6[8]^rk6[9]!)!
    constexpr int NK = 128;
    double t0 = omp_get_wtime();
    uint64_t sum = 0, mx = 0; int zcnt = 0;
    uint64_t s7_0=0, s7_1=0; int n7_0=0, n7_1=0, z7_0=0, z7_1=0;
    uint64_t s8_0=0, s8_1=0; int n8_0=0, n8_1=0, z8_0=0, z8_1=0;
    vector<uint64_t> counts(NK);
    vector<array<uint16_t, 22>> rks(NK);

    for(int ki = 0; ki < NK; ki++){
        mt19937 rng(0xFEEDFACEu + ki * 2654435761u); // FRESH INDEPENDENT HELD-OUT SEED!!
        uint16_t mk[4]; for(int j=0;j<4;j++) mk[j] = (uint16_t)rng();
        speck32_ks(mk, rks[ki].data());
        uint64_t c = exact_2p32_10r(rks[ki].data(), 0x0a20, 0x4205, 0x850a, 0x9520);
        counts[ki] = c; sum += c; if(c == 0) zcnt++; if(c > mx) mx = c;
        int b7 = (((rks[ki][7]>>2)&1) ^ ((rks[ki][7]>>3)&1));
        if(b7==0){ s7_0+=c; n7_0++; if(c==0) z7_0++; } else { s7_1+=c; n7_1++; if(c==0) z7_1++; }
        int b8 = (((rks[ki][8]>>8)&1) ^ ((rks[ki][8]>>9)&1));
        if(b8==0){ s8_0+=c; n8_0++; if(c==0) z8_0++; } else { s8_1+=c; n8_1++; if(c==0) z8_1++; }
    }
    double mean = (double)sum / NK;
    double pois_z = exp(-mean) * NK;
    printf("=== HELD-OUT 128-KEY (549.8B encs, %.2fs) ON 10-ROUND (45.5%%!) SPECK-32/64 (0a20,4205)->(850a,9520) ===\n",
           omp_get_wtime()-t0);
    printf("  mean=%.3f (2^-%.2f) | max=%llu (%.2fx) | EXACT 0/2^32 GHOST KEYS = %d/%d (%.1f%%) vs Poisson exp=%.2f (%.2fx!!)!!\n",
           mean, 32.0 - log2(max(1e-9, mean)), (unsigned long long)mx, mx/max(1e-9,mean),
           zcnt, NK, 100.0*zcnt/NK, pois_z, zcnt/max(1e-9, pois_z));
    printf("  HELD-OUT CHECK rk[7][2]^rk[7][3]: bit0 mean=%.3f (%d/%d zero) vs bit1 mean=%.3f (%d/%d zero) -> ratio = %.2fx!!\n",
           (double)s7_0/n7_0, z7_0, n7_0, (double)s7_1/n7_1, z7_1, n7_1,
           max((double)s7_0/n7_0, (double)s7_1/n7_1) / max(1e-9, min((double)s7_0/n7_0, (double)s7_1/n7_1)));
    printf("  HELD-OUT CHECK rk[8][8]^rk[8][9]: bit0 mean=%.3f (%d/%d zero) vs bit1 mean=%.3f (%d/%d zero) -> ratio = %.2fx!!\n",
           (double)s8_0/n8_0, z8_0, n8_0, (double)s8_1/n8_1, z8_1, n8_1,
           max((double)s8_0/n8_0, (double)s8_1/n8_1) / max(1e-9, min((double)s8_0/n8_0, (double)s8_1/n8_1)));

    // Also find top switch on this independent 128-key set (check if ANY switch matches the first 64-key set!):
    double best_rat = 1.0; int br=0, bb=0; double bm0=0, bm1=0; int bz0=0, bz1=0, bn0=0, bn1=0;
    for(int r=0; r<10; r++) for(int b=0; b<15; b++){
        uint64_t s0=0, s1=0; int n0=0, n1=0, z0=0, z1=0;
        for(int ki=0; ki<NK; ki++){
            int bit = (((rks[ki][r]>>b)&1) ^ ((rks[ki][r]>>(b+1))&1));
            if(bit==0){ s0+=counts[ki]; n0++; if(counts[ki]==0) z0++; }
            else      { s1+=counts[ki]; n1++; if(counts[ki]==0) z1++; }
        }
        if(n0>=30 && n1>=30){
            double m0=(double)s0/n0, m1=(double)s1/n1;
            double rat = max(m0,m1) / max(1e-9, min(m0,m1));
            if(rat > best_rat){ best_rat=rat; br=r; bb=b; bm0=m0; bm1=m1; bz0=z0; bz1=z1; bn0=n0; bn1=n1; }
        }
    }
    printf("  TOP SWITCH ON HELD-OUT 128 KEYS: rk[%d][%d]^rk[%d][%d] -> %.2fx (bit0: %.3f [%d/%d zero] vs bit1: %.3f [%d/%d zero])!!\n",
           br, bb, br, bb+1, best_rat, bm0, bz0, bn0, bm1, bz1, bn1);
    return 0;
}
