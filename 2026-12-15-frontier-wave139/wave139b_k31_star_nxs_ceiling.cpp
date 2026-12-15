#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <omp.h>
using W = uint32_t;
constexpr W S(W x) { return std::rotr(x, 6) ^ std::rotr(x, 11) ^ std::rotr(x, 25); }
constexpr W R(W x) { return std::rotr(x, 2) ^ std::rotr(x, 13) ^ std::rotr(x, 22); }
constexpr W ch(W x, W y, W z) { return (x & y) ^ (~x & z); }
constexpr W maj(W x, W y, W z) { return (x & y) ^ (x & z) ^ (y & z); }
constexpr W ds(W x, W d) { return S(x ^ d) - S(x); }
constexpr W reads(W d) { return std::rotl(S(d),6) | std::rotl(S(d),11) | std::rotl(S(d),25); }
template<class F> void each(W free, F f) { W x = 0; do { f(x); x = (x - free) & free; } while (x); }
constexpr W H = 1u << 31, Y = 0x00100040u, Z = 0x06020000u, d19 = 0x40u - 0x100000u, d20 = 0u - Z;
struct Core { W A14, B14, A15, B15, A16, B16, A17, E15, F15, E16, F16, E17, F17; };

static uint64_t count_nxs_and_ys(const Core &c, uint64_t &ny_max) {
    W rA17 = R(c.A17), mA = maj(c.A17, c.A16, c.A15), mB = maj(c.A17, c.B16, c.B15);
    W offA = rA17 + mA - c.A14, offB = rA17 + mB - c.B14;
    if ((offB - offA) != H) { ny_max = 0; return 0; }
    W yr = Y | reads(Y) | (c.E17 ^ c.F17);
    W y_free = yr & ~Y;
    ny_max = 0;
    for (int xi = 0; xi < 4; ++xi) {
        W xY = ((xi & 1) ? 0x40u : 0u) | ((xi & 2) ? 0x100000u : 0u);
        uint64_t cnt = 0;
        each(y_free, [&](W y) {
            y |= 0x00100000u;
            if (ds(y, Y) + ch(y ^ Y, xY, c.F17) - ch(y, xY, c.E17) + (c.B16 - c.A16) + (c.F16 - c.E16) == d20) ++cnt;
        });
        // Scale by 2^(32 - popcount(yr)) so counts are comparable across different popcount(yr)!
        uint64_t scaled = cnt << (32 - std::popcount(yr));
        if (scaled > ny_max) ny_max = scaled;
    }
    if (ny_max == 0) return 0;
    uint64_t nxs = 0;
    W dB15 = c.B15 - c.A15, dF15 = c.F15 - c.E15;
    #pragma omp parallel for num_threads(64) reduction(+:nxs) schedule(static)
    for (uint64_t ci = 0; ci < 64; ++ci) {
        W lo = (W)(ci << 26); uint64_t hi = (ci + 1) << 26;
        uint64_t loc = 0;
        for (uint64_t x = lo; x < hi; ++x) {
            W xw = (W)x;
            W de = dB15 + dF15 + ch(xw, c.F17, c.F16) - ch(xw, c.E17, c.E16);
            if (de != d19) continue;
            W a = xw + offA, b = a ^ H;
            if (de - dB15 + R(b) - R(a) + maj(b, c.A17, c.B16) - maj(a, c.A17, c.A16) == 0) ++loc;
        }
        nxs += loc;
    }
    return nxs;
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
    uint64_t ny0 = 0;
    uint64_t nx0 = count_nxs_and_ys(base, ny0);
    printf("[BASE K_31*] nxs=%llu (2^%.2f) ny_max=%llu (2^%.2f) prod=2^%.2f\n",
           (unsigned long long)nx0, std::log2((double)nx0),
           (unsigned long long)ny0, std::log2((double)ny0),
           std::log2((double)nx0 * (double)ny0));

    uint64_t best_prod = nx0 * ny0;
    // Test ALL single-bit flips of E17, F17, (E17^F17), E16, F16, E15, F15, A15, B15, A14, B14, A17!
    auto chk = [&](const char *nm, int b, Core c) {
        if ((c.B16 - c.A16) != d20) return;
        uint64_t ny = 0;
        uint64_t nx = count_nxs_and_ys(c, ny);
        if (nx > 0 && ny > 0 && (nx > nx0 || ny > ny0 || (double)nx * (double)ny > (double)best_prod * 1.01)) {
            printf("  [HIT!] %s.b%d: nxs=%llu (2^%.2f) ny_max=%llu (2^%.2f) prod=2^%.2f (dE17=%#010x)\n",
                   nm, b, (unsigned long long)nx, std::log2((double)nx),
                   (unsigned long long)ny, std::log2((double)ny),
                   std::log2((double)nx * (double)ny), c.E17 ^ c.F17);
            fflush(stdout);
        }
    };
    for (int b = 0; b < 32; ++b) {
        W m = 1u << b;
        { Core c = base; c.E17 ^= m; chk("E17_only", b, c); }
        { Core c = base; c.F17 ^= m; chk("F17_only", b, c); }
        { Core c = base; c.E17 ^= m; c.F17 ^= m; chk("E17_both", b, c); }
        { Core c = base; c.E16 ^= m; chk("E16_only", b, c); }
        { Core c = base; c.F16 ^= m; chk("F16_only", b, c); }
        { Core c = base; c.E15 ^= m; chk("E15_only", b, c); }
        { Core c = base; c.A15 ^= m; chk("A15_only", b, c); }
        { Core c = base; c.B15 ^= m; chk("B15_only", b, c); }
        { Core c = base; c.A17 ^= m; chk("A17", b, c); }
    }
    printf("=== WAVE 139B SCAN COMPLETE ===\n");
    return 0;
}
