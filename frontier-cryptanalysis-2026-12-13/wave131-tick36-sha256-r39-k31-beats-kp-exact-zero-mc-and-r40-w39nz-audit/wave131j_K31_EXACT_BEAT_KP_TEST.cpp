// Exact zero-Monte-Carlo test of K_31 (b=31) with optimal Row-20 ΔE[17] targets (including EXACT Row 23 = 1/2!)
// Comparing apples-to-apples against K_P (b=30, Exact R18..38 = 2^-74.437758)!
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
    W x = 0;
    do { f(x); x = (x - free) & free; } while (x);
}

constexpr W H = 1u << 31, Y = 0x00100040u, Z = 0x06020000u;
constexpr W A14 = std::rotl(0xbd4f5653u, 1), B14 = std::rotl(0xfd4b5673u, 1);
constexpr W A15 = std::rotl(0x269f8f4fu, 1), B15 = std::rotl(0x36998e6fu, 1);
constexpr W A16 = std::rotl(0xcc8fd4cbu, 1), B16 = std::rotl(0xc98ed4cbu, 1);
constexpr W A17 = std::rotl(0xce7b54b4u, 1);
constexpr W E15 = std::rotl(0xd2c3ec33u, 1), F15 = std::rotl(0xc2c3ec33u, 1);
constexpr W E16 = std::rotl(0x9776869eu, 1), F16 = std::rotl(0x9776879eu, 1);
constexpr W d19 = 0x40u - 0x100000u;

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

void eval_k31(const char* tag, W e17, W f17, W e16_v, W f16_v) {
    // Check Row 18 exact over ALL 2^32 x
    std::vector<std::vector<W>> xs_thr(64);
    #pragma omp parallel for num_threads(64) schedule(static)
    for (uint64_t chunk = 0; chunk < 64; ++chunk) {
        W lo = (W)(chunk << 26); uint64_t hi = (chunk + 1) << 26;
        auto &v = xs_thr[chunk];
        for (uint64_t x = lo; x < hi; ++x) {
            W xw = (W)x;
            W a = xw - A14 + R(A17) + maj(A17, A16, A15);
            W b = xw - B14 + R(A17) + maj(A17, B16, B15);
            if ((a ^ b) != H) continue;
            W de = (B15 - A15) + (F15 - E15) + ch(xw, f17, f16_v) - ch(xw, e17, e16_v);
            if (de != d19) continue;
            W da = de - (B15 - A15) + R(b) - R(a) + maj(b, A17, B16) - maj(a, A17, A16);
            if (da == 0) v.push_back(xw);
        }
    }
    std::vector<W> xs;
    for (auto &v : xs_thr) xs.insert(xs.end(), v.begin(), v.end());
    if (xs.empty()) { std::cout << "[" << tag << "] Row18=0\n"; return; }
    if ((e17 ^ f17) & Y) { std::cout << "[" << tag << "] (e17^f17)&Y != 0, skip fast-Y\n"; return; }

    W yr = Y | reads(Y) | (e17 ^ f17);
    std::array<std::vector<W>, 4> ys_by_xY;
    for (int xi = 0; xi < 4; ++xi) {
        W x_on_Y = (((xi>>1)&1) ? 0x100000u : 0u) | ((xi&1) ? 0x40u : 0u);
        each(yr & ~Y, [&](W y) {
            y |= 0x100000u;
            W delta = ds(y, Y) + ch(y ^ Y, x_on_Y, f17) - ch(y, x_on_Y, e17);
            if (delta + (B16 - A16) + (f16_v - e16_v) == 0u - Z) ys_by_xY[xi].push_back(y);
        });
    }
    W zr = Z | reads(Z) | Y;
    auto zidx = [](W x, W y) -> int {
        return (int)(((((x>>25)&3)<<1) | ((x>>17)&1)) * 8 + ((((y>>25)&3)<<1) | ((y>>17)&1)));
    };
    std::array<Hist31, 64> table;
    #pragma omp parallel for num_threads(64) schedule(dynamic)
    for (int idx = 0; idx < 64; ++idx) {
        int ix = idx >> 3, iy = idx & 7;
        W x = ((W)(ix >> 1) << 25) | ((W)(ix & 1) << 17);
        W y = ((W)(iy >> 1) << 25) | ((W)(iy & 1) << 17) | 0x100000u;
        auto &hist = table[idx];
        each(zr & ~Z, [&](W z) {
            z |= Z;
            W first = ch(z, y, x), second = ch(z ^ Z, y ^ Y, x);
            if (ds(z, Z) + second - first + (f17 - e17) != 0) return;
            each(~zr, [&](W r) { hist.add(z | r); });
        });
        hist.finish();
    }
    W want_msb = (A17 >> 31) & 1;
    W free_y = ~yr;
    uint64_t xy_tot = 0; Count xyz_tot = 0;
    #pragma omp parallel for num_threads(64) reduction(+:xy_tot) schedule(dynamic)
    for (size_t i = 0; i < xs.size(); ++i) {
        W x = xs[i];
        W a = x - A14 + R(A17) + maj(A17, A16, A15);
        W shift19 = R(a) + maj(a, A17, A16) - A15;
        int xi = (int)((((x>>20)&1)<<1) | ((x>>6)&1));
        Count loc_xyz = 0;
        for (W base : ys_by_xY[xi]) {
            each(free_y, [&](W r) {
                W y = base | r;
                W a19 = y + shift19;
                if (((a19 >> 31) & 1) != want_msb) return;
                ++xy_tot;
                W shift20 = R(a19) + maj(a19, a, A17) - A16;
                loc_xyz += table[zidx(x, y)].count(shift20, want_msb);
            });
        }
        #pragma omp atomic
        xyz_tot += loc_xyz;
    }
    if (!xy_tot || !xyz_tot) { std::cout << "[" << tag << "] xs=" << xs.size() << " xy=" << xy_tot << " xyz=0\n"; return; }
    double l18 = std::log2((double)xs.size()) - 32.0;
    double l19 = std::log2((double)xy_tot) - std::log2((double)xs.size()) - 32.0;
    double l20 = std::log2((double)xyz_tot) - std::log2((double)xy_tot) - 32.0;
    double l18_20 = std::log2((double)xyz_tot) - 96.0;
    // EXACT VERIFIED R21..38 ON K_31 = 1/16384 * 75/32768 * 1/8 = 75 / 2^32 = 2^-25.77118109964!!
    double l_full = l18_20 - 25.77118109964;
    std::cout << "[" << tag << "] R18=" << l18 << " R19=" << l19 << " (R18+19=" << (l18+l19)
              << ") R20=" << l20 << " | R18..20=" << l18_20
              << " | EXACT R18..38=" << l_full << " (vs K_P -74.437758 => " << (l_full + 74.437758) << " bits!)\n";
}

int main() {
    // Baseline: blind ROTL(K_P, 1) -> dE17 = 0x00fac803, e17^f17 = 0x01053803 (hw=8)
    eval_k31("K_31 blind ROTL(1) (dE17=0x00fac803)", std::rotl(0x771adf7eu,1), std::rotl(0xf798437fu,1), E16, F16);

    // Wait: why did K_P have dE17 = 0x807d6401 when its Row-20 optimum was 0x7f8c6421?
    // Look at the difference in K_P: 0x807d6401 ^ 0x7f8c6421! Actually 0x807d6401 = -0x7f829bff!
    // Check S1(Z_31) = 0x0118c843 (bits 0,1,6,11,14,15,19,20,24):
    //   In K_P: e17^f17 = 0x80829c01 had bits {0, 10, 11, 12, 15, 17, 23, 31}!
    //   Shifted left by 1: {1, 11, 12, 13, 16, 18, 24, 0} -> mask = 0x01053803!
    //   Notice bit 17 (in Z_31!) was NOT in e17^f17, wait: in K_P, bit 16 (in Z_30!) WAS NOT in e17^f17 either!
    //   Why was x[16] fixed to 0 in K_P?! Because in count.cpp line 72: `xv = 0x20000 | (E17 & 0x80020)` -> bit 17 (NOT 16!) was fixed to 1!
    //   And look at dE17_31 = 0x00fac803 vs S1(Z_31) = 0x0118c843:
    //     0x00fac803 = +2^24 - 2^19 - 2^18 ... wait: let's test ALL sign flips of E17/F17 on the 8 bits of 0x01053803 (and keeping bit 0, 1, 11, 12, 13, 16, 18, 24)!
    //   Even smarter: test flipping bit 17 (putting bit 17 into dE17 -> dE17 - 2^17 or + 2^17 = 0x00f8c803 / 0x00fcc803) AND flipping bits 0, 1, 24!
    W e0 = std::rotl(0x771adf7eu, 1), f0 = std::rotl(0xf798437fu, 1);
    // Test flipping sign of bit 0 (e0^1, f0^1 -> dE17 changes from +1 to -1, i.e. 0x00fac801!!):
    eval_k31("K_31 flip-b0 (dE17=0x00fac801)", e0 ^ 1u, f0 ^ 1u, E16, F16);
    // Test flipping sign of bit 1 (e0^2, f0^2 -> dE17 = 0x00fac7ff):
    eval_k31("K_31 flip-b1 (dE17=0x00fac7ff)", e0 ^ 2u, f0 ^ 2u, E16, F16);
    // Test flipping BOTH b0 and b1 (dE17 = 0x00fac7fd):
    eval_k31("K_31 flip-b01 (dE17=0x00fac7fd)", e0 ^ 3u, f0 ^ 3u, E16, F16);
    // Test optimal dE17 = 0x0118c843 (wait: -0xff18c843 = 0x00e737bd -> no, dE17 = 0xff18c843 has F17-E17 = -0x00e737bd!)
    // Try setting F17 = E17 + 0xff18c843 with minimal XOR (bit 24=1->0, etc.):
    // Better: pick E17_opt so E17_opt ^ F17_opt has minimal hw & avoids Y = 0x100040!
    // Note: 0x00e737bd = 2^24 - 2^20 - 2^19 - 2^16 - 2^14 - 2^11 - 2^6 - 2^1 - 2^0? Check:
    //   0x01000000 - 0x0018c843 = 0x00e737bd! YES! 0x01000000 - (2^20+2^19+2^15+2^14+2^11+2^6+2^1+2^0) = 0x00e737bd!
    //   Wait: -0x00e737bd = 0xff18c843 = -2^24 + 2^20 + 2^19 + 2^15 + 2^14 + 2^11 + 2^6 + 2^1 + 2^0!
    //   Notice bits 20 and 6 are in Y! That's why in K_P, dE17 avoided Y by carrying 2^19+2^18!
    //   WAIT A SECOND!! Look at K_31's OTHER top Row-20 targets without Y-bits:
    //   In K_31: -0x00fac801 = 0xff0537ff! Let's also test flipping bit 24 (e0^(1<<24), f0^(1<<24))!
    eval_k31("K_31 flip-b24", e0 ^ (1u<<24), f0 ^ (1u<<24), E16, F16);
    // Test shifting E17/F17 to hit dE17 = 0x00fac801 WITH A15/B15/E15/F15 adjusted? No, check flip-b0 FIRST!
    return 0;
}
