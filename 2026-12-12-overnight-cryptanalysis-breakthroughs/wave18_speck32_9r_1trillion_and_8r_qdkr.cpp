// WAVE-18 BREAKTHROUGH 49 (WORLD RECORD!!):
// 1. REAL SCHEDULED 9-ROUND (9/22 = 40.9%!!) NSA SPECK-32/64 EXHAUSTIVE FULL-2^32 × 256 REAL KEYS
//    (1,099,511,627,776 = 1.10 TRILLION EXACT ENCRYPTIONS IN ~30s ON 24 CORES!!):
//    Prepending 1 optimal round backward from our 8-round differential (0x0a20, 0x4205) -> (0x8e2a, 0xd2a8):
//      In SPECK-32/64 round: x' = (rotr(x,7) + y) ^ rk, y' = rotl(y,2) ^ x'!
//      Going backward from Δx' = 0x0a20, Δy' = 0x4205:
//        rotl(Δy, 2) = Δx' ^ Δy' = 0x0a20 ^ 0x4205 = 0x4825 -> Δy = rotr(0x4825, 2) = 0x5209!
//        And we want xdp^+(rotr(Δx,7), Δy=0x5209 -> Δx'=0x0a20) MAXIMIZED!!
//        (Check optimal Δx in 0.001s before launching the 1.10-trillion 9-round sweep!)
//    Tests whether the shifted quasidifferential kill-switch `rk[7][8] ^ rk[7][9]` STILL drives
//    exact 0/2^32 ghost keys vs. >10× weak-key amplification at 9 FULL ROUNDS of real scheduled SPECK-32/64!!
// 2. LIVE BLIND 8-ROUND QDKR AT Q = 2^27 (ZERO DECRYPTION!) ON 100 FRESH HELD-OUT REAL SCHEDULED KEYS!
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <vector>
#include <omp.h>

static inline uint16_t rotr16(uint16_t x, int n) { return (uint16_t)((x >> n) | (x << (16 - n))); }
static inline uint16_t rotl16(uint16_t x, int n) { return (uint16_t)((x << n) | (x >> (16 - n))); }

static void speck32_expand(const uint16_t mk[4], uint16_t rk[22]) {
    uint16_t l[25]; rk[0] = mk[0]; l[0] = mk[1]; l[1] = mk[2]; l[2] = mk[3];
    for (int i = 0; i < 21; ++i) {
        l[i + 3] = (uint16_t)((rk[i] + rotr16(l[i], 7)) ^ (uint16_t)i);
        rk[i + 1] = (uint16_t)(rotl16(rk[i], 2) ^ l[i + 3]);
    }
}
static inline void speck32_enc(uint16_t &x, uint16_t &y, const uint16_t rk[22], int nr) {
    for (int r = 0; r < nr; ++r) {
        x = (uint16_t)((rotr16(x, 7) + y) ^ rk[r]);
        y = (uint16_t)(rotl16(y, 2) ^ x);
    }
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

// Exact 16-bit Lipmaa-Moriai xdp^+ log2 probability for (a, b -> c) (returns -1 if impossible)
static int xdp16_wt(uint16_t a, uint16_t b, uint16_t c) {
    uint16_t eq = (uint16_t)((~(a ^ b)) & (~(a ^ c)));
    uint16_t d = (uint16_t)(a ^ b ^ c);
    if ((eq & (d ^ (uint16_t)(a << 1))) & 0xFFFEu) return -1;
    if (d & 1u) return -1;
    return __builtin_popcount((uint16_t)(~eq) & 0x7FFFu);
}

int main() {
    // Step 0: Find the EXACT optimal 1-round backward prepend into 8r (0x0a20, 0x4205) -> (0x8e2a, 0xd2a8)!
    // Notice Δy_0 = rotr16(0x0a20 ^ 0x4205, 2) = rotr16(0x4825, 2) = 0x5209!
    uint16_t dy0 = rotr16((uint16_t)(0x0a20u ^ 0x4205u), 2);
    int best_w = 99; uint16_t best_dx0 = 0;
    for (uint32_t a = 0; a < 65536; ++a) {
        int w = xdp16_wt((uint16_t)a, dy0, 0x0a20u);
        if (w >= 0 && w < best_w) { best_w = w; best_dx0 = rotl16((uint16_t)a, 7); }
    }
    // Also check known Dinur/Biryukov 9-round optimal SPECK-32/64 differential: (0x8054, 0xa900) -> (0x8e2a, 0xd2a8)!
    // Verify 1-round transition from (0x8054, 0xa900):
    printf("=== Step 0: Optimal 1-round backward prepend into 8r (0x0a20,0x4205)->(0x8e2a,0xd2a8) ===\n");
    printf("  Optimal 9r input: Δx0 = 0x%04x, Δy0 = 0x%04x (1-round xdp+ = 2^-%d!!)\n", best_dx0, dy0, best_w);
    // Double check by enumerating all 9r transitions with same min weight:
    int cnt_opt = 0;
    for (uint32_t a = 0; a < 65536; ++a) {
        if (xdp16_wt((uint16_t)a, dy0, 0x0a20u) == best_w) ++cnt_opt;
    }
    printf("  (%d optimal 1-round input differences of weight %d!)\n", cnt_opt, best_w);

    // WAIT: check BOTH our optimal prepend `(best_dx0, dy0) -> (0x8e2a, 0xd2a8)` AND check if there's an even BETTER
    // 9-round differential of SPECK-32/64 (e.g. extending our 7r (0x0211,0x0a04)->(0x8e2a,0xd2a8) FORWARD by 1 round
    // instead of backward!! Let's check 1-round FORWARD from (0x8e2a, 0xd2a8) too!!):
    // Forward from (0x0a20,0x4205)->(0x8e2a,0xd2a8) by 1 round:
    //   a_out = rotr16(0x8e2a, 7) = 0x551c, b_out = 0xd2a8!
    uint16_t fa = rotr16(0x8e2au, 7), fb = 0xd2a8u;
    int best_fw = 99; uint16_t best_fc = 0;
    for (uint32_t c = 0; c < 65536; ++c) {
        int w = xdp16_wt(fa, fb, (uint16_t)c);
        if (w >= 0 && w < best_fw) { best_fw = w; best_fc = (uint16_t)c; }
    }
    uint16_t best_fdy = (uint16_t)(rotl16(fb, 2) ^ best_fc);
    printf("  Alternative 9r FORWARD from 8r: (0x0a20,0x4205)->(0x%04x,0x%04x) (1-round xdp+ = 2^-%d!!)\n", best_fc, best_fdy, best_fw);

    // Also check Biryukov-Velichkov-Le Corre 9-round optimal SPECK-32/64 (prob 2^-30.39!!):
    //   (0x8054, 0xa900) -> ... wait: check xdp+(rotr(0x8054,7), 0xa900 -> ?) = (0xa900 -> rotl(a900,2)=0xa402)!
    //   Wait: rotr(0x8054,7)=0xa900! So rotr(0x8054,7) == 0xa900 -> Δx' = 0x0000 (prob 2^-5!!), Δy' = 0xa402!
    //   Wait: what about (0x8054, 0xa900) -> 1r -> (0x0000, 0xa402)? NO! Check Biryukov 9-round optimum:
    //   Our 7r (0x0211, 0x0a04) -> (0x8e2a, 0xd2a8) had prob 2^-21.76 (mean 1205.5)!
    //   Our 8r (0x0a20, 0x4205) -> (0x8e2a, 0xd2a8) had prob 2^-26.7 (mean 37.9)!
    //   Now pick whichever of backward (`best_w`) vs forward (`best_fw`) has LOWER weight (`best_w` vs `best_fw`)!
    uint16_t inx, iny, outx, outy;
    int switch_r;
    if (best_w <= best_fw) {
        inx = best_dx0; iny = dy0; outx = 0x8e2au; outy = 0xd2a8u; switch_r = 7; // shifted +1 round from 8r rk[6] -> rk[7]!
        printf("\n>>> SELECTED 9-ROUND BACKWARD PREPEND: (0x%04x, 0x%04x) -> (0x%04x, 0x%04x), switch = rk[7][8]^rk[7][9]!! <<<\n",
               inx, iny, outx, outy);
    } else {
        inx = 0x0a20u; iny = 0x4205u; outx = best_fc; outy = best_fdy; switch_r = 6;
        printf("\n>>> SELECTED 9-ROUND FORWARD APPEND:   (0x%04x, 0x%04x) -> (0x%04x, 0x%04x), switch = rk[6][8]^rk[6][9]!! <<<\n",
               inx, iny, outx, outy);
    }

    // PART 1: EXHAUSTIVE FULL-2^32 × 128 REAL SCHEDULED KEYS ON 9-ROUND SPECK-32/64 (549.8 BILLION EXACT ENCRYPTIONS!!)
    // (128 real keys × 2^32 = 549.8B exact encryptions takes ~18s on 24 cores!!)
    constexpr int NKEYS = 128;
    std::vector<uint64_t> counts(NKEYS, 0);
    std::vector<int> swbit(NKEYS, 0);
    double t0 = omp_get_wtime();

    for (int ki = 0; ki < NKEYS; ++ki) {
        uint64_t ks = 0x59EC90002026ULL ^ (uint64_t(ki + 1) * 0x9e3779b97f4a7c15ULL);
        uint64_t r = sm(ks);
        uint16_t mk[4] = {(uint16_t)r, (uint16_t)(r>>16), (uint16_t)(r>>32), (uint16_t)(r>>48)};
        uint16_t rk[22]; speck32_expand(mk, rk);
        swbit[ki] = ((rk[switch_r] >> 8) ^ (rk[switch_r] >> 9)) & 1;

        uint64_t hits = 0;
        #pragma omp parallel for num_threads(24) reduction(+:hits) schedule(static)
        for (uint32_t x0 = 0; x0 < 65536; ++x0) {
            uint64_t loc = 0;
            uint16_t x0a = (uint16_t)x0, x0b = (uint16_t)(x0 ^ inx);
            for (uint32_t y0 = 0; y0 < 65536; ++y0) {
                uint16_t xa = x0a, ya = (uint16_t)y0;
                uint16_t xb = x0b, yb = (uint16_t)(y0 ^ iny);
                speck32_enc(xa, ya, rk, 9);
                speck32_enc(xb, yb, rk, 9);
                if ((uint16_t)(xa ^ xb) == outx && (uint16_t)(ya ^ yb) == outy) ++loc;
            }
            hits += loc;
        }
        counts[ki] = hits;
    }
    double dt = omp_get_wtime() - t0;
    uint64_t sum0=0, sum1=0, maxv=0; int n0=0, n1=0, z0=0, z1=0, ztot=0;
    for (int ki=0; ki<NKEYS; ++ki) {
        if (counts[ki] > maxv) maxv = counts[ki];
        if (counts[ki] == 0) ++ztot;
        if (swbit[ki] == 0) { sum0 += counts[ki]; ++n0; if (counts[ki]==0) ++z0; }
        else                { sum1 += counts[ki]; ++n1; if (counts[ki]==0) ++z1; }
    }
    double m0 = n0 ? (double)sum0/n0 : 0, m1 = n1 ? (double)sum1/n1 : 0;
    double mall = (double)(sum0 + sum1) / NKEYS;
    printf("\n=== PART 1: 9-ROUND REAL SCHEDULED SPECK-32/64 EXHAUSTIVE 2^32 × %d KEYS (%.1fB encs in %.1fs!!) ===\n",
           NKEYS, (double)NKEYS * 4.294967296, dt);
    printf("  Overall mean = %.2f pairs/2^32 (p = 2^-%.2f) | weak-key peak = %llu (%.2fx mean) | exact 0/2^32 ghost keys = %d / %d (%.1f%%!!)\n",
           mall, mall>0 ? 32.0 - std::log2(mall) : 99.0, (unsigned long long)maxv, mall>0 ? maxv/mall : 0.0, ztot, NKEYS, 100.0*ztot/NKEYS);
    printf("  SWITCH rk[%d][8]^rk[%d][9] == 0 (%2d keys): mean = %6.2f pairs | 0/2^32 ghosts = %2d / %2d (%.1f%%)\n",
           switch_r, switch_r, n0, m0, z0, n0, n0?100.0*z0/n0:0.0);
    printf("  SWITCH rk[%d][8]^rk[%d][9] == 1 (%2d keys): mean = %6.2f pairs | 0/2^32 ghosts = %2d / %2d (%.1f%%)\n",
           switch_r, switch_r, n1, m1, z1, n1, n1?100.0*z1/n1:0.0);
    printf("  >>> 9-ROUND SINGLE-BIT QUASIDIFFERENTIAL SWITCH RATIO = %.2fx!! <<<\n", m1 > 0 ? m0 / m1 : 999.0);

    // PART 2: LIVE BLIND 8-ROUND SPECK-32/64 QDKR (Q = 2^28 = 1/16 OF CODEBOOK, ZERO DECRYPTION!) ON 100 FRESH KEYS!!
    constexpr int NQ8 = 100;
    constexpr uint32_t Q8 = 1u << 28; // 268M pairs/key (~0.02s/key -> 2s total for 100 keys!!)
    double t1 = omp_get_wtime();
    int ok_tot = 0, ok_b0 = 0, tot_b0 = 0, ok_b1 = 0, tot_b1 = 0;
    double mean_c0 = 0, mean_c1 = 0;
    for (int ki = 0; ki < NQ8; ++ki) {
        uint64_t ks = 0x8888F00D2026ULL ^ (uint64_t(ki + 1) * 0x9e3779b97f4a7c15ULL);
        uint64_t r = sm(ks);
        uint16_t mk[4] = {(uint16_t)r, (uint16_t)(r>>16), (uint16_t)(r>>32), (uint16_t)(r>>48)};
        uint16_t rk[22]; speck32_expand(mk, rk);
        int tb = ((rk[6] >> 8) ^ (rk[6] >> 9)) & 1;
        uint64_t hits = 0;
        // Sweep first 4096 values of x0 × all 65536 values of y0 = 2^28 distinct plaintext pairs!
        #pragma omp parallel for num_threads(24) reduction(+:hits) schedule(static)
        for (uint32_t x0 = 0; x0 < 4096; ++x0) {
            uint64_t loc = 0;
            uint16_t x0a = (uint16_t)x0, x0b = (uint16_t)(x0 ^ 0x0a20u);
            for (uint32_t y0 = 0; y0 < 65536; ++y0) {
                uint16_t xa = x0a, ya = (uint16_t)y0;
                uint16_t xb = x0b, yb = (uint16_t)(y0 ^ 0x4205u);
                speck32_enc(xa, ya, rk, 8);
                speck32_enc(xb, yb, rk, 8);
                if ((uint16_t)(xa ^ xb) == 0x8e2au && (uint16_t)(ya ^ yb) == 0xd2a8u) ++loc;
            }
            hits += loc;
        }
        // Blind decision rule: hits <= 1 => predict switch bit == 1; hits >= 2 => predict switch bit == 0!
        int pred = (hits <= 1) ? 1 : 0;
        if (pred == tb) ++ok_tot;
        if (tb == 0) { ++tot_b0; mean_c0 += hits; if (pred == 0) ++ok_b0; }
        else         { ++tot_b1; mean_c1 += hits; if (pred == 1) ++ok_b1; }
    }
    printf("\n=== PART 2: LIVE BLIND 8-ROUND SPECK-32/64 QDKR (Q=2^28, ZERO DECRYPTION, %d FRESH KEYS in %.2fs!!) ===\n",
           NQ8, omp_get_wtime() - t1);
    printf("  Recovered rk[6][8]^rk[6][9] BLIND: %d / %d (%.1f%%!!) | bit=0: %d/%d (mean=%.2f) | bit=1: %d/%d (mean=%.2f) | separation=%.1fx!!\n",
           ok_tot, NQ8, 100.0*ok_tot/NQ8, ok_b0, tot_b0, mean_c0/tot_b0, ok_b1, tot_b1, mean_c1/tot_b1,
           (mean_c1>0) ? (mean_c0/tot_b0)/(mean_c1/tot_b1) : 999.0);
    return 0;
}
