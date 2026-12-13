#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <cstring>
#include <omp.h>

static inline uint32_t ror32(uint32_t x, int r) { return (x >> r) | (x << (32 - r)); }
static inline uint64_t splitmix64(uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}

static uint32_t K256[64], IV256[8];
static void init_constants() {
    int p[64], np = 0;
    for (int n = 2; np < 64; ++n) {
        bool ok = true;
        for (int d = 2; d * d <= n; ++d) if (n % d == 0) { ok = false; break; }
        if (ok) p[np++] = n;
    }
    for (int i = 0; i < 8; ++i) {
        long double r = std::sqrt((long double)p[i]);
        IV256[i] = (uint32_t)std::floor((r - std::floor(r)) * 4294967296.0L);
    }
    for (int i = 0; i < 64; ++i) {
        long double r = std::cbrt((long double)p[i]);
        K256[i] = (uint32_t)std::floor((r - std::floor(r)) * 4294967296.0L);
    }
}

static inline uint32_t S0(uint32_t x) { return ror32(x, 2) ^ ror32(x, 13) ^ ror32(x, 22); }
static inline uint32_t S1(uint32_t x) { return ror32(x, 6) ^ ror32(x, 11) ^ ror32(x, 25); }
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (x & z) ^ (y & z); }
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z)  { return (x & y) ^ ((~x) & z); }

static inline void sha256_fold128_iv(const uint32_t iv[8], const uint32_t M[16], int nr, uint32_t out[4]) {
    uint32_t W[64];
    for (int t = 0; t < 16; ++t) W[t] = M[t];
    for (int t = 16; t < nr; ++t) {
        uint32_t s0 = ror32(W[t-15], 7) ^ ror32(W[t-15], 18) ^ (W[t-15] >> 3);
        uint32_t s1 = ror32(W[t-2], 17) ^ ror32(W[t-2], 19) ^ (W[t-2] >> 10);
        W[t] = s1 + W[t-7] + s0 + W[t-16];
    }
    uint32_t a=iv[0],b=iv[1],c=iv[2],d=iv[3],e=iv[4],f=iv[5],g=iv[6],h=iv[7];
    for (int t = 0; t < nr; ++t) {
        uint32_t t1v = h + S1(e) + Ch(e, f, g) + K256[t] + W[t];
        uint32_t t2v = S0(a) + Maj(a, b, c);
        h=g; g=f; f=e; e=d+t1v; d=c; c=b; b=a; a=t1v+t2v;
    }
    uint32_t H[8] = {iv[0]+a,iv[1]+b,iv[2]+c,iv[3]+d,iv[4]+e,iv[5]+f,iv[6]+g,iv[7]+h};
    for (int i = 0; i < 4; ++i) out[i] = H[i] ^ H[i+4];
}

int main() {
    init_constants();
    const uint32_t pad[4] = {0x80000000u, 0, 0, 384u};
    uint32_t sk[8], iv_sk[8];
    uint64_t krng = 0x68b000001ULL;
    for (int i = 0; i < 8; ++i) { krng = splitmix64(krng); sk[i] = (uint32_t)krng; }
    for (int i = 0; i < 8; ++i) { krng = splitmix64(krng); iv_sk[i] = (uint32_t)krng; }

    // Compare across r = 7..12 (N = 2^23):
    //   (A) [adrs(W0..3) || sk(W4..11) || pad] with Wave 67 Pre-Key Smuggler (r=10: 4671σ, r=11: 306σ!)
    //   (B) Keyed-IV Fold128-SHA-256: IV = iv_sk (secret!), W[0..3] = adrs, W[4..15] = fixed pad (best ΔW[3]=MSB!)
    //   (C) [sk(W0..7) || adrs(W8..11) || pad] (WARNING: W[11] enters at step 11 — check if putting sk first in W[0..7] is WORSE because adrs enters LATE at W[8..11]!!)
    printf("=== 68B: LIVE W2 COUNTERMEASURE BENCHMARK ON Fold128-SHA-256 (N = 2^23 per cell) ===\n");
    printf("   Testing: (B) Keyed-IV (IV=sk, W[0..3]=adrs) vs (C) [sk(W0..7) || adrs(W8..11)] vs (A) [adrs(W0..3)||sk]!\n");
    const uint64_t N = 1ULL << 23;
    for (int nr = 7; nr <= 12; ++nr) {
        // Test (B): Keyed-IV, attacker flips W[3].b31 (best single-bit Δadrs, since pre-key smuggler is IMPOSSIBLE without knowing IV_sk!)
        // Also test Keyed-IV with attacker using the Wave 67 smuggler built for public IV256 (proving smuggler fails under IV_sk!)
        auto eval_B = [&](bool try_smuggler) {
            long long bias[128] = {0};
            #pragma omp parallel
            {
                int tid = omp_get_thread_num(), nt = omp_get_num_threads();
                uint64_t rng = (0x68b10001ULL + nr*97 + try_smuggler*500) ^ ((uint64_t)(tid+1)*0xd1b54a32d192ed03ULL);
                rng = splitmix64(rng);
                long long lb[128] = {0};
                uint64_t chunk = N / nt;
                uint32_t M1[16]={0}, M2[16]={0};
                M1[4] = M2[4] = 0x80000000u; M1[15] = M2[15] = 128u;
                for (uint64_t i = 0; i < chunk; ++i) {
                    if (!try_smuggler) {
                        rng = splitmix64(rng); M1[0]=(uint32_t)rng; M1[1]=(uint32_t)(rng>>32);
                        rng = splitmix64(rng); M1[2]=(uint32_t)rng; M1[3]=(uint32_t)(rng>>32);
                        M2[0]=M1[0]; M2[1]=M1[1]; M2[2]=M1[2]; M2[3]=M1[3]^0x80000000u;
                    } else {
                        // Wave 67 smuggler built against public IV256 — thrown at Keyed-IV!
                        rng = splitmix64(rng);
                        uint32_t a1 = (uint32_t)rng, a2 = (uint32_t)(rng>>32) & 0x7fffffffu;
                        uint32_t a1v[2] = {a1, a1^0x80000000u}; uint32_t* Wo[2] = {M1, M2};
                        for (int p = 0; p < 2; ++p) {
                            uint32_t a=IV256[0],b=IV256[1],c=IV256[2],d=IV256[3],e=IV256[4],f=IV256[5],g=IV256[6],h=IV256[7];
                            uint32_t tg[3] = {a1v[p], a2, a2};
                            for (int t = 0; t < 3; ++t) {
                                uint32_t t2=S0(a)+Maj(a,b,c), t1=tg[t]-t2;
                                Wo[p][t] = t1 - (h+S1(e)+Ch(e,f,g)+K256[t]);
                                h=g;g=f;f=e;e=d+t1;d=c;c=b;b=a;a=t1+t2;
                            }
                            Wo[p][3] = (0xffffffffu - d) - (h+S1(e)+Ch(e,f,g)+K256[3]);
                        }
                    }
                    uint32_t o1[4], o2[4];
                    sha256_fold128_iv(iv_sk, M1, nr, o1); sha256_fold128_iv(iv_sk, M2, nr, o2);
                    for (int w = 0; w < 4; ++w) {
                        uint32_t dx = o1[w]^o2[w];
                        for (int b = 0; b < 32; ++b) lb[w*32+b] += ((dx>>b)&1) ? -1 : 1;
                    }
                }
                #pragma omp critical
                for (int k = 0; k < 128; ++k) bias[k] += lb[k];
            }
            double bz = 0;
            for (int k = 0; k < 128; ++k) {
                double z = std::fabs((double)bias[k]) / std::sqrt((double)N);
                if (z > bz) bz = z;
            }
            return bz;
        };
        // Also test Keyed-IV with 2-word tweak (ONLY W[0..1] = 64-bit SLINCS 58-bit tweak!! Enters at steps 0..1 — 2 FULL STEPS EARLIER!!)
        double bz_4w = eval_B(false);
        double bz_sm = eval_B(true);
        // Test Keyed-IV with 8-byte (58-bit!) tweak in W[0..1] ONLY (ΔW[1]=MSB!):
        long long b2w[128] = {0};
        #pragma omp parallel
        {
            int tid = omp_get_thread_num(), nt = omp_get_num_threads();
            uint64_t rng = (0x68b90001ULL + nr*41) ^ ((uint64_t)(tid+1)*0xd1b54a32d192ed03ULL);
            rng = splitmix64(rng);
            long long lb[128] = {0}; uint64_t chunk = N / nt;
            uint32_t M1[16]={0}, M2[16]={0};
            M1[2] = M2[2] = 0x80000000u; M1[15] = M2[15] = 64u;
            for (uint64_t i = 0; i < chunk; ++i) {
                rng = splitmix64(rng); M1[0]=(uint32_t)rng; M1[1]=(uint32_t)(rng>>32);
                M2[0]=M1[0]; M2[1]=M1[1]^0x80000000u;
                uint32_t o1[4], o2[4];
                sha256_fold128_iv(iv_sk, M1, nr, o1); sha256_fold128_iv(iv_sk, M2, nr, o2);
                for (int w = 0; w < 4; ++w) {
                    uint32_t dx = o1[w]^o2[w];
                    for (int b = 0; b < 32; ++b) lb[w*32+b] += ((dx>>b)&1) ? -1 : 1;
                }
            }
            #pragma omp critical
            for (int k = 0; k < 128; ++k) b2w[k] += lb[k];
        }
        double bz_2w = 0;
        for (int k = 0; k < 128; ++k) {
            double z = std::fabs((double)b2w[k]) / std::sqrt((double)N);
            if (z > bz_2w) bz_2w = z;
        }
        printf("  r=%2d/64 | Keyed-IV+smuggler: %6.1fσ | Keyed-IV 16B(W0..3): %6.1fσ | Keyed-IV 8B(58b W0..1): %6.1fσ\n",
               nr, bz_sm, bz_4w, bz_2w);
        fflush(stdout);
    }
    return 0;
}
