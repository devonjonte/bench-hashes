#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>
#include <omp.h>

using W = uint32_t;
using Count = unsigned __int128;

constexpr W S(W x) { return std::rotr(x, 6) ^ std::rotr(x, 11) ^ std::rotr(x, 25); }
constexpr W R(W x) { return std::rotr(x, 2) ^ std::rotr(x, 13) ^ std::rotr(x, 22); }
constexpr W ch(W x, W y, W z) { return (x & y) ^ (~x & z); }
constexpr W maj(W x, W y, W z) { return (x & y) ^ (x & z) ^ (y & z); }
constexpr W ds(W x, W d) { return S(x ^ d) - S(x); }
constexpr W reads(W d) { return std::rotl(S(d),6) | std::rotl(S(d),11) | std::rotl(S(d),25); }
template<class F> void each(W free, F f) { W x = 0; do { f(x); x = (x - free) & free; } while (x); }

constexpr W H = 1u << 31, Y = 0x00100040u, Z = 0x06020000u;
constexpr W d19 = 0x40u - 0x100000u, d20 = 0u - Z;

struct Core { W A14, B14, A15, B15, A16, B16, A17, E15, F15, E16, F16, E17, F17; };
struct Hist31 {
    std::vector<W> low;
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

// stride == 1 => 100.000% EXACT zero-MC count; stride == 64 => 64x faster screen!
Count eval_xyz(const Core &c, int stride, uint64_t *out_nxs = nullptr) {
    W rA17 = R(c.A17), mA = maj(c.A17, c.A16, c.A15), mB = maj(c.A17, c.B16, c.B15);
    W offA = rA17 + mA - c.A14, offB = rA17 + mB - c.B14;
    if ((offB - offA) != H) { if (out_nxs) *out_nxs = 0; return 0; }
    W yr = Y | reads(Y) | (c.E17 ^ c.F17);
    W y_free = yr & ~Y;
    std::vector<W> ys_by_xi[4]; size_t ytot = 0;
    for (int xi = 0; xi < 4; ++xi) {
        W xY = ((xi & 1) ? 0x40u : 0u) | ((xi & 2) ? 0x100000u : 0u);
        each(y_free, [&](W y) {
            y |= 0x00100000u;
            W delta = ds(y, Y) + ch(y ^ Y, xY, c.F17) - ch(y, xY, c.E17);
            if (delta + (c.B16 - c.A16) + (c.F16 - c.E16) == d20) { ys_by_xi[xi].push_back(y); ++ytot; }
        });
    }
    if (ytot == 0) { if (out_nxs) *out_nxs = 0; return 0; }

    std::vector<std::vector<W>> xs_thr(64);
    #pragma omp parallel for num_threads(64) schedule(static)
    for (uint64_t ci = 0; ci < 64; ++ci) {
        W lo = (W)(ci << 26); uint64_t hi = (ci + 1) << 26;
        auto &v = xs_thr[ci];
        W dB15 = c.B15 - c.A15, dF15 = c.F15 - c.E15;
        for (uint64_t x = lo; x < hi; ++x) {
            W xw = (W)x;
            W de = dB15 + dF15 + ch(xw, c.F17, c.F16) - ch(xw, c.E17, c.E16);
            if (de != d19) continue;
            W a = xw + offA, b = a ^ H;
            W da = de - dB15 + R(b) - R(a) + maj(b, c.A17, c.B16) - maj(a, c.A17, c.A16);
            if (da == 0) v.push_back(xw);
        }
    }
    std::vector<W> xs;
    for (auto &v : xs_thr) xs.insert(xs.end(), v.begin(), v.end());
    if (out_nxs) *out_nxs = xs.size();
    if (xs.empty()) return 0;

    int z_pos[3] = {17, 25, 26};
    W zr = Z | reads(Z) | Y;
    W z_free = zr & ~Z;
    std::vector<Hist31> table(64);
    #pragma omp parallel for num_threads(64) schedule(dynamic)
    for (int idx = 0; idx < 64; ++idx) {
        int ix = idx >> 3, iy = idx & 7;
        W x = 0, y = 0x00100000u;
        for (int j = 0; j < 3; ++j) {
            if ((ix >> j) & 1) x |= (1u << z_pos[j]);
            if ((iy >> j) & 1) y |= (1u << z_pos[j]);
        }
        auto &hist = table[idx];
        each(z_free, [&](W z) {
            z |= Z;
            if (ds(z, Z) + ch(z ^ Z, y ^ Y, x) - ch(z, y, x) + (c.F17 - c.E17) != 0) return;
            each(~zr, [&](W r) { hist.low.push_back(z | r); });
        });
        hist.finish();
    }

    Count tot = 0;
    W free_y = ~yr;
    W want_msb = (c.A17 >> 31) & 1u;
    #pragma omp parallel for num_threads(64) schedule(dynamic)
    for (size_t i = 0; i < xs.size(); i += (size_t)stride) {
        W x = xs[i];
        W a = x + offA;
        W shift19 = R(a) + maj(a, c.A17, c.A16) - c.A15;
        int xi = (((x >> 6) & 1) | (((x >> 20) & 1) << 1));
        int ix = (((x >> 17) & 1) | (((x >> 25) & 1) << 1) | (((x >> 26) & 1) << 2));
        Count loc = 0;
        for (W base : ys_by_xi[xi]) {
            each(free_y, [&](W r) {
                W y = base | r;
                W a19 = y + shift19;
                if (((a19 >> 31) & 1u) != want_msb) return;
                int iy = (((y >> 17) & 1) | (((y >> 25) & 1) << 1) | (((y >> 26) & 1) << 2));
                W shift20 = R(a19) + maj(a19, a, c.A17) - c.A16;
                loc += table[(ix << 3) | iy].count(shift20, want_msb);
            });
        }
        #pragma omp atomic
        tot += loc;
    }
    return tot * (Count)stride;
}

static double xyz_to_r18_38_log2(Count xyz) {
    if (xyz == 0) return -999.0;
    double p18_20 = (double)xyz / std::ldexp(1.0, 96);
    return std::log2(p18_20 * (1.0 / 16384.0) * (75.0 / 262144.0));
}

int main() {
    Core best = {
        std::rotl(0xbd4f5653u, 1), std::rotl(0xfd4b5673u, 1),
        std::rotl(0x269f8f4fu, 1), std::rotl(0x36998e6fu, 1),
        std::rotl(0xcc8fd4cbu, 1), std::rotl(0xc98ed4cbu, 1),
        std::rotl(0xce7b54b4u, 1),
        std::rotl(0xd2c3ec33u, 1), std::rotl(0xc2c3ec33u, 1),
        std::rotl(0x9776869eu, 1), std::rotl(0x9776879eu, 1),
        std::rotl(0x771adf7eu, 1) ^ 1u, std::rotl(0xf798437fu, 1) ^ 1u
    };
    uint64_t nxs = 0;
    Count best_xyz = eval_xyz(best, 1, &nxs);
    printf("[BASELINE K_31 flip-b0] nxs=%llu EXACT xyz=%llu R18..38=2^%.6f\n",
           (unsigned long long)nxs, (unsigned long long)best_xyz, xyz_to_r18_38_log2(best_xyz));
    fflush(stdout);

    for (int round = 0; round < 6; ++round) {
        double tr = omp_get_wtime();
        struct Cand { std::string nm; int b; Core c; Count est; };
        std::vector<Cand> cands;
        auto add_c = [&](const char *nm, int b, Core cand) {
            if ((cand.B14 - cand.A14) != (best.B14 - best.A14)) return;
            if ((cand.B15 - cand.A15) != (best.B15 - best.A15)) return;
            if ((cand.B16 - cand.A16) != (best.B16 - best.A16)) return;
            if ((cand.F15 - cand.E15) != (best.F15 - best.E15)) return;
            if ((cand.F16 - cand.E16) != (best.F16 - best.E16)) return;
            if ((cand.F17 - cand.E17) != (best.F17 - best.E17)) return;
            Count est = eval_xyz(cand, 64);
            if (est > 0) cands.push_back({nm, b, cand, est});
        };
        for (int b = 0; b < 32; ++b) {
            W m = 1u << b;
            { Core c = best; c.A17 ^= m; add_c("A17", b, c); }
            if (!((best.A16 ^ best.B16) & m)) { Core c = best; c.A16 ^= m; c.B16 ^= m; add_c("A16", b, c); }
            if (!((best.A15 ^ best.B15) & m)) { Core c = best; c.A15 ^= m; c.B15 ^= m; add_c("A15", b, c); }
            if (!((best.A14 ^ best.B14) & m)) { Core c = best; c.A14 ^= m; c.B14 ^= m; add_c("A14", b, c); }
            if (!((best.E17 ^ best.F17) & m)) { Core c = best; c.E17 ^= m; c.F17 ^= m; add_c("E17", b, c); }
            if (!((best.E16 ^ best.F16) & m)) { Core c = best; c.E16 ^= m; c.F16 ^= m; add_c("E16", b, c); }
            if (!((best.E15 ^ best.F15) & m)) { Core c = best; c.E15 ^= m; c.F15 ^= m; add_c("E15", b, c); }
        }
        std::sort(cands.begin(), cands.end(), [](const Cand &a, const Cand &b){ return a.est > b.est; });
        int ntop = std::min((int)cands.size(), 6);
        int improved = 0;
        Core next_best = best; Count next_xyz = best_xyz; std::string win_nm; int win_b = -1;
        for (int i = 0; i < ntop; ++i) {
            Count ex = eval_xyz(cands[i].c, 1);
            if (ex > next_xyz) { next_xyz = ex; next_best = cands[i].c; win_nm = cands[i].nm; win_b = cands[i].b; improved = 1; }
        }
        printf("[ROUND %d in %.2fs] nonzero=%zu top1_est=%llu", round, omp_get_wtime()-tr, cands.size(),
               cands.empty() ? 0ULL : (unsigned long long)cands[0].est);
        if (!improved) { printf(" -> CONVERGED at local optimum!\n"); break; }
        double gain = xyz_to_r18_38_log2(next_xyz) - xyz_to_r18_38_log2(best_xyz);
        best = next_best; best_xyz = next_xyz;
        printf(" | EXACT WIN: flip %s.b%d -> xyz=%llu R18..38=2^%.6f (+%.6f bits!!)\n",
               win_nm.c_str(), win_b, (unsigned long long)best_xyz, xyz_to_r18_38_log2(best_xyz), gain);
        fflush(stdout);
    }
    printf("\n=== FINAL HILL-CLIMBED K_31* CORE ===\n");
    printf("  A14=%#010x B14=%#010x\n  A15=%#010x B15=%#010x\n  A16=%#010x B16=%#010x\n  A17=%#010x\n",
           best.A14, best.B14, best.A15, best.B15, best.A16, best.B16, best.A17);
    printf("  E15=%#010x F15=%#010x\n  E16=%#010x F16=%#010x\n  E17=%#010x F17=%#010x\n",
           best.E15, best.F15, best.E16, best.F16, best.E17, best.F17);
    printf("  EXACT single-carrier xyz = %llu -> R18..38 = 2^%.6f (vs K_P 2^-74.437758 -> +%.6f bits!!)\n",
           (unsigned long long)best_xyz, xyz_to_r18_38_log2(best_xyz), xyz_to_r18_38_log2(best_xyz) + 74.437758);
    return 0;
}
