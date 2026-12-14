#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <atomic>
#include <omp.h>

static inline uint64_t ror64(uint64_t x, int r) { return (x >> r) | (x << (64 - r)); }
static inline uint64_t S0_64(uint64_t x) { return ror64(x, 28) ^ ror64(x, 34) ^ ror64(x, 39); }
static inline uint64_t S1_64(uint64_t x) { return ror64(x, 14) ^ ror64(x, 18) ^ ror64(x, 41); }
static inline uint64_t s0_64(uint64_t x) { return ror64(x, 1)  ^ ror64(x, 8)  ^ (x >> 7); }
static inline uint64_t s1_64(uint64_t x) { return ror64(x, 19) ^ ror64(x, 61) ^ (x >> 6); }
static inline uint64_t Ch64(uint64_t x, uint64_t y, uint64_t z) { return (x & y) ^ (~x & z); }
static inline uint64_t Maj64(uint64_t x, uint64_t y, uint64_t z) { return (x & y) ^ (x & z) ^ (y & z); }

static uint64_t H0_512[8], K512[80];
struct U256 { uint64_t w[4]; };
static U256 mul128(unsigned __int128 a, unsigned __int128 b) {
    uint64_t a0 = (uint64_t)a, a1 = (uint64_t)(a >> 64);
    uint64_t b0 = (uint64_t)b, b1 = (uint64_t)(b >> 64);
    unsigned __int128 p00 = (unsigned __int128)a0 * b0, p01 = (unsigned __int128)a0 * b1;
    unsigned __int128 p10 = (unsigned __int128)a1 * b0, p11 = (unsigned __int128)a1 * b1;
    unsigned __int128 mid = (p00 >> 64) + (uint64_t)p01 + (uint64_t)p10;
    unsigned __int128 hi  = p11 + (p01 >> 64) + (p10 >> 64) + (mid >> 64);
    return {{(uint64_t)p00, (uint64_t)mid, (uint64_t)hi, (uint64_t)(hi >> 64)}};
}
static uint64_t frac_root_64(uint64_t p, int k) {
    unsigned __int128 lo = 0, hi = (unsigned __int128)1 << 70;
    while (lo + 1 < hi) {
        unsigned __int128 m = lo + ((hi - lo) >> 1);
        bool le = false;
        if (k == 2) {
            U256 m2 = mul128(m, m);
            le = (m2.w[3] == 0 && m2.w[2] < p) || (m2.w[3] == 0 && m2.w[2] == p && m2.w[1] == 0 && m2.w[0] == 0);
        } else {
            U256 m2 = mul128(m, m);
            unsigned __int128 m2_lo = ((unsigned __int128)m2.w[1] << 64) | m2.w[0];
            U256 t1 = mul128(m2_lo, m);
            unsigned __int128 t2 = (unsigned __int128)m2.w[2] * m;
            unsigned __int128 c2 = (unsigned __int128)t1.w[2] + (uint64_t)t2;
            unsigned __int128 w3 = (unsigned __int128)t1.w[3] + (t2 >> 64) + (c2 >> 64);
            le = (w3 < p) || (w3 == p && (uint64_t)c2 == 0 && t1.w[1] == 0 && t1.w[0] == 0);
        }
        if (le) lo = m; else hi = m;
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
// Exact W-free 4-step peel from black-box SHA-512 digest H_r -> a_{r-7}!
static inline uint64_t peel_a_m7_64(const State64 &H, const State64 &iv) {
    uint64_t a[8];
    for (int i = 0; i < 4; i++) a[i] = H.v[i] - iv.v[i]; // a[0]=a_r, a[1]=a_{r-1}, a[2]=a_{r-2}, a[3]=a_{r-3}
    for (int k = 0; k < 4; k++) {
        uint64_t ek = H.v[4 + k] - iv.v[4 + k];
        uint64_t t2 = S0_64(a[k + 1]) + Maj64(a[k + 1], a[k + 2], a[k + 3]);
        a[k + 4] = t2 - (a[k] - ek);
    }
    return a[7]; // exact a_{r-7}!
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

static void eval_distinguisher(const State64 &iv0, const uint64_t base_m1[16], const uint64_t base_m2[16],
                               int nr, int N, uint64_t tag) {
    int64_t cnt[64] = {0};
    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        uint64_t sd = 0x9577000000000000ULL + tag * 1000003ULL + (uint64_t)tid * 1009ULL;
        uint64_t r = splitmix64(sd); r = splitmix64(r);
        int64_t loc[64] = {0};
        int per = N / omp_get_num_threads();
        for (int it = 0; it < per; it++) {
            uint64_t m1[16], m2[16];
            std::memcpy(m1, base_m1, sizeof(m1));
            std::memcpy(m2, base_m2, sizeof(m2));
            for (int j = 10; j < 16; j++) {
                uint64_t x = splitmix64(r);
                m1[j] += x; m2[j] += x; // preserves ALL dW[10..15] == (0, -DELTA, 0, 0, 0, 0)!
            }
            State64 h1 = sha512_compress(iv0, m1, nr), h2 = sha512_compress(iv0, m2, nr);
            uint64_t d = peel_a_m7_64(h1, iv0) ^ peel_a_m7_64(h2, iv0);
            for (int b = 0; b < 64; b++) loc[b] += ((d >> b) & 1) ? -1 : 1;
        }
        #pragma omp critical
        for (int b = 0; b < 64; b++) cnt[b] += loc[b];
    }
    int totN = (N / omp_get_max_threads()) * omp_get_max_threads();
    double best_z = 0, best_c = 0; int best_b = -1, nsig = 0;
    for (int b = 0; b < 64; b++) {
        double c = (double)cnt[b] / totN;
        double z = std::fabs(c) * std::sqrt((double)totN);
        if (z >= 5.0) nsig++;
        if (z > best_z) { best_z = z; best_c = c; best_b = b; }
    }
    std::printf("  [SHA-512 r=%d/80 N=%d] best a_%d.b%02d: corr=%+.6f (|Z|=%.2f sigma, ~%.0f pairs) | sig(>=5s)=%d/64\n",
                nr, totN, nr - 7, best_b, best_c, best_z, (best_c != 0 ? 1.0 / (best_c * best_c) : 1e18), nsig);
    std::fflush(stdout);
}

int main(int argc, char **argv) {
    init_sha512_constants();
    double time_budget = (argc > 1) ? std::atof(argv[1]) : 35.0;
    State64 iv0; std::memcpy(iv0.v, H0_512, sizeof(H0_512));
    uint64_t kat_m[16] = {0x8000000000000000ULL};
    State64 kat = sha512_compress(iv0, kat_m, 80);
    if (kat.v[0] != 0xcf83e1357eefb8bdULL || (kat.v[7] & 0xffffffffULL) != 0xf927da3eULL) return 1;
    std::printf("[KAT PASS] SHA-512('') | Wave 95G 129-Target dW[21] & dW[22] -> 29/30/31-step Hunter (%.0fs)\n", time_budget);
    std::fflush(stdout);

    // Build 129 targets: 0 (22-step full col!), MSB (0x8000000000000000), then +2^b and -2^b from MSB down!
    std::vector<uint64_t> targets;
    targets.push_back(0ULL);
    targets.push_back(1ULL << 63);
    for (int b = 62; b >= 0; b--) { targets.push_back(1ULL << b); targets.push_back(-(1ULL << b)); }

    const uint64_t W3 = 0x1fc0fe07f01f9bcfULL, DELTA = 0x0080040020008102ULL;
    std::atomic<int> got_double(0), got_single(0);
    uint64_t win_m1[16] = {0}, win_m2[16] = {0};
    uint64_t win_dw21 = 0, win_dw22 = 0;
    std::atomic<uint64_t> tot_d2(0), tot_h1(0), tot_h2(0);
    double t0 = omp_get_wtime();

    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        uint64_t seed = 0x9571202612140000ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = splitmix64(seed); rng = splitmix64(rng);
        S0Solver64 sv;
        std::vector<uint64_t> w4s, w5s, w6s, w7s;
        w4s.reserve(2048); w5s.reserve(4); w6s.reserve(4); w7s.reserve(4);

        while (!got_double.load(std::memory_order_relaxed) && (omp_get_wtime() - t0) < time_budget) {
            uint64_t w0 = splitmix64(rng), w1 = splitmix64(rng);
            State64 st = step64(step64(iv0, K512[0], w0), K512[1], w1);
            uint64_t b1_2_base = st.v[7] + S1_64(st.v[4]) + Ch64(st.v[4], st.v[5], st.v[6]) + K512[2];
            uint64_t t2_2 = S0_64(st.v[0]) + Maj64(st.v[0], st.v[1], st.v[2]);
            uint64_t a2 = st.v[0], a1 = st.v[1], d3 = st.v[2], d2 = st.v[3];
            uint64_t e2 = st.v[4], e1 = st.v[5], h3_k3_w3 = st.v[6] + K512[3] + W3;

            uint64_t t = splitmix64(rng);
            for (int tries = 0; tries < 8192; tries++) {
                t += 0x9e3779b97f4a7c15ULL;
                uint64_t e3 = d2 + t;
                uint64_t t1_3 = h3_k3_w3 + S1_64(e3) + Ch64(e3, e2, e1);
                uint64_t e4 = d3 + t1_3;
                if (e4 & DELTA) continue;
                uint64_t a3 = t + t2_2;
                uint64_t t2_3 = S0_64(a3) + Maj64(a3, a2, a1);
                uint64_t a4 = t1_3 + t2_3;
                if (a4 & DELTA) continue;

                uint64_t e4p = e4 ^ DELTA, a4p = a4 ^ DELTA;
                uint64_t s1e4 = S1_64(e4) + Ch64(e4, e3, e2), s0a4 = S0_64(a4) + Maj64(a4, a3, a2);
                uint64_t s1e4p = S1_64(e4p) + Ch64(e4p, e3, e2), s0a4p = S0_64(a4p) + Maj64(a4p, a3, a2);
                uint64_t dW4 = (s1e4 + s0a4) - (s1e4p + s0a4p);
                if ((dW4 & 3ULL) != 2ULL) continue;

                uint64_t b1_4 = e1 + s1e4 + K512[4];
                sv.solve(dW4, -DELTA, b1_4 + s0a4, a3, DELTA, 4096, 150000, w4s, (uint8_t)splitmix64(rng));
                if (w4s.empty()) continue;
                uint64_t w2 = t - b1_2_base;
                State64 s1_3 = step64(st, K512[2], w2);
                State64 s1 = step64(s1_3, K512[3], W3), s2 = step64(s1_3, K512[3], W3 + DELTA);

                for (uint64_t w4 : w4s) {
                    if (got_double.load(std::memory_order_relaxed) || (omp_get_wtime() - t0) >= time_budget) break;
                    State64 s1_5 = step64(s1, K512[4], w4), s2_5 = step64(s2, K512[4], w4 + dW4);
                    uint64_t dW5, b1_5, t21_5; eval_dW_step64(s1_5, s2_5, 5, true, dW5, b1_5, t21_5);
                    sv.solve(dW5, -dW4, b1_5 + t21_5, s1_5.v[0], DELTA, 1, 60000, w5s, (uint8_t)splitmix64(rng));
                    if (w5s.empty()) continue;
                    tot_d2.fetch_add(1, std::memory_order_relaxed);
                    uint64_t w5 = w5s[0];
                    State64 s1_6 = step64(s1_5, K512[5], w5), s2_6 = step64(s2_5, K512[5], w5 + dW5);
                    uint64_t dW6, b1_6, t21_6; eval_dW_step64(s1_6, s2_6, 6, true, dW6, b1_6, t21_6);

                    // Sweep all 129 sparse dW[21] targets (0, MSB, +-2^b)!
                    for (uint64_t tgt21 : targets) {
                        sv.solve(dW6, tgt21 - dW5, 0, 0, 0, 1, 60000, w6s, (uint8_t)splitmix64(rng));
                        if (w6s.empty()) continue;
                        tot_h1.fetch_add(1, std::memory_order_relaxed);
                        uint64_t w6 = w6s[0];
                        State64 s1_7 = step64(s1_6, K512[6], w6), s2_7 = step64(s2_6, K512[6], w6 + dW6);
                        uint64_t dW7, b1_7, t21_7; eval_dW_step64(s1_7, s2_7, 7, false, dW7, b1_7, t21_7);

                        // Save first single-bit dW[21] hit as fallback!
                        if (got_single.exchange(1) == 0) {
                            uint64_t w7 = -(s1_7.v[3] + b1_7);
                            State64 s1_8 = step64(s1_7, K512[7], w7), s2_8 = step64(s2_7, K512[7], w7 + dW7);
                            uint64_t M8 = s1_8.v[4] ^ s2_8.v[4], dW8, b1_8, t21_8; eval_dW_step64(s1_8, s2_8, 8, false, dW8, b1_8, t21_8);
                            uint64_t w8 = -(s1_8.v[3] + b1_8);
                            State64 s1_9 = step64(s1_8, K512[8], w8);
                            uint64_t b1_9 = s1_9.v[7] + S1_64(s1_9.v[4]) + Ch64(s1_9.v[4], s1_9.v[5], s1_9.v[6]) + K512[9];
                            uint64_t w9 = M8 - (s1_9.v[3] + b1_9);
                            uint64_t m1[16]={w0,w1,w2,W3,w4,w5,w6,w7,w8,w9,1,0x5555666677778888ULL,0,0,0,0};
                            uint64_t m2[16]={w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8+dW8,w9,1,0x5555666677778888ULL-DELTA,0,0,0,0};
                            uint64_t dw22 = (s0_64(w7 + dW7) - s0_64(w7)) + dW6;
                            #pragma omp critical
                            {
                                std::printf("\n*** [%.2fs] SPARSE dW[21]=0x%016llx (dW[22]=0x%016llx) HIT! ***\n",
                                            omp_get_wtime() - t0, (unsigned long long)tgt21, (unsigned long long)dw22);
                                if (!got_double.load()) {
                                    std::memcpy(win_m1, m1, sizeof(m1)); std::memcpy(win_m2, m2, sizeof(m2));
                                    win_dw21 = tgt21; win_dw22 = dw22;
                                }
                                std::fflush(stdout);
                            }
                        }

                        // NOW ALSO SOLVE w7 FOR SPARSE dW[22] (0, MSB, +-2^b)!!
                        // Note: w7 is FREE as long as Step 8 & Step 9 still close cleanly!
                        for (uint64_t tgt22 : targets) {
                            sv.solve(dW7, tgt22 - dW6, 0, 0, 0, 1, 60000, w7s, (uint8_t)splitmix64(rng));
                            if (w7s.empty()) continue;
                            uint64_t w7 = w7s[0];
                            State64 s1_8 = step64(s1_7, K512[7], w7), s2_8 = step64(s2_7, K512[7], w7 + dW7);
                            uint64_t M8 = s1_8.v[4] ^ s2_8.v[4], dW8, b1_8, t21_8; eval_dW_step64(s1_8, s2_8, 8, false, dW8, b1_8, t21_8);
                            uint64_t w8 = -(s1_8.v[3] + b1_8);
                            State64 s1_9 = step64(s1_8, K512[8], w8);
                            uint64_t b1_9 = s1_9.v[7] + S1_64(s1_9.v[4]) + Ch64(s1_9.v[4], s1_9.v[5], s1_9.v[6]) + K512[9];
                            uint64_t w9 = M8 - (s1_9.v[3] + b1_9);
                            uint64_t m1[16]={w0,w1,w2,W3,w4,w5,w6,w7,w8,w9,1,0x5555666677778888ULL,0,0,0,0};
                            uint64_t m2[16]={w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8+dW8,w9,1,0x5555666677778888ULL-DELTA,0,0,0,0};
                            State64 o1 = sha512_compress(iv0, m1, 21), o2 = sha512_compress(iv0, m2, 21);
                            if (std::memcmp(o1.v, o2.v, sizeof(o1.v)) == 0) {
                                tot_h2.fetch_add(1, std::memory_order_relaxed);
                                if (got_double.exchange(1) == 0) {
                                    #pragma omp critical
                                    {
                                        std::memcpy(win_m1, m1, sizeof(m1)); std::memcpy(win_m2, m2, sizeof(m2));
                                        win_dw21 = tgt21; win_dw22 = tgt22;
                                        std::printf("\n*** [%.2fs] DOUBLE-SPARSE 21-STEP COLLISION: dW[21]=0x%016llx, dW[22]=0x%016llx!! ***\n",
                                                    omp_get_wtime() - t0, (unsigned long long)tgt21, (unsigned long long)tgt22);
                                        std::printf("M1 = ["); for(int i=0;i<16;i++) std::printf("0x%016llx%s",(unsigned long long)m1[i],i<15?",":"");
                                        std::printf("]\nM2 = ["); for(int i=0;i<16;i++) std::printf("0x%016llx%s",(unsigned long long)m2[i],i<15?",":"");
                                        std::printf("]\n"); std::fflush(stdout);
                                    }
                                }
                                break;
                            }
                        }
                        if (got_double.load(std::memory_order_relaxed)) break;
                    }
                }
            }
        }
    }
    std::printf("\nSEARCH DONE (%.2fs): D2_uniq=%llu | sparse_dW21=%llu | double_sparse=%llu\n",
                omp_get_wtime() - t0, (unsigned long long)tot_d2.load(),
                (unsigned long long)tot_h1.load(), (unsigned long long)tot_h2.load());
    if (got_single.load() || got_double.load()) {
        std::printf("=== EVALUATING BLACK-BOX SHA-512 DISTINGUISHERS (dW21=0x%016llx, dW22=0x%016llx) ===\n",
                    (unsigned long long)win_dw21, (unsigned long long)win_dw22);
        eval_distinguisher(iv0, win_m1, win_m2, 29, 1<<18, 29);
        eval_distinguisher(iv0, win_m1, win_m2, 30, 1<<20, 30);
        eval_distinguisher(iv0, win_m1, win_m2, 31, 1<<20, 31);
    }
    return 0;
}
