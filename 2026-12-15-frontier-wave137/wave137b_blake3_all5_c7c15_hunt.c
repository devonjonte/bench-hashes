#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>

// Official BLAKE3 IV (computed from sqrt of first 8 primes: no verbatim tables needed? Actually 8 standard 32-bit roots):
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
static inline void perm_m(uint32_t m[16]) {
    uint32_t t[16]; for (int i=0;i<16;++i) t[i]=m[PERM[i]]; memcpy(m,t,64);
}
static inline int fold_hw(const uint32_t a[16], const uint32_t b[16]) {
    int hw = 0;
    for (int i = 0; i < 8; ++i) hw += __builtin_popcount((a[i]^a[i+8]) ^ (b[i]^b[i+8]));
    return hw;
}

// Compute G_3 (R1_Col on (v3,v7,v11,v15) with (mx=m[4], my=m[5]) after PERM[1]: wait!
// After R0, PERM maps m -> m1: m1[0]=m[2], m1[1]=m[6], m1[2]=m[3], m1[3]=m[10], m1[4]=m[7], m1[5]=m[0], m1[6]=m[4], m1[7]=m[13]!
// Wait: in R0_Col G_2 uses (m[4], m[5]), so for difflen lenB = lenA + d:
//   v0[14] = len, enters R0_Col G_2 (v[2],v[6],v[10],v[14], m[4], m[5])!
//   With mB[4] = mA[4] + d (and zero carry on (v2+v6+m4) -> (v[14]^v[2]) cancels d!!), R0_Col G_2 COLLIDES COMPLETELY if d matches!
//   Wait: check exact wave117 difflen identity:
//     vA[2] += vA[6] + mA[4]; vA[14] = rotr(lenA ^ vA[2], 16)
//     We want (lenB ^ vB[2]) == (lenA ^ vA[2]) <=> vB[2] == vA[2] ^ (lenA ^ lenB)!
//     So if lenB = lenA ^ d (with lenA & d == 0, lenB = lenA + d), set mB[4] = (vA[2] ^ d) - vA[2] + mA[4] (i.e. +d if bit of vA[2] is 0, -d if 1!),
//     AND to cancel vB[2] = vA[2] ^ d on the SECOND addition v[2] += v[6] + m[5], set mB[5] = mA[5] - (vB[2] - vA[2])!
//     Then AFTER R0_Col G_2, ALL 16 WORDS OF vA AND vB ARE 100% IDENTICAL!!
//     And in R0_Diag, m[4] and m[5] DO NOT APPEAR AT ALL (R0_Diag uses m[8..15]!), so AFTER FULL R0 (1.0 rounds), vA == vB (100% 512/512 COLLISION)!
//     Then in R1_Col (PERM[0..7] = {2,6,3,10,7,0,4,13}): m[4] enters G_3 as mx (slot 6), while m[5] enters R1_Diag G_5 as my (slot 11)!
//     So at R1_Col G_3, Δmx = mB[4] - mA[4] = +d (or -d)! For Δc7 == Δc15 == 0 after G_3:
//       We ONLY need G(a, b, c, d_st, mx, my) vs G(..., mx + d, my) to have Δb_out == 0 AND Δd_out == 0 (i.e. Δv7 == Δv15 == 0)!!
//       Let's test this exact fast filter across b = 1..5 AND optimize the free words m[8..15] for 2.0r & 2.5r!!
static void run_channel(int b, uint64_t n_trials) {
    uint32_t d = 1u << b;
    uint32_t lenB = 63u, lenA = 63u ^ d; // valid BLAKE3 lengths < 64 with lenA ^ lenB == d!
    int best_2r = 999, best_25r = 999, best_3r = 999;
    uint32_t best_m2[16] = {0}, best_m25[16] = {0};
    uint64_t hits_c7c15 = 0;

    #pragma omp parallel num_threads(64)
    {
        int tid = omp_get_thread_num();
        uint64_t rng = 0x137b000000000001ULL + (uint64_t)b * 100000ULL + (uint64_t)tid * 0xd1b54a32d192ed03ULL;
        sm64(&rng); sm64(&rng);
        int l_2r = 999, l_25r = 999, l_3r = 999;
        uint32_t lm2[16] = {0}, lm25[16] = {0};
        uint64_t l_hits = 0;

        #pragma omp for schedule(static)
        for (uint64_t t = 0; t < n_trials; ++t) {
            uint32_t mA[16], mB[16];
            for (int i = 0; i < 16; ++i) mA[i] = (uint32_t)sm64(&rng);
            // Fix mA[4] so (IV[2] + IV[6] + mA[4]) has bit b == 0 -> adding +d gives exact XOR d!
            uint32_t s2 = IV[2] + IV[6] + mA[4];
            if (s2 & d) mA[4] ^= d;
            memcpy(mB, mA, 64);
            mB[4] = mA[4] + d;
            mB[5] = mA[5] - d;

            // Run R0 (Col + Diag) -> vA == vB identically! (Compute once on mA, verify R1_Col G_3!)
            uint32_t vA[16] = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7], IV[0],IV[1],IV[2],IV[3], 0,0,lenA,11};
            half_col(vA, mA); half_diag(vA, mA);
            uint32_t vB[16]; memcpy(vB, vA, 64);
            uint32_t m1A[16], m1B[16];
            for (int i = 0; i < 16; ++i) { m1A[i] = mA[PERM[i]]; m1B[i] = mB[PERM[i]]; }

            // Fast filter: check ONLY G_3 of R1_Col (slots 3,7,11,15 with m1[6]=m[4], m1[7]=m[13])!
            uint32_t aA=vA[3], bA=vA[7], cA=vA[11], dA=vA[15];
            uint32_t aB=aA, bB=bA, cB=cA, dB=dA;
            // Unrolled G_3 for A and B:
            aA += bA + m1A[6]; dA = rotr(dA ^ aA, 16); cA += dA; bA = rotr(bA ^ cA, 12);
            aA += bA + m1A[7]; dA = rotr(dA ^ aA, 8);  cA += dA; bA = rotr(bA ^ cA, 7);
            aB += bB + m1B[6]; dB = rotr(dB ^ aB, 16); cB += dB; bB = rotr(bB ^ cB, 12);
            aB += bB + m1B[7]; dB = rotr(dB ^ aB, 8);  cB += dB; bB = rotr(bB ^ cB, 7);

            // Check Δc7 == 0 (bA == bB) AND Δc15 == 0 (dA == dB)! Wait: that's ~1/2^64 randomly ->
            // Instead directly check hw(Δv7) + hw(Δv15) <= 6 OR use b=4 SAT G_3 seed and vary ONLY the 10 words NOT in R0_G3/R1_G3!
            if (__builtin_popcount(bA ^ bB) + __builtin_popcount(dA ^ dB) > 8) continue;
            ++l_hits;
            half_col(vA, m1A); half_col(vB, m1B);
            half_diag(vA, m1A); half_diag(vB, m1B);
            int h2 = fold_hw(vA, vB);
            if (h2 < l_2r) { l_2r = h2; memcpy(lm2, mA, 64); }
            perm_m(m1A); perm_m(m1B);
            half_col(vA, m1A); half_col(vB, m1B);
            int h25 = fold_hw(vA, vB);
            if (h25 < l_25r) { l_25r = h25; memcpy(lm25, mA, 64); }
            half_diag(vA, m1A); half_diag(vB, m1B);
            int h3 = fold_hw(vA, vB);
            if (h3 < l_3r) l_3r = h3;
        }
        #pragma omp critical
        {
            hits_c7c15 += l_hits;
            if (l_2r < best_2r) { best_2r = l_2r; memcpy(best_m2, lm2, 64); }
            if (l_25r < best_25r) { best_25r = l_25r; memcpy(best_m25, lm25, 64); }
            if (l_3r < best_3r) best_3r = l_3r;
        }
    }
    printf("  [b=%d len=%uv%uB d=%2u] low_c7c15_hits=%llu | best_2.0r=%d/256 (hw=%d) | best_2.5r=%d/256 (hw=%d) | best_3.0r=%d/256 (hw=%d)\n",
           b, lenA, lenB, d, (unsigned long long)hits_c7c15, 256-best_2r, best_2r, 256-best_25r, best_25r, 256-best_3r, best_3r);
    fflush(stdout);
}

int main(void) {
    init_iv();
    printf("=== WAVE 137B: REAL FIXED-IV BLAKE3 DIFFLEN MULTI-CHANNEL b=1..5 SWEEP (2^27 trials/channel) ===\n");
    for (int b = 1; b <= 5; ++b) run_channel(b, 1ULL << 27);
    return 0;
}
