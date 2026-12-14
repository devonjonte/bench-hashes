// Wave 93A (TICK 17):
//   PART 1 (1s): Measure exact naf(dW[8]) distribution across 10M random (e,f,g) for DELTA=0x02880100 under
//                (e&DELTA)==0 vs (e&DELTA)==DELTA vs unconstrained!
//   PART 2 (30s): 64-core S0Solver32 hunting LOWEST-NAF dW[24]=dW[8] 24-step full SHA-256 collisions across
//                 ALL 32-bit roots (unconstrained e_7, saving lowest naf(dW[24])!) + MITM dW[26]==0
//                 -> testing BLACK-BOX 34/64-STEP (53.1%!!) FIPS 180-4 SHA-256!!
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <atomic>
#include <omp.h>

static uint32_t H0_256[8], K256[64];
static uint32_t S0_ROW[32], S0_INV_ROW[32];
static inline uint32_t ror32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint32_t S0_32(uint32_t x) { return ror32(x, 2) ^ ror32(x, 13) ^ ror32(x, 22); }
static inline uint32_t S1_32(uint32_t x) { return ror32(x, 6) ^ ror32(x, 11) ^ ror32(x, 25); }
static inline uint32_t s0_32(uint32_t x) { return ror32(x, 7) ^ ror32(x, 18) ^ (x >> 3); }
static inline uint32_t s1_32(uint32_t x) { return ror32(x, 17) ^ ror32(x, 19) ^ (x >> 10); }
static inline uint32_t Ch32(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (~x & z); }
static inline uint32_t Maj32(uint32_t x, uint32_t y, uint32_t z) { return (x & y) ^ (x & z) ^ (y & z); }

static uint32_t frac_root_32(uint64_t p, int k) {
    uint64_t lo = 0, hi = (16ULL << 32);
    while (lo + 1 < hi) {
        uint64_t mid = (lo + hi) >> 1;
        __uint128_t lhs = (__uint128_t)mid * mid;
        if (k == 3) { lhs *= mid; if (lhs <= (((__uint128_t)p) << 96)) lo = mid; else hi = mid; }
        else        { if (lhs <= (((__uint128_t)p) << 64)) lo = mid; else hi = mid; }
    }
    return (uint32_t)lo;
}
static void init_sha256() {
    std::vector<int> primes;
    for (int x = 2; (int)primes.size() < 64; x++) {
        bool ok = true;
        for (int p : primes) { if (p * p > x) break; if (x % p == 0) { ok = false; break; } }
        if (ok) primes.push_back(x);
    }
    for (int i = 0; i < 8; i++) H0_256[i] = frac_root_32((uint64_t)primes[i], 2);
    for (int i = 0; i < 64; i++) K256[i] = frac_root_32((uint64_t)primes[i], 3);
    uint32_t M[32] = {0}, I[32] = {0};
    for (int c = 0; c < 32; c++) {
        uint32_t col = s0_32(1U << c);
        for (int r = 0; r < 32; r++) if ((col >> r) & 1U) M[r] |= (1U << c);
        I[c] = 1U << c;
    }
    for (int r = 0; r < 32; r++) S0_ROW[r] = M[r];
    for (int c = 0; c < 32; c++) {
        int piv = c; while (piv < 32 && !((M[piv] >> c) & 1U)) piv++;
        std::swap(M[c], M[piv]); std::swap(I[c], I[piv]);
        for (int r = 0; r < 32; r++) if (r != c && ((M[r] >> c) & 1U)) { M[r] ^= M[c]; I[r] ^= I[c]; }
    }
    for (int r = 0; r < 32; r++) S0_INV_ROW[r] = I[r];
}
static inline uint32_t s0_32_inv(uint32_t y) {
    uint32_t x = 0;
    for (int r = 0; r < 32; r++) x |= (uint32_t)(__builtin_parity(S0_INV_ROW[r] & y)) << r;
    return x;
}
struct State32 { uint32_t v[8]; };
static inline State32 step32(const State32 &s, uint32_t k, uint32_t w) {
    uint32_t t1 = s.v[7] + S1_32(s.v[4]) + Ch32(s.v[4], s.v[5], s.v[6]) + k + w;
    uint32_t t2 = S0_32(s.v[0]) + Maj32(s.v[0], s.v[1], s.v[2]);
    return {{t1 + t2, s.v[0], s.v[1], s.v[2], s.v[3] + t1, s.v[4], s.v[5], s.v[6]}};
}
static inline uint32_t wfree_peel_am7(const State32 &H, const State32 &iv0) {
    uint32_t a[8], s[8];
    for (int i=0;i<8;i++) s[i] = H.v[i] - iv0.v[i];
    a[0]=s[0]; a[1]=s[1]; a[2]=s[2]; a[3]=s[3];
    for (int k = 0; k < 4; k++) {
        uint32_t t2 = S0_32(a[k+1]) + Maj32(a[k+1], a[k+2], a[k+3]);
        a[k+4] = s[4+k] - (a[k] - t2);
    }
    return a[7];
}
static inline uint64_t sm(uint64_t &x) {
    uint64_t z = (x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static inline int naf_weight(uint32_t x) {
    int w = 0; uint64_t v = x;
    while (v) { if (v & 1) { w++; if (v & 2) v++; } v >>= 1; }
    return w;
}
static inline bool lm_ok(uint32_t C, uint32_t D) {
    uint32_t c = D ^ C;
    return ((c & 1U) == 0U) && ((((~(C ^ c)) & ((c >> 1) ^ C)) & 0x7fffffffU) == 0U);
}
static inline void solve_gf2_pair(uint32_t dW, uint32_t x, uint32_t rhs, uint32_t y,
                                  uint32_t ma, uint32_t me, uint32_t mb, int ms, std::vector<uint32_t> &out) {
    uint32_t cin = x ^ dW, cout = y ^ rhs;
    uint32_t fwm = (dW ^ cin) & 0x7fffffffU, fwv = cin >> 1;
    uint32_t fsm = (rhs ^ cout) & 0x7fffffffU, fsv = cout >> 1;
    uint32_t piv_m[32] = {0}; uint8_t piv_r[32] = {0};
    uint32_t fm = fwm;
    while (fm) { int i = __builtin_ctz(fm); fm &= fm - 1; piv_m[i] = 1U << i; piv_r[i] = (fwv >> i) & 1U; }
    uint32_t sm_ = fsm;
    while (sm_) {
        int i = __builtin_ctz(sm_); sm_ &= sm_ - 1;
        uint32_t m = S0_ROW[i]; uint8_t r = (fsv >> i) & 1U;
        while (m) { int p = 31 - __builtin_clz(m); if (piv_m[p]) { m ^= piv_m[p]; r ^= piv_r[p]; } else { piv_m[p] = m; piv_r[p] = r; break; } }
        if (!m && r) return;
    }
    int fc[32], nf = 0; for (int p=0;p<32;p++) if (!piv_m[p]) fc[nf++] = p;
    for (int p=0;p<32;p++) if (piv_m[p]) for (int q=p+1;q<32;q++) if ((piv_m[q]>>p)&1U) { piv_m[q]^=piv_m[p]; piv_r[q]^=piv_r[p]; }
    uint32_t w0 = 0; for (int p=0;p<32;p++) if (piv_m[p] && piv_r[p]) w0 |= (1U << p);
    uint32_t bas[32]; for (int k=0;k<nf;k++) { uint32_t v = 1U << fc[k]; for (int p=0;p<32;p++) if (piv_m[p] && ((piv_m[p]>>fc[k])&1U)) v |= (1U<<p); bas[k]=v; }
    int cap = (nf > 12) ? (1 << 12) : (1 << nf);
    for (int mask=0; mask<cap && (int)out.size()<ms; mask++) {
        uint32_t w = w0, t = (uint32_t)mask;
        while (t) { int k = __builtin_ctz(t); t &= t - 1; w ^= bas[k]; }
        if (!mb || (((w + ma) & mb) == (me & mb))) out.push_back(w);
    }
}
static inline uint64_t count_lm_chains(uint32_t C) {
    uint64_t d0=1, d1=0;
    for (int i=0;i<31;i++) { uint64_t n0=0,n1=0; if((C>>i)&1U){n0+=d0;n1+=d0+d1;} else {n0+=d0+d1;n1+=d1;} d0=n0;d1=n1; }
    return d0+d1;
}
struct S0Solver32 {
    uint32_t dW, rhs, ma, me, mb; int ms; uint64_t nl, nodes; std::vector<uint32_t> *out;
    void dfs_x(int i, uint32_t c, uint32_t xa) {
        if ((int)out->size()>=ms || ++nodes>nl) return;
        uint32_t b=(dW>>i)&1U, nx=xa|((b^c)<<i);
        if (i==31) { uint32_t y=s0_32(nx); if (lm_ok(rhs,y)) solve_gf2_pair(dW,nx,rhs,y,ma,me,mb,ms,*out); return; }
        if (b==c) dfs_x(i+1,b,nx); else { dfs_x(i+1,0,nx); dfs_x(i+1,1,nx); }
    }
    void dfs_y(int i, uint32_t c, uint32_t ya) {
        if ((int)out->size()>=ms || ++nodes>nl) return;
        uint32_t b=(rhs>>i)&1U, ny=ya|((b^c)<<i);
        if (i==31) { uint32_t x=s0_32_inv(ny); if (lm_ok(dW,x)) solve_gf2_pair(dW,x,rhs,ny,ma,me,mb,ms,*out); return; }
        if (b==c) dfs_y(i+1,b,ny); else { dfs_y(i+1,0,ny); dfs_y(i+1,1,ny); }
    }
    void solve(uint32_t _dW, uint32_t _rhs, uint32_t _ma, uint32_t _me, uint32_t _mb, int _ms, uint64_t _nl, std::vector<uint32_t> &_o) {
        dW=_dW; rhs=_rhs; ma=_ma; me=_me; mb=_mb; ms=_ms; nl=_nl; nodes=0; out=&_o; out->clear();
        if (count_lm_chains(rhs) <= count_lm_chains(dW)) dfs_y(0,0,0); else dfs_x(0,0,0);
    }
};
static inline void eval_dW_step32(const State32 &s1, const State32 &s2, int step_idx, bool ka, uint32_t &dW, uint32_t &b1, uint32_t &t21) {
    b1  = s1.v[7] + S1_32(s1.v[4]) + Ch32(s1.v[4], s1.v[5], s1.v[6]) + K256[step_idx];
    t21 = S0_32(s1.v[0]) + Maj32(s1.v[0], s1.v[1], s1.v[2]);
    uint32_t b2  = s2.v[7] + S1_32(s2.v[4]) + Ch32(s2.v[4], s2.v[5], s2.v[6]) + K256[step_idx];
    uint32_t t22 = S0_32(s2.v[0]) + Maj32(s2.v[0], s2.v[1], s2.v[2]);
    dW = ka ? (b1 + t21 - t22 - b2) : (b1 - b2);
}

int main() {
    init_sha256();
    State32 iv0; std::memcpy(iv0.v, H0_256, sizeof(H0_256));
    const uint32_t W3 = 0x7dcc0500U, DELTA = 0x02880100U;

    // PART 1: Measure exact naf(dW[8]) distribution across 10M random (e, f, g) for DELTA=0x02880100!
    std::printf("=== PART 1: EXACT naf(dW[8]) DISTRIBUTION OVER 10M RANDOM (e, f, g) FOR DELTA=0x02880100 ===\n");
    for (int regime = 0; regime < 3; regime++) {
        const char *rname = (regime==0) ? "e&D==0    " : (regime==1 ? "e&D==D    " : "any e     ");
        uint64_t hist[17] = {0}; uint64_t N1 = 10000000ULL;
        #pragma omp parallel
        {
            int tid = omp_get_thread_num(), nth = omp_get_num_threads();
            uint64_t s = 0x93a0000000000000ULL + regime*100003ULL + tid*1009ULL; uint64_t rng = sm(s); rng = sm(rng);
            uint64_t lh[17] = {0};
            for (uint64_t it = 0; it < N1/nth; it++) {
                uint64_t r0 = sm(rng), r1 = sm(rng);
                uint32_t e = (uint32_t)r0, f = (uint32_t)(r0>>32), g = (uint32_t)r1;
                if (regime == 0) e &= ~DELTA;
                else if (regime == 1) e |= DELTA;
                uint32_t ep = e + DELTA;
                uint32_t dw8 = (S1_32(e)+Ch32(e,f,g)) - (S1_32(ep)+Ch32(ep,f,g));
                int nf = std::min(naf_weight(dw8), naf_weight(-dw8));
                if (nf > 16) nf = 16;
                lh[nf]++;
            }
            #pragma omp critical
            { for (int i=0;i<=16;i++) hist[i] += lh[i]; }
        }
        std::printf("  [%s] naf<=4: %6llu | naf<=5: %7llu | naf<=6: %7llu | naf<=7: %7llu | min_seen=%d\n",
                    rname, (unsigned long long)(hist[0]+hist[1]+hist[2]+hist[3]+hist[4]),
                    (unsigned long long)(hist[0]+hist[1]+hist[2]+hist[3]+hist[4]+hist[5]),
                    (unsigned long long)(hist[0]+hist[1]+hist[2]+hist[3]+hist[4]+hist[5]+hist[6]),
                    (unsigned long long)(hist[0]+hist[1]+hist[2]+hist[3]+hist[4]+hist[5]+hist[6]+hist[7]),
                    [&]{for(int i=0;i<=16;i++) if(hist[i]) return i; return 16;}());
    }

    // PART 2: 35s 64-core hunter collecting ALL 24-step full SHA-256 collisions (unconstrained e_7) and ranking by lowest naf(dW[24])!
    std::printf("\n=== PART 2 (35s): 64-CORE LOW-NAF dW[24] 24-STEP FULL SHA-256 COLLISION HUNTER ===\n");
    std::fflush(stdout);
    struct Sol24 { int naf; int hw; uint32_t dW8; uint32_t m1[16]; uint32_t m2[16]; };
    std::vector<Sol24> found;
    std::atomic<uint64_t> tot_d5(0);
    int best_naf = 32;
    double t0 = omp_get_wtime();

    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        uint64_t seed = 0x93a5202612140000ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(seed); rng = sm(rng);
        S0Solver32 sv;
        std::vector<uint32_t> w4s, w5s, w6s, w7s, w8s;
        while ((omp_get_wtime() - t0) < 35.0) {
            uint64_t rv = sm(rng); uint32_t w0 = (uint32_t)rv, w1 = (uint32_t)(rv >> 32);
            State32 st = step32(step32(iv0, K256[0], w0), K256[1], w1);
            bool ok = false; uint32_t w2 = 0; State32 s1;
            for (int tries = 0; tries < 1024; tries++) {
                w2 = (uint32_t)sm(rng); s1 = step32(st, K256[2], w2);
                State32 sc = step32(s1, K256[3], W3);
                if (((sc.v[0] & DELTA) == 0U) && ((sc.v[4] & DELTA) == 0U)) { ok = true; break; }
            }
            if (!ok) continue;
            uint32_t a3 = s1.v[0];
            State32 s2 = step32(s1, K256[3], W3 + DELTA); s1 = step32(s1, K256[3], W3);
            uint32_t dW4, b1_4, t21_4; eval_dW_step32(s1, s2, 4, true, dW4, b1_4, t21_4);
            sv.solve(dW4, -DELTA, b1_4 + t21_4, a3, DELTA, 128, 300000, w4s);
            for (uint32_t w4 : w4s) {
                if ((omp_get_wtime() - t0) >= 35.0) break;
                State32 s1_5 = step32(s1, K256[4], w4), s2_5 = step32(s2, K256[4], w4 + dW4);
                uint32_t dW5, b1_5, t21_5; eval_dW_step32(s1_5, s2_5, 5, true, dW5, b1_5, t21_5);
                sv.solve(dW5, -dW4, b1_5 + t21_5, s1_5.v[0], DELTA, 64, 300000, w5s);
                for (uint32_t w5 : w5s) {
                    if ((omp_get_wtime() - t0) >= 35.0) break;
                    State32 s1_6 = step32(s1_5, K256[5], w5), s2_6 = step32(s2_5, K256[5], w5 + dW5);
                    uint32_t dW6, b1_6, t21_6; eval_dW_step32(s1_6, s2_6, 6, true, dW6, b1_6, t21_6);
                    sv.solve(dW6, -dW5, 0, 0, 0, 64, 300000, w6s);
                    for (uint32_t w6 : w6s) {
                        if ((omp_get_wtime() - t0) >= 35.0) break;
                        State32 s1_7 = step32(s1_6, K256[6], w6), s2_7 = step32(s2_6, K256[6], w6 + dW6);
                        uint32_t dW7, b1_7, t21_7; eval_dW_step32(s1_7, s2_7, 7, false, dW7, b1_7, t21_7);
                        sv.solve(dW7, -dW6, 0, 0, 0, 256, 300000, w7s);
                        for (uint32_t w7 : w7s) {
                            State32 s1_8 = step32(s1_7, K256[7], w7), s2_8 = step32(s2_7, K256[7], w7 + dW7);
                            uint32_t M8 = s1_8.v[4] ^ s2_8.v[4];
                            uint32_t dW8, b1_8, t21_8; eval_dW_step32(s1_8, s2_8, 8, false, dW8, b1_8, t21_8);
                            int nf = std::min(naf_weight(dW8), naf_weight(-dW8));
                            if (nf > 9) continue; // FAST filter: only solve D5 for naf<=9!
                            sv.solve(dW8, -dW7, s1_8.v[3] + b1_8, 0, M8, 8, 800000, w8s);
                            for (uint32_t w8 : w8s) {
                                State32 s1_9 = step32(s1_8, K256[8], w8);
                                uint32_t b1_9 = s1_9.v[7] + S1_32(s1_9.v[4]) + Ch32(s1_9.v[4], s1_9.v[5], s1_9.v[6]) + K256[9];
                                uint32_t w9 = M8 - (s1_9.v[3] + b1_9);
                                uint32_t m1[16]={w0,w1,w2,W3,w4,w5,w6,w7,w8,w9,1,0x55556666U,0,0,0,0};
                                uint32_t m2[16]={w0,w1,w2,W3+DELTA,w4+dW4,w5+dW5,w6+dW6,w7+dW7,w8+dW8,w9,1,0x55556666U-DELTA,0,0,0,0};
                                uint32_t W1[24], W2[24]; std::memcpy(W1, m1, 64); std::memcpy(W2, m2, 64);
                                for (int i=16;i<24;i++) {
                                    W1[i]=s1_32(W1[i-2])+W1[i-7]+s0_32(W1[i-15])+W1[i-16];
                                    W2[i]=s1_32(W2[i-2])+W2[i-7]+s0_32(W2[i-15])+W2[i-16];
                                }
                                State32 c1=iv0, c2=iv0;
                                for (int i=0;i<24;i++) { c1=step32(c1,K256[i],W1[i]); c2=step32(c2,K256[i],W2[i]); }
                                if (std::memcmp(c1.v, c2.v, 32) == 0) {
                                    tot_d5.fetch_add(1, std::memory_order_relaxed);
                                    #pragma omp critical
                                    {
                                        if (nf <= best_naf) {
                                            best_naf = nf;
                                            Sol24 sol; sol.naf = nf; sol.hw = __builtin_popcount(dW8); sol.dW8 = dW8;
                                            std::memcpy(sol.m1, m1, 64); std::memcpy(sol.m2, m2, 64);
                                            found.push_back(sol);
                                            std::printf("  [%.2fs] LOW-NAF 24-STEP COLLISION #%llu!! naf(dW24)=%d, dW24=0x%08x (hw=%d, M8_hw=%d)\n",
                                                        omp_get_wtime()-t0, (unsigned long long)tot_d5.load(), nf, dW8, sol.hw, __builtin_popcount(M8));
                                            std::fflush(stdout);
                                        }
                                    }
                                    break;
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    std::printf("Part 2 done in 35s: found %llu naf<=9 24-step full collisions (best naf=%d)!\n",
                (unsigned long long)tot_d5.load(), best_naf);

    // PART 3: Test lowest-naf winner on BLACK-BOX 33/64 & 34/64-STEP (53.1%!!) SHA-256 with MITM dW[26]==0!
    if (!found.empty()) {
        Sol24 best = found.back();
        const uint32_t HMASK = (1U << 21) - 1;
        std::vector<uint32_t> ht_key(HMASK + 1, 0), ht_val(HMASK + 1, 0);
        std::vector<uint8_t> ht_used(HMASK + 1, 0);
        uint64_t hrng = 0x93a9001ULL;
        for (uint32_t i = 0; i < (1U << 20); i++) {
            uint32_t w11 = (uint32_t)sm(hrng), ds0 = s0_32(w11 - DELTA) - s0_32(w11);
            uint32_t h = (ds0 * 0x9e3779b1U) >> 11;
            while (ht_used[h] && ht_key[h] != ds0) h = (h + 1) & HMASK;
            if (!ht_used[h]) { ht_used[h] = 1; ht_key[h] = ds0; ht_val[h] = w11; }
        }
        uint32_t dW8 = best.dW8, best_w11 = 0x80540600U, best_w24 = 0; bool exact_zero = false;
        #pragma omp parallel
        {
            int tid = omp_get_thread_num(); uint64_t s = 0x93ab000000000000ULL + tid*1009ULL; uint64_t rng = sm(s); rng = sm(rng);
            for (uint32_t it = 0; it < (1U << 20) && !exact_zero; it++) {
                uint32_t w24 = (uint32_t)sm(rng), need = -(s1_32(w24 + dW8) - s1_32(w24));
                uint32_t h = (need * 0x9e3779b1U) >> 11;
                while (ht_used[h]) {
                    if (ht_key[h] == need) {
                        #pragma omp critical
                        { if (!exact_zero) { exact_zero = true; best_w11 = ht_val[h]; best_w24 = w24; } }
                        break;
                    }
                    h = (h + 1) & HMASK;
                }
            }
        }
        const uint64_t N = 1ULL << 27; // 134.2M pairs (~1.2s!)
        int64_t c33[32]={0}, c34[32]={0};
        State32 p1 = iv0, p2 = iv0;
        for (int i=0;i<10;i++) { p1=step32(p1,K256[i],best.m1[i]); p2=step32(p2,K256[i],best.m2[i]); }
        #pragma omp parallel
        {
            int tid = omp_get_thread_num(), nth = omp_get_num_threads(); uint64_t per = N/nth;
            uint64_t s = 0x93ac000000000000ULL + tid*1009ULL; uint64_t rng = sm(s); rng = sm(rng);
            int64_t l33[32]={0}, l34[32]={0};
            for (uint64_t it=0; it<per; it++) {
                uint32_t W1[34], W2[34]; std::memcpy(W1, best.m1, 40); std::memcpy(W2, best.m2, 40);
                uint64_t r1 = sm(rng), r2 = sm(rng);
                W1[11]=best_w11; W2[11]=best_w11-DELTA;
                W1[12]=W2[12]=(uint32_t)r1; W1[13]=W2[13]=(uint32_t)(r1>>32);
                W1[14]=W2[14]=(uint32_t)r2; W1[15]=W2[15]=(uint32_t)(r2>>32);
                uint32_t w16=s1_32(W1[14])+W1[9]+s0_32(W1[1])+W1[0];
                uint32_t w18=s1_32(w16)+W1[11]+s0_32(W1[3])+W1[2];
                uint32_t w20=s1_32(w18)+W1[13]+s0_32(W1[5])+W1[4];
                uint32_t w22=s1_32(w20)+W1[15]+s0_32(W1[7])+W1[6];
                W1[10]=W2[10]=best_w24-s1_32(w22)-s1_32(W1[15])-s0_32(W1[2])-W1[1]-s0_32(W1[9])-W1[8];
                for (int i=16;i<34;i++) {
                    W1[i]=s1_32(W1[i-2])+W1[i-7]+s0_32(W1[i-15])+W1[i-16];
                    W2[i]=s1_32(W2[i-2])+W2[i-7]+s0_32(W2[i-15])+W2[i-16];
                }
                State32 s1=p1, s2=p2;
                for (int i=10;i<33;i++) { s1=step32(s1,K256[i],W1[i]); s2=step32(s2,K256[i],W2[i]); }
                State32 H1, H2;
                for (int k=0;k<8;k++) { H1.v[k]=s1.v[k]+iv0.v[k]; H2.v[k]=s2.v[k]+iv0.v[k]; }
                uint32_t x33 = wfree_peel_am7(H1, iv0) ^ wfree_peel_am7(H2, iv0);
                for (int b=0;b<32;b++) l33[b] += ((x33>>b)&1U) ? -1 : 1;
                s1=step32(s1,K256[33],W1[33]); s2=step32(s2,K256[33],W2[33]);
                for (int k=0;k<8;k++) { H1.v[k]=s1.v[k]+iv0.v[k]; H2.v[k]=s2.v[k]+iv0.v[k]; }
                uint32_t x34 = wfree_peel_am7(H1, iv0) ^ wfree_peel_am7(H2, iv0);
                for (int b=0;b<32;b++) l34[b] += ((x34>>b)&1U) ? -1 : 1;
            }
            #pragma omp critical
            { for (int b=0;b<32;b++) { c33[b]+=l33[b]; c34[b]+=l34[b]; } }
        }
        double sqN = std::sqrt((double)N);
        auto rep = [&](const char *lbl, int64_t *c) {
            double bz=0, bc=0; int bb=0, sc=0;
            for (int b=0;b<32;b++) { double z=std::fabs((double)c[b])/sqN; if(z>=5.0) sc++; if(z>bz){bz=z;bb=b;bc=(double)c[b]/(double)N;} }
            std::printf("  [%s] max |Z| = %8.2f sigma (bit %2d, corr=%+.6f = 2^%.2f) | >=5sigma: %2d/32\n",
                        lbl, bz, bb, bc, (bc!=0)?std::log2(std::fabs(bc)):-99.0, sc);
        };
        std::printf("\n=== PART 3 (N=2^27=134.2M pairs): naf(dW24)=%d, dW24=0x%08x, exact dW26==0? %d ===\n", best.naf, dW8, (int)exact_zero);
        std::printf("  M1[0..9] = ["); for(int i=0;i<10;i++) std::printf("0x%08x%s", best.m1[i], i<9?",":"]\n");
        std::printf("  M2[0..9] = ["); for(int i=0;i<10;i++) std::printf("0x%08x%s", best.m2[i], i<9?",":"]\n");
        std::printf("  w11=0x%08x w24=0x%08x\n", best_w11, best_w24);
        rep("BLACK-BOX 33/64 (51.6%) H_33->a_26", c33);
        rep("BLACK-BOX 34/64 (53.1%) H_34->a_27", c34);
    }
    return 0;
}
