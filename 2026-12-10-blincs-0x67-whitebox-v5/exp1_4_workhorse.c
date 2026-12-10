/*
 * BLINCS (SLINCS-128[BLAKE3], PID = 0x67) — Pre-Registered White-Box Cryptanalysis Suite
 * Experiments 1A (N = 2^30 DL across 64 keys), 1B (N = 2^30 Known-Key SM-UD & w=4 chains),
 * 1C (N = 2^28 Independent-Quartet Amplified Boomerang/Rectangle),
 * 4A (Sequential PRF_S pair++ arithmetic carry-ripple & 10-bit FORS idx cubes),
 * 4B (Multi-block h_1 intra-chunk cancellation & 2-chunk PARENT fold vs single-block C_2).
 *
 * Half-round (HR) convention:
 *   1 full BLAKE3 round = 2 half-rounds (even HR = 4 column G calls; odd HR = 4 diagonal G calls
 *   followed by message-word permutation sigma). Full 7-round BLAKE3 = HR 14 (0..13), with
 *   standard final fold y[i] = s[i] ^ s[i+8] (128-bit output = y[0..3]; 256-bit = y[0..7]).
 *
 * Independent PRNG: ChaCha20-20 seeded strictly from ASCII "BLINCS-0x67-EXP-V5-2026"
 * (BLAKE3 is NEVER used to generate its own test inputs).
 *
 * Compile: gcc -O3 -march=native -fopenmp exp1_4_workhorse.c -lm -o exp1_4_workhorse
 */

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>

static const uint32_t IV[8] = {
    0x6A09E667u, 0xBB67AE85u, 0x3C6EF372u, 0xA54FF53Au,
    0x510E527Fu, 0x9B05688Cu, 0x1F83D9ABu, 0x5BE0CD19u
};
static const int PERM[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};

static inline uint32_t rotr32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint32_t rotl32(uint32_t x, int n) { return (x << n) | (x >> (32 - n)); }

/* ---- Independent ChaCha20-20 PRNG (deterministic per stream_id) ---- */
typedef struct {
    uint32_t st[16];
    uint32_t buf[16];
    int pos;
} chacha_rng;

static inline void chacha_qr(uint32_t x[16], int a, int b, int c, int d) {
    x[a] += x[b]; x[d] = rotl32(x[d] ^ x[a], 16);
    x[c] += x[d]; x[b] = rotl32(x[b] ^ x[c], 12);
    x[a] += x[b]; x[d] = rotl32(x[d] ^ x[a],  8);
    x[c] += x[d]; x[b] = rotl32(x[b] ^ x[c],  7);
}

static void chacha_init(chacha_rng *r, uint64_t domain_id, uint64_t stream_id) {
    /* Constant key from ASCII "BLINCS-0x67-EXP-V5-2026-CHACHA20" (32 bytes) */
    const char *k = "BLINCS-0x67-EXP-V5-2026-CHACHA20";
    r->st[0] = 0x61707865u; r->st[1] = 0x3320646eu;
    r->st[2] = 0x79622d32u; r->st[3] = 0x6b206574u;
    for (int i = 0; i < 8; i++) {
        uint32_t w;
        memcpy(&w, k + 4 * i, 4);
        r->st[4 + i] = w;
    }
    r->st[12] = 0;
    r->st[13] = (uint32_t)(domain_id & 0xFFFFFFFFu);
    r->st[14] = (uint32_t)(stream_id & 0xFFFFFFFFu);
    r->st[15] = (uint32_t)(stream_id >> 32);
    r->pos = 16;
}

static inline uint32_t chacha_u32(chacha_rng *r) {
    if (r->pos >= 16) {
        uint32_t x[16];
        memcpy(x, r->st, 64);
        for (int i = 0; i < 10; i++) {
            chacha_qr(x, 0,4, 8,12); chacha_qr(x, 1,5, 9,13);
            chacha_qr(x, 2,6,10,14); chacha_qr(x, 3,7,11,15);
            chacha_qr(x, 0,5,10,15); chacha_qr(x, 1,6,11,12);
            chacha_qr(x, 2,7, 8,13); chacha_qr(x, 3,4, 9,14);
        }
        for (int i = 0; i < 16; i++) r->buf[i] = x[i] + r->st[i];
        r->st[12]++;
        if (r->st[12] == 0) r->st[13]++;
        r->pos = 0;
    }
    return r->buf[r->pos++];
}

/* ---- Exact BLAKE3 compression at arbitrary half-round count r_half in 1..14 ---- */
static inline void G(uint32_t s[16], int a, int b, int c, int d, uint32_t mx, uint32_t my) {
    s[a] = s[a] + s[b] + mx;
    s[d] = rotr32(s[d] ^ s[a], 16);
    s[c] = s[c] + s[d];
    s[b] = rotr32(s[b] ^ s[c], 12);
    s[a] = s[a] + s[b] + my;
    s[d] = rotr32(s[d] ^ s[a], 8);
    s[c] = s[c] + s[d];
    s[b] = rotr32(s[b] ^ s[c], 7);
}

static inline void blake3_compress_hr(
    const uint32_t cv[8], const uint32_t msg_in[16],
    uint64_t counter, uint32_t blen, uint32_t flags,
    int r_half, uint32_t out8[8]
) {
    uint32_t s[16] = {
        cv[0], cv[1], cv[2], cv[3], cv[4], cv[5], cv[6], cv[7],
        IV[0], IV[1], IV[2], IV[3],
        (uint32_t)counter, (uint32_t)(counter >> 32), blen, flags
    };
    uint32_t m[16], tmp[16];
    for (int i = 0; i < 16; i++) m[i] = msg_in[i];
    for (int hr = 0; hr < r_half; hr++) {
        if ((hr & 1) == 0) {
            G(s, 0, 4,  8, 12, m[0], m[1]);
            G(s, 1, 5,  9, 13, m[2], m[3]);
            G(s, 2, 6, 10, 14, m[4], m[5]);
            G(s, 3, 7, 11, 15, m[6], m[7]);
        } else {
            G(s, 0, 5, 10, 15, m[8],  m[9]);
            G(s, 1, 6, 11, 12, m[10], m[11]);
            G(s, 2, 7,  8, 13, m[12], m[13]);
            G(s, 3, 4,  9, 14, m[14], m[15]);
            if (hr + 1 < r_half) {
                for (int i = 0; i < 16; i++) tmp[i] = m[PERM[i]];
                for (int i = 0; i < 16; i++) m[i] = tmp[i];
            }
        }
    }
    for (int i = 0; i < 8; i++) out8[i] = s[i] ^ s[i + 8];
}

/* ---- KAT self-test against BLINCS_SPEC Table 14 (0x0, 0x5, 0x6) ---- */
static void kat_selftest(void) {
    uint32_t kdom[8];
    for (int i = 0; i < 8; i++) {
        uint8_t b[4] = {(uint8_t)(4*i), (uint8_t)(4*i+1), (uint8_t)(4*i+2), (uint8_t)(4*i+3)};
        memcpy(&kdom[i], b, 4);
    }
    uint32_t m[16] = {0}, out[8];
    /* 0x0 SK_PRF: A = 0x6700000000000000 -> expected 653c6e3f... */
    m[0] = 0x00000000u; m[1] = 0x67000000u;
    blake3_compress_hr(kdom, m, 0, 8, 27u, 14, out);
    uint8_t ob[32]; memcpy(ob, out, 32);
    if (ob[0] != 0x65 || ob[1] != 0x3c || ob[2] != 0x6e || ob[3] != 0x3f || ob[31] != 0x9a) {
        fprintf(stderr, "KAT 0x0 FAILED: %02x%02x%02x%02x..%02x\n", ob[0], ob[1], ob[2], ob[3], ob[31]);
        exit(1);
    }
    /* 0x5 FORS_LEAF: B16 = 10..1f, A = 0x6751234567895356 -> expected 4e291b8e... */
    memset(m, 0, sizeof(m));
    for (int i = 0; i < 4; i++) {
        uint8_t b[4] = {(uint8_t)(0x10+4*i), (uint8_t)(0x11+4*i), (uint8_t)(0x12+4*i), (uint8_t)(0x13+4*i)};
        memcpy(&m[i], b, 4);
    }
    m[4] = 0x67895356u; m[5] = 0x67512345u;
    blake3_compress_hr(kdom, m, 0, 24, 27u, 14, out);
    memcpy(ob, out, 32);
    if (ob[0] != 0x4e || ob[1] != 0x29 || ob[2] != 0x1b || ob[3] != 0x8e || ob[15] != 0xd5) {
        fprintf(stderr, "KAT 0x5 FAILED: %02x%02x%02x%02x..%02x\n", ob[0], ob[1], ob[2], ob[3], ob[15]);
        exit(1);
    }
    /* 0x6 FORS_NODE: B32 = 20..3f, A = 0x67612345678951ab -> expected ef1c3b05... */
    memset(m, 0, sizeof(m));
    for (int i = 0; i < 8; i++) {
        uint8_t b[4] = {(uint8_t)(0x20+4*i), (uint8_t)(0x21+4*i), (uint8_t)(0x22+4*i), (uint8_t)(0x23+4*i)};
        memcpy(&m[i], b, 4);
    }
    m[8] = 0x678951abu; m[9] = 0x67612345u;
    blake3_compress_hr(kdom, m, 0, 40, 27u, 14, out);
    memcpy(ob, out, 32);
    if (ob[0] != 0xef || ob[1] != 0x1c || ob[2] != 0x3b || ob[3] != 0x05 || ob[15] != 0x3d) {
        fprintf(stderr, "KAT 0x6 FAILED\n");
        exit(1);
    }
    printf("[SELF-TEST] Official BLINCS-0x67 KATs (0x0, 0x5, 0x6 at HR=14): PASS\n\n");
}

/* Helpers for sorting doubles */
static int cmp_dbl(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

/* ============================================================================
 * EXP 1A & 4A: N = 2^30 (64 random keys x 2^24 pairs each) Multi-Bit DL Sweep
 * + Exact arithmetic pair++ (Delta_{Z_{2^32}} = +1) carry-ripple test on PRF_S
 * Masks per diff (384 total):
 *   0..127:   single output bit j of y[0..3]
 *   128..255: adjacent 2-bit parity bit[j] ^ bit[(j+1)%128]
 *   256..383: cross-word 2-bit parity y[w][b] ^ y[w^2][b] (w in 0..1, b in 0..31) & y[w][b]^y[w^1][b]
 * ============================================================================ */
typedef struct {
    const char *name;
    int first_act;      /* first active data word */
    int n_act;          /* number of active data words */
    int addr_pos;       /* index of 2-word addr_8 (-1 if none) */
    uint32_t blen;
    int diff_word;
    int diff_mode;      /* 0=XOR bit31, 1=XOR bit0, 2=ARITH +1 on diff_word (pair++), 3=2nd-order XOR c..c+3 */
    int use_upper_half; /* 0=y[0..3], 1=y[4..7] */
} dl_case;

static void run_exp1a_and_4a(uint64_t seed_domain, int n_keys, uint64_t pairs_per_key) {
    const dl_case cases[] = {
        {"PRF_S(0x4,b=8)  XOR_m0_b0 ",  0,  2, -1,  8, 0, 1, 0},
        {"PRF_S(0x4,b=8)  XOR_m0_b31",  0,  2, -1,  8, 0, 0, 0},
        {"PRF_S(0x4,b=8)  ADD+1_lo  ",  0,  2, -1,  8, 0, 2, 0},
        {"PRF_S(0x4,b=8)  ADD+1_hi  ",  0,  2, -1,  8, 0, 2, 1},
        {"PRF_S(0x4,b=8)  2ndOrd_c+3",  0,  2, -1,  8, 0, 3, 0},
        {"C1_0x9(b=24)    XOR_m0_b31",  0,  4,  4, 24, 0, 0, 0},
        {"C1_0x9(b=24)    XOR_m3_b31",  0,  4,  4, 24, 3, 0, 0},
        {"C1_0x9(b=24)    XOR_m0_b0 ",  0,  4,  4, 24, 0, 1, 0},
        {"C2_d||a(b=40)   XOR_m0_b31",  0,  8,  8, 40, 0, 0, 0},
        {"C2_d||a(b=40)   XOR_m7_b31",  0,  8,  8, 40, 7, 0, 0},
        {"C2_a||d(m[2..9])XOR_m8_b31",  2,  8,  0, 40, 8, 0, 0},
        {"C2_a||d(m[2..9])XOR_m9_b31",  2,  8,  0, 40, 9, 0, 0},
        {"h1_64B(m[0..15])XOR_m9_b31",  0, 16, -1, 64, 9, 0, 0},
        {"h1_64B(m[0..15])XOR_m15b31",  0, 16, -1, 64,15, 0, 0},
    };
    const int n_cases = (int)(sizeof(cases) / sizeof(cases[0]));
    const int hrs[] = {3, 4, 5, 6, 7, 8, 14};
    const int n_hrs = (int)(sizeof(hrs) / sizeof(hrs[0]));
    const uint64_t N_tot = (uint64_t)n_keys * pairs_per_key;
    const int n_masks = 384;
    const double M_hyp = (double)n_cases * n_hrs * n_masks;
    /* Bonferroni alpha=1e-3 two-sided z_crit via rational approx of Phi^{-1}(1 - alpha/(2M)) */
    double p_tail = 1e-3 / (2.0 * M_hyp);
    double t = sqrt(-2.0 * log(p_tail));
    double z_crit = t - (2.515517 + 0.802853*t + 0.010328*t*t) / (1.0 + 1.432788*t + 0.189269*t*t + 0.001308*t*t*t);
    double c_floor = z_crit / sqrt((double)N_tot);

    printf("====================================================================================================\n");
    printf("EXP 1A + 4A: Multi-Bit DL & Sequential pair++ Carry-Ripple Sweep (N = 2^%.0f = %llu pairs/point)\n",
           log2((double)N_tot), (unsigned long long)N_tot);
    printf("  Keys = %d x %llu pairs/key | Masks = %d/point | Total hypotheses M = %.0f\n",
           n_keys, (unsigned long long)pairs_per_key, n_masks, M_hyp);
    printf("  Pre-registered Bonferroni (alpha=1e-3): z_crit = %.3f | pooled |c| floor = %.3e (2^%.2f)\n",
           z_crit, c_floor, log2(c_floor));
    printf("====================================================================================================\n");
    printf("%-28s | HR | max|c_pool|  z_pool | best_mask | med|c_K|  rms|c_K|  max|c_K| | verdict\n", "Case");
    printf("-----------------------------+----+---------------------+-----------+-----------------------------+--------\n");

    for (int ci = 0; ci < n_cases; ci++) {
        const dl_case *dc = &cases[ci];
        for (int hi = 0; hi < n_hrs; hi++) {
            int hr = hrs[hi];
            /* Per-key counts: [n_keys][384] */
            int64_t *per_key = (int64_t *)calloc((size_t)n_keys * n_masks, sizeof(int64_t));
            if (!per_key) { fprintf(stderr, "OOM\n"); exit(1); }

            #pragma omp parallel for schedule(dynamic, 1)
            for (int k = 0; k < n_keys; k++) {
                chacha_rng rng;
                chacha_init(&rng, seed_domain + (uint64_t)(ci * 16 + hi), (uint64_t)k);
                uint32_t key[8];
                for (int i = 0; i < 8; i++) key[i] = chacha_u32(&rng);
                uint32_t addr[2] = { chacha_u32(&rng), (chacha_u32(&rng) & 0x000FFFFFu) | 0x67900000u };
                if (dc->blen == 8) addr[1] = (addr[1] & 0x000FFFFFu) | 0x67400000u;

                int64_t *cnt = per_key + (size_t)k * n_masks;
                uint32_t m1[16] = {0}, m2[16] = {0};
                if (dc->addr_pos >= 0) {
                    m1[dc->addr_pos]     = addr[0]; m1[dc->addr_pos + 1] = addr[1];
                    m2[dc->addr_pos]     = addr[0]; m2[dc->addr_pos + 1] = addr[1];
                }
                int base_out = dc->use_upper_half ? 4 : 0;

                for (uint64_t s = 0; s < pairs_per_key; s++) {
                    for (int j = 0; j < dc->n_act; j++) {
                        uint32_t v = chacha_u32(&rng);
                        m1[dc->first_act + j] = v;
                        m2[dc->first_act + j] = v;
                    }
                    if (dc->blen == 8) {
                        /* Keep PID=0x67 and dom=0x4 in high 12 bits of m[1] */
                        m1[1] = (m1[1] & 0x000FFFFFu) | 0x67400000u;
                        m2[1] = m1[1];
                    }

                    uint32_t o1[8], o2[8], d[4];
                    if (dc->diff_mode == 0) {
                        m2[dc->diff_word] ^= 0x80000000u;
                        blake3_compress_hr(key, m1, 0, dc->blen, 27u, hr, o1);
                        blake3_compress_hr(key, m2, 0, dc->blen, 27u, hr, o2);
                        for (int i = 0; i < 4; i++) d[i] = o1[base_out + i] ^ o2[base_out + i];
                    } else if (dc->diff_mode == 1) {
                        m2[dc->diff_word] ^= 0x00000001u;
                        blake3_compress_hr(key, m1, 0, dc->blen, 27u, hr, o1);
                        blake3_compress_hr(key, m2, 0, dc->blen, 27u, hr, o2);
                        for (int i = 0; i < 4; i++) d[i] = o1[base_out + i] ^ o2[base_out + i];
                    } else if (dc->diff_mode == 2) {
                        m2[dc->diff_word] = m1[dc->diff_word] + 1u;
                        blake3_compress_hr(key, m1, 0, dc->blen, 27u, hr, o1);
                        blake3_compress_hr(key, m2, 0, dc->blen, 27u, hr, o2);
                        for (int i = 0; i < 4; i++) d[i] = o1[base_out + i] ^ o2[base_out + i];
                    } else {
                        /* 2nd-order XOR: f(c) ^ f(c+1) ^ f(c+2) ^ f(c+3) */
                        uint32_t o3[8], o4[8];
                        uint32_t c0 = m1[dc->diff_word];
                        blake3_compress_hr(key, m1, 0, dc->blen, 27u, hr, o1);
                        m2[dc->diff_word] = c0 + 1u;
                        blake3_compress_hr(key, m2, 0, dc->blen, 27u, hr, o2);
                        m2[dc->diff_word] = c0 + 2u;
                        blake3_compress_hr(key, m2, 0, dc->blen, 27u, hr, o3);
                        m2[dc->diff_word] = c0 + 3u;
                        blake3_compress_hr(key, m2, 0, dc->blen, 27u, hr, o4);
                        for (int i = 0; i < 4; i++) d[i] = o1[i] ^ o2[i] ^ o3[i] ^ o4[i];
                    }

                    /* Accumulate 128 single-bit + 128 adj-2-bit + 128 cross-word-2-bit masks */
                    uint32_t adj[4];
                    adj[0] = d[0] ^ ((d[0] >> 1) | (d[1] << 31));
                    adj[1] = d[1] ^ ((d[1] >> 1) | (d[2] << 31));
                    adj[2] = d[2] ^ ((d[2] >> 1) | (d[3] << 31));
                    adj[3] = d[3] ^ ((d[3] >> 1) | (d[0] << 31));
                    uint32_t cw[4];
                    cw[0] = d[0] ^ d[2];
                    cw[1] = d[1] ^ d[3];
                    cw[2] = d[0] ^ d[1];
                    cw[3] = d[2] ^ d[3];

                    for (int w = 0; w < 4; w++) {
                        uint32_t v0 = d[w], v1 = adj[w], v2 = cw[w];
                        int off = 32 * w;
                        for (int b = 0; b < 32; b++) {
                            cnt[off + b]       += (v0 >> b) & 1u;
                            cnt[128 + off + b] += (v1 >> b) & 1u;
                            cnt[256 + off + b] += (v2 >> b) & 1u;
                        }
                    }
                }
            }

            /* Aggregate across 64 keys */
            double best_c = -1.0;
            int best_m = 0;
            for (int mi = 0; mi < n_masks; mi++) {
                int64_t tot = 0;
                for (int k = 0; k < n_keys; k++) tot += per_key[(size_t)k * n_masks + mi];
                double c = fabs(2.0 * ((double)tot / (double)N_tot) - 1.0);
                if (c > best_c) { best_c = c; best_m = mi; }
            }
            double z_pool = best_c * sqrt((double)N_tot);

            /* Per-key dispersion on best_m */
            double kc[256], sum_sq = 0.0, max_k = 0.0;
            for (int k = 0; k < n_keys; k++) {
                double ck = fabs(2.0 * ((double)per_key[(size_t)k * n_masks + best_m] / (double)pairs_per_key) - 1.0);
                kc[k] = ck;
                sum_sq += ck * ck;
                if (ck > max_k) max_k = ck;
            }
            qsort(kc, (size_t)n_keys, sizeof(double), cmp_dbl);
            double med_k = 0.5 * (kc[n_keys/2 - 1] + kc[n_keys/2]);
            double rms_k = sqrt(sum_sq / (double)n_keys);
            const char *mtype = (best_m < 128) ? "1b" : (best_m < 256 ? "2bA" : "2bX");
            int midx = best_m % 128;
            const char *verd = (z_pool >= z_crit) ? "SIGNAL" : "noise ";
            printf("%-28s | %2d | %9.2e %6.2f | %3s:%3d   | %8.2e %8.2e %8.2e | %s\n",
                   dc->name, hr, best_c, z_pool, mtype, midx, med_k, rms_k, max_k, verd);
            fflush(stdout);
            free(per_key);
        }
    }
    printf("\n");
}

/* ============================================================================
 * EXP 1B: Known-Key SM-UD Uniformity & Full 3-Step w=4 Chain Battery on 0x9
 *   N = 2^30 (64 random keys x 2^24 samples each):
 *   - 8 x 2^16-bin 16-bit slice G-test / chi^2 (E = 16,384/bin, df = 65,535)
 *   - All 128 single-bit biases
 *   - All C(128,2) = 8,128 2-bit Walsh-Hadamard biases on 64 x 2^20 = 2^26 subsample
 * ============================================================================ */
static void run_exp1b_smud(int n_keys, uint64_t samples_per_key) {
    const int hrs[] = {2, 3, 4, 5, 6, 14};
    const int n_hrs = (int)(sizeof(hrs) / sizeof(hrs[0]));
    const uint64_t N_tot = (uint64_t)n_keys * samples_per_key;

    printf("====================================================================================================\n");
    printf("EXP 1B: Known-Key SM-UD Uniformity on 0x9 (1-step & full 3-step w=4 chain, N = 2^%.0f, 64 keys)\n",
           log2((double)N_tot));
    printf("  Tests: 8 x 65,536-bin 16-bit slice G-test (E = %.0f/bin, df = 65,535) + 128 1-bit + 8,128 2-bit WH\n",
           (double)N_tot / 65536.0);
    printf("====================================================================================================\n");
    printf("Mode       | HR | max_1b|c| (z)    | max_2b_WH|c|(z)  | max_16b_G_z (8 slices) | verdict\n");
    printf("-----------+----+------------------+------------------+------------------------+--------\n");

    for (int chain_steps = 1; chain_steps <= 3; chain_steps += 2) {
        const char *mname = (chain_steps == 1) ? "0x9_1step" : "0x9_w4_3st";
        for (int hi = 0; hi < n_hrs; hi++) {
            int hr = hrs[hi];
            /* Global histograms: 8 x 65536 uint64_t (4 MiB) + 128 single-bit + 8128 2-bit WH */
            uint64_t *hist_all = (uint64_t *)calloc(8ULL * 65536ULL, sizeof(uint64_t));
            int64_t bit1_all[128] = {0};
            int64_t *wh2_all = (int64_t *)calloc(128ULL * 128ULL, sizeof(int64_t));
            const uint64_t wh_per_key = 1ULL << 19; /* 64 * 2^19 = 2^25 samples for all 8,128 pairs */

            #pragma omp parallel
            {
                uint64_t *hist_loc = (uint64_t *)calloc(8ULL * 65536ULL, sizeof(uint64_t));
                int64_t bit1_loc[128] = {0};
                int64_t *wh2_loc = (int64_t *)calloc(128ULL * 128ULL, sizeof(int64_t));

                #pragma omp for schedule(dynamic, 1)
                for (int k = 0; k < n_keys; k++) {
                    chacha_rng rng;
                    chacha_init(&rng, 5000ULL + (uint64_t)(chain_steps * 32 + hi), (uint64_t)k);
                    uint32_t key[8];
                    for (int i = 0; i < 8; i++) key[i] = chacha_u32(&rng);
                    uint32_t addr_lo = (chacha_u32(&rng) & 0xFFFFFFF0u);
                    uint32_t addr_hi = (chacha_u32(&rng) & 0x000FFFFFu) | 0x67900000u;

                    uint32_t m[16] = {0}, out[8];
                    m[5] = addr_hi;
                    for (uint64_t s = 0; s < samples_per_key; s++) {
                        m[0] = chacha_u32(&rng); m[1] = chacha_u32(&rng);
                        m[2] = chacha_u32(&rng); m[3] = chacha_u32(&rng);
                        for (int st = 0; st < chain_steps; st++) {
                            m[4] = addr_lo | (uint32_t)st;
                            blake3_compress_hr(key, m, 0, 24u, 27u, hr, out);
                            m[0] = out[0]; m[1] = out[1]; m[2] = out[2]; m[3] = out[3];
                        }
                        /* 8 x 16-bit slice histograms */
                        for (int w = 0; w < 4; w++) {
                            hist_loc[(2*w)     * 65536ULL + (out[w] & 0xFFFFu)]++;
                            hist_loc[(2*w + 1) * 65536ULL + (out[w] >> 16)]++;
                        }
                        /* 128 single-bit counts */
                        for (int w = 0; w < 4; w++) {
                            uint32_t v = out[w];
                            for (int b = 0; b < 32; b++) bit1_loc[32*w + b] += (v >> b) & 1u;
                        }
                        /* All 8,128 2-bit pairs on first wh_per_key samples/key (total 2^25) */
                        if (s < wh_per_key) {
                            uint8_t bits[128];
                            for (int w = 0; w < 4; w++) {
                                uint32_t v = out[w];
                                for (int b = 0; b < 32; b++) bits[32*w + b] = (uint8_t)((v >> b) & 1u);
                            }
                            for (int i = 0; i < 128; i++) {
                                uint8_t bi = bits[i];
                                int64_t *row = wh2_loc + i * 128;
                                for (int j = i + 1; j < 128; j++) row[j] += (bi ^ bits[j]);
                            }
                        }
                    }
                }
                #pragma omp critical
                {
                    for (size_t i = 0; i < 8ULL * 65536ULL; i++) hist_all[i] += hist_loc[i];
                    for (int i = 0; i < 128; i++) bit1_all[i] += bit1_loc[i];
                    for (size_t i = 0; i < 128ULL * 128ULL; i++) wh2_all[i] += wh2_loc[i];
                }
                free(hist_loc);
                free(wh2_loc);
            }

            double max_1b = 0.0;
            for (int i = 0; i < 128; i++) {
                double c = fabs(2.0 * ((double)bit1_all[i] / (double)N_tot) - 1.0);
                if (c > max_1b) max_1b = c;
            }
            double z_1b = max_1b * sqrt((double)N_tot);

            uint64_t N_wh = (uint64_t)n_keys * wh_per_key;
            double max_2b = 0.0;
            for (int i = 0; i < 128; i++) {
                for (int j = i + 1; j < 128; j++) {
                    double c = fabs(2.0 * ((double)wh2_all[i * 128 + j] / (double)N_wh) - 1.0);
                    if (c > max_2b) max_2b = c;
                }
            }
            double z_2b = max_2b * sqrt((double)N_wh);

            /* G-test statistic per 16-bit slice: G = 2 * sum O_i * ln(O_i / E), df = 65535 */
            double E = (double)N_tot / 65536.0;
            double df = 65535.0;
            double max_gz = -1e9;
            for (int sl = 0; sl < 8; sl++) {
                double Gstat = 0.0;
                uint64_t *h = hist_all + (size_t)sl * 65536ULL;
                for (int bin = 0; bin < 65536; bin++) {
                    if (h[bin] > 0) {
                        double o = (double)h[bin];
                        Gstat += 2.0 * o * log(o / E);
                    }
                }
                /* Wilson-Hilferty / normal z-score for chi^2(df=65535): (G - df) / sqrt(2*df) */
                double gz = (Gstat - df) / sqrt(2.0 * df);
                if (gz > max_gz) max_gz = gz;
            }
            const char *verd = (z_1b > 5.0 || z_2b > 5.8 || max_gz > 5.0) ? "SIGNAL" : "noise ";
            printf("%-10s | %2d | %8.2e (%5.2f) | %8.2e (%5.2f) | %+9.2f sigma        | %s\n",
                   mname, hr, max_1b, z_1b, max_2b, z_2b, max_gz, verd);
            fflush(stdout);
            free(hist_all);
            free(wh2_all);
        }
    }
    printf("\n");
}

/* ============================================================================
 * EXP 1C: Amplified Boomerang / Rectangle Independent-Quartet Return Sweep
 *   N = 2^28 independent quartets (64 keys x 2^22 quartets/key, ZERO pair reuse!)
 *   Compare C1 (b=24), C2 (b=40), PRF_msg hedged vs deterministic (Delta M in m[8..15]), h1 (b=64).
 *   Measure exact 16-bit partial output return rate Pr[(y1^y2)[0..15] == (y3^y4)[0..15]]
 *   vs random baseline 2^-16 (E = 4096 hits, sigma = 64.0).
 * ============================================================================ */
static void run_exp1c_boomerang(int n_keys, uint64_t q_per_key) {
    const int hrs[] = {2, 3, 4, 5, 6, 14};
    const int n_hrs = (int)(sizeof(hrs) / sizeof(hrs[0]));
    const uint64_t N_tot = (uint64_t)n_keys * q_per_key;
    const double E_hits = (double)N_tot / 65536.0;
    const double sig_hits = sqrt(E_hits * (1.0 - 1.0/65536.0));
    const char *modes[] = {
        "C1_0x9(b=24,m0_b31)   ",
        "C2_d||a(b=40,m0_b31)  ",
        "PRF_msg_hedged(m8_b31)",
        "PRF_msg_determ(m8_b31)",
        "h1_64B(b=64,m9_b31)   "
    };

    printf("====================================================================================================\n");
    printf("EXP 1C: Independent-Quartet Amplified Boomerang / Rectangle Sweep (N = 2^%.0f quartets, 0 pair reuse)\n",
           log2((double)N_tot));
    printf("  16-bit return check on y[0][15:0]: random E = %.1f hits, sigma = %.2f (5-sigma => %.1f)\n",
           E_hits, sig_hits, E_hits + 5.0 * sig_hits);
    printf("====================================================================================================\n");
    printf("%-22s | HR | hits_16b (z_score)   | max_diff_bit_cor (z) | verdict\n", "Mode");
    printf("-----------------------+----+----------------------+----------------------+--------\n");

    for (int mi = 0; mi < 5; mi++) {
        for (int hi = 0; hi < n_hrs; hi++) {
            int hr = hrs[hi];
            uint64_t hits_all = 0;
            int64_t bit_all[32] = {0};

            #pragma omp parallel reduction(+:hits_all)
            {
                int64_t bit_loc[32] = {0};
                #pragma omp for schedule(dynamic, 1)
                for (int k = 0; k < n_keys; k++) {
                    chacha_rng rng;
                    chacha_init(&rng, 9000ULL + (uint64_t)(mi * 32 + hi), (uint64_t)k);
                    uint32_t key[8], opt_fixed[8];
                    for (int i = 0; i < 8; i++) { key[i] = chacha_u32(&rng); opt_fixed[i] = chacha_u32(&rng); }
                    uint32_t addr[2] = { chacha_u32(&rng), (chacha_u32(&rng) & 0x000FFFFFu) | 0x67900000u };
                    uint32_t blen = (mi == 0) ? 24u : (mi == 1 ? 40u : 64u);
                    int dw = (mi <= 1) ? 0 : (mi <= 3 ? 8 : 9);

                    for (uint64_t q = 0; q < q_per_key; q++) {
                        uint32_t m1[16]={0}, m2[16]={0}, m3[16]={0}, m4[16]={0};
                        if (mi == 0) {
                            for (int i = 0; i < 4; i++) { m1[i] = chacha_u32(&rng); m3[i] = chacha_u32(&rng); }
                            m1[4]=m3[4]=addr[0]; m1[5]=m3[5]=addr[1];
                        } else if (mi == 1) {
                            for (int i = 0; i < 8; i++) { m1[i] = chacha_u32(&rng); m3[i] = chacha_u32(&rng); }
                            m1[8]=m3[8]=addr[0]; m1[9]=m3[9]=addr[1];
                        } else if (mi == 2) {
                            /* Hedged PRF_msg: EVERY signing call gets fresh opt_rand in m[0..7] */
                            for (int i = 0; i < 8; i++) {
                                m1[i] = chacha_u32(&rng); m2[i] = chacha_u32(&rng);
                                m3[i] = chacha_u32(&rng); m4[i] = chacha_u32(&rng);
                            }
                            for (int i = 8; i < 16; i++) {
                                m1[i] = m2[i] = chacha_u32(&rng);
                                m3[i] = m4[i] = chacha_u32(&rng);
                            }
                        } else if (mi == 3) {
                            /* Deterministic PRF_msg: fixed opt_rand in m[0..7], attacker chooses m[8..15] */
                            for (int i = 0; i < 8; i++) m1[i] = m3[i] = opt_fixed[i];
                            for (int i = 8; i < 16; i++) { m1[i] = chacha_u32(&rng); m3[i] = chacha_u32(&rng); }
                        } else {
                            for (int i = 0; i < 16; i++) { m1[i] = chacha_u32(&rng); m3[i] = chacha_u32(&rng); }
                        }
                        if (mi != 2) { memcpy(m2, m1, 64); memcpy(m4, m3, 64); }
                        m2[dw] ^= 0x80000000u;
                        m4[dw] ^= 0x80000000u;

                        uint32_t o1[8], o2[8], o3[8], o4[8];
                        blake3_compress_hr(key, m1, 0, blen, 27u, hr, o1);
                        blake3_compress_hr(key, m2, 0, blen, 27u, hr, o2);
                        blake3_compress_hr(key, m3, 0, blen, 27u, hr, o3);
                        blake3_compress_hr(key, m4, 0, blen, 27u, hr, o4);
                        uint32_t diff = (o1[0] ^ o2[0]) ^ (o3[0] ^ o4[0]);
                        if ((diff & 0xFFFFu) == 0u) hits_all++;
                        for (int b = 0; b < 32; b++) bit_loc[b] += (diff >> b) & 1u;
                    }
                }
                #pragma omp critical
                for (int b = 0; b < 32; b++) bit_all[b] += bit_loc[b];
            }
            double z_hits = ((double)hits_all - E_hits) / sig_hits;
            double max_bc = 0.0;
            for (int b = 0; b < 32; b++) {
                double c = fabs(2.0 * ((double)bit_all[b] / (double)N_tot) - 1.0);
                if (c > max_bc) max_bc = c;
            }
            double z_bc = max_bc * sqrt((double)N_tot);
            const char *verd = (fabs(z_hits) > 5.0 || z_bc > 5.5) ? "SIGNAL" : "noise ";
            printf("%-22s | %2d | %8llu (%+6.2f) | %9.2e (%5.2f)    | %s\n",
                   modes[mi], hr, (unsigned long long)hits_all, z_hits, max_bc, z_bc, verd);
            fflush(stdout);
        }
    }
    printf("\n");
}

/* ============================================================================
 * EXP 4A-cube: Semi-Chosen 10-bit FORS idx Cube Balance Test on 0x4 (b=8)
 *   512 consecutive pair indices (1024 FORS leaves) across 1,000 random keys!
 * EXP 4B: Multi-block h_1 Intra-Chunk Cancellation & 2-Chunk PARENT Fold vs C_2
 *   N = 2^28 pairs across 64 random keys!
 * ============================================================================ */
static void run_exp4_cubes_and_h1(int n_keys, uint64_t pairs_per_key) {
    printf("====================================================================================================\n");
    printf("EXP 4A-cube: Semi-Chosen 10-bit FORS Tree Cube (512 0x4 calls = 1024 leaves, 1000 random keys)\n");
    printf("====================================================================================================\n");
    for (int hr = 1; hr <= 6; hr++) {
        int balanced_bits = 0;
        int bit_zero[128] = {0};
        #pragma omp parallel for
        for (int k = 0; k < 1000; k++) {
            chacha_rng rng;
            chacha_init(&rng, 12000ULL + (uint64_t)hr, (uint64_t)k);
            uint32_t key[8];
            for (int i = 0; i < 8; i++) key[i] = chacha_u32(&rng);
            uint32_t base_lo = chacha_u32(&rng) & 0xFFFFF000u; /* pair in bits 0..8 -> 0..511 */
            uint32_t base_hi = (chacha_u32(&rng) & 0x000FFFFFu) | 0x67400000u;
            uint32_t acc[4] = {0,0,0,0};
            uint32_t m[16] = {0}, out[8];
            m[1] = base_hi;
            for (uint32_t p = 0; p < 512; p++) {
                m[0] = base_lo | p;
                blake3_compress_hr(key, m, 0, 8u, 27u, hr, out);
                for (int w = 0; w < 4; w++) acc[w] ^= out[w] ^ out[w + 4];
            }
            #pragma omp critical
            for (int w = 0; w < 4; w++)
                for (int b = 0; b < 32; b++)
                    if (((acc[w] >> b) & 1u) == 0u) bit_zero[32*w + b]++;
        }
        for (int i = 0; i < 128; i++) if (bit_zero[i] == 1000) balanced_bits++;
        printf("  HR=%2d: %3d / 128 output bits balanced across ALL 1,000 keys (zero-sum over 10-bit FORS tree)\n",
               hr, balanced_bits);
    }
    printf("\n");

    const uint64_t N_tot = (uint64_t)n_keys * pairs_per_key;
    printf("====================================================================================================\n");
    printf("EXP 4B: Multi-Block h_1 (2-Block Intra-Chunk & 2-Chunk PARENT Fold) vs Single-Block C_2 (N = 2^%.0f)\n",
           log2((double)N_tot));
    printf("====================================================================================================\n");
    printf("Mode                         | HR | max_1b|c_pool| (z_pool) | verdict\n");
    printf("-----------------------------+----+-------------------------+--------\n");

    const int hrs[] = {2, 3, 4, 5, 6, 14};
    const int n_hrs = (int)(sizeof(hrs) / sizeof(hrs[0]));
    for (int mode = 0; mode < 2; mode++) {
        const char *mname = (mode == 0) ? "h1_2blk_intrachunk(dM0,dM1)" : "h1_2chunk_PARENT(t=0,t=1)  ";
        for (int hi = 0; hi < n_hrs; hi++) {
            int hr = hrs[hi];
            int64_t bit_all[128] = {0};
            #pragma omp parallel
            {
                int64_t bit_loc[128] = {0};
                #pragma omp for schedule(dynamic, 1)
                for (int k = 0; k < n_keys; k++) {
                    chacha_rng rng;
                    chacha_init(&rng, 15000ULL + (uint64_t)(mode * 32 + hi), (uint64_t)k);
                    uint32_t kmsg[8];
                    for (int i = 0; i < 8; i++) kmsg[i] = chacha_u32(&rng);

                    for (uint64_t s = 0; s < pairs_per_key; s++) {
                        uint32_t b0a[16], b0b[16], b1a[16], b1b[16];
                        for (int i = 0; i < 16; i++) {
                            b0a[i] = b0b[i] = chacha_u32(&rng);
                            b1a[i] = b1b[i] = chacha_u32(&rng);
                        }
                        uint32_t o1[8], o2[8];
                        if (mode == 0) {
                            /* 2-block intra-chunk: flip MSB of m[9] in block 0, then cancel MSB of m[0] in block 1! */
                            b0b[9] ^= 0x80000000u;
                            uint32_t cv1a[8], cv1b[8];
                            blake3_compress_hr(kmsg, b0a, 0, 64u, 17u, hr, cv1a); /* KEYED | CHUNK_START */
                            blake3_compress_hr(kmsg, b0b, 0, 64u, 17u, hr, cv1b);
                            /* Attacker knows K_msg & b0a,b0b -> chooses dM1[0] = (cv1a[0]^cv1b[0]) to cancel v0! */
                            b1b[0] ^= (cv1a[0] ^ cv1b[0]);
                            blake3_compress_hr(cv1a, b1a, 0, 64u, 26u, hr, o1);   /* KEYED | CHUNK_END | ROOT */
                            blake3_compress_hr(cv1b, b1b, 0, 64u, 26u, hr, o2);
                        } else {
                            /* 2-chunk PARENT fold: chunk 0 (t=0, d=19) & chunk 1 (t=1, d=19) -> PARENT|ROOT (d=28) */
                            uint32_t cvL[8], cvRa[8], cvRb[8], parA[16], parB[16];
                            b1b[9] ^= 0x80000000u;
                            blake3_compress_hr(kmsg, b0a, 0, 64u, 19u, hr, cvL);
                            blake3_compress_hr(kmsg, b1a, 1, 64u, 19u, hr, cvRa);
                            blake3_compress_hr(kmsg, b1b, 1, 64u, 19u, hr, cvRb);
                            for (int i = 0; i < 8; i++) {
                                parA[i] = cvL[i]; parA[8 + i] = cvRa[i];
                                parB[i] = cvL[i]; parB[8 + i] = cvRb[i];
                            }
                            blake3_compress_hr(kmsg, parA, 0, 64u, 28u, hr, o1); /* KEYED | PARENT | ROOT */
                            blake3_compress_hr(kmsg, parB, 0, 64u, 28u, hr, o2);
                        }
                        for (int w = 0; w < 4; w++) {
                            uint32_t dv = o1[w] ^ o2[w];
                            for (int b = 0; b < 32; b++) bit_loc[32*w + b] += (dv >> b) & 1u;
                        }
                    }
                }
                #pragma omp critical
                for (int i = 0; i < 128; i++) bit_all[i] += bit_loc[i];
            }
            double max_c = 0.0;
            for (int i = 0; i < 128; i++) {
                double c = fabs(2.0 * ((double)bit_all[i] / (double)N_tot) - 1.0);
                if (c > max_c) max_c = c;
            }
            double z = max_c * sqrt((double)N_tot);
            printf("%-28s | %2d | %10.2e (%6.2f)     | %s\n", mname, hr, max_c, z, (z > 5.0) ? "SIGNAL" : "noise ");
            fflush(stdout);
        }
    }
    printf("\n");
}

int main(void) {
    printf("BLINCS-0x67 White-Box Suite (Exp 1A/1B/1C/4A/4B) — Threads: %d\n", omp_get_max_threads());
    kat_selftest();

    /* Exp 1A + 4A: 64 keys x 2^24 = 2^30 pairs per point! */
    run_exp1a_and_4a(1000ULL, 64, 1ULL << 24);

    /* Exp 1B: 64 keys x 2^24 = 2^30 samples per point! */
    run_exp1b_smud(64, 1ULL << 24);

    /* Exp 1C: 64 keys x 2^22 = 2^28 independent quartets per point! */
    run_exp1c_boomerang(64, 1ULL << 22);

    /* Exp 4A-cube (1000 keys) + Exp 4B (64 keys x 2^22 = 2^28 pairs)! */
    run_exp4_cubes_and_h1(64, 1ULL << 22);

    printf("ALL EXP 1 + EXP 4 RUNS COMPLETED CLEANLY.\n");
    return 0;
}
