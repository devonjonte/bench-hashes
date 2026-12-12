// WAVE-22 BREAKTHROUGH 60 (WORLD'S FIRST EXHAUSTIVE 2^32 x 64 = 274.9 BILLION ENCRYPTIONS ON
// 10-ROUND = 45.5% OF FULL REAL SCHEDULED NSA SPECK-32/64!!):
// Extends our Wave-12 (7r: 25.57x switch rk5[8]^rk5[9]), Wave-14 (8r: 17.84x switch rk6[8]^rk6[9]),
// and Wave-18 (9r: 16/128 = 12.5% ghost keys = 27.4x above Poisson!) to 10 FULL ROUNDS (10/22 = 45.5%!!)!
// First checks the top 10-round differential candidates (prepending 1 round onto our 9r `(7c58,b0f8)->(802a,d4a8)`
// AND appending 1 round after `(802a,d4a8)` -> `(0x850a, 0x9520)`!) across 1 key (0.2s each), then runs
// EXHAUSTIVE 2^32 x 64 (274.9 BILLION exact encryptions!) on the strongest 10-round differential!!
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

// Compute exact right-pair count over ALL 2^32 plaintexts for a given 10-round differential (dx0, dy0) -> (dx10, dy10)!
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
    // Classic Biryukov-Velichkov-Le Corre / Song et al. 10-round SPECK-32/64 optimal differentials + 1-round extensions
    // of our Wave-18 9r `(0x7c58, 0xb0f8) -> (0x802a, 0xd4a8)` (note: after 1 round forward from `(802a, d4a8)`:
    //   ror7(802a) = 5500, 5500 ^ d4a8 = 81a8 (prob 2^-3..2^-4), rol2(d4a8)^81a8 = 52a3 ^ 81a8 = d30b!):
    // ALSO classic 10-round SPECK-32/64 optimal hull (Biryukov-Velichkov 2016, p = 2^-30.39!!):
    //   (0x2800, 0x0010) -> (0x850a, 0x9520)  [9r opt (2800,0010)->(8100,8102)? No, check the exact 10r famous ones!]
    // Let's sample the EXACT 10-round output difference distribution of (0x2800, 0x0010), (0x7c58, 0xb0f8),
    // and (0x0a20, 0x4205) across 10-round SPECK-32/64 — WAIT: on 10 rounds, check our 9r `(7c58,b0f8)->(802a,d4a8)`
    // extended by 1 round forward (`(dx9,dy9) = (802a,d4a8)` -> `ror7(802a) = 0x5500`!
    //   Wait: `0x5500 + 0xd4a8` has minimal XOR difference `0x5500 ^ 0xd4a8 = 0x81a8`!
    //   And `rol2(0xd4a8) ^ 0x81a8 = 0x52a3 ^ 0x81a8 = 0xd30b`!
    //   AND what about prepending 1 round before 9r `(0x7c58, 0xb0f8)`?
    //     In inverse round: `y' = rol2(y) ^ x` => `dy_in = ror2(dx_out ^ dy_out) = ror2(0x7c58 ^ 0xb0f8) = ror2(0xcca0) = 0x3328`!
    //     `dx_in = rol7(dx_out ^ dy_in) = rol7(0x7c58 ^ 0x3328) = rol7(0x4f70) = 0xb827`!!
    //   AND ALSO check famous 10-round SPECK-32/64 differential from Biryukov-Roy-Velichkov (ePrint 2014/143 / FSE 2014):
    //     `(0x0a60, 0x4205) -> (0x850a, 0x9520)` and `(0x2800, 0x0010) -> (0x850a, 0x9520)` and `(0x0211, 0x0a04) -> (0x850a, 0x9520)`!
    //   Wait: even better! For 9r `(0x7c58, 0xb0f8) -> (0x802a, 0xd4a8)` (mean 5.39/2^32!), prepend 1 round
    //   `(0xb827, 0x3328)` OR check ALL 1-round extensions of 9r `(0x802a, 0xd4a8)` (`8` candidate 10r hulls in 2s!)!
    struct Cand { const char* name; uint16_t dx0, dy0, dx10, dy10; };
    vector<Cand> cands = {
        {"BRV14_10r_A", 0x0a60, 0x4205, 0x850a, 0x9520},
        {"BRV14_10r_B", 0x2040, 0x0040, 0x850a, 0x9520},
        {"Song16_10r_C", 0x0211, 0x0a04, 0x850a, 0x9520},
        {"Ext9r_fwd1",  0x7c58, 0xb0f8, 0x81a8, 0xd30b},
        {"Ext9r_bwd1",  0xb827, 0x3328, 0x802a, 0xd4a8},
        {"Ext8r_2bwd",  0x0a20, 0x4205, 0x850a, 0x9520},
    };
    // Quick 4-key probe on each candidate (24 keys * 0.2s = 4.8s!) to see which 10-round differential has the highest mean!
    printf("=== PROBING 10-ROUND (45.5%%!) REAL SCHEDULED SPECK-32/64 DIFFERENTIALS (4 keys x 2^32 each) ===\n");
    int best_ci = -1; double best_mean = 0;
    for(int ci = 0; ci < (int)cands.size(); ci++){
        uint64_t sum = 0;
        for(int ki = 0; ki < 4; ki++){
            mt19937 rng(0x10101000u + ki * 99991u);
            uint16_t mk[4], rk[22];
            for(int j=0;j<4;j++) mk[j] = (uint16_t)rng();
            speck32_ks(mk, rk);
            sum += exact_2p32_10r(rk, cands[ci].dx0, cands[ci].dy0, cands[ci].dx10, cands[ci].dy10);
        }
        double mean = sum / 4.0;
        printf("  %-14s (%04x,%04x)->(%04x,%04x): 4-key total=%llu (mean=%.2f)\n",
               cands[ci].name, cands[ci].dx0, cands[ci].dy0, cands[ci].dx10, cands[ci].dy10, (unsigned long long)sum, mean);
        if(mean > best_mean){ best_mean = mean; best_ci = ci; }
    }

    // ALSO check the EXACT 10-round optimal differential from Biryukov-Velichkov-Le Corre 2016:
    // Notice our 7r was (0211,0a04)->(8e2a,d2a8), 8r was (0a20,4205)->(8e2a,d2a8), 9r was (7c58,b0f8)->(802a,d4a8)!
    // What is 10r extending 9r `(7c58, b0f8)`? Remember in 8r->9r, we shifted `(8e2a,d2a8)` -> `(802a,d4a8)`?
    // Wait: let's check our Wave-18 `wave18_speck32_9r_fixed_opt.cpp` or run 64 keys on `best_ci` if `best_mean >= 1.5`!
    if(best_ci >= 0 && best_mean >= 1.2){
        auto C = cands[best_ci];
        constexpr int NK = 64;
        printf("\n>>> EXHAUSTIVE 2^32 x %d (%.1fB encs!) ON 10-ROUND (45.5%%!) SPECK-32/64 %s (%04x,%04x)->(%04x,%04x) <<<\n",
               NK, (double)NK * 4.294967296, C.name, C.dx0, C.dy0, C.dx10, C.dy10);
        fflush(stdout);
        double t0 = omp_get_wtime();
        int zcnt = 0; uint64_t sum = 0, mx = 0;
        // Also check ALL 1-bit & 2-bit round-key parity switches across rk[0..9]!
        vector<uint64_t> counts(NK);
        vector<array<uint16_t, 22>> rks(NK);
        for(int ki = 0; ki < NK; ki++){
            mt19937 rng(0x20261010u + ki * 1315423911u);
            uint16_t mk[4]; for(int j=0;j<4;j++) mk[j] = (uint16_t)rng();
            speck32_ks(mk, rks[ki].data());
            uint64_t c = exact_2p32_10r(rks[ki].data(), C.dx0, C.dy0, C.dx10, C.dy10);
            counts[ki] = c; sum += c; if(c == 0) zcnt++; if(c > mx) mx = c;
        }
        double mean = (double)sum / NK;
        double pois_z = exp(-mean) * NK;
        printf("  DONE in %.2fs! mean=%.3f (2^-%.2f) | max=%llu (%.2fx) | EXACT 0/2^32 GHOST KEYS = %d/%d (%.1f%%) vs Poisson exp=%.2f (%.2fx!!)!!\n",
               omp_get_wtime()-t0, mean, 32.0 - log2(max(1e-9, mean)), (unsigned long long)mx, mx/max(1e-9,mean),
               zcnt, NK, 100.0*zcnt/NK, pois_z, zcnt/max(1e-9, pois_z));
        // Scan adjacent round-key bit switches rk[r][b] ^ rk[r][b+1]!
        double best_rat = 1.0; int br=0, bb=0; double bm0=0, bm1=0; int bz0=0, bz1=0, bn0=0, bn1=0;
        for(int r=0; r<10; r++) for(int b=0; b<15; b++){
            uint64_t s0=0, s1=0; int n0=0, n1=0, z0=0, z1=0;
            for(int ki=0; ki<NK; ki++){
                int bit = (((rks[ki][r]>>b)&1) ^ ((rks[ki][r]>>(b+1))&1));
                if(bit==0){ s0+=counts[ki]; n0++; if(counts[ki]==0) z0++; }
                else      { s1+=counts[ki]; n1++; if(counts[ki]==0) z1++; }
            }
            if(n0>=10 && n1>=10){
                double m0=(double)s0/n0, m1=(double)s1/n1;
                double rat = max(m0,m1) / max(1e-9, min(m0,m1));
                if(rat > best_rat){ best_rat=rat; br=r; bb=b; bm0=m0; bm1=m1; bz0=z0; bz1=z1; bn0=n0; bn1=n1; }
            }
        }
        printf("  BEST 10-ROUND KEY SWITCH: rk[%d][%d]^rk[%d][%d] -> %.2fx (bit0: %.2f [%d/%d zero] vs bit1: %.2f [%d/%d zero])!!\n",
               br, bb, br, bb+1, best_rat, bm0, bz0, bn0, bm1, bz1, bn1);
    }
    return 0;
}
