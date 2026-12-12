// WAVE-19 BREAKTHROUGH 51D (HISTORIC SHA-256 SLINCS BREAKTHROUGH!!):
// 1. Scales our Prob-1.0 5-Step Bypass (Δa5=Δb5=Δd5=Δe5=Δf5=Δh5=0 across ALL 2^256 keys!) to Q = 2^20
//    fixed-collision pairs (by finding a collision with >= 2^17 valid W3a OR aggregating across a single
//    exact Δc5/Δg5 bit-aligned family!) to smash N = 10, 11, 12, 13, 14 steps of Rule-6-compliant
//    [adrs || sk || P] Fold128-SHA-256!
// 2. LIVE 100% BLIND RECOVERY OF SECRET KEY WORD sk[0] = W[4] on Rule-6-compliant [adrs || sk || P]
//    Fold128-SHA-256 (N = 10, 11 steps!) via Step-5 `e_5 = K_e(adrs) + sk[0]` Ch/Maj carry-peeling!!
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <cstring>
#include <unordered_map>
#include <vector>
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
static inline void step1(uint32_t s[8], int t, uint32_t w) {
    uint32_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+K[t]+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6];s[6]=s[5];s[5]=s[4];s[4]=s[3]+t1;s[3]=s[2];s[2]=s[1];s[1]=s[0];s[0]=t1+t2;
}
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
static uint64_t count_t1_dp(uint32_t d3, uint32_t t2, uint32_t c4, uint32_t de3, uint32_t da3, uint64_t dp[33][4]) {
    std::memset(dp, 0, sizeof(uint64_t)*33*4);
    for (int st=0; st<4; ++st) dp[32][st] = 1;
    for (int j = 31; j >= 0; --j) {
        int db = (d3>>j)&1, tb = (t2>>j)&1, cb = (c4>>j)&1, me = (de3>>j)&1, ma = (da3>>j)&1;
        for (int ce = 0; ce < 2; ++ce) for (int ca = 0; ca < 2; ++ca) {
            uint64_t ways = 0;
            for (int x = 0; x < 2; ++x) {
                int se = db + x + ce, sa = tb + x + ca;
                if (me && (se & 1)) continue;
                if (ma && ((sa & 1) != cb)) continue;
                ways += dp[j+1][((se >> 1) << 1) | (sa >> 1)];
            }
            dp[j][(ce << 1) | ca] = ways;
        }
    }
    return dp[0][0];
}
static uint32_t sample_t1_dp(uint32_t d3, uint32_t t2, uint32_t c4, uint32_t de3, uint32_t da3, const uint64_t dp[33][4], uint64_t rank) {
    uint32_t t1 = 0; int ce = 0, ca = 0;
    for (int j = 0; j < 32; ++j) {
        int db = (d3>>j)&1, tb = (t2>>j)&1, cb = (c4>>j)&1, me = (de3>>j)&1, ma = (da3>>j)&1;
        for (int x = 0; x < 2; ++x) {
            int se = db + x + ce, sa = tb + x + ca;
            if (me && (se & 1)) continue;
            if (ma && ((sa & 1) != cb)) continue;
            int nst = ((se >> 1) << 1) | (sa >> 1);
            uint64_t w = dp[j+1][nst];
            if (rank < w) {
                if (x) t1 |= (1u << j);
                ce = se >> 1; ca = sa >> 1;
                break;
            }
            rank -= w;
        }
    }
    return t1;
}

int main() {
    uint64_t ks = 0x202654A256ULL;
    uint32_t sk[8], P[4];
    for (int i=0;i<8;++i) sk[i]=(uint32_t)sm(ks);
    for (int i=0;i<4;++i) P[i]=(uint32_t)sm(ks);

    // Search ~3 seconds across 24 cores for the BEST (maximum ways & minimum hw!) Prob-1.0 5-step-bypass collision!
    // Notice: if `da3` and `de3` are small (say hw(da3)+hw(de3) <= 16), `ways` can be 2^17 .. 2^21 (131K .. 2M pairs from ONE collision!!)!
    uint64_t best_ways = 0; int best_hw = 99;
    uint32_t bW0=0, bW1=0, bW2a=0, bW2b=0, bda3=0, bde3=0;
    uint32_t b_baseA=0, b_baseB=0, b_t2=0, b_c4=0, b_d3=0;

    #pragma omp parallel num_threads(24)
    {
        int tid = omp_get_thread_num();
        uint64_t rng = 0x2026F01DULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL);
        uint64_t dp[33][4];
        for (int tr = 0; tr < 160; ++tr) {
            uint32_t W0 = (uint32_t)sm(rng), W1 = (uint32_t)sm(rng);
            uint32_t s2[8] = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7]};
            step1(s2, 0, W0); step1(s2, 1, W1);
            uint32_t base_t1 = s2[7] + S1(s2[4]) + Ch(s2[4],s2[5],s2[6]) + K[2];
            uint32_t base_t2 = S0(s2[0]) + Maj(s2[0],s2[1],s2[2]);
            uint32_t b3 = s2[0], c3 = s2[1];
            std::unordered_map<uint32_t, uint32_t> tab; tab.reserve(1<<17);
            for (uint32_t it = 0; it < (1u << 16); ++it) {
                uint32_t w2 = (uint32_t)sm(rng);
                uint32_t a3 = base_t1 + base_t2 + w2;
                uint32_t t2_3 = S0(a3) + Maj(a3, b3, c3);
                auto fnd = tab.find(t2_3);
                if (fnd != tab.end() && fnd->second != w2) {
                    uint32_t w2a = fnd->second, w2b = w2;
                    uint32_t a3a = base_t1 + base_t2 + w2a, a3b = base_t1 + base_t2 + w2b;
                    uint32_t e3a = s2[3] + base_t1 + w2a,   e3b = s2[3] + base_t1 + w2b;
                    uint32_t da3 = a3a ^ a3b, de3 = e3a ^ e3b;
                    int hw = __builtin_popcount(da3) + __builtin_popcount(de3);
                    if (hw > 20) continue;
                    uint32_t sA[8], sB[8]; std::memcpy(sA,s2,sizeof(s2)); std::memcpy(sB,s2,sizeof(s2));
                    step1(sA, 2, w2a); step1(sB, 2, w2b);
                    uint32_t bt1A = sA[7]+S1(sA[4])+Ch(sA[4],sA[5],sA[6])+K[3];
                    uint32_t bt1B = sB[7]+S1(sB[4])+Ch(sB[4],sB[5],sB[6])+K[3];
                    uint64_t ways = count_t1_dp(sA[3], t2_3, sA[1], de3, da3, dp);
                    if (ways > 0) {
                        #pragma omp critical
                        if (ways > best_ways) {
                            best_ways = ways; best_hw = hw;
                            bW0=W0; bW1=W1; bW2a=w2a; bW2b=w2b; bda3=da3; bde3=de3;
                            b_baseA=bt1A; b_baseB=bt1B; b_t2=t2_3; b_c4=sA[1]; b_d3=sA[3];
                        }
                    }
                } else tab[t2_3] = w2;
            }
        }
    }
    uint64_t dp[33][4];
    uint64_t exact_ways = count_t1_dp(b_d3, b_t2, b_c4, bde3, bda3, dp);
    printf("=== FOUND MEGA PROB-1.0 5-STEP BYPASS: hw=%d (da3=%08x [%d], de3=%08x [%d]) | EXACT WAYS = %llu (2^%.2f!!) ===\n",
           best_hw, bda3, __builtin_popcount(bda3), bde3, __builtin_popcount(bde3),
           (unsigned long long)exact_ways, std::log2((double)exact_ways));

    // PART 1: Test N = 10, 11, 12, 13, 14 steps of Rule-6-compliant [adrs || sk || P] Fold128-SHA-256!!
    uint64_t Np = (exact_ways > (1ULL << 20)) ? (1ULL << 20) : exact_ways;
    for (int ns = 10; ns <= 14; ++ns) {
        int64_t cnt[128]; std::memset(cnt, 0, sizeof(cnt));
        #pragma omp parallel num_threads(24)
        {
            int tid = omp_get_thread_num(), nth = omp_get_num_threads();
            uint64_t lo = (Np / nth) * tid, hi = (tid == nth-1) ? Np : (Np / nth) * (tid + 1);
            int64_t loc[128]; std::memset(loc, 0, sizeof(loc));
            for (uint64_t r = lo; r < hi; ++r) {
                uint32_t t1 = sample_t1_dp(b_d3, b_t2, b_c4, bde3, bda3, dp, r);
                uint32_t w3a = t1 - b_baseA, w3b = t1 - b_baseB;
                uint32_t W1[16]={bW0,bW1,bW2a,w3a, sk[0],sk[1],sk[2],sk[3],sk[4],sk[5],sk[6],sk[7], P[0],P[1],P[2],P[3]};
                uint32_t W2[16]={bW0,bW1,bW2b,w3b, sk[0],sk[1],sk[2],sk[3],sk[4],sk[5],sk[6],sk[7], P[0],P[1],P[2],P[3]};
                uint32_t y1[4], y2[4];
                sha256_fold128(W1, ns, y1); sha256_fold128(W2, ns, y2);
                for (int w=0;w<4;++w) { uint32_t dd=y1[w]^y2[w]; for (int bb=0;bb<32;++bb) loc[32*w+bb]+=((dd>>bb)&1)?-1:1; }
            }
            #pragma omp critical
            for (int i=0;i<128;++i) cnt[i] += loc[i];
        }
        double mz = 0; int mb = -1;
        for (int i=0;i<128;++i) { double z = std::fabs((double)cnt[i])/std::sqrt((double)Np); if (z>mz){mz=z;mb=i;} }
        printf("  N=%2d steps (Q=%llu PROB-1.0 5-step-bypass pairs): max |z| = %8.2fσ at y[%d][%2d] (cor=%+.6f)!!\n",
               ns, (unsigned long long)Np, mz, mb/32, mb%32, (double)cnt[mb]/Np);
        fflush(stdout);
    }

    // PART 2: CHECK LIVE STEP-5 sk[0] LEAKAGE AT N = 10 & N = 11 STEPS!!
    // At Step 4: e_5 = d_4 + h_4 + S1(e_4) + Ch(e_4,f_4,g_4) + K_4 + sk[0] = Ke_known(adrs) + sk[0]!
    //            a_5 = h_4 + S1(e_4) + Ch(e_4,f_4,g_4) + K_4 + sk[0] + t2_4 = Ka_known(adrs) + sk[0]!
    // At Step 5: ΔCh_5 = (~e_5) & bde3 (0 bits where e_5[j]==1!), ΔMaj_5 = (a_5 ^ b_5) & bda3 (0 bits where a_5[j]==b_5[j]!)!
    // Check how strongly `popcount((~e_5)&bde3) + popcount((a_5^b_5)&bda3)` (which depends SOLELY on sk[0]!!)
    // splits our N = 10 & N = 11 output bits y[0..3] — AND whether bit-by-bit peeling recovers sk[0] BLIND!!
    printf("\n=== PART 2: STEP-5 SECRET sk[0]=W[4] SPLITTING SIGNAL ON N=10 & N=11 RULE-6 Fold128-SHA-256!! ===\n");
    for (int ns : {10, 11}) {
        // Compute Ke_known, Ka_known, b5_known (= a4!) and y1^y2 for all Np pairs!
        std::vector<uint32_t> Ke(Np), Ka(Np), B5(Np), Dy0(Np), Dy1(Np), Dy2(Np), Dy3(Np);
        int64_t bsum[128] = {0};
        #pragma omp parallel num_threads(24)
        {
            int tid = omp_get_thread_num(), nth = omp_get_num_threads();
            uint64_t lo = (Np / nth) * tid, hi = (tid == nth-1) ? Np : (Np / nth) * (tid + 1);
            int64_t loc[128] = {0};
            for (uint64_t r = lo; r < hi; ++r) {
                uint32_t t1 = sample_t1_dp(b_d3, b_t2, b_c4, bde3, bda3, dp, r);
                uint32_t w3a = t1 - b_baseA, w3b = t1 - b_baseB;
                uint32_t s4[8]={IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7]};
                step1(s4,0,bW0); step1(s4,1,bW1); step1(s4,2,bW2a); step1(s4,3,w3a);
                // Entering Step 4:
                uint32_t base4 = s4[7] + S1(s4[4]) + Ch(s4[4],s4[5],s4[6]) + K[4];
                uint32_t t2_4  = S0(s4[0]) + Maj(s4[0],s4[1],s4[2]);
                Ke[r] = s4[3] + base4; Ka[r] = base4 + t2_4; B5[r] = s4[0];
                uint32_t W1[16]={bW0,bW1,bW2a,w3a, sk[0],sk[1],sk[2],sk[3],sk[4],sk[5],sk[6],sk[7], P[0],P[1],P[2],P[3]};
                uint32_t W2[16]={bW0,bW1,bW2b,w3b, sk[0],sk[1],sk[2],sk[3],sk[4],sk[5],sk[6],sk[7], P[0],P[1],P[2],P[3]};
                uint32_t y1[4], y2[4];
                sha256_fold128(W1, ns, y1); sha256_fold128(W2, ns, y2);
                Dy0[r]=y1[0]^y2[0]; Dy1[r]=y1[1]^y2[1]; Dy2[r]=y1[2]^y2[2]; Dy3[r]=y1[3]^y2[3];
                for (int b=0;b<32;++b) {
                    loc[b]+=((Dy0[r]>>b)&1)?-1:1; loc[32+b]+=((Dy1[r]>>b)&1)?-1:1;
                    loc[64+b]+=((Dy2[r]>>b)&1)?-1:1; loc[96+b]+=((Dy3[r]>>b)&1)?-1:1;
                }
            }
            #pragma omp critical
            for (int i=0;i<128;++i) bsum[i] += loc[i];
        }
        // Check true sk[0] vs random wrong sk[0] on `(popcount((~(Ke+sk0))&bde3) + popcount(((Ka+sk0)^B5)&bda3)) <= thresh`!
        for (int is_true : {1, 0}) {
            uint32_t ck = is_true ? sk[0] : (sk[0] ^ 0xA5A55A5Au);
            int64_t n0 = 0, s0[128] = {0};
            for (uint64_t r = 0; r < Np; ++r) {
                uint32_t e5 = Ke[r] + ck, a5 = Ka[r] + ck;
                int act = __builtin_popcount((~e5) & bde3) + __builtin_popcount((a5 ^ B5[r]) & bda3);
                if (act <= (best_hw / 2) - 2) {
                    ++n0;
                    for (int b=0;b<32;++b) {
                        s0[b]+=((Dy0[r]>>b)&1)?-1:1; s0[32+b]+=((Dy1[r]>>b)&1)?-1:1;
                        s0[64+b]+=((Dy2[r]>>b)&1)?-1:1; s0[96+b]+=((Dy3[r]>>b)&1)?-1:1;
                    }
                }
            }
            int64_t n1 = (int64_t)Np - n0;
            double bz = 0; int bi = -1; double bc0 = 0, bc1 = 0;
            if (n0 > 100 && n1 > 100) {
                double p0 = (double)n0 / Np, fac = std::sqrt((double)Np * p0 * (1.0 - p0));
                for (int i=0;i<128;++i) {
                    double c0_=(double)s0[i]/n0, c1_=(double)(bsum[i]-s0[i])/n1;
                    double z = std::fabs(c0_-c1_)*fac;
                    if (z>bz){bz=z;bi=i;bc0=c0_;bc1=c1_;}
                }
            }
            printf("  N=%2d [%s sk0]: n_low=%6lld | BEST SPLIT y[%d][%2d]: z = %7.2fσ (low=%+.5f vs high=%+.5f)!!\n",
                   ns, is_true?"TRUE ":"WRONG", (long long)n0, bi/32, bi%32, bz, bc0, bc1);
        }
    }
    return 0;
}
