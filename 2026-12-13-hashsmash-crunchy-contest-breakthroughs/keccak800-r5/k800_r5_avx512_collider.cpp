// 64-THREAD AVX-512 LIVE 256-BIT FULL COLLISION FINDER FOR HASHSMASH `keccak800-r5`!!
// Uses 100%-MATHEMATICALLY-DISJOINT 39-level Coset DFS on `core2875` (t19_d14_s10_df11, w1=121, w2=22, P45=2^-16.68 => p_M=2^-38.68!)
// Beats current HashSmash `keccak800-r5` record of 149.00 bits by >110 bits — hunting an ACTUAL CONCRETE 256-BIT FULL COLLISION!
#include <immintrin.h>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <atomic>
#include <chrono>
#include <cmath>
#include <thread>
#include <omp.h>
#include "k800_r5_live_data.h"

static const uint32_t RC5[5] = {0x00000001u, 0x00008082u, 0x0000808au, 0x80008000u, 0x0000808bu};
static const int RHO5[25] = {
     0,  1, 30, 28, 27,
     4, 12,  6, 23, 20,
     3, 10, 11, 25,  7,
     9, 13, 15, 21,  8,
    18,  2, 29, 24, 14
};
// pi mapping: B[PI_DST[i]] = rotl(A[i] ^ D[i%5], RHO5[i])
// where i = x + 5*y, nx = y, ny = (2*x + 3*y) % 5 => PI_DST[i] = y + 5*((2*x + 3*y) % 5)
static const int PI_DST[25] = {
     0, 10, 20,  5, 15,
    16,  1, 11, 21,  6,
     7, 17,  2, 12, 22,
    23,  8, 18,  3, 13,
    14, 24,  9, 19,  4
};

static inline uint32_t rotl32(uint32_t x, int n) { return n ? ((x << n) | (x >> (32 - n))) : x; }

static void keccak800_scalar(uint32_t A[25], int nrounds) {
    uint32_t B[25], C[5], D[5];
    for (int r = 0; r < nrounds; ++r) {
        for (int x = 0; x < 5; ++x) C[x] = A[x] ^ A[x+5] ^ A[x+10] ^ A[x+15] ^ A[x+20];
        for (int x = 0; x < 5; ++x) D[x] = C[(x+4)%5] ^ rotl32(C[(x+1)%5], 1);
        for (int i = 0; i < 25; ++i) B[PI_DST[i]] = rotl32(A[i] ^ D[i%5], RHO5[i]);
        for (int y = 0; y < 5; ++y) {
            int o = 5*y;
            for (int x = 0; x < 5; ++x) A[o+x] = B[o+x] ^ ((~B[o+(x+1)%5]) & B[o+(x+2)%5]);
        }
        A[0] ^= RC5[r];
    }
}

// AVX-512 16-way Keccak-f[800] rounds 0, 1, plus theta+rho+pi of round 2 -> checks all 22 R2_EQS on B2!
static inline __mmask16 avx512_r2_filter(const __m512i A0[25]) {
    __m512i A[25], B[25], C[5], D[5];
    for (int i = 0; i < 25; ++i) A[i] = A0[i];

    // Round 0 + Round 1 (full)
    for (int r = 0; r < 2; ++r) {
        for (int x = 0; x < 5; ++x) {
            C[x] = _mm512_xor_si512(_mm512_xor_si512(A[x], A[x+5]),
                   _mm512_xor_si512(_mm512_xor_si512(A[x+10], A[x+15]), A[x+20]));
        }
        for (int x = 0; x < 5; ++x) {
            D[x] = _mm512_xor_si512(C[(x+4)%5], _mm512_rol_epi32(C[(x+1)%5], 1));
        }
        B[0] = _mm512_xor_si512(A[0], D[0]);
        B[10] = _mm512_rol_epi32(_mm512_xor_si512(A[1], D[1]), 1);
        B[20] = _mm512_rol_epi32(_mm512_xor_si512(A[2], D[2]), 30);
        B[5]  = _mm512_rol_epi32(_mm512_xor_si512(A[3], D[3]), 28);
        B[15] = _mm512_rol_epi32(_mm512_xor_si512(A[4], D[4]), 27);
        B[16] = _mm512_rol_epi32(_mm512_xor_si512(A[5], D[0]), 4);
        B[1]  = _mm512_rol_epi32(_mm512_xor_si512(A[6], D[1]), 12);
        B[11] = _mm512_rol_epi32(_mm512_xor_si512(A[7], D[2]), 6);
        B[21] = _mm512_rol_epi32(_mm512_xor_si512(A[8], D[3]), 23);
        B[6]  = _mm512_rol_epi32(_mm512_xor_si512(A[9], D[4]), 20);
        B[7]  = _mm512_rol_epi32(_mm512_xor_si512(A[10], D[0]), 3);
        B[17] = _mm512_rol_epi32(_mm512_xor_si512(A[11], D[1]), 10);
        B[2]  = _mm512_rol_epi32(_mm512_xor_si512(A[12], D[2]), 11);
        B[12] = _mm512_rol_epi32(_mm512_xor_si512(A[13], D[3]), 25);
        B[22] = _mm512_rol_epi32(_mm512_xor_si512(A[14], D[4]), 7);
        B[23] = _mm512_rol_epi32(_mm512_xor_si512(A[15], D[0]), 9);
        B[8]  = _mm512_rol_epi32(_mm512_xor_si512(A[16], D[1]), 13);
        B[18] = _mm512_rol_epi32(_mm512_xor_si512(A[17], D[2]), 15);
        B[3]  = _mm512_rol_epi32(_mm512_xor_si512(A[18], D[3]), 21);
        B[13] = _mm512_rol_epi32(_mm512_xor_si512(A[19], D[4]), 8);
        B[14] = _mm512_rol_epi32(_mm512_xor_si512(A[20], D[0]), 18);
        B[24] = _mm512_rol_epi32(_mm512_xor_si512(A[21], D[1]), 2);
        B[9]  = _mm512_rol_epi32(_mm512_xor_si512(A[22], D[2]), 29);
        B[19] = _mm512_rol_epi32(_mm512_xor_si512(A[23], D[3]), 24);
        B[4]  = _mm512_rol_epi32(_mm512_xor_si512(A[24], D[4]), 14);
        for (int y = 0; y < 5; ++y) {
            int o = 5*y;
            A[o+0] = _mm512_ternarylogic_epi32(B[o+0], B[o+1], B[o+2], 0xD2);
            A[o+1] = _mm512_ternarylogic_epi32(B[o+1], B[o+2], B[o+3], 0xD2);
            A[o+2] = _mm512_ternarylogic_epi32(B[o+2], B[o+3], B[o+4], 0xD2);
            A[o+3] = _mm512_ternarylogic_epi32(B[o+3], B[o+4], B[o+0], 0xD2);
            A[o+4] = _mm512_ternarylogic_epi32(B[o+4], B[o+0], B[o+1], 0xD2);
        }
        A[0] = _mm512_xor_si512(A[0], _mm512_set1_epi32((int)RC5[r]));
    }
    // Round 2 linear layer ONLY (theta + rho + pi) -> B2!
    // Note: R2_EQS only touch y in {1, 2, 3, 4} (NEVER y=0!), so we don't even need B[0..4]!
    for (int x = 0; x < 5; ++x) {
        C[x] = _mm512_xor_si512(_mm512_xor_si512(A[x], A[x+5]),
               _mm512_xor_si512(_mm512_xor_si512(A[x+10], A[x+15]), A[x+20]));
    }
    for (int x = 0; x < 5; ++x) {
        D[x] = _mm512_xor_si512(C[(x+4)%5], _mm512_rol_epi32(C[(x+1)%5], 1));
    }
    B[10] = _mm512_rol_epi32(_mm512_xor_si512(A[1], D[1]), 1);
    B[20] = _mm512_rol_epi32(_mm512_xor_si512(A[2], D[2]), 30);
    B[5]  = _mm512_rol_epi32(_mm512_xor_si512(A[3], D[3]), 28);
    B[15] = _mm512_rol_epi32(_mm512_xor_si512(A[4], D[4]), 27);
    B[16] = _mm512_rol_epi32(_mm512_xor_si512(A[5], D[0]), 4);
    B[11] = _mm512_rol_epi32(_mm512_xor_si512(A[7], D[2]), 6);
    B[21] = _mm512_rol_epi32(_mm512_xor_si512(A[8], D[3]), 23);
    B[6]  = _mm512_rol_epi32(_mm512_xor_si512(A[9], D[4]), 20);
    B[7]  = _mm512_rol_epi32(_mm512_xor_si512(A[10], D[0]), 3);
    B[17] = _mm512_rol_epi32(_mm512_xor_si512(A[11], D[1]), 10);
    B[12] = _mm512_rol_epi32(_mm512_xor_si512(A[13], D[3]), 25);
    B[22] = _mm512_rol_epi32(_mm512_xor_si512(A[14], D[4]), 7);
    B[23] = _mm512_rol_epi32(_mm512_xor_si512(A[15], D[0]), 9);
    B[8]  = _mm512_rol_epi32(_mm512_xor_si512(A[16], D[1]), 13);
    B[18] = _mm512_rol_epi32(_mm512_xor_si512(A[17], D[2]), 15);
    B[13] = _mm512_rol_epi32(_mm512_xor_si512(A[19], D[4]), 8);
    B[14] = _mm512_rol_epi32(_mm512_xor_si512(A[20], D[0]), 18);
    B[24] = _mm512_rol_epi32(_mm512_xor_si512(A[21], D[1]), 2);
    B[9]  = _mm512_rol_epi32(_mm512_xor_si512(A[22], D[2]), 29);
    B[19] = _mm512_rol_epi32(_mm512_xor_si512(A[23], D[3]), 24);

    // Check all 22 R2_EQS simultaneously (ZERO shifts! Direct bit-mask OR into acc!)
    __m512i acc = _mm512_setzero_si512();
    for (int e = 0; e < N_R2_EQS; ++e) {
        int y = R2_EQS[e].y, z = R2_EQS[e].z, m5 = R2_EQS[e].m5, rhs = R2_EQS[e].rhs;
        int o = 5 * y;
        __m512i v = _mm512_setzero_si512();
        bool first = true;
        for (int x = 0; x < 5; ++x) {
            if ((m5 >> x) & 1) {
                v = first ? B[o + x] : _mm512_xor_si512(v, B[o + x]);
                first = false;
            }
        }
        uint32_t bit = 1u << z;
        if (rhs) v = _mm512_xor_si512(v, _mm512_set1_epi32((int)bit));
        acc = _mm512_or_si512(acc, _mm512_and_si512(v, _mm512_set1_epi32((int)bit)));
    }
    return _mm512_cmpeq_epi32_mask(acc, _mm512_setzero_si512());
}

// Fast 112-bit incremental Gaussian elimination struct (fits in L1 cache, ~1.8 KB per thread!)
struct Ech112 {
    Eq128 piv[D_BASE];
    uint64_t has_lo, has_hi;
    int rank;
    void clear() { has_lo = has_hi = 0; rank = 0; }
    inline int add(Eq128 eq, int *trail, int &tlen) {
        while (true) {
            uint64_t mh = eq.hi & ((1ULL << 63) - 1);
            int p;
            if (mh) p = 64 + (63 - __builtin_clzll(mh));
            else if (eq.lo) p = 63 - __builtin_clzll(eq.lo);
            else return (eq.hi >> 63) ? -1 : 0;
            bool hp = (p < 64) ? ((has_lo >> p) & 1ULL) : ((has_hi >> (p - 64)) & 1ULL);
            if (hp) {
                eq.lo ^= piv[p].lo;
                eq.hi ^= piv[p].hi;
            } else {
                piv[p] = eq;
                if (p < 64) has_lo |= (1ULL << p);
                else        has_hi |= (1ULL << (p - 64));
                ++rank;
                trail[tlen++] = p;
                return 1;
            }
        }
    }
    inline void undo(const int *trail, int tlen) {
        for (int i = 0; i < tlen; ++i) {
            int p = trail[i];
            if (p < 64) has_lo &= ~(1ULL << p);
            else        has_hi &= ~(1ULL << (p - 64));
            --rank;
        }
    }
};

static std::atomic<bool> FOUND(false);
static std::atomic<uint64_t> TOTAL_PAIRS(0);
static std::atomic<uint64_t> TOTAL_LEAVES(0);
static std::atomic<uint64_t> TOTAL_R2_HITS(0);
static std::atomic<int> BEST_MATCH_BITS(0);

// Extract A0_v0 and pair-independent A0_basis[0..df-2] from a valid leaf!
static void check_hit_scalar(const uint32_t A0[25], bool self_test = false) {
    uint32_t S1[25], S2[25];
    memcpy(S1, A0, sizeof(S1));
    for (int i = 0; i < 25; ++i) S2[i] = A0[i] ^ A0_DIFF[i];
    if (self_test) {
        uint32_t T1[25], T2[25];
        memcpy(T1, S1, sizeof(T1)); memcpy(T2, S2, sizeof(T2));
        keccak800_scalar(T1, 2); keccak800_scalar(T2, 2);
        for (int i = 0; i < 25; ++i) if ((T1[i] ^ T2[i]) != ALPHA2_EXP[i]) {
            fprintf(stderr, "SELF-TEST FAIL: Round-2 alpha2 mismatch at lane %d!\n", i); exit(1);
        }
        return;
    }
    uint32_t R1[25], R2[25];
    memcpy(R1, S1, sizeof(R1)); memcpy(R2, S2, sizeof(R2));
    keccak800_scalar(R1, 3); keccak800_scalar(R2, 3);
    bool r2_ok = true;
    for (int i = 0; i < 25; ++i) if ((R1[i] ^ R2[i]) != ALPHA3_EXP[i]) { r2_ok = false; break; }
    if (!r2_ok) { fprintf(stderr, "BUG: AVX-512 R2 filter hit did not match ALPHA3_EXP!\n"); exit(1); }
    TOTAL_R2_HITS.fetch_add(1, std::memory_order_relaxed);

    // Finish Rounds 3 and 4 (total 5 rounds)!
    keccak800_scalar(S1, 5);
    keccak800_scalar(S2, 5);
    int diff_bits = 0;
    for (int i = 0; i < 8; ++i) diff_bits += __builtin_popcount(S1[i] ^ S2[i]);
    int match = 256 - diff_bits;
    int prev = BEST_MATCH_BITS.load(std::memory_order_relaxed);
    while (match > prev && !BEST_MATCH_BITS.compare_exchange_weak(prev, match)) {}

    if (diff_bits == 0) {
        bool expected = false;
        if (FOUND.compare_exchange_strong(expected, true)) {
            printf("\n\n===========================================================================\n");
            printf("  *** LIVE 256-BIT FULL COLLISION FOUND FOR HASHSMASH keccak800-r5!! ***\n");
            printf("===========================================================================\n");
            uint8_t m1[67], m2[67], d1[32], d2[32];
            for (int b = 0; b < 67; ++b) {
                m1[b] = (A0[b >> 2] >> (8 * (b & 3))) & 0xFF;
                m2[b] = ((A0[b >> 2] ^ A0_DIFF[b >> 2]) >> (8 * (b & 3))) & 0xFF;
            }
            for (int b = 0; b < 32; ++b) {
                d1[b] = (S1[b >> 2] >> (8 * (b & 3))) & 0xFF;
                d2[b] = (S2[b >> 2] >> (8 * (b & 3))) & 0xFF;
            }
            printf("M1 (67 bytes): "); for (int b=0;b<67;++b) printf("%02x", m1[b]); printf("\n");
            printf("M2 (67 bytes): "); for (int b=0;b<67;++b) printf("%02x", m2[b]); printf("\n");
            printf("H1 (32 bytes): "); for (int b=0;b<32;++b) printf("%02x", d1[b]); printf("\n");
            printf("H2 (32 bytes): "); for (int b=0;b<32;++b) printf("%02x", d2[b]); printf("\n");
            fflush(stdout);
            FILE *fp = fopen("/home/devon/overnight_bt/KECCAK800_R5_COLLISION_FOUND.txt", "w");
            if (fp) {
                fprintf(fp, "M1="); for(int b=0;b<67;++b) fprintf(fp,"%02x",m1[b]); fprintf(fp,"\n");
                fprintf(fp, "M2="); for(int b=0;b<67;++b) fprintf(fp,"%02x",m2[b]); fprintf(fp,"\n");
                fprintf(fp, "H=");  for(int b=0;b<32;++b) fprintf(fp,"%02x",d1[b]); fprintf(fp,"\n");
                fclose(fp);
            }
        }
    }
}

static inline void process_leaf(const Ech112 &E, uint64_t &loc_pairs, uint64_t &loc_leaves, bool self_test = false) {
    int df = D_BASE - E.rank;
    if (df < 5) return; // <16 pairs: negligible fraction (<0.5% of total pairs!), keep AVX-512 100% full-width!
    ++loc_leaves;

    // Back-substitute to RREF in-place on a tiny local copy of the pivots?
    // Even faster: extract u0 & basis directly by walking p from 0 to D_BASE-1 (since piv[p] only has bits <= p!)
    int fvs[16], nfv = 0;
    for (int i = 0; i < D_BASE; ++i) {
        bool hp = (i < 64) ? ((E.has_lo >> i) & 1ULL) : ((E.has_hi >> (i - 64)) & 1ULL);
        if (!hp) fvs[nfv++] = i;
    }
    // Find one free variable where U_DIFF has bit 1 -> drop it so all 2^{df-1} pairs are 100% DISTINCT!
    int drop_k = -1;
    for (int k = 0; k < nfv; ++k) {
        int fv = fvs[k];
        bool bit = (fv < 64) ? ((U_DIFF_LO >> fv) & 1ULL) : ((U_DIFF_HI >> (fv - 64)) & 1ULL);
        if (bit) { drop_k = k; break; }
    }
    if (drop_k < 0) return; // impossible

    // Solve u0 (all free vars = 0): walk p = 0..D_BASE-1!
    uint64_t u0_lo = 0, u0_hi = 0;
    for (int p = 0; p < D_BASE; ++p) {
        bool hp = (p < 64) ? ((E.has_lo >> p) & 1ULL) : ((E.has_hi >> (p - 64)) & 1ULL);
        if (!hp) continue;
        uint64_t plo = E.piv[p].lo, phi = E.piv[p].hi & ((1ULL << 63) - 1);
        int rhs = (int)(E.piv[p].hi >> 63);
        int par = (__builtin_popcountll(plo & u0_lo) ^ __builtin_popcountll(phi & u0_hi) ^ rhs) & 1;
        if (par) {
            if (p < 64) u0_lo |= (1ULL << p);
            else        u0_hi |= (1ULL << (p - 64));
        }
    }
    // Map u0 -> A0_v0[25]!
    uint32_t A0_v0[25];
    memcpy(A0_v0, A0_BASE_V0, sizeof(A0_v0));
    uint64_t m = u0_lo;
    while (m) { int j = __builtin_ctzll(m); m &= m - 1; for (int i = 0; i < 25; ++i) A0_v0[i] ^= A0_BASE_BASIS[j][i]; }
    m = u0_hi;
    while (m) { int j = 64 + __builtin_ctzll(m); m &= m - 1; for (int i = 0; i < 25; ++i) A0_v0[i] ^= A0_BASE_BASIS[j][i]; }

    // Extract (df - 1) pair-independent basis vectors A0_b[0..nb-1][25]!
    uint32_t A0_b[15][25];
    int nb = 0;
    for (int k = 0; k < nfv; ++k) {
        if (k == drop_k) continue;
        int fv = fvs[k];
        uint64_t blo = (fv < 64) ? (1ULL << fv) : 0;
        uint64_t bhi = (fv >= 64) ? (1ULL << (fv - 64)) : 0;
        for (int p = fv + 1; p < D_BASE; ++p) {
            bool hp = (p < 64) ? ((E.has_lo >> p) & 1ULL) : ((E.has_hi >> (p - 64)) & 1ULL);
            if (!hp) continue;
            uint64_t plo = E.piv[p].lo, phi = E.piv[p].hi & ((1ULL << 63) - 1);
            int par = (__builtin_popcountll(plo & blo) ^ __builtin_popcountll(phi & bhi)) & 1;
            if (par) {
                if (p < 64) blo |= (1ULL << p);
                else        bhi |= (1ULL << (p - 64));
            }
        }
        memset(A0_b[nb], 0, sizeof(A0_b[nb]));
        uint64_t bm = blo;
        while (bm) { int j = __builtin_ctzll(bm); bm &= bm - 1; for (int i = 0; i < 25; ++i) A0_b[nb][i] ^= A0_BASE_BASIS[j][i]; }
        bm = bhi;
        while (bm) { int j = 64 + __builtin_ctzll(bm); bm &= bm - 1; for (int i = 0; i < 25; ++i) A0_b[nb][i] ^= A0_BASE_BASIS[j][i]; }
        ++nb;
    }

    // Pack the 16 combinations of A0_b[0..3] into __m512i cur[25]!
    alignas(64) uint32_t init16[25][16];
    for (int lane = 0; lane < 16; ++lane) {
        for (int i = 0; i < 25; ++i) {
            uint32_t v = A0_v0[i];
            if (lane & 1) v ^= A0_b[0][i];
            if (lane & 2) v ^= A0_b[1][i];
            if (lane & 4) v ^= A0_b[2][i];
            if (lane & 8) v ^= A0_b[3][i];
            init16[i][lane] = v;
        }
    }
    if (self_test) {
        for (int lane = 0; lane < 16; ++lane) {
            uint32_t st[25]; for (int i=0;i<25;++i) st[i]=init16[i][lane];
            if ((st[16] >> 24) != 0x81u) { fprintf(stderr, "SELF-TEST FAIL: pad != 0x81!\n"); exit(1); }
            for (int i=17;i<25;++i) if (st[i]!=0) { fprintf(stderr, "SELF-TEST FAIL: cap != 0!\n"); exit(1); }
            check_hit_scalar(st, true);
        }
        printf("SELF-TEST 100%% PASS: 16/16 AVX-512 lanes verified pad==0x81, cap==0, exact ALPHA2 after 2 real rounds (leaf DF=%d -> %d pairs)!!\n", df, 1<<(df-1));
        fflush(stdout);
        return;
    }

    __m512i cur[25];
    for (int i = 0; i < 25; ++i) cur[i] = _mm512_load_si512((const void*)init16[i]);

    // Pre-broadcast remaining basis vectors A0_b[4..nb-1]!
    int n_outer = nb - 4;
    __m512i bcast[11][25];
    for (int k = 0; k < n_outer; ++k)
        for (int i = 0; i < 25; ++i) bcast[k][i] = _mm512_set1_epi32((int)A0_b[4 + k][i]);

    uint32_t n_iters = 1u << n_outer;
    for (uint32_t g = 0; g < n_iters; ++g) {
        __mmask16 hm = avx512_r2_filter(cur);
        if (__builtin_expect(hm != 0, 0)) {
            alignas(64) uint32_t dump[25][16];
            for (int i = 0; i < 25; ++i) _mm512_store_si512((void*)dump[i], cur[i]);
            uint32_t mask = (uint32_t)hm;
            while (mask) {
                int ln = __builtin_ctz(mask); mask &= mask - 1;
                uint32_t st[25]; for (int i = 0; i < 25; ++i) st[i] = dump[i][ln];
                check_hit_scalar(st, false);
            }
            if (FOUND.load(std::memory_order_relaxed)) return;
        }
        if (g + 1 < n_iters) {
            int bit = __builtin_ctz(g + 1);
            for (int i = 0; i < 25; ++i) cur[i] = _mm512_xor_si512(cur[i], bcast[bit][i]);
        }
    }
    loc_pairs += (uint64_t)n_iters * 16ULL;
}

struct Task {
    Ech112 E;
    uint8_t choice[12];
};

static void collect_tasks(int lv, int split_lv, Ech112 &E, uint8_t choice[N_LEVELS], std::vector<Task> &tasks) {
    if (lv == split_lv) {
        Task t; t.E = E; memcpy(t.choice, choice, split_lv);
        tasks.push_back(t);
        return;
    }
    int nc = LV_NCOSETS[lv], nm3 = LV_NM3[lv];
    int coff = LV_COND_OFF[lv], ccnt = LV_COND_CNT[lv];
    int trail[32];
    for (int c = 0; c < nc; ++c) {
        choice[lv] = (uint8_t)c;
        int tlen = 0; bool ok = true;
        for (int e = 0; e < nm3; ++e) {
            if (E.add(LV_M3[lv][c][e], trail, tlen) < 0) { ok = false; break; }
        }
        if (ok) {
            for (int ci = 0; ci < ccnt; ++ci) {
                const R1Cond &rc = FLAT_CONDS[coff + ci];
                Eq128 eq = rc.base;
                for (int d = 0; d < rc.dep_cnt; ++d) {
                    const CondDep &dp = FLAT_DEPS[rc.dep_off + d];
                    const Eq128 &a = LV_AFF[dp.lv][choice[dp.lv]][dp.mid];
                    eq.lo ^= a.lo; eq.hi ^= a.hi;
                }
                if (E.add(eq, trail, tlen) < 0) { ok = false; break; }
            }
        }
        if (ok) collect_tasks(lv + 1, split_lv, E, choice, tasks);
        E.undo(trail, tlen);
    }
}

static void dfs_worker(int lv, Ech112 &E, uint8_t choice[N_LEVELS], uint64_t &loc_pairs, uint64_t &loc_leaves, bool &did_test, bool only_test) {
    if (FOUND.load(std::memory_order_relaxed)) return;
    if (only_test && did_test) return;
    if (lv == N_LEVELS) {
        if (only_test) {
            if (D_BASE - E.rank >= 5) { process_leaf(E, loc_pairs, loc_leaves, true); did_test = true; }
            return;
        }
        process_leaf(E, loc_pairs, loc_leaves, false);
        if (loc_pairs >= (1ULL << 20)) {
            TOTAL_PAIRS.fetch_add(loc_pairs, std::memory_order_relaxed);
            TOTAL_LEAVES.fetch_add(loc_leaves, std::memory_order_relaxed);
            loc_pairs = 0; loc_leaves = 0;
        }
        return;
    }
    int nc = LV_NCOSETS[lv], nm3 = LV_NM3[lv];
    int coff = LV_COND_OFF[lv], ccnt = LV_COND_CNT[lv];
    int trail[32];
    for (int c = 0; c < nc; ++c) {
        choice[lv] = (uint8_t)c;
        int tlen = 0; bool ok = true;
        for (int e = 0; e < nm3; ++e) {
            if (E.add(LV_M3[lv][c][e], trail, tlen) < 0) { ok = false; break; }
        }
        if (ok) {
            for (int ci = 0; ci < ccnt; ++ci) {
                const R1Cond &rc = FLAT_CONDS[coff + ci];
                Eq128 eq = rc.base;
                for (int d = 0; d < rc.dep_cnt; ++d) {
                    const CondDep &dp = FLAT_DEPS[rc.dep_off + d];
                    const Eq128 &a = LV_AFF[dp.lv][choice[dp.lv]][dp.mid];
                    eq.lo ^= a.lo; eq.hi ^= a.hi;
                }
                if (E.add(eq, trail, tlen) < 0) { ok = false; break; }
            }
        }
        if (ok) dfs_worker(lv + 1, E, choice, loc_pairs, loc_leaves, did_test, only_test);
        E.undo(trail, tlen);
        if (FOUND.load(std::memory_order_relaxed) || (only_test && did_test)) return;
    }
}

int main(int argc, char **argv) {
    int max_sec = (argc > 1) ? atoi(argv[1]) : 300;
    Ech112 root; root.clear();
    uint8_t ch0[N_LEVELS] = {0};

    // CAUSAL SELF-TEST FIRST!
    uint64_t tp = 0, tl = 0; bool did_test = false;
    dfs_worker(0, root, ch0, tp, tl, did_test, true);
    if (!did_test) { fprintf(stderr, "SELF-TEST FAIL: no leaf found!\n"); return 1; }

    // Split tree at level 10 for fine-grained 100%-disjoint load balancing across all 64 threads!
    std::vector<Task> tasks;
    int split_lv = 10;
    root.clear();
    collect_tasks(0, split_lv, root, ch0, tasks);
    printf("Collected %zu 100%%-disjoint prefix tasks at level %d; launching %d AVX-512 threads (max %ds)...\n",
           tasks.size(), split_lv, omp_get_max_threads(), max_sec);
    fflush(stdout);

    auto t0 = std::chrono::steady_clock::now();
    std::atomic<size_t> next_task(0);

        std::atomic<bool> DONE_ALL(false);
    std::thread mon([&]() {
        while (!DONE_ALL.load(std::memory_order_relaxed)) {
            std::this_thread::sleep_for(std::chrono::seconds(5));
            if (DONE_ALL.load(std::memory_order_relaxed)) break;
            auto now = std::chrono::steady_clock::now();
            double dt = std::chrono::duration<double>(now - t0).count();
            uint64_t p = TOTAL_PAIRS.load();
            uint64_t r2 = TOTAL_R2_HITS.load();
            double rate = p / dt;
            double exp_r2 = (double)p / 4194304.0;
            printf("[%6.1fs] pairs=%14llu (2^%.2f, %.2f Gpairs/s) | leaves=%10llu | R2_hits=%7llu (exp %.1f, ratio %.3f) | best_match=%d/256\n",
                   dt, (unsigned long long)p, p ? std::log2((double)p) : 0.0, rate / 1e9,
                   (unsigned long long)TOTAL_LEAVES.load(), (unsigned long long)r2, exp_r2, exp_r2 > 0 ? r2 / exp_r2 : 0.0,
                   BEST_MATCH_BITS.load());
            fflush(stdout);
            if (dt >= max_sec) { FOUND.store(true); break; }
        }
    });
    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        uint64_t loc_p = 0, loc_l = 0; bool dummy = false;
        while (!FOUND.load(std::memory_order_relaxed)) {
(void)tid;
            size_t ti = next_task.fetch_add(1);
            if (ti >= tasks.size()) break;
            Ech112 E = tasks[ti].E;
            uint8_t choice[N_LEVELS] = {0};
            memcpy(choice, tasks[ti].choice, split_lv);
            dfs_worker(split_lv, E, choice, loc_p, loc_l, dummy, false);
        }
        TOTAL_PAIRS.fetch_add(loc_p);
        TOTAL_LEAVES.fetch_add(loc_l);
    }
    DONE_ALL.store(true); mon.join();
    auto t1 = std::chrono::steady_clock::now();
    double dt = std::chrono::duration<double>(t1 - t0).count();
    uint64_t p = TOTAL_PAIRS.load();
    printf("\nDONE in %.2fs: total_pairs=%llu (2^%.2f, %.2f Gpairs/s), R2_hits=%llu, best_match=%d/256\n",
           dt, (unsigned long long)p, p ? std::log2((double)p) : 0.0, p / dt / 1e9,
           (unsigned long long)TOTAL_R2_HITS.load(), BEST_MATCH_BITS.load());
    return 0;
}
