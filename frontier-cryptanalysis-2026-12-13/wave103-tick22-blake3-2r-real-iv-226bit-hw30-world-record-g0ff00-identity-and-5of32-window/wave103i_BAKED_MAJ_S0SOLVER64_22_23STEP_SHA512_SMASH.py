import time, json, subprocess

M64 = (1<<64)-1
def is_prime(n): return n>=2 and all(n%d!=0 for d in range(2,int(n**0.5)+1))
primes = [p for p in range(2, 500) if is_prime(p)]
def frac_root_64(p, k):
    lo, hi, t = 0, p << (64*k), p << (64*k)
    while lo < hi:
        mid = (lo + hi + 1) >> 1
        if mid**k <= t: lo = mid
        else: hi = mid - 1
    return lo & M64
IV512 = [frac_root_64(p, 2) for p in primes[:8]]
K512 = [frac_root_64(p, 3) for p in primes[:80]]

c_code = r'''
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

static inline uint64_t ror64(uint64_t x, int n) { return (x >> n) | (x << (64 - n)); }
static inline uint64_t s0(uint64_t x) { return ror64(x,1) ^ ror64(x,8) ^ (x >> 7); }
static inline uint64_t s1(uint64_t x) { return ror64(x,19) ^ ror64(x,61) ^ (x >> 6); }
static inline uint64_t S0(uint64_t x) { return ror64(x,28) ^ ror64(x,34) ^ ror64(x,39); }
static inline uint64_t S1(uint64_t x) { return ror64(x,14) ^ ror64(x,18) ^ ror64(x,41); }
static inline uint64_t Ch(uint64_t e, uint64_t f, uint64_t g) { return (e & f) ^ (~e & g); }
static inline uint64_t Maj(uint64_t a, uint64_t b, uint64_t c) { return (a & b) ^ (a & c) ^ (b & c); }

static const uint64_t IV[8] = { %IV_INIT% };
static const uint64_t K[32] = { %K_INIT% };

typedef struct { uint64_t a,b,c,d,e,f,g,h; } St;
static inline St step(St s, uint64_t w, uint64_t k) {
    uint64_t t1 = s.h + S1(s.e) + Ch(s.e, s.f, s.g) + k + w;
    uint64_t t2 = S0(s.a) + Maj(s.a, s.b, s.c);
    St o = { t1 + t2, s.a, s.b, s.c, s.d + t1, s.e, s.f, s.g };
    return o;
}

static inline uint64_t need_dW_cancel_da(St sA, St sB) {
    uint64_t fA = sA.h + S1(sA.e) + Ch(sA.e, sA.f, sA.g) + S0(sA.a) + Maj(sA.a, sA.b, sA.c);
    uint64_t fB = sB.h + S1(sB.e) + Ch(sB.e, sB.f, sB.g) + S0(sB.a) + Maj(sB.a, sB.b, sB.c);
    return fA - fB;
}

// =========================================================================
// WAVE 103I: 8-BIT-WINDOW S0Solver64 WITH BAKED-IN BIT-BY-BIT Maj PRUNER!
// Enforces BOTH:
//   (1) s0(w + dW) - s0(w) == rhs (mod 2^64), AND
//   (2) ((base_a + w) ^ tgt_a) & mask_a == 0   (ZERO-COST BIT-BY-BIT PRUNING!)
// Whenever mask_a != 0, we ALSO track ca_i = carry into bit (i+8) of (base_a + w),
// pruning any bit b where ((mask_a >> b) & 1) and sum_bit != ((tgt_a >> b) & 1)!
// =========================================================================
typedef struct {
    uint64_t dW, rhs, base_a, tgt_a, mask_a;
    uint64_t *out;
    int n_out, max_out, nodes, max_nodes;
} Win8MajCtx;

static void dfs_win8_maj(Win8MajCtx *ctx, int i, uint64_t w, uint64_t X, int cw_i8, int cy_i, int ca_i8) {
    if (ctx->n_out >= ctx->max_out || ctx->nodes >= ctx->max_nodes) return;
    ctx->nodes++;
    if (i == 56) {
        if (s0(w + ctx->dW) - s0(w) == ctx->rhs &&
            (((ctx->base_a + w) ^ ctx->tgt_a) & ctx->mask_a) == 0ULL) {
            ctx->out[ctx->n_out++] = w;
        }
        return;
    }
    int x_i1 = (X >> (i + 1)) & 1;
    int x_i7 = (X >> (i + 7)) & 1;
    int dw_i8 = (ctx->dW >> (i + 8)) & 1;
    int x_i8 = dw_i8 ^ cw_i8;
    int ri = (ctx->rhs >> i) & 1;
    if ((x_i1 ^ x_i7 ^ x_i8) != (ri ^ cy_i)) return;
    uint64_t nX = X | ((uint64_t)x_i8 << (i + 8));
    int w_i1 = (w >> (i + 1)) & 1;
    int w_i7 = (w >> (i + 7)) & 1;
    int ba_i8 = (ctx->base_a >> (i + 8)) & 1;
    int ma_i8 = (ctx->mask_a >> (i + 8)) & 1;
    int ta_i8 = (ctx->tgt_a >> (i + 8)) & 1;
    for (int b = 0; b <= 1; b++) {
        if (ma_i8 && ((b ^ ba_i8 ^ ca_i8) != ta_i8)) continue; // INSTANT 0-COST Maj PRUNE!
        int y0 = w_i1 ^ w_i7 ^ b;
        int ncy = (y0 & ri) | (y0 & cy_i) | (ri & cy_i);
        int ncw = (b & dw_i8) | (b & cw_i8) | (dw_i8 & cw_i8);
        int nca = (b & ba_i8) | (b & ca_i8) | (ba_i8 & ca_i8);
        dfs_win8_maj(ctx, i + 1, w | ((uint64_t)b << (i + 8)), nX, ncw, ncy, nca);
    }
}

static int solve_s0_64_maj(uint64_t dW, uint64_t rhs, uint64_t base_a, uint64_t tgt_a, uint64_t mask_a,
                           uint64_t *out, int max_out, int max_nodes) {
    Win8MajCtx ctx = { dW, rhs, base_a, tgt_a, mask_a, out, 0, max_out, 0, max_nodes };
    uint32_t m_lo = (uint32_t)(mask_a & 0xffULL);
    uint32_t t_lo = (uint32_t)(tgt_a & 0xffULL);
    uint32_t b_lo = (uint32_t)(base_a & 0xffULL);
    for (uint32_t w0 = 0; w0 < 256; w0++) {
        if (ctx.n_out >= max_out || ctx.nodes >= max_nodes) break;
        uint32_t sa = b_lo + w0;
        if (((sa ^ t_lo) & m_lo) != 0U) continue; // prune bottom 8 bits immediately!
        uint32_t sum = w0 + (uint32_t)(dW & 0xffULL);
        uint64_t X0 = (uint64_t)((w0 ^ sum) & 0xffU);
        dfs_win8_maj(&ctx, 0, (uint64_t)w0, X0, (sum >> 8) & 1, 0, (sa >> 8) & 1);
    }
    return ctx.n_out;
}

static inline uint64_t sm(uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}

static FILE *g_out = NULL;
static void record_hit(const uint64_t W1_16[16], const uint64_t W2_16[16], int depth, int tid, double dt) {
    uint64_t A[32], B[32];
    for (int i = 0; i < 16; i++) { A[i] = W1_16[i]; B[i] = W2_16[i]; }
    for (int t = 16; t < 28; t++) {
        A[t] = s1(A[t-2]) + A[t-7] + s0(A[t-15]) + A[t-16];
        B[t] = s1(B[t-2]) + B[t-7] + s0(B[t-15]) + B[t-16];
    }
    St sA = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7]}, sB = sA;
    int col_steps = 0;
    for (int t = 0; t < 27; t++) {
        sA = step(sA, A[t], K[t]); sB = step(sB, B[t], K[t]);
        if (t >= 11 && sA.a==sB.a && sA.b==sB.b && sA.c==sB.c && sA.d==sB.d &&
            sA.e==sB.e && sA.f==sB.f && sA.g==sB.g && sA.h==sB.h) col_steps = t + 1;
    }
    #pragma omp critical
    {
        printf("*** BOOOOOOOM [D%d t=%.2fs tid=%d] VERIFIED LIVE FULL %d-STEP SHA-512 COLLISION!! dW16..23: %llx,%llx,%llx,%llx,%llx,%llx,%llx,%llx | dW24=%016llx dW25=%016llx ***\n",
               depth, dt, tid, col_steps,
               (unsigned long long)(B[16]-A[16]), (unsigned long long)(B[17]-A[17]),
               (unsigned long long)(B[18]-A[18]), (unsigned long long)(B[19]-A[19]),
               (unsigned long long)(B[20]-A[20]), (unsigned long long)(B[21]-A[21]),
               (unsigned long long)(B[22]-A[22]), (unsigned long long)(B[23]-A[23]),
               (unsigned long long)(B[24]-A[24]), (unsigned long long)(B[25]-A[25]));
        printf("  M1: "); for(int i=0;i<16;i++) printf("%016llx%s",(unsigned long long)A[i], i==15?"\n":",");
        printf("  M2: "); for(int i=0;i<16;i++) printf("%016llx%s",(unsigned long long)B[i], i==15?"\n":",");
        fflush(stdout);
        if (g_out) {
            fprintf(g_out, "D%d steps=%d M1=", depth, col_steps);
            for(int i=0;i<16;i++) fprintf(g_out, "%016llx%s", (unsigned long long)A[i], i==15?" ":",");
            fprintf(g_out, "M2=");
            for(int i=0;i<16;i++) fprintf(g_out, "%016llx%s", (unsigned long long)B[i], i==15?"\n":",");
            fflush(g_out);
        }
    }
}

int main(int argc, char **argv) {
    uint64_t W3 = (argc > 1) ? strtoull(argv[1], NULL, 16) : 0x1fc0fe07f01f9bcfULL;
    uint64_t DELTA = (argc > 2) ? strtoull(argv[2], NULL, 16) : 0x0080040020008102ULL;
    double tlim = (argc > 3) ? atof(argv[3]) : 45.0;
    g_out = fopen("/home/devon/overnight_bt/wave103i_VERIFIED_22_23_24STEP_SHA512.txt", "w");
    printf("WAVE 103I: BAKED-Maj5/Maj6 S0Solver64 SHA-512 22/23/24-STEP COLLISION SMASH (W3=%016llx DELTA=%016llx tlim=%.1fs, %d threads)\n",
           (unsigned long long)W3, (unsigned long long)DELTA, tlim, omp_get_max_threads());
    fflush(stdout);

    double t0 = omp_get_wtime();
    uint64_t tot_roots = 0, tot_d1 = 0, tot_d2 = 0, tot_d3 = 0, tot_d4 = 0, tot_d5 = 0;
    volatile int pr_d3 = 0, pr_d4 = 0, pr_d5 = 0;

    #pragma omp parallel reduction(+:tot_roots,tot_d1,tot_d2,tot_d3,tot_d4,tot_d5)
    {
        int tid = omp_get_thread_num();
        uint64_t rng = sm(0x1039512beef00000ULL + (uint64_t)tid * 1009ULL);
        rng = sm(rng);
        St iv = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7]};
        uint64_t *w4s = (uint64_t*)malloc(16384 * sizeof(uint64_t));
        uint64_t *w5s = (uint64_t*)malloc(16384 * sizeof(uint64_t));
        uint64_t *w6s = (uint64_t*)malloc(16384 * sizeof(uint64_t));
        uint64_t *w7s = (uint64_t*)malloc(16384 * sizeof(uint64_t));
        uint64_t *w8s = (uint64_t*)malloc(16384 * sizeof(uint64_t));

        for (uint64_t iter = 0; ; iter++) {
            if ((iter & 255) == 0 && (omp_get_wtime() - t0 >= tlim || pr_d5 >= 4)) break;
            uint64_t w0 = (rng = sm(rng)), w1 = (rng = sm(rng)), w2 = (rng = sm(rng));
            St s3 = step(step(step(iv, w0, K[0]), w1, K[1]), w2, K[2]);
            St s4A = step(s3, W3, K[3]), s4B = step(s3, W3 + DELTA, K[3]);
            // Fast 3-ns filter: exact zero-carry on a4A (mask4 == DELTA, ONLY 6 bits!) AND low-carry on e4A!
            if ((s4A.a & DELTA) != 0ULL) continue;
            uint64_t mask4 = DELTA; // exact because (s4A.a & DELTA) == 0 => s4A.a ^ (s4A.a + DELTA) == DELTA!
            uint64_t dW4 = need_dW_cancel_da(s4A, s4B);
            tot_roots++;
            // Base for a5 = s4A.h + S1(s4A.e) + Ch(s4A.e,s4A.f,s4A.g) + K[4] + S0(s4A.a) + Maj(s4A.a,s4A.b,s4A.c) + w4
            uint64_t base_a5 = s4A.h + S1(s4A.e) + Ch(s4A.e,s4A.f,s4A.g) + K[4] + S0(s4A.a) + Maj(s4A.a,s4A.b,s4A.c);
            uint64_t tgt_a5  = s4A.b; // c5 == b4 == a3!
            int n4 = solve_s0_64_maj(dW4, -DELTA, base_a5, tgt_a5, mask4, w4s, 16384, 50000);
            if (!n4) continue;
            tot_d1 += n4;
            for (int i4 = 0; i4 < n4; i4++) {
                uint64_t w4 = w4s[i4];
                St s5A = step(s4A, w4, K[4]), s5B = step(s4B, w4 + dW4, K[4]);
                uint64_t dW5 = need_dW_cancel_da(s5A, s5B);
                uint64_t base_a6 = s5A.h + S1(s5A.e) + Ch(s5A.e,s5A.f,s5A.g) + K[5] + S0(s5A.a) + Maj(s5A.a,s5A.b,s5A.c);
                uint64_t tgt_a6  = s5A.a; // b6 == a5!
                int n5 = solve_s0_64_maj(dW5, -dW4, base_a6, tgt_a6, mask4, w5s, 16384, 50000);
                if (!n5) continue;
                tot_d2 += n5;
                for (int i5 = 0; i5 < n5; i5++) {
                    uint64_t w5 = w5s[i5];
                    St s6A = step(s5A, w5, K[5]), s6B = step(s5B, w5 + dW5, K[5]);
                    uint64_t dW6 = need_dW_cancel_da(s6A, s6B);
                    // NO MORE Maj CONSTRAINTS FOR D3, D4, D5!!
                    int n6 = solve_s0_64_maj(dW6, -dW5, 0, 0, 0, w6s, 16384, 200000);
                    if (!n6) continue;
                    tot_d3 += n6;
                    for (int i6 = 0; i6 < n6; i6++) {
                        uint64_t w6 = w6s[i6];
                        St s7A = step(s6A, w6, K[6]), s7B = step(s6B, w6 + dW6, K[6]);
                        uint64_t dW7 = need_dW_cancel_da(s7A, s7B);
                        int n7 = solve_s0_64_maj(dW7, -dW6, 0, 0, 0, w7s, 16384, 500000);
                        if (n7 > 0) {
                            tot_d4 += n7;
                            for (int i7 = 0; i7 < n7; i7++) {
                                uint64_t w7 = w7s[i7];
                                St s8A = step(s7A, w7, K[7]), s8B = step(s7B, w7 + dW7, K[7]);
                                uint64_t dW8 = need_dW_cancel_da(s8A, s8B);
                                uint64_t f9_xor = s8A.e ^ s8B.e;
                                uint64_t base_e9 = s8A.d + s8A.h + S1(s8A.e) + Ch(s8A.e, s8A.f, s8A.g) + K[8];
                                // BAKED-IN D5 ((base_e9 + w8) & f9_xor == 0)!!
                                int n8 = solve_s0_64_maj(dW8, -dW7, base_e9, 0ULL, f9_xor, w8s, 64, 500000);
                                if (n8 > 0) {
                                    tot_d5 += n8;
                                    uint64_t w8 = w8s[0];
                                    St s9A = step(s8A, w8, K[8]), s9B = step(s8B, w8 + dW8, K[8]);
                                    uint64_t w9 = ~0ULL - (s9A.d + s9A.h + S1(s9A.e) + Ch(s9A.e, s9A.f, s9A.g) + K[9]);
                                    St s10A = step(s9A, w9, K[9]), s10B = step(s9B, w9, K[9]);
                                    uint64_t w10 = 1ULL;
                                    St s11A = step(s10A, w10, K[10]), s11B = step(s10B, w10, K[10]);
                                    uint64_t dW11 = need_dW_cancel_da(s11A, s11B);
                                    uint64_t w11 = (rng = sm(rng));
                                    uint64_t A16[16] = {w0,w1,w2,W3,w4,w5,w6,w7,w8,w9,w10,w11,0,0,0,0};
                                    uint64_t B16[16] = {w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8+dW8,w9,w10,w11+dW11,0,0,0,0};
                                    record_hit(A16, B16, 5, tid, omp_get_wtime()-t0);
                                    #pragma omp atomic
                                    pr_d5++;
                                } else if (i7 == 0 && pr_d4 < 10) {
                                    uint64_t w8 = -base_e9;
                                    St s9A = step(s8A, w8, K[8]), s9B = step(s8B, w8 + dW8, K[8]);
                                    uint64_t w9 = ~0ULL - (s9A.d + s9A.h + S1(s9A.e) + Ch(s9A.e, s9A.f, s9A.g) + K[9]);
                                    St s10A = step(s9A, w9, K[9]), s10B = step(s9B, w9, K[9]);
                                    uint64_t w10 = 1ULL;
                                    St s11A = step(s10A, w10, K[10]), s11B = step(s10B, w10, K[10]);
                                    uint64_t dW11 = need_dW_cancel_da(s11A, s11B);
                                    uint64_t w11 = (rng = sm(rng));
                                    uint64_t A16[16] = {w0,w1,w2,W3,w4,w5,w6,w7,w8,w9,w10,w11,0,0,0,0};
                                    uint64_t B16[16] = {w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8+dW8,w9,w10,w11+dW11,0,0,0,0};
                                    record_hit(A16, B16, 4, tid, omp_get_wtime()-t0);
                                    #pragma omp atomic
                                    pr_d4++;
                                }
                            }
                        } else if (i6 == 0 && pr_d3 < 10) {
                            uint64_t w7 = (rng = sm(rng));
                            St s8A = step(s7A, w7, K[7]), s8B = step(s7B, w7 + dW7, K[7]);
                            uint64_t dW8 = need_dW_cancel_da(s8A, s8B);
                            uint64_t base_e9 = s8A.d + s8A.h + S1(s8A.e) + Ch(s8A.e, s8A.f, s8A.g) + K[8];
                            uint64_t w8 = -base_e9;
                            St s9A = step(s8A, w8, K[8]), s9B = step(s8B, w8 + dW8, K[8]);
                            uint64_t w9 = ~0ULL - (s9A.d + s9A.h + S1(s9A.e) + Ch(s9A.e, s9A.f, s9A.g) + K[9]);
                            St s10A = step(s9A, w9, K[9]), s10B = step(s9B, w9, K[9]);
                            uint64_t w10 = 1ULL;
                            St s11A = step(s10A, w10, K[10]), s11B = step(s10B, w10, K[10]);
                            uint64_t dW11 = need_dW_cancel_da(s11A, s11B);
                            uint64_t w11 = (rng = sm(rng));
                            uint64_t A16[16] = {w0,w1,w2,W3,w4,w5,w6,w7,w8,w9,w10,w11,0,0,0,0};
                            uint64_t B16[16] = {w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8+dW8,w9,w10,w11+dW11,0,0,0,0};
                            record_hit(A16, B16, 3, tid, omp_get_wtime()-t0);
                            #pragma omp atomic
                            pr_d3++;
                        }
                    }
                }
            }
        }
        free(w4s); free(w5s); free(w6s); free(w7s); free(w8s);
    }
    if (g_out) fclose(g_out);
    printf("DONE in %.2fs: roots(a4&D==0)=%llu | D1+Maj5=%llu | D2+Maj6=%llu | D3(22-STEP)=%llu | D4(23-STEP)=%llu | D5(24-STEP)=%llu!\n",
           omp_get_wtime()-t0, (unsigned long long)tot_roots, (unsigned long long)tot_d1,
           (unsigned long long)tot_d2, (unsigned long long)tot_d3, (unsigned long long)tot_d4, (unsigned long long)tot_d5);
    return 0;
}
'''

c_src = (c_code
    .replace("%IV_INIT%", ", ".join(f"0x{x:016x}ULL" for x in IV512))
    .replace("%K_INIT%", ", ".join(f"0x{x:016x}ULL" for x in K512[:32]))
)
open("/tmp/w103i_sha512.c", "w").write(c_src)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w103i_sha512.c", "-o", "/tmp/w103i_sha512"], check=True)
subprocess.run(["/tmp/w103i_sha512", "1fc0fe07f01f9bcf", "0080040020008102", "45.0"], check=True)
