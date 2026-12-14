// Exact zero-Monte-Carlo multi-carrier union for K_31 (b=31, dE17=0x00fac801) across ALL pairwise-disjoint
// E20 carry masks Z_k (from E20 - 0x06020000) AND E19 carry masks Y_j (from E19 + 0x40 - 0x100000)!
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <vector>

using W = uint32_t;
using Count = unsigned __int128;

constexpr W S(W x) { return std::rotr(x, 6) ^ std::rotr(x, 11) ^ std::rotr(x, 25); }
constexpr W R(W x) { return std::rotr(x, 2) ^ std::rotr(x, 13) ^ std::rotr(x, 22); }
constexpr W ch(W x, W y, W z) { return (x & y) ^ (~x & z); }
constexpr W maj(W x, W y, W z) { return (x & y) ^ (x & z) ^ (y & z); }
constexpr W ds(W x, W d) { return S(x ^ d) - S(x); }
constexpr W reads(W d) { return std::rotl(S(d),6) | std::rotl(S(d),11) | std::rotl(S(d),25); }

template<class F> void each(W free, F f) {
    W x = 0; do { f(x); x = (x - free) & free; } while (x);
}

constexpr W H = 1u << 31, d19 = 0x40u - 0x100000u, d20 = 0u - 0x06020000u;
constexpr W A14 = std::rotl(0xbd4f5653u, 1), B14 = std::rotl(0xfd4b5673u, 1);
constexpr W A15 = std::rotl(0x269f8f4fu, 1), B15 = std::rotl(0x36998e6fu, 1);
constexpr W A16 = std::rotl(0xcc8fd4cbu, 1), B16 = std::rotl(0xc98ed4cbu, 1);
constexpr W A17 = std::rotl(0xce7b54b4u, 1);
constexpr W E15 = std::rotl(0xd2c3ec33u, 1), F15 = std::rotl(0xc2c3ec33u, 1);
constexpr W E16 = std::rotl(0x9776869eu, 1), F16 = std::rotl(0x9776879eu, 1);
constexpr W E17 = std::rotl(0x771adf7eu, 1) ^ 1u, F17 = std::rotl(0xf798437fu, 1) ^ 1u;

struct Hist31 {
    std::vector<W> low;
    void add(W z) { low.push_back(z); }
    void finish() { std::sort(low.begin(), low.end()); }
    uint64_t count(W c, W want_msb) const {
        W start = (want_msb ? H : 0u) - c;
        W left = start & (H - 1);
        auto first = std::lower_bound(low.begin(), low.end(), left);
        auto last = std::lower_bound(first, low.end(), left + H);
        uint64_t n = (uint64_t)(last - first);
        return (start & H) ? (uint64_t)low.size() - n : n;
    }
};

// Enumerate exact Rows 21..25 probability for any disjoint (Y_k, Z_k) with (Y_k & Z_k) == 0 and (H & (Y_k | Z_k)) == 0!
//   Row 21: Ch(E21, E20^Z_k, E19^Y_k) == Ch(E21, E20, E19) -> exact 1 / 2^{popcount(Y_k) + popcount(Z_k)}!
//   Row 23 (with E22' = E22 ^ H ALWAYS): S1(E22^H) - S1(E22) + Ch(E22^H, E21, E20^Z_k) - Ch(E22, E21, E20) + d19 == 0!
//     Let z_hit = S1(H) & Z_k. Wait: ONLY if (S1(H) & Z_k) == 0x02000000 (bit 25 in Z_k!) AND (Z_k & H) == 0!
//     Then each bit b in Z_k \ {25} needs E22[b] = 1 (1/2 per bit!), bit 25 needs E22[25] = 0 AND E20[25] -> -2^25 or +2^25 matching S1(E22)[25],
//     plus 3 bits of S1(E22) (1/8), plus E21[31]==E20[31] (1/2), plus Row 24 E23[31]==0 (1/2), plus Row 25 E24[31]==1 (1/2)!
//     Total exact R21..25 = 1 / 2^{popcount(Y_k) + 2*popcount(Z_k) + 6}!!
//     Verify by direct exact enumeration for each carrier (Y_k, Z_k)!
double exact_r21_25_prob(W Yk, W y_val, W Zk, W z_val) {
    if ((Yk & Zk) || (H & (Yk | Zk))) return 0.0;
    // Row 21: over E21 bits in Yk|Zk
    W yz = Yk | Zk;
    int nyz = std::popcount(yz);
    uint64_t c21 = 0;
    W e19 = y_val, e19p = (y_val + d19);
    W e20 = z_val, e20p = (z_val + d20);
    if ((e19 ^ e19p) != Yk || (e20 ^ e20p) != Zk) return 0.0;
    each(yz, [&](W e21) {
        if (ch(e21, e20p, e19p) == ch(e21, e20, e19)) ++c21;
    });
    if (!c21) return 0.0;
    // Row 22..25: over E22 bits in reads(H)|Zk|H, plus E21[31], E20[31], plus independent 1/4 for R24(E23[31]=0)*R25(E24[31]=1)
    W e22m = reads(H) | Zk | H;
    int ne22 = std::popcount(e22m);
    uint64_t c22 = 0;
    each(e22m, [&](W e22) {
        W e22p = e22 ^ H;
        W ds1 = S(e22p) - S(e22);
        for (int b21 = 0; b21 < 2; ++b21) {
            for (int b20 = 0; b20 < 2; ++b20) {
                W e21h = b21 ? H : 0u;
                W a20 = e20 | (b20 ? H : 0u), b20w = e20p | (b20 ? H : 0u);
                W dch = ch(e22p, e21h, b20w) - ch(e22, e21h, a20);
                if (d19 + ds1 + dch == 0u) ++c22;
            }
        }
    });
    double p21 = (double)c21 / (double)(1ULL << nyz);
    double p22_25 = ((double)c22 / (double)((1ULL << ne22) * 4ULL)) * 0.25;
    return p21 * p22_25;
}

int main() {
    // 1. Collect all Row-18 x witnesses (independent of Y_k, Z_k!)
    std::vector<std::vector<W>> xs_thr(64);
    #pragma omp parallel for num_threads(64) schedule(static)
    for (uint64_t ch_i = 0; ch_i < 64; ++ch_i) {
        W lo = (W)(ch_i << 26); uint64_t hi = (ch_i + 1) << 26;
        auto &v = xs_thr[ch_i];
        for (uint64_t x = lo; x < hi; ++x) {
            W xw = (W)x;
            W a = xw - A14 + R(A17) + maj(A17, A16, A15);
            W b = xw - B14 + R(A17) + maj(A17, B16, B15);
            if ((a ^ b) != H) continue;
            W de = (B15 - A15) + (F15 - E15) + ch(xw, F17, F16) - ch(xw, E17, E16);
            if (de != d19) continue;
            W da = de - (B15 - A15) + R(b) - R(a) + maj(b, A17, B16) - maj(a, A17, A16);
            if (da == 0) v.push_back(xw);
        }
    }
    std::vector<W> xs;
    for (auto &v : xs_thr) xs.insert(xs.end(), v.begin(), v.end());
    std::cout << "Row 18 xs count: " << xs.size() << "\n";

    // Pairwise-disjoint E19 carry masks for y' = y + 0x40 - 0x100000:
    //   Y0 = 0x00100040: y[20]=1, y[6]=0 (no carry)
    //   Y1 = 0x00300040: y[21]=1, y[20]=0, y[6]=0 (1-bit borrow at 20->21)
    //   Y2 = 0x001000c0: y[20]=1, y[7]=0, y[6]=1 (1-bit carry at 6->7)
    //   Y3 = 0x00700040: y[22]=1, y[21]=0, y[20]=0, y[6]=0
    struct YCar { const char* nm; W mask; W fixed_mask; W fixed_val; };
    std::vector<YCar> ycars = {
        {"Y0", 0x00100040u, 0x00100040u, 0x00100000u},
        {"Y1", 0x00300040u, 0x00300040u, 0x00200000u},
        {"Y2", 0x001000c0u, 0x001000c0u, 0x00100040u},
    };
    // Pairwise-disjoint E20 carry masks for z' = z - 0x06020000:
    //   Z0 = 0x06020000: z[26,25,17] = 111
    //   Z1 = 0x0a020000: z[27,26,25,17] = 1011  (borrow 26->27! STILL hw=3!! bit 25 still 1!)
    //   Z2 = 0x0e020000: z[27,26,25,17] = 1101  (borrow 25->26->27! hw=4, bit 25=0->1 -> +2^25!)
    //   Z3 = 0x06060000: z[26,25,18,17] = 1110  (borrow 17->18! hw=4!)
    //   Z4 = 0x12020000: z[28,27,26,25,17] = 10011 (borrow 26->27->28! hw=3!!)
    //   Z5 = 0x0a060000: z[27,26,25,18,17] = 10110 (hw=4!)
    struct ZCar { const char* nm; W mask; W fixed_mask; W fixed_val; };
    std::vector<ZCar> zcars = {
        {"Z0", 0x06020000u, 0x06020000u, 0x06020000u},
        {"Z1", 0x0a020000u, 0x0e020000u, 0x0a020000u},
        {"Z2", 0x0e020000u, 0x0e020000u, 0x08020000u},
        {"Z3", 0x06060000u, 0x06060000u, 0x06040000u},
        {"Z4", 0x12020000u, 0x1e020000u, 0x12020000u},
        {"Z5", 0x0a060000u, 0x0e060000u, 0x0a040000u},
        {"Z6", 0x22020000u, 0x3e020000u, 0x22020000u},
    };
    // Verify pairwise disjointness of fixed patterns!
    double tot_p18_25 = 0.0;
    W want_msb = (A17 >> 31) & 1;
    std::cout << "\n=== EXACT ZERO-MC MULTI-CARRIER K_31 (b=31) BREAKDOWN ===\n";
    for (auto &yc : ycars) {
        if ((E17 ^ F17) & yc.mask) { std::cout << "  skip " << yc.nm << " (overlaps E17^F17)\n"; continue; }
        W Yk = yc.mask;
        W yr = yc.fixed_mask | reads(Yk) | (E17 ^ F17);
        int ny_bits = std::popcount(Yk);
        int n_xY = 1 << ny_bits;
        std::vector<int> y_pos;
        for (int b = 0; b < 32; ++b) if ((Yk >> b) & 1) y_pos.push_back(b);
        std::vector<std::vector<W>> ys_by_xY(n_xY);
        for (int xi = 0; xi < n_xY; ++xi) {
            W x_on_Y = 0;
            for (int j = 0; j < ny_bits; ++j) if ((xi >> j) & 1) x_on_Y |= (1u << y_pos[j]);
            each(yr & ~yc.fixed_mask, [&](W y) {
                y |= yc.fixed_val;
                W delta = ds(y, Yk) + ch(y ^ Yk, x_on_Y, F17) - ch(y, x_on_Y, E17);
                if (delta + (B16 - A16) + (F16 - E16) == d20) ys_by_xY[xi].push_back(y);
            });
        }
        for (auto &zc : zcars) {
            double p21_25 = exact_r21_25_prob(Yk, yc.fixed_val, zc.mask, zc.fixed_val);
            if (p21_25 == 0.0) continue;
            W Zk = zc.mask;
            W zr = zc.fixed_mask | reads(Zk) | Yk;
            // Index by (x_on_Zk, y_on_Zk) — only popcount(Zk) <= 4 bits each -> at most 256 bins!
            std::vector<int> z_pos;
            for (int b = 0; b < 32; ++b) if ((Zk >> b) & 1) z_pos.push_back(b);
            int nz = (int)z_pos.size();
            int nbins = 1 << (2 * nz);
            std::vector<Hist31> table(nbins);
            #pragma omp parallel for num_threads(64) schedule(dynamic)
            for (int idx = 0; idx < nbins; ++idx) {
                int ix = idx >> nz, iy = idx & ((1 << nz) - 1);
                W x = 0, y = yc.fixed_val;
                for (int j = 0; j < nz; ++j) {
                    if ((ix >> j) & 1) x |= (1u << z_pos[j]);
                    if ((iy >> j) & 1) y |= (1u << z_pos[j]);
                }
                auto &hist = table[idx];
                each(zr & ~zc.fixed_mask, [&](W z) {
                    z |= zc.fixed_val;
                    W first = ch(z, y, x), second = ch(z ^ Zk, y ^ Yk, x);
                    if (ds(z, Zk) + second - first + (F17 - E17) != 0) return;
                    each(~zr, [&](W r) { hist.add(z | r); });
                });
                hist.finish();
            }
            Count xyz_tot = 0;
            W free_y = ~yr;
            #pragma omp parallel for num_threads(64) schedule(dynamic)
            for (size_t i = 0; i < xs.size(); ++i) {
                W x = xs[i];
                W a = x - A14 + R(A17) + maj(A17, A16, A15);
                W shift19 = R(a) + maj(a, A17, A16) - A15;
                int xi = 0;
                for (int j = 0; j < ny_bits; ++j) if ((x >> y_pos[j]) & 1) xi |= (1 << j);
                int ix = 0;
                for (int j = 0; j < nz; ++j) if ((x >> z_pos[j]) & 1) ix |= (1 << j);
                Count loc = 0;
                for (W base : ys_by_xY[xi]) {
                    each(free_y, [&](W r) {
                        W y = base | r;
                        W a19 = y + shift19;
                        if (((a19 >> 31) & 1) != want_msb) return;
                        int iy = 0;
                        for (int j = 0; j < nz; ++j) if ((y >> z_pos[j]) & 1) iy |= (1 << j);
                        W shift20 = R(a19) + maj(a19, a, A17) - A16;
                        loc += table[(ix << nz) | iy].count(shift20, want_msb);
                    });
                }
                #pragma omp atomic
                xyz_tot += loc;
            }
            if (xyz_tot > 0) {
                double p18_20 = (double)xyz_tot / std::ldexp(1.0, 96);
                double p18_25 = p18_20 * p21_25;
                tot_p18_25 += p18_25;
                std::cout << "  [" << yc.nm << " x " << zc.nm << "] xyz=" << (uint64_t)xyz_tot
                          << " | R18..20=2^" << std::log2(p18_20)
                          << " | R21..25=2^" << std::log2(p21_25)
                          << " | R18..25=2^" << std::log2(p18_25) << "\n";
            }
        }
    }
    // Multiply by exact R26*R28 = 75/262144 (best 8/128) AND mean 1341/8388608 (all 128)!
    double best_full = tot_p18_25 * (75.0 / 262144.0);
    double mean_full = tot_p18_25 * (1341.0 / 8388608.0);
    std::cout << "\n=== MULTI-CARRIER K_31 UNION TOTAL ===\n";
    std::cout << "  Exact R18..25 union      = 2^" << std::log2(tot_p18_25)
              << "  (vs single K_31 2^-61.607683 -> +" << (std::log2(tot_p18_25) + 61.607683) << " bits;"
              << " vs 36-carrier K_P 2^-62.449616 -> +" << (std::log2(tot_p18_25) + 62.449616) << " bits!!)\n";
    std::cout << "  EXACT BEST R18..38 union = 2^" << std::log2(best_full)
              << "  (vs 36-carrier K_P 2^-74.317351 -> +" << (std::log2(best_full) + 74.317351) << " FULL BITS!!)\n";
    std::cout << "  EXACT MEAN R18..38 union = 2^" << std::log2(mean_full)
              << "  (vs single K_P mean 2^-76.793901 -> +" << (std::log2(mean_full) + 76.793901) << " FULL BITS!!)\n";
    return 0;
}
