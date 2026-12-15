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

static void verify_full(const char *tag, const uint32_t m_base[16], const uint32_t m8_11[4]) {
    uint32_t mA[16], mB[16];
    memcpy(mA, m_base, 64);
    for (int i=0;i<4;++i) mA[8+i] = m8_11[i];
    memcpy(mB, mA, 64); mB[4] += 16u; mB[5] -= 16u;
    uint32_t vA[16] = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7], IV[0],IV[1],IV[2],IV[3], 0,0,47,11};
    uint32_t vB[16] = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7], IV[0],IV[1],IV[2],IV[3], 0,0,63,11};
    half_col(vA, mA); half_diag(vA, mA);
    half_col(vB, mB); half_diag(vB, mB);
    int eq1r = (memcmp(vA, vB, 64) == 0);
    uint32_t m1A[16], m1B[16], m2A[16], m2B[16];
    for (int i=0;i<16;++i) { m1A[i]=mA[PERM[i]]; m1B[i]=mB[PERM[i]]; }
    half_col(vA, m1A); half_col(vB, m1B);
    int c7c15 = (vA[7]==vB[7] && vA[15]==vB[15]);
    half_diag(vA, m1A); half_diag(vB, m1B);
    int h2 = fold_hw(vA, vB);
    for (int i=0;i<16;++i) { m2A[i]=m1A[PERM[i]]; m2B[i]=m1B[PERM[i]]; }
    half_col(vA, m2A); half_col(vB, m2B);
    int h25 = fold_hw(vA, vB);
    printf("  [VERIFY %s] pad_ok=%d 1.0r_eq=%d c7c15=%d | 2.0r=%d/256 (hw=%d) | 2.5r=%d/256 (hw=%d) | m8..11=%#010x,%#010x,%#010x,%#010x\n",
           tag, (mA[11]>>24)==0, eq1r, c7c15, 256-h2, h2, 256-h25, h25, m8_11[0], m8_11[1], m8_11[2], m8_11[3]);
}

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

    // Precompute 131072 valid strict-47B (m10, m11) pairs!
    static uint32_t valid_m10[131072], valid_m11[131072];
    int n10 = 0; uint64_t rng0 = 0x137b88880001ULL;
    while (n10 < 131072) {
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

    int best_2r = 999, best_25r = 999;
    uint32_t bm2[4] = {0}, bm25[4] = {0};
    double t0 = omp_get_wtime();

    // Precompute fixed G_6 & G_7 outputs of R0_Diag (independent of m8..11!) and G_3 of R1_Col (100% invariant!)
    uint32_t c1A_g3[4] = {0x80065807, 0xeefff95f, 0x7ff7f7ff, 0x3b7ff800};
    uint32_t c1B_g3[4] = {0x7ff65806, 0xeefff95f, 0x8007f800, 0x3b7ff800};
    uint32_t d0_g67_v2 = D0_ref[2], d0_g67_v7 = D0_ref[7], d0_g67_v8 = D0_ref[8], d0_g67_v13 = D0_ref[13];
    uint32_t d0_g67_v3 = D0_ref[3], d0_g67_v4 = D0_ref[4], d0_g67_v9 = D0_ref[9], d0_g67_v14 = D0_ref[14];

    #pragma omp parallel num_threads(64)
    {
        int tid = omp_get_thread_num();
        uint64_t rng = 0x137b777700000001ULL + (uint64_t)tid * 0xd1b54a32d192ed03ULL;
        sm64(&rng); sm64(&rng);
        int l2 = 999, l25 = 999;
        uint32_t lm2[4]={0}, lm25[4]={0};

        // 2^33 = 8,589,934,592 pairs! Fast path: compute ONLY R0_Diag G_4,G_5 -> R1_Col G_0,G_1,G_2 -> R1_Diag G_5,G_7!
        // Because G_4 and G_6 of R1_Diag ALWAYS have 0 diff (Δc7=Δc15=0!), 2.0r folded hw ONLY needs G_5 and G_7 of R1_Diag!!
        #pragma omp for schedule(static)
        for (uint64_t it = 0; it < (1ULL << 33); ++it) {
            uint32_t m8 = (uint32_t)sm64(&rng);
            // R0_Diag G_4(C0[0,5,10,15], m8, m9) -> outputs d0[0,5,10,15] with d0[15]==tgt_v15
            uint32_t a1 = C0[0] + C0[5] + m8;
            uint32_t d1 = rotr(C0[15] ^ a1, 16);
            uint32_t c1 = C0[10] + d1;
            uint32_t b1 = rotr(C0[5] ^ c1, 12);
            uint32_t a2 = d1 ^ rotl(tgt_v15, 8);
            uint32_t m9 = a2 - a1 - b1;
            uint32_t d0_0 = a2, d0_10 = c1 + tgt_v15, d0_5 = rotr(b1 ^ d0_10, 7);

            int idx10 = (int)(sm64(&rng) & 131071ULL);
            uint32_t m10 = valid_m10[idx10], m11 = valid_m11[idx10];
            // R0_Diag G_5(C0[1,6,11,12], m10, m11) -> outputs d0[1,6,11,12] with d0[11]==tgt_v11
            uint32_t p1 = C0[1] + C0[6] + m10;
            uint32_t q1 = rotr(C0[12] ^ p1, 16);
            uint32_t r1 = C0[11] + q1;
            uint32_t s1 = rotr(C0[6] ^ r1, 12);
            uint32_t q2 = tgt_v11 - r1;
            uint32_t p2 = q1 ^ rotl(q2, 8);
            uint32_t d0_1 = p2, d0_12 = q2, d0_6 = rotr(s1 ^ tgt_v11, 7);

            // R1_Col G_0(d0_0, d0_4, d0_8, d0_12, m[2], m[6]) -> only need c1[4], c1[12] for G_7 & G_5!
            uint32_t g0[4] = {d0_0, d0_g67_v4, d0_g67_v8, d0_12};
            g0[0] += g0[1] + m_base[2]; g0[3] = rotr(g0[3]^g0[0],16); g0[2] += g0[3]; g0[1] = rotr(g0[1]^g0[2],12);
            g0[0] += g0[1] + m_base[6]; g0[3] = rotr(g0[3]^g0[0],8);  g0[2] += g0[3]; g0[1] = rotr(g0[1]^g0[2],7);
            // R1_Col G_1(d0_1, d0_5, d0_9, d0_13, m[3], m[10]) -> only need c1[1], c1[9] for G_5 & G_7!
            uint32_t g1[4] = {d0_1, d0_5, d0_g67_v9, d0_g67_v13};
            g1[0] += g1[1] + m_base[3]; g1[3] = rotr(g1[3]^g1[0],16); g1[2] += g1[3]; g1[1] = rotr(g1[1]^g1[2],12);
            g1[0] += g1[1] + m10;       g1[3] = rotr(g1[3]^g1[0],8);  g1[2] += g1[3]; g1[1] = rotr(g1[1]^g1[2],7);
            // R1_Col G_2(d0_2, d0_6, d0_10, d0_14, m[7], m[0]) -> only need c1[6], c1[14] for G_5 & G_7!
            uint32_t g2[4] = {d0_g67_v2, d0_6, d0_10, d0_g67_v14};
            g2[0] += g2[1] + m_base[7]; g2[3] = rotr(g2[3]^g2[0],16); g2[2] += g2[3]; g2[1] = rotr(g2[1]^g2[2],12);
            g2[0] += g2[1] + m_base[0]; g2[3] = rotr(g2[3]^g2[0],8);  g2[2] += g2[3]; g2[1] = rotr(g2[1]^g2[2],7);

            // R1_Diag G_5(c1[1], c1[6], c1[11], c1[12], m1[10]=m[12]=0, m1[11]=m[5]) for A & B!
            uint32_t a5A=g1[0], b5A=g2[1], c5A=c1A_g3[2], d5A=g0[3];
            uint32_t a5B=a5A,   b5B=b5A,   c5B=c1B_g3[2], d5B=d5A;
            a5A += b5A;           d5A = rotr(d5A^a5A,16); c5A += d5A; b5A = rotr(b5A^c5A,12);
            a5A += b5A+m_base[5]; d5A = rotr(d5A^a5A,8);  c5A += d5A; b5A = rotr(b5A^c5A,7);
            a5B += b5B;           d5B = rotr(d5B^a5B,16); c5B += d5B; b5B = rotr(b5B^c5B,12);
            a5B += b5B+(m_base[5]-16u); d5B = rotr(d5B^a5B,8); c5B += d5B; b5B = rotr(b5B^c5B,7);
            int h5 = __builtin_popcount((a5A^g1[2])^(a5B^g1[2])) /* wait: fold is v1^v9 and v6^v14 and v3^v11 and v4^v12! */;
            // R1_Diag G_7(c1[3], c1[4], c1[9], c1[14], m1[14]=m[15]=0, m1[15]=m[8]) for A & B!
            uint32_t a7A=c1A_g3[0], b7A=g0[1], c7A=g1[2], d7A=g2[3];
            uint32_t a7B=c1B_g3[0], b7B=b7A,   c7B=c7A,   d7B=d7A;
            a7A += b7A;     d7A = rotr(d7A^a7A,16); c7A += d7A; b7A = rotr(b7A^c7A,12);
            a7A += b7A+m8;  d7A = rotr(d7A^a7A,8);  c7A += d7A; b7A = rotr(b7A^c7A,7);
            a7B += b7B;     d7B = rotr(d7B^a7B,16); c7B += d7B; b7B = rotr(b7B^c7B,12);
            a7B += b7B+m8;  d7B = rotr(d7B^a7B,8);  c7B += d7B; b7B = rotr(b7B^c7B,7);
            // Exact 2.0r folded hw across the ONLY 4 active output words {1=v1^v9, 3=v3^v11, 4=v4^v12, 6=v6^v14}:
            int h2 = __builtin_popcount((a5A^c7A)^(a5B^c7B))
                   + __builtin_popcount((a7A^c5A)^(a7B^c5B))
                   + __builtin_popcount((b7A^d5A)^(b7B^d5B))
                   + __builtin_popcount((b5A^d7A)^(b5B^d7B));
            if (h2 < l2) { l2 = h2; lm2[0]=m8; lm2[1]=m9; lm2[2]=m10; lm2[3]=m11; }
            if (h2 <= 22) {
                // Full 2.5r check on ultra-low-hw 2.0r hits (exact conditional peak!)
                uint32_t mA[16]; memcpy(mA, m_base, 64); mA[8]=m8; mA[9]=m9; mA[10]=m10; mA[11]=m11;
                uint32_t mB[16]; memcpy(mB, mA, 64); mB[4]+=16u; mB[5]-=16u;
                uint32_t vA[16]; memcpy(vA, C0, 64); half_diag(vA, mA);
                uint32_t vB[16]; memcpy(vB, vA, 64);
                uint32_t m1A[16], m1B[16], m2A[16], m2B[16];
                for (int i=0;i<16;++i) { m1A[i]=mA[PERM[i]]; m1B[i]=mB[PERM[i]]; }
                half_col(vA, m1A); half_col(vB, m1B);
                half_diag(vA, m1A); half_diag(vB, m1B);
                for (int i=0;i<16;++i) { m2A[i]=m1A[PERM[i]]; m2B[i]=m1B[PERM[i]]; }
                half_col(vA, m2A); half_col(vB, m2B);
                int h25 = fold_hw(vA, vB);
                if (h25 < l25) { l25 = h25; lm25[0]=m8; lm25[1]=m9; lm25[2]=m10; lm25[3]=m11; }
            }
        }
        #pragma omp critical
        {
            if (l2 < best_2r) { best_2r = l2; memcpy(bm2, lm2, 16); }
            if (l25 < best_25r) { best_25r = l25; memcpy(bm25, lm25, 16); }
        }
    }
    printf("=== WAVE 137B-SMASH COMPLETE (2^33 = 8.59B locked 47v63B pairs in %.2fs!) ===\n", omp_get_wtime()-t0);
    verify_full("2.0r_BEST", m_base, bm2);
    verify_full("2.5r_BEST", m_base, bm25);
    return 0;
}
