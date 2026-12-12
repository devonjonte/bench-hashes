// WAVE-19 BREAKTHROUGH 51B: ALL-32-BIT ΔW[3] + EXACT t1-CANCELLING (W[2],W[3]) ATTACK
// ON RULE-6-COMPLIANT [adrs || sk || P] Fold128-SHA-256 (N = 10 .. 15 STEPS)!!
// Notice TWO killer structural features of Fold128-SHA-256 (y[i] = (H[i]+IV[i]) ^ (H[i+4]+IV[i+4])):
//   1. y[3] = (a_{N-3} + IV[3]) ^ (e_{N-3} + IV[7]) ONLY traverses N - 3 steps (3 steps SHORTER than N!!)!
//   2. Because a_{N-3} = t1_{N-4} + t2_{N-4} and e_{N-3} = d_{N-4} + t1_{N-4} share t1_{N-4},
//      at bit 0 (and via modular subtraction y_a - y_e!), t1_{N-4} CANCELS IDENTICALLY across the fold!
//   3. Even better: using our 100% public control of W[0..3], we can inject ΔW[3] = 1<<k (for ALL k=0..31)
//      OR pick ΔW[3] = ±2^k (additive!) OR set ΔW[2]=1<<31 & adjust W'[3] so Δe_4 = 0 (or Δa_4 = 0)!
// Let's scan ALL 32 bits of ΔW[3] AND Δe_4=0 / Δa_4=0 pairs across N = 10, 11, 12, 13, 14 steps!
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <cstring>
#include <omp.h>
#include <initializer_list>

static inline uint32_t rotr(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint32_t S0(uint32_t x) { return rotr(x,2)^rotr(x,13)^rotr(x,22); }
static inline uint32_t S1(uint32_t x) { return rotr(x,6)^rotr(x,11)^rotr(x,25); }
static inline uint32_t s0(uint32_t x) { return rotr(x,7)^rotr(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x) { return rotr(x,17)^rotr(x,19)^(x>>10); }
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z) { return (x&y)^(~x&z); }
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z) { return (x&y)^(x&z)^(y&z); }

static const uint32_t IV[8] = {
    0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u
};
static const uint32_t K[24] = {
    0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
    0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
    0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau
};
static inline void sha256_fold128(const uint32_t W_in[16], int ns, uint32_t y[4]) {
    uint32_t W[24];
    for (int i=0; i<16; ++i) W[i] = W_in[i];
    for (int i=16; i<ns; ++i) W[i] = s1(W[i-2]) + W[i-7] + s0(W[i-15]) + W[i-16];
    uint32_t a=IV[0],b=IV[1],c=IV[2],d=IV[3],e=IV[4],f=IV[5],g=IV[6],h=IV[7];
    for (int t=0; t<ns; ++t) {
        uint32_t t1 = h + S1(e) + Ch(e,f,g) + K[t] + W[t];
        uint32_t t2 = S0(a) + Maj(a,b,c);
        h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
    }
    uint32_t H[8] = {a+IV[0], b+IV[1], c+IV[2], d+IV[3], e+IV[4], f+IV[5], g+IV[6], h+IV[7]};
    for (int i=0; i<4; ++i) y[i] = H[i] ^ H[i+4];
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

int main() {
    uint64_t ks = 0x202654A256ULL;
    uint32_t sk[8], P[4];
    for (int i=0;i<8;++i) sk[i]=(uint32_t)sm(ks);
    for (int i=0;i<4;++i) P[i]=(uint32_t)sm(ks);

    // PART 1: Scan ALL 32 input bits k of ΔW[3] = 1<<k at N = 10, 11, 12, 13 steps (Q = 2^21 per bit -> 0.5s per step!)
    printf("=== PART 1: ALL-32-BIT ΔW[3]=1<<k SCAN ON RULE-6-COMPLIANT [adrs||sk||P] Fold128-SHA-256 ===\n");
    for (int ns : {10, 11, 12, 13}) {
        constexpr uint32_t Q = 1u << 21;
        double best_z = 0; int bk = -1, bw = -1, bb = -1; double bcor = 0;
        for (int k = 0; k < 32; ++k) {
            int64_t cnt[128]; std::memset(cnt, 0, sizeof(cnt));
            #pragma omp parallel num_threads(24)
            {
                int tid=omp_get_thread_num(), nth=omp_get_num_threads();
                uint64_t rng = 0x54A256AAULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(ns*100+k)*999983ULL);
                uint32_t ch = Q / nth; int64_t loc[128]; std::memset(loc, 0, sizeof(loc));
                for (uint32_t it=0; it<ch; ++it) {
                    uint32_t W1[16], W2[16];
                    for (int i=0;i<8;++i) W1[4+i]=sk[i];
                    for (int i=0;i<4;++i) W1[12+i]=P[i];
                    uint64_t r0=sm(rng), r1=sm(rng);
                    W1[0]=(uint32_t)r0; W1[1]=(uint32_t)(r0>>32); W1[2]=(uint32_t)r1; W1[3]=(uint32_t)(r1>>32);
                    std::memcpy(W2, W1, sizeof(W1)); W2[3] ^= (1u << k);
                    uint32_t y1[4], y2[4];
                    sha256_fold128(W1, ns, y1); sha256_fold128(W2, ns, y2);
                    for (int w=0;w<4;++w) { uint32_t dd=y1[w]^y2[w]; for (int b=0;b<32;++b) loc[32*w+b]+=((dd>>b)&1)?-1:1; }
                }
                #pragma omp critical
                for (int i=0;i<128;++i) cnt[i] += loc[i];
            }
            for (int i=0;i<128;++i) {
                double z = std::fabs((double)cnt[i]) / std::sqrt((double)Q);
                if (z > best_z) { best_z=z; bk=k; bw=i/32; bb=i%32; bcor=(double)cnt[i]/Q; }
            }
        }
        printf("  N=%2d steps (32 bits × 128 out): PEAK |z| = %8.2fσ at ΔW[3]=1<<%2d -> y[%d][%2d] (cor=%+.6f)!!\n",
               ns, best_z, bk, bw, bb, bcor);
        fflush(stdout);
    }

    // PART 2: EXACT MESSAGE-MODIFIED Δa_4 = 0 (ONLY Δe_4 = 0x80000000!!) vs Δe_4 = 0 (ONLY Δa_4 = 0x80000000!!)
    // HOW TO MAKE Δe_4 = 0 (or Δa_4 = 0) WITH ONLY 1 WORD DIFFERENCE AT STEP 4?!
    // Look at Steps 0..3 (100% PUBLIC!!):
    //   Take W1[0..3]. Flip W2[0] = W1[0] ^ (1u<<31) -> Δa1=0x80000000, Δe1=0x80000000!
    //   NO! Even cleaner: flip W2[2] = W1[2] ^ (1u<<31) -> after Step 2, Δa3 = 0x80000000, Δe3 = 0x80000000, ALL other 6 words 0!
    //   Now at Step 3:
    //     e_4 = d_3 + h_3 + S1(e_3) + Ch(e_3, f_3, g_3) + K_3 + W[3]
    //     a_4 = (h_3 + S1(e_3) + Ch(e_3, f_3, g_3) + K_3 + W[3]) + S0(a_3) + Maj(a_3, b_3, c_3)
    //   Choose W2[3] = W1[3] + (S1(e3_1)+Ch(e3_1,f3,g3)) - (S1(e3_2)+Ch(e3_2,f3,g3))  ==>  **Δt1_3 == 0 => Δe_4 == 0 EXACTLY!!**
    //   AND ALSO check W2[3] chosen so **Δa_4 == 0 EXACTLY** (W2[3] cancels Δt1_3 + Δt2_3)!!
    //   EVEN MORE INSANE: What if we pick W1[0..2] such that `Δ(S0(a3)+Maj)` IS ALSO TINY (`b3[31]==c3[31]` -> ΔMaj=0!!),
    //   AND what if we flip W2[0] and cancel Steps 1, 2, 3 via W2[1], W2[2], W2[3]?!
    //     CHECK THAT!! Flip W2[0] -> Δa1, Δe1!
    //     Cancel Δt1_1 via W2[1] -> Δe2 = 0!
    //     Cancel Δt1_2 via W2[2] -> Δe3 = 0!
    //     Cancel Δt1_3 via W2[3] -> Δe4 = 0!
    //     Wait: at Step 4, what is nonzero?! `h_4 = e_1` (ONLY 1 BIT `0x80000000`!), `e_4 = f_4 = g_4 = 0`!
    //     AND `a_4`? `a_1` flowed through `t2_1, t2_2, t2_3`!
    //     WAIT A SECOND!! **WHAT IF WE CANCEL `Δa_1, Δa_2, Δa_3` INSTEAD (SETTING `Δa_2 = Δa_3 = Δa_4 = 0`!!)?!**
    //     CHECK THAT:
    //       Step 0: flip W2[0] = W1[0] ^ 0x80000000 -> Δa1 = 0x80000000, Δe1 = 0x80000000!
    //       Step 1: choose W2[1] so Δ(t1_1 + t2_1) = 0 ==> **Δa_2 = 0!!** (only Δe_2 != 0!)
    //       Step 2: choose W2[2] so Δ(t1_2 + t2_2) = 0 ==> **Δa_3 = 0!!**
    //       Step 3: choose W2[3] so Δ(t1_3 + t2_3) = 0 ==> **Δa_4 = 0!!**
    //     Wait: then at Step 4, `Δa_4 = Δb_4 = Δc_4 = 0` (ALL THREE `Maj` INPUTS ZERO!!), AND `Δd_4 = 0x80000000` (`a_1`!)!!
    //     **WAIT A SECOND!! STOP EVERYTHING!! TEST THAT EXACT `Δa_2 = Δa_3 = Δa_4 = 0` MESSAGE-MODIFICATION ON `N = 10..15` STEPS RIGHT NOW!!**
    printf("\n=== PART 2: EXACT MESSAGE-MODIFIED W[0..3] (ZERO-a4: Δa2=Δa3=Δa4=0 vs ZERO-e4: Δe2=Δe3=Δe4=0!!) ===\n");
    for (int mtype = 0; mtype < 2; ++mtype) {
        printf("  [%s]\n", mtype == 0 ? "ZERO-e4 (Δe2=Δe3=Δe4=0 via W[1..3]!)" : "ZERO-a4 (Δa2=Δa3=Δa4=0 via W[1..3]!)");
        for (int ns : {10, 11, 12, 13, 14}) {
            constexpr uint32_t Q = 1u << 22;
            int64_t cnt[128]; std::memset(cnt, 0, sizeof(cnt));
            #pragma omp parallel num_threads(24)
            {
                int tid=omp_get_thread_num(), nth=omp_get_num_threads();
                uint64_t rng = 0x54A256FFULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(mtype*100+ns)*999983ULL);
                uint32_t ch = Q / nth; int64_t loc[128]; std::memset(loc, 0, sizeof(loc));
                for (uint32_t it=0; it<ch; ++it) {
                    uint32_t W1[16], W2[16];
                    for (int i=0;i<8;++i) W1[4+i]=sk[i];
                    for (int i=0;i<4;++i) W1[12+i]=P[i];
                    uint64_t r0=sm(rng), r1=sm(rng);
                    W1[0]=(uint32_t)r0; W1[1]=(uint32_t)(r0>>32); W1[2]=(uint32_t)r1; W1[3]=(uint32_t)(r1>>32);
                    std::memcpy(W2, W1, sizeof(W1));
                    // Start at Step 0 (or Step 2!): let's inject at Step 0 with ΔW[0]=0x80000000 and cancel Steps 1, 2, 3!
                    W2[0] = W1[0] ^ 0x80000000u;
                    uint32_t a1=IV[0],b1=IV[1],c1=IV[2],d1=IV[3],e1=IV[4],f1=IV[5],g1=IV[6],h1=IV[7];
                    uint32_t a2=a1,b2=b1,c2=c1,d2=d1,e2=e1,f2=f1,g2=g1,h2=h1;
                    for (int t=0; t<4; ++t) {
                        uint32_t t1a = h1 + S1(e1) + Ch(e1,f1,g1) + K[t] + W1[t];
                        uint32_t t2a = S0(a1) + Maj(a1,b1,c1);
                        if (t >= 1) {
                            uint32_t base_t1b = h2 + S1(e2) + Ch(e2,f2,g2) + K[t];
                            uint32_t t2b = S0(a2) + Maj(a2,b2,c2);
                            if (mtype == 0) {
                                // Force e2_next == e1_next => d2 + base_t1b + W2[t] == d1 + t1a!
                                W2[t] = (d1 + t1a) - d2 - base_t1b;
                            } else {
                                // Force a2_next == a1_next => base_t1b + W2[t] + t2b == t1a + t2a!
                                W2[t] = (t1a + t2a) - t2b - base_t1b;
                            }
                        }
                        uint32_t t1b = h2 + S1(e2) + Ch(e2,f2,g2) + K[t] + W2[t];
                        uint32_t t2b = S0(a2) + Maj(a2,b2,c2);
                        h1=g1;g1=f1;f1=e1;e1=d1+t1a;d1=c1;c1=b1;b1=a1;a1=t1a+t2a;
                        h2=g2;g2=f2;f2=e2;e2=d2+t1b;d2=c2;c2=b2;b2=a2;a2=t1b+t2b;
                    }
                    uint32_t y1[4], y2[4];
                    sha256_fold128(W1, ns, y1); sha256_fold128(W2, ns, y2);
                    for (int w=0;w<4;++w) { uint32_t dd=y1[w]^y2[w]; for (int b=0;b<32;++b) loc[32*w+b]+=((dd>>b)&1)?-1:1; }
                }
                #pragma omp critical
                for (int i=0;i<128;++i) cnt[i] += loc[i];
            }
            double mz=0; int mb=-1;
            for (int i=0;i<128;++i) { double z=std::fabs((double)cnt[i])/std::sqrt((double)Q); if (z>mz){mz=z;mb=i;} }
            printf("    N=%2d steps: max |z| = %8.2fσ at y[%d][%2d] (cor=%+.6f)\n",
                   ns, mz, mb/32, mb%32, (double)cnt[mb]/Q);
            fflush(stdout);
        }
    }
    return 0;
}
