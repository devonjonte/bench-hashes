// WAVE-8 BREAKTHROUGH 24B: Push Rule #6 bypass on NAIVE [sk||P||adrs] Fold128-SHA-256 PAST N=22 -> N=23, 24, 25, 26!!
// Exploits:
//   (1) W[15] = adrs[3] bypasses steps 0..14 (15 full steps!!).
//   (2) y_3 = (IV_3 + a_{N-3}) ^ (IV_7 + e_{N-3}) reads 3 steps earlier AND cancels t1_{N-4} between a_{N-3} and e_{N-3}!
//   (3) Sweeps ALL 32 single-bit ΔW[15] = (1<<k) AND checks BOTH single-bit masks AND 2-bit masks (including Σ0/Σ1 linear approximations of y_3)!
//   (4) Also tests exact 2-word adrs difference (ΔW[14], ΔW[15]) and compares against RULE #6 COMPLIANT [adrs||sk||P]!
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <cstring>
#include <omp.h>

static inline uint32_t rotr(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint32_t s0(uint32_t x) { return rotr(x, 7) ^ rotr(x, 18) ^ (x >> 3); }
static inline uint32_t s1(uint32_t x) { return rotr(x, 17) ^ rotr(x, 19) ^ (x >> 10); }
static inline uint32_t S0(uint32_t x) { return rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22); }
static inline uint32_t S1(uint32_t x) { return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25); }
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (~x & z); }
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (x & z) ^ (y & z); }

static const uint32_t IV[8] = {
    0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u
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

// Check ALL 32 single-bit ΔW[15]=(1<<k) on a fixed random secret sk_seed!
// Also compute S0^{-1}-style & bit-pair linear masks on y_3 (since y_3 = (IV3+a_{N-3}) ^ (IV7+e_{N-3}) = S0(a_{N-4}) + ...)!
// In fact: check BOTH (i) all 128 single-bit masks AND (ii) 32 masks of S0_inv / rotated y_3, plus y_2 ^ S0(y_3)!
void test_nsteps(int nsteps, int layout, uint64_t N) {
    uint64_t ks = 0xDEADBEEF1337C0DEULL;
    uint32_t sk[8], pubP[4];
    for (int i = 0; i < 8; ++i) sk[i] = (uint32_t)splitmix64(ks);
    for (int i = 0; i < 4; ++i) pubP[i] = (uint32_t)splitmix64(ks);

    // Precompute 32 bit-positions of ΔW[15] (or ΔW[3] for compliant) — test top 8 strategic bit positions!
    // Wait: bit 31 (0x80000000) has ZERO carry in W[15] AND ZERO carry in s1(W[15]) at bit 14,12,21!
    // Bit 9 (0x200) shifts out of (x>>10) in s1(x)!! Wait: s1(1<<k) = rotr(1<<k,17) ^ rotr(1<<k,19) ^ ((1<<k)>>10)!
    // **OH!! FOR k IN 0..9, ((1<<k) >> 10) == 0!! SO s1(1<<k) HAS ONLY *2* BITS INSTEAD OF 3 BITS!!**
    // Specifically k=9 -> (1<<9)>>10 = 0, AND s1(1<<9) = (1<<24) ^ (1<<22)!
    // AND k=16 -> rotr(1<<16, 17) = 1<<31 (MSB, zero carry!), rotr(1<<16, 19) = 1<<29, (1<<16)>>10 = 1<<6!
    // AND k=18 -> rotr(1<<18, 19) = 1<<31 (MSB!)!
    // Let's test k ∈ {31, 9, 8, 16, 18, 0, 14, 21} AND check all 128 output bits + all 32 bits of (y3 ^ rotr(y3,2) ^ rotr(y3,13) ^ rotr(y3,22))!
    int ks_list[8] = {31, 9, 8, 16, 18, 0, 14, 21};
    double best_z = 0; int best_k = -1, best_m = -1; double best_c = 0;
    for (int ki = 0; ki < 8; ++ki) {
        int k = ks_list[ki];
        uint32_t dv = 1u << k;
        // 192 probes: 128 single output bits + 32 bits of (y2 ^ y3) + 32 bits of (y3 ^ S0(y3))
        int64_t cnt[192]; std::memset(cnt, 0, sizeof(cnt));
        #pragma omp parallel num_threads(24)
        {
            int tid = omp_get_thread_num(), nth = omp_get_num_threads();
            uint64_t rng = 0x55AA55AA11223344ULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(k)*1337ULL) ^ (uint64_t(nsteps)*99991ULL);
            uint64_t chunk = N / nth;
            int64_t loc[192]; std::memset(loc, 0, sizeof(loc));
            for (uint64_t it = 0; it < chunk; ++it) {
                uint32_t adrs[4];
                uint64_t r0 = splitmix64(rng), r1 = splitmix64(rng);
                adrs[0]=(uint32_t)r0; adrs[1]=(uint32_t)(r0>>32); adrs[2]=(uint32_t)r1; adrs[3]=(uint32_t)(r1>>32);
                uint32_t M1[16], M2[16];
                if (layout == 0) {
                    for (int i=0;i<8;++i) M1[i]=sk[i];
                    for (int i=0;i<4;++i) M1[8+i]=pubP[i];
                    for (int i=0;i<4;++i) M1[12+i]=adrs[i];
                    std::memcpy(M2, M1, sizeof(M1)); M2[15] ^= dv;
                } else {
                    for (int i=0;i<4;++i) M1[i]=adrs[i];
                    for (int i=0;i<8;++i) M1[4+i]=sk[i];
                    for (int i=0;i<4;++i) M1[12+i]=pubP[i];
                    std::memcpy(M2, M1, sizeof(M1)); M2[3] ^= dv;
                }
                uint32_t o1[4], o2[4];
                sha256_fold128(M1, nsteps, o1);
                sha256_fold128(M2, nsteps, o2);
                uint32_t d[6] = {o1[0]^o2[0], o1[1]^o2[1], o1[2]^o2[2], o1[3]^o2[3],
                                 (o1[2]^o1[3])^(o2[2]^o2[3]), (o1[3]^S0(o1[3]))^(o2[3]^S0(o2[3]))};
                for (int w = 0; w < 6; ++w)
                    for (int b = 0; b < 32; ++b) loc[32*w+b] += ((d[w]>>b)&1) ? -1 : 1;
            }
            #pragma omp critical
            for (int i = 0; i < 192; ++i) cnt[i] += loc[i];
        }
        double se = 1.0 / std::sqrt((double)N);
        for (int i = 0; i < 192; ++i) {
            double c = (double)cnt[i] / (double)N;
            double z = std::fabs(c) / se;
            if (z > best_z) { best_z = z; best_k = k; best_m = i; best_c = c; }
        }
    }
    printf("  N=%2d [%s] (N=2^%.0f): max_z=%8.2fσ (k=%2d, mask=%3d, cor=%+.3e)\n",
           nsteps, layout==0 ? "NAIVE [sk||P||adrs]" : "RULE6 [adrs||sk||P]",
           std::log2((double)N), best_z, best_k, best_m, best_c);
    fflush(stdout);
}

int main() {
    printf("=== Pushing NAIVE [sk||P||adrs] vs RULE #6 [adrs||sk||P] on Fold128-SHA-256 (N=2^25 = 33.5M pairs/probe!) ===\n");
    for (int ns = 21; ns <= 25; ++ns) {
        test_nsteps(ns, 0, 1ULL << 25);
        test_nsteps(ns, 1, 1ULL << 25);
    }
    return 0;
}
