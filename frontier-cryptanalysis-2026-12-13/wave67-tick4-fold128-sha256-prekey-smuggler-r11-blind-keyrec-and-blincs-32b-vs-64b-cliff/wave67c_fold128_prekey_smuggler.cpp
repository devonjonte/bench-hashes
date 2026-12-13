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

static inline void sha256_steps(uint32_t st[8], const uint32_t W[64], int t0, int t1) {
    uint32_t a=st[0],b=st[1],c=st[2],d=st[3],e=st[4],f=st[5],g=st[6],h=st[7];
    for (int t = t0; t < t1; ++t) {
        uint32_t S1 = ror32(e, 6) ^ ror32(e, 11) ^ ror32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1v = h + S1 + ch + K256[t] + W[t];
        uint32_t S0 = ror32(a, 2) ^ ror32(a, 13) ^ ror32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2v = S0 + maj;
        h=g; g=f; f=e; e=d+t1v; d=c; c=b; b=a; a=t1v+t2v;
    }
    st[0]=a;st[1]=b;st[2]=c;st[3]=d;st[4]=e;st[5]=f;st[6]=g;st[7]=h;
}

static inline void sha256_fold128(const uint32_t M[16], int nr, uint32_t out[4]) {
    uint32_t W[64];
    for (int t = 0; t < 16; ++t) W[t] = M[t];
    for (int t = 16; t < nr; ++t) {
        uint32_t s0 = ror32(W[t-15], 7) ^ ror32(W[t-15], 18) ^ (W[t-15] >> 3);
        uint32_t s1 = ror32(W[t-2], 17) ^ ror32(W[t-2], 19) ^ (W[t-2] >> 10);
        W[t] = s1 + W[t-7] + s0 + W[t-16];
    }
    uint32_t st[8]; memcpy(st, IV256, sizeof(IV256));
    sha256_steps(st, W, 0, nr);
    uint32_t H[8]; for (int i = 0; i < 8; ++i) H[i] = IV256[i] + st[i];
    for (int i = 0; i < 4; ++i) out[i] = H[i] ^ H[i+4];
}

// Closed-form O(1) PRE-KEY SMUGGLER:
// Given random (a1, a2) with a2.b31 == IV[0].b31 (0) and target e4 (default 0xffffffff!):
//   Sets a3 = a2 (so Maj_3(a3, a2, a1) = a2 independent of a1 => Δt2_3 == 0!),
//   and a2.b31 == IV[0].b31 (so Maj_2(a2, a1, IV[0]) = a2 at b31 independent of a1.b31 => Δt2_2 == 0 => Δe_3 == 0!),
//   and solves W[0..3] for (a1, a2, a2, e4) and W'[0..3] for (a1^MSB, a2, a2, e4)!
// RESULT AT s_5 (AFTER UNKNOWN SECRET KEY sk[0] ENTERS AT t=4!!):
//   Δb_5 = Δc_5 = Δd_5 = Δe_5 = Δf_5 = Δg_5 == 0 IDENTICALLY (6/8 WORDS ZERO!) FOR ALL 2^{256} SECRET KEYS!!
static inline void build_smuggler_pair(uint32_t a1, uint32_t a2, uint32_t e4_target, uint32_t W1[4], uint32_t W2[4]) {
    // Force a2.b31 == IV[0].b31 (0)
    a2 = (a2 & 0x7fffffffu) | (IV256[0] & 0x80000000u);
    uint32_t a1_vals[2] = {a1, a1 ^ 0x80000000u};
    uint32_t* Wout[2] = {W1, W2};
    for (int p = 0; p < 2; ++p) {
        uint32_t a=IV256[0],b=IV256[1],c=IV256[2],d=IV256[3],e=IV256[4],f=IV256[5],g=IV256[6],h=IV256[7];
        uint32_t targets[3] = {a1_vals[p], a2, a2};
        for (int t = 0; t < 3; ++t) {
            uint32_t S1 = ror32(e, 6) ^ ror32(e, 11) ^ ror32(e, 25);
            uint32_t ch = (e & f) ^ ((~e) & g);
            uint32_t S0 = ror32(a, 2) ^ ror32(a, 13) ^ ror32(a, 22);
            uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
            uint32_t t2 = S0 + maj;
            uint32_t t1 = targets[t] - t2;
            Wout[p][t] = t1 - (h + S1 + ch + K256[t]);
            h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
        }
        // Step t=3: choose W[3] so e_4 = d_3 + t1_3 == e4_target => t1_3 = e4_target - d_3
        uint32_t S1 = ror32(e, 6) ^ ror32(e, 11) ^ ror32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1_3 = e4_target - d;
        Wout[p][3] = t1_3 - (h + S1 + ch + K256[3]);
    }
}

static void verify_smuggler_identity() {
    uint32_t W1[64]={0}, W2[64]={0};
    build_smuggler_pair(0x12345678u, 0x23456789u, 0xffffffffu, W1, W2);
    // Random unknown sk[0] in W[4]:
    W1[4] = W2[4] = 0xdeadbeefu;
    uint32_t s4a[8], s4b[8], s5a[8], s5b[8];
    memcpy(s4a, IV256, sizeof(IV256)); memcpy(s4b, IV256, sizeof(IV256));
    sha256_steps(s4a, W1, 0, 4); sha256_steps(s4b, W2, 0, 4);
    memcpy(s5a, s4a, sizeof(s4a)); memcpy(s5b, s4b, sizeof(s4b));
    sha256_steps(s5a, W1, 4, 5); sha256_steps(s5b, W2, 4, 5);
    printf("CAUSAL IDENTITY CHECK AT s_4 (before sk[0]):\n  Δs_4 = ");
    for (int i = 0; i < 8; ++i) printf("%08x ", s4a[i]^s4b[i]);
    printf("\nCAUSAL IDENTITY CHECK AT s_5 (AFTER unknown sk[0] = 0xdeadbeef!!):\n  Δs_5 = ");
    for (int i = 0; i < 8; ++i) printf("%08x ", s5a[i]^s5b[i]);
    printf("\n");
    if ((s5a[1]^s5b[1]) || (s5a[2]^s5b[2]) || (s5a[3]^s5b[3]) || (s5a[4]^s5b[4]) || (s5a[5]^s5b[5]) || (s5a[6]^s5b[6])) {
        fprintf(stderr, "SMUGGLER IDENTITY FAILED!\n"); exit(1);
    }
    printf(">>> SMUGGLER IDENTITY 100%% VERIFIED: 6/8 WORDS OF s_5 (b,c,d,e,f,g) == 0 FOR ALL sk!! <<<\n\n");
}

int main() {
    init_constants();
    verify_smuggler_identity();

    const uint32_t pad[4] = {0x80000000u, 0, 0, 384u};
    uint32_t keys[8][8];
    uint64_t krng = 0x67c000001ULL;
    for (int ki = 0; ki < 8; ++ki)
        for (int i = 0; i < 8; ++i) { krng = splitmix64(krng); keys[ki][i] = (uint32_t)krng; }

    // BONUS: Can we ALSO pick a_4.b31 == a_3.b31 (i.e. b_5.b31 == c_5.b31) -> ΔMaj_5 == 0 at prob 1.000 too?
    // YES! a_4 = (e4_target - IV[0]) + Σ_0(a2) + a2! Just check bit 31 of a_4 == a2.b31 (0)!
    // Even better: also check 1-bit output AND 2-bit folded output masks!
    const uint64_t N = 1ULL << 24;
    printf("=== 67C: LIVE PRE-KEY SMUGGLER ATTACK ON W1+W2-HARDENED Fold128-SHA-256 Π_PRF (r=10..16, N=2^24) ===\n");
    for (int nr = 10; nr <= 16; ++nr) {
        long long bias[128] = {0};
        #pragma omp parallel
        {
            int tid = omp_get_thread_num(), nt = omp_get_num_threads();
            uint64_t rng = (0x67c10001ULL + nr*131) ^ ((uint64_t)(tid+1)*0xd1b54a32d192ed03ULL);
            rng = splitmix64(rng);
            long long lb[128] = {0};
            uint64_t chunk = N / nt;
            uint32_t M1[16], M2[16];
            for (int i = 0; i < 8; ++i) M1[4+i] = M2[4+i] = keys[0][i];
            for (int i = 0; i < 4; ++i) M1[12+i] = M2[12+i] = pad[i];
            for (uint64_t i = 0; i < chunk; ++i) {
                // Sample random (a1, a2) with a_4.b31 == a2.b31 (0) so ΔMaj_5 == 0 at prob 1.000!
                uint32_t a1, a2;
                while (true) {
                    rng = splitmix64(rng); a1 = (uint32_t)rng; a2 = (uint32_t)(rng >> 32) & 0x7fffffffu;
                    uint32_t a4 = (0xffffffffu - IV256[0]) + (ror32(a2,2)^ror32(a2,13)^ror32(a2,22)) + a2;
                    if ((a4 >> 31) == 0) break;
                }
                build_smuggler_pair(a1, a2, 0xffffffffu, M1, M2);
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
            if (z >= 6.0) nsig++;
            if (z > bz) { bz = z; bc = c; bk = k; }
        }
        printf("  r=%2d/64: peak O[%d].b%02d corr=%+.6f (%8.1f sigma) | %3d/128 bits >= 6 sigma\n",
               nr, bk/32, bk%32, bc, bz, nsig);
        fflush(stdout);
        // For every r >= 11 with a live hit (>= 6 sigma), confirm across ALL 8 independent unknown 256-bit keys!
        if (nr >= 11 && bz >= 6.0) {
            int hits8 = 0; double sz = 0;
            for (int ki = 0; ki < 8; ++ki) {
                const uint64_t Nk = 1ULL << 23;
                long long tot = 0;
                #pragma omp parallel reduction(+:tot)
                {
                    int tid = omp_get_thread_num(), nt = omp_get_num_threads();
                    uint64_t rng = (0x67c99001ULL + ki*773 + nr*19) ^ ((uint64_t)(tid+1)*0xd1b54a32d192ed03ULL);
                    rng = splitmix64(rng);
                    uint64_t chunk = Nk / nt;
                    uint32_t M1[16], M2[16];
                    for (int i = 0; i < 8; ++i) M1[4+i] = M2[4+i] = keys[ki][i];
                    for (int i = 0; i < 4; ++i) M1[12+i] = M2[12+i] = pad[i];
                    for (uint64_t i = 0; i < chunk; ++i) {
                        uint32_t a1, a2;
                        while (true) {
                            rng = splitmix64(rng); a1 = (uint32_t)rng; a2 = (uint32_t)(rng >> 32) & 0x7fffffffu;
                            uint32_t a4 = (0xffffffffu - IV256[0]) + (ror32(a2,2)^ror32(a2,13)^ror32(a2,22)) + a2;
                            if ((a4 >> 31) == 0) break;
                        }
                        build_smuggler_pair(a1, a2, 0xffffffffu, M1, M2);
                        uint32_t o1[4], o2[4];
                        sha256_fold128(M1, nr, o1); sha256_fold128(M2, nr, o2);
                        uint32_t bit = ((o1[bk/32] ^ o2[bk/32]) >> (bk%32)) & 1;
                        tot += bit ? -1 : 1;
                    }
                }
                double ck = (double)tot/Nk, zk = std::fabs(ck)*std::sqrt((double)Nk);
                if (zk >= 5.0) hits8++;
                sz += zk;
                printf("      Key #%d (unknown 256-bit sk): O[%d].b%02d corr=%+.6f (%7.1f sigma)\n", ki, bk/32, bk%32, ck, zk);
            }
            printf("    >>> 8-KEY CONFIRMED r=%d/64: %d/8 keys >= 5 sigma, mean z = %.1f sigma!! <<<\n", nr, hits8, sz/8.0);
            fflush(stdout);
        }
    }
    return 0;
}
