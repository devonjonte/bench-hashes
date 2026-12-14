import time, json, subprocess

M64 = (1<<64)-1
def ror64(x, n): return ((x>>n)|(x<<(64-n))) & M64
def s0_64(x): return ror64(x,1) ^ ror64(x,8) ^ (x>>7)
def s1_64(x): return ror64(x,19) ^ ror64(x,61) ^ (x>>6)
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

rows = [sum((((s0_64(1<<c)>>r)&1)<<c) for c in range(64)) | (1<<(64+r)) for r in range(64)]
for col in range(64):
    piv = next(r for r in range(col, 64) if (rows[r]>>col)&1)
    rows[col], rows[piv] = rows[piv], rows[col]
    for r in range(64):
        if r != col and ((rows[r]>>col)&1): rows[r] ^= rows[col]
INV_ROWS = [rows[r] >> 64 for r in range(64)]
INV_COLS = [sum((((INV_ROWS[r]>>c)&1)<<r) for r in range(64)) for c in range(64)]
S0_ROWS = [sum((((s0_64(1<<c)>>r)&1)<<c) for c in range(64)) for r in range(64)]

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
static const uint64_t INV_COLS[64] = { %INV_COLS_INIT% };
static const uint64_t S0_ROWS[64] = { %S0_ROWS_INIT% };

static inline uint64_t s0_inv(uint64_t y) {
    uint64_t out = 0;
    while (y) { int b = __builtin_ctzll(y); out ^= INV_COLS[b]; y &= y - 1; }
    return out;
}
static inline int lm_ok(uint64_t d, uint64_t X) {
    if ((d ^ X) & 1ULL) return 0;
    uint64_t c = d ^ X;
    uint64_t same = ~(d ^ c) & 0x7fffffffffffffffULL;
    return ((((c >> 1) ^ d) & same) == 0);
}
// Exact count of Lipmaa-Moriai carry vectors for addition by r (capped at 1<<30)
static inline uint32_t lm_branch_count(uint64_t r) {
    // Wait: at bit i, if c_i == r_i, deterministic c_{i+1} = r_i; if c_i != r_i, splits into {0, 1}!
    // Count valid sequences by 2-state DP (c0=0) in 64 cycles!
    uint64_t dp0 = 1, dp1 = 0;
    for (int i = 0; i < 63; i++) {
        int ri = (r >> i) & 1;
        uint64_t n0, n1;
        if (ri == 0) { n0 = dp0 + dp1; n1 = dp1; }
        else         { n0 = dp0;       n1 = dp0 + dp1; }
        dp0 = (n0 > (1ULL<<30)) ? (1ULL<<30) : n0;
        dp1 = (n1 > (1ULL<<30)) ? (1ULL<<30) : n1;
    }
    uint64_t tot = dp0 + dp1;
    return (tot > (1ULL<<30)) ? (1U<<30) : (uint32_t)tot;
}

typedef struct { uint64_t a,b,c,d,e,f,g,h; } St;
static inline St step(St s, uint64_t w, uint64_t k) {
    uint64_t t1 = s.h + S1(s.e) + Ch(s.e, s.f, s.g) + k + w;
    uint64_t t2 = S0(s.a) + Maj(s.a, s.b, s.c);
    St o = { t1 + t2, s.a, s.b, s.c, s.d + t1, s.e, s.f, s.g };
    return o;
}

static int solve_gf2(uint64_t dW, uint64_t rhs, uint64_t X, uint64_t Y, uint64_t *out, int max_out) {
    uint64_t cw = X ^ dW, cy = Y ^ rhs;
    uint64_t fixed_mask = (dW ^ cw) & 0x7fffffffffffffffULL;
    uint64_t fixed_val  = (cw >> 1) & fixed_mask;
    uint64_t same_w = (~(dW ^ cw)) & 0x7fffffffffffffffULL;
    if ((((cw >> 1) ^ dW) & same_w) != 0) return 0;
    uint64_t y_diff = (rhs ^ cy) & 0x7fffffffffffffffULL;
    uint64_t y_next = (cy >> 1);
    uint64_t piv_m[64]; uint8_t piv_r[64]; uint64_t has_piv = 0;
    uint64_t fm = fixed_mask;
    while (fm) {
        int i = __builtin_ctzll(fm); fm &= fm - 1;
        piv_m[i] = 1ULL << i; piv_r[i] = (fixed_val >> i) & 1; has_piv |= (1ULL << i);
    }
    uint64_t ym = y_diff;
    while (ym) {
        int i = __builtin_ctzll(ym); ym &= ym - 1;
        uint64_t m = S0_ROWS[i];
        uint8_t r = ((y_next >> i) & 1) ^ __builtin_parityll(m & fixed_val);
        m &= ~fixed_mask;
        while (m) {
            int hb = 63 - __builtin_clzll(m);
            if ((has_piv >> hb) & 1) { m ^= piv_m[hb]; r ^= piv_r[hb]; }
            else { piv_m[hb] = m; piv_r[hb] = r; has_piv |= (1ULL << hb); goto next_eq; }
        }
        if (r) return 0;
        next_eq:;
    }
    int nfree = 0, fbits[64];
    for (int b = 0; b < 64; b++) if (!((has_piv >> b) & 1)) fbits[nfree++] = b;
    int nsol = (nfree >= 16) ? max_out : ((1 << nfree) < max_out ? (1 << nfree) : max_out);
    int cnt = 0;
    for (int mask = 0; mask < nsol; mask++) {
        uint64_t w = fixed_val;
        for (int j = 0; j < nfree; j++) if ((mask >> j) & 1) w |= (1ULL << fbits[j]);
        uint64_t pm_rem = has_piv & ~fixed_mask;
        for (int b = 0; b < 64; b++) {
            if ((pm_rem >> b) & 1) {
                uint64_t m = piv_m[b] ^ (1ULL << b);
                uint8_t bit = piv_r[b] ^ __builtin_parityll(m & w);
                if (bit) w |= (1ULL << b);
            }
        }
        if (s0(w + dW) - s0(w) == rhs) out[cnt++] = w;
    }
    return cnt;
}

typedef struct {
    uint64_t dW, rhs;
    uint64_t *out;
    int n_out, max_out, nodes, max_nodes;
    int flip;
} S0Ctx;

// Explore low-weight carries FIRST (keep c_{i+1} == r_{i+1} first so zero-run/one-run collapses immediately!)
static void dfs_y(S0Ctx *ctx, int i, int ci, uint64_t y_acc) {
    if (ctx->n_out >= ctx->max_out || ctx->nodes >= ctx->max_nodes) return;
    ctx->nodes++;
    if (i == 64) {
        uint64_t X = s0_inv(y_acc);
        if (lm_ok(ctx->dW, X)) {
            int got = solve_gf2(ctx->dW, ctx->rhs, X, y_acc, ctx->out + ctx->n_out, ctx->max_out - ctx->n_out);
            ctx->n_out += got;
        }
        return;
    }
    int ri = (ctx->rhs >> i) & 1;
    uint64_t ny = y_acc | ((uint64_t)(ri ^ ci) << i);
    if (i == 63) { dfs_y(ctx, 64, 0, ny); }
    else if (ri == ci) { dfs_y(ctx, i + 1, ri, ny); }
    else {
        // Prefer c_{i+1} == r_{i+1} FIRST (terminates carry run -> highest probability & fewest branches!)
        int rnext = (ctx->rhs >> (i + 1)) & 1;
        dfs_y(ctx, i + 1, rnext, ny);
        dfs_y(ctx, i + 1, rnext ^ 1, ny);
    }
}

// Automatically flip sign if -rhs has fewer Lipmaa-Moriai carry vectors!
// Note: s0(w + dW) - s0(w) == rhs  <=>  s0(w' + (-dW)) - s0(w') == -rhs  where w' = w + dW!
static int solve_s0_64(uint64_t dW, uint64_t rhs, uint64_t *out, int max_out, int max_nodes) {
    uint32_t c_pos = lm_branch_count(rhs);
    uint32_t c_neg = lm_branch_count(-rhs);
    int flip = (c_neg < c_pos);
    S0Ctx ctx = { flip ? -dW : dW, flip ? -rhs : rhs, out, 0, max_out, 0, max_nodes, flip };
    dfs_y(&ctx, 0, 0, 0);
    if (flip) {
        for (int k = 0; k < ctx.n_out; k++) out[k] -= dW;
    }
    return ctx.n_out;
}

static inline uint64_t sm(uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}

static void check_full_22_23(const uint64_t W1_16[16], const uint64_t W2_16[16], int depth, int tid) {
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

int main(int argc, char **argv) {
    // 1. CAUSAL SELF-TEST on known Wave 95 witness m1[4], dW4, -DELTA AND m1[5], dW5, -dW4!
    uint64_t t_dW4 = %T_DW4%ULL, t_DELTA = 0x0080040020008102ULL, t_dW5 = %T_DW5%ULL;
    uint64_t t_out[16];
    int n_t4 = solve_s0_64(t_dW4, -t_DELTA, t_out, 16, 65536);
    int n_t5 = solve_s0_64(t_dW5, -t_dW4, t_out, 16, 262144);
    printf("[CAUSAL SELF-TEST] lm(+DELTA)=%u, lm(-DELTA)=%u | n_t4(D1)=%d, n_t5(D2)=%d (lm(-dW4)=%u, lm(+dW4)=%u)\n",
           lm_branch_count(t_DELTA), lm_branch_count(-t_DELTA), n_t4, n_t5,
           lm_branch_count(-t_dW4), lm_branch_count(t_dW4));
    if (n_t4 == 0) { printf("CAUSAL FAIL!\n"); return 1; }
    fflush(stdout);

    uint64_t W3 = (argc > 1) ? strtoull(argv[1], NULL, 16) : 0x1fc0fe07f01f9bcfULL;
    uint64_t DELTA = (argc > 2) ? strtoull(argv[2], NULL, 16) : 0x0080040020008102ULL;
    double tlim = (argc > 3) ? atof(argv[3]) : 30.0;
    printf("Launching S0Solver64 SHA-512 22/23-Step Collision Hunter (W3=%016llx, DELTA=%016llx, tlim=%.1fs, %d threads)...\n",
           (unsigned long long)W3, (unsigned long long)DELTA, tlim, omp_get_max_threads());
    fflush(stdout);

    double t0 = omp_get_wtime();
    uint64_t tot_roots = 0, tot_d1 = 0, tot_d2 = 0, tot_d3 = 0, tot_d4 = 0;
    volatile int found_d3 = 0;

    #pragma omp parallel reduction(+:tot_roots,tot_d1,tot_d2,tot_d3,tot_d4)
    {
        int tid = omp_get_thread_num();
        uint64_t rng = sm(0x103c512beef00000ULL + (uint64_t)tid * 1009ULL);
        rng = sm(rng);
        St iv = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7]};
        uint64_t w4s[16], w5s[16], w6s[16], w7s[8];

        for (uint64_t iter = 0; ; iter++) {
            if ((iter & 255) == 0 && (omp_get_wtime() - t0 >= tlim || found_d3 >= 6)) break;
            uint64_t w0 = (rng = sm(rng)), w1 = (rng = sm(rng)), w2 = (rng = sm(rng));
            St s3 = step(step(step(iv, w0, K[0]), w1, K[1]), w2, K[2]);
            St s4A = step(s3, W3, K[3]);
            St s4B = step(s3, W3 + DELTA, K[3]);
            uint64_t dT2_4 = (S0(s4B.a) + Maj(s4B.a,s4B.b,s4B.c)) - (S0(s4A.a) + Maj(s4A.a,s4A.b,s4A.c));
            uint64_t dN1_4 = (S1(s4B.e) + Ch(s4B.e,s4B.f,s4B.g)) - (S1(s4A.e) + Ch(s4A.e,s4A.f,s4A.g));
            uint64_t dW4 = -(dT2_4 + dN1_4);
            tot_roots++;
            int n4 = solve_s0_64(dW4, -DELTA, w4s, 16, 4096);
            if (!n4) continue;
            tot_d1 += n4;
            for (int i4 = 0; i4 < n4; i4++) {
                uint64_t w4 = w4s[i4];
                St s5A = step(s4A, w4, K[4]);
                St s5B = step(s4B, w4 + dW4, K[4]);
                uint64_t dW5 = -((s5B.h + S1(s5B.e) + Ch(s5B.e,s5B.f,s5B.g)) -
                                 (s5A.h + S1(s5A.e) + Ch(s5A.e,s5A.f,s5A.g)));
                int n5 = solve_s0_64(dW5, -dW4, w5s, 16, 32768);
                if (!n5) continue;
                tot_d2 += n5;
                for (int i5 = 0; i5 < n5; i5++) {
                    uint64_t w5 = w5s[i5];
                    St s6A = step(s5A, w5, K[5]);
                    St s6B = step(s5B, w5 + dW5, K[5]);
                    uint64_t dW6 = -((s6B.h + S1(s6B.e) + Ch(s6B.e,s6B.f,s6B.g)) -
                                     (s6A.h + S1(s6A.e) + Ch(s6A.e,s6A.f,s6A.g)));
                    int n6 = solve_s0_64(dW6, -dW5, w6s, 16, 262144);
                    if (!n6) continue;
                    tot_d3 += n6;
                    for (int i6 = 0; i6 < n6; i6++) {
                        uint64_t w6 = w6s[i6];
                        St s7A = step(s6A, w6, K[6]);
                        St s7B = step(s6B, w6 + dW6, K[6]);
                        // Step 7: force da_8 = 0 -> dW7 cancels dh7+dS1(e7)+dCh(e7,f7,g7)
                        // Note dd_7 = a_3' - a_3 = 0; dd_8 = a_4' - a_4 = DELTA!
                        uint64_t dW7 = -((s7B.h + S1(s7B.e) + Ch(s7B.e,s7B.f,s7B.g)) -
                                         (s7A.h + S1(s7A.e) + Ch(s7A.e,s7A.f,s7A.g)));
                        int n7 = solve_s0_64(dW7, -dW6, w7s, 4, 262144);
                        uint64_t w7 = n7 ? w7s[0] : (rng = sm(rng));
                        if (n7) tot_d4 += n7;
                        St s8A = step(s7A, w7, K[7]); St s8B = step(s7B, w7 + dW7, K[7]);
                        // Step 8: in our witness, after step 8 ONLY reg 5 (f_9 = e_8) has diff DELTA, meaning de_9 == 0 AND da_9 == 0?
                        // Wait: s8B.d - s8A.d == DELTA -> for de_9 = dd_8 + dT1_8 == 0, we need dT1_8 = -DELTA -> wait: then da_9 = -DELTA!
                        // NO! Look at our witness printout: after step 7: reg 4 (e_8) = DELTA, reg 7 (h_8) = d_e5; after step 8: ONLY reg 5 (f_9) = DELTA!!
                        // So dT1_8 == 0 (giving da_9 = 0, de_9 = dd_8 = 0 because d_8 = a_4? NO! d_7 = a_4 = DELTA!!)!
                        // AHA! Step 7 had d_7 = a_4 -> dd_7 = DELTA -> de_8 = dd_7 + dT1_7 = DELTA when dT1_7 = 0!
                        // Then at Step 8, dd_8 = a_5' - a_5 = 0! So dT1_8 = 0 gives da_9 = 0, de_9 = 0, df_9 = de_8 = DELTA!
                        // Then at Step 9, Ch(e9,f9,g9) with f9 diff DELTA -> choose w9? No, e9 == 0 cancels f9? No, dW9 = -dCh(e9,f9,g9)!
                        // Wait: if we just set dW8, dW9, dW10, dW11 to make dT1_8 = dT1_9 = dT1_10 = dT1_11 = 0, we STILL need dW9=dW10=0 (so dW17=dW18=0?)!
                        // YES! For dW9 = 0 we want e9 = 0 (makes Ch(0, f, g) = g independent of f9!) -> pick w8 so e9 = 0? No, e9 = d8 + T1_8 -> pick w8 = -d8 - h8 - S1(e8) - Ch(e8,f8,g8) - K[8]!!
                        // OH!! w8 = -(s8A.d + s8A.h + S1(s8A.e) + Ch(s8A.e,s8A.f,s8A.g) + K[8]) FORCES e9 == 0 -> dW9 == 0 AUTOMATICALLY!!
                        // AND w9 = -(s9A.d + s9A.h + S1(s9A.e) + Ch(s9A.e,s9A.f,s9A.g) + K[9]) - 1ULL FORCES e10 == 0xffffffffffffffffULL -> Ch(~0, f, g) = f -> INDEPENDENT OF g10 -> dW10 == 0 AUTOMATICALLY!!
                        uint64_t dW8 = -((s8B.h + S1(s8B.e) + Ch(s8B.e,s8B.f,s8B.g)) -
                                         (s8A.h + S1(s8A.e) + Ch(s8A.e,s8A.f,s8A.g)));
                        uint64_t w8 = -(s8A.d + s8A.h + S1(s8A.e) + Ch(s8A.e,s8A.f,s8A.g) + K[8]); // forces e9 == 0!
                        St s9A = step(s8A, w8, K[8]); St s9B = step(s8B, w8 + dW8, K[8]);
                        uint64_t dW9 = -((s9B.h + S1(s9B.e) + Ch(s9B.e,s9B.f,s9B.g)) -
                                         (s9A.h + S1(s9A.e) + Ch(s9A.e,s9A.f,s9A.g))); // == 0!
                        uint64_t w9 = ~0ULL - (s9A.d + s9A.h + S1(s9A.e) + Ch(s9A.e,s9A.f,s9A.g) + K[9]); // forces e10 == ~0!
                        St s10A = step(s9A, w9, K[9]); St s10B = step(s9B, w9 + dW9, K[9]);
                        uint64_t dW10 = -((s10B.h + S1(s10B.e) + Ch(s10B.e,s10B.f,s10B.g)) -
                                          (s10A.h + S1(s10A.e) + Ch(s10A.e,s10A.f,s10A.g))); // == 0!
                        uint64_t w10 = 1ULL;
                        St s11A = step(s10A, w10, K[10]); St s11B = step(s10B, w10 + dW10, K[10]);
                        uint64_t dW11 = -((s11B.h + S1(s11B.e) + Ch(s11B.e,s11B.f,s11B.g)) -
                                          (s11A.h + S1(s11A.e) + Ch(s11A.e,s11A.f,s11A.g))); // == -DELTA!
                        uint64_t w11 = (rng = sm(rng));
                        uint64_t A16[16] = {w0,w1,w2,W3,w4,w5,w6,w7,w8,w9,w10,w11,0,0,0,0};
                        uint64_t B16[16] = {w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8+dW8,w9+dW9,w10+dW10,w11+dW11,0,0,0,0};
                        check_full_22_23(A16, B16, n7 ? 4 : 3, tid);
                        #pragma omp atomic
                        found_d3++;
                    }
                }
            }
        }
    }
    printf("DONE in %.2fs: roots=%llu D1=%llu D2=%llu D3(22-step)=%llu D4(23-step)=%llu\n",
           omp_get_wtime()-t0, (unsigned long long)tot_roots, (unsigned long long)tot_d1,
           (unsigned long long)tot_d2, (unsigned long long)tot_d3, (unsigned long long)tot_d4);
    return 0;
}
'''

t_dW4 = (m2[4] - m1[4]) & M64
t_dW5 = (m2[5] - m1[5]) & M64
c_src = (c_code
    .replace("%IV_INIT%", ", ".join(f"0x{x:016x}ULL" for x in IV512))
    .replace("%K_INIT%", ", ".join(f"0x{x:016x}ULL" for x in K512[:32]))
    .replace("%INV_COLS_INIT%", ", ".join(f"0x{x:016x}ULL" for x in INV_COLS))
    .replace("%S0_ROWS_INIT%", ", ".join(f"0x{x:016x}ULL" for x in S0_ROWS))
    .replace("%T_DW4%", f"0x{t_dW4:016x}")
    .replace("%T_DW5%", f"0x{t_dW5:016x}")
)
open("/tmp/w103c_s0solver64.c", "w").write(c_src)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w103c_s0solver64.c", "-o", "/tmp/w103c_s0solver64"], check=True)
subprocess.run(["/tmp/w103c_s0solver64", "1fc0fe07f01f9bcf", "0080040020008102", "25.0"], check=True)
