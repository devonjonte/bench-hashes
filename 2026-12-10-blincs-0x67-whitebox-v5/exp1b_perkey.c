/*
 * EXP 1B-perkey: Per-Key Fixed-P Known-Key SM-UD Uniformity Test on 0x9
 *   Tests 64 independent fixed keys P INDIVIDUALLY (never pooling histograms across keys!),
 *   with N = 2^24 samples per key (E = 256/bin across 8 x 65,536-bin 16-bit slices +
 *   128 single-bit biases per key), on BOTH 1-step 0x9 and full 3-step w=4 chains at
 *   HR in {1, 2, 3, 4, 5, 14}. Reports median and max z-score across the 64 fixed keys!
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

typedef struct { uint32_t st[16], buf[16]; int pos; } chacha_rng;
static inline void qr(uint32_t x[16], int a, int b, int c, int d) {
    x[a]+=x[b]; x[d]=rotl32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rotl32(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rotl32(x[d]^x[a], 8); x[c]+=x[d]; x[b]=rotl32(x[b]^x[c], 7);
}
static void chacha_init(chacha_rng *r, uint64_t dom, uint64_t sid) {
    const char *k = "BLINCS-0x67-SMUD-PERKEY-CHACHA20";
    r->st[0]=0x61707865u; r->st[1]=0x3320646eu; r->st[2]=0x79622d32u; r->st[3]=0x6b206574u;
    for (int i=0;i<8;i++) memcpy(&r->st[4+i], k+4*i, 4);
    r->st[12]=0; r->st[13]=(uint32_t)dom; r->st[14]=(uint32_t)sid; r->st[15]=(uint32_t)(sid>>32);
    r->pos=16;
}
static inline uint32_t chacha_u32(chacha_rng *r) {
    if (r->pos>=16) {
        uint32_t x[16]; memcpy(x,r->st,64);
        for (int i=0;i<10;i++) {
            qr(x,0,4,8,12); qr(x,1,5,9,13); qr(x,2,6,10,14); qr(x,3,7,11,15);
            qr(x,0,5,10,15); qr(x,1,6,11,12); qr(x,2,7,8,13); qr(x,3,4,9,14);
        }
        for (int i=0;i<16;i++) r->buf[i]=x[i]+r->st[i];
        if (++r->st[12]==0) r->st[13]++;
        r->pos=0;
    }
    return r->buf[r->pos++];
}
static inline void G(uint32_t s[16], int a, int b, int c, int d, uint32_t mx, uint32_t my) {
    s[a]=s[a]+s[b]+mx; s[d]=rotr32(s[d]^s[a],16); s[c]=s[c]+s[d]; s[b]=rotr32(s[b]^s[c],12);
    s[a]=s[a]+s[b]+my; s[d]=rotr32(s[d]^s[a], 8); s[c]=s[c]+s[d]; s[b]=rotr32(s[b]^s[c], 7);
}
static inline void b3(const uint32_t cv[8], const uint32_t msg_in[16], int r_half, uint32_t out4[4]) {
    uint32_t s[16] = { cv[0],cv[1],cv[2],cv[3],cv[4],cv[5],cv[6],cv[7], IV[0],IV[1],IV[2],IV[3], 0,0,24u,27u };
    uint32_t m[16], tmp[16];
    for (int i=0;i<16;i++) m[i]=msg_in[i];
    for (int hr=0;hr<r_half;hr++) {
        if ((hr&1)==0) {
            G(s,0,4,8,12,m[0],m[1]); G(s,1,5,9,13,m[2],m[3]);
            G(s,2,6,10,14,m[4],m[5]); G(s,3,7,11,15,m[6],m[7]);
        } else {
            G(s,0,5,10,15,m[8],m[9]); G(s,1,6,11,12,m[10],m[11]);
            G(s,2,7,8,13,m[12],m[13]); G(s,3,4,9,14,m[14],m[15]);
            if (hr+1<r_half) {
                for (int i=0;i<16;i++) tmp[i]=m[PERM[i]];
                for (int i=0;i<16;i++) m[i]=tmp[i];
            }
        }
    }
    for (int i=0;i<4;i++) out4[i]=s[i]^s[i+8];
}
static int cmp_d(const void *a, const void *b) { double x=*(const double*)a, y=*(const double*)b; return (x>y)-(x<y); }

int main(void) {
    const int n_keys = 64;
    const uint64_t N_k = 1ULL << 24; /* 16.77M per fixed key -> E = 256/bin */
    const int hrs[] = {1, 2, 3, 4, 5, 14};
    printf("EXP 1B-perkey: Fixed-Key Known-Key SM-UD on 0x9 (64 keys tested INDIVIDUALLY, N=2^24/key, E=256/bin)\n");
    printf("Mode       | HR | med_1b_z  max_1b_z | med_G_z    max_G_z   | keys>5sig | verdict\n");
    printf("-----------+----+--------------------+----------------------+-----------+--------\n");
    for (int steps = 1; steps <= 3; steps += 2) {
        const char *mname = (steps == 1) ? "0x9_1step" : "0x9_w4_3st";
        for (int hi = 0; hi < 6; hi++) {
            int hr = hrs[hi];
            double z1[64], zg[64];
            #pragma omp parallel for schedule(dynamic, 1)
            for (int k = 0; k < n_keys; k++) {
                uint32_t *hist = (uint32_t *)calloc(8ULL * 65536ULL, sizeof(uint32_t));
                int64_t b1[128] = {0};
                chacha_rng rng;
                chacha_init(&rng, 77000ULL + (uint64_t)(steps * 16 + hi), (uint64_t)k);
                uint32_t key[8]; for (int i=0;i<8;i++) key[i]=chacha_u32(&rng);
                uint32_t alo = chacha_u32(&rng) & 0xFFFFFFF0u;
                uint32_t ahi = (chacha_u32(&rng) & 0x000FFFFFu) | 0x67900000u;
                uint32_t m[16]={0}, out[4]; m[5]=ahi;
                for (uint64_t s = 0; s < N_k; s++) {
                    m[0]=chacha_u32(&rng); m[1]=chacha_u32(&rng); m[2]=chacha_u32(&rng); m[3]=chacha_u32(&rng);
                    for (int st = 0; st < steps; st++) {
                        m[4] = alo | (uint32_t)st;
                        b3(key, m, hr, out);
                        m[0]=out[0]; m[1]=out[1]; m[2]=out[2]; m[3]=out[3];
                    }
                    for (int w=0;w<4;w++) {
                        hist[(2*w)*65536ULL + (out[w]&0xFFFFu)]++;
                        hist[(2*w+1)*65536ULL + (out[w]>>16)]++;
                        uint32_t v = out[w];
                        for (int b=0;b<32;b++) b1[32*w+b] += (v>>b)&1u;
                    }
                }
                double m1 = 0.0;
                for (int i=0;i<128;i++) {
                    double z = fabs(2.0*((double)b1[i]/(double)N_k) - 1.0) * sqrt((double)N_k);
                    if (z > m1) m1 = z;
                }
                double E = (double)N_k / 65536.0, df = 65535.0, mg = -1e9;
                for (int sl=0;sl<8;sl++) {
                    double Gstat = 0.0;
                    uint32_t *h = hist + (size_t)sl * 65536ULL;
                    for (int bin=0;bin<65536;bin++) if (h[bin]>0) { double o=h[bin]; Gstat += 2.0*o*log(o/E); }
                    double gz = (Gstat - df) / sqrt(2.0 * df);
                    if (gz > mg) mg = gz;
                }
                z1[k] = m1; zg[k] = mg;
                free(hist);
            }
            int hits = 0;
            for (int k=0;k<n_keys;k++) if (z1[k] > 5.0 || zg[k] > 5.0) hits++;
            qsort(z1, n_keys, sizeof(double), cmp_d);
            qsort(zg, n_keys, sizeof(double), cmp_d);
            printf("%-10s | %2d | %8.2f  %8.2f | %+9.2f  %+9.2f | %4d / 64 | %s\n",
                   mname, hr, 0.5*(z1[31]+z1[32]), z1[63], 0.5*(zg[31]+zg[32]), zg[63],
                   hits, (hits > 0 && (z1[63] > 5.5 || zg[63] > 5.5)) ? "SIGNAL" : "noise ");
            fflush(stdout);
        }
    }
    return 0;
}
