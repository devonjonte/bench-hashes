/*
 * WAVE 15D — `H3` (`SHA-256`): `2`-WORD LOCAL-CANCELLATION `(ΔW[14] = 0x80000000, ΔW[15] = 0x02100040)` (`ΔE_15 == 0`!)
 * ON REAL FIXED-IV `SHA-256` (`W`-FREE `a_{r-7}` AT STEPS `24, 25, 26, 27`)!!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t IV[8] = {0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u};
static const uint32_t K[28] = {
    0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
    0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
    0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau,
    0x983e5152u,0xa831c66du,0xb00327c8u,0xbf597fc7u
};
static inline uint32_t ror(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t S0(uint32_t x){ return ror(x,2)^ror(x,13)^ror(x,22); }
static inline uint32_t S1(uint32_t x){ return ror(x,6)^ror(x,11)^ror(x,25); }
static inline uint32_t s0(uint32_t x){ return ror(x,7)^ror(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x){ return ror(x,17)^ror(x,19)^(x>>10); }
static inline uint32_t MAJ(uint32_t a, uint32_t b, uint32_t c){ return (a&b)^(a&c)^(b&c); }
static inline uint32_t T2(uint32_t a, uint32_t b, uint32_t c){ return S0(a) + MAJ(a, b, c); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline uint32_t peel_a_m7(const uint32_t d[8]){
    uint32_t a0=d[0]-IV[0], a1=d[1]-IV[1], a2=d[2]-IV[2], a3=d[3]-IV[3];
    uint32_t e0=d[4]-IV[4], e1=d[5]-IV[5], e2=d[6]-IV[6], e3=d[7]-IV[7];
    uint32_t a4=T2(a1,a2,a3)-(a0-e0), a5=T2(a2,a3,a4)-(a1-e1), a6=T2(a3,a4,a5)-(a2-e2);
    return T2(a4,a5,a6)-(a3-e3);
}
static inline void step_sha(uint32_t st[8], uint32_t wi, int i){
    uint32_t t1 = st[7]+S1(st[4])+((st[4]&st[5])^((~st[4])&st[6]))+K[i]+wi;
    uint32_t t2 = T2(st[0], st[1], st[2]);
    st[7]=st[6]; st[6]=st[5]; st[5]=st[4]; st[4]=st[3]+t1;
    st[3]=st[2]; st[2]=st[1]; st[1]=st[0]; st[0]=t1+t2;
}

int main(){
    // Notice: if `ΔW[14] = 0x80000000`, at Step 14 `ΔE_14 = ΔA_14 = 0x80000000`.
    // At Step 15, `Δt1_15` = `ΔS1(E_14) + ΔCH(E_14, E_13, E_12) + ΔW[15]`.
    // For ANY message `W1[0..15]`, we can compute `W2[15]` EXACTLY by modular subtraction so `Δt1_15 == 0` -> `ΔE_15 == 0` WITH PROB 1.000!!
    // (Wait: `W2[15] = W1[15] - (t1_15(s2) - t1_15(s1))`, which ONLY changes `W[15]` by `-ΔS1 - ΔCH` — a pure 2-word chosen-message diff `(ΔW[14], ΔW[15])`!)
    // EVEN BETTER: filter `E_13[31] == E_12[31]` so `ΔCH == 0` and `ΔW[15]` is FIXED `-ΔS1(E_14)` (XOR = `0x02100040` when zero-carry)!
    uint64_t N = 1ULL << 25;
    uint64_t cnt[4][32]; memset(cnt, 0, sizeof(cnt));
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        uint64_t lc[4][32]; memset(lc, 0, sizeof(lc));
        uint64_t seed = 0x15d02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
        uint64_t per_t = N / omp_get_num_threads(), got = 0;
        while(got < per_t){
            uint32_t W1[27], W2[27];
            for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); W1[i]=(uint32_t)r; W1[i+1]=(uint32_t)(r>>32); }
            uint32_t s1s[8]; memcpy(s1s, IV, 32);
            for(int i=0;i<15;i++) step_sha(s1s, W1[i], i);
            uint32_t s2s[8]; memcpy(s2s, s1s, 32); s2s[0]^=0x80000000u; s2s[4]^=0x80000000u;
            // Exact modular cancellation at Step 15: choose `W2[15]` so `t1_15(s2) == t1_15(s1)` -> `ΔE_15 == 0` WITH PROB 1.000!
            uint32_t t1a = s1s[7]+S1(s1s[4])+((s1s[4]&s1s[5])^((~s1s[4])&s1s[6]))+K[15]+W1[15];
            uint32_t t1b_base = s2s[7]+S1(s2s[4])+((s2s[4]&s2s[5])^((~s2s[4])&s2s[6]))+K[15];
            memcpy(W2, W1, 64); W2[14]^=0x80000000u; W2[15] = t1a - t1b_base;
            // Also require `W2[15] ^ W1[15] == 0x02100040u` (constant 2-word XOR diff!)
            if((W2[15] ^ W1[15]) != 0x02100040u) continue;
            got++;
            for(int i=16;i<27;i++){
                W1[i]=s1(W1[i-2])+W1[i-7]+s0(W1[i-15])+W1[i-16];
                W2[i]=s1(W2[i-2])+W2[i-7]+s0(W2[i-15])+W2[i-16];
            }
            for(int i=15;i<27;i++){
                step_sha(s1s, W1[i], i); step_sha(s2s, W2[i], i);
                if(i>=23){
                    int idx = i-23;
                    uint32_t d1[8], d2[8]; for(int j=0;j<8;j++){ d1[j]=IV[j]+s1s[j]; d2[j]=IV[j]+s2s[j]; }
                    uint32_t diff = peel_a_m7(d1) ^ peel_a_m7(d2);
                    while(diff){ lc[idx][__builtin_ctz(diff)]++; diff &= diff-1; }
                }
            }
        }
        #pragma omp critical
        for(int idx=0;idx<4;idx++) for(int b=0;b<32;b++) cnt[idx][b]+=lc[idx][b];
    }
    printf("=== WAVE 15D: `2`-WORD LOCAL-CANCEL `(ΔW[14]=0x80000000, ΔW[15]=0x02100040)` (`ΔE_15==0`!) W-FREE `SHA-256` `DL` (N=2^25, %.2fs) ===\n", omp_get_wtime()-t0);
    for(int idx=0;idx<4;idx++){
        double mb=0; int bb=0, ns=0;
        for(int b=0;b<32;b++){ double v=fabs(1.0-2.0*(double)cnt[idx][b]/N); if(v*sqrt((double)N)>=6.0) ns++; if(v>mb){mb=v;bb=b;} }
        printf("  step %2d (W-free a_%2d): max|corr|=2^%6.2f (b%02d, %7.1fσ, %2d/32 >=6σ) %s\n",
               idx+24, idx+17, log2(max(1e-12,mb)), bb, mb*sqrt((double)N), ns,
               mb*sqrt((double)N)>=6.0 ? "*** LIVE W-FREE SHA-256 DL!! ***" : "");
    }
    return 0;
}
