/*
 * Study V7-A: White-Box Cryptanalysis of BLINCS-128 (rev 2026-12-10-r1, ffdc55c)
 *   1. Built-in bit-exact KAT self-test against canonical 0x4 FORS_PRF & 0x8 WOTS_PRF
 *      64-byte Quad XOF vectors from blincs_v2_kat.json.
 *   2. Exp V7-A1 (N=2^30 pairs, 64 keys, ChaCha20-20 PRNG): Multi-bit DL sweep on
 *      64-byte Quad XOF (0x4/0x8, b=0, m=0, 2^54 <= t < 2^58, flags=27) across ALL THREE
 *      observables:
 *        (a) Lower 32 B fold:       y = s[0..7]  ^ s[8..15]
 *        (b) Upper 32 B feedforward: z = s[8..15] ^ h[0..7]  (direct sk_seed XOR!)
 *        (c) Cross-lane XOR:        w = y ^ z = s[0..7] ^ h[0..7] (cancels s[8..15]!)
 *      plus exact 206-bit parsed digest X[0..205] on 0x2 H_MSG_FIN (32B) vs 2-call H_MSG (64B).
 *   3. Exp V7-A2 (64 keys x 2^24 samples): Fixed-key SM-UD on 0x9 WOTS_CHAIN (b=16, w=5,
 *      1-step and full 4-step chains) at 2^54 <= t < 2^58.
 *   4. Exp V7-A3 (N=2^28 quartets): Independent-quartet boomerang on 64-byte Quad XOF
 *      Upper 32 B (z) and Cross-lane XOR (w) across HR=2..6, 14.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>

static const uint32_t B3_IV[8] = {
    0x6A09E667u, 0xBB67AE85u, 0x3C6EF372u, 0xA54FF53Au,
    0x510E527Fu, 0x9B05688Cu, 0x1F83D9ABu, 0x5BE0CD19u
};
static const uint8_t MSG_PERM[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};

static inline uint32_t rotr32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint32_t rotl32(uint32_t x, int n) { return (x << n) | (x >> (32 - n)); }

/* Independent ChaCha20-20 PRNG (zero BLAKE3 self-seeding) */
typedef struct { uint32_t st[16]; uint32_t buf[16]; int idx; } chacha_rng_t;
#define QR(a,b,c,d) do { \
    a += b; d ^= a; d = rotl32(d, 16); \
    c += d; b ^= c; b = rotl32(b, 12); \
    a += b; d ^= a; d = rotl32(d,  8); \
    c += d; b ^= c; b = rotl32(b,  7); \
} while (0)

static void chacha_refill(chacha_rng_t *r) {
    uint32_t x[16];
    memcpy(x, r->st, sizeof(x));
    for (int i = 0; i < 10; i++) {
        QR(x[0],x[4],x[8], x[12]); QR(x[1],x[5],x[9], x[13]);
        QR(x[2],x[6],x[10],x[14]); QR(x[3],x[7],x[11],x[15]);
        QR(x[0],x[5],x[10],x[15]); QR(x[1],x[6],x[11],x[12]);
        QR(x[2],x[7],x[8], x[13]); QR(x[3],x[4],x[9], x[14]);
    }
    for (int i = 0; i < 16; i++) r->buf[i] = x[i] + r->st[i];
    if (++r->st[12] == 0) r->st[13]++;
    r->idx = 0;
}
static void chacha_init(chacha_rng_t *r, uint64_t s0, uint64_t s1) {
    r->st[0] = 0x61707865u; r->st[1] = 0x3320646eu;
    r->st[2] = 0x79622d32u; r->st[3] = 0x6b206574u;
    for (int i = 0; i < 8; i++) r->st[4+i] = (uint32_t)(0x9E3779B9u * (uint32_t)(i+1) ^ (uint32_t)(s0 >> ((i&1)*32)));
    r->st[12] = 0; r->st[13] = 0;
    r->st[14] = (uint32_t)s1; r->st[15] = (uint32_t)(s1 >> 32);
    r->idx = 16;
}
static inline uint32_t rng_u32(chacha_rng_t *r) {
    if (r->idx >= 16) chacha_refill(r);
    return r->buf[r->idx++];
}

/* BLAKE3 compression returning full 64-byte root output:
 *   out64[0..7]  = s[0..7]  ^ s[8..15]  (lower 32 B)
 *   out64[8..15] = s[8..15] ^ h[0..7]   (upper 32 B feedforward!)
 */
static inline void b3_g(uint32_t v[16], int a, int b, int c, int d, uint32_t mx, uint32_t my) {
    v[a] += v[b] + mx; v[d] = rotr32(v[d] ^ v[a], 16);
    v[c] += v[d];      v[b] = rotr32(v[b] ^ v[c], 12);
    v[a] += v[b] + my; v[d] = rotr32(v[d] ^ v[a],  8);
    v[c] += v[d];      v[b] = rotr32(v[b] ^ v[c],  7);
}

static void b3_compress_hr64(const uint32_t h[8], const uint32_t m_in[16],
                             uint64_t t, uint32_t blen, uint32_t flags,
                             int nhr, uint32_t out64[16]) {
    uint32_t v[16], m[16], tmp[16];
    memcpy(v, h, 32);
    v[8]  = B3_IV[0]; v[9]  = B3_IV[1]; v[10] = B3_IV[2]; v[11] = B3_IV[3];
    v[12] = (uint32_t)t; v[13] = (uint32_t)(t >> 32); v[14] = blen; v[15] = flags;
    memcpy(m, m_in, 64);
    for (int hr = 0; hr < nhr; hr++) {
        if ((hr & 1) == 0) {
            b3_g(v,0,4, 8,12, m[0], m[1]); b3_g(v,1,5, 9,13, m[2], m[3]);
            b3_g(v,2,6,10,14, m[4], m[5]); b3_g(v,3,7,11,15, m[6], m[7]);
        } else {
            b3_g(v,0,5,10,15, m[ 8],m[ 9]); b3_g(v,1,6,11,12, m[10],m[11]);
            b3_g(v,2,7, 8,13, m[12],m[13]); b3_g(v,3,4, 9,14, m[14],m[15]);
            if (hr + 1 < nhr) {
                for (int i = 0; i < 16; i++) tmp[i] = m[MSG_PERM[i]];
                memcpy(m, tmp, 64);
            }
        }
    }
    for (int i = 0; i < 8; i++) {
        out64[i]     = v[i] ^ v[i + 8];
        out64[i + 8] = v[i + 8] ^ h[i];
    }
}

/* Built-in KAT self-test against canonical 2026-12-10-r1 blincs_v2_kat.json vectors 0x4 & 0x8 */
static void self_test_r1_kats(void) {
    uint32_t kdom[8], z16[16] = {0}, out[16];
    uint8_t kbytes[32], obytes[64];
    for (int i = 0; i < 32; i++) kbytes[i] = (uint8_t)i;
    memcpy(kdom, kbytes, 32);
    /* 0x4 FORS_PRF: t = 0x10002468acf0b2c, b = 0, flags = 27 */
    b3_compress_hr64(kdom, z16, 0x010002468acf0b2cULL, 0, 27, 14, out);
    memcpy(obytes, out, 64);
    const uint8_t exp4[64] = {
        0x32,0xc7,0x88,0xa7,0x90,0x9c,0xda,0xf4,0x11,0xa9,0x75,0x9f,0xa6,0x10,0x4c,0x46,
        0x88,0xfb,0x4a,0x00,0x56,0x15,0xaa,0xe2,0x9d,0x55,0x03,0x4d,0x3d,0xdc,0x1a,0x15,
        0x0e,0x40,0x9e,0x86,0x40,0x5e,0xda,0xc5,0xc5,0xbc,0x5b,0x8b,0xa6,0x36,0x17,0xdd,
        0xf9,0x42,0xa8,0x0e,0x6b,0x6c,0x62,0x19,0xc9,0x42,0x17,0xd8,0x5e,0x13,0x35,0x52
    };
    if (memcmp(obytes, exp4, 64) != 0) {
        fprintf(stderr, "FATAL: 0x4 FORS_PRF 64-byte Quad XOF KAT mismatch!\n"); exit(1);
    }
    /* 0x8 WOTS_PRF: t = 0x20001000fa007bb, b = 0, flags = 27 */
    b3_compress_hr64(kdom, z16, 0x020001000fa007bbULL, 0, 27, 14, out);
    memcpy(obytes, out, 64);
    const uint8_t exp8[64] = {
        0x8b,0xbc,0xcd,0xfa,0xe2,0x18,0x12,0x41,0x12,0x90,0xf1,0x9c,0x4a,0x28,0x46,0x8b,
        0x89,0x6a,0xfc,0xc7,0x10,0xf8,0x0a,0x09,0xda,0x21,0x2b,0x9d,0x99,0xf0,0xd7,0xaa,
        0x8f,0x3d,0x04,0x5f,0x14,0x23,0xd3,0xac,0xa5,0xd9,0x09,0xdd,0x7b,0xb3,0xee,0x24,
        0xb8,0xf7,0xfb,0xdd,0xe0,0x3e,0x6d,0x5c,0x6f,0x8c,0x66,0x07,0xea,0xd7,0x62,0x0e
    };
    if (memcmp(obytes, exp8, 64) != 0) {
        fprintf(stderr, "FATAL: 0x8 WOTS_PRF 64-byte Quad XOF KAT mismatch!\n"); exit(1);
    }
    printf("[SELF-TEST] Canonical 2026-12-10-r1 0x4 FORS_PRF & 0x8 WOTS_PRF 64B Quad XOF KATs: PASS\n");
}

/* Build 384 output linear masks covering nbits output bits (1-bit + adjacent 2-bit + cross-word pairs) */
typedef struct { int nbits; uint32_t m[8]; } mask256_t;

static void build_masks(mask256_t masks[384], int obits) {
    int idx = 0;
    /* 1. Single-bit masks up to obits (stride if obits > 192 so all words covered) */
    if (obits <= 192) {
        for (int b = 0; b < obits && idx < 192; b++) {
            memset(&masks[idx], 0, sizeof(mask256_t));
            masks[idx].m[b >> 5] = 1u << (b & 31);
            idx++;
        }
    } else {
        /* 206-bit or 256-bit: cover every bit up to 206 (or 192 bits + high bits incl. J[176..205]) */
        for (int b = 0; b < obits && idx < 224; b++) {
            memset(&masks[idx], 0, sizeof(mask256_t));
            masks[idx].m[b >> 5] = 1u << (b & 31);
            idx++;
        }
    }
    /* 2. Adjacent 2-bit and cross-word XOR masks to fill 384 */
    chacha_rng_t r; chacha_init(&r, 0xCAFEBABE12345678ULL, (uint64_t)obits);
    while (idx < 384) {
        memset(&masks[idx], 0, sizeof(mask256_t));
        int b1 = rng_u32(&r) % (uint32_t)obits;
        int b2 = (idx < 300) ? ((b1 + 1) % obits) : (int)(rng_u32(&r) % (uint32_t)obits);
        masks[idx].m[b1 >> 5] ^= (1u << (b1 & 31));
        masks[idx].m[b2 >> 5] ^= (1u << (b2 & 31));
        int nz = 0; for (int w = 0; w < 8; w++) if (masks[idx].m[w]) nz = 1;
        if (nz) idx++;
    }
}

static inline int parity8(const uint32_t x[8], const mask256_t *mk) {
    uint32_t acc = 0;
    for (int w = 0; w < 8; w++) acc ^= (x[w] & mk->m[w]);
    return __builtin_parity(acc);
}

/* Output extraction mode for 64-byte Quad XOF & H_MSG:
 *   obs = 0: lower 32B y = s[0..7] ^ s[8..15]
 *   obs = 1: upper 32B z = s[8..15] ^ h[0..7]  (direct sk_seed feedforward!)
 *   obs = 2: cross-lane w = y ^ z = s[0..7] ^ h[0..7] (cancels s[8..15]!)
 */
static inline void extract_obs(const uint32_t out64[16], int obs, uint32_t y[8]) {
    if (obs == 0) {
        for (int i = 0; i < 8; i++) y[i] = out64[i];
    } else if (obs == 1) {
        for (int i = 0; i < 8; i++) y[i] = out64[i + 8];
    } else {
        for (int i = 0; i < 8; i++) y[i] = out64[i] ^ out64[i + 8];
    }
}

typedef struct {
    const char *name;
    uint32_t blen;
    uint64_t dom_hi; /* e.g. 0x4ULL << 54 */
    int obs;         /* 0=lower y, 1=upper z, 2=cross w */
    int obits;       /* 256 for XOF halves, 206 for H_MSG_FIN/2call */
    int mode;        /* 0: dtlo=1, 1: dtlo=0x80000000, 2: t->t+1, 3: dthi=dom(0x4^0x8), 4: dm7_b31, 5: dm15_b31 */
} dl_case_t;

static void run_dl_case(const dl_case_t *c, const int hrs[], int nhrs, int nkeys, uint64_t npairs_per_key) {
    mask256_t masks[384];
    build_masks(masks, c->obits);
    uint64_t Ntot = (uint64_t)nkeys * npairs_per_key;
    double z_crit = 5.562;

    for (int hi = 0; hi < nhrs; hi++) {
        int nhr = hrs[hi];
        double max_c_pool = 0.0, max_z_pool = 0.0;
        double key_max_c[64];
        int64_t pool_sum[384];
        memset(pool_sum, 0, sizeof(pool_sum));

        #pragma omp parallel for schedule(static)
        for (int k = 0; k < nkeys; k++) {
            chacha_rng_t rng;
            chacha_init(&rng, 0x7700000000000000ULL ^ ((uint64_t)c->obs << 48) ^ ((uint64_t)c->mode << 40) ^ ((uint64_t)nhr << 24) ^ (uint64_t)k,
                        0xABCDEF0123456789ULL ^ (uint64_t)c->blen);
            uint32_t h[8];
            for (int i = 0; i < 8; i++) h[i] = rng_u32(&rng);
            int64_t cnt[384];
            memset(cnt, 0, sizeof(cnt));
            uint32_t m1[16], m2[16], o1[16], o2[16], y1[8], y2[8], dy[8];
            int nwords = (int)(c->blen / 4);

            for (uint64_t p = 0; p < npairs_per_key; p++) {
                memset(m1, 0, 64);
                for (int w = 0; w < nwords; w++) m1[w] = rng_u32(&rng);
                memcpy(m2, m1, 64);
                uint64_t t1 = c->dom_hi | (((uint64_t)rng_u32(&rng) << 22) | (rng_u32(&rng) & 0x3FFFFFu));
                uint64_t t2 = t1;
                if (c->mode == 0) t2 = t1 ^ 1ULL;
                else if (c->mode == 1) t2 = t1 ^ 0x80000000ULL;
                else if (c->mode == 2) t2 = c->dom_hi | ((t1 + 1ULL) & ((1ULL << 54) - 1ULL));
                else if (c->mode == 3) t2 = t1 ^ ((0x4ULL ^ 0x8ULL) << 54);
                else if (c->mode == 4) m2[7] ^= 0x80000000u;
                else if (c->mode == 5) m2[15] ^= 0x80000000u;

                b3_compress_hr64(h, m1, t1, c->blen, 27, nhr, o1);
                b3_compress_hr64(h, m2, t2, c->blen, 27, nhr, o2);
                extract_obs(o1, c->obs, y1);
                extract_obs(o2, c->obs, y2);
                for (int i = 0; i < 8; i++) dy[i] = y1[i] ^ y2[i];
                for (int mi = 0; mi < 384; mi++) cnt[mi] += parity8(dy, &masks[mi]);
            }
            double km = 0.0;
            for (int mi = 0; mi < 384; mi++) {
                double cor = fabs(1.0 - 2.0 * (double)cnt[mi] / (double)npairs_per_key);
                if (cor > km) km = cor;
                #pragma omp atomic
                pool_sum[mi] += cnt[mi];
            }
            key_max_c[k] = km;
        }
        for (int mi = 0; mi < 384; mi++) {
            double cor = fabs(1.0 - 2.0 * (double)pool_sum[mi] / (double)Ntot);
            if (cor > max_c_pool) max_c_pool = cor;
        }
        max_z_pool = max_c_pool * sqrt((double)Ntot);
        double km_max = 0.0;
        for (int k = 0; k < nkeys; k++) if (key_max_c[k] > km_max) km_max = key_max_c[k];
        printf("%-30s | %2d | %10.2e %8.2f | %8.2e | %s\n",
               c->name, nhr, max_c_pool, max_z_pool, km_max,
               (max_z_pool > z_crit) ? "SIGNAL" : "noise");
        fflush(stdout);
    }
}

/* Exp V7-A2: Fixed-key SM-UD on 0x9 WOTS_CHAIN (b=16, w=5: 1-step & 4-step chains) */
static void run_smud_w5(int steps, const char *label) {
    const int hrs[6] = {1, 2, 3, 4, 5, 14};
    const int nkeys = 64;
    const uint64_t N = 1ULL << 24;
    for (int hi = 0; hi < 6; hi++) {
        int nhr = hrs[hi];
        int n_over5 = 0;
        double max_z = -1e9;
        #pragma omp parallel for schedule(static) reduction(+:n_over5) reduction(max:max_z)
        for (int k = 0; k < nkeys; k++) {
            chacha_rng_t rng; chacha_init(&rng, 0x5500000000000000ULL ^ ((uint64_t)steps<<32) ^ ((uint64_t)nhr<<16) ^ (uint64_t)k, 0x99887766ULL);
            uint32_t h[8]; for (int i = 0; i < 8; i++) h[i] = rng_u32(&rng);
            uint64_t tbase = (0x9ULL << 54) | (((uint64_t)(k & 0xFF)) << 8);
            uint64_t marg[16][256], pairc[256];
            memset(marg, 0, sizeof(marg)); memset(pairc, 0, sizeof(pairc));
            uint32_t m[16], o[16];
            for (uint64_t s = 0; s < N; s++) {
                memset(m, 0, 64);
                m[0] = rng_u32(&rng); m[1] = rng_u32(&rng); m[2] = rng_u32(&rng); m[3] = rng_u32(&rng);
                for (int st = 0; st < steps; st++) {
                    b3_compress_hr64(h, m, tbase | (uint64_t)st, 16, 27, nhr, o);
                    m[0] = o[0]; m[1] = o[1]; m[2] = o[2]; m[3] = o[3];
                }
                uint8_t ob[16]; memcpy(ob, m, 16);
                for (int b = 0; b < 16; b++) marg[b][ob[b]]++;
                pairc[ob[0] ^ ob[1]]++;
            }
            double best_z = -1e9;
            double E = (double)N / 256.0;
            for (int b = 0; b < 16; b++) {
                double g = 0.0;
                for (int v = 0; v < 256; v++) if (marg[b][v] > 0) g += 2.0 * (double)marg[b][v] * log((double)marg[b][v] / E);
                double z = (g - 255.0) / sqrt(2.0 * 255.0);
                if (z > best_z) best_z = z;
            }
            double gp = 0.0;
            for (int v = 0; v < 256; v++) if (pairc[v] > 0) gp += 2.0 * (double)pairc[v] * log((double)pairc[v] / E);
            double zp = (gp - 255.0) / sqrt(2.0 * 255.0);
            if (zp > best_z) best_z = zp;
            if (best_z > 5.0) n_over5++;
            if (best_z > max_z) max_z = best_z;
        }
        printf("  %-18s | HR=%2d | keys>5sigma=%2d/64 | max_key_G_z=%+10.2f\n", label, nhr, n_over5, max_z);
        fflush(stdout);
    }
}

/* Exp V7-A3: Independent-quartet boomerang on 64-byte Quad XOF Upper (z) & Cross-lane (w) */
static void run_boom_quadxof(const char *label, int obs, uint64_t dt_in) {
    const int hrs[6] = {2, 3, 4, 5, 6, 14};
    const uint64_t N = 1ULL << 28;
    const uint32_t z16[16] = {0};
    for (int hi = 0; hi < 6; hi++) {
        int nhr = hrs[hi];
        uint64_t hits = 0;
        #pragma omp parallel for schedule(static) reduction(+:hits)
        for (int tid = 0; tid < 64; tid++) {
            chacha_rng_t rng; chacha_init(&rng, 0xBB00000000000000ULL ^ ((uint64_t)obs<<40) ^ ((uint64_t)nhr<<24) ^ (uint64_t)tid, dt_in);
            uint64_t chunk = N / 64;
            uint32_t h[8], o1[16], o2[16], o3[16], o4[16], y1[8], y2[8], y3[8], y4[8];
            for (uint64_t q = 0; q < chunk; q++) {
                if ((q & 0xFFFF) == 0) for (int i = 0; i < 8; i++) h[i] = rng_u32(&rng);
                uint64_t t1 = (0x8ULL << 54) | (((uint64_t)rng_u32(&rng) << 22) | (rng_u32(&rng) & 0x3FFFFFu));
                uint64_t t2 = t1 ^ dt_in;
                uint64_t t3 = t1 ^ 0x0000000100000000ULL;
                uint64_t t4 = t3 ^ dt_in;
                b3_compress_hr64(h, z16, t1, 0, 27, nhr, o1);
                b3_compress_hr64(h, z16, t2, 0, 27, nhr, o2);
                b3_compress_hr64(h, z16, t3, 0, 27, nhr, o3);
                b3_compress_hr64(h, z16, t4, 0, 27, nhr, o4);
                extract_obs(o1, obs, y1); extract_obs(o2, obs, y2);
                extract_obs(o3, obs, y3); extract_obs(o4, obs, y4);
                uint32_t d = (y1[0] ^ y2[0] ^ y3[0] ^ y4[0]) & 0xFFFFu;
                if (d == 0) hits++;
            }
        }
        double z = ((double)hits - 4096.0) / 64.0;
        printf("  %-26s | HR=%2d | hits=%10llu (z=%+10.2f) | %s\n",
               label, nhr, (unsigned long long)hits, z, (fabs(z) > 5.0) ? "SIGNAL" : "noise");
        fflush(stdout);
    }
}

int main(void) {
    printf("BLINCS-128 (2026-12-10-r1) 64B Quad XOF + 206b H_MSG + w=5 WOTS-MT Suite — Threads: %d\n", omp_get_max_threads());
    self_test_r1_kats();

    const int hrs[7] = {3, 4, 5, 6, 7, 8, 14};
    const dl_case_t cases[] = {
        {"QuadXOF Lower(y) dtlo=1",       0, 0x8ULL<<54, 0, 256, 0},
        {"QuadXOF Upper(z=s8^h) dtlo=1",  0, 0x8ULL<<54, 1, 256, 0},
        {"QuadXOF Cross(w=s0^h) dtlo=1",  0, 0x8ULL<<54, 2, 256, 0},
        {"QuadXOF Upper(z) dtlo=b31",     0, 0x8ULL<<54, 1, 256, 1},
        {"QuadXOF Cross(w) dtlo=b31",     0, 0x8ULL<<54, 2, 256, 1},
        {"QuadXOF Upper(z) t->t+1",       0, 0x8ULL<<54, 1, 256, 2},
        {"QuadXOF Cross(w) t->t+1",       0, 0x8ULL<<54, 2, 256, 2},
        {"QuadXOF Upper(z) 0x4^0x8",      0, 0x4ULL<<54, 1, 256, 3},
        {"QuadXOF Cross(w) 0x4^0x8",      0, 0x4ULL<<54, 2, 256, 3},
        {"0x2 H_MSG_FIN(32B,206b) m7",   32, 0x2ULL<<54, 0, 206, 4},
        {"2call_H_MSG(64B,206b) m15",    64, 0x0ULL,     0, 206, 5},
    };
    printf("\n=== EXP V7-A1: N=2^30 Multi-Bit DL Sweep (QuadXOF y/z/w + 206b H_MSG) ===\n");
    printf("%-30s | HR | max|c_pool|  z_pool | max|c_K| | verdict\n", "Case");
    int nc = (int)(sizeof(cases)/sizeof(cases[0]));
    for (int i = 0; i < nc; i++) run_dl_case(&cases[i], hrs, 7, 64, 1ULL << 24);

    printf("\n=== EXP V7-A2: Fixed-Key SM-UD on 0x9 WOTS_CHAIN (b=16, w=5, 64 keys x 2^24) ===\n");
    run_smud_w5(1, "0x9_WOTS_1step");
    run_smud_w5(4, "0x9_WOTS_4step");

    printf("\n=== EXP V7-A3: N=2^28 Independent-Quartet Boomerang on 64B Quad XOF (z & w) ===\n");
    run_boom_quadxof("QuadXOF Upper(z) dtlo=b31", 1, 0x80000000ULL);
    run_boom_quadxof("QuadXOF Cross(w) dtlo=b31", 2, 0x80000000ULL);
    run_boom_quadxof("QuadXOF Upper(z) dtlo=1",   1, 1ULL);
    run_boom_quadxof("QuadXOF Cross(w) dtlo=1",   2, 1ULL);
    printf("\nALL EXP V7-A SWEEPS COMPLETED CLEANLY.\n");
    return 0;
}
