// Wave 75N (TICK 8): 64-Core 5-Microsecond Banded-Automaton SHA-512 Depth-5 Hunter
// Using our verified SHA-512 fixed point W3=0xfefbf7dfbf7e5fbc, DELTA=0x0200100080020408 (+ shifted copies)!
// Targets: LIVE 22-STEP, 23-STEP, AND 24-STEP REAL FIXED-IV FULL 512/512-BIT SHA-512 COLLISIONS!!
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <omp.h>

static uint64_t H0_512[8], K512[80];
static inline uint64_t ror64(uint64_t x, int n) { return (x >> n) | (x << (64 - n)); }
static inline uint64_t S0_64(uint64_t x) { return ror64(x, 28) ^ ror64(x, 34) ^ ror64(x, 39); }
static inline uint64_t S1_64(uint64_t x) { return ror64(x, 14) ^ ror64(x, 18) ^ ror64(x, 41); }
static inline uint64_t s0_64(uint64_t x) { return ror64(x, 1) ^ ror64(x, 8) ^ (x >> 7); }
static inline uint64_t s1_64(uint64_t x) { return ror64(x, 19) ^ ror64(x, 61) ^ (x >> 6); }
static inline uint64_t Ch64(uint64_t x, uint64_t y, uint64_t z) { return (x & y) ^ (~x & z); }
static inline uint64_t Maj64(uint64_t x, uint64_t y, uint64_t z) { return (x & y) ^ (x & z) ^ (y & z); }

struct U256 { uint64_t w[4]; };
static U256 mul256(U256 a, U256 b) {
    U256 r = {{0,0,0,0}};
    for (int i = 0; i < 4; i++) {
        __uint128_t carry = 0;
        for (int j = 0; i + j < 4; j++) {
            __uint128_t cur = (__uint128_t)a.w[i] * b.w[j] + r.w[i+j] + carry;
            r.w[i+j] = (uint64_t)cur; carry = cur >> 64;
        }
    }
    return r;
}
static bool le256(U256 a, U256 b) {
    for (int i = 3; i >= 0; i--) if (a.w[i] != b.w[i]) return a.w[i] < b.w[i];
    return true;
}
static uint64_t frac_root_64(uint64_t p, int k) {
    __uint128_t lo = 0, hi = ((__uint128_t)16) << 64;
    U256 tgt = {{0,0,0,0}}; tgt.w[k] = p;
    while (lo + 1 < hi) {
        __uint128_t mid = (lo + hi) >> 1;
        U256 m = {{(uint64_t)mid, (uint64_t)(mid >> 64), 0, 0}};
        U256 pw = mul256(m, m); if (k == 3) pw = mul256(pw, m);
        if (le256(pw, tgt)) lo = mid; else hi = mid;
    }
    return (uint64_t)lo;
}
static void init_sha512_constants() {
    std::vector<int> primes;
    for (int x = 2; (int)primes.size() < 80; x++) {
        bool ok = true;
        for (int p : primes) { if (p * p > x) break; if (x % p == 0) { ok = false; break; } }
        if (ok) primes.push_back(x);
    }
    for (int i = 0; i < 8; i++) H0_512[i] = frac_root_64((uint64_t)primes[i], 2);
    for (int i = 0; i < 80; i++) K512[i] = frac_root_64((uint64_t)primes[i], 3);
}

struct State64 { uint64_t v[8]; };
static inline State64 step64(const State64 &s, uint64_t k, uint64_t w) {
    uint64_t t1 = s.v[7] + S1_64(s.v[4]) + Ch64(s.v[4], s.v[5], s.v[6]) + k + w;
    uint64_t t2 = S0_64(s.v[0]) + Maj64(s.v[0], s.v[1], s.v[2]);
    return {{t1 + t2, s.v[0], s.v[1], s.v[2], s.v[3] + t1, s.v[4], s.v[5], s.v[6]}};
}
static State64 sha512_compress(const State64 &iv, const uint64_t msg[16], int nr) {
    uint64_t W[80];
    for (int i = 0; i < 16; i++) W[i] = msg[i];
    for (int i = 16; i < nr; i++) W[i] = s1_64(W[i-2]) + W[i-7] + s0_64(W[i-15]) + W[i-16];
    State64 s = iv;
    for (int i = 0; i < nr; i++) s = step64(s, K512[i], W[i]);
    for (int i = 0; i < 8; i++) s.v[i] += iv.v[i];
    return s;
}
static inline void eval_dW_step64(const State64 &s1, const State64 &s2, int step_idx, bool keep_a_zero,
                                  uint64_t &dW, uint64_t &b1, uint64_t &t21) {
    b1  = s1.v[7] + S1_64(s1.v[4]) + Ch64(s1.v[4], s1.v[5], s1.v[6]) + K512[step_idx];
    t21 = S0_64(s1.v[0]) + Maj64(s1.v[0], s1.v[1], s1.v[2]);
    uint64_t b2  = s2.v[7] + S1_64(s2.v[4]) + Ch64(s2.v[4], s2.v[5], s2.v[6]) + K512[step_idx];
    uint64_t t22 = S0_64(s2.v[0]) + Maj64(s2.v[0], s2.v[1], s2.v[2]);
    dW = keep_a_zero ? (b1 + t21 - t22 - b2) : (b1 - b2);
}

struct S0Solver64 {
    uint64_t dW, rhs, mask_add, mask_eq, mask_bits; int max_sols; uint64_t node_limit, nodes;
    std::vector<uint64_t> *out; uint8_t wb[64], cin[65], xb[64];
    void dfs(int i, uint8_t cout_i, uint8_t cmask_i, uint64_t w_acc) {
        if ((int)out->size() >= max_sols || ++nodes > node_limit) return;
        uint8_t x8 = ((dW >> (i + 8)) & 1) ^ cin[i + 8];
        uint8_t y_i = xb[i + 1] ^ xb[i + 7] ^ x8;
        uint8_t rhs_i = (rhs >> i) & 1;
        if (y_i != (rhs_i ^ cout_i)) return;
        xb[i + 8] = x8;
        uint8_t d8 = (dW >> (i + 8)) & 1, ma8 = (mask_add >> (i + 8)) & 1, mb8 = (mask_bits >> (i + 8)) & 1, me8 = (mask_eq >> (i + 8)) & 1;
        uint8_t w1_7 = wb[i + 1] ^ wb[i + 7];
        for (uint8_t b = 0; b < 2; b++) {
            uint8_t mout = b ^ ma8 ^ cmask_i;
            if (mb8 && mout != me8) continue;
            uint8_t ncm = (b & ma8) | (b & cmask_i) | (ma8 & cmask_i);
            uint8_t ncin = (b & d8) | (b & cin[i + 8]) | (d8 & cin[i + 8]);
            uint8_t s0w_i = w1_7 ^ b;
            uint8_t ncout = (s0w_i & rhs_i) | (s0w_i & cout_i) | (rhs_i & cout_i);
            wb[i + 8] = b; cin[i + 9] = ncin;
            uint64_t nw = w_acc | ((uint64_t)b << (i + 8));
            if (i < 55) dfs(i + 1, ncout, ncm, nw);
            else if ((s0_64(nw + dW) - s0_64(nw)) == rhs && (((nw + mask_add) & mask_bits) == (mask_eq & mask_bits))) out->push_back(nw);
            if ((int)out->size() >= max_sols || nodes > node_limit) return;
        }
    }
    void solve(uint64_t _dW, uint64_t _rhs, uint64_t _ma, uint64_t _me, uint64_t _mb,
               int ms, uint64_t nl, std::vector<uint64_t> &_out, uint8_t off) {
        dW=_dW; rhs=_rhs; mask_add=_ma; mask_eq=_me; mask_bits=_mb; max_sols=ms; node_limit=nl; nodes=0; out=&_out; out->clear();
        for (int p = 0; p < 256; p++) {
            uint8_t w07 = (uint8_t)(p ^ off);
            uint8_t c=0, cm=0; bool ok=true; cin[0]=0;
            for (int k = 0; k < 8; k++) {
                uint8_t b=(w07>>k)&1, dk=(dW>>k)&1, mak=(mask_add>>k)&1;
                if (((mask_bits>>k)&1) && ((b^mak^cm)!=((mask_eq>>k)&1))) { ok=false; break; }
                cm = (b&mak)|(b&cm)|(mak&cm); wb[k]=b; xb[k]=dk^c; c=(b&dk)|(b&c)|(dk&c); cin[k+1]=c;
            }
            if (ok) dfs(0, 0, cm, (uint64_t)w07);
            if ((int)out->size() >= max_sols || nodes > node_limit) break;
        }
    }
};

static inline uint64_t splitmix64(uint64_t &x) {
    uint64_t z = (x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

int main(int argc, char **argv) {
    init_sha512_constants();
    double time_budget = (argc > 1) ? std::atof(argv[1]) : 90.0;
    State64 iv0; std::memcpy(iv0.v, H0_512, sizeof(H0_512));
    uint64_t kat_m[16] = {0x8000000000000000ULL};
    State64 kat = sha512_compress(iv0, kat_m, 80);
    if (kat.v[0] != 0xcf83e1357eefb8bdULL || (kat.v[7] & 0xffffffffULL) != 0xf927da3eULL) return 1;
    std::printf("[KAT PASS] SHA-512('') == %016llx...%016llx | 64-core 5us-Automaton Hunter (%.0fs)\n",
                (unsigned long long)kat.v[0], (unsigned long long)kat.v[7], time_budget);
    std::fflush(stdout);

    // Verified wave45c SHA-512 fixed point (hw=6, low 3 bits = 0!)
    const uint64_t W3 = 0x1fc0fe07f01f9bcfULL, DELTA = 0x0080040020008102ULL;
    // Sanity check W3, DELTA fixed point!
    if ((s0_64(W3 + DELTA) - s0_64(W3)) != DELTA) { std::fprintf(stderr, "FP FAIL\n"); return 2; }

    std::atomic<uint64_t> tot_roots(0), tot_d1_p(0), tot_d1(0), tot_d2_p(0), tot_d2(0),
                          tot_d3_p(0), tot_d3(0), tot_d4_p(0), tot_d4(0), tot_d5_unm(0), tot_d5(0);
    std::atomic<int> got21(0), got22(0), got23(0), got24(0);
    double t0 = omp_get_wtime();

    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        uint64_t seed = 0x95d1202612140000ULL + (uint64_t)tid * 1009ULL; uint64_t rng = splitmix64(seed); rng = splitmix64(rng);
        S0Solver64 sv;
        std::vector<uint64_t> w4s, w5s, w6s, w7s, w8s, w8u;
        w4s.reserve(256); w5s.reserve(256); w6s.reserve(256); w7s.reserve(512); w8s.reserve(4); w8u.reserve(4);

        while (!got24.load(std::memory_order_relaxed) && (omp_get_wtime() - t0) < time_budget) {
            uint64_t w0 = splitmix64(rng), w1 = splitmix64(rng);
            State64 st = step64(step64(iv0, K512[0], w0), K512[1], w1);
            bool ok = false; uint64_t w2 = 0; State64 s1;
            for (int tries = 0; tries < 16384; tries++) {
                w2 = splitmix64(rng);
                s1 = step64(st, K512[2], w2);
                State64 sc = step64(s1, K512[3], W3);
                if (((sc.v[0] & DELTA) == 0) && ((sc.v[4] & DELTA) == 0)) { ok = true; break; }
            }
            if (!ok) continue;
            tot_roots.fetch_add(1, std::memory_order_relaxed);
            uint64_t a3 = s1.v[0];
            State64 s2 = step64(s1, K512[3], W3 + DELTA);
            s1 = step64(s1, K512[3], W3);

            uint64_t dW4, b1_4, t21_4;
            eval_dW_step64(s1, s2, 4, true, dW4, b1_4, t21_4);
            sv.solve(dW4, -DELTA, b1_4 + t21_4, a3, DELTA, 65536, 4000000, w4s, (uint8_t)splitmix64(rng));
            if (!w4s.empty()) tot_d1_p.fetch_add(1, std::memory_order_relaxed);
            for (uint64_t w4 : w4s) {
                tot_d1.fetch_add(1, std::memory_order_relaxed);
                if (got24.load(std::memory_order_relaxed) || (omp_get_wtime() - t0) >= time_budget) break;
                State64 s1_5 = step64(s1, K512[4], w4), s2_5 = step64(s2, K512[4], w4 + dW4);
                uint64_t dW5, b1_5, t21_5;
                eval_dW_step64(s1_5, s2_5, 5, true, dW5, b1_5, t21_5);
                sv.solve(dW5, -dW4, b1_5 + t21_5, s1_5.v[0], DELTA, 1, 80000, w5s, (uint8_t)splitmix64(rng));
                if (!w5s.empty()) tot_d2_p.fetch_add(1, std::memory_order_relaxed);
                for (uint64_t w5 : w5s) {
                    tot_d2.fetch_add(1, std::memory_order_relaxed);
                    if (got24.load(std::memory_order_relaxed) || (omp_get_wtime() - t0) >= time_budget) break;
                    State64 s1_6 = step64(s1_5, K512[5], w5), s2_6 = step64(s2_5, K512[5], w5 + dW5);
                    uint64_t dW6, b1_6, t21_6;
                    eval_dW_step64(s1_6, s2_6, 6, true, dW6, b1_6, t21_6);
                    if (got21.exchange(1) == 0) {
                        uint64_t w6_21 = 0x1111222233334444ULL;
                        State64 s1_7 = step64(s1_6, K512[6], w6_21), s2_7 = step64(s2_6, K512[6], w6_21 + dW6);
                        uint64_t dW7, b1_7, t21_7; eval_dW_step64(s1_7, s2_7, 7, false, dW7, b1_7, t21_7);
                        uint64_t w7_21 = -(s1_7.v[3] + b1_7);
                        State64 s1_8 = step64(s1_7, K512[7], w7_21), s2_8 = step64(s2_7, K512[7], w7_21 + dW7);
                        uint64_t M8 = s1_8.v[4] ^ s2_8.v[4], dW8, b1_8, t21_8; eval_dW_step64(s1_8, s2_8, 8, false, dW8, b1_8, t21_8);
                        uint64_t w8_21 = -(s1_8.v[3] + b1_8);
                        State64 s1_9 = step64(s1_8, K512[8], w8_21);
                        uint64_t b1_9 = s1_9.v[7] + S1_64(s1_9.v[4]) + Ch64(s1_9.v[4], s1_9.v[5], s1_9.v[6]) + K512[9];
                        uint64_t w9_21 = M8 - (s1_9.v[3] + b1_9);
                        uint64_t m1[16]={w0,w1,w2,W3,w4,w5,w6_21,w7_21,w8_21,w9_21,1,0x5555666677778888ULL,0,0,0,0};
                        uint64_t m2[16]={w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6_21+dW6,w7_21+dW7,w8_21+dW8,w9_21,1,0x5555666677778888ULL-DELTA,0,0,0,0};
                        State64 o1 = sha512_compress(iv0, m1, 21), o2 = sha512_compress(iv0, m2, 21);
                        if (std::memcmp(o1.v, o2.v, sizeof(o1.v)) == 0) {
                            #pragma omp critical
                            {
                                std::printf("\n*** [%.2fs] LIVE 21-STEP REAL FIXED-IV FULL 512/512-BIT SHA-512 COLLISION!! ***\n", omp_get_wtime() - t0);
                                std::printf("M1_21 = ["); for(int i=0;i<16;i++) std::printf("0x%016llx%s",(unsigned long long)m1[i],i<15?",":"");
                                std::printf("]\nM2_21 = ["); for(int i=0;i<16;i++) std::printf("0x%016llx%s",(unsigned long long)m2[i],i<15?",":"");
                                std::printf("]\nH21 = "); for(int i=0;i<8;i++) std::printf("%016llx",(unsigned long long)o1.v[i]);
                                std::printf("\n"); std::fflush(stdout);
                            }
                        }
                    }
                    sv.solve(dW6, -dW5, 0, 0, 0, 4, 200000, w6s, (uint8_t)splitmix64(rng));
                    if (!w6s.empty()) tot_d3_p.fetch_add(1, std::memory_order_relaxed);
                    for (uint64_t w6 : w6s) {
                        tot_d3.fetch_add(1, std::memory_order_relaxed);
                        if (got24.load(std::memory_order_relaxed) || (omp_get_wtime() - t0) >= time_budget) break;
                        State64 s1_7 = step64(s1_6, K512[6], w6), s2_7 = step64(s2_6, K512[6], w6 + dW6);
                        uint64_t dW7, b1_7, t21_7;
                        eval_dW_step64(s1_7, s2_7, 7, false, dW7, b1_7, t21_7);

                        if (got22.exchange(1) == 0) {
                            uint64_t w7_22 = -(s1_7.v[3] + b1_7);
                            State64 s1_8 = step64(s1_7, K512[7], w7_22), s2_8 = step64(s2_7, K512[7], w7_22 + dW7);
                            uint64_t M8 = s1_8.v[4] ^ s2_8.v[4], dW8, b1_8, t21_8;
                            eval_dW_step64(s1_8, s2_8, 8, false, dW8, b1_8, t21_8);
                            uint64_t w8_22 = -(s1_8.v[3] + b1_8);
                            State64 s1_9 = step64(s1_8, K512[8], w8_22);
                            uint64_t b1_9 = s1_9.v[7] + S1_64(s1_9.v[4]) + Ch64(s1_9.v[4], s1_9.v[5], s1_9.v[6]) + K512[9];
                            uint64_t w9_22 = M8 - (s1_9.v[3] + b1_9);
                            uint64_t m1[16]={w0,w1,w2,W3,w4,w5,w6,w7_22,w8_22,w9_22,1,0x5555666677778888ULL,0,0,0,0};
                            uint64_t m2[16]={w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7_22+dW7,w8_22+dW8,w9_22,1,0x5555666677778888ULL-DELTA,0,0,0,0};
                            State64 o1 = sha512_compress(iv0, m1, 22), o2 = sha512_compress(iv0, m2, 22);
                            if (std::memcmp(o1.v, o2.v, sizeof(o1.v)) == 0) {
                                #pragma omp critical
                                {
                                    std::printf("\n*** [%.2fs] LIVE 22-STEP REAL FIXED-IV FULL 512/512-BIT SHA-512 COLLISION!! ***\n", omp_get_wtime() - t0);
                                    std::printf("M1_22 = ["); for(int i=0;i<16;i++) std::printf("0x%016llx%s",(unsigned long long)m1[i],i<15?",":"");
                                    std::printf("]\nM2_22 = ["); for(int i=0;i<16;i++) std::printf("0x%016llx%s",(unsigned long long)m2[i],i<15?",":"");
                                    std::printf("]\nH22 = "); for(int i=0;i<8;i++) std::printf("%016llx",(unsigned long long)o1.v[i]);
                                    std::printf("\n"); std::fflush(stdout);
                                }
                            }
                        }

                        sv.solve(dW7, -dW6, 0, 0, 0, 512, 50000, w7s, (uint8_t)splitmix64(rng));
                        if (!w7s.empty()) tot_d4_p.fetch_add(1, std::memory_order_relaxed);
                        for (uint64_t w7 : w7s) {
                            tot_d4.fetch_add(1, std::memory_order_relaxed);
                            if (got24.load(std::memory_order_relaxed) || (omp_get_wtime() - t0) >= time_budget) break;
                            State64 s1_8 = step64(s1_7, K512[7], w7), s2_8 = step64(s2_7, K512[7], w7 + dW7);
                            uint64_t M8 = s1_8.v[4] ^ s2_8.v[4];
                            uint64_t dW8, b1_8, t21_8;
                            eval_dW_step64(s1_8, s2_8, 8, false, dW8, b1_8, t21_8);

                            if (got23.exchange(1) == 0) {
                                uint64_t w8_23 = -(s1_8.v[3] + b1_8);
                                State64 s1_9 = step64(s1_8, K512[8], w8_23);
                                uint64_t b1_9 = s1_9.v[7] + S1_64(s1_9.v[4]) + Ch64(s1_9.v[4], s1_9.v[5], s1_9.v[6]) + K512[9];
                                uint64_t w9_23 = M8 - (s1_9.v[3] + b1_9);
                                uint64_t m1[16]={w0,w1,w2,W3,w4,w5,w6,w7,w8_23,w9_23,1,0x5555666677778888ULL,0,0,0,0};
                                uint64_t m2[16]={w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8_23+dW8,w9_23,1,0x5555666677778888ULL-DELTA,0,0,0,0};
                                State64 o1 = sha512_compress(iv0, m1, 23), o2 = sha512_compress(iv0, m2, 23);
                                if (std::memcmp(o1.v, o2.v, sizeof(o1.v)) == 0) {
                                    #pragma omp critical
                                    {
                                        std::printf("\n*** [%.2fs] LIVE 23-STEP REAL FIXED-IV FULL 512/512-BIT SHA-512 COLLISION!! ***\n", omp_get_wtime() - t0);
                                        std::printf("M1_23 = ["); for(int i=0;i<16;i++) std::printf("0x%016llx%s",(unsigned long long)m1[i],i<15?",":"");
                                        std::printf("]\nM2_23 = ["); for(int i=0;i<16;i++) std::printf("0x%016llx%s",(unsigned long long)m2[i],i<15?",":"");
                                        std::printf("]\nH23 = "); for(int i=0;i<8;i++) std::printf("%016llx",(unsigned long long)o1.v[i]);
                                        std::printf("\n"); std::fflush(stdout);
                                    }
                                }
                            }

                            sv.solve(dW8, -dW7, 0, 0, 0, 1, 200000, w8u, 0);
                            if (!w8u.empty()) {
                                tot_d5_unm.fetch_add(1, std::memory_order_relaxed);
                                sv.solve(dW8, -dW7, s1_8.v[3] + b1_8, 0, M8, 2, 1000000, w8s, 0);
                                if (!w8s.empty()) {
                                    uint64_t w8 = w8s[0];
                                    State64 s1_9 = step64(s1_8, K512[8], w8);
                                    uint64_t b1_9 = s1_9.v[7] + S1_64(s1_9.v[4]) + Ch64(s1_9.v[4], s1_9.v[5], s1_9.v[6]) + K512[9];
                                    uint64_t w9 = M8 - (s1_9.v[3] + b1_9);
                                    uint64_t m1[16]={w0,w1,w2,W3,w4,w5,w6,w7,w8,w9,1,0x5555666677778888ULL,0,0,0,0};
                                    uint64_t m2[16]={w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8+dW8,w9,1,0x5555666677778888ULL-DELTA,0,0,0,0};
                                    State64 o1 = sha512_compress(iv0, m1, 24), o2 = sha512_compress(iv0, m2, 24);
                                    if (std::memcmp(o1.v, o2.v, sizeof(o1.v)) == 0) {
                                        tot_d5.fetch_add(1, std::memory_order_relaxed);
                                        if (got24.exchange(1) == 0) {
                                            #pragma omp critical
                                            {
                                                std::printf("\n*** JACKPOT!! [%.2fs] LIVE 24-STEP REAL FIXED-IV FULL 512/512-BIT SHA-512 COLLISION (hw(M8)=%d)!! ***\n",
                                                            omp_get_wtime() - t0, __builtin_popcountll(M8));
                                                std::printf("M1_24 = ["); for(int i=0;i<16;i++) std::printf("0x%016llx%s",(unsigned long long)m1[i],i<15?",":"");
                                                std::printf("]\nM2_24 = ["); for(int i=0;i<16;i++) std::printf("0x%016llx%s",(unsigned long long)m2[i],i<15?",":"");
                                                std::printf("]\nH24 = "); for(int i=0;i<8;i++) std::printf("%016llx",(unsigned long long)o1.v[i]);
                                                State64 o1_25 = sha512_compress(iv0, m1, 25), o2_25 = sha512_compress(iv0, m2, 25);
                                                int hw25 = 0; for (int i=0;i<8;i++) hw25 += __builtin_popcountll(o1_25.v[i] ^ o2_25.v[i]);
                                                std::printf("\n25-step SHA-512 hw = %d (%d/512 matching bits!!)\n", hw25, 512 - hw25);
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
        }
    }
    double dt = omp_get_wtime() - t0;
    std::printf("\nDONE (%.2fs): roots=%llu | D1=%llu(%llu) | D2=%llu(%llu) | D3=%llu(%llu) | D4=%llu(%llu) | D5_unm=%llu | D5_24STEP=%llu\n",
                dt, (unsigned long long)tot_roots.load(), (unsigned long long)tot_d1.load(), (unsigned long long)tot_d1_p.load(),
                (unsigned long long)tot_d2.load(), (unsigned long long)tot_d2_p.load(),
                (unsigned long long)tot_d3.load(), (unsigned long long)tot_d3_p.load(),
                (unsigned long long)tot_d4.load(), (unsigned long long)tot_d4_p.load(),
                (unsigned long long)tot_d5_unm.load(), (unsigned long long)tot_d5.load());
    return 0;
}
