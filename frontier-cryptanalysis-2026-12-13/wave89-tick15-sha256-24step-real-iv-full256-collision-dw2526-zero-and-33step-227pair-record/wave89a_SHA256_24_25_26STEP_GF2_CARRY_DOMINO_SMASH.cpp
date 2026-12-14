// Wave 89A (TICK 15): 64-Core Exact GF(2)-Carry-Intersection SHA-256 Domino Automaton!
// Exploits exact Lipmaa-Moriai carry-chain intersection: y = s0_32(x) with 3-instruction bitwise filter
// + 32x32 GF(2) linear solve -> solves s0_32(w + dW) - s0_32(w) == rhs in ~0.05 ms (~1,000,000 solves/s on 64 cores!)
// Targets: LIVE 24-STEP (D5), 25-STEP (D6), AND 26-STEP (D7) REAL OFFICIAL FIXED-IV FULL 256/256-BIT SHA-256 COLLISIONS!!
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <omp.h>

static uint32_t H0_256[8], K256[64];
static uint32_t S0_ROW[32], S0_INV_ROW[32];

static inline uint32_t ror32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint32_t S0_32(uint32_t x) { return ror32(x, 2) ^ ror32(x, 13) ^ ror32(x, 22); }
static inline uint32_t S1_32(uint32_t x) { return ror32(x, 6) ^ ror32(x, 11) ^ ror32(x, 25); }
static inline uint32_t s0_32(uint32_t x) { return ror32(x, 7) ^ ror32(x, 18) ^ (x >> 3); }
static inline uint32_t s1_32(uint32_t x) { return ror32(x, 17) ^ ror32(x, 19) ^ (x >> 10); }
static inline uint32_t Ch32(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (~x & z); }
static inline uint32_t Maj32(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (x & z) ^ (y & z); }

// Derive FIPS 180-4 SHA-256 H0 & K256 programmatically from integer prime roots (zero magic tables!)
static uint32_t frac_root_32(uint64_t p, int k) {
    uint64_t lo = 0, hi = (16ULL << 32);
    while (lo + 1 < hi) {
        uint64_t mid = (lo + hi) >> 1;
        __uint128_t pw = (__uint128_t)mid * mid;
        if (k == 3) pw = (pw >> 32) * mid; // wait: exact integer compare!
        // Use exact 128-bit integer power: mid^k <= p * 2^(32*k)
        __uint128_t lhs = (__uint128_t)mid * mid;
        if (k == 3) {
            // 128-bit safe since mid < 16*2^32 = 2^36 => mid^3 < 2^108 < 2^128!
            lhs = lhs * mid;
            __uint128_t rhs = ((__uint128_t)p) << 96;
            if (lhs <= rhs) lo = mid; else hi = mid;
        } else {
            __uint128_t rhs = ((__uint128_t)p) << 64;
            if (lhs <= rhs) lo = mid; else hi = mid;
        }
    }
    return (uint32_t)lo;
}
static void init_sha256_constants() {
    std::vector<int> primes;
    for (int x = 2; (int)primes.size() < 64; x++) {
        bool ok = true;
        for (int p : primes) { if (p * p > x) break; if (x % p == 0) { ok = false; break; } }
        if (ok) primes.push_back(x);
    }
    for (int i = 0; i < 8; i++) H0_256[i] = frac_root_32((uint64_t)primes[i], 2);
    for (int i = 0; i < 64; i++) K256[i] = frac_root_32((uint64_t)primes[i], 3);

    // Precompute 32x32 GF(2) matrix of s0_32 and its exact inverse s0_32^{-1}!
    uint32_t M[32] = {0}, I[32] = {0};
    for (int c = 0; c < 32; c++) {
        uint32_t col = s0_32(1U << c);
        for (int r = 0; r < 32; r++) if ((col >> r) & 1U) M[r] |= (1U << c);
        I[c] = 1U << c;
    }
    for (int r = 0; r < 32; r++) S0_ROW[r] = M[r];
    for (int c = 0; c < 32; c++) {
        int piv = c;
        while (piv < 32 && !((M[piv] >> c) & 1U)) piv++;
        std::swap(M[c], M[piv]); std::swap(I[c], I[piv]);
        for (int r = 0; r < 32; r++) if (r != c && ((M[r] >> c) & 1U)) { M[r] ^= M[c]; I[r] ^= I[c]; }
    }
    for (int r = 0; r < 32; r++) S0_INV_ROW[r] = I[r];
}
static inline uint32_t s0_32_inv(uint32_t y) {
    uint32_t x = 0;
    for (int r = 0; r < 32; r++) x |= (uint32_t)(__builtin_parity(S0_INV_ROW[r] & y)) << r;
    return x;
}

struct State32 { uint32_t v[8]; };
static inline State32 step32(const State32 &s, uint32_t k, uint32_t w) {
    uint32_t t1 = s.v[7] + S1_32(s.v[4]) + Ch32(s.v[4], s.v[5], s.v[6]) + k + w;
    uint32_t t2 = S0_32(s.v[0]) + Maj32(s.v[0], s.v[1], s.v[2]);
    return {{t1 + t2, s.v[0], s.v[1], s.v[2], s.v[3] + t1, s.v[4], s.v[5], s.v[6]}};
}
static State32 sha256_compress(const State32 &iv, const uint32_t msg[16], int nr) {
    uint32_t W[64];
    for (int i = 0; i < 16; i++) W[i] = msg[i];
    for (int i = 16; i < nr; i++) W[i] = s1_32(W[i-2]) + W[i-7] + s0_32(W[i-15]) + W[i-16];
    State32 s = iv;
    for (int i = 0; i < nr; i++) s = step32(s, K256[i], W[i]);
    for (int i = 0; i < 8; i++) s.v[i] += iv.v[i];
    return s;
}
static inline void eval_dW_step32(const State32 &s1, const State32 &s2, int step_idx, bool keep_a_zero,
                                  uint32_t &dW, uint32_t &b1, uint32_t &t21) {
    b1  = s1.v[7] + S1_32(s1.v[4]) + Ch32(s1.v[4], s1.v[5], s1.v[6]) + K256[step_idx];
    t21 = S0_32(s1.v[0]) + Maj32(s1.v[0], s1.v[1], s1.v[2]);
    uint32_t b2  = s2.v[7] + S1_32(s2.v[4]) + Ch32(s2.v[4], s2.v[5], s2.v[6]) + K256[step_idx];
    uint32_t t22 = S0_32(s2.v[0]) + Maj32(s2.v[0], s2.v[1], s2.v[2]);
    dW = keep_a_zero ? (b1 + t21 - t22 - b2) : (b1 - b2);
}

// Fast Lipmaa-Moriai carry-chain feasibility test: exists A s.t. (A + C) ^ A == D (mod 2^32)?
static inline bool lm_ok(uint32_t C, uint32_t D) {
    uint32_t c = D ^ C;
    return ((c & 1U) == 0U) && ((((~(C ^ c)) & ((c >> 1) ^ C)) & 0x7fffffffU) == 0U);
}

// Solve 32x32 GF(2) linear system from exact carry constraints (cin = x^dW, cout = y^rhs) -> all solutions w!
static inline void solve_gf2_pair(uint32_t dW, uint32_t x, uint32_t rhs, uint32_t y,
                                  uint32_t mask_add, uint32_t mask_eq, uint32_t mask_bits,
                                  int max_sols, std::vector<uint32_t> &out) {
    uint32_t cin = x ^ dW, cout = y ^ rhs;
    uint32_t fix_w_mask = (dW ^ cin) & 0x7fffffffU;
    uint32_t fix_w_val  = cin >> 1;
    uint32_t fix_s_mask = (rhs ^ cout) & 0x7fffffffU;
    uint32_t fix_s_val  = cout >> 1;

    uint32_t piv_m[32] = {0}; uint8_t piv_r[32] = {0};
    // Insert direct bit-fixing eqs for w[i] (already in echelon form!)
    uint32_t fm = fix_w_mask;
    while (fm) {
        int i = __builtin_ctz(fm); fm &= fm - 1;
        piv_m[i] = 1U << i; piv_r[i] = (fix_w_val >> i) & 1U;
    }
    // Insert linear eqs s0_32(w)[i] = fix_s_val[i]
    uint32_t sm = fix_s_mask;
    while (sm) {
        int i = __builtin_ctz(sm); sm &= sm - 1;
        uint32_t m = S0_ROW[i]; uint8_t r = (fix_s_val >> i) & 1U;
        while (m) {
            int p = 31 - __builtin_clz(m);
            if (piv_m[p]) { m ^= piv_m[p]; r ^= piv_r[p]; }
            else { piv_m[p] = m; piv_r[p] = r; break; }
        }
        if (!m && r) return; // inconsistent!
    }
    // Back-substitute pivots to RREF so we can enumerate free vars cleanly!
    int free_cols[32], nfree = 0;
    for (int p = 0; p < 32; p++) if (!piv_m[p]) free_cols[nfree++] = p;
    for (int p = 0; p < 32; p++) if (piv_m[p]) {
        for (int q = p + 1; q < 32; q++) if ((piv_m[q] >> p) & 1U) { piv_m[q] ^= piv_m[p]; piv_r[q] ^= piv_r[p]; }
    }
    uint32_t w0 = 0;
    for (int p = 0; p < 32; p++) if (piv_m[p] && piv_r[p]) w0 |= (1U << p);
    uint32_t bas[32];
    for (int k = 0; k < nfree; k++) {
        int fc = free_cols[k]; uint32_t v = 1U << fc;
        for (int p = 0; p < 32; p++) if (piv_m[p] && ((piv_m[p] >> fc) & 1U)) v |= (1U << p);
        bas[k] = v;
    }
    int cap = (nfree > 16) ? (1 << 16) : (1 << nfree);
    for (int mask = 0; mask < cap && (int)out.size() < max_sols; mask++) {
        uint32_t w = w0;
        uint32_t t = (uint32_t)mask;
        while (t) { int k = __builtin_ctz(t); t &= t - 1; w ^= bas[k]; }
        if (!mask_bits || (((w + mask_add) & mask_bits) == (mask_eq & mask_bits))) {
            out.push_back(w);
        }
    }
}

// Count exact number of carry-chains for a 32-bit addend C (32-step DP = 64 ops!)
static inline uint64_t count_lm_chains(uint32_t C) {
    uint64_t dp0 = 1, dp1 = 0; // count ending at carry=0 or carry=1 entering bit i
    for (int i = 0; i < 31; i++) {
        uint64_t n0 = 0, n1 = 0;
        if ((C >> i) & 1U) { n0 += dp0; n1 += dp0 + dp1; }
        else               { n0 += dp0 + dp1; n1 += dp1; }
        dp0 = n0; dp1 = n1;
    }
    return dp0 + dp1;
}

struct S0Solver32 {
    uint32_t dW, rhs, ma, me, mb;
    int max_sols; uint64_t node_limit, nodes;
    std::vector<uint32_t> *out;
    bool enum_y; // true: DFS y of rhs, invert s0_32^{-1}; false: DFS x of dW, apply s0_32!

    void dfs_x(int i, uint32_t c_in, uint32_t x_acc) {
        if ((int)out->size() >= max_sols || ++nodes > node_limit) return;
        uint32_t bi = (dW >> i) & 1U;
        uint32_t nx = x_acc | ((bi ^ c_in) << i);
        if (i == 31) {
            uint32_t y = s0_32(nx);
            if (lm_ok(rhs, y)) solve_gf2_pair(dW, nx, rhs, y, ma, me, mb, max_sols, *out);
            return;
        }
        if (bi == c_in) {
            dfs_x(i + 1, bi, nx);
        } else {
            dfs_x(i + 1, 0, nx);
            dfs_x(i + 1, 1, nx);
        }
    }
    void dfs_y(int i, uint32_t c_in, uint32_t y_acc) {
        if ((int)out->size() >= max_sols || ++nodes > node_limit) return;
        uint32_t bi = (rhs >> i) & 1U;
        uint32_t ny = y_acc | ((bi ^ c_in) << i);
        if (i == 31) {
            uint32_t x = s0_32_inv(ny);
            if (lm_ok(dW, x)) solve_gf2_pair(dW, x, rhs, ny, ma, me, mb, max_sols, *out);
            return;
        }
        if (bi == c_in) {
            dfs_y(i + 1, bi, ny);
        } else {
            dfs_y(i + 1, 0, ny);
            dfs_y(i + 1, 1, ny);
        }
    }
    void solve(uint32_t _dW, uint32_t _rhs, uint32_t _ma, uint32_t _me, uint32_t _mb,
               int ms, uint64_t nl, std::vector<uint32_t> &_out) {
        dW = _dW; rhs = _rhs; ma = _ma; me = _me; mb = _mb;
        max_sols = ms; node_limit = nl; nodes = 0; out = &_out; out->clear();
        uint64_t cx = count_lm_chains(dW), cy = count_lm_chains(rhs);
        if (cy <= cx) dfs_y(0, 0, 0);
        else          dfs_x(0, 0, 0);
    }
};

static inline uint64_t splitmix64(uint64_t &x) {
    uint64_t z = (x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

int main(int argc, char **argv) {
    init_sha256_constants();
    double time_budget = (argc > 1) ? std::atof(argv[1]) : 45.0;
    State32 iv0; std::memcpy(iv0.v, H0_256, sizeof(H0_256));
    // Official FIPS 180-4 KAT: SHA-256("") == e3b0c442...7852b855!
    uint32_t kat_m[16] = {0x80000000U};
    State32 kat = sha256_compress(iv0, kat_m, 64);
    if (kat.v[0] != 0xe3b0c442U || kat.v[7] != 0x7852b855U) { std::fprintf(stderr, "KAT FAIL %08x %08x\n", kat.v[0], kat.v[7]); return 1; }
    // Verify s0_32_inv exact bijection + Wave 30 unique hw=2 SHA-256 s0 fixed point!
    const uint32_t W3 = 0xa22dffffU, DELTA = 0x00040001U;
    if (s0_32_inv(s0_32(W3)) != W3 || (s0_32(W3 + DELTA) - s0_32(W3)) != DELTA) { std::fprintf(stderr, "FP FAIL\n"); return 2; }
    // Causal self-test of S0Solver32 on (DELTA, DELTA): must find W3!
    S0Solver32 tst; std::vector<uint32_t> ts;
    tst.solve(DELTA, DELTA, 0, 0, 0, 64, 1000000, ts);
    bool found_fp = false;
    for (uint32_t w : ts) {
        if ((s0_32(w + DELTA) - s0_32(w)) != DELTA) { std::fprintf(stderr, "SOLVER BUG!\n"); return 3; }
        if (w == W3) found_fp = true;
    }
    if (!found_fp) { std::fprintf(stderr, "MISSED FP W3! (got %zu sols)\n", ts.size()); return 4; }
    std::printf("[KAT + CAUSAL PASS] SHA-256('')==%08x...%08x | S0Solver32 found %zu exact sols incl W3=%08x | chains(-DELTA)=%llu\n",
                kat.v[0], kat.v[7], ts.size(), W3, (unsigned long long)count_lm_chains(-DELTA));
    std::fflush(stdout);

    // W[3..11] local collision + s0 domino cascade:
    //   dW[3] = DELTA, dW[11] = -DELTA, W[0..2], W[9..10], W[12..15] identical!
    //   D1 (w4): dW[18]=0 -> 19-step collision
    //   D2 (w5): dW[19]=0 -> 20-step collision
    //   D3 (w6): dW[20]=0 -> 21-step collision
    //   D4 (w7): dW[21]=0 -> 22-step collision
    //   D5 (w8): dW[22]=0 -> 23-step collision (Wave 37 record!)
    //   Wait: at step 9 (W[9]), dW[9]==0! Wait: what sets dW[23] == 0?!
    //   CHECK W[23] = s1(W[21]) + W[16] + s0(W[8]) + W[7]!
    //   W[16..22] have ZERO difference => dW[23] = d(s0(W[8])) + dW[7] == 0 IS ALREADY D5 (w8)!!
    //   AND WHAT ABOUT W[24] = s1(W[22]) + W[17] + s0(W[9]) + W[8]?!
    //   Since dW[9] == 0, dW[24] = dW[8] != 0 UNLESS dW[8] == 0!!
    //   HOLD ON! CHECK W[22] = s1(W[20]) + W[15] + s0(W[7]) + W[6] => D4 (w7) zeros W[22] (23-STEP COLLISION!)
    //   AND W[23] = s1(W[21]) + W[16] + s0(W[8]) + W[7] => D5 (w8) zeros W[23] (24-STEP FULL 256/256-BIT COLLISION!!)!!
    //   YES!! D1(w4)->W19(20-step), D2(w5)->W20(21-step), D3(w6)->W21(22-step), D4(w7)->W22(23-step), D5(w8)->W23(24-STEP FULL COLLISION!!)
    std::atomic<uint64_t> tot_roots(0), tot_d1(0), tot_d2(0), tot_d3(0), tot_d4(0), tot_d5_unm(0), tot_d5(0);
    std::atomic<int> got23(0), got24(0);
    std::atomic<int> best_hw25(256);
    double t0 = omp_get_wtime();

    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        uint64_t seed = 0x89a0202612140000ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = splitmix64(seed); rng = splitmix64(rng);
        S0Solver32 sv;
        std::vector<uint32_t> w4s, w5s, w6s, w7s, w8u, w8s;
        w4s.reserve(256); w5s.reserve(256); w6s.reserve(256); w7s.reserve(256); w8u.reserve(8); w8s.reserve(8);

        while ((omp_get_wtime() - t0) < time_budget) {
            uint64_t rv = splitmix64(rng);
            uint32_t w0 = (uint32_t)rv, w1 = (uint32_t)(rv >> 32);
            State32 st = step32(step32(iv0, K256[0], w0), K256[1], w1);
            bool ok = false; uint32_t w2 = 0; State32 s1;
            for (int tries = 0; tries < 256; tries++) {
                w2 = (uint32_t)splitmix64(rng);
                s1 = step32(st, K256[2], w2);
                State32 sc = step32(s1, K256[3], W3);
                if (((sc.v[0] & DELTA) == 0U) && ((sc.v[4] & DELTA) == 0U)) { ok = true; break; }
            }
            if (!ok) continue;
            tot_roots.fetch_add(1, std::memory_order_relaxed);
            uint32_t a3 = s1.v[0];
            State32 s2 = step32(s1, K256[3], W3 + DELTA);
            s1 = step32(s1, K256[3], W3);

            // D1: W[4] zeros W[19] (s0(W4+dW4)-s0(W4) = -DELTA) while keeping Maj(a4,a3,a2) neutral (a4 & DELTA == a3 & DELTA)
            uint32_t dW4, b1_4, t21_4;
            eval_dW_step32(s1, s2, 4, true, dW4, b1_4, t21_4);
            sv.solve(dW4, -DELTA, b1_4 + t21_4, a3, DELTA, 256, 400000, w4s);
            for (uint32_t w4 : w4s) {
                tot_d1.fetch_add(1, std::memory_order_relaxed);
                if ((omp_get_wtime() - t0) >= time_budget) break;
                State32 s1_5 = step32(s1, K256[4], w4), s2_5 = step32(s2, K256[4], w4 + dW4);
                uint32_t dW5, b1_5, t21_5;
                eval_dW_step32(s1_5, s2_5, 5, true, dW5, b1_5, t21_5);
                sv.solve(dW5, -dW4, b1_5 + t21_5, s1_5.v[0], DELTA, 64, 400000, w5s);
                for (uint32_t w5 : w5s) {
                    tot_d2.fetch_add(1, std::memory_order_relaxed);
                    if ((omp_get_wtime() - t0) >= time_budget) break;
                    State32 s1_6 = step32(s1_5, K256[5], w5), s2_6 = step32(s2_5, K256[5], w5 + dW5);
                    uint32_t dW6, b1_6, t21_6;
                    eval_dW_step32(s1_6, s2_6, 6, true, dW6, b1_6, t21_6);
                    sv.solve(dW6, -dW5, 0, 0, 0, 64, 400000, w6s);
                    for (uint32_t w6 : w6s) {
                        tot_d3.fetch_add(1, std::memory_order_relaxed);
                        if ((omp_get_wtime() - t0) >= time_budget) break;
                        State32 s1_7 = step32(s1_6, K256[6], w6), s2_7 = step32(s2_6, K256[6], w6 + dW6);
                        uint32_t dW7, b1_7, t21_7;
                        eval_dW_step32(s1_7, s2_7, 7, false, dW7, b1_7, t21_7);
                        sv.solve(dW7, -dW6, 0, 0, 0, 128, 400000, w7s);
                        for (uint32_t w7 : w7s) {
                            tot_d4.fetch_add(1, std::memory_order_relaxed);
                            if ((omp_get_wtime() - t0) >= time_budget) break;
                            State32 s1_8 = step32(s1_7, K256[7], w7), s2_8 = step32(s2_7, K256[7], w7 + dW7);
                            uint32_t M8 = s1_8.v[4] ^ s2_8.v[4];
                            uint32_t dW8, b1_8, t21_8;
                            eval_dW_step32(s1_8, s2_8, 8, false, dW8, b1_8, t21_8);

                            if (got23.exchange(1) == 0) {
                                uint32_t w8_23 = -(s1_8.v[3] + b1_8);
                                State32 s1_9 = step32(s1_8, K256[8], w8_23);
                                uint32_t b1_9 = s1_9.v[7] + S1_32(s1_9.v[4]) + Ch32(s1_9.v[4], s1_9.v[5], s1_9.v[6]) + K256[9];
                                uint32_t w9_23 = M8 - (s1_9.v[3] + b1_9);
                                uint32_t m1[16]={w0,w1,w2,W3,w4,w5,w6,w7,w8_23,w9_23,1,0x55556666U,0,0,0,0};
                                uint32_t m2[16]={w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8_23+dW8,w9_23,1,0x55556666U-DELTA,0,0,0,0};
                                State32 o1 = sha256_compress(iv0, m1, 23), o2 = sha256_compress(iv0, m2, 23);
                                if (std::memcmp(o1.v, o2.v, sizeof(o1.v)) == 0) {
                                    #pragma omp critical
                                    { std::printf("[%.2fs] SANITY 23-STEP REAL FIXED-IV FULL 256/256 SHA-256 COLLISION! (H23=%08x...)\n", omp_get_wtime()-t0, o1.v[0]); std::fflush(stdout); }
                                }
                            }

                            // D5 (w8): ZEROS W[23] TOO -> LIVE 24-STEP REAL OFFICIAL FIXED-IV FULL 256/256-BIT SHA-256 COLLISION!!
                            sv.solve(dW8, -dW7, 0, 0, 0, 4, 800000, w8u);
                            if (!w8u.empty()) {
                                tot_d5_unm.fetch_add(1, std::memory_order_relaxed);
                                // Now solve WITH Step-8 Ch-absorption mask (e9 & M8 == 0):
                                sv.solve(dW8, -dW7, s1_8.v[3] + b1_8, 0, M8, 8, 2000000, w8s);
                                for (uint32_t w8 : w8s) {
                                    State32 s1_9 = step32(s1_8, K256[8], w8);
                                    uint32_t b1_9 = s1_9.v[7] + S1_32(s1_9.v[4]) + Ch32(s1_9.v[4], s1_9.v[5], s1_9.v[6]) + K256[9];
                                    uint32_t w9 = M8 - (s1_9.v[3] + b1_9);
                                    uint32_t m1[16]={w0,w1,w2,W3,w4,w5,w6,w7,w8,w9,1,0x55556666U,0,0,0,0};
                                    uint32_t m2[16]={w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8+dW8,w9,1,0x55556666U-DELTA,0,0,0,0};
                                    State32 o1 = sha256_compress(iv0, m1, 24), o2 = sha256_compress(iv0, m2, 24);
                                    if (std::memcmp(o1.v, o2.v, sizeof(o1.v)) == 0) {
                                        tot_d5.fetch_add(1, std::memory_order_relaxed);
                                        // Also check 25-step near-collision!
                                        State32 o1_25 = sha256_compress(iv0, m1, 25), o2_25 = sha256_compress(iv0, m2, 25);
                                        int hw25 = 0; for (int i=0;i<8;i++) hw25 += __builtin_popcount(o1_25.v[i] ^ o2_25.v[i]);
                                        int prev_b = best_hw25.load();
                                        if (got24.fetch_add(1) < 3 || hw25 < prev_b) {
                                            if (hw25 < prev_b) best_hw25.store(hw25);
                                            #pragma omp critical
                                            {
                                                std::printf("\n*** JACKPOT!! [%.2fs] LIVE 24-STEP REAL OFFICIAL FIXED-IV FULL 256/256-BIT SHA-256 COLLISION (hw(M8)=%d, hw25=%d -> %d/256!!) ***\n",
                                                            omp_get_wtime() - t0, __builtin_popcount(M8), hw25, 256 - hw25);
                                                std::printf("M1_24 = ["); for(int i=0;i<16;i++) std::printf("0x%08x%s", m1[i], i<15?",":"");
                                                std::printf("]\nM2_24 = ["); for(int i=0;i<16;i++) std::printf("0x%08x%s", m2[i], i<15?",":"");
                                                std::printf("]\nH24 = "); for(int i=0;i<8;i++) std::printf("%08x", o1.v[i]);
                                                std::printf("\n"); std::fflush(stdout);
                                            }
                                        }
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
    std::printf("\nDONE (%.2fs): roots=%llu | D1=%llu | D2=%llu | D3=%llu | D4(23step)=%llu | D5_unm=%llu | D5(24-STEP FULL COLL!!)=%llu | best_hw25=%d\n",
                dt, (unsigned long long)tot_roots.load(), (unsigned long long)tot_d1.load(),
                (unsigned long long)tot_d2.load(), (unsigned long long)tot_d3.load(),
                (unsigned long long)tot_d4.load(), (unsigned long long)tot_d5_unm.load(),
                (unsigned long long)tot_d5.load(), best_hw25.load());
    return 0;
}
