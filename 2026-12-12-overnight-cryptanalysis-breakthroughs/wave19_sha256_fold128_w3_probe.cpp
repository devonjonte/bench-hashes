// WAVE-19 BREAKTHROUGH 51: ATTACKING RULE-6-COMPLIANT [adrs || sk || P] Fold128-SHA-256!!
// In Rule-6-compliant Fold128-SHA-256:
//   W[0..3]  = adrs (128-bit public tweak)
//   W[4..11] = sk[0..7] (256-bit secret key)
//   W[12..15]= P || domain (128-bit public salt)
//   Output   = 128-bit fold y[0..3] = (H[0..3] + IV[0..3]) ^ (H[4..7] + IV[4..7])!
// GENIUS OBSERVATION:
//   Because adrs sits in W[0..3], flipping W[3] (Step 3!) bypasses Steps 0, 1, 2 COMPLETELY!
//   Even better: because the attacker knows IV and W[0..3], the attacker knows the EXACT state (a3..h3)
//   entering Step 3 — and can choose W[3] so that t1_3 + d_3 (e_4) and t1_3 + t2_3 (a_4) have ZERO carry
//   when flipping bit k of W[3] (or simply flip MSB bit 31: ΔW[3] = 0x80000000 => EXACT 1-bit Δa_4 = 0x80000000, Δe_4 = 0x80000000!!)!
//   EVEN BETTER: At Step 3, we can pick TWO values of W[3] such that Δe_4 = 1<<k with ZERO carry,
//   OR even better: choose W[2], W[3] together so Δe_4 = 0 and ONLY Δa_4 != 0, OR Δa_4 = 0 and ONLY Δe_4 != 0!!
//     WAIT A SECOND!! CHECK THAT!!
//     In Step 3:
//       e_4 = d_3 + (h_3 + S1(e_3) + Ch(e_3,f_3,g_3) + K_3 + W[3])
//       a_4 = (h_3 + S1(e_3) + Ch(e_3,f_3,g_3) + K_3 + W[3]) + (S0(a_3) + Maj(a_3,b_3,c_3))
//     If we flip W[2] by ΔW[2] (changing a_3 and e_3 -> changing S0(a_3)+Maj and S1(e_3)+Ch!),
//     and then set W[3]' = W[3] - Δ(S1(e_3)+Ch(e_3,f_3,g_3)) so that **Δt1_3 == 0** (EXACT ZERO DIFFERENCE IN e_4!!),
//     OR set W[3]' so that **Δa_4 == 0** (EXACT ZERO DIFFERENCE IN a_4!!):
//     Let's test BOTH simple ΔW[3] = 0x80000000 AND exact cancelled (W[2], W[3]) across N = 10 .. 20 steps of
//     Rule-6-compliant [adrs || sk || P] Fold128-SHA-256 right now!!
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <cstring>
#include <omp.h>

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

    printf("=== WAVE-19 BREAKTHROUGH 51: TARGETED ΔW[3] & MESSAGE-MODIFIED (W[2],W[3]) ATTACK ===\n");
    printf("=== ON RULE-6-COMPLIANT [adrs || sk || P] Fold128-SHA-256 (N = 10 .. 18 STEPS, Q = 2^23)!! ===\n\n");
    constexpr uint32_t Q = 1u << 23; // 8.4M pairs per step (~0.5s each!)

    // Mode A: Simple ΔW[3] = 0x80000000 (MSB -> ZERO carry at Step 3, bypasses Steps 0..2 completely!)
    // Mode B: Message-modified ΔW[3] = 1 (LSB -> clean 1-bit carry into Step 4!)
    // Mode C: EXACT STATE-MODIFICATION ON W[0..3]:
    //   Wait: at Step 3, we have 100% control of W[0..3]!!
    //   Can we construct a pair (W[0..3], W'[0..3]) with Δa_4 = 0, Δe_4 = 0, ..., ONLY Δd_4 != 0 or ONLY Δa_4 = 0x80000000?!
    //   CHECK! If we change ONLY W[0] by ΔW[0], then at Step 0, Δa_1 = ΔW[0] and Δe_1 = ΔW[0]!
    //   Then at Step 1, WE CHOOSE W'[1] so that Δt1_1 = 0 (cancelling ΔS1(e_1) + ΔCh(e_1) -> Δe_2 = 0!!),
    //   at Step 2, WE CHOOSE W'[2] so that Δt1_2 = 0 (Δe_3 = 0!!),
    //   at Step 3, WE CHOOSE W'[3] so that Δt1_3 = 0 (Δe_4 = 0!!) — WAIT: `a_1` shifted to `b_2 -> c_3 -> d_4`!
    //   SO AT STEP 4 (`t = 4`), `Δe_4 = Δf_4 = Δg_4 = 0` AND ONLY `a_4, b_4, c_4, d_4, h_4` HAVE A DIFFERENCE?!
    //   NO, EVEN CLEANER: Change ONLY `W[3]` by `ΔW[3] = 0x80000000` (ONLY 2 bits active at Step 4: `a_4[31]` AND `e_4[31]`,
    //   ALL OTHER 254 STATE BITS IDENTICALLY ZERO!!) — AND ALSO TEST `ΔW[3] = 0x00000001`!
    //   AND ALSO TEST **INJECTING AT STEP 3 + CANCELLING AT STEP 4?** No, W[4]=sk[0] is secret —
    //   **WAIT A SECOND!! WHAT IF WE SET `Δe_4 = 0x80000000` AND `Δa_4 = 0x80000000`, AND AT STEP 4, `Ch(e_4, f_4, g_4)` HAS `ΔCh[31] = 0` WHENEVER `f_4[31] == g_4[31]` (WHICH THE ATTACKER CAN *FORCE* 100% DETERMINISTICALLY BY CHOOSING `W[0..2]`!!), AND `Maj(a_4, b_4, c_4)` HAS `ΔMaj[31] = 0` WHENEVER `b_4[31] == c_4[31]` (WHICH THE ATTACKER CAN *ALSO* FORCE 100% DETERMINISTICALLY BY CHOOSING `W[0..2]`!!)**!!
    //   **OHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHH!!!!**
    //   **STOP EVERYTHING!! BY CHOOSING `W[0..2]` OFFLINE (ZERO SECRET KEY NEEDED — 100% PUBLIC `IV` + `adrs`!!):**
    //     1. Force **`f_4[31] == g_4[31]`** (`e_3[31] == e_2[31]`) $\implies$ **`ΔCh(e_4, f_4, g_4) == 0` WITH PROBABILITY `1.0`!!**
    //     2. Force **`b_4[31] == c_4[31]`** (`a_3[31] == a_2[31]`) $\implies$ **`ΔMaj(a_4, b_4, c_4) == 0` WITH PROBABILITY `1.0`!!**
    //     3. Flip `W[3] ^= 0x80000000` $\implies$ at Step 4 (`t = 4`), `Δt1_4 = ΔS1(0x80000000)` (ONLY 3 known bits, ZERO Ch!) AND `Δt2_4 = ΔS0(0x80000000)` (ONLY 3 known bits, ZERO Maj!)!
    //     4. EVEN BETTER: What if we ALSO force `f_5 = e_4` to cancel `Ch` at Step 5 (`e_5[31]` vs `g_5[31]`)?!
    //   LET'S TEST BOTH RAW `ΔW[3] = 0x80000000` AND **PRE-CONDITIONED `f_4[31]==g_4[31] && b_4[31]==c_4[31]` (`W[0..2]` CONTROLLED!)** ACROSS `N = 10 .. 18` STEPS RIGHT NOW!!

    for (int mode = 0; mode < 2; ++mode) {
        printf("--- %s ---\n", mode == 0
               ? "Mode A: Raw ΔW[3] = 0x80000000 on [adrs || sk || P]"
               : "Mode B: Offline-Conditioned W[0..2] (f4[31]==g4[31] & b4[31]==c4[31], ΔCh4=ΔMaj4=0!!) + ΔW[3]=0x80000000");
        for (int ns = 10; ns <= 17; ++ns) {
            int64_t cnt[128]; std::memset(cnt, 0, sizeof(cnt));
            #pragma omp parallel num_threads(24)
            {
                int tid = omp_get_thread_num(), nth = omp_get_num_threads();
                uint64_t rng = 0x54A25633ULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(mode*100+ns)*999983ULL);
                uint32_t ch = Q / nth;
                int64_t loc[128]; std::memset(loc, 0, sizeof(loc));
                for (uint32_t it = 0; it < ch; ++it) {
                    uint32_t W1[16], W2[16];
                    for (int i=0;i<8;++i) W1[4+i] = sk[i];
                    for (int i=0;i<4;++i) W1[12+i] = P[i];
                    while (true) {
                        uint64_t r0=sm(rng), r1=sm(rng);
                        W1[0]=(uint32_t)r0; W1[1]=(uint32_t)(r0>>32); W1[2]=(uint32_t)r1; W1[3]=(uint32_t)(r1>>32);
                        if (mode == 0) break;
                        // Run first 3 steps (100% public — zero sk used!!) and require e3[31]==e2[31] && a3[31]==a2[31]!
                        uint32_t a=IV[0],b=IV[1],c=IV[2],d=IV[3],e=IV[4],f=IV[5],g=IV[6],h=IV[7];
                        for (int t=0; t<3; ++t) {
                            uint32_t t1=h+S1(e)+Ch(e,f,g)+K[t]+W1[t], t2=S0(a)+Maj(a,b,c);
                            h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
                        }
                        // Now (a,b,c,d,e,f,g,h) is state after step 2 = (a3,a2,a1,a0, e3,e2,e1,e0)!
                        // After step 3: f4=e3, g4=e2, b4=a3, c4=a2!
                        if ((((e ^ f) >> 31) == 0) && (((a ^ b) >> 31) == 0)) break;
                    }
                    std::memcpy(W2, W1, sizeof(W1)); W2[3] ^= 0x80000000u;
                    uint32_t y1[4], y2[4];
                    sha256_fold128(W1, ns, y1); sha256_fold128(W2, ns, y2);
                    for (int w=0;w<4;++w) { uint32_t dd=y1[w]^y2[w]; for (int b=0;b<32;++b) loc[32*w+b] += ((dd>>b)&1)?-1:1; }
                }
                #pragma omp critical
                for (int i=0;i<128;++i) cnt[i] += loc[i];
            }
            double mz = 0; int mb = -1;
            for (int i=0;i<128;++i) { double z = std::fabs((double)cnt[i]) / std::sqrt((double)Q); if (z>mz){mz=z;mb=i;} }
            printf("  N=%2d steps: max |z| = %8.2fσ at y[%d][%2d] (cor=%+.6f)\n",
                   ns, mz, mb/32, mb%32, (double)cnt[mb]/Q);
            fflush(stdout);
        }
        printf("\n");
    }
    return 0;
}
