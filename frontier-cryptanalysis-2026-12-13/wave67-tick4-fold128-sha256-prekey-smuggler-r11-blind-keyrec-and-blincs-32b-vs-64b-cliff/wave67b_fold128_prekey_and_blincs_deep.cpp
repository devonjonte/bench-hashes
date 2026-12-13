#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <cstring>
#include <vector>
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

static inline void sha256_fold128(const uint32_t M[16], int nr, uint32_t out[4]) {
    uint32_t W[64];
    for (int t = 0; t < 16; ++t) W[t] = M[t];
    for (int t = 16; t < nr; ++t) {
        uint32_t s0 = ror32(W[t-15], 7) ^ ror32(W[t-15], 18) ^ (W[t-15] >> 3);
        uint32_t s1 = ror32(W[t-2], 17) ^ ror32(W[t-2], 19) ^ (W[t-2] >> 10);
        W[t] = s1 + W[t-7] + s0 + W[t-16];
    }
    uint32_t a=IV256[0],b=IV256[1],c=IV256[2],d=IV256[3],e=IV256[4],f=IV256[5],g=IV256[6],h=IV256[7];
    for (int t = 0; t < nr; ++t) {
        uint32_t S1 = ror32(e, 6) ^ ror32(e, 11) ^ ror32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1 = h + S1 + ch + K256[t] + W[t];
        uint32_t S0 = ror32(a, 2) ^ ror32(a, 13) ^ ror32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2 = S0 + maj;
        h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
    }
    uint32_t H[8] = {IV256[0]+a,IV256[1]+b,IV256[2]+c,IV256[3]+d,IV256[4]+e,IV256[5]+f,IV256[6]+g,IV256[7]+h};
    for (int i = 0; i < 4; ++i) out[i] = H[i] ^ H[i+4];
}

// Compute exact s_4 given W[0..3] (100% key-independent!)
static inline void sha256_s4(const uint32_t W4[4], uint32_t st[8]) {
    uint32_t a=IV256[0],b=IV256[1],c=IV256[2],d=IV256[3],e=IV256[4],f=IV256[5],g=IV256[6],h=IV256[7];
    for (int t = 0; t < 4; ++t) {
        uint32_t S1 = ror32(e, 6) ^ ror32(e, 11) ^ ror32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1 = h + S1 + ch + K256[t] + W4[t];
        uint32_t S0 = ror32(a, 2) ^ ror32(a, 13) ^ ror32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2 = S0 + maj;
        h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
    }
    st[0]=a;st[1]=b;st[2]=c;st[3]=d;st[4]=e;st[5]=f;st[6]=g;st[7]=h;
}

// Given any desired (a_1, a_2, a_3), solve in O(1) for the EXACT W[0], W[1], W[2] that produce them!
static inline void solve_W012_for_a123(uint32_t target_a1, uint32_t target_a2, uint32_t target_a3, uint32_t W3[3], uint32_t st3[8]) {
    uint32_t a=IV256[0],b=IV256[1],c=IV256[2],d=IV256[3],e=IV256[4],f=IV256[5],g=IV256[6],h=IV256[7];
    uint32_t targets[3] = {target_a1, target_a2, target_a3};
    for (int t = 0; t < 3; ++t) {
        uint32_t S1 = ror32(e, 6) ^ ror32(e, 11) ^ ror32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t S0 = ror32(a, 2) ^ ror32(a, 13) ^ ror32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2 = S0 + maj;
        // We want t1 + t2 = targets[t] => t1 = targets[t] - t2
        uint32_t t1 = targets[t] - t2;
        W3[t] = t1 - (h + S1 + ch + K256[t]);
        h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
    }
    st3[0]=a;st3[1]=b;st3[2]=c;st3[3]=d;st3[4]=e;st3[5]=f;st3[6]=g;st3[7]=h;
}

// Given W[0..2] (which fixes s_3) and desired e_4, solve W[3] so e_4 = target_e4 (or a_4 = target_a4)
// And MORE POWERFUL: condition (b_4, c_4, f_4, g_4) at MSB (bit 31) so Maj_4(a_4,b_4,c_4) & Ch_4(e_4,f_4,g_4) & Maj_5 & Ch_5 absorb Δa_4=MSB & Δe_4=MSB!
// Specifically:
//   - At t=4: ΔMaj_4(a_4, b_4, c_4) == 0 iff b_4.b31 == c_4.b31 (i.e. a_3.b31 == a_2.b31)!
//   - At t=4: ΔCh_4(e_4, f_4, g_4)  == 0 iff f_4.b31 == g_4.b31 (i.e. e_3.b31 == e_2.b31)!
//   - Even better: at t=4, Δt1_4 = ΔS1(e_4) = ror(MSB,6)^ror(MSB,11)^ror(MSB,25) = b25^b20^b06 (if ΔCh_4=0!),
//     and Δt2_4 = ΔS0(a_4) = ror(MSB,2)^ror(MSB,13)^ror(MSB,22) = b29^b18^b09 (if ΔMaj_4=0!).
//   - AND if we ALSO pick b_4 == c_4 (all 32 bits! i.e. a_3 == a_2!) and f_4 == g_4 at ALL 32 bits, wait:
//     e_3 = d_2 + t1_2 = a_0 + (a_3 - t2_2) and e_2 = d_1 + t1_1 = c_0 + (a_2 - t2_1).
//     We can sample random (a_1, a_2, a_3) with a_3.b31 == a_2.b31 AND e_3.b31 == e_2.b31 AND EVEN MORE:
//     fix ALL 32 bits of (b_4 ^ c_4) = 0 (a_3 == a_2) AND (f_4 ^ g_4) low-weight, AND check r = 10, 11, 12, 13, 14!!

static void test_prekey_fold128() {
    printf("=== 67B-1: PRE-KEY STATE-CONTROLLED (W[0..3]=adrs) UNKNOWN-KEY Π_PRF ATTACK ON Fold128-SHA-256 ===\n");
    const uint32_t pad[4] = {0x80000000u, 0, 0, 384u};
    uint32_t keys[8][8];
    uint64_t krng = 0x67b1f01d0001ULL;
    for (int ki = 0; ki < 8; ++ki)
        for (int i = 0; i < 8; ++i) { krng = splitmix64(krng); keys[ki][i] = (uint32_t)krng; }

    // Mode 0: Unfiltered random adrs[0..3], ΔW[3] = 0x80000000 (confirm r=10 across 8 unknown keys!)
    // Mode 1: Pre-key filtered adrs[0..3]:
    //   - Force b_4.b31 == c_4.b31 (ΔMaj_4 == 0 at prob 1.000!)
    //   - Force f_4.b31 == g_4.b31 (ΔCh_4 == 0 at prob 1.000!)
    //   - Force a_4.b29=a_4.b18=a_4.b09=0 (kill carries in Σ_0(a_4)?) — actually test Δe_4=MSB, Δa_4=MSB with exact 4-bit condition:
    //     (a_3 == a_2 at b31) AND (e_3 == e_2 at b31) AND (e_4.b25 == e_4.b20 == e_4.b06) AND (a_4.b29 == a_4.b18 == a_4.b09)!
    //   - Even better: ALSO test pre-key FILTER where ΔMaj_4 == 0 AND ΔCh_4 == 0 AND f_4 == g_4 on {b31, b25, b20, b06} AND b_4 == c_4 on {b31, b29, b18, b09}!
    const uint64_t N = 1ULL << 24; // 16.78M pairs!
    for (int mode = 0; mode <= 2; ++mode) {
        const char* mname = (mode == 0) ? "UNFILTERED (random adrs, ΔW[3]=MSB)"
                          : (mode == 1) ? "PRE-KEY FILTER A (ΔMaj_4=0 & ΔCh_4=0 @ prob 1.000!)"
                                        : "PRE-KEY FILTER B (a_3==a_2 & e_3.b31==e_2.b31 & Ch_5/Maj_5 quiet!)";
        printf("\n--- Mode %d: %s (N=2^24) ---\n", mode, mname);
        for (int nr = 10; nr <= 14; ++nr) {
            // Run on Key #0 first (and for hits > 6 sigma, verify all 8 independent unknown keys!)
            long long bias[128] = {0};
            #pragma omp parallel
            {
                int tid = omp_get_thread_num(), nt = omp_get_num_threads();
                uint64_t rng = (0x67b10001ULL + mode*1000 + nr*17) ^ ((uint64_t)(tid+1)*0xd1b54a32d192ed03ULL);
                rng = splitmix64(rng);
                long long lb[128] = {0};
                uint64_t chunk = N / nt;
                uint32_t M1[16], M2[16];
                for (int i = 0; i < 8; ++i) M1[4+i] = M2[4+i] = keys[0][i];
                for (int i = 0; i < 4; ++i) M1[12+i] = M2[12+i] = pad[i];
                for (uint64_t i = 0; i < chunk; ++i) {
                    if (mode == 0) {
                        rng = splitmix64(rng); M1[0] = (uint32_t)rng; M1[1] = (uint32_t)(rng >> 32);
                        rng = splitmix64(rng); M1[2] = (uint32_t)rng; M1[3] = (uint32_t)(rng >> 32);
                    } else if (mode == 1) {
                        // Rejection-sample W[0..2] until a_3.b31 == a_2.b31 AND e_3.b31 == e_2.b31 (prob 1/4 => fast!)
                        while (true) {
                            rng = splitmix64(rng); M1[0] = (uint32_t)rng; M1[1] = (uint32_t)(rng >> 32);
                            rng = splitmix64(rng); M1[2] = (uint32_t)rng; M1[3] = (uint32_t)(rng >> 32);
                            uint32_t st[8]; sha256_s4(M1, st);
                            // b_4 = st[1], c_4 = st[2], f_4 = st[5], g_4 = st[6]
                            if ((((st[1] ^ st[2]) >> 31) == 0) && (((st[5] ^ st[6]) >> 31) == 0)) break;
                        }
                    } else {
                        // Exact O(1) algebraic solve: pick random a_1, a_2, set a_3 = a_2 (so b_4 == c_4 on ALL 32 bits -> Maj_4 = b_4 = c_4 independent of a_4, AND at t=5 Maj_5(a_5, a_4, b_4) has fixed b_4!),
                        // and keep only e_3.b31 == e_2.b31 AND e_3 == e_2 on {b25, b20, b06} (kills ΔCh_4 AND reduces ΔCh_5!)
                        while (true) {
                            rng = splitmix64(rng);
                            uint32_t a1 = (uint32_t)rng, a2 = (uint32_t)(rng >> 32);
                            uint32_t st3[8];
                            solve_W012_for_a123(a1, a2, a2, M1, st3);
                            // st3[4]=e_3=f_4, st3[5]=e_2=g_4; check b31, b25, b20, b06!
                            uint32_t dfg = st3[4] ^ st3[5];
                            if ((dfg & 0x82100040u) == 0) {
                                rng = splitmix64(rng); M1[3] = (uint32_t)rng;
                                break;
                            }
                        }
                    }
                    M2[0] = M1[0]; M2[1] = M1[1]; M2[2] = M1[2]; M2[3] = M1[3] ^ 0x80000000u;
                    uint32_t o1[4], o2[4];
                    sha256_fold128(M1, nr, o1); sha256_fold128(M2, nr, o2);
                    for (int w = 0; w < 4; ++w) {
                        uint32_t dx = o1[w] ^ o2[w];
                        for (int b = 0; b < 32; ++b) lb[w*32+b] += ((dx >> b) & 1) ? -1 : 1;
                    }
                }
                #pragma omp critical
                for (int k = 0; k < 128; ++k) bias[k] += lb[k];
            }
            double bz = 0, bc = 0; int bk = 0;
            for (int k = 0; k < 128; ++k) {
                double c = (double)bias[k]/N, z = std::fabs(c)*std::sqrt((double)N);
                if (z > bz) { bz = z; bc = c; bk = k; }
            }
            printf("  r=%2d/64: peak O[%d].b%02d corr=%+.6f (%7.1f sigma)\n", nr, bk/32, bk%32, bc, bz);
            fflush(stdout);
            if (bz >= 6.0 && mode == 2) {
                // Multi-key confirmation across ALL 8 independent unknown 256-bit keys at the exact peak bit!
                int hits8 = 0;
                double sum_z = 0;
                for (int ki = 0; ki < 8; ++ki) {
                    const uint64_t Nk = 1ULL << 23;
                    long long tot = 0;
                    #pragma omp parallel reduction(+:tot)
                    {
                        int tid = omp_get_thread_num(), nt = omp_get_num_threads();
                        uint64_t rng = (0x67b88001ULL + ki*997 + nr*37) ^ ((uint64_t)(tid+1)*0xd1b54a32d192ed03ULL);
                        rng = splitmix64(rng);
                        uint64_t chunk = Nk / nt;
                        uint32_t M1[16], M2[16];
                        for (int i = 0; i < 8; ++i) M1[4+i] = M2[4+i] = keys[ki][i];
                        for (int i = 0; i < 4; ++i) M1[12+i] = M2[12+i] = pad[i];
                        for (uint64_t i = 0; i < chunk; ++i) {
                            while (true) {
                                rng = splitmix64(rng);
                                uint32_t a1 = (uint32_t)rng, a2 = (uint32_t)(rng >> 32);
                                uint32_t st3[8]; solve_W012_for_a123(a1, a2, a2, M1, st3);
                                if (((st3[4] ^ st3[5]) & 0x82100040u) == 0) {
                                    rng = splitmix64(rng); M1[3] = (uint32_t)rng; break;
                                }
                            }
                            M2[0]=M1[0]; M2[1]=M1[1]; M2[2]=M1[2]; M2[3]=M1[3]^0x80000000u;
                            uint32_t o1[4], o2[4];
                            sha256_fold128(M1, nr, o1); sha256_fold128(M2, nr, o2);
                            uint32_t bit = ((o1[bk/32] ^ o2[bk/32]) >> (bk%32)) & 1;
                            tot += bit ? -1 : 1;
                        }
                    }
                    double ck = (double)tot / Nk, zk = std::fabs(ck) * std::sqrt((double)Nk);
                    if (zk >= 5.0) hits8++;
                    sum_z += zk;
                    printf("      Key #%d (unknown 256-bit sk): O[%d].b%02d corr=%+.6f (%.1f sigma)\n", ki, bk/32, bk%32, ck, zk);
                }
                printf("    >>> 8-KEY SUMMARY r=%d: %d/8 keys >= 5 sigma, mean z = %.1f sigma! <<<\n", nr, hits8, sum_z/8.0);
                fflush(stdout);
            }
        }
    }
}

int main() {
    init_constants();
    test_prekey_fold128();
    return 0;
}
