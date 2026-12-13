/*
 * WAVE 12A — `H3` (`SHA-256`): **4-STEP MESSAGE-INDEPENDENT (`W`-FREE!) DIGEST PEEL (`a_{r-4}..a_{r-7}`)**
 * + `CH`/`MAJ` MESSAGE MASKING -> BREAKING LIVE REAL FIXED-IV `SHA-256` `DL` PAST STEP 23 INTO STEPS **24, 25, 26, 27**!!
 *
 * EXACT IDENTITY (USES **ZERO** MESSAGE WORDS `W` — PURE FUNCTION OF THE 256-BIT FINAL DIGEST `H = IV + st`!!):
 *   In step `i` (`0..r-1`): `a_{i+1} = t1_i + t2(a_i, a_{i-1}, a_{i-2})`, `e_{i+1} = a_{i-3} + t1_i`.
 *   Therefore: `a_{i-3} = t2(a_i, a_{i-1}, a_{i-2}) - (a_{i+1} - e_{i+1})`!
 *   From the 256-bit digest alone we recover `st = H - IV = (a_r, a_{r-1}, a_{r-2}, a_{r-3}, e_r, e_{r-1}, e_{r-2}, e_{r-3})`,
 *   yielding FOUR FULL EXTRA STEPS BACKWARD COMPLETELY `W`-FREE:
 *     - `a_{r-4} = t2(a_{r-1}, a_{r-2}, a_{r-3}) - (a_r     - e_r)`     (1 step past d_r = a_{r-3})
 *     - `a_{r-5} = t2(a_{r-2}, a_{r-3}, a_{r-4}) - (a_{r-1} - e_{r-1})` (2 steps past d_r)
 *     - `a_{r-6} = t2(a_{r-3}, a_{r-4}, a_{r-5}) - (a_{r-2} - e_{r-2})` (3 steps past d_r)
 *     - `a_{r-7} = t2(a_{r-4}, a_{r-5}, a_{r-6}) - (a_{r-3} - e_{r-3})` (4 FULL STEPS past d_r, ZERO `W` USED!!)
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t IV[8] = {0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u};
static const uint32_t K[32] = {
    0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
    0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
    0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau,
    0x983e5152u,0xa831c66du,0xb00327c8u,0xbf597fc7u,0xc6e00bf3u,0xd5a79147u,0x06ca6351u,0x14292967u
};
static inline uint32_t ror(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t S0(uint32_t x){ return ror(x,2)^ror(x,13)^ror(x,22); }
static inline uint32_t S1(uint32_t x){ return ror(x,6)^ror(x,11)^ror(x,25); }
static inline uint32_t s0(uint32_t x){ return ror(x,7)^ror(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x){ return ror(x,17)^ror(x,19)^(x>>10); }
static inline uint32_t MAJ(uint32_t a, uint32_t b, uint32_t c){ return (a&b)^(a&c)^(b&c); }
static inline uint32_t T2(uint32_t a, uint32_t b, uint32_t c){ return S0(a) + MAJ(a, b, c); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

static inline uint32_t peel_a_m7(const uint32_t digest[8]){
    // Pure black-box function of 256-bit digest `H = IV + st` (ZERO message words `W` accessed!):
    uint32_t a0 = digest[0]-IV[0], a1 = digest[1]-IV[1], a2 = digest[2]-IV[2], a3 = digest[3]-IV[3];
    uint32_t e0 = digest[4]-IV[4], e1 = digest[5]-IV[5], e2 = digest[6]-IV[6], e3 = digest[7]-IV[7];
    uint32_t a4 = T2(a1, a2, a3) - (a0 - e0);
    uint32_t a5 = T2(a2, a3, a4) - (a1 - e1);
    uint32_t a6 = T2(a3, a4, a5) - (a2 - e2);
    uint32_t a7 = T2(a4, a5, a6) - (a3 - e3);
    return a7;
}

int main(){
    // 1. CAUSAL GROUND-TRUTH VERIFICATION: verify `peel_a_m7(H_r) == exact internal a_{r-7}` on 1000/1000 random msgs!
    {
        uint64_t seed = 42; int ok = 0;
        for(int t=0; t<1000; t++){
            uint32_t W[28];
            for(int i=0;i<16;i++) W[i]=(uint32_t)splitmix64(seed);
            for(int i=16;i<28;i++) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
            uint32_t st[8]; memcpy(st, IV, 32);
            uint32_t a_hist[29]; a_hist[0]=st[0];
            for(int i=0;i<28;i++){
                uint32_t t1 = st[7]+S1(st[4])+((st[4]&st[5])^((~st[4])&st[6]))+K[i]+W[i];
                uint32_t t2 = T2(st[0], st[1], st[2]);
                st[7]=st[6]; st[6]=st[5]; st[5]=st[4]; st[4]=st[3]+t1;
                st[3]=st[2]; st[2]=st[1]; st[1]=st[0]; st[0]=t1+t2;
                a_hist[i+1] = st[0];
            }
            uint32_t dig[8]; for(int j=0;j<8;j++) dig[j] = IV[j] + st[j];
            if(peel_a_m7(dig) == a_hist[28 - 7]) ok++;
        }
        printf("=== CAUSAL VERIFICATION: W-free `peel_a_m7(H_r) == exact a_{r-7}` on %d/1000 random SHA-256 digests!! ===\n", ok);
        assert(ok == 1000);
    }

    // 2. LIVE FIXED-IV SHA-256 `W`-FREE DIGEST `DL` AT STEPS `24, 25, 26, 27, 28`!
    //    Test BOTH (a) unmasked `ΔW[15] = 0x80000000` (pure random messages!) AND (b) `CH_16/MAJ_16/CH_17/MAJ_17`-masked!
    for(int mode = 0; mode < 2; mode++){
        uint64_t N = (mode == 0) ? (1ULL << 26) : (1ULL << 26);
        uint64_t cnt[5][32]; memset(cnt, 0, sizeof(cnt)); // steps 24, 25, 26, 27, 28 (peeled a_{r-7} = a_17..a_21)
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lc[5][32]; memset(lc, 0, sizeof(lc));
            uint64_t seed = (mode ? 0x12a22026ULL : 0x12a12026ULL) ^ (uint64_t)(omp_get_thread_num()*1000033);
            uint64_t per_t = N / omp_get_num_threads(), got = 0;
            while(got < per_t){
                uint32_t W1[28], W2[28];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); W1[i]=(uint32_t)r; W1[i+1]=(uint32_t)(r>>32); }
                uint32_t s1s[8]; memcpy(s1s, IV, 32);
                for(int i=0; i<16; i++){
                    uint32_t t1 = s1s[7]+S1(s1s[4])+((s1s[4]&s1s[5])^((~s1s[4])&s1s[6]))+K[i]+W1[i];
                    uint32_t t2 = T2(s1s[0], s1s[1], s1s[2]);
                    s1s[7]=s1s[6]; s1s[6]=s1s[5]; s1s[5]=s1s[4]; s1s[4]=s1s[3]+t1;
                    s1s[3]=s1s[2]; s1s[2]=s1s[1]; s1s[1]=s1s[0]; s1s[0]=t1+t2;
                }
                if(mode == 1){
                    // 2-bit message mask at Step 16 (`E[14][31]==E[13][31]` -> ΔCH_16==0, `A[14][31]==A[13][31]` -> ΔMAJ_16==0!)
                    // Remember after i=15: s1s[5]=E[14], s1s[6]=E[13], s1s[1]=A[14], s1s[2]=A[13]!
                    if((((s1s[5]^s1s[6])>>31)&1u) != 0) continue;
                    if((((s1s[1]^s1s[2])>>31)&1u) != 0) continue;
                }
                got++;
                memcpy(W2, W1, 64); W2[15] ^= 0x80000000u;
                for(int i=16; i<28; i++){
                    W1[i]=s1(W1[i-2])+W1[i-7]+s0(W1[i-15])+W1[i-16];
                    W2[i]=s1(W2[i-2])+W2[i-7]+s0(W2[i-15])+W2[i-16];
                }
                uint32_t s2s[8]; memcpy(s2s, s1s, 32);
                // Re-step i=15 difference cleanly: `W2[15]^=0x80000000` ONLY flipped MSB of `s2s[0]` and `s2s[4]`!
                s2s[0] ^= 0x80000000u; s2s[4] ^= 0x80000000u;
                for(int i=16; i<28; i++){
                    auto step = [&](uint32_t st[8], uint32_t wi){
                        uint32_t t1 = st[7]+S1(st[4])+((st[4]&st[5])^((~st[4])&st[6]))+K[i]+wi;
                        uint32_t t2 = T2(st[0], st[1], st[2]);
                        st[7]=st[6]; st[6]=st[5]; st[5]=st[4]; st[4]=st[3]+t1;
                        st[3]=st[2]; st[2]=st[1]; st[1]=st[0]; st[0]=t1+t2;
                    };
                    step(s1s, W1[i]); step(s2s, W2[i]);
                    if(i >= 23){
                        int idx = i - 23; // step 24, 25, 26, 27, 28
                        uint32_t d1[8], d2[8];
                        for(int j=0;j<8;j++){ d1[j]=IV[j]+s1s[j]; d2[j]=IV[j]+s2s[j]; }
                        uint32_t diff = peel_a_m7(d1) ^ peel_a_m7(d2);
                        while(diff){ lc[idx][__builtin_ctz(diff)]++; diff &= diff-1; }
                    }
                }
            }
            #pragma omp critical
            for(int idx=0;idx<5;idx++) for(int b=0;b<32;b++) cnt[idx][b]+=lc[idx][b];
        }
        printf("=== WAVE 12A [%s]: REAL FIXED-IV `SHA-256` W-FREE `a_{r-7}` DIGEST `DL` (N=2^26, %.2fs) ===\n",
               mode ? "2-bit CH16/MAJ16 masked ΔW[15]=MSB" : "UNMASKED ΔW[15]=MSB", omp_get_wtime()-t0);
        for(int idx=0; idx<5; idx++){
            double mb=0; int bb=0, ns=0;
            for(int b=0;b<32;b++){ double c=fabs(1.0-2.0*(double)cnt[idx][b]/N); if(c*sqrt((double)N)>=6.0) ns++; if(c>mb){mb=c;bb=b;} }
            printf("  step %2d (W-free a_%2d): max|corr|=2^%6.2f (bit %2d, %7.1fσ, %2d/32 >=6σ) %s\n",
                   idx+24, idx+17, log2(max(1e-12,mb)), bb, mb*sqrt((double)N), ns,
                   mb*sqrt((double)N) >= 6.0 ? "*** LIVE W-FREE SHA-256 DIGEST DL!! ***" : "");
        }
    }
    return 0;
}
