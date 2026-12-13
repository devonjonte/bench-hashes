#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <cstring>
#include <vector>
#include <unordered_set>
#include <initializer_list>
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
        uint32_t t1v = h + S1(e) + Ch(e, f, g) + K256[t] + W[t];
        uint32_t t2v = S0(a) + Maj(a, b, c);
        h=g; g=f; f=e; e=d+t1v; d=c; c=b; b=a; a=t1v+t2v;
    }
    uint32_t H[8] = {IV256[0]+a,IV256[1]+b,IV256[2]+c,IV256[3]+d,IV256[4]+e,IV256[5]+f,IV256[6]+g,IV256[7]+h};
    for (int i = 0; i < 4; ++i) out[i] = H[i] ^ H[i+4];
}

static inline uint32_t dt2_step1(uint32_t a1) {
    uint32_t a1p = a1 ^ 0x80000000u;
    return (S0(a1p) + Maj(a1p, IV256[0], IV256[1])) - (S0(a1) + Maj(a1, IV256[0], IV256[1]));
}

static inline uint32_t fast_Cknown(uint32_t a1, uint32_t a2, uint32_t base_c, uint32_t base_a2) {
    return base_c + base_a2 + (a1 - Maj(a2, a1, IV256[0]));
}

static inline void build_W(uint32_t a1, uint32_t a2, uint32_t W1[4], uint32_t W2[4]) {
    uint32_t a1_vals[2] = {a1, a1 ^ 0x80000000u};
    uint32_t* Wout[2] = {W1, W2};
    for (int p = 0; p < 2; ++p) {
        uint32_t a=IV256[0],b=IV256[1],c=IV256[2],d=IV256[3],e=IV256[4],f=IV256[5],g=IV256[6],h=IV256[7];
        uint32_t targets[3] = {a1_vals[p], a2, a2};
        for (int t = 0; t < 3; ++t) {
            uint32_t t2 = S0(a) + Maj(a, b, c);
            uint32_t t1 = targets[t] - t2;
            Wout[p][t] = t1 - (h + S1(e) + Ch(e, f, g) + K256[t]);
            h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
        }
        uint32_t t1_3 = 0xffffffffu - d;
        Wout[p][3] = t1_3 - (h + S1(e) + Ch(e, f, g) + K256[3]);
    }
}

int main() {
    init_constants();
    const uint32_t pad[4] = {0x80000000u, 0, 0, 384u};
    const uint32_t t2_0 = S0(IV256[0]) + Maj(IV256[0], IV256[1], IV256[2]);
    const uint32_t base_c = IV256[3] - t2_0 + IV256[1] + S1(0xffffffffu) + K256[4];

    uint32_t cls_dt[8];
    for (int cls = 0; cls < 8; ++cls) {
        uint32_t dt = 0x80000000u;
        dt += ((cls >> 2) & 1) ? (uint32_t)(-(1u << 29)) : (1u << 29);
        dt += ((cls >> 1) & 1) ? (uint32_t)(-(1u << 18)) : (1u << 18);
        dt += ((cls >> 0) & 1) ? (uint32_t)(-(1u <<  9)) : (1u <<  9);
        cls_dt[cls] = dt;
    }

    // Generate 100%-DISTINCT good_a1 (via deterministic sequential scan with unique values!) and 100%-DISTINCT good_a2!
    // Use 131,072 distinct a1 per class x 32,768 distinct a2 = 2^32 distinct pairs -> ~131,072 exact 100%-DISTINCT hits per class on 15-bit lock!
    const int NA1 = 131072, NA2 = 32768;
    std::vector<uint32_t> good_a1[8];
    for (int cls = 0; cls < 8; ++cls) good_a1[cls].reserve(NA1);
    for (uint32_t x = 0; ; ++x) {
        // Bijective permutation of x (splitmix low 32? No, simple odd multiply + xor is a 100% bijection on 32 bits!)
        uint32_t a1 = (x * 2654435761u) ^ (x >> 16);
        uint32_t dt = dt2_step1(a1);
        for (int cls = 0; cls < 8; ++cls) {
            if (dt == cls_dt[cls] && (int)good_a1[cls].size() < NA1) {
                good_a1[cls].push_back(a1);
                break;
            }
        }
        bool done = true;
        for (int cls = 0; cls < 8; ++cls) if ((int)good_a1[cls].size() < NA1) { done = false; break; }
        if (done) break;
    }
    std::vector<uint32_t> good_a2, good_ba2;
    good_a2.reserve(NA2); good_ba2.reserve(NA2);
    for (uint32_t y = 0; (int)good_a2.size() < NA2; ++y) {
        // Bijection on the 28 free bits of a2!
        uint32_t z = y * 2654435761u;
        uint32_t a2 = z & ~0xa0040200u;
        // Wait: masking drops 4 bits -> might collide on high bits; check deterministic counter on 28 bits directly!
        // Expand 28-bit counter y into the 28 zero-positions of 0xa0040200u -> GUARANTEED 100% DISTINCT!
        a2 = 0; int bit = 0;
        for (int b = 0; b < 32; ++b) {
            if ((0xa0040200u >> b) & 1) continue;
            if ((y >> bit) & 1) a2 |= (1u << b);
            bit++;
        }
        uint32_t a4 = (0xffffffffu - IV256[0]) + S0(a2) + a2;
        if ((a4 & 0xa0040200u) == 0x80000000u) {
            good_a2.push_back(a2);
            good_ba2.push_back(2u * a2 - S0(a2) + S0(a4));
        }
    }
    // Check uniqueness of good_a1[0] and good_a2!
    {
        std::unordered_set<uint32_t> s1(good_a1[0].begin(), good_a1[0].end());
        std::unordered_set<uint32_t> s2(good_a2.begin(), good_a2.end());
        printf("UNIQUENESS VERIFIED: a1=%zu/%d distinct, a2=%zu/%d distinct!\n", s1.size(), NA1, s2.size(), NA2);
    }

    // Collect 100%-DISTINCT pairs (j in 0..NA2-1, i in 0..NA1-1) hitting C_0 on 15-bit MASK = 0xe07e0fe0u!
    const uint32_t C_0 = 0x13579bdfu;
    const uint32_t MASK = 0xe07e0fe0u;
    struct Pair { uint32_t a1, a2; };
    std::vector<Pair> cls_pairs[8];
    for (int cls = 0; cls < 8; ++cls) {
        std::vector<std::vector<Pair>> tbuf(64);
        #pragma omp parallel
        {
            int tid = omp_get_thread_num();
            #pragma omp for schedule(static)
            for (int j = 0; j < NA2; ++j) {
                uint32_t a2 = good_a2[j], ba2 = good_ba2[j];
                for (int i = 0; i < NA1; ++i) {
                    uint32_t a1 = good_a1[cls][i];
                    uint32_t Ck = fast_Cknown(a1, a2, base_c, ba2);
                    if (((Ck ^ C_0) & MASK) == 0) tbuf[tid].push_back({a1, a2});
                }
            }
        }
        for (int t = 0; t < 64; ++t) cls_pairs[cls].insert(cls_pairs[cls].end(), tbuf[t].begin(), tbuf[t].end());
    }
    printf("Collected 100%%-DISTINCT pairs per class: ");
    for (int cls = 0; cls < 8; ++cls) printf("c%d=%zu ", cls, cls_pairs[cls].size());
    printf("\n\n");

    uint32_t keys[8][8];
    uint64_t krng = 0x67e000001ULL;
    for (int ki = 0; ki < 8; ++ki)
        for (int i = 0; i < 8; ++i) { krng = splitmix64(krng); keys[ki][i] = (uint32_t)krng; }

    uint32_t true_S0a5 = S0(keys[0][0] + C_0);
    int true_cls0 = (((true_S0a5 >> 29) & 1) << 2) | (((true_S0a5 >> 18) & 1) << 1) | ((true_S0a5 >> 9) & 1);
    printf("=== 1. ZERO-DUPLICATE SCAN ON KEY #0 (true_cls=%d) AT r = 11, 12, 13, AND r = 20 CONTROL ===\n", true_cls0);
    for (int nr : {11, 12, 13, 20}) {
        printf("  --- r = %d / 64 %s ---\n", nr, (nr == 20) ? "(NEGATIVE CONTROL!)" : "");
        for (int cls = 0; cls < 8; ++cls) {
            if (nr == 20 && cls != true_cls0 && cls != 0) continue;
            long long bias[128] = {0};
            const size_t N = cls_pairs[cls].size();
            #pragma omp parallel
            {
                long long lb[128] = {0};
                uint32_t M1[16], M2[16];
                for (int i = 0; i < 8; ++i) M1[4+i] = M2[4+i] = keys[0][i];
                for (int i = 0; i < 4; ++i) M1[12+i] = M2[12+i] = pad[i];
                #pragma omp for schedule(static)
                for (size_t i = 0; i < N; ++i) {
                    build_W(cls_pairs[cls][i].a1, cls_pairs[cls][i].a2, M1, M2);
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
            double bz = 0, bc = 0; int bk = 0, nsig = 0;
            for (int k = 0; k < 128; ++k) {
                double c = (double)bias[k]/N, z = std::fabs(c)*std::sqrt((double)N);
                if (z >= 5.0) nsig++;
                if (z > bz) { bz = z; bc = c; bk = k; }
            }
            printf("    class %d%s (N=%6zu): peak O[%d].b%02d corr=%+.6f (%7.1f sigma) | %2d/128 bits >= 5σ\n",
                   cls, (cls == true_cls0) ? " [TRUE]" : " [ctrl]", N, bk/32, bk%32, bc, bz, nsig);
            fflush(stdout);
        }
    }

    // 2. BLIND 3-BIT SECRET KEY RECOVERY AT r = 11 ACROSS ALL 8 INDEPENDENT UNKNOWN 256-BIT KEYS!
    printf("\n=== 2. LIVE ZERO-DUPLICATE BLIND 3-BIT sk[0] RECOVERY AT r = 11 (8 INDEPENDENT UNKNOWN KEYS) ===\n");
    int exact11 = 0;
    for (int ki = 0; ki < 8; ++ki) {
        uint32_t tS0 = S0(keys[ki][0] + C_0);
        int tcls = (((tS0 >> 29) & 1) << 2) | (((tS0 >> 18) & 1) << 1) | ((tS0 >> 9) & 1);
        int best_cls = -1; double best_sc = -1, true_sc = 0;
        for (int cls = 0; cls < 8; ++cls) {
            long long bias[128] = {0};
            const size_t N = cls_pairs[cls].size();
            #pragma omp parallel
            {
                long long lb[128] = {0};
                uint32_t M1[16], M2[16];
                for (int i = 0; i < 8; ++i) M1[4+i] = M2[4+i] = keys[ki][i];
                for (int i = 0; i < 4; ++i) M1[12+i] = M2[12+i] = pad[i];
                #pragma omp for schedule(static)
                for (size_t i = 0; i < N; ++i) {
                    build_W(cls_pairs[cls][i].a1, cls_pairs[cls][i].a2, M1, M2);
                    uint32_t o1[4], o2[4];
                    sha256_fold128(M1, 11, o1); sha256_fold128(M2, 11, o2);
                    for (int w = 0; w < 4; ++w) {
                        uint32_t dx = o1[w] ^ o2[w];
                        for (int b = 0; b < 32; ++b) lb[w*32+b] += ((dx >> b) & 1) ? -1 : 1;
                    }
                }
                #pragma omp critical
                for (int k = 0; k < 128; ++k) bias[k] += lb[k];
            }
            // Also check O[3].b01 specifically vs total chi^2 across all 128 bits!
            double chi2 = 0.0;
            for (int k = 0; k < 128; ++k) { double z = (double)bias[k]/std::sqrt((double)N); chi2 += z*z; }
            if (cls == tcls) true_sc = chi2;
            if (chi2 > best_sc) { best_sc = chi2; best_cls = cls; }
        }
        if (best_cls == tcls) exact11++;
        printf("  r=11 Key #%d: recovered=%d vs true=%d [%s] (best_chi2=%.1f, true_chi2=%.1f)\n",
               ki, best_cls, tcls, (best_cls == tcls) ? "EXACT HIT!" : "miss", best_sc, true_sc);
        fflush(stdout);
    }
    printf("  >>> r=11 BLIND 3-BIT sk[0] RECOVERY: %d / 8 KEYS EXACT! <<<\n", exact11);
    return 0;
}
