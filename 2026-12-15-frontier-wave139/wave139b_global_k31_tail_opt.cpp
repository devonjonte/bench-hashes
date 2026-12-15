#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <unordered_map>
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

constexpr W H = 1u << 31, Y = 0x00100040u, Z = 0x06020000u, d19 = 0x40u - 0x100000u, d20 = 0u - Z;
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

// Minimal NAF (signed weight) of 32-bit unsigned delta
static int naf_w(W d, W &best_e, W &best_f) {
    // Standard NAF representation of d mod 2^32 (and -d)
    int best = 99; best_e = 0; best_f = d;
    // Try both standard non-adjacent forms via DP
    int dp[33][2], par[33][2], dig[33][2];
    for (int i=0;i<=32;++i) dp[i][0]=dp[i][1]=99;
    dp[0][0] = 0;
    for (int i=0;i<32;++i) {
        int bi = (d >> i) & 1;
        for (int cin = 0; cin < 2; ++cin) if (dp[i][cin] < 99) {
            for (int s : {0, 1, -1}) {
                // F_i - E_i = s, want bi + cin_prev? Actually E + d = F => bi + s_neg + cin = s_pos + 2*cout
                // Simpler: F - E == d (mod 2^32): bit i of (E + d):
                // Let e_i, f_i in {0,1} with e_i != f_i => s = f_i - e_i in {1, -1}, or e_i=f_i=0 => s=0!
                int e_i = (s == -1) ? 1 : 0;
                int f_i = (s == 1) ? 1 : 0;
                int sum = e_i + bi + cin;
                if ((sum & 1) == f_i) {
                    int cout = sum >> 1;
                    int nc = dp[i][cin] + (s != 0 ? 1 : 0);
                    if (nc < dp[i+1][cout]) { dp[i+1][cout] = nc; par[i+1][cout] = cin; dig[i+1][cout] = s; }
                }
            }
        }
    }
    int c_end = (dp[32][0] <= dp[32][1]) ? 0 : 1;
    best = dp[32][c_end];
    W e = 0, f = 0;
    for (int i = 32; i >= 1; --i) {
        int s = dig[i][c_end];
        if (s == -1) e |= (1u << (i - 1));
        if (s == 1)  f |= (1u << (i - 1));
        c_end = par[i][c_end];
    }
    best_e = e; best_f = f;
    return best;
}

static Count eval_exact(const Core &c, int stride) {
    W rA17 = R(c.A17), mA = maj(c.A17, c.A16, c.A15), mB = maj(c.A17, c.B16, c.B15);
    W offA = rA17 + mA - c.A14, offB = rA17 + mB - c.B14;
    if ((offB - offA) != H) return 0;
    W yr = Y | reads(Y) | (c.E17 ^ c.F17);
    W y_free = yr & ~Y;
    std::vector<W> ys_by_xi[4]; size_t ytot = 0;
    for (int xi = 0; xi < 4; ++xi) {
        W xY = ((xi & 1) ? 0x40u : 0u) | ((xi & 2) ? 0x100000u : 0u);
        each(y_free, [&](W y) {
            y |= 0x00100000u;
            if (ds(y, Y) + ch(y ^ Y, xY, c.F17) - ch(y, xY, c.E17) + (c.B16 - c.A16) + (c.F16 - c.E16) == d20) {
                ys_by_xi[xi].push_back(y); ++ytot;
            }
        });
    }
    if (!ytot) return 0;
    int z_pos[3] = {17, 25, 26};
    W zr = Z | reads(Z) | Y;
    W z_free = zr & ~Z;
    std::vector<Hist31> table(64);
    uint64_t ztot = 0;
    #pragma omp parallel for num_threads(64) reduction(+:ztot) schedule(dynamic)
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
        ztot += hist.low.size();
    }
    if (!ztot) return 0;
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
            if (de - dB15 + R(b) - R(a) + maj(b, c.A17, c.B16) - maj(a, c.A17, c.A16) == 0) v.push_back(xw);
        }
    }
    std::vector<W> xs;
    for (auto &v : xs_thr) xs.insert(xs.end(), v.begin(), v.end());
    if (xs.empty()) return 0;
    Count tot = 0; W free_y = ~yr; W want_msb = (c.A17 >> 31) & 1u;
    #pragma omp parallel for num_threads(64) schedule(dynamic)
    for (size_t i = 0; i < xs.size(); i += (size_t)stride) {
        W x = xs[i], a = x + offA;
        W shift19 = R(a) + maj(a, c.A17, c.A16) - c.A15;
        int xi = (((x >> 6) & 1) | (((x >> 20) & 1) << 1));
        int ix = (((x >> 17) & 1) | (((x >> 25) & 1) << 1) | (((x >> 26) & 1) << 2));
        Count loc = 0;
        for (W base : ys_by_xi[xi]) {
            each(free_y, [&](W r) {
                W y = base | r, a19 = y + shift19;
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

static double to_r18_38(Count xyz) {
    if (!xyz) return -999.0;
    return std::log2(((double)xyz / std::ldexp(1.0, 96)) * (1.0 / 16384.0) * (75.0 / 262144.0));
}

int main() {
    // 1. Enumerate ALL reachable Row-20 D = F17 - E17 and rank by (Row20_mult / 2^(2 * naf_w(D)))!
    W zr = Z | reads(Z) | Y;
    std::unordered_map<W, uint64_t> d_counts;
    int z_pos[3] = {17, 25, 26};
    for (int idx = 0; idx < 64; ++idx) {
        int ix = idx >> 3, iy = idx & 7;
        W x = 0, y = 0x00100000u;
        for (int j = 0; j < 3; ++j) {
            if ((ix >> j) & 1) x |= (1u << z_pos[j]);
            if ((iy >> j) & 1) y |= (1u << z_pos[j]);
        }
        each(zr & ~Z, [&](W z) {
            z |= Z;
            W D = 0u - (ds(z, Z) + ch(z ^ Z, y ^ Y, x) - ch(z, y, x));
            d_counts[D] += 1;
        });
    }
    struct CandD { double score; uint64_t mult; int nw; W D, e17, f17; };
    std::vector<CandD> list;
    for (auto &kv : d_counts) {
        W e, f; int nw = naf_w(kv.first, e, f);
        // Require (e ^ f) disjoint from Y = 0x00100040 so Row-19 doesn't collide with Y!
        if ((e ^ f) & Y) continue;
        double sc = std::log2((double)kv.second) - 2.0 * nw;
        list.push_back({sc, kv.second, nw, kv.first, e, f});
    }
    std::sort(list.begin(), list.end(), [](const CandD &a, const CandD &b){ return a.score > b.score; });
    printf("Top 15 Row-20 ΔE17 candidates ranked by log2(mult) - 2*naf_w(D) (disjoint from Y):\n");
    for (int i = 0; i < 15 && i < (int)list.size(); ++i)
        printf("  #%2d: D=%#010x naf=%d mult=%3llu sc=%6.2f e17=%#010x f17=%#010x xor=%#010x\n",
               i, list[i].D, list[i].nw, (unsigned long long)list[i].mult, list[i].score,
               list[i].e17, list[i].f17, list[i].e17 ^ list[i].f17);

    // 2. For the TOP 12 candidates, pick optimal (F16 - E16) for Row 19 (mode of -(ds(y,Y) + ΔCh + B16 - A16) + d20)
    //    AND optimal (F15 - E15) for Row 18, keeping E16 == F16 (0 diff!) when possible or minimal NAF!
    Core base = {
        std::rotl(0xbd4f5653u,1)^(1u<<15), std::rotl(0xfd4b5673u,1)^(1u<<15),
        std::rotl(0x269f8f4fu,1),          std::rotl(0x36998e6fu,1),
        std::rotl(0xcc8fd4cbu,1)^(1u<<24), std::rotl(0xc98ed4cbu,1)^(1u<<24),
        std::rotl(0xce7b54b4u,1),
        std::rotl(0xd2c3ec33u,1),          std::rotl(0xc2c3ec33u,1),
        std::rotl(0x9776869eu,1),          std::rotl(0x9776879eu,1),
        std::rotl(0x771adf7eu,1)^1u,       std::rotl(0xf798437fu,1)^1u
    };
    Count best_xyz = 0; Core best_c = base;
    for (int i = 0; i < 12 && i < (int)list.size(); ++i) {
        auto &cd = list[i];
        // Find best F16 - E16 for Row 19 (setting E16 = 0, F16 = dE16; check dE16 == 0 first, plus top mode!)
        W yr = Y | reads(Y) | (cd.e17 ^ cd.f17);
        std::unordered_map<W, uint64_t> r19_cnt;
        for (int xi = 0; xi < 4; ++xi) {
            W xY = ((xi & 1) ? 0x40u : 0u) | ((xi & 2) ? 0x100000u : 0u);
            each(yr & ~Y, [&](W y) {
                y |= 0x00100000u;
                W want_df16 = d20 - (base.B16 - base.A16) - (ds(y, Y) + ch(y ^ Y, xY, cd.f17) - ch(y, xY, cd.e17));
                r19_cnt[want_df16] += 1;
            });
        }
        // Pick top 2 (minimal NAF + max mult) dF16!
        std::vector<std::pair<double, W>> d16s;
        for (auto &kv : r19_cnt) {
            W e, f; int nw = naf_w(kv.first, e, f);
            d16s.push_back({std::log2((double)kv.second) - 1.0 * nw, kv.first});
        }
        std::sort(d16s.rbegin(), d16s.rend());
        for (int j = 0; j < 2 && j < (int)d16s.size(); ++j) {
            W e16, f16; naf_w(d16s[j].second, e16, f16);
            // Find top mode of want_dF15 for Row 18!
            W dB15 = base.B15 - base.A15;
            W rA17 = R(base.A17), offA = rA17 + maj(base.A17, base.A16, base.A15) - base.A14;
            // Notice dF15 = d19 - dB15 - (ch(x, f17, f16) - ch(x, e17, e16))!
            // Sample mode over x on (e17^f17 | e16^f16) — at most 10 bits = 1024 values!
            W m18 = (cd.e17 ^ cd.f17) | (e16 ^ f16);
            std::unordered_map<W, uint64_t> r18_cnt;
            each(m18, [&](W x) {
                W want_df15 = d19 - dB15 - (ch(x, cd.f17, f16) - ch(x, cd.e17, e16));
                r18_cnt[want_df15] += 1;
            });
            W best_df15 = 0; uint64_t bc = 0;
            for (auto &kv : r18_cnt) if (kv.second > bc) { bc = kv.second; best_df15 = kv.first; }
            W e15, f15; naf_w(best_df15, e15, f15);
            Core cand = base;
            cand.E17 = cd.e17; cand.F17 = cd.f17;
            cand.E16 = e16;    cand.F16 = f16;
            cand.E15 = e15;    cand.F15 = f15;
            Count est = eval_exact(cand, 64);
            if (est > best_xyz) {
                Count ex = eval_exact(cand, 1);
                if (ex > best_xyz) {
                    best_xyz = ex; best_c = cand;
                    printf("  [!!! SUPER-BREAKTHROUGH #%d !!!] D=%#010x (naf=%d, mult=%llu) dE16=%#010x dE15=%#010x -> EXACT xyz=%llu | R18..38=2^%.6f (+%.6f bits over 36-carrier K_P!!)\n",
                           i, cd.D, cd.nw, (unsigned long long)cd.mult, f16-e16, f15-e15,
                           (unsigned long long)ex, to_r18_38(ex), to_r18_38(ex) + 74.317351);
                    fflush(stdout);
                }
            }
        }
    }
    printf("\n=== GLOBAL CHAMPION K_31*** ===\n");
    printf("  A14=%#010x B14=%#010x\n  A15=%#010x B15=%#010x\n  A16=%#010x B16=%#010x\n  A17=%#010x\n",
           best_c.A14,best_c.B14,best_c.A15,best_c.B15,best_c.A16,best_c.B16,best_c.A17);
    printf("  E15=%#010x F15=%#010x\n  E16=%#010x F16=%#010x\n  E17=%#010x F17=%#010x\n",
           best_c.E15,best_c.F15,best_c.E16,best_c.F16,best_c.E17,best_c.F17);
    printf("  EXACT single-carrier R18..38 = 2^%.6f (vs 36-carrier K_P 2^-74.317351 -> +%.6f FULL BITS!!)\n",
           to_r18_38(best_xyz), to_r18_38(best_xyz) + 74.317351);
    return 0;
}
