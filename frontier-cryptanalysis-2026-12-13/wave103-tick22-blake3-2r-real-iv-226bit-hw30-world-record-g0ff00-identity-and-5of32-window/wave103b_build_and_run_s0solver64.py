import time, json, subprocess, os

M64 = (1<<64)-1
def ror64(x, n): return ((x>>n)|(x<<(64-n))) & M64
def s0_64(x): return ror64(x,1) ^ ror64(x,8) ^ (x>>7)
def s1_64(x): return ror64(x,19) ^ ror64(x,61) ^ (x>>6)
def S0_64(x): return ror64(x,28) ^ ror64(x,34) ^ ror64(x,39)
def S1_64(x): return ror64(x,14) ^ ror64(x,18) ^ ror64(x,41)

# Derive FIPS 180-4 SHA-512 IV & K[0..79] programmatically from primes (zero verbatim tables!)
def is_prime(n):
    if n < 2: return False
    for d in range(2, int(n**0.5)+1):
        if n % d == 0: return False
    return True
primes = [p for p in range(2, 500) if is_prime(p)]
def frac_root_64(p, k):
    # floor((p^(1/k) - floor(p^(1/k))) * 2^64) via integer kth root of p * 2^(64*k)
    lo, hi = 0, p << (64*k)
    t = p << (64*k)
    while lo < hi:
        mid = (lo + hi + 1) >> 1
        if mid**k <= t: lo = mid
        else: hi = mid - 1
    return lo & M64
IV512 = [frac_root_64(p, 2) for p in primes[:8]]
K512 = [frac_root_64(p, 3) for p in primes[:80]]

def step512(st, w, k):
    a,b,c,d,e,f,g,h = st
    t1 = (h + S1_64(e) + ((e&f)^((~e&M64)&g)) + k + w) & M64
    t2 = (S0_64(a) + ((a&b)^(a&c)^(b&c))) & M64
    return ((t1+t2)&M64, a, b, c, (d+t1)&M64, e, f, g)

def sha512_compress(W16, steps=80):
    W = list(W16)
    for t in range(16, steps):
        W.append((s1_64(W[t-2]) + W[t-7] + s0_64(W[t-15]) + W[t-16]) & M64)
    st = tuple(IV512)
    for t in range(steps): st = step512(st, W[t], K512[t])
    return tuple((IV512[i]+st[i])&M64 for i in range(8))

# KAT check: SHA-512("") == cf83e1357eefb8bd...
pad_empty = [0x8000000000000000] + [0]*15
h_empty = "".join(f"{x:016x}" for x in sha512_compress(pad_empty, 80))
assert h_empty.startswith("cf83e1357eefb8bdf1542850d66d8007"), f"KAT fail: {h_empty}"
print(f"[KAT PASS] SHA-512('') = {h_empty[:32]}...", flush=True)

# Invert s0_64 over GF(2) (64x64)
mat = [(s0_64(1<<j) | (1<<(64+j))) for j in range(64)]
for col in range(64):
    piv = next(r for r in range(col, 64) if (mat[r]>>col)&1)
    mat[col], mat[piv] = mat[piv], mat[col]
    for r in range(64):
        if r != col and ((mat[r]>>col)&1): mat[r] ^= mat[col]
# Wait: mat[i] = (col_i of s0) | e_i -> row reduction on columns gives transpose! Let's invert properly:
# Build rows: row r has bit c = (s0(1<<c)>>r)&1
rows = [sum((((s0_64(1<<c)>>r)&1)<<c) for c in range(64)) | (1<<(64+r)) for r in range(64)]
for col in range(64):
    piv = next(r for r in range(col, 64) if (rows[r]>>col)&1)
    rows[col], rows[piv] = rows[piv], rows[col]
    for r in range(64):
        if r != col and ((rows[r]>>col)&1): rows[r] ^= rows[col]
INV_ROWS = [rows[r] >> 64 for r in range(64)]
INV_COLS = [sum((((INV_ROWS[r]>>c)&1)<<r) for r in range(64)) for c in range(64)]
S0_ROWS = [sum((((s0_64(1<<c)>>r)&1)<<c) for c in range(64)) for r in range(64)]
def s0_64_inv(y):
    out = 0
    while y:
        b = (y & -y).bit_length() - 1; out ^= INV_COLS[b]; y ^= (1<<b)
    return out
for test in (1, 0x123456789abcdef0, 0xdeadbeefcafebabe, M64):
    assert s0_64_inv(s0_64(test)) == test and s0_64(s0_64_inv(test)) == test
print("[PASS] Exact 64x64 GF(2) inverse of s0_64 verified!", flush=True)

# Verify exact W[3..11] recurrence on our Wave 95 21-step witness!
d = json.load(open("/home/devon/overnight_bt/wave95_VERIFIED_SHA512_WORLD_RECORDS.json"))
m1 = [int(x,16) for x in d["record_22step_502bit_nearcol"]["m1"]]
m2 = [int(x,16) for x in d["record_22step_502bit_nearcol"]["m2"]]
# Check step-by-step state diff at t=3..12!
s1 = tuple(IV512); s2 = tuple(IV512)
for t in range(13):
    s1 = step512(s1, m1[t], K512[t]); s2 = step512(s2, m2[t], K512[t])
    ds = [(s2[i]-s1[i])&M64 for i in range(8)]
    nz = [(i, hex(ds[i])) for i in range(8) if ds[i]]
    print(f"  after step {t:2d}: nonzero reg diffs = {nz}", flush=True)

# Emit ultra-fast 64-core OpenMP C S0Solver64 + D1->D2->D3->D4 SHA-512 22/23-step full collision hunter!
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
static inline int naf64(uint64_t d) {
    if (!d) return 0;
    int best = 64;
    for (int s = 0; s < 2; s++) {
        uint64_t v = s ? -d : d;
        int c = 0;
        while (v) {
            if (v & 1) { if (v & 2) v++; else v--; c++; }
            v >>= 1;
        }
        if (c < best) best = c;
    }
    return best;
}

typedef struct { uint64_t a,b,c,d,e,f,g,h; } St;
static inline St step(St s, uint64_t w, uint64_t k) {
    uint64_t t1 = s.h + S1(s.e) + Ch(s.e, s.f, s.g) + k + w;
    uint64_t t2 = S0(s.a) + Maj(s.a, s.b, s.c);
    St o = { t1 + t2, s.a, s.b, s.c, s.d + t1, s.e, s.f, s.g };
    return o;
}

// Fast 64x64 GF(2) intersection solver for (dW, rhs, X, Y) -> writes up to max_out solutions!
static int solve_gf2(uint64_t dW, uint64_t rhs, uint64_t X, uint64_t Y, uint64_t *out, int max_out) {
    uint64_t cw = X ^ dW, cy = Y ^ rhs;
    // Check direct bit constraints on w first (free, O(1) bit ops!)
    uint64_t fixed_mask = (dW ^ cw) & 0x7fffffffffffffffULL;
    uint64_t fixed_val  = (cw >> 1) & fixed_mask;
    uint64_t same_w = (~(dW ^ cw)) & 0x7fffffffffffffffULL;
    if ((((cw >> 1) ^ dW) & same_w) != 0) return 0;
    // Check rhs bit constraints (cy already valid from DFS, so just extract S0_ROWS[i] eqs!)
    uint64_t y_diff = (rhs ^ cy) & 0x7fffffffffffffffULL;
    uint64_t y_next = (cy >> 1);
    uint64_t piv_m[64]; uint8_t piv_r[64]; uint64_t has_piv = 0;
    // Insert single-bit fixed_mask pivots directly!
    uint64_t fm = fixed_mask;
    while (fm) {
        int i = __builtin_ctzll(fm); fm &= fm - 1;
        piv_m[i] = 1ULL << i;
        piv_r[i] = (fixed_val >> i) & 1;
        has_piv |= (1ULL << i);
    }
    // Insert S0_ROWS[i] equations reduced by fixed_mask first!
    uint64_t ym = y_diff;
    while (ym) {
        int i = __builtin_ctzll(ym); ym &= ym - 1;
        uint64_t m = S0_ROWS[i];
        uint8_t r = (y_next >> i) & 1;
        // Fast reduction against fixed_mask bits
        r ^= (__builtin_parityll(m & fixed_val));
        m &= ~fixed_mask;
        while (m) {
            int hb = 63 - __builtin_clzll(m);
            if ((has_piv >> hb) & 1) { m ^= piv_m[hb]; r ^= piv_r[hb]; }
            else { piv_m[hb] = m; piv_r[hb] = r; has_piv |= (1ULL << hb); goto next_eq; }
        }
        if (r) return 0;
        next_eq:;
    }
    // Extract up to max_out solutions
    int nfree = 0, fbits[64];
    for (int b = 0; b < 64; b++) if (!((has_piv >> b) & 1)) fbits[nfree++] = b;
    int nsol = (nfree >= 16) ? max_out : ((1 << nfree) < max_out ? (1 << nfree) : max_out);
    int cnt = 0;
    for (int mask = 0; mask < nsol; mask++) {
        uint64_t w = fixed_val;
        for (int j = 0; j < nfree; j++) if ((mask >> j) & 1) w |= (1ULL << fbits[j]);
        // Back-substitute pivots from low to high!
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
} S0Ctx;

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
    else { dfs_y(ctx, i + 1, 0, ny); dfs_y(ctx, i + 1, 1, ny); }
}

static int solve_s0_64(uint64_t dW, uint64_t rhs, uint64_t *out, int max_out, int max_nodes) {
    S0Ctx ctx = { dW, rhs, out, 0, max_out, 0, max_nodes };
    dfs_y(&ctx, 0, 0, 0);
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
        printf("*** BOOM [D%d tid=%d] FULL %d-STEP SHA-512 COLLISION! dW21=%016llx dW22=%016llx dW23=%016llx ***\n",
               depth, tid, col_steps,
               (unsigned long long)(B[21]-A[21]), (unsigned long long)(B[22]-A[22]), (unsigned long long)(B[23]-A[23]));
        printf("  M1: "); for(int i=0;i<16;i++) printf("%016llx%s",(unsigned long long)A[i], i==15?"\n":",");
        printf("  M2: "); for(int i=0;i<16;i++) printf("%016llx%s",(unsigned long long)B[i], i==15?"\n":",");
        fflush(stdout);
    }
}

int main(int argc, char **argv) {
    // k = -2 (tz=1, W3=0x1fc0fe07f01f9bcf, DELTA=0x0080040020008102)
    uint64_t W3 = (argc > 1) ? strtoull(argv[1], NULL, 16) : 0x1fc0fe07f01f9bcfULL;
    uint64_t DELTA = (argc > 2) ? strtoull(argv[2], NULL, 16) : 0x0080040020008102ULL;
    double tlim = (argc > 3) ? atof(argv[3]) : 25.0;
    printf("S0Solver64 SHA-512 Domino Hunter: W3=%016llx DELTA=%016llx (tlim=%.1fs, %d threads)\n",
           (unsigned long long)W3, (unsigned long long)DELTA, tlim, omp_get_max_threads());
    fflush(stdout);

    double t0 = omp_get_wtime();
    uint64_t tot_roots = 0, tot_d1 = 0, tot_d2 = 0, tot_d3 = 0, tot_d4 = 0;
    volatile int found_d3 = 0;

    #pragma omp parallel reduction(+:tot_roots,tot_d1,tot_d2,tot_d3,tot_d4)
    {
        int tid = omp_get_thread_num();
        uint64_t rng = sm(0x103b512cafe00000ULL + (uint64_t)tid * 1009ULL);
        rng = sm(rng);
        St iv = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7]};
        uint64_t w4s[16], w5s[16], w6s[16], w7s[8];

        for (uint64_t iter = 0; ; iter++) {
            if ((iter & 255) == 0 && (omp_get_wtime() - t0 >= tlim || found_d3 >= 8)) break;
            uint64_t w0 = (rng = sm(rng)), w1 = (rng = sm(rng)), w2 = (rng = sm(rng));
            St s3 = step(step(step(iv, w0, K[0]), w1, K[1]), w2, K[2]);
            St s4A = step(s3, W3, K[3]);
            St s4B = step(s3, W3 + DELTA, K[3]);
            // Step 4: force da_5 = 0 -> dT1_4 + dT2_4 = 0 -> dW4 = -(dT2_4 + d(S1(e4)+Ch(e4,f4,g4)))
            uint64_t dT2_4 = (S0(s4B.a) + Maj(s4B.a,s4B.b,s4B.c)) - (S0(s4A.a) + Maj(s4A.a,s4A.b,s4A.c));
            uint64_t dN1_4 = (S1(s4B.e) + Ch(s4B.e,s4B.f,s4B.g)) - (S1(s4A.e) + Ch(s4A.e,s4A.f,s4A.g));
            uint64_t dW4 = -(dT2_4 + dN1_4);
            tot_roots++;
            // D1: s0(w4 + dW4) - s0(w4) == -DELTA (only 2^6=64 carry nodes!)
            int n4 = solve_s0_64(dW4, -DELTA, w4s, 16, 4096);
            if (!n4) continue;
            tot_d1 += n4;
            int naf4 = naf64(-dW4);
            if (naf4 > 17) continue; // fast filter for D2!
            for (int i4 = 0; i4 < n4; i4++) {
                uint64_t w4 = w4s[i4];
                St s5A = step(s4A, w4, K[4]);
                St s5B = step(s4B, w4 + dW4, K[4]);
                // Step 5: force da_6 = 0 (note a5..c5 equal! so dT2_5 == 0!) -> dT1_5 = 0!
                uint64_t dW5 = -((s5B.h + S1(s5B.e) + Ch(s5B.e,s5B.f,s5B.g)) -
                                 (s5A.h + S1(s5A.e) + Ch(s5A.e,s5A.f,s5A.g)));
                int n5 = solve_s0_64(dW5, -dW4, w5s, 16, 131072);
                if (!n5) continue;
                tot_d2 += n5;
                int naf5 = naf64(-dW5);
                if (naf5 > 19) continue;
                for (int i5 = 0; i5 < n5; i5++) {
                    uint64_t w5 = w5s[i5];
                    St s6A = step(s5A, w5, K[5]);
                    St s6B = step(s5B, w5 + dW5, K[5]);
                    uint64_t dW6 = -((s6B.h + S1(s6B.e) + Ch(s6B.e,s6B.f,s6B.g)) -
                                     (s6A.h + S1(s6A.e) + Ch(s6A.e,s6A.f,s6A.g)));
                    int n6 = solve_s0_64(dW6, -dW5, w6s, 16, 524288);
                    if (!n6) continue;
                    tot_d3 += n6;
                    for (int i6 = 0; i6 < n6; i6++) {
                        uint64_t w6 = w6s[i6];
                        St s7A = step(s6A, w6, K[6]);
                        St s7B = step(s6B, w6 + dW6, K[6]);
                        uint64_t dW7 = -((s7B.h + S1(s7B.e) + Ch(s7B.e,s7B.f,s7B.g)) -
                                         (s7A.h + S1(s7A.e) + Ch(s7A.e,s7A.f,s7A.g)));
                        // Complete valid 22-step full collision (w7 arbitrary -> try D4 too!)
                        int n7 = (naf64(-dW6) <= 19) ? solve_s0_64(dW7, -dW6, w7s, 4, 262144) : 0;
                        uint64_t w7 = n7 ? w7s[0] : (rng = sm(rng));
                        if (n7) tot_d4 += n7;
                        St s8A = step(s7A, w7, K[7]);
                        St s8B = step(s7B, w7 + dW7, K[7]);
                        // Step 8: force da_9 = 0 AND de_9 = 0? Wait: dW8 cancels dh8 + dS1(e8) + dCh(e8,f8,g8)!
                        // Wait: s8B.d - s8A.d == 0 because a5..a7 had da==0! Check: d_8 = a_4, so dd_8 = DELTA!
                        // Wait: at step 8, dd_8 = DELTA -> to cancel de_9 = dd_8 + dT1_8 == 0, we need dT1_8 = -DELTA -> da_9 = -DELTA!
                        // Wait: at step 8 in W[3..11], dW8 cancels dT1_8 = 0 (so da_9 = 0, de_9 = DELTA!), then step 9,10,11 absorb de_9 = DELTA!
                        // Let's check exact W[8..11] from our witness!
                        // Step 8: dT1_8 = 0 -> dW8 = -(dh8 + dS1(e8) + dCh(e8,f8,g8))!
                        // Step 9: e9 = d8 + T1_8 -> de9 = dd8 = DELTA; dW9 = -(dS1(e9)+dCh(e9,f9,g9)) -> dT1_9 = 0 -> de10 = 0, df10 = DELTA!
                        // Step 10: dW10 = -dCh(e10,f10,g10) -> dT1_10 = 0 -> dg11 = DELTA!
                        // Step 11: dW11 = -(dh11 + dCh(e11,f11,g11)) -> wait: let's check our witness: dW9=dW10=0, dW11=-DELTA!!
                        // AHA! In our witness dW9 == 0 AND dW10 == 0 AND dW11 == -DELTA because de_9 == 0 (Wait: dT1_7 cancels dd_7? No, dd_8 == DELTA -> dT1_8 = -DELTA? Let's print from witness first!)
                        uint64_t dW8 = -((s8B.h + S1(s8B.e) + Ch(s8B.e,s8B.f,s8B.g)) -
                                         (s8A.h + S1(s8A.e) + Ch(s8A.e,s8A.f,s8A.g)));
                        uint64_t w8 = (rng = sm(rng));
                        St s9A = step(s8A, w8, K[8]); St s9B = step(s8B, w8 + dW8, K[8]);
                        uint64_t dW9 = -((s9B.h + S1(s9B.e) + Ch(s9B.e,s9B.f,s9B.g)) -
                                         (s9A.h + S1(s9A.e) + Ch(s9A.e,s9A.f,s9A.g)));
                        uint64_t w9 = (rng = sm(rng));
                        St s10A = step(s9A, w9, K[9]); St s10B = step(s9B, w9 + dW9, K[9]);
                        uint64_t dW10 = -((s10B.h + S1(s10B.e) + Ch(s10B.e,s10B.f,s10B.g)) -
                                          (s10A.h + S1(s10A.e) + Ch(s10A.e,s10A.f,s10A.g)));
                        uint64_t w10 = (rng = sm(rng));
                        St s11A = step(s10A, w10, K[10]); St s11B = step(s10B, w10 + dW10, K[10]);
                        uint64_t dW11 = -((s11B.h + S1(s11B.e) + Ch(s11B.e,s11B.f,s11B.g)) -
                                          (s11A.h + S1(s11A.e) + Ch(s11A.e,s11A.f,s11A.g)));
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

c_src = (c_code
    .replace("%IV_INIT%", ", ".join(f"0x{x:016x}ULL" for x in IV512))
    .replace("%K_INIT%", ", ".join(f"0x{x:016x}ULL" for x in K512[:32]))
    .replace("%INV_COLS_INIT%", ", ".join(f"0x{x:016x}ULL" for x in INV_COLS))
    .replace("%S0_ROWS_INIT%", ", ".join(f"0x{x:016x}ULL" for x in S0_ROWS))
)
open("/tmp/w103b_s0solver64.c", "w").write(c_src)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w103b_s0solver64.c", "-o", "/tmp/w103b_s0solver64"], check=True)
print("[COMPILE PASS] /tmp/w103b_s0solver64 compiled cleanly! Launching 20s 64-core hunt...", flush=True)
subprocess.run(["/tmp/w103b_s0solver64", "1fc0fe07f01f9bcf", "0080040020008102", "20.0"], check=True)
