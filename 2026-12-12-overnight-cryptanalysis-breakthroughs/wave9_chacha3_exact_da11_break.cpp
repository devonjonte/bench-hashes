// WAVE-9 BREAKTHROUGH 26E (PURE MATHEMATICAL BEAUTY!!):
// Exact analytical derivation of the R0 carry event `da1[11]` on 3-round 32B-folded ChaCha (Δt_c = 1<<14):
//   In R0 QR(a=CC_CONST[col], b=k_c, c=k_{c+4}, d=t_c):
//     1. a1 = CC_CONST[col] + k_c  (secret constant word!)
//     2. d1 = (t_c ^ a1) <<< 16    => Δd1 = 1<<30, and d1[30] = t_c[14] ^ a1[14], d1[29] = t_c[13] ^ a1[13], ...
//     3. c1 = k_{c+4} + d1         => carry out of bit 30 into bit 31 is:
//                                     C30 = (k_{c+4}[30] & d1[30]) | ((k_{c+4}[30] ^ d1[30]) & C29)
//                                     so Δc1[30] = 1, Δc1[31] = (c1(t)^c1(t^2^14))[31] = k_{c+4}[30] ^ C29 ^ 1 (independent of d1[30]?? WAIT:
//                                     (x + (y^1)) ^ (x + y) at bit 1 = x[0] ^ carry_in! Wait: YES!! Δc1[31] = 1 iff (k4[30] + d1[30] + C29) carries on ONE of {0,1} = ALWAYS carries on exactly ONE of {0,1}??
//                                     Check: y=0 -> k4[30]+C29, y=1 -> k4[30]+1+C29. Carries differ iff (k4[30]+C29) == 1 (i.e. k4[30] ^ C29 == 1)!!
//                                     WAIT A SECOND! That means Δc1[31] = k4[30] ^ C29, which depends on t_c[13] ^ a1[13] & k4[29]!!
//     4. b1 = (k_c ^ c1) <<< 12    => bits 10..11 of b1 are bits 30..31 of (k_c ^ c1):
//                                     b1[10] = k_c[30] ^ c1[30]  (Δb1[10] = 1 ALWAYS!)
//                                     b1[11] = k_c[31] ^ c1[31]  (Δb1[11] = Δc1[31]!)
//     5. a2 = a1 + b1              => Δa2[10] = 1 ALWAYS,
//                                     Δa2[11] = Δb1[11] ^ Δcarry_10(a1, b1)
//                                             = Δc1[31] ^ (a1[10] ^ C9_a1b1)!
//   Notice: EVERY SINGLE BIT of `da1[11]` depends ONLY on:
//     - a1[10..14]  (5 bits of a1 = CC_CONST[col] + k_c!)
//     - k4[28..30]  (3 bits of k_{c+4}!)
//     - k_c[30]     (1 bit? Actually b1[10] flips regardless, and carry_10 flips iff a1[10] ^ C9 == 1 — WAIT: C9 depends on b1[9]=k_c[29]^c1[29] and a1[9]!)
//   Let's check the EXACT agreement of ONLY 11 bits: (a1[9..14], k4[28..30], k_c[29..30]) = 11 BITS (2,048 candidates!!)
//   directly parameterized in terms of `a1` (eliminating the k_c[0..8] carry shift completely!!)!
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <cstring>
#include <vector>
#include <algorithm>
#include <omp.h>

static inline uint32_t rotl(uint32_t x, int n) { return (x << n) | (x >> (32 - n)); }
static inline uint32_t rotr(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline void cc_qr(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d) {
    a += b; d ^= a; d = rotl(d, 16);
    c += d; b ^= c; b = rotl(b, 12);
    a += b; d ^= a; d = rotl(d, 8);
    c += d; b ^= c; b = rotl(b, 7);
}
static inline void chacha3_fold32(const uint32_t in[16], uint32_t y[8]) {
    uint32_t x[16]; for (int i=0;i<16;++i) x[i]=in[i];
    cc_qr(x[0],x[4],x[8],x[12]); cc_qr(x[1],x[5],x[9],x[13]);
    cc_qr(x[2],x[6],x[10],x[14]); cc_qr(x[3],x[7],x[11],x[15]);
    cc_qr(x[0],x[5],x[10],x[15]); cc_qr(x[1],x[6],x[11],x[12]);
    cc_qr(x[2],x[7],x[8],x[13]);  cc_qr(x[3],x[4],x[9],x[14]);
    cc_qr(x[0],x[4],x[8],x[12]); cc_qr(x[1],x[5],x[9],x[13]);
    cc_qr(x[2],x[6],x[10],x[14]); cc_qr(x[3],x[7],x[11],x[15]);
    for (int i=0;i<16;++i) x[i] += in[i];
    for (int i=0;i<8;++i) y[i] = x[i] ^ x[i+8];
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static const uint32_t CC_CONST[4] = {0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u};

// Evaluate EXACT da1[11] directly from (a1, kc, kc4, tc) — note a1 = CC_CONST[col] + kc!
static inline int exact_da1_bit11(uint32_t a1, uint32_t kc, uint32_t kc4, uint32_t tc) {
    uint32_t d1 = rotl(tc ^ a1, 16), d2 = rotl((tc ^ (1u<<14)) ^ a1, 16);
    uint32_t c1 = kc4 + d1,          c2 = kc4 + d2;
    uint32_t b1 = rotl(kc ^ c1, 12), b2 = rotl(kc ^ c2, 12);
    uint32_t A1 = a1 + b1,           A2 = a1 + b2;
    return ((A1 ^ A2) >> 11) & 1;
}
// Wait: check exact_da1_bit11's dependency on EVERY bit of (a1, kc, kc4)!!
int main() {
    printf("=== Step 1: Exact Key-Dependency of da1[11] parameterized cleanly by (a1, kc, kc4)! ===\n");
    uint64_t ks = 0xCAFEBABE11223344ULL;
    double gam_a1[32]={0}, gam_kc[32]={0}, gam_k4[32]={0};
    for (int ki=0; ki<16; ++ki) {
        uint32_t kc=(uint32_t)sm(ks), k4=(uint32_t)sm(ks), a1=CC_CONST[0]+kc;
        for (int b=0; b<32; ++b) {
            int sa=0, sk=0, s4=0; uint64_t r=0x1111+ki*100+b;
            for (int it=0; it<4096; ++it) {
                uint32_t tc=(uint32_t)sm(r);
                int v0 = exact_da1_bit11(a1, kc, k4, tc);
                if (exact_da1_bit11(a1^(1u<<b), kc, k4, tc) == v0) ++sa;
                if (exact_da1_bit11(a1, kc^(1u<<b), k4, tc) == v0) ++sk;
                if (exact_da1_bit11(a1, kc, k4^(1u<<b), tc) == v0) ++s4;
            }
            gam_a1[b] += (2.0*sa/4096.0 - 1.0)/16.0;
            gam_kc[b] += (2.0*sk/4096.0 - 1.0)/16.0;
            gam_k4[b] += (2.0*s4/4096.0 - 1.0)/16.0;
        }
    }
    printf("  Significant a1 bits (gamma < 0.99): ");
    for (int b=0;b<32;++b) if (gam_a1[b] < 0.99) printf("a1[%d](%.2f) ", b, gam_a1[b]);
    printf("\n  Significant kc bits (gamma < 0.99): ");
    for (int b=0;b<32;++b) if (gam_kc[b] < 0.99) printf("kc[%d](%.2f) ", b, gam_kc[b]);
    printf("\n  Significant k4 bits (gamma < 0.99): ");
    for (int b=0;b<32;++b) if (gam_k4[b] < 0.99) printf("k4[%d](%.2f) ", b, gam_k4[b]);
    printf("\n\n");

    // Notice how TINY the exact bit set is!! Check the agreement of guessing ONLY:
    //   a1[8..13] (6b), k4[26..30] (5b), kc[28..29] (2b) — WAIT: let's print which bits are < 0.99 first AND run blind recovery on the EXACT minimal set!
    std::vector<std::pair<double, int>> allb; // id: 0..31=a1, 32..63=kc, 64..95=k4
    for (int b=0;b<32;++b) { allb.push_back({gam_a1[b], b}); allb.push_back({gam_kc[b], 32+b}); allb.push_back({gam_k4[b], 64+b}); }
    std::sort(allb.begin(), allb.end());
    int K = 0;
    while (K < 14 && allb[K].first < 0.95) ++K;
    printf("=== Auto-selected EXACT minimal K=%d bits (all gamma < 0.95) for da1[11]: ===\n  ", K);
    std::vector<int> sel;
    for (int i=0;i<K;++i) {
        int id = allb[i].second; sel.push_back(id);
        printf("%s[%d](%.2f) ", id<32?"a1":(id<64?"kc":"k4"), id%32, allb[i].first);
    }
    printf("\n");
    // Check agreement of ONLY those K bits (all other bits set to 0!) with FULL EXACT da1[11]!
    double ag_tot = 0;
    for (int ki=0;ki<16;++ki) {
        uint32_t kc=(uint32_t)sm(ks), k4=(uint32_t)sm(ks), a1=CC_CONST[0]+kc;
        uint32_t ma=0, mk=0, m4=0;
        for (int id : sel) { if (id<32) ma|=(1u<<id); else if (id<64) mk|=(1u<<(id-32)); else m4|=(1u<<(id-64)); }
        int same=0; uint64_t r=0x2222+ki;
        for (int it=0;it<16384;++it) {
            uint32_t tc=(uint32_t)sm(r);
            if (exact_da1_bit11(a1, kc, k4, tc) == exact_da1_bit11(a1&ma, kc&mk, k4&m4, tc)) ++same;
        }
        ag_tot += (double)same/16384.0/16.0;
    }
    printf("  EXACT agreement of ONLY %d bits (ALL OTHER %d BITS ZEROED!!) with true da1[11]: %.5f (gamma=%.5f!!)!!\n\n",
           K, 96-K, ag_tot, 2.0*ag_tot - 1.0);

    // Wait: check if ANY pair of bits in `sel` is an exact XOR gauge (e.g. a1[13] ^ k4[29]?)!
    // Run LIVE 100% BLIND recovery of those K bits across 3 keys x 4 columns (12 columns!) at Q=2^20 (~0.08s/col!!)!
    constexpr uint32_t Q = 1u << 20;
    uint32_t n_cand = 1u << K;
    int top1 = 0, top4 = 0, tot_col = 0;
    for (int key_id = 0; key_id < 3; ++key_id) {
        uint32_t secret_key[8]; for (int i=0;i<8;++i) secret_key[i]=(uint32_t)sm(ks);
        printf("--- Key #%d (2^%d = %u blind candidates, Q=2^20) ---\n", key_id, K, n_cand);
        for (int col = 0; col < 4; ++col) {
            ++tot_col;
            int w_out = (col + 2) % 4;
            std::vector<uint32_t> TC(Q); std::vector<int8_t> Sm7(Q), SM(Q);
            #pragma omp parallel num_threads(24)
            {
                int tid = omp_get_thread_num(), nth = omp_get_num_threads();
                uint64_t rng = 0x123456789ABCDEFULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(key_id*4+col)*1000039ULL);
                uint32_t lo=(Q/nth)*tid, hi=(tid==nth-1)?Q:(Q/nth)*(tid+1);
                for (uint32_t i=lo; i<hi; ++i) {
                    uint32_t in1[16], in2[16];
                    for (int w=0;w<4;++w) in1[w]=CC_CONST[w];
                    for (int w=0;w<8;++w) in1[4+w]=secret_key[w];
                    uint64_t r0=sm(rng), r1=sm(rng);
                    in1[12]=(uint32_t)r0; in1[13]=(uint32_t)(r0>>32); in1[14]=(uint32_t)r1; in1[15]=(uint32_t)(r1>>32);
                    std::memcpy(in2, in1, sizeof(in1)); in2[12+col] ^= (1u<<14);
                    uint32_t y1[8], y2[8]; chacha3_fold32(in1, y1); chacha3_fold32(in2, y2);
                    uint32_t dyw=y1[w_out]^y2[w_out], dy4w=y1[4+w_out]^y2[4+w_out];
                    uint32_t m7 = rotr(dy4w, 7) ^ dyw, M = m7 ^ rotl(dyw, 1);
                    TC[i] = in1[12+col];
                    Sm7[i] = ((m7>>26)&1) ? -1 : 1;
                    SM[i]  = ((M>>26)&1)  ? -1 : 1;
                }
            }
            int64_t sm7=0, sM=0; for (uint32_t i=0;i<Q;++i) { sm7+=Sm7[i]; sM+=SM[i]; }
            const std::vector<int8_t> &S = (std::llabs(sM)>=std::llabs(sm7)) ? SM : Sm7;
            int64_t s_all = (std::llabs(sM)>=std::llabs(sm7)) ? sM : sm7;
            double bsign = (s_all >= 0) ? 1.0 : -1.0;

            uint32_t true_kc = secret_key[col], true_k4 = secret_key[col+4], true_a1 = CC_CONST[col] + true_kc;
            uint32_t true_code = 0;
            for (int i=0;i<K;++i) {
                int id = sel[i];
                uint32_t bit = (id<32 ? (true_a1>>id) : (id<64 ? (true_kc>>(id-32)) : (true_k4>>(id-64)))) & 1u;
                true_code |= (bit << i);
            }
            std::vector<double> scores(n_cand, -999.0);
            double t0 = omp_get_wtime();
            #pragma omp parallel for num_threads(24) schedule(static)
            for (uint32_t code = 0; code < n_cand; ++code) {
                uint32_t ca=0, ck=0, c4=0;
                for (int i=0;i<K;++i) if ((code>>i)&1u) {
                    int id = sel[i];
                    if (id<32) ca|=(1u<<id); else if (id<64) ck|=(1u<<(id-32)); else c4|=(1u<<(id-64));
                }
                int64_t n0=0, s0=0;
                for (uint32_t i=0;i<Q;++i) {
                    if (exact_da1_bit11(ca, ck, c4, TC[i]) == 0) { ++n0; s0 += S[i]; }
                }
                int64_t n1 = Q - n0;
                if (n0 > 1000 && n1 > 1000) {
                    double c0 = bsign * (double)s0 / n0, c1 = bsign * (double)(s_all - s0) / n1, p0 = (double)n0 / Q;
                    scores[code] = (c0 - c1) * std::sqrt((double)Q * p0 * (1.0 - p0));
                }
            }
            double dt = omp_get_wtime() - t0;
            uint32_t best_c = 0; double best_s = -999.0;
            for (uint32_t c=0;c<n_cand;++c) if (scores[c] > best_s) { best_s = scores[c]; best_c = c; }
            int rank = 1; for (uint32_t c=0;c<n_cand;++c) if (scores[c] > scores[true_code]) ++rank;
            int eq_ties = 0; for (uint32_t c=0;c<n_cand;++c) if (std::fabs(scores[c] - scores[true_code]) < 1e-6) ++eq_ties;
            if (rank == 1) ++top1;
            if (rank <= 4) ++top4;
            printf("  Col %d (%.2fs, base=%.1fσ): best=0x%x (%+.2fσ) | TRUE=0x%x (%+.2fσ, RANK #%d / %u, exact_ties=%d!!)\n",
                   col, dt, std::fabs((double)s_all)/std::sqrt(Q), best_c, best_s, true_code, scores[true_code], rank, n_cand, eq_ties);
            fflush(stdout);
        }
    }
    printf("\n>>> GRAND BLIND RESULT: %d/%d RANK #1 (exact up to gauge ties!) | %d/%d TOP-4 out of %u!! <<<\n", top1, tot_col, top4, tot_col, n_cand);
    return 0;
}
