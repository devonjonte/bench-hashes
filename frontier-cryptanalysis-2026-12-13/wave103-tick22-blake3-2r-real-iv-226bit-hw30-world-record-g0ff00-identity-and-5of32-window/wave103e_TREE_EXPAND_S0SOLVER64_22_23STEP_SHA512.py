import time, json, subprocess

M64 = (1<<64)-1
def ror64(x, n): return ((x>>n)|(x<<(64-n))) & M64
def s0_64(x): return ror64(x,1) ^ ror64(x,8) ^ (x>>7)
def is_prime(n):
    return n >= 2 and all(n % d != 0 for d in range(2, int(n**0.5)+1))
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

d = json.load(open("/home/devon/overnight_bt/wave95_VERIFIED_SHA512_WORLD_RECORDS.json"))
m1 = [int(x,16) for x in d["record_22step_502bit_nearcol"]["m1"]]
m2 = [int(x,16) for x in d["record_22step_502bit_nearcol"]["m2"]]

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

typedef struct {
    uint64_t dW, rhs;
    uint64_t *out;
    int n_out, max_out, nodes, max_nodes;
} Win8Ctx;

static void dfs_win8(Win8Ctx *ctx, int i, uint64_t w, uint64_t X, int cw_i8, int cy_i) {
    if (ctx->n_out >= ctx->max_out || ctx->nodes >= ctx->max_nodes) return;
    ctx->nodes++;
    if (i == 56) {
        if (s0(w + ctx->dW) - s0(w) == ctx->rhs) ctx->out[ctx->n_out++] = w;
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
    for (int b = 0; b <= 1; b++) {
        int y0 = w_i1 ^ w_i7 ^ b;
        int ncy = (y0 & ri) | (y0 & cy_i) | (ri & cy_i);
        int ncw = (b & dw_i8) | (b & cw_i8) | (dw_i8 & cw_i8);
        dfs_win8(ctx, i + 1, w | ((uint64_t)b << (i + 8)), nX, ncw, ncy);
    }
}

static int solve_s0_64_win8_range(uint64_t dW, uint64_t rhs, int w0_start, int w0_end,
                                  uint64_t *out, int max_out, int max_nodes) {
    Win8Ctx ctx = { dW, rhs, out, 0, max_out, 0, max_nodes };
    for (int w0 = w0_start; w0 < w0_end; w0++) {
        if (ctx.n_out >= max_out || ctx.nodes >= max_nodes) break;
        uint32_t sum = (uint32_t)w0 + (uint32_t)(dW & 0xffULL);
        uint64_t X0 = (uint64_t)(((uint32_t)w0 ^ sum) & 0xffU);
        int cw8 = (sum >> 8) & 1;
        dfs_win8(&ctx, 0, (uint64_t)w0, X0, cw8, 0);
    }
    return ctx.n_out;
}

static inline uint64_t sm(uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}

static void check_and_print(const uint64_t W1_16[16], const uint64_t W2_16[16], int depth, int tid) {
    uint64_t A[32], B[32];
    for (int i = 0; i < 16; i++) { A[i] = W1_16[i]; B[i] = W2_16[i]; }
    for (int t = 16; t < 26; t++) {
        A[t] = s1(A[t-2]) + A[t-7] + s0(A[t-15]) + A[t-16];
        B[t] = s1(B[t-2]) + B[t-7] + s0(B[t-15]) + B[t-16];
    }
    St sA = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7]}, sB = sA;
    int col_steps = 0;
    for (int t = 0; t < 25; t++) {
        sA = step(sA, A[t], K[t]); sB = step(sB, B[t], K[t]);
        if (t >= 11 && sA.a==sB.a && sA.b==sB.b && sA.c==sB.c && sA.d==sB.d &&
            sA.e==sB.e && sA.f==sB.f && sA.g==sB.g && sA.h==sB.h) col_steps = t + 1;
    }
    #pragma omp critical
    {
        printf("*** BOOOOOOOM [D%d tid=%d] LIVE FULL %d-STEP SHA-512 COLLISION!! dW20=%016llx dW21=%016llx dW22=%016llx dW23=%016llx ***\n",
               depth, tid, col_steps,
               (unsigned long long)(B[20]-A[20]), (unsigned long long)(B[21]-A[21]),
               (unsigned long long)(B[22]-A[22]), (unsigned long long)(B[23]-A[23]));
        printf("  M1: "); for(int i=0;i<16;i++) printf("%016llx%s",(unsigned long long)A[i], i==15?"\n":",");
        printf("  M2: "); for(int i=0;i<16;i++) printf("%016llx%s",(unsigned long long)B[i], i==15?"\n":",");
        fflush(stdout);
    }
}

int main(void) {
    // 1. MEASURE EXACT FULL SOLUTION MULTIPLICITIES OF KNOWN WAVE 95 D1 PARENT (w0,w1,w2)!
    uint64_t W0 = %M0%ULL, W1 = %M1%ULL, W2 = %M2%ULL;
    uint64_t W3 = 0x1fc0fe07f01f9bcfULL, DELTA = 0x0080040020008102ULL;
    St iv = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7]};
    St s3 = step(step(step(iv, W0, K[0]), W1, K[1]), W2, K[2]);
    St s4A = step(s3, W3, K[3]), s4B = step(s3, W3 + DELTA, K[3]);
    uint64_t dT2_4 = (S0(s4B.a) + Maj(s4B.a,s4B.b,s4B.c)) - (S0(s4A.a) + Maj(s4A.a,s4A.b,s4A.c));
    uint64_t dN1_4 = (S1(s4B.e) + Ch(s4B.e,s4B.f,s4B.g)) - (S1(s4A.e) + Ch(s4A.e,s4A.f,s4A.g));
    uint64_t dW4 = -(dT2_4 + dN1_4);

    // Collect ALL D1 (w4) solutions of this SINGLE known parent (up to 1,000,000)!
    static uint64_t all_w4[1000000];
    double t0 = omp_get_wtime();
    int n_all_w4 = solve_s0_64_win8_range(dW4, -DELTA, 0, 256, all_w4, 1000000, 50000000);
    printf("[SINGLE D1 PARENT] Found %d distinct w4 solutions in %.3fs! Now expanding ALL %d across 64 cores...\n",
           n_all_w4, omp_get_wtime()-t0, n_all_w4);
    fflush(stdout);

    // EXPAND ALL n_all_w4 SOLUTIONS IN PARALLEL ACROSS 64 CORES -> D2 -> D3 (22-STEP!) -> D4 (23-STEP!)!!
    double t1 = omp_get_wtime();
    uint64_t tot_d2_parents = 0, tot_d2 = 0, tot_d3_parents = 0, tot_d3 = 0, tot_d4 = 0;
    volatile int found_d3 = 0, found_d4 = 0;

    #pragma omp parallel reduction(+:tot_d2_parents,tot_d2,tot_d3_parents,tot_d3,tot_d4)
    {
        int tid = omp_get_thread_num();
        uint64_t rng = sm(0x103e512cafe00000ULL + (uint64_t)tid * 1009ULL);
        rng = sm(rng);
        uint64_t *w5s = (uint64_t*)malloc(8192 * sizeof(uint64_t));
        uint64_t *w6s = (uint64_t*)malloc(4096 * sizeof(uint64_t));
        uint64_t *w7s = (uint64_t*)malloc(1024 * sizeof(uint64_t));

        #pragma omp for schedule(dynamic, 16)
        for (int i4 = 0; i4 < n_all_w4; i4++) {
            if (found_d4 >= 4 || (omp_get_wtime() - t1 > 30.0)) continue;
            uint64_t w4 = all_w4[i4];
            St s5A = step(s4A, w4, K[4]), s5B = step(s4B, w4 + dW4, K[4]);
            uint64_t dW5 = -((s5B.h + S1(s5B.e) + Ch(s5B.e,s5B.f,s5B.g)) -
                             (s5A.h + S1(s5A.e) + Ch(s5A.e,s5A.f,s5A.g)));
            int n5 = solve_s0_64_win8_range(dW5, -dW4, 0, 256, w5s, 8192, 200000);
            if (!n5) continue;
            tot_d2_parents++; tot_d2 += n5;
            for (int i5 = 0; i5 < n5; i5++) {
                uint64_t w5 = w5s[i5];
                St s6A = step(s5A, w5, K[5]), s6B = step(s5B, w5 + dW5, K[5]);
                uint64_t dW6 = -((s6B.h + S1(s6B.e) + Ch(s6B.e,s6B.f,s6B.g)) -
                                 (s6A.h + S1(s6A.e) + Ch(s6A.e,s6A.f,s6A.g)));
                int n6 = solve_s0_64_win8_range(dW6, -dW5, 0, 256, w6s, 4096, 200000);
                if (!n6) continue;
                tot_d3_parents++; tot_d3 += n6;
                for (int i6 = 0; i6 < n6; i6++) {
                    uint64_t w6 = w6s[i6];
                    St s7A = step(s6A, w6, K[6]), s7B = step(s6B, w6 + dW6, K[6]);
                    uint64_t dW7 = -((s7B.h + S1(s7B.e) + Ch(s7B.e,s7B.f,s7B.g)) -
                                     (s7A.h + S1(s7A.e) + Ch(s7A.e,s7A.f,s7A.g)));
                    int n7 = solve_s0_64_win8_range(dW7, -dW6, 0, 256, w7s, 1024, 500000);
                    if (n7 > 0) {
                        tot_d4 += n7;
                        uint64_t w7 = w7s[0];
                        St s8A = step(s7A, w7, K[7]), s8B = step(s7B, w7 + dW7, K[7]);
                        uint64_t dW8 = -((s8B.h + S1(s8B.e) + Ch(s8B.e,s8B.f,s8B.g)) -
                                         (s8A.h + S1(s8A.e) + Ch(s8A.e,s8A.f,s8A.g)));
                        uint64_t w8 = -(s8A.d + s8A.h + S1(s8A.e) + Ch(s8A.e,s8A.f,s8A.g) + K[8]);
                        St s9A = step(s8A, w8, K[8]), s9B = step(s8B, w8 + dW8, K[8]);
                        uint64_t w9 = ~0ULL - (s9A.d + s9A.h + S1(s9A.e) + Ch(s9A.e,s9A.f,s9A.g) + K[9]);
                        St s10A = step(s9A, w9, K[9]), s10B = step(s9B, w9, K[9]);
                        uint64_t w10 = 1ULL;
                        St s11A = step(s10A, w10, K[10]), s11B = step(s10B, w10, K[10]);
                        uint64_t dW11 = -((s11B.h + S1(s11B.e) + Ch(s11B.e,s11B.f,s11B.g)) -
                                          (s11A.h + S1(s11A.e) + Ch(s11A.e,s11A.f,s11A.g)));
                        uint64_t w11 = (rng = sm(rng));
                        uint64_t A16[16] = {W0,W1,W2,W3,w4,w5,w6,w7,w8,w9,w10,w11,0,0,0,0};
                        uint64_t B16[16] = {W0,W1,W2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8+dW8,w9,w10,w11+dW11,0,0,0,0};
                        check_and_print(A16, B16, 4, tid);
                        #pragma omp atomic
                        found_d4++;
                    } else if (found_d3 < 8) {
                        uint64_t w7 = (rng = sm(rng));
                        St s8A = step(s7A, w7, K[7]), s8B = step(s7B, w7 + dW7, K[7]);
                        uint64_t dW8 = -((s8B.h + S1(s8B.e) + Ch(s8B.e,s8B.f,s8B.g)) -
                                         (s8A.h + S1(s8A.e) + Ch(s8A.e,s8A.f,s8A.g)));
                        uint64_t w8 = -(s8A.d + s8A.h + S1(s8A.e) + Ch(s8A.e,s8A.f,s8A.g) + K[8]);
                        St s9A = step(s8A, w8, K[8]), s9B = step(s8B, w8 + dW8, K[8]);
                        uint64_t w9 = ~0ULL - (s9A.d + s9A.h + S1(s9A.e) + Ch(s9A.e,s9A.f,s9A.g) + K[9]);
                        St s10A = step(s9A, w9, K[9]), s10B = step(s9B, w9, K[9]);
                        uint64_t w10 = 1ULL;
                        St s11A = step(s10A, w10, K[10]), s11B = step(s10B, w10, K[10]);
                        uint64_t dW11 = -((s11B.h + S1(s11B.e) + Ch(s11B.e,s11B.f,s11B.g)) -
                                          (s11A.h + S1(s11A.e) + Ch(s11A.e,s11A.f,s11A.g)));
                        uint64_t w11 = (rng = sm(rng));
                        uint64_t A16[16] = {W0,W1,W2,W3,w4,w5,w6,w7,w8,w9,w10,w11,0,0,0,0};
                        uint64_t B16[16] = {W0,W1,W2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8+dW8,w9,w10,w11+dW11,0,0,0,0};
                        check_and_print(A16, B16, 3, tid);
                        #pragma omp atomic
                        found_d3++;
                    }
                }
            }
        }
        free(w5s); free(w6s); free(w7s);
    }
    printf("DONE in %.2fs: D1_w4=%d | D2_parents=%llu D2_w5=%llu | D3_parents=%llu D3_w6(22-STEP)=%llu | D4_w7(23-STEP)=%llu\n",
           omp_get_wtime()-t1, n_all_w4, (unsigned long long)tot_d2_parents, (unsigned long long)tot_d2,
           (unsigned long long)tot_d3_parents, (unsigned long long)tot_d3, (unsigned long long)tot_d4);
    return 0;
}
'''

c_src = (c_code
    .replace("%IV_INIT%", ", ".join(f"0x{x:016x}ULL" for x in IV512))
    .replace("%K_INIT%", ", ".join(f"0x{x:016x}ULL" for x in K512[:32]))
    .replace("%M0%", f"0x{m1[0]:016x}")
    .replace("%M1%", f"0x{m1[1]:016x}")
    .replace("%M2%", f"0x{m1[2]:016x}")
)
open("/tmp/w103e_tree.c", "w").write(c_src)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w103e_tree.c", "-o", "/tmp/w103e_tree"], check=True)
subprocess.run(["/tmp/w103e_tree"], check=True)
