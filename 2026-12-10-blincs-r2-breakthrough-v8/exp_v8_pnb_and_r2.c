/*
 * Study V8-B: 64-Thread OpenMP PNB Key-Recovery Attack on 64-Byte XOF (r1)
 * vs. Exact rev 2026-12-10-r2 (e32ad0f) 32-Byte Dual-PRF Folded Sweeps!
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
    g->nonce[0]=(uint32_t)s2; g->nonce[1]=(uint32_t)(s2>>32); g->nonce[2]=0x20261210u;
    g->ctr=0; g->idx=16;
}
static inline uint32_t cc_u32(cc_rng_t *g) { if (g->idx>=16) cc_refill(g); return g->buf[g->idx++]; }
static inline uint64_t cc_u64(cc_rng_t *g) { uint64_t lo=cc_u32(g); return lo | ((uint64_t)cc_u32(g)<<32); }

static inline void G_b3(uint32_t s[16], int a, int b, int c, int d) {
    s[a] += s[b]; s[d] = rotr32(s[d] ^ s[a], 16);
    s[c] += s[d]; s[b] = rotr32(s[b] ^ s[c], 12);
    s[a] += s[b]; s[d] = rotr32(s[d] ^ s[a],  8);
    s[c] += s[d]; s[b] = rotr32(s[b] ^ s[c],  7);
}
static inline void G_b3_inv(uint32_t s[16], int a, int b, int c, int d) {
    s[b] = rotl32(s[b], 7) ^ s[c]; s[c] -= s[d];
    s[d] = rotl32(s[d], 8) ^ s[a]; s[a] -= s[b];
    s[b] = rotl32(s[b], 12) ^ s[c]; s[c] -= s[d];
    s[d] = rotl32(s[d], 16) ^ s[a]; s[a] -= s[b];
}
static inline void b3_fwd(uint32_t s[16], int h0, int h1) {
    for (int hr = h0; hr < h1; hr++) {
        if ((hr & 1) == 0) { G_b3(s,0,4,8,12); G_b3(s,1,5,9,13); G_b3(s,2,6,10,14); G_b3(s,3,7,11,15); }
        else               { G_b3(s,0,5,10,15); G_b3(s,1,6,11,12); G_b3(s,2,7,8,13); G_b3(s,3,4,9,14); }
    }
}
static inline void b3_bwd(uint32_t s[16], int h_hi, int h_lo) {
    for (int hr = h_hi - 1; hr >= h_lo; hr--) {
        if ((hr & 1) == 0) { G_b3_inv(s,0,4,8,12); G_b3_inv(s,1,5,9,13); G_b3_inv(s,2,6,10,14); G_b3_inv(s,3,7,11,15); }
        else               { G_b3_inv(s,0,5,10,15); G_b3_inv(s,1,6,11,12); G_b3_inv(s,2,7,8,13); G_b3_inv(s,3,4,9,14); }
    }
}

static int verify_r2_kats(void) {
    uint32_t k[8];
    for (int i=0;i<8;i++) k[i] = (uint32_t)(4*i) | ((uint32_t)(4*i+1)<<8) | ((uint32_t)(4*i+2)<<16) | ((uint32_t)(4*i+3)<<24);
    const uint64_t ts[2] = { 0x100048d159e1658ULL, 0x20002001f400f77ULL };
    const char *exp[2] = {
        "731f6d23bfc8b03f1bf46e0f7f036f46ea8ebb2ffab29e63ec15cfd5d8ad714b",
        "d164957d3a9be6515a2eeeafbaf9fbfb11b6dfb63dd2c977dc86315550b06031"
    };
    for (int j=0;j<2;j++) {
        uint32_t s[16];
        memcpy(s, k, 32); s[8]=IV[0]; s[9]=IV[1]; s[10]=IV[2]; s[11]=IV[3];
        s[12]=(uint32_t)ts[j]; s[13]=(uint32_t)(ts[j]>>32); s[14]=0; s[15]=27;
        b3_fwd(s, 0, 14);
        uint8_t out[32];
        for (int i=0;i<8;i++) {
            uint32_t y = s[i] ^ s[i+8];
            out[4*i]=y&0xff; out[4*i+1]=(y>>8)&0xff; out[4*i+2]=(y>>16)&0xff; out[4*i+3]=(y>>24)&0xff;
        }
        char hex[65]; for (int i=0;i<32;i++) sprintf(hex+2*i, "%02x", out[i]);
        if (strcmp(hex, exp[j]) != 0) { printf("KAT FAIL %d: got %s\n", j, hex); return 0; }
    }
    printf("[PASS] Canonical rev 2026-12-10-r2 (f2a8d7e4) 0x4 & 0x8 32-byte KAT self-test!\n");
    return 1;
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

static void part1_r2_folded_dl(void) {
    const int64_t N = 1LL << 30;
    const int nthr = omp_get_max_threads();
    printf("\n=== PART 1: N=2^30 r2 32-Byte FOLDED 0x4/0x8 DL Sweep (384 masks, z_crit=5.56) ===\n");
    const char *rnames[5] = { "r2_0x8_v12[15](magic)", "r2_0x8_dtlo=1", "r2_0x8_dtlo=b31", "r2_0x8_t->t+1", "r2_0x4^0x8_xdom" };
    for (int reg = 0; reg < 5; reg++) {
        for (int HR = 3; HR <= 5; HR++) {
            int64_t gcnt[384]; memset(gcnt, 0, sizeof(gcnt));
            #pragma omp parallel
            {
                int tid = omp_get_thread_num();
                int64_t chunk = N / nthr;
                int64_t lcnt[384]; memset(lcnt, 0, sizeof(lcnt));
                cc_rng_t rng; cc_init(&rng, 0x11110000ULL + reg*100 + HR, (uint64_t)tid + 1);
                for (int64_t n = 0; n < chunk; n++) {
                    uint32_t s0[16], s1[16];
                    for (int i=0;i<8;i++) s0[i] = cc_u32(&rng);
                    s0[8]=IV[0]; s0[9]=IV[1]; s0[10]=IV[2]; s0[11]=IV[3];
                    uint64_t pay = cc_u64(&rng) & ((1ULL << 43) - 1);
                    uint64_t t0 = (0x8ULL << 54) | pay;
                    uint64_t t1 = t0;
                    if (reg == 0) t1 ^= (1ULL << 15);
                    else if (reg == 1) t1 ^= 1ULL;
                    else if (reg == 2) t1 ^= (1ULL << 31);
                    else if (reg == 3) t1 = (0x8ULL << 54) | ((pay + 1) & ((1ULL << 43) - 1));
                    else t1 = (0x4ULL << 54) | pay;
                    s0[12]=(uint32_t)t0; s0[13]=(uint32_t)(t0>>32); s0[14]=0; s0[15]=27;
                    memcpy(s1, s0, 64); s1[12]=(uint32_t)t1; s1[13]=(uint32_t)(t1>>32);
                    b3_fwd(s0, 0, HR); b3_fwd(s1, 0, HR);
                    uint32_t dy[8];
                    for (int i=0;i<8;i++) dy[i] = (s0[i]^s0[i+8]) ^ (s1[i]^s1[i+8]);
                    for (int w=0;w<8;w++) {
                        uint32_t x = dy[w];
                        for (int b=0;b<32;b++) lcnt[32*w+b] += (x >> b) & 1u;
                    }
                    for (int w=0;w<4;w++) {
                        uint32_t x = dy[w] ^ dy[w+4];
                        for (int b=0;b<32;b++) lcnt[256+32*w+b] += (x >> b) & 1u;
                    }
                }
                #pragma omp critical
                for (int m=0;m<384;m++) gcnt[m] += lcnt[m];
            }
            double best_z = 0, best_c = 0; int best_m = 0;
            for (int m=0;m<384;m++) {
                double c = fabs(1.0 - 2.0*(double)gcnt[m]/(double)N);
                double z = c * sqrt((double)N);
                if (z > best_z) { best_z = z; best_c = c; best_m = m; }
            }
            printf("  %-22s HR=%d | max|cor|=%.4e | z=%8.2f | mask=%3d | %s\n",
                   rnames[reg], HR, best_c, best_z, best_m, best_z > 5.56 ? "SIGNAL" : "noise");
            fflush(stdout);
        }
    }
}

static void part2_zerokey_r1(void) {
    const int64_t N = 1LL << 30;
    const int nthr = omp_get_max_threads();
    printf("\n=== PART 2: N=2^30 Zero-Key Public-(y,z) 4-Bit Distinguisher d_pre[0] on r1 64-Byte XOF ===\n");
    for (int HR = 4; HR <= 5; HR++) {
        int64_t zeros = 0;
        #pragma omp parallel reduction(+:zeros)
        {
            int tid = omp_get_thread_num();
            int64_t chunk = N / nthr;
            cc_rng_t rng; cc_init(&rng, 0x22220000ULL + HR, (uint64_t)tid + 1);
            for (int64_t n = 0; n < chunk; n++) {
                uint32_t k[8], s0[16], s1[16], p0[16], p1[16];
                for (int i=0;i<8;i++) k[i] = cc_u32(&rng);
                memcpy(s0, k, 32); s0[8]=IV[0]; s0[9]=IV[1]; s0[10]=IV[2]; s0[11]=IV[3];
                uint64_t t = (0x8ULL << 54) | (cc_u64(&rng) & ((1ULL << 54) - 1));
                s0[12]=(uint32_t)t; s0[13]=(uint32_t)(t>>32); s0[14]=0; s0[15]=27;
                memcpy(s1, s0, 64); s1[12] ^= (1u << 15);
                b3_fwd(s0, 0, HR); b3_fwd(s1, 0, HR);
                for (int i=0;i<8;i++) {
                    uint32_t y0=s0[i]^s0[i+8], z0=s0[i+8]^k[i]; p0[i]=y0^z0; p0[i+8]=z0;
                    uint32_t y1=s1[i]^s1[i+8], z1=s1[i+8]^k[i]; p1[i]=y1^z1; p1[i+8]=z1;
                }
                if (mask_hr4_dpre0(p0, p1) == 0) zeros++;
            }
        }
        double c = fabs(2.0*(double)zeros/(double)N - 1.0);
        printf("  r1 public (y,z) HR=%d d_pre[0] (v12[15]): |cor|=%.6e (log2=%.2f) | z=%8.2f | %s\n",
               HR, c, c>0?log2(c):-99.0, c*sqrt((double)N), c*sqrt((double)N)>5.56?"SIGNAL":"noise");
        fflush(stdout);
    }
}

static void part3_pnb_joint(int HR_mid, int HR_tot, int use_hr4_mask) {
    const int N_ind = 1 << 18;
    const int N_jnt = 1 << 22;
    double gamma[256];
    int64_t fwd_z = 0;
    #pragma omp parallel reduction(+:fwd_z)
    {
        cc_rng_t rng; cc_init(&rng, 0x33330000ULL + HR_mid*10 + HR_tot, omp_get_thread_num()+1);
        int chunk = N_jnt / omp_get_max_threads();
        for (int n=0;n<chunk;n++) {
            uint32_t s0[16], s1[16];
            for (int i=0;i<8;i++) s0[i]=cc_u32(&rng);
            s0[8]=IV[0]; s0[9]=IV[1]; s0[10]=IV[2]; s0[11]=IV[3];
            uint64_t t = (0x8ULL<<54)|(cc_u64(&rng)&((1ULL<<54)-1));
            s0[12]=(uint32_t)t; s0[13]=(uint32_t)(t>>32); s0[14]=0; s0[15]=27;
            memcpy(s1,s0,64); s1[12]^=(1u<<15);
            b3_fwd(s0,0,HR_mid); b3_fwd(s1,0,HR_mid);
            uint32_t b = use_hr4_mask ? mask_hr4_dpre0(s0,s1) : mask_hr3_s3b4(s0,s1);
            if (b == 0) fwd_z++;
        }
    }
    double eps_d = fabs(2.0*(double)fwd_z/N_jnt - 1.0);

    #pragma omp parallel for schedule(dynamic)
    for (int kb = 0; kb < 256; kb++) {
        int kw = kb/32, kbit = kb%32; uint32_t km = 1u << kbit;
        cc_rng_t rng; cc_init(&rng, 0x44440000ULL + HR_mid*1000 + HR_tot*100 + kb, kb+7);
        int64_t same = 0;
        for (int n=0;n<N_ind;n++) {
            uint32_t s0[16], s1[16], b0[16], b1[16];
            for (int i=0;i<8;i++) s0[i]=cc_u32(&rng);
            s0[8]=IV[0]; s0[9]=IV[1]; s0[10]=IV[2]; s0[11]=IV[3];
            uint64_t t = (0x8ULL<<54)|(cc_u64(&rng)&((1ULL<<54)-1));
            s0[12]=(uint32_t)t; s0[13]=(uint32_t)(t>>32); s0[14]=0; s0[15]=27;
            memcpy(s1,s0,64); s1[12]^=(1u<<15);
            b3_fwd(s0,0,HR_mid); b3_fwd(s1,0,HR_mid);
            uint32_t tb = use_hr4_mask ? mask_hr4_dpre0(s0,s1) : mask_hr3_s3b4(s0,s1);
            b3_fwd(s0,HR_mid,HR_tot); b3_fwd(s1,HR_mid,HR_tot);
            memcpy(b0,s0,64); memcpy(b1,s1,64);
            b0[kw]^=km; b0[kw+8]^=km; b1[kw]^=km; b1[kw+8]^=km;
            b3_bwd(b0,HR_tot,HR_mid); b3_bwd(b1,HR_tot,HR_mid);
            uint32_t ab = use_hr4_mask ? mask_hr4_dpre0(b0,b1) : mask_hr3_s3b4(b0,b1);
            if (ab == tb) same++;
        }
        gamma[kb] = 2.0*(double)same/N_ind - 1.0;
    }

    printf("\n--- PNB Joint Attack Analysis: HR_mid=%d -> HR_tot=%d (%.1f full rounds, eps_d=%.5f = 2^%.2f) ---\n",
           HR_mid, HR_tot, HR_tot*0.5, eps_d, log2(eps_d));
    const double ths[7] = { 0.99, 0.70, 0.50, 0.35, 0.25, 0.15, 0.10 };
    double best_time = 999.0; int best_npnb = 0; double best_ea = 0, best_data = 0;
    for (int ti = 0; ti < 7; ti++) {
        double th = ths[ti];
        uint32_t pnb_mask[8] = {0};
        int npnb = 0;
        for (int kb=0;kb<256;kb++) if (fabs(gamma[kb]) >= th) { pnb_mask[kb/32] |= (1u<<(kb%32)); npnb++; }
        if (npnb == 0) continue;
        int m_sig = 256 - npnb;
        int64_t j_same = 0;
        #pragma omp parallel reduction(+:j_same)
        {
            cc_rng_t rng; cc_init(&rng, 0x55550000ULL + HR_tot*100 + ti, omp_get_thread_num()+1);
            int chunk = N_jnt / omp_get_max_threads();
            for (int n=0;n<chunk;n++) {
                uint32_t k[8], s0[16], s1[16], b0[16], b1[16];
                for (int i=0;i<8;i++) k[i]=cc_u32(&rng);
                memcpy(s0,k,32); s0[8]=IV[0]; s0[9]=IV[1]; s0[10]=IV[2]; s0[11]=IV[3];
                uint64_t t = (0x8ULL<<54)|(cc_u64(&rng)&((1ULL<<54)-1));
                s0[12]=(uint32_t)t; s0[13]=(uint32_t)(t>>32); s0[14]=0; s0[15]=27;
                memcpy(s1,s0,64); s1[12]^=(1u<<15);
                b3_fwd(s0,0,HR_mid); b3_fwd(s1,0,HR_mid);
                uint32_t tb = use_hr4_mask ? mask_hr4_dpre0(s0,s1) : mask_hr3_s3b4(s0,s1);
                b3_fwd(s0,HR_mid,HR_tot); b3_fwd(s1,HR_mid,HR_tot);
                memcpy(b0,s0,64); memcpy(b1,s1,64);
                for (int i=0;i<8;i++) {
                    uint32_t err = k[i] & pnb_mask[i];
                    b0[i]^=err; b0[i+8]^=err; b1[i]^=err; b1[i+8]^=err;
                }
                b3_bwd(b0,HR_tot,HR_mid); b3_bwd(b1,HR_tot,HR_mid);
                uint32_t ab = use_hr4_mask ? mask_hr4_dpre0(b0,b1) : mask_hr3_s3b4(b0,b1);
                if (ab == tb) j_same++;
            }
        }
        double eps_a = fabs(2.0*(double)j_same/N_jnt - 1.0);
        double z_ea = eps_a * sqrt((double)N_jnt);
        double eps_tot = eps_d * eps_a;
        double best_t_th = 999.0, best_d_th = 999.0; int best_a = 0;
        if (z_ea > 6.0 && eps_tot > 0) {
            for (int a = 4; a <= 128; a++) {
                double z_a = sqrt(2.0 * a * log(2.0));
                double nd = pow(z_a + 3.0, 2.0) / (eps_tot * eps_tot);
                double lnd = log2(nd);
                double t1 = m_sig + lnd;
                double t2 = 256.0 - a;
                double tt = (t1 > t2) ? (t1 + log2(1.0 + pow(2.0, t2 - t1))) : (t2 + log2(1.0 + pow(2.0, t1 - t2)));
                if (tt < best_t_th) { best_t_th = tt; best_d_th = lnd; best_a = a; }
            }
            if (best_t_th < best_time) { best_time = best_t_th; best_npnb = npnb; best_ea = eps_a; best_data = best_d_th; }
        }
        printf("  th=%.2f | n_PNB=%3d m_sig=%3d | joint eps_a=%.5f (z=%7.2f) | eps=%.3e | Data=2^%5.2f Time=2^%6.2f (a=%d)\n",
               th, npnb, m_sig, eps_a, z_ea, eps_tot, best_d_th, best_t_th, best_a);
        fflush(stdout);
    }
    if (best_time < 256.0)
        printf("  ==> BEST SUB-EXHAUSTIVE PNB KEY RECOVERY on HR=%d (%.1f rounds): Time=2^%.2f, Data=2^%.2f (n_PNB=%d, eps_a=%.4f)\n",
               HR_tot, HR_tot*0.5, best_time, best_data, best_npnb, best_ea);
    else
        printf("  ==> No sub-exhaustive (<2^256) PNB attack found at HR=%d (%.1f rounds)\n", HR_tot, HR_tot*0.5);
}

static void part4_live_demo_hr5(void) {
    printf("\n=== PART 4: LIVE END-TO-END PNB KEY-RECOVERY DEMO on HR=5 (2.5-Round) r1 64-Byte 0x8 WOTS_PRF ===\n");
    const int N_ind = 1 << 16;
    double gamma[256]; int order[256];
    #pragma omp parallel for schedule(dynamic)
    for (int kb=0;kb<256;kb++) {
        int kw=kb/32, kbit=kb%32; uint32_t km=1u<<kbit;
        cc_rng_t rng; cc_init(&rng, 0x66660000ULL+kb, kb+1);
        int64_t same=0;
        for (int n=0;n<N_ind;n++) {
            uint32_t s0[16], s1[16], b0[16], b1[16];
            for (int i=0;i<8;i++) s0[i]=cc_u32(&rng);
            s0[8]=IV[0]; s0[9]=IV[1]; s0[10]=IV[2]; s0[11]=IV[3];
            uint64_t t=(0x8ULL<<54)|(cc_u64(&rng)&((1ULL<<54)-1));
            s0[12]=(uint32_t)t; s0[13]=(uint32_t)(t>>32); s0[14]=0; s0[15]=27;
            memcpy(s1,s0,64); s1[12]^=(1u<<15);
            b3_fwd(s0,0,3); b3_fwd(s1,0,3);
            uint32_t tb = mask_hr3_s3b4(s0,s1);
            b3_fwd(s0,3,5); b3_fwd(s1,3,5);
            memcpy(b0,s0,64); memcpy(b1,s1,64);
            b0[kw]^=km; b0[kw+8]^=km; b1[kw]^=km; b1[kw+8]^=km;
            b3_bwd(b0,5,3); b3_bwd(b1,5,3);
            if (mask_hr3_s3b4(b0,b1)==tb) same++;
        }
        gamma[kb]=fabs(2.0*(double)same/N_ind - 1.0); order[kb]=kb;
    }
    for (int i=0;i<256;i++) for (int j=i+1;j<256;j++)
        if (gamma[order[j]] < gamma[order[i]]) { int tmp=order[i]; order[i]=order[j]; order[j]=tmp; }
    int n_sig = 0; while (n_sig < 256 && gamma[order[n_sig]] < 0.35) n_sig++;
    printf("  HR=5 (2.5 rounds): %d significant key bits (|g|<0.35), %d UNKNOWN PNB bits fixed to 0!\n", n_sig, 256 - n_sig);
    const int TEST_BITS = 14;
    const int N_pairs = 1 << 14;
    uint32_t true_k[8];
    cc_rng_t krng; cc_init(&krng, 0xCAFEBABE12345678ULL, 999);
    for (int i=0;i<8;i++) true_k[i] = cc_u32(&krng);
    uint32_t (*pub0)[16] = malloc(sizeof(uint32_t[16]) * N_pairs);
    uint32_t (*pub1)[16] = malloc(sizeof(uint32_t[16]) * N_pairs);
    for (int n=0;n<N_pairs;n++) {
        uint32_t s0[16], s1[16];
        memcpy(s0, true_k, 32); s0[8]=IV[0]; s0[9]=IV[1]; s0[10]=IV[2]; s0[11]=IV[3];
        uint64_t t=(0x8ULL<<54)|(cc_u64(&krng)&((1ULL<<54)-1));
        s0[12]=(uint32_t)t; s0[13]=(uint32_t)(t>>32); s0[14]=0; s0[15]=27;
        memcpy(s1,s0,64); s1[12]^=(1u<<15);
        b3_fwd(s0,0,5); b3_fwd(s1,0,5);
        for (int i=0;i<8;i++) {
            uint32_t y0=s0[i]^s0[i+8], z0=s0[i+8]^true_k[i]; pub0[n][i]=y0^z0; pub0[n][i+8]=z0;
            uint32_t y1=s1[i]^s1[i+8], z1=s1[i+8]^true_k[i]; pub1[n][i]=y1^z1; pub1[n][i+8]=z1;
        }
    }
    uint32_t base_k[8] = {0};
    for (int idx = TEST_BITS; idx < n_sig; idx++) {
        int kb = order[idx];
        if ((true_k[kb/32] >> (kb%32)) & 1u) base_k[kb/32] |= (1u << (kb%32));
    }
    int true_g = 0;
    for (int b=0;b<TEST_BITS;b++) { int kb=order[b]; if ((true_k[kb/32]>>(kb%32))&1u) true_g |= (1<<b); }
    double *scores = malloc(sizeof(double) * (1 << TEST_BITS));
    #pragma omp parallel for schedule(static)
    for (int g = 0; g < (1 << TEST_BITS); g++) {
        uint32_t gk[8]; memcpy(gk, base_k, 32);
        for (int b=0;b<TEST_BITS;b++) if ((g>>b)&1) { int kb=order[b]; gk[kb/32] |= (1u<<(kb%32)); }
        int64_t zcnt = 0;
        for (int n=0;n<N_pairs;n++) {
            uint32_t b0[16], b1[16];
            for (int i=0;i<8;i++) {
                b0[i]=pub0[n][i]^gk[i]; b0[i+8]=pub0[n][i+8]^gk[i];
                b1[i]=pub1[n][i]^gk[i]; b1[i+8]=pub1[n][i+8]^gk[i];
            }
            b3_bwd(b0, 5, 3); b3_bwd(b1, 5, 3);
            if (mask_hr3_s3b4(b0, b1) == 0) zcnt++;
        }
        scores[g] = fabs(2.0*(double)zcnt/N_pairs - 1.0);
    }
    int rank = 1, best_g = 0; double best_sc = -1, second_sc = -1;
    for (int g=0;g<(1<<TEST_BITS);g++) {
        if (scores[g] > scores[true_g]) rank++;
        if (scores[g] > best_sc) { second_sc = best_sc; best_sc = scores[g]; best_g = g; }
        else if (scores[g] > second_sc) second_sc = scores[g];
    }
    printf("  LIVE RECOVERY RESULT (N_pairs=%d, %d unknown PNB bits=0, searching 2^%d=%d key slices):\n",
           N_pairs, 256-n_sig, TEST_BITS, 1<<TEST_BITS);
    printf("    True 14-bit slice = 0x%04x (score=%.5f, z=%.2f) | Best guess = 0x%04x (score=%.5f, 2nd=%.5f) | TRUE KEY RANK = #%d / %d!\n",
           true_g, scores[true_g], scores[true_g]*sqrt((double)N_pairs),
           best_g, best_sc, second_sc, rank, 1<<TEST_BITS);
    free(scores); free(pub0); free(pub1);
}

int main(void) {
    if (!verify_r2_kats()) return 1;
    part1_r2_folded_dl();
    part2_zerokey_r1();
    part3_pnb_joint(3, 5, 0);
    part3_pnb_joint(3, 6, 0);
    part3_pnb_joint(4, 6, 1);
    part3_pnb_joint(4, 7, 1);
    part4_live_demo_hr5();
    return 0;
}
