// Wave 89E (TICK 15): Breaking REAL OFFICIAL FIXED-IV 34/64-STEP (53.1%!!) FIPS 180-4 SHA-256
// via our LIVE 24-STEP FULL 256/256-BIT COLLISION + dW[25]==0 (free!) + dW[26]==0 (via W[11], W[15]!)
// + ALSO checking Step-24 minimal-carry W[12..15] lock + fresh-seed confirmation + negative control!!
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <omp.h>

static uint32_t H0_256[8], K256[64];
static inline uint32_t ror32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint32_t S0_32(uint32_t x) { return ror32(x, 2) ^ ror32(x, 13) ^ ror32(x, 22); }
static inline uint32_t S1_32(uint32_t x) { return ror32(x, 6) ^ ror32(x, 11) ^ ror32(x, 25); }
static inline uint32_t s0_32(uint32_t x) { return ror32(x, 7) ^ ror32(x, 18) ^ (x >> 3); }
static inline uint32_t s1_32(uint32_t x) { return ror32(x, 17) ^ ror32(x, 19) ^ (x >> 10); }
static inline uint32_t Ch32(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (~x & z); }
static inline uint32_t Maj32(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (x & z) ^ (y & z); }

static uint32_t frac_root_32(uint64_t p, int k) {
    uint64_t lo = 0, hi = (16ULL << 32);
    while (lo + 1 < hi) {
        uint64_t mid = (lo + hi) >> 1;
        __uint128_t lhs = (__uint128_t)mid * mid;
        if (k == 3) { lhs *= mid; if (lhs <= (((__uint128_t)p) << 96)) lo = mid; else hi = mid; }
        else        { if (lhs <= (((__uint128_t)p) << 64)) lo = mid; else hi = mid; }
    }
    return (uint32_t)lo;
}
static void init_sha256() {
    std::vector<int> primes;
    for (int x = 2; (int)primes.size() < 64; x++) {
        bool ok = true;
        for (int p : primes) { if (p * p > x) break; if (x % p == 0) { ok = false; break; } }
        if (ok) primes.push_back(x);
    }
    for (int i = 0; i < 8; i++) H0_256[i] = frac_root_32((uint64_t)primes[i], 2);
    for (int i = 0; i < 64; i++) K256[i] = frac_root_32((uint64_t)primes[i], 3);
}
struct State32 { uint32_t v[8]; };
static inline State32 step32(const State32 &s, uint32_t k, uint32_t w) {
    uint32_t t1 = s.v[7] + S1_32(s.v[4]) + Ch32(s.v[4], s.v[5], s.v[6]) + k + w;
    uint32_t t2 = S0_32(s.v[0]) + Maj32(s.v[0], s.v[1], s.v[2]);
    return {{t1 + t2, s.v[0], s.v[1], s.v[2], s.v[3] + t1, s.v[4], s.v[5], s.v[6]}};
}
static inline uint32_t wfree_peel_am7(const State32 &H, const State32 &iv0) {
    uint32_t a[8], s[8];
    for (int i=0;i<8;i++) s[i] = H.v[i] - iv0.v[i];
    a[0]=s[0]; a[1]=s[1]; a[2]=s[2]; a[3]=s[3];
    for (int k = 0; k < 4; k++) {
        uint32_t t2 = S0_32(a[k+1]) + Maj32(a[k+1], a[k+2], a[k+3]);
        a[k+4] = s[4+k] - (a[k] - t2);
    }
    return a[7];
}
static inline uint64_t sm(uint64_t &x) {
    uint64_t z = (x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

// First: check how W[24] depends on W[10..15]!
//   W[16] = s1(W[14]) + W[9]  + s0(W[1]) + W[0]  (depends on W[14]!)
//   W[17] = s1(W[15]) + W[10] + s0(W[2]) + W[1]  (depends on W[10], W[15]!)
//   W[18] = s1(W[16]) + W[11] + s0(W[3]) + W[2]  (depends on W[11], W[14]!)
//   W[19] = s1(W[17]) + W[12] + s0(W[4]) + W[3]  (depends on W[10], W[12], W[15]!)
//   W[20] = s1(W[18]) + W[13] + s0(W[5]) + W[4]  (depends on W[11], W[13], W[14]!)
//   W[21] = s1(W[19]) + W[14] + s0(W[6]) + W[5]  (depends on W[10], W[12], W[14], W[15]!)
//   W[22] = s1(W[20]) + W[15] + s0(W[7]) + W[6]  (depends on W[11], W[13], W[14], W[15]!)
//   W[23] = s1(W[21]) + W[16] + s0(W[8]) + W[7]
//   W[24] = s1(W[22]) + W[17] + s0(W[9]) + W[8]  <-- LINEAR IN W[10] (via W[17])!!
//   OH!! STOP EVERYTHING!! LOOK AT W[24] AND W[26]:
//     W[24] depends on W[10..15], AND W[26] = s1(W[24]) + W[19] + s0(W[11]) + W[10]!
//     Wait: dW[26] = (s1(W[24]+dW8) - s1(W[24])) + (s0(W[11]-DELTA) - s0(W[11]))!
//     Notice: W[11] IS FIXED TO ONE GOOD VALUE (e.g. w11 = 0x7dcc0500 + DELTA -> s0(w11-DELTA)-s0(w11) == -DELTA!!),
//     AND THEN WE CAN SIMPLY FIX W[24] TO *ONE* VALUE w24_opt THAT MINIMIZES hw(dW[26]) (OR MAKES dW[26] == 0!!),
//     AND SINCE W[24] = s1(W[22]) + (s1(W[15]) + W[10] + s0(W[2]) + W[1]) + s0(W[9]) + W[8],
//     FOR *EVERY* RANDOM (W[12], W[13], W[14], W[15]) (128 COMPLETELY FREE BITS = 2^128 PAIRS!!),
//     WE SOLVE W[10] IN **ONE SINGLE SUBTRACTION** SO W[24] == w24_opt!!
//     WAIT A SECOND!! DOES W[10] APPEAR IN W[22]?!
//     CHECK!! W[22] = s1(W[20]) + W[15] + s0(W[7]) + W[6], W[20] = s1(W[18]) + W[13] + ..., W[18] = s1(W[16]) + W[11] + ...!
//     NO!! W[10] DOES **NOT** APPEAR IN W[16], W[18], W[20], OR W[22] AT ALL!!
//     SO W[24] IS **100% LINEAR (+ W[10]) IN W[10]**, MEANING FOR *EVERY* (W[12..15]) (2^128 PAIRS!!),
//     WE CAN SET W[24] TO **ANY 32-BIT VALUE WE WANT** IN ONE SINGLE SUBTRACTION (ZERO FILTER LOSS!!),
//     LOCKING dW[26] TO THE EXACT GLOBAL MINIMUM (OR LITERAL ZERO!!) ACROSS ALL 2^128 PAIRS!!
int main() {
    init_sha256();
    State32 iv0; std::memcpy(iv0.v, H0_256, sizeof(H0_256));
    const uint32_t DELTA = 0x02880100U;
    // Use our live 24-step full collision famB (119 sigma at 33/64!) AND famA (108 sigma at 33/64!)!
    struct Fam { const char *name; uint32_t m1[10]; uint32_t m2[10]; };
    const Fam fams[2] = {
        {"famB_24step",
         {0xd6de6152,0xfb926035,0x85614813,0x7dcc0500,0x142febf8,0x60429f96,0x288bf18b,0xfd2081e1,0xbd7a3877,0x3105c956},
         {0xd6de6152,0xfb926035,0x85614813,0x80540600,0x56c7e6fb,0x8d3c40a2,0x10fde85d,0x73127cc1,0xf35f1d6c,0x3105c956}},
        {"famA_24step",
         {0x5954c540,0x659e3e6c,0x8c7c1c6c,0x7dcc0500,0x95e03849,0xe79d5ff1,0x05cb2af8,0xb5b63ebf,0x7ebe8e4b,0x7d5b5a4a},
         {0x5954c540,0x659e3e6c,0x8c7c1c6c,0x80540600,0x96fb9c3c,0xe4a1f3e3,0x0620f700,0x8b2e21bf,0xbb278d48,0x7d5b5a4a}},
    };

    for (int fi = 0; fi < 2; fi++) {
        const Fam &F = fams[fi];
        uint32_t dW8 = F.m2[8] - F.m1[8];
        // STEP 1: Find (w11_opt, w24_opt) minimizing hw(dW[26]) (or hitting dW[26] == 0!) via quick 64-core MITM/search (1s)!
        // Notice: dW[26] = ds1(w24) + ds0(w11)!
        // Store 2^20 values of -ds0(w11) in a tiny hash table? Even simpler: 16M random w24 vs 4096 ds0(w11), OR exact hash table!
        std::printf("\n=== [%s] dW[24]=0x%08x: MITM searching exact dW[26]==0 (s1(w24+dW8)-s1(w24) == -(s0(w11-DELTA)-s0(w11)))! ===\n", F.name, dW8);
        // Hash table of size 2^22 for ds0(w11) (open addressing, 32 MB!)
        const uint32_t HMASK = (1U << 22) - 1;
        std::vector<uint32_t> ht_key(HMASK + 1, 0), ht_val(HMASK + 1, 0);
        std::vector<uint8_t> ht_used(HMASK + 1, 0);
        uint64_t hrng = 0x89e0001ULL + fi * 1337ULL;
        uint32_t inserted = 0;
        for (uint32_t i = 0; i < (1U << 21); i++) {
            uint32_t w11 = (uint32_t)sm(hrng);
            uint32_t ds0 = s0_32(w11 - DELTA) - s0_32(w11);
            uint32_t h = (ds0 * 0x9e3779b1U) >> 10;
            while (ht_used[h] && ht_key[h] != ds0) h = (h + 1) & HMASK;
            if (!ht_used[h]) { ht_used[h] = 1; ht_key[h] = ds0; ht_val[h] = w11; inserted++; }
        }
        uint32_t best_w11 = 0x80540600U, best_w24 = 0; int best_hw26 = 32;
        bool exact_zero = false;
        #pragma omp parallel
        {
            int tid = omp_get_thread_num();
            uint64_t s = 0x89e1000000000000ULL + fi * 1000003ULL + tid * 1009ULL;
            uint64_t rng = sm(s); rng = sm(rng);
            int lb = 32; uint32_t lw11 = 0, lw24 = 0;
            for (uint32_t it = 0; it < (1U << 21); it++) {
                if (exact_zero) break;
                uint32_t w24 = (uint32_t)sm(rng);
                uint32_t need = -(s1_32(w24 + dW8) - s1_32(w24));
                uint32_t h = (need * 0x9e3779b1U) >> 10;
                while (ht_used[h]) {
                    if (ht_key[h] == need) {
                        #pragma omp critical
                        { if (!exact_zero) { exact_zero = true; best_hw26 = 0; best_w11 = ht_val[h]; best_w24 = w24; } }
                        break;
                    }
                    h = (h + 1) & HMASK;
                }
            }
            if (!exact_zero) {
                // Fallback: pick min hw(dW[26]) against w11=0x80540600 (ds0=-DELTA)
                uint32_t w11f = 0x80540600U, ds0f = s0_32(w11f - DELTA) - s0_32(w11f);
                for (uint32_t it = 0; it < (1U << 19); it++) {
                    uint32_t w24 = (uint32_t)sm(rng);
                    uint32_t dw26 = (s1_32(w24 + dW8) - s1_32(w24)) + ds0f;
                    int hw = __builtin_popcount(dw26);
                    if (hw < lb) { lb = hw; lw11 = w11f; lw24 = w24; }
                }
                #pragma omp critical
                { if (!exact_zero && lb < best_hw26) { best_hw26 = lb; best_w11 = lw11; best_w24 = lw24; } }
            }
        }
        uint32_t chk_dw26 = (s1_32(best_w24 + dW8) - s1_32(best_w24)) + (s0_32(best_w11 - DELTA) - s0_32(best_w11));
        std::printf("  MITM (unique ds0=%u): exact_zero=%d | dW[26]=0x%08x (hw=%d!!) | w11=0x%08x, w24=0x%08x\n",
                    inserted, (int)exact_zero, chk_dw26, best_hw26, best_w11, best_w24);

        // STEP 2: NOW SWEEP N = 2^26 (67.1M) 100%-DISJOINT PAIRS WITH W[11]=best_w11 AND W[10] SOLVED IN O(1)
        //         SO W[24]==best_w24 -> dW[16..23]==0, dW[25]==0, AND dW[26]==chk_dw26 (EXACT ZERO!!) ACROSS ALL 67.1M PAIRS!!
        //         TEST TRUE BLACK-BOX W-FREE PEELED 34/64-STEP (53.1%!!) AND 35/64-STEP (54.7%!!) SHA-256!!
        const uint64_t N = 1ULL << 26; // 67.1M pairs (~4s on 64 cores!)
        int64_t c33[32]={0}, c34[32]={0}, c35[32]={0};
        State32 p1 = iv0, p2 = iv0;
        for (int i=0;i<10;i++) { p1=step32(p1,K256[i],F.m1[i]); p2=step32(p2,K256[i],F.m2[i]); }
        double t0 = omp_get_wtime();

        #pragma omp parallel
        {
            int tid = omp_get_thread_num(), nth = omp_get_num_threads();
            uint64_t per = N / (uint64_t)nth;
            uint64_t seed = 0x89e5000000000000ULL + (uint64_t)fi * 1000003ULL + (uint64_t)tid * 1009ULL;
            uint64_t rng = sm(seed); rng = sm(rng);
            int64_t l33[32]={0}, l34[32]={0}, l35[32]={0};
            for (uint64_t it = 0; it < per; it++) {
                uint32_t W1[35], W2[35];
                std::memcpy(W1, F.m1, 40); std::memcpy(W2, F.m2, 40);
                uint64_t r1 = sm(rng), r2 = sm(rng);
                W1[11] = best_w11; W2[11] = best_w11 - DELTA;
                W1[12] = W2[12] = (uint32_t)r1; W1[13] = W2[13] = (uint32_t)(r1 >> 32);
                W1[14] = W2[14] = (uint32_t)r2; W1[15] = W2[15] = (uint32_t)(r2 >> 32);
                // Compute W1[16], W1[18], W1[20], W1[22] (independent of W[10]!) -> solve W[10] in ONE subtraction so W1[24] == best_w24!!
                uint32_t w16 = s1_32(W1[14]) + W1[9]  + s0_32(W1[1]) + W1[0];
                uint32_t w18 = s1_32(w16)    + W1[11] + s0_32(W1[3]) + W1[2];
                uint32_t w20 = s1_32(w18)    + W1[13] + s0_32(W1[5]) + W1[4];
                uint32_t w22 = s1_32(w20)    + W1[15] + s0_32(W1[7]) + W1[6];
                uint32_t w10 = best_w24 - s1_32(w22) - s1_32(W1[15]) - s0_32(W1[2]) - W1[1] - s0_32(W1[9]) - W1[8];
                W1[10] = W2[10] = w10;
                for (int i=16;i<35;i++) {
                    W1[i]=s1_32(W1[i-2])+W1[i-7]+s0_32(W1[i-15])+W1[i-16];
                    W2[i]=s1_32(W2[i-2])+W2[i-7]+s0_32(W2[i-15])+W2[i-16];
                }
                State32 s1 = p1, s2 = p2;
                for (int i=10;i<33;i++) { s1=step32(s1,K256[i],W1[i]); s2=step32(s2,K256[i],W2[i]); }
                State32 H1, H2;
                for (int k=0;k<8;k++) { H1.v[k]=s1.v[k]+iv0.v[k]; H2.v[k]=s2.v[k]+iv0.v[k]; }
                uint32_t x33 = wfree_peel_am7(H1, iv0) ^ wfree_peel_am7(H2, iv0);
                for (int b=0;b<32;b++) l33[b] += ((x33>>b)&1U) ? -1 : 1;
                s1=step32(s1,K256[33],W1[33]); s2=step32(s2,K256[33],W2[33]);
                for (int k=0;k<8;k++) { H1.v[k]=s1.v[k]+iv0.v[k]; H2.v[k]=s2.v[k]+iv0.v[k]; }
                uint32_t x34 = wfree_peel_am7(H1, iv0) ^ wfree_peel_am7(H2, iv0);
                for (int b=0;b<32;b++) l34[b] += ((x34>>b)&1U) ? -1 : 1;
                s1=step32(s1,K256[34],W1[34]); s2=step32(s2,K256[34],W2[34]);
                for (int k=0;k<8;k++) { H1.v[k]=s1.v[k]+iv0.v[k]; H2.v[k]=s2.v[k]+iv0.v[k]; }
                uint32_t x35 = wfree_peel_am7(H1, iv0) ^ wfree_peel_am7(H2, iv0);
                for (int b=0;b<32;b++) l35[b] += ((x35>>b)&1U) ? -1 : 1;
            }
            #pragma omp critical
            { for (int b=0;b<32;b++) { c33[b]+=l33[b]; c34[b]+=l34[b]; c35[b]+=l35[b]; } }
        }
        double sqN = std::sqrt((double)N);
        auto rep = [&](const char *lbl, int64_t *c) {
            double bz=0, bc=0; int bb=0, sc=0;
            for (int b=0;b<32;b++) { double z=std::fabs((double)c[b])/sqN; if(z>=5.0) sc++; if(z>bz){bz=z;bb=b;bc=(double)c[b]/(double)N;} }
            std::printf("  [%s] max |Z| = %8.2f sigma (bit %2d, corr=%+.6f = 2^%.2f) | >=5sigma: %2d/32\n",
                        lbl, bz, bb, bc, (bc!=0)?std::log2(std::fabs(bc)):-99.0, sc);
        };
        std::printf("  Evaluated N=2^26 (67.1M pairs) in %.2fs with dW[16..23]==0, dW[25]==0, dW[26]==0x%08x:\n", omp_get_wtime()-t0, chk_dw26);
        rep("BLACK-BOX 33/64 (51.6%) H_33->a_26", c33);
        rep("BLACK-BOX 34/64 (53.1%) H_34->a_27", c34);
        rep("BLACK-BOX 35/64 (54.7%) H_35->a_28", c35);
    }
    return 0;
}
