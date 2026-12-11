// Count only the six-row event K_P in arXiv:2611.38903v1, section 6.1.
// No message search, samples or floating-point arithmetic. Step numbers are zero-based.
#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <vector>

using W = uint32_t;
using Count = uint64_t;
constexpr W H = 1u << 30;
constexpr W Y = 0x00080020, Z = 0x03010000; // unequal E positions at 19,20
constexpr W A14 = 0xbd4f5653, A15 = 0x269f8f4f, A16 = 0xcc8fd4cb, A17 = 0xce7b54b4;
constexpr W B16 = 0xc98ed4cb, E16 = 0x9776869e, F16 = 0x9776879e;
constexpr W E17 = 0x771adf7e, F17 = 0xf798437f;
constexpr W d19 = 0x20u - 0x80000u;
constexpr W S(W x) { return std::rotr(x, 6) ^ std::rotr(x, 11) ^ std::rotr(x, 25); }
constexpr W R(W x) { return std::rotr(x, 2) ^ std::rotr(x, 13) ^ std::rotr(x, 22); }
constexpr W ch(W x, W y, W z) { return (x & y) ^ (~x & z); }
constexpr W maj(W x, W y, W z) { return (x & y) ^ (x & z) ^ (y & z); }
constexpr W ds(W x, W d) { return S(x ^ d) - S(x); }
// S(x xor d) xor S(x) = S(d); only output bits in S(d) can affect ds.
constexpr W reads(W d) { return std::rotl(S(d),6) | std::rotl(S(d),11) | std::rotl(S(d),25); }

// Visit exactly the submasks of free, including the empty submask.
template<class F> void each(W free, F f) {
    W x = 0;
    do { f(x); x = (x - free) & free; } while (x);
}

// Row 18 plus the modular-difference tests at 19. Delta = second minus first.
bool ok18(W x) {
    W a = x - A14 + R(A17) + maj(A17,A16,A15);
    W b = x - 0xfd4b5673u + R(A17) + maj(A17,B16,0x36998e6fu);
    if ((a ^ b) != H || !(a & H)) return false;
    if (((a ^ A17) & 0x45010000) || ((a ^ (A17 >> 11)) & 0x400)) return false;
    if (!((a ^ (a >> 12)) & 0x80) || !((a ^ (a >> 9)) & 0x200)) return false;
    W de = (0x36998e6fu - A15) + (0xc2c3ec33u - 0xd2c3ec33u)
         + ch(x,F17,F16) - ch(x,E17,E16);
    W da = de - (0x36998e6fu - A15) + R(b) - R(a) + maj(b,A17,B16) - maj(a,A17,A16);
    return de == d19 && da == 0;
}

// Count admissible z=E20 via a sorted multiset modulo 2^31. This retains
// BOTH choices of bit 31. A20[30]=1 selects a semicircle, shifted by c.
struct Histogram {
    std::vector<W> low;
    void add(W z) { low.push_back(z & (2*H-1)); }
    void finish() { std::sort(low.begin(),low.end()); }
    Count count(W c) const {
        W start = (H-c) & (2*H-1);
        W left = start & (H-1);
        auto first = std::lower_bound(low.begin(),low.end(),left);
        auto last = std::lower_bound(first,low.end(),left+H);
        Count n = last-first;
        return (start & H) ? low.size()-n : n;
    }
};

// Secondary audit: separately require the signed output changes of S(E19),
// S(E20) and Ch(E20,E19,E18) seen in the public Table 12 pair. This is
// NOT the full strict event. Equal XOR masks make modular deltas sufficient
// for S except at the MSB; we explicitly compare the MSB direction too.
constexpr W x0=0x483e6228, y0=0x75abcc17, z0=0x871393a5;
bool same_sign(W a, W b, W c, W d) {
    return (a ^ b) == (c ^ d) && ((a ^ c) & (a ^ b)) == 0;
}

int main() {
    constexpr W xf = 0x80839d01u | 0x80020u;
    constexpr W xv = 0x20000 | (E17 & 0x80020);
    static_assert(std::popcount(xf)==12);
    std::vector<W> xs;
    each(~xf,[&](W x) { if (ok18(x|xv)) xs.push_back(x|xv); });
    constexpr W yr = Y | reads(Y) | (E17 ^ F17);
    static_assert(!(yr & H) && !(Y & (E17 ^ F17)));
    std::vector<W> ys;
    each(yr & ~Y,[&](W y) {
        y |= 0x80000;
        // X and E17 agree at both changed positions of y, hence x can
        // be replaced by E17 here, independently of which x passed row 18.
        W delta = ds(y,Y) + ch(y^Y,E17,F17) - ch(y,E17,E17);
        if (delta + (B16-A16) + (F16-E16) == 0u-Z) ys.push_back(y);
    });
    std::cout << "X count " << xs.size() << " Y projections " << ys.size()
              << " on " << std::popcount(yr) << " bits\n";

    // Row 21 depends on x and y only at Z, since (Y & Z) == 0.
    constexpr W zr = Z | reads(Z) | Y;
    std::array<std::array<Histogram,2>,32> table;
    auto index = [](W x,W y) { return ((x>>24)&3)*8 + ((y>>24)&3)*2 + ((y>>16)&1); };
    each(Z & ~0x10000u,[&](W x) { each(Z,[&](W p) {
        W y=p|0x80000;
        auto &hist=table[index(x,y)];
        each(zr & ~Z,[&](W z) {
            z |= Z;
            W first=ch(z,y,x), second=ch(z^Z,y^Y,x);
            if (ds(z,Z) + second-first + F17-E17 != 0) return;
            bool same = same_sign(S(z),S(z^Z),S(z0),S(z0^Z)) &&
                same_sign(first,second,ch(z0,y0,x0),ch(z0^Z,y0^Y,x0));
            each(~zr,[&](W r) {
                hist[0].add(z|r);
                if (same) hist[1].add(z|r);
            });
        });
        for (auto &h:hist) h.finish();
    }); });

    // Once row 19 has no A difference, the only Maj changes possible at
    // rows 20 and 21 are at bit 30. Avoiding them requires A19[30] and
    // A20[30] both equal A17[30]=1. At rows 22,23 the A equalities follow.
    static_assert((A17&H) && (B16-A16)==0u-Z);
    Count xy=0, xyz=0, separate=0;
    #pragma omp parallel for reduction(+:xy,xyz,separate) schedule(static)
    for (size_t i=0;i<xs.size();++i) {
        W x=xs[i], a=x-A14+R(A17)+maj(A17,A16,A15);
        W shift=R(a)+maj(a,A17,A16)-A15;
        for (W base:ys) {
            bool same=same_sign(S(base),S(base^Y),S(y0),S(y0^Y));
            each(~(yr|H),[&](W r) {
                W y=base|r;
                if (!((y+shift)&H)) y^=H;
                W b=y+shift; // propagate the possible carry into bit 31
                ++xy;
                const auto &hist=table[index(x,y)];
                W c=R(b)+maj(b,a,A17)-A16;
                xyz+=hist[0].count(c);
                if (same) separate+=hist[1].count(c);
            });
        }
    }
    std::cout << "XY count " << xy << " XYZ count " << xyz << " separate " << separate << '\n';

    // U=E21, V=E22. The remaining dependence on z is through bit 30 only.
    constexpr W ur = Z | Y | H;
    constexpr W vr = H | reads(H) | Z;
    static_assert(std::popcount(ur)==6 && std::popcount(vr)==8);
    for (W bit : {0u,H}) {
        W y=0x80000,z=Z|bit;
        Count nu=0,nuv=0;
        each(ur,[&](W u) {
            if (ch(u,z^Z,y^Y)!=ch(u,z,y)) return;
            ++nu;
            each(vr & ~H,[&](W v) {
                v|=H;
                if (ds(v,H)+ch(v^H,u,z^Z)-ch(v,u,z)+d19==0) ++nuv;
            });
        });
        std::cout << "Z30=" << (bit>>30) << " U " << nu << "/64 UV " << nuv << "/16384 T 1/2\n";
    }
}
