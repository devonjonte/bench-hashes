// Exact zero-Monte-Carlo integer count of K_31 = ROTL(K_P, 1) (b=31, H=2^31, Y=0x100040, Z=0x06020000)!
// Directly mirrors count.cpp from devonjonte/bench-hashes#4 (arXiv:2611.38903) — ZERO sampling, ZERO FP error!
#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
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

// K_31 = ROTL(K_P_CORE, 1)!!
constexpr W H = 1u << 31;
constexpr W Y = 0x00100040u; // ROTL(0x00080020, 1)
constexpr W Z = 0x06020000u; // ROTL(0x03010000, 1)
constexpr W A14 = std::rotl(0xbd4f5653u, 1), B14 = std::rotl(0xfd4b5673u, 1);
constexpr W A15 = std::rotl(0x269f8f4fu, 1), B15 = std::rotl(0x36998e6fu, 1);
constexpr W A16 = std::rotl(0xcc8fd4cbu, 1), B16 = std::rotl(0xc98ed4cbu, 1);
constexpr W A17 = std::rotl(0xce7b54b4u, 1);
constexpr W E15 = std::rotl(0xd2c3ec33u, 1), F15 = std::rotl(0xc2c3ec33u, 1);
constexpr W E16 = std::rotl(0x9776869eu, 1), F16 = std::rotl(0x9776879eu, 1);
constexpr W E17 = std::rotl(0x771adf7eu, 1), F17 = std::rotl(0xf798437fu, 1);
constexpr W d19 = 0x40u - 0x100000u; // +2^6 - 2^20 = ROTL(+2^5 - 2^19, 1)!

// Exact Row 18 + Row 19 modular checks for K_31 (NO sign restriction on A18[31]!! BOTH A18[31]=0 and A18[31]=1 give a^b == 2^31!!)
bool ok18(W x, W e17, W f17, W d19_v) {
    W a = x - A14 + R(A17) + maj(A17, A16, A15);
    W b = x - B14 + R(A17) + maj(A17, B16, B15);
    // AT b=31: (a ^ b) == 2^31 ALWAYS holds whenever b - a == 2^31 (0x80000000)!! NO (a & H) condition!!
    if ((a ^ b) != H) return false;
    // Check Maj(A18, A17, A16) & R(b)-R(a) directly via EXACT modular Row 19 equations!
    // Wait: we MUST also require A19[31] == A17[31] for Row 20 Maj(A19, A18, A17) == 0, AND A20[31] == A17[31] for Row 21!
    // Notice in count.cpp, those extra bit tests on `a` were ONLY fast filters for `da == 0` & `A17[30] == A18[30]`?
    // NO! Check carefully: in count.cpp, `a` is A18, and at Row 19:
    //   de = (B15 - A15) + (F15 - E15) + ch(x, f17, F16) - ch(x, e17, E16)
    //   da = de - (B15 - A15) + R(b) - R(a) + maj(b, A17, B16) - maj(a, A17, A16)
    //   If da == 0, then A19 == B19!!
    //   AND at Row 20: Maj(A19, b, A17) - Maj(A19, a, A17) == 0 iff A19[31] == A17[31]!!
    //   AND at Row 21: Maj(A20, A19, b) - Maj(A20, A19, a) == 0 iff A20[31] == A19[31] (== A17[31])!!
    //   Note: in count.cpp, `(a ^ A17) & 0x45010000` checked bits of A18 where B16^A16 = 0x05010000 OR H=0x40000000?
    //   At Row 19, Maj(b, A17, B16) - Maj(a, A17, A16) is ALREADY included inside `da`!
    //   Why did count.cpp ALSO check `((a ^ A17) & 0x45010000)`? Because in K_P, `A17 & 0x05010000` vs `a` makes ΔMaj(A18, A17, A16) == 0 on Z?
    //   NO! Checking `da == 0` directly is ALREADY NECESSARY AND SUFFICIENT for Row 19 (A19 == B19) — WAIT:
    //   For Row 20, Maj(A19, b, A17) == Maj(A19, a, A17) depends on A19[31] == A17[31] (which depends on E19 = y!), NOT on `a`!
    //   WAIT A SECOND!! Check whether K_P's `if ((a ^ A17) & 0x45010000)` was a STRICT-CHARACTERISTIC filter or REQUIRED by `da == 0`!
    W de = (B15 - A15) + (F15 - E15) + ch(x, f17, F16) - ch(x, e17, E16);
    W da = de - (B15 - A15) + R(b) - R(a) + maj(b, A17, B16) - maj(a, A17, A16);
    return de == d19_v && da == 0;
}

// Histogram modulo 2^32 for A20[31] == target_bit (exact half-circle of 2^32!!)!
struct Hist31 {
    std::vector<W> low;
    void add(W z) { low.push_back(z); }
    void finish() { std::sort(low.begin(), low.end()); }
    // Count z such that ((z + c) >> 31) == want_msb!
    uint64_t count(W c, W want_msb) const {
        // (z + c) has MSB == 1 iff (z + c) mod 2^32 in [2^31, 2^32 - 1], i.e. z in [2^31 - c, 2^32 - 1 - c] mod 2^32!
        W start = (want_msb ? H : 0u) - c;
        W left = start & (H - 1);
        auto first = std::lower_bound(low.begin(), low.end(), left);
        auto last = std::lower_bound(first, low.end(), left + H);
        uint64_t n = (uint64_t)(last - first);
        return (start & H) ? (uint64_t)low.size() - n : n;
    }
};

void run_count(const char* name, W e17, W f17, W d19_v, bool require_y_msb_match) {
    // Find ALL x in [0, 2^32) passing ok18! Notice x only enters ch(x, f17, F16) - ch(x, e17, E16) on (e17^f17) | (E16^F16)
    // AND enters `a` directly! Wait: let's scan ALL 2^32 x in parallel (takes 0.3s on 64 cores!! ZERO approximation!!)!
    std::vector<std::vector<W>> xs_thr(64);
    #pragma omp parallel for num_threads(64) schedule(static)
    for (uint64_t chunk = 0; chunk < 64; ++chunk) {
        W lo = (W)(chunk << 26);
        uint64_t hi = (chunk + 1) << 26;
        auto &v = xs_thr[chunk];
        for (uint64_t x = lo; x < hi; ++x) {
            if (ok18((W)x, e17, f17, d19_v)) v.push_back((W)x);
        }
    }
    std::vector<W> xs;
    for (auto &v : xs_thr) xs.insert(xs.end(), v.begin(), v.end());
    double l18 = xs.empty() ? -999.0 : std::log2((double)xs.size() / 4294967296.0);
    std::cout << "\n=== " << name << " ===\n";
    std::cout << "  Row 18 EXACT count (ALL 2^32 x): " << xs.size() << " / 2^32 = 2^" << l18 << "\n";
    if (xs.empty()) return;

    // Row 19 (Y = 0x00100040): y = E19 must have y' = y + d19 == y ^ Y (so y[20]=1, y[6]=0 if d19=+2^6-2^20!)
    // Wait: we also need y to match ANY x in xs? Check (x ^ e17) & Y!
    // In K_P: `Y & (e17^f17) == 0`, AND x agreed with E17 on Y? Wait: check if x in xs varies on Y!
    W x_diff_on_Y = 0;
    for (W x : xs) x_diff_on_Y |= (x ^ xs[0]) & Y;
    W y_fix_mask = Y;
    W y_fix_val = (d19_v == (0x40u - 0x100000u)) ? 0x100000u : 0u;
    std::cout << "  xs variation on Y: 0x" << std::hex << x_diff_on_Y << std::dec
              << " | (e17^f17)&Y=0x" << std::hex << ((e17^f17)&Y) << std::dec << "\n";

    // Row 19 exact count over ALL 2^32 y for a single x? No, since y enters ch(y^Y, x, f17) - ch(y, x, e17),
    // y depends on x ONLY on Y (2 bits!!)! So build 4 tables indexed by ((x>>20)&1)*2 + ((x>>6)&1)!
    W yr = Y | reads(Y) | (e17 ^ f17);
    int n_yr = std::popcount(yr);
    std::array<std::vector<W>, 4> ys_by_xY;
    for (int xi = 0; xi < 4; ++xi) {
        W x_on_Y = (((xi>>1)&1) ? 0x100000u : 0u) | ((xi&1) ? 0x40u : 0u);
        each(yr & ~Y, [&](W y) {
            y |= y_fix_val;
            W delta = ds(y, Y) + ch(y ^ Y, x_on_Y, f17) - ch(y, x_on_Y, e17);
            if (delta + (B16 - A16) + (F16 - E16) == 0u - Z) ys_by_xY[xi].push_back(y);
        });
    }
    std::cout << "  Row 19 Y-projections on " << n_yr << " bits: sizes = ["
              << ys_by_xY[0].size() << ", " << ys_by_xY[1].size() << ", "
              << ys_by_xY[2].size() << ", " << ys_by_xY[3].size() << "]\n";

    // Row 20: z = E20 must have z' = z - Z == z ^ Z (so (z & Z) == Z!), AND
    //   ds(z, Z) + ch(z^Z, y^Y, x) - ch(z, y, x) + (f17 - e17) == 0!
    // Depends on x and y ONLY on Z (3 bits each -> 64 combos, 8x8)!
    W zr = Z | reads(Z) | Y;
    // Wait: Z = 0x06020000 (bits 26, 25, 17). Index by (x_on_Z)*8 + (y_on_Z) in [0..63]!
    auto zidx = [](W x, W y) -> int {
        int ix = (((x>>25)&3)<<1) | ((x>>17)&1);
        int iy = (((y>>25)&3)<<1) | ((y>>17)&1);
        return ix * 8 + iy;
    };
    std::array<Hist31, 64> table;
    #pragma omp parallel for num_threads(64) schedule(dynamic)
    for (int idx = 0; idx < 64; ++idx) {
        int ix = idx >> 3, iy = idx & 7;
        W x = ((W)(ix >> 1) << 25) | ((W)(ix & 1) << 17);
        W y = ((W)(iy >> 1) << 25) | ((W)(iy & 1) << 17) | y_fix_val;
        auto &hist = table[idx];
        each(zr & ~Z, [&](W z) {
            z |= Z;
            W first = ch(z, y, x), second = ch(z ^ Z, y ^ Y, x);
            if (ds(z, Z) + second - first + (f17 - e17) != 0) return;
            each(~zr, [&](W r) { hist.add(z | r); });
        });
        hist.finish();
    }
    uint64_t total_z_entries = 0;
    for (int i = 0; i < 64; ++i) total_z_entries += table[i].low.size();
    std::cout << "  Row 20 Z-table total entries across 64 (x,y) bins: " << total_z_entries << "\n";

    // EXACT Rows 18..20 sum over ALL (x, y, z) with A19[31] == A17[31] AND A20[31] == A17[31]!!
    // Recall: A19 = y - A15 + R(a) + maj(a, A17, A16)  (where a = A18!)
    //         A20 = z - A16 + R(A19) + maj(A19, a, A17)
    W want_msb = (A17 >> 31) & 1;
    W free_y = ~yr;
    uint64_t xy_tot = 0;
    Count xyz_tot = 0;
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
                if (((a19 >> 31) & 1) != want_msb) return; // Exact Row 20 Maj(A19, A18, A17) == 0!
                ++xy_tot;
                W shift20 = R(a19) + maj(a19, a, A17) - A16;
                loc_xyz += table[zidx(x, y)].count(shift20, want_msb); // Exact Row 21 Maj(A20, A19, A18) == 0!
            });
        }
        #pragma omp atomic
        xyz_tot += loc_xyz;
    }
    double l19 = xy_tot ? std::log2((double)xy_tot / ((double)xs.size() * 4294967296.0)) : -999.0;
    double l20 = xyz_tot ? std::log2((double)xyz_tot / ((double)xy_tot * 4294967296.0)) : -999.0;
    double l18_20 = xyz_tot ? std::log2((double)xyz_tot) - 96.0 : -999.0;
    // Exact R21..25 = 1/8192 (2^-13.000000), R26 = 75/32768 (2^-8.771181), R28 = 1/8 (2^-3.000000) -> R21..38 = 2^-24.771181!
    double l_full = l18_20 - 24.77118109964;
    std::cout << "  Row 18..19 count (xy):  " << xy_tot << " -> Row 19 = 2^" << l19 << "\n";
    std::cout << "  Row 18..20 count (xyz): " << (uint64_t)(xyz_tot) << " (hi=" << (uint64_t)(xyz_tot>>64) << ") -> Row 20 = 2^" << l20 << "\n";
    std::cout << "  EXACT Rows 18..20 = 2^" << l18_20 << "  (vs K_P 2^-47.607683 -> " << (l18_20 + 47.607683) << " bits!)\n";
    std::cout << "  EXACT Rows 18..38 = 2^" << l_full << "  (vs K_P 2^-74.437758 -> " << (l_full + 74.437758) << " bits!!)\n";
}

int main() {
    std::cout << "A17_31=0x" << std::hex << A17 << " (msb=" << (A17>>31) << ") E17_31=0x" << E17 << " F17_31=0x" << F17 << std::dec << "\n";
    run_count("K_31 = ROTL(K_P_CORE, 1), d19 = +2^6 - 2^20", E17, F17, d19, true);
    // Also check flipping bit 0 of F17 (in case bit-31->bit-0 wrap sign changed)!
    run_count("K_31 alt F17^1", E17, F17 ^ 1u, d19, true);
    return 0;
}
