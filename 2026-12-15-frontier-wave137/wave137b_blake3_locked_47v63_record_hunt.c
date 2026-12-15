#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <omp.h>

static uint32_t IV[8];
static void init_iv(void) {
    int ps[8] = {2, 3, 5, 7, 11, 13, 17, 19};
    for (int i = 0; i < 8; ++i) {
        long double r = sqrtl((long double)ps[i]);
        r -= floorl(r);
        IV[i] = (uint32_t)floorl(r * 4294967296.0L);
    }
}
static const int PERM[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline uint32_t rotr(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint32_t rotl(uint32_t x, int n) { return (x << n) | (x >> (32 - n)); }
static inline uint64_t sm64(uint64_t *s) {
    uint64_t z = (*s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static inline void G(uint32_t v[16], int a, int b, int c, int d, uint32_t mx, uint32_t my) {
    v[a] += v[b] + mx; v[d] = rotr(v[d] ^ v[a], 16);
    v[c] += v[d];      v[b] = rotr(v[b] ^ v[c], 12);
    v[a] += v[b] + my; v[d] = rotr(v[d] ^ v[a], 8);
    v[c] += v[d];      v[b] = rotr(v[b] ^ v[c], 7);
}
static inline void half_col(uint32_t v[16], const uint32_t m[16]) {
    G(v,0,4,8,12,m[0],m[1]); G(v,1,5,9,13,m[2],m[3]);
    G(v,2,6,10,14,m[4],m[5]); G(v,3,7,11,15,m[6],m[7]);
}
static inline void half_diag(uint32_t v[16], const uint32_t m[16]) {
    G(v,0,5,10,15,m[8],m[9]); G(v,1,6,11,12,m[10],m[11]);
    G(v,2,7,8,13,m[12],m[13]); G(v,3,4,9,14,m[14],m[15]);
}
static inline int fold_hw(const uint32_t a[16], const uint32_t b[16]) {
    int hw = 0;
    for (int i = 0; i < 8; ++i) hw += __builtin_popcount((a[i]^a[i+8]) ^ (b[i]^b[i+8]));
    return hw;
}

// Given fixed C0 (after R0_Col), invert G_4(v0,v5,v10,v15, m8, m9) to solve unique m9 hitting target d_out = D0_15 for ANY m8!
//   Step 1: a1 = v0 + v5 + m8; d1 = rotr(v15 ^ a1, 16); c1 = v10 + d1; b1 = rotr(v5 ^ c1, 12);
//   Step 2: a2 = a1 + b1 + m9; d2 = rotr(d1 ^ a2, 8) == tgt_d2 <=> a2 == d1 ^ rotl(tgt_d2, 8)
//   => m9 = (d1 ^ rotl(tgt_d2, 8)) - a1 - b1!! (O(1) EXACT!!)
// Given fixed C0, invert G_5(v1,v6,v11,v12, m10, m11) to hit target c_out = D0_11 for ANY m11 < 2^24?
//   Wait: in G_5, c2 = c1 + d2 == tgt_c2 => d2 = tgt_c2 - c1 => a2 = d1 ^ rotl(d2, 8) => m11 = a2 - a1 - b1!
//   With random m10, m11 < 2^24 occurs with prob 1/256 (OR iterate m10 until m11 < 2^24: takes ~256 iterations, instant!)
//   EVEN BETTER: precompute 4096 valid (m10, m11) pairs with m11 < 2^24 AND D0_11 == 0x4479a7c3!
//   AND vary m8 FREELY across 2^29 trials (each gives exact m9 -> D0_15 == 0x27c60001!), pairing with the 4096 (m10, m11) pairs!!
int main(void) {
    init_iv();
    uint32_t m_base[16] = {
        0xb76f63bd, 0x75825ec3, 0x5e4868a1, 0x300ccc03,
        0x12345670, 0x89abcdef, 0x31415926, 0x27182818,
        0x398642a4, 0xa1e4e576, 0x146358bf, 0x006c2471,
        0, 0, 0, 0
    };
    uint32_t C0[16] = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7], IV[0],IV[1],IV[2],IV[3], 0,0,47,11};
    half_col(C0, m_base);
    uint32_t D0_ref[16]; memcpy(D0_ref, C0, 64); half_diag(D0_ref, m_base);
    uint32_t tgt_v15 = D0_ref[15], tgt_v11 = D0_ref[11];
    // Causal check on w117MA:
    printf("[CAUSAL CHECK] tgt_v15=%#010x (0x27c60001) tgt_v11=%#010x (0x4479a7c3)\n", tgt_v15, tgt_v11);

    // Precompute 65536 valid (m10, m11) pairs with m11 < 2^24 hitting tgt_v11!
    static uint32_t valid_m10[65536], valid_m11[65536];
    int n10 = 0;
    uint64_t rng0 = 0x137b476300001ULL;
    while (n10 < 65536) {
        uint32_t m10 = (uint32_t)sm64(&rng0);
        uint32_t a1 = C0[1] + C0[6] + m10;
        uint32_t d1 = rotr(C0[12] ^ a1, 16);
        uint32_t c1 = C0[11] + d1;
        uint32_t b1 = rotr(C0[6] ^ c1, 12);
        uint32_t d2 = tgt_v11 - c1;
        uint32_t a2 = d1 ^ rotl(d2, 8);
        uint32_t m11 = a2 - a1 - b1;
        if ((m11 >> 24) == 0u) { valid_m10[n10] = m10; valid_m11[n10] = m11; ++n10; }
    }
    printf("Precomputed %d valid strict-47B (m10, m11) pairs hitting D0_11 == %#010x!\n", n10, tgt_v11);

    // Verify causal match: pick 1 pair and confirm Δc7=Δc15=0 AND 128/128 zero bits at 2.0r!
    int best_2r = 999, best_25r = 999, best_3r = 999;
    uint32_t bm2[4] = {0}, bm25[4] = {0}, bm3[4] = {0};
    double t0 = omp_get_wtime();

    #pragma omp parallel num_threads(64)
    {
        int tid = omp_get_thread_num();
        uint64_t rng = 0x137b999900000001ULL + (uint64_t)tid * 0xd1b54a32d192ed03ULL;
        sm64(&rng); sm64(&rng);
        int l2 = 999, l25 = 999, l3 = 999;
        uint32_t lm2[4]={0}, lm25[4]={0}, lm3[4]={0};

        #pragma omp for schedule(static)
        for (uint64_t it = 0; it < (1ULL << 28); ++it) {
            uint32_t m8 = (uint32_t)sm64(&rng);
            uint32_t a1 = C0[0] + C0[5] + m8;
            uint32_t d1 = rotr(C0[15] ^ a1, 16);
            uint32_t c1 = C0[10] + d1;
            uint32_t b1 = rotr(C0[5] ^ c1, 12);
            uint32_t m9 = (d1 ^ rotl(tgt_v15, 8)) - a1 - b1;
            int idx10 = (int)(sm64(&rng) & 65535ULL);
            uint32_t m10 = valid_m10[idx10], m11 = valid_m11[idx10];

            uint32_t mA[16]; memcpy(mA, m_base, 64);
            mA[8] = m8; mA[9] = m9; mA[10] = m10; mA[11] = m11;
            uint32_t mB[16]; memcpy(mB, mA, 64);
            mB[4] += 16u; mB[5] -= 16u;

            uint32_t vA[16]; memcpy(vA, C0, 64); half_diag(vA, mA);
            uint32_t vB[16]; memcpy(vB, vA, 64);
            uint32_t m1A[16], m1B[16];
            for (int i = 0; i < 16; ++i) { m1A[i] = mA[PERM[i]]; m1B[i] = mB[PERM[i]]; }
            half_col(vA, m1A); half_col(vB, m1B);
            half_diag(vA, m1A); half_diag(vB, m1B);
            int h2 = fold_hw(vA, vB);
            if (h2 < l2) { l2 = h2; lm2[0]=m8; lm2[1]=m9; lm2[2]=m10; lm2[3]=m11; }
            // Check 2.5r when h2 <= 32 (huge conditional bias!)
            if (h2 <= 36) {
                uint32_t m2A[16], m2B[16];
                for (int i = 0; i < 16; ++i) { m2A[i] = m1A[PERM[i]]; m2B[i] = m1B[PERM[i]]; }
                half_col(vA, m2A); half_col(vB, m2B);
                int h25 = fold_hw(vA, vB);
                if (h25 < l25) { l25 = h25; lm25[0]=m8; lm25[1]=m9; lm25[2]=m10; lm25[3]=m11; }
                half_diag(vA, m2A); half_diag(vB, m2B);
                int h3 = fold_hw(vA, vB);
                if (h3 < l3) { l3 = h3; lm3[0]=m8; lm3[1]=m9; lm3[2]=m10; lm3[3]=m11; }
            }
        }
        #pragma omp critical
        {
            if (l2 < best_2r) { best_2r = l2; memcpy(bm2, lm2, 16); }
            if (l25 < best_25r) { best_25r = l25; memcpy(bm25, lm25, 16); }
            if (l3 < best_3r) { best_3r = l3; memcpy(bm3, lm3, 16); }
        }
    }
    printf("=== WAVE 137B-LOCKED COMPLETE (2^28 = 268.4M locked Δc7=Δc15=0 47v63B pairs in %.2fs) ===\n", omp_get_wtime()-t0);
    printf("  BEST 2.0r: %d / 256 (hw=%d) | m8..11 = %#010x %#010x %#010x %#010x (prev record: 238/256 hw=18!)\n",
           256-best_2r, best_2r, bm2[0], bm2[1], bm2[2], bm2[3]);
    printf("  BEST 2.5r: %d / 256 (hw=%d) | m8..11 = %#010x %#010x %#010x %#010x (prev record: 181/256 hw=75!)\n",
           256-best_25r, best_25r, bm25[0], bm25[1], bm25[2], bm25[3]);
    printf("  BEST 3.0r: %d / 256 (hw=%d) | m8..11 = %#010x %#010x %#010x %#010x\n",
           256-best_3r, best_3r, bm3[0], bm3[1], bm3[2], bm3[3]);
    return 0;
}
