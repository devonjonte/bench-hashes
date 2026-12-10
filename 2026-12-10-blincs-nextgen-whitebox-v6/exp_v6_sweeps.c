/*
 * Study V6-2: Pre-registered Next-Gen SLINCS / BLINCS (S1, t < 2^58, #115)
 * Large-Sample White-Box Suite on 64-thread Threadripper (OpenMP C).
 *   - Independent ChaCha20-20 PRNG (seeded strictly from ASCII strings, never BLAKE3).
 *   - Built-in BLAKE3 standard KAT self-test at HR=14 before running.
 *   - Exp V6-A (N = 2^30 = 64 keys x 2^24 pairs/key, 384 masks, Bonferroni):
 *       PRF_S (b=0, m=0, t<2^58: t_lo b0, t_lo b31, t_lo+1 lo, t_lo+1 hi, 2nd-order)
 *       C_1   (b=16, t<2^58, m[0..3]: m[0] b31, m[3] b31)
 *       BinFold (b=32, t<2^58, m[0..7]: m[7] b31)
 *       TriFold (b=48, t<2^58, m[0..11]: m[9] b31, m[11] b31)
 *       QuadFold(b=64, t<2^58, m[0..15]: m[9] b31, m[15] b31)
 *       H_MSG_FIN (b=32, 184-bit D y[0..5], m[7] b31) vs 2-call H_msg (b=64, 184-bit D, m[15] b31)
 *   - Exp V6-B (64 individual fixed keys x 2^24/key, 8 x 65,536-bin G-test):
 *       C_1 (b=16, t<2^58, 12 zero words) 1-step & 3-step w=4 SM-UD
 *   - Exp V6-C (N = 2^28 independent quartets, zero pair reuse):
 *       PRF_S(b=0, m=0, dt_lo b31), BinFold(b=32, m7), TriFold(b=48, m9), QuadFold(b=64, m9)
 */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>

static inline uint32_t rotr32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint32_t rotl32(uint32_t x, int n) { return (x << n) | (x >> (32 - n)); }

static const uint32_t IV[4] = {0x6A09E667u, 0xBB67AE85u, 0x3C6EF372u, 0xA54FF53Au};
static const uint8_t MSG_PERM[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};

/* Independent ChaCha20-20 PRNG */
typedef struct { uint32_t st[16]; uint32_t buf[16]; int pos; } chacha_rng;

static void chacha_refill(chacha_rng *r) {
    uint32_t x[16];
    memcpy(x, r->st, sizeof(x));
    for (int i = 0; i < 10; i++) {
        #define QR(a,b,c,d) x[a]+=x[b]; x[d]=rotl32(x[d]^x[a],16); \
            x[c]+=x[d]; x[b]=rotl32(x[b]^x[c],12); \
            x[a]+=x[b]; x[d]=rotl32(x[d]^x[a],8); \
            x[c]+=x[d]; x[b]=rotl32(x[b]^x[c],7);
        QR(0,4,8,12); QR(1,5,9,13); QR(2,6,10,14); QR(3,7,11,15);
        QR(0,5,10,15); QR(1,6,11,12); QR(2,7,8,13); QR(3,4,9,14);
        #undef QR
    }
    for (int i = 0; i < 16; i++) r->buf[i] = x[i] + r->st[i];
    if (++r->st[12] == 0) r->st[13]++;
    r->pos = 0;
}

static void chacha_seed(chacha_rng *r, const char *tag, uint64_t stream_id) {
    r->st[0] = 0x61707865u; r->st[1] = 0x3320646eu;
    r->st[2] = 0x79622d32u; r->st[3] = 0x6b206574u;
    memset(&r->st[4], 0, 32);
    size_t n = strlen(tag);
    if (n > 32) n = 32;
    memcpy(&r->st[4], tag, n);
    r->st[12] = 0; r->st[13] = 0;
    r->st[14] = (uint32_t)stream_id;
    r->st[15] = (uint32_t)(stream_id >> 32);
    chacha_refill(r);
}

static inline uint32_t rng_u32(chacha_rng *r) {
    if (r->pos >= 16) chacha_refill(r);
    return r->buf[r->pos++];
}

/* Exact BLAKE3 half-round compression (hr in 1..14) */
static inline void b3_compress_hr(const uint32_t h[8], const uint32_t m_in[16],
                                  uint32_t t_lo, uint32_t t_hi, uint32_t blen,
                                  uint32_t flags, int num_hr, uint32_t out[8]) {
    uint32_t v[16], m[16], tmp[16];
    for (int i = 0; i < 8; i++) v[i] = h[i];
    v[8] = IV[0]; v[9] = IV[1]; v[10] = IV[2]; v[11] = IV[3];
    v[12] = t_lo; v[13] = t_hi; v[14] = blen; v[15] = flags;
    memcpy(m, m_in, sizeof(m));

    #define G(a,b,c,d,mx,my) do { \
        v[a] = v[a] + v[b] + (mx); v[d] = rotr32(v[d] ^ v[a], 16); \
        v[c] = v[c] + v[d];        v[b] = rotr32(v[b] ^ v[c], 12); \
        v[a] = v[a] + v[b] + (my); v[d] = rotr32(v[d] ^ v[a], 8);  \
        v[c] = v[c] + v[d];        v[b] = rotr32(v[b] ^ v[c], 7);  \
    } while (0)

    for (int hr = 0; hr < num_hr; hr++) {
        if ((hr & 1) == 0) {
            G(0,4, 8,12, m[0],m[1]); G(1,5, 9,13, m[2],m[3]);
            G(2,6,10,14, m[4],m[5]); G(3,7,11,15, m[6],m[7]);
        } else {
            G(0,5,10,15, m[8], m[9]);  G(1,6,11,12, m[10],m[11]);
            G(2,7, 8,13, m[12],m[13]); G(3,4, 9,14, m[14],m[15]);
            if (hr + 1 < num_hr) {
                for (int i = 0; i < 16; i++) tmp[i] = m[MSG_PERM[i]];
                memcpy(m, tmp, sizeof(m));
            }
        }
    }
    #undef G
    for (int i = 0; i < 8; i++) out[i] = v[i] ^ v[i + 8];
}

/* Official BLAKE3 empty-message keyed-hash KAT sanity check */
static void self_test(void) {
    /* BLAKE3_keyed(key=00..1f, msg="") from BLINCS_SPEC Table 10 (|M|=0):
       73492b19995d71cdb1e9d74decc09809... */
    uint32_t k[8], m[16] = {0}, out[8];
    uint8_t kb[32];
    for (int i = 0; i < 32; i++) kb[i] = (uint8_t)i;
    memcpy(k, kb, 32);
    b3_compress_hr(k, m, 0, 0, 0, 27, 14, out);
    if (out[0] != 0x192b4973u || out[1] != 0xcd715d99u) {
        fprintf(stderr, "SELF-TEST FAIL: got %08x %08x\n", out[0], out[1]);
        exit(1);
    }
    printf("[SELF-TEST] BLAKE3 keyed_hash (b=0, m=0, HR=14) KAT: PASS\n");
}

static inline void accum_384_masks(const uint32_t d[6], int out184, int64_t cnt[384]) {
    /* 128 single-bit (from y[0..3] or 184-bit strided), 128 adj 2-bit, 128 cross-word 2-bit */
    if (!out184) {
        for (int w = 0; w < 4; w++) {
            uint32_t x = d[w], x2 = x ^ (x >> 1);
            uint32_t xc = x ^ d[(w + 1) & 3];
            for (int b = 0; b < 32; b++) {
                cnt[w*32 + b]       += ((x  >> b) & 1u);
                cnt[128 + w*32 + b] += ((x2 >> b) & 1u);
                cnt[256 + w*32 + b] += ((xc >> b) & 1u);
            }
        }
    } else {
        /* 184-bit D across y[0..4] (160 b) + low 24 b of y[5]: sample all 184 1-bit + 200 2-bit = 384 masks */
        for (int b = 0; b < 184; b++) {
            cnt[b] += ((d[b >> 5] >> (b & 31)) & 1u);
        }
        for (int b = 0; b < 183; b++) {
            uint32_t u = (d[b >> 5] >> (b & 31)) & 1u;
            uint32_t v = (d[(b+1) >> 5] >> ((b+1) & 31)) & 1u;
            cnt[184 + b] += (u ^ v);
        }
        for (int b = 0; b < 17; b++) {
            uint32_t u = (d[0] >> b) & 1u;
            uint32_t v = (d[5] >> b) & 1u;
            cnt[367 + b] += (u ^ v);
        }
    }
}

typedef struct { const char *name; int kind; uint32_t blen; int out184; } dl_case;

static void run_exp_v6_dl(void) {
    /* 14 pre-registered next-gen S1 regimes x 7 HRs x 384 masks = 37,632 hypotheses (Bonferroni z_crit=5.562) */
    const dl_case cases[14] = {
        {"PRF_S(b=0,m=0)  tlo_b0",     0,  0, 0},
        {"PRF_S(b=0,m=0)  tlo_b31",    1,  0, 0},
        {"PRF_S(b=0,m=0)  tlo+1_lo",   2,  0, 0},
        {"PRF_S(b=0,m=0)  tlo+1_hi",   3,  0, 0},
        {"PRF_S(b=0,m=0)  2ndOrd_t",   4,  0, 0},
        {"C1(b=16,t<2^58) m0_b31",     5, 16, 0},
        {"C1(b=16,t<2^58) m3_b31",     6, 16, 0},
        {"BinFold(b=32,t) m7_b31",     7, 32, 0},
        {"TriFold(b=48,t) m9_b31",     8, 48, 0},
        {"TriFold(b=48,t) m11_b31",    9, 48, 0},
        {"QuadFold(b=64,t)m9_b31",    10, 64, 0},
        {"QuadFold(b=64,t)m15_b31",   11, 64, 0},
        {"H_MSG_FIN(32B)  m7_184b",   12, 32, 1},
        {"2call_Hmsg(64B) m15_184b",  13, 64, 1},
    };
    const int hrs[7] = {3, 4, 5, 6, 7, 8, 14};
    const int NKEYS = 64;
    const uint64_t PER_KEY = 1ULL << 24; /* N = 64 * 2^24 = 2^30 */
    const double N_TOT = (double)NKEYS * (double)PER_KEY;
    const double Z_CRIT = 5.562;

    printf("\n====================================================================================================\n");
    printf("EXP V6-A: Next-Gen S1 (t < 2^58) Multi-Bit DL Sweep (N = 2^30, 64 keys, M = 37,632, z_crit = 5.562)\n");
    printf("====================================================================================================\n");
    printf("%-26s | HR | max|c_pool|  z_pool | med|c_K|  max|c_K| | verdict\n", "Case");

    for (int ci = 0; ci < 14; ci++) {
        for (int hi = 0; hi < 7; hi++) {
            int hr = hrs[hi];
            int64_t pool[384] = {0};
            double key_max[64] = {0};
            #pragma omp parallel for schedule(static)
            for (int k = 0; k < NKEYS; k++) {
                chacha_rng rng;
                chacha_seed(&rng, "BLINCS_V6_DL_2026", ((uint64_t)ci << 16) | ((uint64_t)hr << 8) | (uint64_t)k);
                uint32_t key[8];
                for (int i = 0; i < 8; i++) key[i] = rng_u32(&rng);
                uint32_t t_lo_fix = rng_u32(&rng), t_hi_fix = rng_u32(&rng) & 0x01FFFFFFu; /* < 2^57 */
                int64_t lcnt[384] = {0};
                for (uint64_t p = 0; p < PER_KEY; p++) {
                    uint32_t m1[16] = {0}, m2[16] = {0}, y1[8], y2[8], y3[8], y4[8], d[6];
                    uint32_t tl1 = t_lo_fix, th1 = t_hi_fix, tl2 = t_lo_fix, th2 = t_hi_fix;
                    int kd = cases[ci].kind;
                    if (kd <= 4) {
                        tl1 = rng_u32(&rng); th1 = rng_u32(&rng) & 0x01FFFFFFu;
                        tl2 = tl1; th2 = th1;
                        if (kd == 0) tl2 ^= 1u;
                        else if (kd == 1) tl2 ^= 0x80000000u;
                        else if (kd == 2 || kd == 3) { tl2 = tl1 + 1u; if (tl2 == 0) th2 = (th1 + 1u) & 0x01FFFFFFu; }
                    } else {
                        int nwords = (int)(cases[ci].blen / 4);
                        for (int w = 0; w < nwords; w++) m1[w] = m2[w] = rng_u32(&rng);
                        if (kd == 5) m2[0] ^= 0x80000000u;
                        else if (kd == 6) m2[3] ^= 0x80000000u;
                        else if (kd == 7 || kd == 12) m2[7] ^= 0x80000000u;
                        else if (kd == 8 || kd == 10) m2[9] ^= 0x80000000u;
                        else if (kd == 9) m2[11] ^= 0x80000000u;
                        else if (kd == 11 || kd == 13) m2[15] ^= 0x80000000u;
                    }
                    b3_compress_hr(key, m1, tl1, th1, cases[ci].blen, 27, hr, y1);
                    if (kd == 4) {
                        b3_compress_hr(key, m1, tl1+1u, th1, 0, 27, hr, y2);
                        b3_compress_hr(key, m1, tl1+2u, th1, 0, 27, hr, y3);
                        b3_compress_hr(key, m1, tl1+3u, th1, 0, 27, hr, y4);
                        for (int w = 0; w < 4; w++) d[w] = y1[w] ^ y2[w] ^ y3[w] ^ y4[w];
                    } else {
                        b3_compress_hr(key, m2, tl2, th2, cases[ci].blen, 27, hr, y2);
                        if (kd == 3) { for (int w = 0; w < 4; w++) d[w] = y1[w+4] ^ y2[w+4]; }
                        else { for (int w = 0; w < 6; w++) d[w] = y1[w] ^ y2[w]; }
                    }
                    accum_384_masks(d, cases[ci].out184, lcnt);
                }
                double km = 0.0;
                for (int j = 0; j < 384; j++) {
                    double c = fabs(2.0 * ((double)lcnt[j] / (double)PER_KEY) - 1.0);
                    if (c > km) km = c;
                }
                key_max[k] = km;
                #pragma omp critical
                { for (int j = 0; j < 384; j++) pool[j] += lcnt[j]; }
            }
            double best_c = 0.0;
            for (int j = 0; j < 384; j++) {
                double c = fabs(2.0 * ((double)pool[j] / N_TOT) - 1.0);
                if (c > best_c) best_c = c;
            }
            double z = best_c * sqrt(N_TOT);
            /* sort key_max for median/max */
            for (int a = 0; a < NKEYS; a++)
                for (int b = a+1; b < NKEYS; b++)
                    if (key_max[b] < key_max[a]) { double t=key_max[a]; key_max[a]=key_max[b]; key_max[b]=t; }
            printf("%-26s | %2d | %10.2e %7.2f | %8.2e %8.2e | %s\n",
                   cases[ci].name, hr, best_c, z, 0.5*(key_max[31]+key_max[32]), key_max[63],
                   (z >= Z_CRIT) ? "SIGNAL" : "noise");
            fflush(stdout);
        }
    }
}

static void run_exp_v6_smud(void) {
    printf("\n====================================================================================================\n");
    printf("EXP V6-B: Individual Fixed-Key SM-UD on Next-Gen C_1 (b=16, t<2^58, 12 zero words, 64 keys x 2^24)\n");
    printf("====================================================================================================\n");
    const int hrs[6] = {1, 2, 3, 4, 5, 14};
    for (int mode = 0; mode < 2; mode++) {
        for (int hi = 0; hi < 6; hi++) {
            int hr = hrs[hi];
            int over5 = 0;
            double max_z = -1e9;
            #pragma omp parallel for reduction(+:over5) reduction(max:max_z)
            for (int k = 0; k < 64; k++) {
                chacha_rng rng;
                chacha_seed(&rng, "BLINCS_V6_SMUD", ((uint64_t)mode << 16) | ((uint64_t)hr << 8) | (uint64_t)k);
                uint32_t key[8];
                for (int i = 0; i < 8; i++) key[i] = rng_u32(&rng);
                uint32_t tl = rng_u32(&rng), th = rng_u32(&rng) & 0x01FFFFFFu;
                uint32_t *hist = (uint32_t *)calloc(8ULL * 65536ULL, sizeof(uint32_t));
                for (uint64_t i = 0; i < (1ULL << 24); i++) {
                    uint32_t m[16] = {0}, y[8];
                    m[0]=rng_u32(&rng); m[1]=rng_u32(&rng); m[2]=rng_u32(&rng); m[3]=rng_u32(&rng);
                    b3_compress_hr(key, m, tl, th, 16, 27, hr, y);
                    if (mode == 1) {
                        m[0]=y[0]; m[1]=y[1]; m[2]=y[2]; m[3]=y[3];
                        b3_compress_hr(key, m, tl+1u, th, 16, 27, hr, y);
                        m[0]=y[0]; m[1]=y[1]; m[2]=y[2]; m[3]=y[3];
                        b3_compress_hr(key, m, tl+2u, th, 16, 27, hr, y);
                    }
                    for (int s = 0; s < 4; s++) {
                        hist[(2*s  )*65536ULL + (y[s] & 0xFFFFu)]++;
                        hist[(2*s+1)*65536ULL + (y[s] >> 16)]++;
                    }
                }
                double kmz = -1e9;
                for (int sl = 0; sl < 8; sl++) {
                    double g = 0.0;
                    for (int b = 0; b < 65536; b++) {
                        uint32_t c = hist[sl*65536ULL + b];
                        if (c > 0) g += 2.0 * (double)c * log((double)c / 256.0);
                    }
                    double zs = (g - 65535.0) / sqrt(2.0 * 65535.0);
                    if (zs > kmz) kmz = zs;
                }
                free(hist);
                if (kmz > 5.0) over5++;
                if (kmz > max_z) max_z = kmz;
            }
            printf("  C1_b16_%s | HR=%2d | keys>5sigma=%2d/64 | max_key_G_z=%+9.2f\n",
                   mode == 0 ? "1step" : "3step", hr, over5, max_z);
            fflush(stdout);
        }
    }
}

static void run_exp_v6_boom(void) {
    printf("\n====================================================================================================\n");
    printf("EXP V6-C: Next-Gen S1 Independent-Quartet Boomerang (N = 2^28 quartets, 16-b return E=4096, sig=64)\n");
    printf("====================================================================================================\n");
    const char *names[5] = {
        "PRF_S(b=0,m=0)  dtlo_b31",
        "BinFold(b=32,t) dm7_b31",
        "TriFold(b=48,t) dm9_b31",
        "QuadFold(b=64,t)dm9_b31",
        "2call_Hmsg(64B) dm15_b31",
    };
    const uint32_t blens[5] = {0, 32, 48, 64, 64};
    const int hrs[6] = {2, 3, 4, 5, 6, 14};
    for (int ci = 0; ci < 5; ci++) {
        for (int hi = 0; hi < 6; hi++) {
            int hr = hrs[hi];
            uint64_t hits = 0;
            #pragma omp parallel for reduction(+:hits)
            for (int tid = 0; tid < 64; tid++) {
                chacha_rng rng;
                chacha_seed(&rng, "BLINCS_V6_BOOM", ((uint64_t)ci << 16) | ((uint64_t)hr << 8) | (uint64_t)tid);
                uint32_t key[8];
                for (int i = 0; i < 8; i++) key[i] = rng_u32(&rng);
                uint32_t tl = rng_u32(&rng), th = rng_u32(&rng) & 0x01FFFFFFu;
                for (uint64_t q = 0; q < (1ULL << 22); q++) { /* 64 * 2^22 = 2^28 */
                    uint32_t m1[16]={0}, m2[16]={0}, m3[16]={0}, m4[16]={0}, y1[8], y2[8], y3[8], y4[8];
                    uint32_t t1=tl, t2=tl, t3=tl, t4=tl, h1=th, h3=th;
                    if (ci == 0) {
                        t1 = rng_u32(&rng); h1 = rng_u32(&rng) & 0x01FFFFFFu; t2 = t1 ^ 0x80000000u;
                        t3 = rng_u32(&rng); h3 = rng_u32(&rng) & 0x01FFFFFFu; t4 = t3 ^ 0x80000000u;
                    } else {
                        int nw = (int)(blens[ci]/4);
                        for (int w = 0; w < nw; w++) { m1[w]=m2[w]=rng_u32(&rng); m3[w]=m4[w]=rng_u32(&rng); }
                        int dw = (ci==1) ? 7 : (ci==4 ? 15 : 9);
                        m2[dw] ^= 0x80000000u; m4[dw] ^= 0x80000000u;
                    }
                    b3_compress_hr(key, m1, t1, h1, blens[ci], 27, hr, y1);
                    b3_compress_hr(key, m2, t2, h1, blens[ci], 27, hr, y2);
                    b3_compress_hr(key, m3, t3, h3, blens[ci], 27, hr, y3);
                    b3_compress_hr(key, m4, t4, h3, blens[ci], 27, hr, y4);
                    if (((y1[0] ^ y2[0]) & 0xFFFFu) == ((y3[0] ^ y4[0]) & 0xFFFFu)) hits++;
                }
            }
            double z = ((double)hits - 4096.0) / 64.0;
            printf("  %-24s | HR=%2d | hits=%10llu (z=%+10.2f) | %s\n",
                   names[ci], hr, (unsigned long long)hits, z, (fabs(z) >= 5.0) ? "SIGNAL" : "noise");
            fflush(stdout);
        }
    }
}

int main(void) {
    printf("Next-Gen SLINCS/BLINCS (S1, t < 2^58) White-Box Suite — Threads: %d\n", omp_get_max_threads());
    self_test();
    run_exp_v6_dl();
    run_exp_v6_smud();
    run_exp_v6_boom();
    printf("\nALL EXP V6 SWEEPS COMPLETED CLEANLY.\n");
    return 0;
}
