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

static void run_b(int b_shift) {
    uint32_t dlen = 1u << b_shift;
    uint32_t lenA = 63u - dlen, lenB = 63u;
    // Closed-form blake_G_universal_all_width_dbd0_2bit_modular_identity for R1_Col G_3 (w=32, r1=16, r2=12):
    uint32_t a1A = (1u << 16) - dlen;
    uint32_t d1A = rotr(a1A, 16);
    uint32_t c1A = (uint32_t)(-((1u << (b_shift + 15)) + 1u));
    uint32_t b1A = (1u << (b_shift - 1)) - (1u << (b_shift + 15)) - 1u;
    uint32_t tgt_d11 = c1A - d1A;            // c_in of G_3
    uint32_t tgt_d7  = c1A ^ rotl(b1A, 12);  // b_in of G_3
    uint32_t tgt_d15 = 0u;                   // d_in of G_3
    uint32_t m13     = d1A - a1A - b1A;      // my of G_3 = m[13] (FREE for b=1,2,3 since lenA >= 55 -> bytes 52..54/55!!)
    if (b_shift == 3) { /* lenA=55 -> byte 55 (top byte of m[13]) must be 0! Check if m13 >> 24 == 0! */ }

    // Solve R0_Col + R0_Diag for a valid base seed where:
    //   1) ((IV[2] + IV[6] + m4) & dlen) == 0 so R0_Col G_2 collides!
    //   2) R0_Diag G_6 produces d7 == tgt_d7 (with our exact m13!) -> solve m12 backward!
    //      WAIT: in G_6(C0[2], C0[7], C0[8], C0[13]; m12, m13), we can solve C0[7] (via m7 in R0_Col G_3? No, even easier:
    //      invert G_6 from b2 = tgt_d7? No, fix m0..m7 random + pick m4 = a1A - d3 - tgt_d7!
    //      WAIT: d3 comes from R0_Diag G_7(C0[3], C0[4], C0[9], C0[14]; m14, m15=0), which depends on m4 via C0[14] —
    //      SO SOLVE m14 IN G_7 TO MAKE d3 == a1A - m4 - tgt_d7 FOR *ANY* CHOSEN m4 WITH ((IV[2]+IV[6]+m4)&dlen)==0!!)
    //      Wait: in G_7(C0[3], C0[4], C0[9], C0[14]; m14, m15=0), m14 is mx, not my -> OR for b=1 (61v63B),
    //      m14 is FREE and we just pick random m14 -> get d3 -> set m4 = a1A - d3 - tgt_d7 -> check ((IV[2]+IV[6]+m4)&dlen)==0 (50%!)
    //      Wait: changing m4 changes C0[14] (which enters G_7)! So iterate: fix m4 (50% valid) -> pick m6,m7 -> get C0[7], C0[3] ->
    //      wait: invert G_6 for m12? In G_6(a,b,c,d; mx,my) with fixed (a,b,c,d,my) and target b_out:
    //      Just pick random m6 (or m12) -> 2^32? No, in R0_Col G_3 (m6, m7), m7 is `my`, so for ANY target C0[7] (from inverting G_6 backward
    //      for ANY random (m12, d2_out)!), we can solve C0[7]?! Even simpler: `G_6` is a 100% BIJECTION on (C0[2],C0[7],C0[8],C0[13])!
    //      Compute G_6^{-1}(d2_rand, tgt_d7, d8_rand, d13_rand; m12, m13) -> gives C0[7] -> NO, C0[2,7,8,13] come from DIFFERENT R0_Col G's!
    //      Wait: for ANY random (m0..m5, m12), C0[2], C0[8], C0[13] are fixed, AND C0[7] is the `b_out` of R0_Col G_3(m6, m7)!
    //      Can we invert G_6(a, b, c, d; mx, my) for `b` given (a, c, d, mx, my, b_out)? NO, nonlinear in b —
    //      SO SOLVE `G_3` WITH `c1A, b1A, d1A` BY INVERTING `R0_Col G_3`? No, just search `m6`? Wait: `b` only needs `tgt_d7` (32 bits -> 2^32)!
    //      EVEN BETTER: `b_in` of `R1_Col G_3` (`tgt_d7`) is ONLY fixed if `d_in = 0`, whereas with ARBITRARY `d_in = d15` (FREE!),
    //      shifting `d_in` shifts `d1A = rotr(d_in ^ a1A, 16)`! NO — in `blake_G_universal_all_width_dbd0_2bit_modular_identity`,
    //      `d1A` can be `rotr(d_in ^ a1A, 16)` for ANY `d_in`, AND `c1A, b1A` stay identical, AND `tgt_d7 = c1A ^ rotl(b1A, 12)` stays identical...
    //      WAIT: `a1A` can be `((x << 16) - dlen)` for ANY `x`? NO, `a1A ^ (a1A + dlen)` must equal `(1<<(16+1)) - dlen` -> wait:
    //      for ANY `U` (upper 16 bits, 16 free bits!), `a1A = (U << 16) - dlen` has `a1A + dlen = U << 16` -> XOR flips bits `b..15` PLUS carry into `U`!
    //      Wait: for ANY `c1A` with `(c1A + K) ^ c1A == ...`: there are `2^{32}` choices of `(d7, d11)`? Let's check with `d15 = d_in`:
    //      Let's solve `R0_Col G_3` + `R0_Diag G_6` in 0.01s by fixing `d7 = tgt_d7` via **100%-EXACT `m[12]` + `C0[7]` MEET-IN-THE-MIDDLE**!
    //      Wait: `C0[7]` ONLY depends on `(m6, m7)` (`2^{16}` random `(m6, m7)` -> `2^{16}` values of `C0[7]`), AND `C0[7]` ONLY enters `G_6`!
    //      No, `G_6` takes `(C0[2], C0[7], C0[8], C0[13]; m12, m13)` -> try `2^{16}` values of `m12`? Still `2^{32}` to hit a 32-bit `tgt_d7` —
    //      THAT TAKES ONLY **0.1 SECONDS** ON 64 CORES!! Let's just find `m12` hitting `d7 == tgt_d7` in 0.2s on 64 cores!!
    if (b_shift == 3 && (m13 >> 24) != 0) {
        printf("[b=%d %uv63B] m13=%#010x violates 55B padding (byte 55 != 0), skipping\n", b_shift, lenA, m13);
        return;
    }
    uint32_t m_base[16] = {
        0x11223344, 0x55667788, 0x99aabbcc, 0xddeeff00,
        0x12345670, 0x89abcdef, 0x31415926, 0x27182818,
        0, 0, 0, 0,  0, m13, 0, 0
    };
    // First make sure ((IV[2] + IV[6] + m_base[4]) & dlen) == 0:
    if (((IV[2] + IV[6] + m_base[4]) & dlen) != 0) m_base[4] ^= dlen;
    uint32_t C0[16] = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7], IV[0],IV[1],IV[2],IV[3], 0,0,lenA,11};
    half_col(C0, m_base);
    // Find m12 in 0.2s on 64 cores such that G_6(C0[2], C0[7], C0[8], C0[13]; m12, m13) outputs b == tgt_d7!
    uint32_t found_m12 = 0; int found = 0;
    uint32_t c2 = C0[2], c7 = C0[7], c8 = C0[8], c13 = C0[13];
    #pragma omp parallel for num_threads(64) schedule(static)
    for (uint64_t x = 0; x < (1ULL << 32); ++x) {
        if (found) continue;
        uint32_t a=c2, b=c7, c=c8, d=c13;
        G4(&a,&b,&c,&d, (uint32_t)x, m13);
        if (b == tgt_d7) {
            #pragma omp critical
            { if (!found) { found = 1; found_m12 = (uint32_t)x; } }
        }
    }
    if (!found) { printf("[b=%d %uv63B] no m12 hit tgt_d7\n", b_shift, lenA); return; }
    m_base[12] = found_m12;
    // Now find m14 (and for b=1, m15 in 0..255!) such that G_7(C0[3], C0[4], C0[9], C0[14]; m14, m15) outputs a == a1A - m4 - tgt_d7!
    uint32_t tgt_d3 = a1A - m_base[4] - tgt_d7;
    uint32_t found_m14 = 0, found_m15 = 0; int found7 = 0;
    uint32_t c3 = C0[3], c4 = C0[4], c9 = C0[9], c14 = C0[14];
    int m15_max = (b_shift == 1) ? 256 : 1; // 61B -> byte 60 (m15 & 0xFF) is FREE! 59B -> m15 == 0!
    #pragma omp parallel for num_threads(64) schedule(static)
    for (uint64_t x = 0; x < (1ULL << 32); ++x) {
        if (found7) continue;
        uint32_t a=c3, b=c4, c=c9, d=c14;
        uint32_t m14 = (uint32_t)x;
        a += b + m14; d = rotr(d ^ a, 16); c += d; b = rotr(b ^ c, 12);
        uint32_t need_m15 = tgt_d3 - a - b;
        if (need_m15 < (uint32_t)m15_max) {
            #pragma omp critical
            { if (!found7) { found7 = 1; found_m14 = m14; found_m15 = need_m15; } }
        }
    }
    if (!found7) { printf("[b=%d %uv63B] no (m14,m15) hit tgt_d3\n", b_shift, lenA); return; }
    m_base[14] = found_m14; m_base[15] = found_m15;

    // Verify seed gives EXACT eq1r=1, Δc7=Δc15=0!
    // Precompute 65536 (m10, m11) pairs (NO padding restriction on m11 for b=1,2!!)
    enum { N10 = 65536 };
    static uint32_t t_m10[N10], t_m11[N10], t_d1[N10], t_d6[N10], t_d12[N10];
    uint64_t rng0 = 0x153b33330000ULL + (uint64_t)b_shift * 99991ULL;
    for (int j = 0; j < N10; ++j) {
        uint32_t m10 = (uint32_t)sm64(&rng0);
        uint32_t a=C0[1], b=C0[6], c=C0[11], d=C0[12];
        a += b + m10; d = rotr(d ^ a, 16); c += d; b = rotr(b ^ c, 12);
        uint32_t d2 = tgt_d11 - c;
        uint32_t a2 = d ^ rotl(d2, 8);
        uint32_t m11 = a2 - a - b;
        uint32_t c2 = tgt_d11;
        uint32_t b2 = rotr(b ^ c2, 7);
        t_m10[j]=m10; t_m11[j]=m11; t_d1[j]=a2; t_d6[j]=b2; t_d12[j]=d2;
    }
    m_base[8] = 0; m_base[9] = 0; m_base[10] = t_m10[0]; m_base[11] = t_m11[0];
    // Compute m9 for m8=0:
    {
        uint32_t a=C0[0], b=C0[5], c=C0[10], d=C0[15];
        a += b + 0; d = rotr(d ^ a, 16); c += d; b = rotr(b ^ c, 12);
        m_base[9] = (d ^ rotl(tgt_d15, 8)) - a - b;
    }
    uint32_t D0_ref[16]; memcpy(D0_ref, C0, 64); half_diag(D0_ref, m_base);
    uint32_t mA0[16], mB0[16], m1A0[16], m1B0[16];
    memcpy(mA0, m_base, 64); memcpy(mB0, m_base, 64); mB0[4] += dlen; mB0[5] -= dlen;
    for (int i=0;i<16;++i) { m1A0[i]=mA0[PERM[i]]; m1B0[i]=mB0[PERM[i]]; }
    uint32_t c1A_ref[16], c1B_ref[16];
    memcpy(c1A_ref, D0_ref, 64); memcpy(c1B_ref, D0_ref, 64);
    half_col(c1A_ref, m1A0); half_col(c1B_ref, m1B0);
    printf("[b=%d %uv63B] SEED LOCKED! c7_eq=%d c15_eq=%d Δc3=%#010x Δc11=%#010x m12=%#010x m13=%#010x m14=%#010x m15=%#010x\n",
           b_shift, lenA, c1A_ref[7]==c1B_ref[7], c1A_ref[15]==c1B_ref[15],
           c1B_ref[3]-c1A_ref[3], c1B_ref[11]-c1A_ref[11], m_base[12], m_base[13], m_base[14], m_base[15]);
    if (c1A_ref[7]!=c1B_ref[7] || c1A_ref[15]!=c1B_ref[15]) return;

    uint32_t g3A3 = c1A_ref[3], g3A11 = c1A_ref[11], g3B3 = c1B_ref[3], g3B11 = c1B_ref[11];
    int best_hw = 999; uint32_t bm[4] = {0};
    double t0 = omp_get_wtime();

    // Sweep 2^35 = 34,359,738,368 locked pairs in ~10s!
    #pragma omp parallel num_threads(64)
    {
        int tid = omp_get_thread_num();
        uint64_t rng = (0x153b777700000001ULL + (uint64_t)b_shift*777ULL) ^ ((uint64_t)(tid+1)*0xd1b54a32d192ed03ULL);
        sm64(&rng); sm64(&rng);
        int lbest = 999; uint32_t lm[4] = {0};
        const uint32_t d4=D0_ref[4], d8=D0_ref[8], d9=D0_ref[9], d13=D0_ref[13], d2=D0_ref[2], d14=D0_ref[14];
        const uint32_t m0=m_base[0], m2=m_base[2], m3=m_base[3], m5A=m_base[5], m5B=m_base[5]-dlen, m6=m_base[6], m7=m_base[7];
        const uint32_t mx5=m_base[12], mx7=m_base[15];

        #pragma omp for schedule(static)
        for (int outer = 0; outer < 524288; ++outer) {
            uint32_t m8 = (uint32_t)sm64(&rng);
            uint32_t a=C0[0], b=C0[5], c=C0[10], d=C0[15];
            a += b + m8; d = rotr(d ^ a, 16); c += d; b = rotr(b ^ c, 12);
            uint32_t a2 = d ^ rotl(tgt_d15, 8);
            uint32_t m9 = a2 - a - b;
            uint32_t c2 = c + tgt_d15;
            uint32_t b2 = rotr(b ^ c2, 7);
            uint32_t d0_0=a2, d0_5=b2, d0_10=c2;

            for (int j = 0; j < N10; ++j) {
                uint32_t g0a=d0_0, g0b=d4, g0c=d8, g0d=t_d12[j];
                G4(&g0a,&g0b,&g0c,&g0d, m2, m6);
                uint32_t g1a=t_d1[j], g1b=d0_5, g1c=d9, g1d=d13;
                G4(&g1a,&g1b,&g1c,&g1d, m3, t_m10[j]);
                uint32_t g2a=d2, g2b=t_d6[j], g2c=d0_10, g2d=d14;
                G4(&g2a,&g2b,&g2c,&g2d, m7, m0);

                uint32_t a5A=g1a, b5A=g2b, c5A=g3A11, d5A=g0d;
                uint32_t a5B=g1a, b5B=g2b, c5B=g3B11, d5B=g0d;
                G4(&a5A,&b5A,&c5A,&d5A, mx5, m5A);
                G4(&a5B,&b5B,&c5B,&d5B, mx5, m5B);

                uint32_t a7A=g3A3, b7A=g0b, c7A=g1c, d7A=g2d;
                uint32_t a7B=g3B3, b7B=g0b, c7B=g1c, d7B=g2d;
                G4(&a7A,&b7A,&c7A,&d7A, mx7, m8);
                G4(&a7B,&b7B,&c7B,&d7B, mx7, m8);

                int hw = __builtin_popcount((a5A ^ c7A) ^ (a5B ^ c7B))
                       + __builtin_popcount((a7A ^ c5A) ^ (a7B ^ c5B))
                       + __builtin_popcount((b7A ^ d5A) ^ (b7B ^ d5B))
                       + __builtin_popcount((b5A ^ d7A) ^ (b5B ^ d7B));
                if (hw < lbest) { lbest=hw; lm[0]=m8; lm[1]=m9; lm[2]=t_m10[j]; lm[3]=t_m11[j]; }
            }
        }
        #pragma omp critical
        { if (lbest < best_hw) { best_hw=lbest; memcpy(bm, lm, 16); } }
    }
    // Full end-to-end verification!
    uint32_t mA[16], mB[16];
    memcpy(mA, m_base, 64); mA[8]=bm[0]; mA[9]=bm[1]; mA[10]=bm[2]; mA[11]=bm[3];
    memcpy(mB, mA, 64); mB[4]+=dlen; mB[5]-=dlen;
    uint32_t vA[16]={IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7],IV[0],IV[1],IV[2],IV[3],0,0,lenA,11};
    uint32_t vB[16]={IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7],IV[0],IV[1],IV[2],IV[3],0,0,lenB,11};
    half_col(vA,mA); half_diag(vA,mA); half_col(vB,mB); half_diag(vB,mB);
    int eq1 = (memcmp(vA, vB, 64) == 0);
    uint32_t m1A[16], m1B[16], m2A[16], m2B[16];
    for(int i=0;i<16;++i){m1A[i]=mA[PERM[i]]; m1B[i]=mB[PERM[i]];}
    half_col(vA,m1A); half_col(vB,m1B);
    int c7c15 = (vA[7]==vB[7] && vA[15]==vB[15]);
    half_diag(vA,m1A); half_diag(vB,m1B);
    int h2=0; for(int i=0;i<8;++i) h2 += __builtin_popcount((vA[i]^vA[i+8])^(vB[i]^vB[i+8]));
    for(int i=0;i<16;++i){m2A[i]=m1A[PERM[i]]; m2B[i]=m1B[PERM[i]];}
    half_col(vA,m2A); half_col(vB,m2B);
    int h25=0; for(int i=0;i<8;++i) h25 += __builtin_popcount((vA[i]^vA[i+8])^(vB[i]^vB[i+8]));
    printf("  [b=%d %uv63B] 2^35 in %.2fs | fast_hw=%d | VERIFY: eq1=%d c7c15=%d 2.0r=%d/256 (hw=%d) 2.5r=%d/256 (hw=%d)\n",
           b_shift, lenA, omp_get_wtime()-t0, best_hw, eq1, c7c15, 256-h2, h2, 256-h25, h25);
    printf("    mA = "); for(int i=0;i<16;++i) printf("%#010x%s", mA[i], i==15?"\n":",");
}

int main(void) {
    init_iv();
    run_b(1); // 61v63B (Δlen = +2)!
    run_b(2); // 59v63B (Δlen = +4)!
    return 0;
}
