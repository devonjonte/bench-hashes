#include <bit>
#include <cstdint>
#include <cstdio>
#include <vector>
using W = uint32_t;
constexpr W S(W x) { return std::rotr(x,6) ^ std::rotr(x,11) ^ std::rotr(x,25); }
constexpr W R(W x) { return std::rotr(x,2) ^ std::rotr(x,13) ^ std::rotr(x,22); }
constexpr W ch(W x, W y, W z) { return (x & y) ^ (~x & z); }
constexpr W maj(W x, W y, W z) { return (x & y) ^ (x & z) ^ (y & z); }
constexpr W ds(W x, W d) { return S(x ^ d) - S(x); }
constexpr W reads(W d) { return std::rotl(S(d),6) | std::rotl(S(d),11) | std::rotl(S(d),25); }
template<class F> void each(W free, F f) { W x = 0; do { f(x); x = (x - free) & free; } while (x); }

int main() {
    constexpr W H = 1u << 31, Y = 0x00100040u, Z0 = 0x06020000u, Z3 = 0x06060000u;
    constexpr W d19 = 0x40u - 0x100000u, d20 = 0u - Z0;
    constexpr W A14 = std::rotl(0xbd4f5653u, 1), B14 = std::rotl(0xfd4b5673u, 1);
    constexpr W A15 = std::rotl(0x269f8f4fu, 1), B15 = std::rotl(0x36998e6fu, 1);
    constexpr W A16 = std::rotl(0xcc8fd4cbu, 1), B16 = std::rotl(0xc98ed4cbu, 1);
    constexpr W A17 = std::rotl(0xce7b54b4u, 1);
    constexpr W E15 = std::rotl(0xd2c3ec33u, 1), F15 = std::rotl(0xc2c3ec33u, 1);
    constexpr W E16 = std::rotl(0x9776869eu, 1), F16 = std::rotl(0x9776879eu, 1);
    constexpr W E17 = std::rotl(0x771adf7eu, 1) ^ 1u, F17 = std::rotl(0xf798437fu, 1) ^ 1u;
    constexpr W want_msb = (A17 >> 31) & 1u;

    // 1. Precompute ALL valid (x_on_Z3, y_on_Z3) -> a valid base z on Z3!
    W z_fixed_val = 0x06040000u;
    W zr = Z3 | reads(Z3) | Y;
    W z_free = zr & ~Z3;
    W y_fixed_val = 0x00100000u;
    // Check which (ix, iy) bins have at least one valid z!
    int z_pos[4] = {17, 18, 25, 26};
    W valid_z[256] = {0};
    int has_z[256] = {0};
    for (int idx = 0; idx < 256; ++idx) {
        int ix = idx >> 4, iy = idx & 15;
        W x = 0, y = y_fixed_val;
        for (int j = 0; j < 4; ++j) {
            if ((ix >> j) & 1) x |= (1u << z_pos[j]);
            if ((iy >> j) & 1) y |= (1u << z_pos[j]);
        }
        each(z_free, [&](W z) {
            if (has_z[idx]) return;
            z |= z_fixed_val;
            if (ds(z, Z3) + ch(z ^ Z3, y ^ Y, x) - ch(z, y, x) + (F17 - E17) == 0u) {
                has_z[idx] = 1; valid_z[idx] = z;
            }
        });
    }
    int nbins_ok = 0;
    for (int i = 0; i < 256; ++i) nbins_ok += has_z[i];
    fprintf(stderr, "Valid (ix, iy) bins for Z3: %d / 256\n", nbins_ok);

    // 2. Find an x passing ok18 whose ix has at least one valid iy!
    W yr = Y | reads(Y) | (E17 ^ F17);
    W y_free = yr & ~Y;
    for (uint64_t x = 0; x < (1ULL << 32); ++x) {
        W xw = (W)x;
        W a = xw - A14 + R(A17) + maj(A17, A16, A15);
        W b = xw - B14 + R(A17) + maj(A17, B16, B15);
        if ((a ^ b) != H) continue;
        W de = (B15 - A15) + (F15 - E15) + ch(xw, F17, F16) - ch(xw, E17, E16);
        if (de != d19) continue;
        W da = de - (B15 - A15) + R(b) - R(a) + maj(b, A17, B16) - maj(a, A17, A16);
        if (da != 0) continue;
        int ix = 0;
        for (int j = 0; j < 4; ++j) if ((xw >> z_pos[j]) & 1) ix |= (1 << j);
        // Check if any iy works for this ix
        int any_iy = 0;
        for (int iy = 0; iy < 16; ++iy) if (has_z[(ix << 4) | iy]) { any_iy = 1; break; }
        if (!any_iy) continue;
        W x_on_Y = xw & Y;
        W shift19 = R(a) + maj(a, A17, A16) - A15;
        W got_y = 0, got_z = 0; int ok = 0;
        each(y_free, [&](W ybase) {
            if (ok) return;
            ybase |= y_fixed_val;
            W delta = ds(ybase, Y) + ch(ybase ^ Y, x_on_Y, F17) - ch(ybase, x_on_Y, E17);
            if (delta + (B16 - A16) + (F16 - E16) != d20) return;
            // Now pick free bits of y (~yr) to match a valid iy AND hit want_msb of a19!
            for (int iy = 0; iy < 16 && !ok; ++iy) {
                if (!has_z[(ix << 4) | iy]) continue;
                // Check compatibility of iy with ybase on bits in (Z3 & yr)
                W ycand = ybase;
                int compat = 1;
                for (int j = 0; j < 4; ++j) {
                    W bit = 1u << z_pos[j];
                    W want = ((iy >> j) & 1) ? bit : 0u;
                    if (yr & bit) { if ((ybase & bit) != want) { compat = 0; break; } }
                    else ycand |= want;
                }
                if (!compat) continue;
                // Flip bit 31 of ycand if needed (check if bit 31 is free in ~yr and not in Z3)
                if ((((ycand + shift19) >> 31) & 1u) != want_msb) {
                    if (!(yr & H)) ycand ^= H; else continue;
                }
                W a19 = ycand + shift19;
                if (((a19 >> 31) & 1u) != want_msb) continue;
                W shift20 = R(a19) + maj(a19, a, A17) - A16;
                W zcand = valid_z[(ix << 4) | iy];
                if ((((zcand + shift20) >> 31) & 1u) != want_msb) {
                    if (!(zr & H)) zcand ^= H; else continue;
                }
                W a20 = zcand + shift20;
                if (((a20 >> 31) & 1u) != want_msb) continue;
                // Double-check EXACT Row 20!
                if (ds(zcand, Z3) + ch(zcand ^ Z3, ycand ^ Y, xw) - ch(zcand, ycand, xw) + (F17 - E17) == 0u) {
                    got_y = ycand; got_z = zcand; ok = 1;
                }
            }
        });
        if (ok) {
            printf("FOUND_XYZ %u %u %u 1\n", xw, got_y, got_z);
            return 0;
        }
    }
    printf("FOUND_XYZ 0 0 0 0\n");
    return 1;
}
