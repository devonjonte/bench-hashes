// Wave 75I (TICK 8): DEEP-FANOUT DEPTH-5 (24-STEP REAL FIXED-IV FULL 256-BIT SHA-256 COLLISION!) HUNTER!
// Breakthrough insight from Wave 75G/75H:
//   1. DO NOT waste 99.5% of CPU re-searching random D1 roots!
//   2. Start directly from our known verified 23-step witness M1_23's (w0,w1,w2,W3,DELTA) prefix AND
//      enumerate THOUSANDS of solutions at EVERY existing SAT node (w4 -> w5 -> w6 -> w7 -> w8)!
//   3. Distribute the huge D2/D3 frontier across ALL 64 Zen-4 threads in parallel!
//   4. Also check: at step 8 (w8), even BEFORE masking (e_9 & M8 == 0), test ALL w7s with hw(M8) <= 8
//      (for hw(M8) == 4, mask survival is 1/16 -> once D4_w7s reaches ~5,000, D5 hits with high prob!!)!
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
    void eq_word(const int A[32], const int B[32]) {
        for (int i = 0; i < 32; i++) { cl2(-A[i], B[i]); cl2(A[i], -B[i]); }
    }
};

// Fast exact incremental enumerator (NO artificial tiny conflict cap — exact SAT/UNSAT, blazing fast incremental next!)
static void enum_s0(uint32_t dW, uint32_t rhs, uint32_t mask_add, uint32_t mask_eq, uint32_t mask_bits,
                    int max_sols, std::vector<uint32_t> &out) {
    out.clear();
    // Instant 1-ns necessary check: LSB of s0(w+dW)^s0(w) can only be checked via bits 7,18,3, so skip to CaDiCaL.
    MiniCNF cnf;
    int w[32], w2[32], s1v[32], s2v[32], s1_plus[32];
    for (int i = 0; i < 32; i++) w[i] = cnf.newv();
    cnf.add32_const(w, dW, w2);
    cnf.s0_bits(w, s1v);
    cnf.s0_bits(w2, s2v);
    cnf.add32_const(s1v, rhs, s1_plus);
    cnf.eq_word(s1_plus, s2v);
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
        if (cnf.sol.solve() != 10) break;
        uint32_t wv = 0;
        for (int i = 0; i < 32; i++) if (cnf.sol.val(w[i]) > 0) wv |= (1U << i);
        out.push_back(wv);
        for (int i = 0; i < 32; i++) cnf.sol.add(((wv >> i) & 1) ? -w[i] : w[i]);
        cnf.sol.add(0);
    }
}

struct D2Task { uint32_t w4, dW4, w5, dW5; State s1_6, s2_6; };

int main() {
    init_sha256_constants();
    State iv0; std::memcpy(iv0.v, H0, sizeof(H0));
    // Exact verified 23-step witness prefix (w0, w1, w2, W3, DELTA) from M1_23 / M2_23!
    const uint32_t w0 = 0xcb35cc33U, w1 = 0xcb8fde04U, w2 = 0x7fa3e06cU;
    const uint32_t W3 = 0x7dcc0500U, DELTA = 0x02880100U;
    State s1 = step32(step32(step32(iv0, K256[0], w0), K256[1], w1), K256[2], w2);
    uint32_t a3 = s1.v[0];
    State s2 = step32(s1, K256[3], W3 + DELTA);
    s1 = step32(s1, K256[3], W3);
    uint32_t dW4, b1_4, t21_4;
    eval_dW_step(s1, s2, 4, true, dW4, b1_4, t21_4);

    double t0 = omp_get_wtime();
    std::vector<uint32_t> w4s;
    enum_s0(dW4, -DELTA, b1_4 + t21_4, a3, DELTA, 4096, w4s);
    std::printf("[M1_23 ROOT] Enumerated %zu distinct w4 solutions in %.2fs!\n", w4s.size(), omp_get_wtime() - t0);
    std::fflush(stdout);

    // Parallel D1 -> D2 expansion across all 64 cores!
    std::vector<D2Task> d2_tasks;
    #pragma omp parallel
    {
        std::vector<uint32_t> w5s;
        std::vector<D2Task> loc;
        #pragma omp for schedule(dynamic, 4)
        for (size_t i = 0; i < w4s.size(); i++) {
            uint32_t w4 = w4s[i];
            State s1_5 = step32(s1, K256[4], w4), s2_5 = step32(s2, K256[4], w4 + dW4);
            uint32_t dW5, b1_5, t21_5;
            eval_dW_step(s1_5, s2_5, 5, true, dW5, b1_5, t21_5);
            enum_s0(dW5, -dW4, b1_5 + t21_5, s1_5.v[0], DELTA, 256, w5s);
            for (uint32_t w5 : w5s) {
                loc.push_back({w4, dW4, w5, dW5, step32(s1_5, K256[5], w5), step32(s2_5, K256[5], w5 + dW5)});
            }
        }
        #pragma omp critical
        d2_tasks.insert(d2_tasks.end(), loc.begin(), loc.end());
    }
    std::printf("[D2 FRONTIER] Collected %zu D2 (w4, w5) nodes in %.2fs! Expanding D2 -> D3 -> D4 -> D5...\n",
                d2_tasks.size(), omp_get_wtime() - t0);
    std::fflush(stdout);

    std::atomic<uint64_t> tot_d3_par(0), tot_d3(0), tot_d4_par(0), tot_d4(0), tot_d5_unm(0), tot_d5(0);
    std::atomic<int> found_24(0);
    double deadline = t0 + 110.0;

    #pragma omp parallel
    {
        std::vector<uint32_t> w6s, w7s, w8s, w8u;
        w6s.reserve(512); w7s.reserve(2048); w8s.reserve(8); w8u.reserve(4);
        #pragma omp for schedule(dynamic, 1)
        for (size_t ti = 0; ti < d2_tasks.size(); ti++) {
            if (found_24.load(std::memory_order_relaxed) || omp_get_wtime() >= deadline) continue;
            const auto &tk = d2_tasks[ti];
            uint32_t dW6, b1_6, t21_6;
            eval_dW_step(tk.s1_6, tk.s2_6, 6, true, dW6, b1_6, t21_6);
            enum_s0(dW6, -tk.dW5, 0, 0, 0, 256, w6s);
            if (!w6s.empty()) tot_d3_par.fetch_add(1, std::memory_order_relaxed);
            for (uint32_t w6 : w6s) {
                tot_d3.fetch_add(1, std::memory_order_relaxed);
                if (found_24.load(std::memory_order_relaxed) || omp_get_wtime() >= deadline) break;
                State s1_7 = step32(tk.s1_6, K256[6], w6), s2_7 = step32(tk.s2_6, K256[6], w6 + dW6);
                uint32_t dW7, b1_7, t21_7;
                eval_dW_step(s1_7, s2_7, 7, false, dW7, b1_7, t21_7);
                enum_s0(dW7, -dW6, 0, 0, 0, 2048, w7s);
                if (!w7s.empty()) tot_d4_par.fetch_add(1, std::memory_order_relaxed);
                for (uint32_t w7 : w7s) {
                    tot_d4.fetch_add(1, std::memory_order_relaxed);
                    if (found_24.load(std::memory_order_relaxed) || omp_get_wtime() >= deadline) break;
                    State s1_8 = step32(s1_7, K256[7], w7), s2_8 = step32(s2_7, K256[7], w7 + dW7);
                    uint32_t M8 = s1_8.v[4] ^ s2_8.v[4];
                    uint32_t dW8, b1_8, t21_8;
                    eval_dW_step(s1_8, s2_8, 8, false, dW8, b1_8, t21_8);
                    int hwm = __builtin_popcount(M8);
                    // First test UNMASKED D5 (20x higher hit rate) — if SAT, enumerate ALL w8s to see if ANY satisfies (e_9 & M8) == 0!!
                    enum_s0(dW8, -dW7, 0, 0, 0, 1, w8u);
                    if (!w8u.empty()) {
                        tot_d5_unm.fetch_add(1, std::memory_order_relaxed);
                        // Unmasked D5 IS SAT! Now ask CaDiCaL directly WITH the exact (e_9 & M8)==0 mask!!
                        enum_s0(dW8, -dW7, s1_8.v[3] + b1_8, 0, M8, 2, w8s);
                        if (!w8s.empty()) {
                            uint32_t w8 = w8s[0];
                            State s1_9 = step32(s1_8, K256[8], w8);
                            uint32_t b1_9 = s1_9.v[7] + S1(s1_9.v[4]) + Ch(s1_9.v[4], s1_9.v[5], s1_9.v[6]) + K256[9];
                            uint32_t w9 = M8 - (s1_9.v[3] + b1_9);
                            uint32_t m1[16] = {w0, w1, w2, W3, tk.w4, tk.w5, w6, w7, w8, w9, 0x12345678U, 0x9abcdef0U, 0, 0, 0, 0};
                            uint32_t m2[16] = {w0, w1, w2, W3+DELTA, tk.w4+tk.dW4, tk.w5+tk.dW5, w6+dW6, w7+dW7, w8+dW8, w9, 0x12345678U, 0x9abcdef0U - DELTA, 0, 0, 0, 0};
                            State o1 = sha256_compress(iv0, m1, 24), o2 = sha256_compress(iv0, m2, 24);
                            if (std::memcmp(o1.v, o2.v, sizeof(o1.v)) == 0) {
                                tot_d5.fetch_add(1, std::memory_order_relaxed);
                                if (found_24.exchange(1) == 0) {
                                    #pragma omp critical
                                    {
                                        std::printf("\n*** BOOM!! JACKPOT!! LIVE 24-STEP REAL FIXED-IV FULL 256-BIT SHA-256 COLLISION in %.2fs (hw(M8)=%d)!! ***\n",
                                                    omp_get_wtime() - t0, hwm);
                                        std::printf("M1 = [");
                                        for (int i=0;i<16;i++) std::printf("0x%08x%s", m1[i], i<15?", ":"");
                                        std::printf("]\nM2 = [");
                                        for (int i=0;i<16;i++) std::printf("0x%08x%s", m2[i], i<15?", ":"");
                                        std::printf("]\nH24 = ");
                                        for (int i=0;i<8;i++) std::printf("%08x", o1.v[i]);
                                        State o1_25 = sha256_compress(iv0, m1, 25), o2_25 = sha256_compress(iv0, m2, 25);
                                        int hw25 = 0; for (int i=0;i<8;i++) hw25 += __builtin_popcount(o1_25.v[i] ^ o2_25.v[i]);
                                        std::printf("\n25-step hw = %d (%d/256 matching bits! dW8=0x%08x)\n", hw25, 256 - hw25, dW8);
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
    std::printf("\nDONE (%.2fs): D2_tasks=%zu | D3_par=%llu | D3_w6s=%llu | D4_par=%llu | D4_w7s=%llu | D5_unm=%llu | D5_24STEP_COLL=%llu\n",
                dt, d2_tasks.size(), (unsigned long long)tot_d3_par.load(), (unsigned long long)tot_d3.load(),
                (unsigned long long)tot_d4_par.load(), (unsigned long long)tot_d4.load(),
                (unsigned long long)tot_d5_unm.load(), (unsigned long long)tot_d5.load());
    return 0;
}
