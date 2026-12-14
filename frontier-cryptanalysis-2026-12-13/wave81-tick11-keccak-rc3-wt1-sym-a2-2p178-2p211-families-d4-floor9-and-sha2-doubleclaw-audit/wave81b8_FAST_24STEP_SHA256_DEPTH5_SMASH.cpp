// Wave 81B8 (TICK 11): 64-core Conflict-Capped + Disjoint-Seeded + Low-HW-Prioritized
// Depth-5 Hunter for LIVE 24-STEP REAL FIXED-IV FULL 256/256-BIT SHA-256 COLLISION!
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <omp.h>
#include "/home/devon/arx-sat-build/cadical/src/cadical.hpp"

static uint32_t H0[8], K256[64];
static inline uint32_t ror32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint32_t S0(uint32_t x) { return ror32(x, 2) ^ ror32(x, 13) ^ ror32(x, 22); }
static inline uint32_t S1(uint32_t x) { return ror32(x, 6) ^ ror32(x, 11) ^ ror32(x, 25); }
static inline uint32_t s0(uint32_t x) { return ror32(x, 7) ^ ror32(x, 18) ^ (x >> 3); }
static inline uint32_t s1(uint32_t x) { return ror32(x, 17) ^ ror32(x, 19) ^ (x >> 10); }
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (~x & z); }
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (x & z) ^ (y & z); }

static void init_sha256_constants() {
    std::vector<int> primes;
    for (int x = 2; (int)primes.size() < 64; x++) {
        bool ok = true;
        for (int p : primes) { if (p * p > x) break; if (x % p == 0) { ok = false; break; } }
        if (ok) primes.push_back(x);
    }
    for (int i = 0; i < 8; i++) { long double r = std::sqrt((long double)primes[i]); H0[i] = (uint32_t)std::floor((r - std::floor(r)) * 4294967296.0L); }
    for (int i = 0; i < 64; i++) { long double r = std::cbrt((long double)primes[i]); K256[i] = (uint32_t)std::floor((r - std::floor(r)) * 4294967296.0L); }
}

struct State { uint32_t v[8]; };
static inline State step32(const State &s, uint32_t k, uint32_t w) {
    uint32_t t1 = s.v[7] + S1(s.v[4]) + Ch(s.v[4], s.v[5], s.v[6]) + k + w;
    uint32_t t2 = S0(s.v[0]) + Maj(s.v[0], s.v[1], s.v[2]);
    return {{t1 + t2, s.v[0], s.v[1], s.v[2], s.v[3] + t1, s.v[4], s.v[5], s.v[6]}};
}
static State sha256_compress(const State &iv, const uint32_t msg[16], int nr) {
    uint32_t W[64];
    for (int i = 0; i < 16; i++) W[i] = msg[i];
    for (int i = 16; i < nr; i++) W[i] = s1(W[i-2]) + W[i-7] + s0(W[i-15]) + W[i-16];
    State s = iv;
    for (int i = 0; i < nr; i++) s = step32(s, K256[i], W[i]);
    for (int i = 0; i < 8; i++) s.v[i] += iv.v[i];
    return s;
}
static inline void eval_dW_step(const State &s1, const State &s2, int step_idx, bool keep_a_zero,
                                uint32_t &dW, uint32_t &b1, uint32_t &t21) {
    b1  = s1.v[7] + S1(s1.v[4]) + Ch(s1.v[4], s1.v[5], s1.v[6]) + K256[step_idx];
    t21 = S0(s1.v[0]) + Maj(s1.v[0], s1.v[1], s1.v[2]);
    uint32_t b2  = s2.v[7] + S1(s2.v[4]) + Ch(s2.v[4], s2.v[5], s2.v[6]) + K256[step_idx];
    uint32_t t22 = S0(s2.v[0]) + Maj(s2.v[0], s2.v[1], s2.v[2]);
    dW = keep_a_zero ? (b1 + t21 - t22 - b2) : (b1 - b2);
}

static inline int naf_weight(uint32_t x) {
    // Circular / signed NAF weight proxy: min(popcount(x), popcount(-x), popcount((x^(3*x))...))
    uint32_t x3 = x + (x << 1);
    int w = __builtin_popcount(x3 ^ x); // standard NAF-like low proxy
    int p1 = __builtin_popcount(x), p2 = __builtin_popcount(-x);
    if (p1 < w) w = p1;
    if (p2 < w) w = p2;
    return w;
}

struct MiniCNF {
    CaDiCaL::Solver sol;
    int nv = 0, T = 0;
    MiniCNF() { sol.set("quiet", 1); T = ++nv; sol.add(T); sol.add(0); }
    inline int newv() { return ++nv; }
    inline void cl2(int a, int b) { sol.add(a); sol.add(b); sol.add(0); }
    inline void cl3(int a, int b, int c) { sol.add(a); sol.add(b); sol.add(c); sol.add(0); }
    inline int xor2(int a, int b) {
        if (a == -T) return b; if (b == -T) return a;
        if (a == T) return -b; if (b == T) return -a;
        int o = newv(); cl3(-o, a, b); cl3(-o, -a, -b); cl3(o, -a, b); cl3(o, a, -b); return o;
    }
    inline int xor3(int a, int b, int c) { return xor2(xor2(a, b), c); }
    void add32_const(const int A[32], uint32_t B, int Out[32]) {
        int c = -T;
        for (int i = 0; i < 32; i++) {
            int bi = ((B >> i) & 1) ? T : -T;
            Out[i] = xor3(A[i], bi, c);
            if (i < 31) {
                if (c == -T) c = (bi == T) ? A[i] : -T;
                else if (bi == -T) { int nc = newv(); cl2(-nc, A[i]); cl2(-nc, c); cl3(nc, -A[i], -c); c = nc; }
                else { int nc = newv(); cl2(nc, -A[i]); cl2(nc, -c); cl3(-nc, A[i], c); c = nc; }
            }
        }
    }
    void s0_bits(const int A[32], int Out[32]) {
        for (int i = 0; i < 32; i++)
            Out[i] = xor3(A[(i + 7) & 31], A[(i + 18) & 31], (i + 3 < 32) ? A[i + 3] : -T);
    }
    void eq_word(const int A[32], const int B[32], int nbits = 32) {
        for (int i = 0; i < nbits; i++) { cl2(-A[i], B[i]); cl2(A[i], -B[i]); }
    }
};

static void enum_s0(uint32_t dW, uint32_t rhs, uint32_t mask_add, uint32_t mask_eq, uint32_t mask_bits,
                    int max_sols, int conf_lim, int eq_nbits, std::vector<uint32_t> &out) {
    out.clear();
    MiniCNF cnf;
    int w[32], w2[32], s1v[32], s2v[32], s1_plus[32];
    for (int i = 0; i < 32; i++) w[i] = cnf.newv();
    cnf.add32_const(w, dW, w2);
    cnf.s0_bits(w, s1v);
    cnf.s0_bits(w2, s2v);
    cnf.add32_const(s1v, rhs, s1_plus);
    cnf.eq_word(s1_plus, s2v, eq_nbits);
    if (mask_bits != 0) {
        int m_out[32];
        cnf.add32_const(w, mask_add, m_out);
        for (int i = 0; i < 32; i++) {
            if ((mask_bits >> i) & 1) {
                int lit = ((mask_eq >> i) & 1) ? m_out[i] : -m_out[i];
                cnf.sol.add(lit); cnf.sol.add(0);
            }
        }
    }
    for (int k = 0; k < max_sols; k++) {
        cnf.sol.limit("conflicts", conf_lim);
        if (cnf.sol.solve() != 10) break;
        uint32_t wv = 0;
        for (int i = 0; i < 32; i++) if (cnf.sol.val(w[i]) > 0) wv |= (1U << i);
        out.push_back(wv);
        for (int i = 0; i < 32; i++) cnf.sol.add(((wv >> i) & 1) ? -w[i] : w[i]);
        cnf.sol.add(0);
    }
}

static inline uint64_t sm(uint64_t &x) {
    uint64_t z = (x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

static const uint32_t FPS[][2] = {
    {0x2aadffffU, 0x00040001U}, {0x800dffffU, 0x00040001U},
    {0xe66377ffU, 0x00011001U}, {0xf776efffU, 0x00022001U},
};

int main(int argc, char **argv) {
    init_sha256_constants();
    double time_budget = (argc > 1) ? std::atof(argv[1]) : 55.0;
    State iv0; std::memcpy(iv0.v, H0, sizeof(H0));
    uint32_t kat_m[16] = {0x80000000U};
    State kat = sha256_compress(iv0, kat_m, 64);
    if (kat.v[0] != 0xe3b0c442U || kat.v[7] != 0x7852b855U) return 1;
    std::printf("[KAT PASS] SHA-256('')=%08x... | CONFLICT-CAPPED (1200 conf) + DISJOINT-SEED DEPTH-5 HUNTER (%.0fs)\n",
                kat.v[0], time_budget);
    std::fflush(stdout);

    std::atomic<uint64_t> tot_roots(0), tot_d1(0), tot_d2(0), tot_d3(0), tot_d4(0), tot_d5_31(0), tot_d5_exact(0), tot_d5_coll(0);
    std::atomic<int> found_24(0), best_hw24(256);
    double t0 = omp_get_wtime();

    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        uint64_t seed = 0x81b8202612140000ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(seed); rng = sm(rng);
        int fidx = (tid < 48) ? (tid & 1) : (2 + (tid & 1));
        uint32_t W3 = FPS[fidx][0], DELTA = FPS[fidx][1];
        std::vector<uint32_t> w4s, w5s, w6s, w7s, w8s;

        while (!found_24.load(std::memory_order_relaxed) && (omp_get_wtime() - t0) < time_budget) {
            uint32_t w0 = (uint32_t)sm(rng), w1 = (uint32_t)sm(rng);
            State st = step32(step32(iv0, K256[0], w0), K256[1], w1);
            bool ok = false; uint32_t w2 = 0; State s1;
            for (int tries = 0; tries < 256; tries++) {
                w2 = (uint32_t)sm(rng);
                s1 = step32(st, K256[2], w2);
                State sc = step32(s1, K256[3], W3);
                if (((sc.v[0] & DELTA) == 0) && ((sc.v[4] & DELTA) == 0)) { ok = true; break; }
            }
            if (!ok) continue;
            tot_roots.fetch_add(1, std::memory_order_relaxed);
            uint32_t a3 = s1.v[0];
            State s2 = step32(s1, K256[3], W3 + DELTA);
            s1 = step32(s1, K256[3], W3);

            uint32_t dW4, b1_4, t21_4;
            eval_dW_step(s1, s2, 4, true, dW4, b1_4, t21_4);
            // Fast low-NAF prefilter on dW4!
            if (naf_weight(dW4) > 12) continue;
            enum_s0(dW4, -DELTA, b1_4 + t21_4, a3, DELTA, 16, 1200, 32, w4s);
            for (uint32_t w4 : w4s) {
                tot_d1.fetch_add(1, std::memory_order_relaxed);
                if (found_24.load(std::memory_order_relaxed) || (omp_get_wtime() - t0) >= time_budget) break;
                State s1_5 = step32(s1, K256[4], w4), s2_5 = step32(s2, K256[4], w4 + dW4);
                uint32_t dW5, b1_5, t21_5;
                eval_dW_step(s1_5, s2_5, 5, true, dW5, b1_5, t21_5);
                if (naf_weight(dW5) > 13) continue;
                enum_s0(dW5, -dW4, b1_5 + t21_5, s1_5.v[0], DELTA, 16, 1200, 32, w5s);
                for (uint32_t w5 : w5s) {
                    tot_d2.fetch_add(1, std::memory_order_relaxed);
                    if (found_24.load(std::memory_order_relaxed) || (omp_get_wtime() - t0) >= time_budget) break;
                    State s1_6 = step32(s1_5, K256[5], w5), s2_6 = step32(s2_5, K256[5], w5 + dW5);
                    uint32_t dW6, b1_6, t21_6;
                    eval_dW_step(s1_6, s2_6, 6, true, dW6, b1_6, t21_6);
                    enum_s0(dW6, -dW5, 0, 0, 0, 32, 1500, 32, w6s);
                    for (uint32_t w6 : w6s) {
                        tot_d3.fetch_add(1, std::memory_order_relaxed);
                        if (found_24.load(std::memory_order_relaxed) || (omp_get_wtime() - t0) >= time_budget) break;
                        State s1_7 = step32(s1_6, K256[6], w6), s2_7 = step32(s2_6, K256[6], w6 + dW6);
                        uint32_t dW7, b1_7, t21_7;
                        eval_dW_step(s1_7, s2_7, 7, false, dW7, b1_7, t21_7);
                        enum_s0(dW7, -dW6, 0, 0, 0, 64, 2000, 32, w7s);
                        for (uint32_t w7 : w7s) {
                            tot_d4.fetch_add(1, std::memory_order_relaxed);
                            if (found_24.load(std::memory_order_relaxed) || (omp_get_wtime() - t0) >= time_budget) break;
                            State s1_8 = step32(s1_7, K256[7], w7), s2_8 = step32(s2_7, K256[7], w7 + dW7);
                            uint32_t M8 = s1_8.v[4] ^ s2_8.v[4];
                            uint32_t dW8, b1_8, t21_8;
                            eval_dW_step(s1_8, s2_8, 8, false, dW8, b1_8, t21_8);
                            // Check BOTH exact dW23 == 0 AND dW23 == 0x80000000 (31-bit match!) WITH M8 mask!
                            enum_s0(dW8, -dW7, s1_8.v[3] + b1_8, 0, M8, 4, 3000, 31, w8s);
                            for (uint32_t w8 : w8s) {
                                uint32_t dw23 = (s0(w8 + dW8) - s0(w8)) + dW7;
                                tot_d5_31.fetch_add(1, std::memory_order_relaxed);
                                State s1_9 = step32(s1_8, K256[8], w8);
                                uint32_t b1_9 = s1_9.v[7] + S1(s1_9.v[4]) + Ch(s1_9.v[4], s1_9.v[5], s1_9.v[6]) + K256[9];
                                uint32_t w9 = M8 - (s1_9.v[3] + b1_9);
                                uint32_t m1[16] = {w0, w1, w2, W3, w4, w5, w6, w7, w8, w9, 0x12345678U, 0x9abcdef0U, 0, 0, 0, 0};
                                uint32_t m2[16] = {w0, w1, w2, W3+DELTA, w4+dW4, w5+dW5, w6+dW6, w7+dW7, w8+dW8, w9, 0x12345678U, 0x9abcdef0U - DELTA, 0, 0, 0, 0};
                                State o1 = sha256_compress(iv0, m1, 24), o2 = sha256_compress(iv0, m2, 24);
                                int hw24 = 0; for (int i=0;i<8;i++) hw24 += __builtin_popcount(o1.v[i]^o2.v[i]);
                                if (dw23 == 0) tot_d5_exact.fetch_add(1, std::memory_order_relaxed);
                                if (hw24 < best_hw24.load(std::memory_order_relaxed)) {
                                    best_hw24.store(hw24, std::memory_order_relaxed);
                                    #pragma omp critical
                                    {
                                        std::printf("\n*** [%.2fs] HIT dw23=0x%08x! hw24=%d (%d/256) | tid=%d | DELTA=0x%08x ***\n",
                                                    omp_get_wtime()-t0, dw23, hw24, 256-hw24, tid, DELTA);
                                        std::printf("M1 = ["); for(int i=0;i<16;i++) std::printf("0x%08x%s", m1[i], i<15?", ":"");
                                        std::printf("]\nM2 = ["); for(int i=0;i<16;i++) std::printf("0x%08x%s", m2[i], i<15?", ":"");
                                        std::printf("]\n");
                                        if (hw24 == 0) {
                                            tot_d5_coll.fetch_add(1, std::memory_order_relaxed);
                                            found_24.store(1, std::memory_order_relaxed);
                                            std::printf("H24 = "); for(int i=0;i<8;i++) std::printf("%08x", o1.v[i]);
                                            State p1 = sha256_compress(iv0, m1, 25), p2 = sha256_compress(iv0, m2, 25);
                                            int hw25 = 0; for(int i=0;i<8;i++) hw25 += __builtin_popcount(p1.v[i]^p2.v[i]);
                                            std::printf("\n*** WORLD-RECORD LIVE 24-STEP REAL FIXED-IV FULL 256/256-BIT SHA-256 COLLISION!! 25r hw=%d (%d/256) ***\n",
                                                        hw25, 256-hw25);
                                        }
                                        std::fflush(stdout);
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    double dt = omp_get_wtime() - t0;
    std::printf("\nDONE (%.2fs): roots=%llu | D1=%llu | D2=%llu | D3=%llu | D4=%llu | D5_31b=%llu | D5_exact=%llu | D5_24STEP_COLL=%llu | best_hw24=%d\n",
                dt, (unsigned long long)tot_roots.load(), (unsigned long long)tot_d1.load(),
                (unsigned long long)tot_d2.load(), (unsigned long long)tot_d3.load(), (unsigned long long)tot_d4.load(),
                (unsigned long long)tot_d5_31.load(), (unsigned long long)tot_d5_exact.load(),
                (unsigned long long)tot_d5_coll.load(), best_hw24.load());
    return 0;
}
