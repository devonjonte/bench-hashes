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
static inline void G4(uint32_t *a, uint32_t *b, uint32_t *c, uint32_t *d, uint32_t mx, uint32_t my) {
    *a += *b + mx; *d = rotr(*d ^ *a, 16);
    *c += *d;      *b = rotr(*b ^ *c, 12);
    *a += *b + my; *d = rotr(*d ^ *a, 8);
    *c += *d;      *b = rotr(*b ^ *c, 7);
}
static inline void half_col(uint32_t v[16], const uint32_t m[16]) {
    G4(&v[0],&v[4],&v[8],&v[12],m[0],m[1]); G4(&v[1],&v[5],&v[9],&v[13],m[2],m[3]);
    G4(&v[2],&v[6],&v[10],&v[14],m[4],m[5]); G4(&v[3],&v[7],&v[11],&v[15],m[6],m[7]);
}
static inline void half_diag(uint32_t v[16], const uint32_t m[16]) {
    G4(&v[0],&v[5],&v[10],&v[15],m[8],m[9]); G4(&v[1],&v[6],&v[11],&v[12],m[10],m[11]);
    G4(&v[2],&v[7],&v[8],&v[13],m[12],m[13]); G4(&v[3],&v[4],&v[9],&v[14],m[14],m[15]);
}

static void verify_full(const uint32_t m_base[16], uint32_t m8, uint32_t m9, uint32_t m10, uint32_t m11) {
    uint32_t mA[16], mB[16];
    memcpy(mA, m_base, 64); mA[8]=m8; mA[9]=m9; mA[10]=m10; mA[11]=m11;
    memcpy(mB, mA, 64); mB[4] += 16u; mB[5] -= 16u;
    uint32_t vA[16] = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7], IV[0],IV[1],IV[2],IV[3], 0,0,47,11};
    uint32_t vB[16] = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7], IV[0],IV[1],IV[2],IV[3], 0,0,63,11};
    half_col(vA, mA); half_diag(vA, mA);
    half_col(vB, mB); half_diag(vB, mB);
    int eq1 = (memcmp(vA, vB, 64) == 0);
    uint32_t m1A[16], m1B[16];
    for (int i=0;i<16;++i) { m1A[i]=mA[PERM[i]]; m1B[i]=mB[PERM[i]]; }
    half_col(vA, m1A); half_col(vB, m1B);
    int c7c15 = (vA[7]==vB[7] && vA[15]==vB[15]);
    half_diag(vA, m1A); half_diag(vB, m1B);
    int h2 = 0;
    for (int i=0;i<8;++i) h2 += __builtin_popcount((vA[i]^vA[i+8]) ^ (vB[i]^vB[i+8]));
    printf("  [VERIFY] pad_ok=%d eq1r=%d c7c15=%d | 2.0r=%d/256 (hw=%d) | m8..11=%#010x,%#010x,%#010x,%#010x\n",
           (m11>>24)==0, eq1, c7c15, 256-h2, h2, m8, m9, m10, m11);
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

    // Precompute exact R1_Col G_3 outputs for A & B (100% invariant!)
    uint32_t mA0[16], mB0[16], m1A0[16], m1B0[16];
    memcpy(mA0, m_base, 64); memcpy(mB0, m_base, 64); mB0[4] += 16u; mB0[5] -= 16u;
    for (int i=0;i<16;++i) { m1A0[i]=mA0[PERM[i]]; m1B0[i]=mB0[PERM[i]]; }
    uint32_t c1A_ref[16], c1B_ref[16];
    memcpy(c1A_ref, D0_ref, 64); memcpy(c1B_ref, D0_ref, 64);
    half_col(c1A_ref, m1A0); half_col(c1B_ref, m1B0);
    uint32_t g3A3 = c1A_ref[3], g3A11 = c1A_ref[11], g3B3 = c1B_ref[3], g3B11 = c1B_ref[11];
    // Precompute R1_Col G_2 (inputs D0_ref[2,6,10,14], mx=m[7], my=m[0]): wait, d0[6] depends on m10, d0[10] depends on m8!
    // Precompute 65536 valid strict-47B (m10, m11, d0_1, d0_6, d0_12) tuples -> saves R0_Diag G_5 completely!
    enum { N10 = 65536 };
    static uint32_t t_m10[N10], t_m11[N10], t_d1[N10], t_d6[N10], t_d12[N10];
    int n10 = 0; uint64_t rng0 = 0x153b11110001ULL;
    while (n10 < N10) {
        uint32_t m10 = (uint32_t)sm64(&rng0);
        uint32_t a=C0[1], b=C0[6], c=C0[11], d=C0[12];
        a += b + m10; d = rotr(d ^ a, 16); c += d; b = rotr(b ^ c, 12);
        uint32_t d2 = tgt_v11 - c;
        uint32_t a2 = d ^ rotl(d2, 8);
        uint32_t m11 = a2 - a - b;
        if ((m11 >> 24) == 0u) {
            uint32_t c2 = tgt_v11;
            uint32_t b2 = rotr(b ^ c2, 7);
            t_m10[n10]=m10; t_m11[n10]=m11; t_d1[n10]=a2; t_d6[n10]=b2; t_d12[n10]=d2;
            ++n10;
        }
    }

    // Notice! For FIXED (m8, m9) we get (d0_0, d0_5, d0_10) -> then inner loop over N10 (65536) precomputed (m10, m11):
    // Wait: R1_Col G_0(d0_0, D0[4], D0[8], t_d12; m2, m6) -> produces c1_4, c1_12!
    //       R1_Col G_1(t_d1, d0_5, D0[9], D0[13]; m3, m10) -> produces c1_1, c1_9!
    //       R1_Col G_2(D0[2], t_d6, d0_10, D0[14]; m7, m0) -> produces c1_6, c1_14!
    // Notice R1_Col G_0, G_1, G_2 ONLY produce (c1_1, c1_6, c1_12) for G_5 AND (c1_4, c1_9, c1_14) for G_7!
    // AND R1_Diag G_5(c1_1, c1_6, g3_11, c1_12; mx=m[11], my=m[12]=0)! Wait: check PERM[10]=12, PERM[11]=5!
    // PERM = {2,6,3,10,7,0,4,13, 1,11,12,5, 9,14,15,8}!
    // So in R1_Diag:
    //   G_5 uses mx=m1[10]=m[12]=0, my=m1[11]=m[5]! (100% CONSTANT!!)
    //   G_7 uses mx=m1[14]=m[15]=0, my=m1[15]=m[8]!
    // WAIT A SECOND!! G_5 DOES NOT EVEN DEPEND ON m[8] DIRECTLY — IT ONLY DEPENDS ON (c1_1, c1_6, c1_12)!!
    // SO WE CAN DO AN EXACT **MEET-IN-THE-MIDDLE** BETWEEN G_5 AND G_7?! NO, (d0_5, d0_10) depend on m8!
    // STILL, looping outer over 524,288 fresh (m8, m9) x inner 65,536 precomputed (m10, m11) = **2^36 = 68,719,476,736 PAIRS**!!
    // With ZERO R0_Diag G_5/G_6/G_7 work and ZERO R1_Col G_3 work and ZERO R1_Diag G_4/G_6 work -> ONLY 5 G-calls per pair!!
    // Wait: G_0 ONLY depends on (d0_0, t_d12)! G_1 ONLY on (d0_5, t_d1, t_m10)! G_2 ONLY on (d0_10, t_d6)!
    int best_hw = 999;
    uint32_t bm[4] = {0};
    double t0 = omp_get_wtime();

    #pragma omp parallel num_threads(64)
    {
        int tid = omp_get_thread_num();
        uint64_t rng = 0x153b999900000001ULL ^ ((uint64_t)(tid + 1) * 0xd1b54a32d192ed03ULL);
        sm64(&rng); sm64(&rng);
        int lbest = 999; uint32_t lm[4] = {0};
        const uint32_t d4 = D0_ref[4], d8 = D0_ref[8], d9 = D0_ref[9], d13 = D0_ref[13], d2 = D0_ref[2], d14 = D0_ref[14];
        const uint32_t m0 = m_base[0], m2 = m_base[2], m3 = m_base[3], m5 = m_base[5], m6 = m_base[6], m7 = m_base[7];

        #pragma omp for schedule(static)
        for (int outer = 0; outer < 1048576; ++outer) {
            uint32_t m8 = (uint32_t)sm64(&rng);
            uint32_t a = C0[0], b = C0[5], c = C0[10], d = C0[15];
            a += b + m8; d = rotr(d ^ a, 16); c += d; b = rotr(b ^ c, 12);
            uint32_t a2 = d ^ rotl(tgt_v15, 8);
            uint32_t m9 = a2 - a - b;
            uint32_t c2 = c + tgt_v15;
            uint32_t b2 = rotr(b ^ c2, 7);
            uint32_t d0_0 = a2, d0_5 = b2, d0_10 = c2;

            for (int j = 0; j < N10; ++j) {
                // R1_Col G_0(d0_0, d4, d8, t_d12[j]; m2, m6) -> c1_4, c1_12
                uint32_t g0a=d0_0, g0b=d4, g0c=d8, g0d=t_d12[j];
                G4(&g0a,&g0b,&g0c,&g0d, m2, m6);
                // R1_Col G_1(t_d1[j], d0_5, d9, d13; m3, t_m10[j]) -> c1_1, c1_9
                uint32_t g1a=t_d1[j], g1b=d0_5, g1c=d9, g1d=d13;
                G4(&g1a,&g1b,&g1c,&g1d, m3, t_m10[j]);
                // R1_Col G_2(d2, t_d6[j], d0_10, d14; m7, m0) -> c1_6, c1_14
                uint32_t g2a=d2, g2b=t_d6[j], g2c=d0_10, g2d=d14;
                G4(&g2a,&g2b,&g2c,&g2d, m7, m0);

                // R1_Diag G_5(g1a, g2b, g3_11, g0d; 0, m5) for A and B -> words (1,6,11,12) -> fold lanes (1,3,4,6)
                uint32_t a5A=g1a, b5A=g2b, c5A=g3A11, d5A=g0d;
                uint32_t a5B=g1a, b5B=g2b, c5B=g3B11, d5B=g0d;
                G4(&a5A,&b5A,&c5A,&d5A, 0, m5);
                G4(&a5B,&b5B,&c5B,&d5B, 0, m5 - 16u);
                // Wait: fold lanes of G_5 (1,6,11,12): lane 1=v1^v9, lane 3=v3^v11, lane 4=v4^v12, lane 6=v6^v14!
                // And fold lanes of G_7 (3,4,9,14):   lane 3=v3^v11, lane 4=v4^v12, lane 1=v1^v9, lane 6=v6^v14!
                // THEY SHARE ALL 4 FOLD LANES {1, 3, 4, 6}!!
                uint32_t a7A=g3A3, b7A=g0b, c7A=g1c, d7A=g2d;
                uint32_t a7B=g3B3, b7B=g0b, c7B=g1c, d7B=g2d;
                G4(&a7A,&b7A,&c7A,&d7A, 0, m8);
                G4(&a7B,&b7B,&c7B,&d7B, 0, m8);

                int hw = __builtin_popcount((a5A ^ c7A) ^ (a5B ^ c7B))
                       + __builtin_popcount((a7A ^ c5A) ^ (a7B ^ c5B))
                       + __builtin_popcount((b7A ^ d5A) ^ (b7B ^ d5B))
                       + __builtin_popcount((b5A ^ d7A) ^ (b5B ^ d7B));
                if (hw < lbest) {
                    lbest = hw; lm[0]=m8; lm[1]=m9; lm[2]=t_m10[j]; lm[3]=t_m11[j];
                }
            }
        }
        #pragma omp critical
        {
            if (lbest < best_hw) { best_hw = lbest; memcpy(bm, lm, 16); }
        }
    }
    printf("WAVE153B 2^36 = 68,719,476,736 locked 47v63B pairs in %.2fs | BEST 2.0r hw = %d (%d/256)!\n",
           omp_get_wtime() - t0, best_hw, 256 - best_hw);
    verify_full(m_base, bm[0], bm[1], bm[2], bm[3]);
    return 0;
}
