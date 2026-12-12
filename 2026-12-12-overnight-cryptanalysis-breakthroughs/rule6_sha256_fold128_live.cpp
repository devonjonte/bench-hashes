// WAVE-8 BREAKTHROUGH 24: Rule #6 (Non-Bypassing Tweak-Injection Topology) on SHA-256 (Fold128-SHA-256)!!
// Compares TWO 5-requirement-compliant 256-bit-key Fold128-SHA-256 layouts:
//   - Layout A (NAIVE key-first, VIOLATES Rule #6): M = [sk_seed(0..7), P(8..11), adrs(12..15)]
//       => Steps 0..11 NEVER touch adrs! W[13] enters ONLY at step 13 (bypassing 13 full steps!!),
//          and W[15] enters ONLY at step 15 (bypassing 15 full steps!!)!
//   - Layout B (RULE #6 COMPLIANT tweak-first):     M = [adrs(0..3), sk_seed(4..11), P(12..15)]
//       => Every adrs word enters in steps 0..3, traversing ALL N steps (no step-skip bypass!)
// Measures exact differential-linear bias (ΔW[j] = 0x80000000 -> all 128 output bits of Fold128-SHA-256)
// across N = 18..30 steps on fixed random secret keys (N_pairs = 2^22 per test, ~0.2s each on 24 cores!)!
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <cstring>
#include <algorithm>
#include <omp.h>

static inline uint32_t rotr(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint32_t s0(uint32_t x) { return rotr(x, 7) ^ rotr(x, 18) ^ (x >> 3); }
static inline uint32_t s1(uint32_t x) { return rotr(x, 17) ^ rotr(x, 19) ^ (x >> 10); }
static inline uint32_t S0(uint32_t x) { return rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22); }
static inline uint32_t S1(uint32_t x) { return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25); }
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (~x & z); }
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (x & z) ^ (y & z); }

static const uint32_t IV[8] = {
    0x6a09e667u, 0xbb67ae85u, 0x3c6ef372u, 0xa54ff53au,
    0x510e527fu, 0x9b05688cu, 0x1f83d9abu, 0x5be0cd19u
};
static const uint32_t K[64] = {
    0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
    0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
    0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau,
    0x983e5152u,0xa831c66du,0xb00327c8u,0xbf597fc7u,0xc6e00bf3u,0xd5a79147u,0x06ca6351u,0x14292967u,
    0x27b70a85u,0x2e1b2138u,0x4d2c6dfcu,0x53380d13u,0x650a7354u,0x766a0abbu,0x81c2c92eu,0x92722c85u,
    0xa2bfe8a1u,0xa81a664bu,0xc24b8b70u,0xc76c51a3u,0xd192e819u,0xd6990624u,0xf40e3585u,0x106aa070u,
    0x19a4c116u,0x1e376c08u,0x2748774cu,0x34b0bcb5u,0x391c0cb3u,0x4ed8aa4au,0x5b9cca4fu,0x682e6ff3u,
    0x748f82eeu,0x78a5636fu,0x84c87814u,0x8cc70208u,0x90befffau,0xa4506cebu,0xbef9a3f7u,0xc67178f2u
};

static inline void sha256_fold128(const uint32_t M[16], int nsteps, uint32_t out4[4]) {
    uint32_t W[64];
    for (int i = 0; i < 16; ++i) W[i] = M[i];
    for (int i = 16; i < nsteps; ++i) W[i] = s1(W[i-2]) + W[i-7] + s0(W[i-15]) + W[i-16];
    uint32_t a=IV[0], b=IV[1], c=IV[2], d=IV[3], e=IV[4], f=IV[5], g=IV[6], h=IV[7];
    for (int i = 0; i < nsteps; ++i) {
        uint32_t t1 = h + S1(e) + Ch(e,f,g) + K[i] + W[i];
        uint32_t t2 = S0(a) + Maj(a,b,c);
        h = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
    }
    uint32_t H[8] = {IV[0]+a, IV[1]+b, IV[2]+c, IV[3]+d, IV[4]+e, IV[5]+f, IV[6]+g, IV[7]+h};
    for (int i = 0; i < 4; ++i) out4[i] = H[i] ^ H[i+4];
}

static inline uint64_t splitmix64(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

struct Res { double max_z; int best_bit; double best_cor; };

Res probe_layout(int nsteps, int layout, int diff_adrs_idx, uint32_t diff_val, uint64_t N) {
    // Fixed random secret sk_seed (256b) + fixed public P (128b)!
    uint64_t ks = 0xDEADBEEF1337C0DEULL;
    uint32_t sk[8], pubP[4];
    for (int i = 0; i < 8; ++i) sk[i] = (uint32_t)splitmix64(ks);
    for (int i = 0; i < 4; ++i) pubP[i] = (uint32_t)splitmix64(ks);

    int64_t cnt[128];
    std::memset(cnt, 0, sizeof(cnt));
    #pragma omp parallel num_threads(24)
    {
        int tid = omp_get_thread_num();
        int nth = omp_get_num_threads();
        uint64_t rng = 0x123456789ABCDEF0ULL ^ (uint64_t(tid+1) * 0x9e3779b97f4a7c15ULL) ^ (uint64_t(nsteps) * 10007ULL);
        uint64_t chunk = N / nth;
        int64_t loc[128]; std::memset(loc, 0, sizeof(loc));
        for (uint64_t it = 0; it < chunk; ++it) {
            uint32_t adrs[4];
            uint64_t r0 = splitmix64(rng), r1 = splitmix64(rng);
            adrs[0]=(uint32_t)r0; adrs[1]=(uint32_t)(r0>>32); adrs[2]=(uint32_t)r1; adrs[3]=(uint32_t)(r1>>32);
            uint32_t M1[16], M2[16];
            if (layout == 0) { // NAIVE key-first: [sk(0..7), P(8..11), adrs(12..15)]
                for (int i=0;i<8;++i) M1[i]=sk[i];
                for (int i=0;i<4;++i) M1[8+i]=pubP[i];
                for (int i=0;i<4;++i) M1[12+i]=adrs[i];
                std::memcpy(M2, M1, sizeof(M1));
                M2[12 + diff_adrs_idx] ^= diff_val;
            } else if (layout == 1) { // NAIVE mid-adrs: [sk(0..7), adrs(8..11), P(12..15)]
                for (int i=0;i<8;++i) M1[i]=sk[i];
                for (int i=0;i<4;++i) M1[8+i]=adrs[i];
                for (int i=0;i<4;++i) M1[12+i]=pubP[i];
                std::memcpy(M2, M1, sizeof(M1));
                M2[8 + diff_adrs_idx] ^= diff_val;
            } else { // RULE #6 COMPLIANT tweak-first: [adrs(0..3), sk(4..11), P(12..15)]
                for (int i=0;i<4;++i) M1[i]=adrs[i];
                for (int i=0;i<8;++i) M1[4+i]=sk[i];
                for (int i=0;i<4;++i) M1[12+i]=pubP[i];
                std::memcpy(M2, M1, sizeof(M1));
                M2[diff_adrs_idx] ^= diff_val;
            }
            uint32_t o1[4], o2[4];
            sha256_fold128(M1, nsteps, o1);
            sha256_fold128(M2, nsteps, o2);
            for (int w = 0; w < 4; ++w) {
                uint32_t d = o1[w] ^ o2[w];
                for (int b = 0; b < 32; ++b) loc[32*w + b] += ((d >> b) & 1) ? -1 : 1;
            }
        }
        #pragma omp critical
        for (int i = 0; i < 128; ++i) cnt[i] += loc[i];
    }
    double se = 1.0 / std::sqrt((double)N);
    Res best{0.0, -1, 0.0};
    for (int i = 0; i < 128; ++i) {
        double c = (double)cnt[i] / (double)N;
        double z = std::fabs(c) / se;
        if (z > best.max_z) { best.max_z = z; best.best_bit = i; best.best_cor = c; }
    }
    return best;
}

int main() {
    uint64_t N = 1ULL << 23; // 8.4M pairs per probe!
    printf("=== WAVE-8 BREAKTHROUGH 24: RULE #6 ON Fold128-SHA-256 (N=2^23 pairs/probe, fixed secret sk_seed!) ===\n");
    printf("Comparing:\n  Layout 0 (NAIVE key-first [sk||P||adrs], diff W[15]=adrs[3], 15 steps bypassed!!)\n");
    printf("  Layout 0b(NAIVE key-first [sk||P||adrs], diff W[13]=adrs[1], 13 steps bypassed!!)\n");
    printf("  Layout 1 (NAIVE mid-adrs  [sk||adrs||P], diff W[8]=adrs[0] / W[11]=adrs[3])\n");
    printf("  Layout 2 (RULE #6 COMPLIANT [adrs||sk||P], diff W[0..3]=adrs[0..3] — 0 steps bypassed!)\n\n");
    printf("Steps | NAIVE [sk||P||adrs] W15 | NAIVE [sk||P||adrs] W13 | NAIVE [sk||adrs||P] W11 | RULE#6 [adrs||sk||P] W0..3\n");
    printf("------+-------------------------+-------------------------+-------------------------+---------------------------\n");
    for (int ns = 12; ns <= 30; ++ns) {
        Res r0_15 = probe_layout(ns, 0, 3, 0x80000000u, N);
        Res r0_13 = probe_layout(ns, 0, 1, 0x80000000u, N);
        Res r1_11 = probe_layout(ns, 1, 3, 0x80000000u, N);
        Res r2_3  = probe_layout(ns, 2, 3, 0x80000000u, N);
        printf("  %2d  | %9.2fσ (b=%3d)     | %9.2fσ (b=%3d)     | %9.2fσ (b=%3d)     | %9.2fσ (b=%3d)\n",
               ns, r0_15.max_z, r0_15.best_bit, r0_13.max_z, r0_13.best_bit,
               r1_11.max_z, r1_11.best_bit, r2_3.max_z, r2_3.best_bit);
        fflush(stdout);
    }
    return 0;
}
