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

// Fast exact evaluation of (nxs, ny_max, nz_max, exact_xyz_stride64)!
Count eval_full(const Core &c, int stride, uint64_t &out_nx, uint64_t &out_ny, uint64_t &out_nz) {
    out_nx = out_ny = out_nz = 0;
    W rA17 = R(c.A17), mA = maj(c.A17, c.A16, c.A15), mB = maj(c.A17, c.B16, c.B15);
    W offA = rA17 + mA - c.A14, offB = rA17 + mB - c.B14;
    if ((offB - offA) != H) return 0;
    // Check Row 20 nz FIRST (fast 0.002s check!)
    int z_pos[3] = {17, 25, 26};
    W zr = Z | reads(Z) | Y;
    W z_free = zr & ~Z;
    std::vector<Hist31> table(64);
    uint64_t total_z = 0;
    #pragma omp parallel for num_threads(64) reduction(+:total_z) schedule(dynamic)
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
        total_z += hist.low.size();
    }
    out_nz = total_z;
    if (total_z == 0) return 0;

    W yr = Y | reads(Y) | (c.E17 ^ c.F17);
    W y_free = yr & ~Y;
    std::vector<W> ys_by_xi[4];
    for (int xi = 0; xi < 4; ++xi) {
        W xY = ((xi & 1) ? 0x40u : 0u) | ((xi & 2) ? 0x100000u : 0u);
        each(y_free, [&](W y) {
            y |= 0x00100000u;
            if (ds(y, Y) + ch(y ^ Y, xY, c.F17) - ch(y, xY, c.E17) + (c.B16 - c.A16) + (c.F16 - c.E16) == d20)
                ys_by_xi[xi].push_back(y);
        });
        out_ny += ys_by_xi[xi].size();
    }
    if (out_ny == 0) return 0;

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
    out_nx = xs.size();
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
    Core base = {
        std::rotl(0xbd4f5653u,1)^(1u<<15), std::rotl(0xfd4b5673u,1)^(1u<<15),
        std::rotl(0x269f8f4fu,1),          std::rotl(0x36998e6fu,1),
        std::rotl(0xcc8fd4cbu,1)^(1u<<24), std::rotl(0xc98ed4cbu,1)^(1u<<24),
        std::rotl(0xce7b54b4u,1),
        std::rotl(0xd2c3ec33u,1),          std::rotl(0xc2c3ec33u,1),
        std::rotl(0x9776869eu,1),          std::rotl(0x9776879eu,1),
        std::rotl(0x771adf7eu,1)^1u,       std::rotl(0xf798437fu,1)^1u
    };
    uint64_t nx, ny, nz;
    Count v0 = eval_full(base, 1, nx, ny, nz);
    printf("[BASE K_31*] nx=%llu ny=%llu nz=%llu EXACT xyz=%llu R18..38=2^%.6f\n",
           (unsigned long long)nx,(unsigned long long)ny,(unsigned long long)nz,(unsigned long long)v0,to_r18_38(v0));

    // 1. Test ALL single-bit flips of E17, F17, E16, F16, E15, F15 on FULL Row 18x19x20!
    printf("\n=== [1] Testing single-bit diff-changing flips on FULL Row 18x19x20 ===\n");
    for (int b = 0; b < 32; ++b) {
        W m = 1u << b;
        for (int which = 0; which < 4; ++which) {
            Core c = base;
            const char *nm = "";
            if (which == 0) { c.E17 ^= m; nm = "E17"; }
            else if (which == 1) { c.F17 ^= m; nm = "F17"; }
            else if (which == 2) { c.E16 ^= m; nm = "E16"; }
            else { c.F16 ^= m; nm = "F16"; }
            Count v = eval_full(c, 64, nx, ny, nz);
            if (v > v0) {
                Count ex = eval_full(c, 1, nx, ny, nz);
                if (ex > v0) {
                    printf("  [!!! NEW WORLD RECORD !!!] %s.b%d -> nx=%llu ny=%llu nz=%llu EXACT xyz=%llu R18..38=2^%.6f (+%.6f bits!!)\n",
                           nm, b, (unsigned long long)nx,(unsigned long long)ny,(unsigned long long)nz,
                           (unsigned long long)ex, to_r18_38(ex), to_r18_38(ex) - to_r18_38(v0));
                    fflush(stdout);
                }
            }
        }
    }

    // 2. Enumerate ALL distinct values of D = -(ds(z, Z) + ΔCh) achievable at Row 20, and find the highest-weight (smallest hw!) modular D = F17 - E17!
    printf("\n=== [2] Exhaustive Row-20 reachable ΔE17 = F17 - E17 spectrum (maximizing Row-20 multiplicity!) ===\n");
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
    std::vector<std::pair<uint64_t, W>> topD;
    for (auto &kv : d_counts) topD.push_back({kv.second, kv.first});
    std::sort(topD.rbegin(), topD.rend());
    printf("  Total distinct reachable Row-20 ΔE17 = F17-E17 values: %zu (current K_31*: %#010x, mult=%llu)\n",
           topD.size(), base.F17 - base.E17, (unsigned long long)d_counts[base.F17 - base.E17]);
    for (int i = 0; i < 15 && i < (int)topD.size(); ++i) {
        W D = topD[i].second;
        // Count minimal NAF hw of D
        printf("    #%2d: D=%#010x  Row20_mult=%llu  (ratio vs K_31* = %.2fx)\n",
               i, D, (unsigned long long)topD[i].first, (double)topD[i].first / (double)d_counts[base.F17 - base.E17]);
    }
    // Test TOP 30 highest-multiplicity Row-20 D values by setting F17 = E17 + D (picking minimal-XOR-hw E17 for D!) AND checking FULL Row 18x19x20!!
    printf("\n=== [3] Testing TOP 30 highest-Row-20-multiplicity ΔE17 values on FULL Row 18x19x20 ===\n");
    for (int i = 0; i < 30 && i < (int)topD.size(); ++i) {
        W D = topD[i].second;
        // Try E17 = base.E17 (with F17 = E17 + D) AND minimal-carry E17 = (~D) & base.E17, and E17 = 0!
        W e_cands[3] = {base.E17, base.E17 & ~D, 0u};
        for (W e17 : e_cands) {
            Core c = base; c.E17 = e17; c.F17 = e17 + D;
            // Adjust F15 so d19 can still match at Row 18? Keep F15=base.F15 first, AND check if F15 shift unlocks Row 18!
            Count v = eval_full(c, 64, nx, ny, nz);
            if (v > v0) {
                Count ex = eval_full(c, 1, nx, ny, nz);
                if (ex > v0) {
                    printf("  [!!! SUPER-CARRIER HIT !!!] D=%#010x E17=%#010x F17=%#010x -> nx=%llu ny=%llu nz=%llu EXACT xyz=%llu R18..38=2^%.6f (+%.6f bits!!)\n",
                           D, c.E17, c.F17, (unsigned long long)nx,(unsigned long long)ny,(unsigned long long)nz,
                           (unsigned long long)ex, to_r18_38(ex), to_r18_38(ex) - to_r18_38(v0));
                    fflush(stdout);
                }
            }
        }
    }
    return 0;
}
