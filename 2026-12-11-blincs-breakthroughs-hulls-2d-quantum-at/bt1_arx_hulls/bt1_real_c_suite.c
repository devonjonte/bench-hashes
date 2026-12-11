/*
 * Breakthrough 1.3 (Real-Cipher C Ground Truth, 32-thread OpenMP, ChaCha20-20 PRNG):
 *   Part A: 3.0-Round PNB Replication at N = 2^28 (64x larger than v2.2's 2^22!)
 *           + Direct Empirical Test of Joint End-to-End Bias eps_joint vs. eps_d * eps_a
 *           under BLAKE3's XOR feedforward (2.5r & 3.0r)!
 *   Part C: Quantum ARX Simon Periodicity & Rotational-XOR Bias Audit (HR = 1..6)
 *           across 0x4/0x8 (m=0) and 0xA QuadFold (b=64)!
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
static const uint32_t CC[4] = {0x61707865u, 0x3320646eu, 0x79622d32u, 0x6b206574u};
static const uint8_t MSG_PERM[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};

static inline uint32_t rotr32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint32_t rotl32(uint32_t x, int n) { return (x << n) | (x >> (32 - n)); }

typedef struct { uint32_t key[8], nonce[3], ctr, buf[16]; int idx; } cc_rng_t;
static inline void cc_qr(uint32_t *a, uint32_t *b, uint32_t *c, uint32_t *d) {
    *a += *b; *d = rotl32(*d ^ *a, 16); *c += *d; *b = rotl32(*b ^ *c, 12);
    *a += *b; *d = rotl32(*d ^ *a,  8); *c += *d; *b = rotl32(*b ^ *c,  7);
}
static void cc_refill(cc_rng_t *g) {
    uint32_t x[16], o[16];
    x[0]=CC[0]; x[1]=CC[1]; x[2]=CC[2]; x[3]=CC[3];
    for (int i=0;i<8;i++) x[4+i]=g->key[i];
    x[12]=g->ctr++; x[13]=g->nonce[0]; x[14]=g->nonce[1]; x[15]=g->nonce[2];
    memcpy(o, x, 64);
    for (int r=0;r<10;r++) {
        cc_qr(&o[0],&o[4],&o[8],&o[12]); cc_qr(&o[1],&o[5],&o[9],&o[13]);
        cc_qr(&o[2],&o[6],&o[10],&o[14]); cc_qr(&o[3],&o[7],&o[11],&o[15]);
        cc_qr(&o[0],&o[5],&o[10],&o[15]); cc_qr(&o[1],&o[6],&o[11],&o[12]);
        cc_qr(&o[2],&o[7],&o[8],&o[13]); cc_qr(&o[3],&o[4],&o[9],&o[14]);
    }
    for (int i=0;i<16;i++) g->buf[i]=o[i]+x[i];
    g->idx=0;
}
static void cc_init(cc_rng_t *g, uint64_t s1, uint64_t s2) {
    for (int i=0;i<8;i++) g->key[i]=0x85ebca6bu^(uint32_t)(i*0x9e3779b9u)^(uint32_t)(s1>>((i&1)*32));
    g->nonce[0]=(uint32_t)s2; g->nonce[1]=(uint32_t)(s2>>32); g->nonce[2]=0x20261211u;
    g->ctr=0; g->idx=16;
}
static inline uint32_t cc_u32(cc_rng_t *g) { if (g->idx>=16) cc_refill(g); return g->buf[g->idx++]; }
static inline uint64_t cc_u64(cc_rng_t *g) { uint64_t lo=cc_u32(g); return lo | ((uint64_t)cc_u32(g)<<32); }

static inline void G_m0(uint32_t s[16], int a, int b, int c, int d) {
    s[a] += s[b]; s[d] = rotr32(s[d] ^ s[a], 16);
    s[c] += s[d]; s[b] = rotr32(s[b] ^ s[c], 12);
    s[a] += s[b]; s[d] = rotr32(s[d] ^ s[a],  8);
    s[c] += s[d]; s[b] = rotr32(s[b] ^ s[c],  7);
}
static inline void G_m0_inv(uint32_t s[16], int a, int b, int c, int d) {
    s[b] = rotl32(s[b], 7) ^ s[c]; s[c] -= s[d];
    s[d] = rotl32(s[d], 8) ^ s[a]; s[a] -= s[b];
    s[b] = rotl32(s[b], 12) ^ s[c]; s[c] -= s[d];
    s[d] = rotl32(s[d], 16) ^ s[a]; s[a] -= s[b];
}
static inline void G_msg(uint32_t s[16], int a, int b, int c, int d, uint32_t mx, uint32_t my) {
    s[a] = s[a] + s[b] + mx; s[d] = rotr32(s[d] ^ s[a], 16);
    s[c] += s[d];            s[b] = rotr32(s[b] ^ s[c], 12);
    s[a] = s[a] + s[b] + my; s[d] = rotr32(s[d] ^ s[a],  8);
    s[c] += s[d];            s[b] = rotr32(s[b] ^ s[c],  7);
}
static inline void b3_fwd_m0(uint32_t s[16], int h0, int h1) {
    for (int hr = h0; hr < h1; hr++) {
        if ((hr & 1) == 0) { G_m0(s,0,4,8,12); G_m0(s,1,5,9,13); G_m0(s,2,6,10,14); G_m0(s,3,7,11,15); }
        else               { G_m0(s,0,5,10,15); G_m0(s,1,6,11,12); G_m0(s,2,7,8,13); G_m0(s,3,4,9,14); }
    }
}
static inline void b3_bwd_m0(uint32_t s[16], int h_hi, int h_lo) {
    for (int hr = h_hi - 1; hr >= h_lo; hr--) {
        if ((hr & 1) == 0) { G_m0_inv(s,0,4,8,12); G_m0_inv(s,1,5,9,13); G_m0_inv(s,2,6,10,14); G_m0_inv(s,3,7,11,15); }
        else               { G_m0_inv(s,0,5,10,15); G_m0_inv(s,1,6,11,12); G_m0_inv(s,2,7,8,13); G_m0_inv(s,3,4,9,14); }
    }
}
static void b3_fwd_msg(uint32_t s[16], const uint32_t m_in[16], int num_hr) {
    uint32_t m[16], nm[16];
    memcpy(m, m_in, 64);
    for (int hr = 0; hr < num_hr; hr++) {
        if ((hr & 1) == 0) {
            G_msg(s,0,4,8,12,m[0],m[1]);   G_msg(s,1,5,9,13,m[2],m[3]);
            G_msg(s,2,6,10,14,m[4],m[5]);  G_msg(s,3,7,11,15,m[6],m[7]);
        } else {
            G_msg(s,0,5,10,15,m[8],m[9]);  G_msg(s,1,6,11,12,m[10],m[11]);
            G_msg(s,2,7,8,13,m[12],m[13]); G_msg(s,3,4,9,14,m[14],m[15]);
            for (int i=0;i<16;i++) nm[i] = m[MSG_PERM[i]];
            memcpy(m, nm, 64);
        }
    }
}

static inline uint32_t mask_hr3_s3b4(const uint32_t s0[16], const uint32_t s1[16]) {
    return ((s0[3] ^ s1[3]) >> 4) & 1u;
}
static inline uint32_t mask_hr4_dpre0(const uint32_t s0[16], const uint32_t s1[16]) {
    uint32_t d3=s0[3]^s1[3], d4=s0[4]^s1[4], d9=s0[9]^s1[9], d14=s0[14]^s1[14];
    uint32_t b_mid = rotl32(d4, 7) ^ d9;
    uint32_t d_mid = rotl32(d14, 8) ^ d3;
    return (rotl32(d_mid, 16) ^ d3 ^ b_mid) & 1u;
}

/* Part A: High-statistics N=2^28 PNB replication + DIRECT end-to-end eps_joint vs eps_d * eps_a! */
static void run_part_a_pnb_composition(int HR_mid, int HR_tot, int use_hr4_mask, double th_best, int64_t N_high) {
    const int N_ind = 1 << 18;
    double gamma[256];
    #pragma omp parallel for schedule(dynamic)
    for (int kb = 0; kb < 256; kb++) {
        int kw = kb/32, kbit = kb%32; uint32_t km = 1u << kbit;
        cc_rng_t rng; cc_init(&rng, 0xA1000000ULL + HR_mid*1000 + HR_tot*100 + kb, kb + 11);
        int64_t same = 0;
        for (int n = 0; n < N_ind; n++) {
            uint32_t s0[16], s1[16], b0[16], b1[16];
            for (int i=0;i<8;i++) s0[i] = cc_u32(&rng);
            s0[8]=IV[0]; s0[9]=IV[1]; s0[10]=IV[2]; s0[11]=IV[3];
            uint64_t t = (0x8ULL<<54) | (cc_u64(&rng) & ((1ULL<<54)-1));
            s0[12]=(uint32_t)t; s0[13]=(uint32_t)(t>>32); s0[14]=0; s0[15]=27;
            memcpy(s1, s0, 64); s1[12] ^= (1u<<15);
            b3_fwd_m0(s0, 0, HR_mid); b3_fwd_m0(s1, 0, HR_mid);
            uint32_t tb = use_hr4_mask ? mask_hr4_dpre0(s0,s1) : mask_hr3_s3b4(s0,s1);
            b3_fwd_m0(s0, HR_mid, HR_tot); b3_fwd_m0(s1, HR_mid, HR_tot);
            memcpy(b0, s0, 64); memcpy(b1, s1, 64);
            b0[kw]^=km; b0[kw+8]^=km; b1[kw]^=km; b1[kw+8]^=km;
            b3_bwd_m0(b0, HR_tot, HR_mid); b3_bwd_m0(b1, HR_tot, HR_mid);
            uint32_t ab = use_hr4_mask ? mask_hr4_dpre0(b0,b1) : mask_hr3_s3b4(b0,b1);
            if (ab == tb) same++;
        }
        gamma[kb] = 2.0 * (double)same / N_ind - 1.0;
    }

    uint32_t pnb_mask[8] = {0};
    int npnb = 0;
    for (int kb=0;kb<256;kb++) if (fabs(gamma[kb]) >= th_best) { pnb_mask[kb/32] |= (1u<<(kb%32)); npnb++; }
    int m_sig = 256 - npnb;

    int64_t fwd_z = 0, bwd_same = 0, joint_z = 0;
    #pragma omp parallel reduction(+:fwd_z, bwd_same, joint_z)
    {
        int tid = omp_get_thread_num();
        int nthr = omp_get_max_threads();
        int64_t chunk = N_high / nthr;
        cc_rng_t rng; cc_init(&rng, 0xA2000000ULL + HR_mid*100 + HR_tot, (uint64_t)tid + 1);
        for (int64_t n = 0; n < chunk; n++) {
            uint32_t k[8], s0[16], s1[16], b0[16], b1[16];
            for (int i=0;i<8;i++) k[i] = cc_u32(&rng);
            memcpy(s0, k, 32); s0[8]=IV[0]; s0[9]=IV[1]; s0[10]=IV[2]; s0[11]=IV[3];
            uint64_t t = (0x8ULL<<54) | (cc_u64(&rng) & ((1ULL<<54)-1));
            s0[12]=(uint32_t)t; s0[13]=(uint32_t)(t>>32); s0[14]=0; s0[15]=27;
            memcpy(s1, s0, 64); s1[12] ^= (1u<<15);
            b3_fwd_m0(s0, 0, HR_mid); b3_fwd_m0(s1, 0, HR_mid);
            uint32_t tb = use_hr4_mask ? mask_hr4_dpre0(s0,s1) : mask_hr3_s3b4(s0,s1);
            b3_fwd_m0(s0, HR_mid, HR_tot); b3_fwd_m0(s1, HR_mid, HR_tot);
            memcpy(b0, s0, 64); memcpy(b1, s1, 64);
            for (int i=0;i<8;i++) {
                uint32_t err = k[i] & pnb_mask[i];
                b0[i]^=err; b0[i+8]^=err; b1[i]^=err; b1[i+8]^=err;
            }
            b3_bwd_m0(b0, HR_tot, HR_mid); b3_bwd_m0(b1, HR_tot, HR_mid);
            uint32_t ab = use_hr4_mask ? mask_hr4_dpre0(b0,b1) : mask_hr3_s3b4(b0,b1);
            if (tb == 0) fwd_z++;
            if (ab == tb) bwd_same++;
            if (ab == 0) joint_z++;
        }
    }
    double eps_d = 2.0*(double)fwd_z/N_high - 1.0;
    double eps_a = 2.0*(double)bwd_same/N_high - 1.0;
    double eps_j = 2.0*(double)joint_z/N_high - 1.0;
    double prod  = eps_d * eps_a;
    double ratio = (fabs(prod) > 1e-12) ? (eps_j / prod) : 0.0;
    double z_ea  = fabs(eps_a) * sqrt((double)N_high);
    double z_ej  = fabs(eps_j) * sqrt((double)N_high);
    printf("  HR=%d->%d (%.1fr) th=%.2f n_PNB=%3d m_sig=%3d N=2^%.0f | eps_d=%+.6f eps_a=%+.6f (z=%6.2f) | eps_d*eps_a=%+.6f vs TRUE eps_joint=%+.6f (z=%6.2f) | ratio=%.4f\n",
           HR_mid, HR_tot, HR_tot*0.5, th_best, npnb, m_sig, log2((double)N_high),
           eps_d, eps_a, z_ea, prod, eps_j, z_ej, ratio);
    fflush(stdout);
}

/* Part C: Simon Periodicity & Rotational-XOR Audit across HR=1..6 */
static void run_part_c_simon_rx(void) {
    printf("\n=== PART C: Quantum ARX Simon Periodicity & Rotational-XOR Audit (HR=1..6) ===\n");
    const int64_t N = 1LL << 22;
    uint64_t periods[8] = {
        1ULL, 1ULL<<7, 1ULL<<15, 1ULL<<31,
        1ULL<<32, (1ULL<<54), 0x8000000080000000ULL, 0x0101010101010101ULL
    };
    const char *pnames[8] = {"t^1","t^2^7","t^2^15","t^2^31","t^2^32","dom_bit54","msb_both","rep_byte"};
    for (int dom = 0; dom < 2; dom++) {
        const char *dname = (dom == 0) ? "0x4/0x8_m0_fold32B" : "0xA_QuadFold_b64_fold16B";
        for (int HR = 1; HR <= 6; HR++) {
            double max_z_simon = 0.0, max_p_simon = 0.0, max_z_rx = 0.0;
            const char *best_p = "";
            for (int pi = 0; pi < 8; pi++) {
                int64_t coll16 = 0, rx16 = 0;
                #pragma omp parallel reduction(+:coll16, rx16)
                {
                    int tid = omp_get_thread_num();
                    int64_t chunk = N / omp_get_max_threads();
                    cc_rng_t rng; cc_init(&rng, 0xC0000000ULL + dom*1000 + HR*100 + pi, (uint64_t)tid + 1);
                    uint32_t k[8]; for (int i=0;i<8;i++) k[i] = cc_u32(&rng);
                    for (int64_t n = 0; n < chunk; n++) {
                        uint32_t s0[16], s1[16], m0[16]={0}, m1[16]={0};
                        memcpy(s0, k, 32); s0[8]=IV[0]; s0[9]=IV[1]; s0[10]=IV[2]; s0[11]=IV[3];
                        if (dom == 0) {
                            uint64_t t0 = (0x8ULL<<54) | (cc_u64(&rng) & ((1ULL<<54)-1));
                            uint64_t t1 = t0 ^ periods[pi];
                            s0[12]=(uint32_t)t0; s0[13]=(uint32_t)(t0>>32); s0[14]=0; s0[15]=27;
                            memcpy(s1, s0, 64); s1[12]=(uint32_t)t1; s1[13]=(uint32_t)(t1>>32);
                            b3_fwd_m0(s0, 0, HR); b3_fwd_m0(s1, 0, HR);
                        } else {
                            for (int i=0;i<16;i++) m0[i] = cc_u32(&rng);
                            memcpy(m1, m0, 64);
                            m1[0] ^= (uint32_t)periods[pi]; m1[1] ^= (uint32_t)(periods[pi]>>32);
                            s0[12]=0x12345678u; s0[13]=(0xAu<<22); s0[14]=64; s0[15]=27;
                            memcpy(s1, s0, 64);
                            b3_fwd_msg(s0, m0, HR); b3_fwd_msg(s1, m1, HR);
                        }
                        uint32_t y0 = s0[0] ^ s0[8], y1 = s1[0] ^ s1[8];
                        if (((y0 ^ y1) & 0xFFFFu) == 0) coll16++;
                        if (((rotr32(y0, 1) ^ y1) & 0xFFFFu) == 0) rx16++;
                    }
                }
                double exp_c = (double)N / 65536.0;
                double sd = sqrt(exp_c * (1.0 - 1.0/65536.0));
                double z_s = fabs((double)coll16 - exp_c) / sd;
                double z_r = fabs((double)rx16 - exp_c) / sd;
                if (z_s > max_z_simon) { max_z_simon = z_s; max_p_simon = (double)coll16 / N; best_p = pnames[pi]; }
                if (z_r > max_z_rx) { max_z_rx = z_r; }
            }
            printf("  %-24s HR=%d | Simon16 max_p=%.6e (exp 1.526e-5) z=%7.2f (%-9s) | RX16 max_z=%6.2f | %s\n",
                   dname, HR, max_p_simon, max_z_simon, best_p, max_z_rx,
                   (max_z_simon > 5.0 || max_z_rx > 5.0) ? "SIGNAL" : "noise");
            fflush(stdout);
        }
    }
}

int main(void) {
    omp_set_num_threads(32);
    printf("=== BREAKTHROUGH 1.3: PNB N=2^28 + COMPOSITION + SIMON/RX AUDIT (32 threads) ===\n");
    printf("\n=== PART A: PNB High-Statistics (N=2^28) & Direct eps_joint vs eps_d*eps_a Composition ===\n");
    run_part_a_pnb_composition(3, 5, 0, 0.50, 1LL << 26);
    run_part_a_pnb_composition(4, 5, 1, 0.50, 1LL << 26);
    run_part_a_pnb_composition(4, 6, 1, 0.15, 1LL << 28);
    run_part_a_pnb_composition(4, 6, 1, 0.25, 1LL << 28);
    run_part_c_simon_rx();
    printf("\n=== DONE BREAKTHROUGH 1.3 ===\n");
    return 0;
}
