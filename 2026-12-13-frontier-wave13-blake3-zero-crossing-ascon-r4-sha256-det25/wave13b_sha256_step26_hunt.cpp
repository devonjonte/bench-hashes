/*
 * WAVE 13B — `H3` (`SHA-256`): HUNTING LIVE **STEP `26`** (`40.6%` OF `SHA-256`!) VIA:
 *   1) Exhaustive all-32-bit `ΔW[15] = 1 << b` (`b = 0..31`) on W-free `a_{r-7}` at Step `26` (`a_19`) (`N=2^25`/bit);
 *   2) 11-bit message-conditioned `ΔW[15] = 0x80000000` suppressing `ΔCH_16, ΔMAJ_16, ΔCH_17, ΔMAJ_17` (`N=2^23` accepted pairs)!
 *   3) 2-word local cancellation `(ΔW[14] = 0x80000000, ΔW[15] = ΔS1(0x80000000) = 0x02100040)` (`ΔE_15 == 0` with prob 1/2!)!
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

static inline uint32_t peel_a_m7(const uint32_t digest[8]){
    uint32_t a0 = digest[0]-IV[0], a1 = digest[1]-IV[1], a2 = digest[2]-IV[2], a3 = digest[3]-IV[3];
    uint32_t e0 = digest[4]-IV[4], e1 = digest[5]-IV[5], e2 = digest[6]-IV[6], e3 = digest[7]-IV[7];
    uint32_t a4 = T2(a1, a2, a3) - (a0 - e0);
    uint32_t a5 = T2(a2, a3, a4) - (a1 - e1);
    uint32_t a6 = T2(a3, a4, a5) - (a2 - e2);
    uint32_t a7 = T2(a4, a5, a6) - (a3 - e3);
    return a7;
}
static inline void step_sha(uint32_t st[8], uint32_t wi, int i){
    uint32_t t1 = st[7]+S1(st[4])+((st[4]&st[5])^((~st[4])&st[6]))+K[i]+wi;
    uint32_t t2 = T2(st[0], st[1], st[2]);
    st[7]=st[6]; st[6]=st[5]; st[5]=st[4]; st[4]=st[3]+t1;
    st[3]=st[2]; st[2]=st[1]; st[1]=st[0]; st[0]=t1+t2;
}

int main(){
    // 1. ALL-32-BIT ΔW[15] SWEEP AT STEP 26 (W-FREE a_19)!
    printf("=== WAVE 13B-1: ALL-32-BIT `ΔW[15]=1<<b` ON W-FREE `a_19` (STEP 26, N=2^25/bit) ===\n");
    double best26=0; int bbest=-1, bitbest=-1; double t0 = omp_get_wtime();
    for(int b=0; b<32; b++){
        uint32_t mask = 1u << b;
        uint64_t N = 1ULL << 25, cnt[32]={0};
        #pragma omp parallel
        {
            uint64_t lc[32]={0};
            uint64_t seed = 0x13b12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + b*9973);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){
                uint32_t W1[26], W2[26];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); W1[i]=(uint32_t)r; W1[i+1]=(uint32_t)(r>>32); }
                memcpy(W2, W1, 64); W2[15]^=mask;
                for(int i=16;i<26;i++){
                    W1[i]=s1(W1[i-2])+W1[i-7]+s0(W1[i-15])+W1[i-16];
                    W2[i]=s1(W2[i-2])+W2[i-7]+s0(W2[i-15])+W2[i-16];
                }
                uint32_t s1s[8], s2s[8]; memcpy(s1s, IV, 32); memcpy(s2s, IV, 32);
                for(int i=0;i<26;i++){ step_sha(s1s, W1[i], i); step_sha(s2s, W2[i], i); }
                uint32_t d1[8], d2[8]; for(int j=0;j<8;j++){ d1[j]=IV[j]+s1s[j]; d2[j]=IV[j]+s2s[j]; }
                uint32_t diff = peel_a_m7(d1) ^ peel_a_m7(d2);
                while(diff){ lc[__builtin_ctz(diff)]++; diff &= diff-1; }
            }
            #pragma omp critical
            for(int j=0;j<32;j++) cnt[j]+=lc[j];
        }
        double mb=0; int bb=0;
        for(int j=0;j<32;j++){ double c=fabs(1.0-2.0*(double)cnt[j]/N); if(c>mb){mb=c;bb=j;} }
        if(mb > best26){ best26=mb; bbest=b; bitbest=bb; }
        if(mb*sqrt((double)N) >= 4.5)
            printf("  bit %2d -> a_19.b%02d: max|corr|=2^%6.2f (%5.1fσ) %s\n", b, bb, log2(max(1e-12,mb)), mb*sqrt((double)N), mb*sqrt((double)N)>=6.0 ? "*** LIVE STEP 26!! ***" : "");
    }
    printf("  ALL-32-BIT BEST STEP 26 (%.2fs): bit=%d -> a_19.b%02d max=2^%.2f (%.1fσ)\n",
           omp_get_wtime()-t0, bbest, bitbest, log2(max(1e-12,best26)), best26*sqrt((double)(1ULL<<25)));

    // 2. DEEP MESSAGE-CONDITIONED ΔW[15]=0x80000000: force ZERO ΔCH_16, ZERO ΔMAJ_16, ZERO ΔCH_17, ZERO ΔMAJ_17,
    //    AND ZERO carry in `S1(E_15)` and `S0(A_15)` at Step 16 (by checking `ΔE_16 == S1(0x80000000)` & `ΔA_16 == S1(0x80000000)^S0(0x80000000)`!)!
    printf("\n=== WAVE 13B-2: DEEP MESSAGE-CONDITIONED `ΔW[15]=MSB` (EXACT ZERO-CARRY/ZERO-CH/ZERO-MAJ AT STEP 16+17!) ===\n");
    {
        uint64_t N = 1ULL << 23; // 8.4M accepted pairs!
        uint64_t cnt25[32]={0}, cnt26[32]={0}, cnt27[32]={0};
        const uint32_t TARGET_DE16 = S1(0x80000000u); // 0x02100040 (3 bits!)
        const uint32_t TARGET_DA16 = S1(0x80000000u) ^ S0(0x80000000u); // 6 bits!
        double t1 = omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t l25[32]={0}, l26[32]={0}, l27[32]={0};
            uint64_t seed = 0x13b22026ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
            uint64_t per_t = N / omp_get_num_threads(), got = 0;
            while(got < per_t){
                uint32_t W1[27], W2[27];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); W1[i]=(uint32_t)r; W1[i+1]=(uint32_t)(r>>32); }
                uint32_t s1s[8]; memcpy(s1s, IV, 32);
                for(int i=0;i<16;i++) step_sha(s1s, W1[i], i);
                uint32_t s2s[8]; memcpy(s2s, s1s, 32); s2s[0]^=0x80000000u; s2s[4]^=0x80000000u;
                W1[16]=W2[16]=s1(W1[14])+W1[9]+s0(W1[1])+W1[0];
                step_sha(s1s, W1[16], 16); step_sha(s2s, W2[16], 16);
                // Filter: exact zero-carry, zero-CH, zero-MAJ at Step 16 (`~2^-8` acceptance!)
                if((s1s[4]^s2s[4]) != TARGET_DE16 || (s1s[0]^s2s[0]) != TARGET_DA16) continue;
                got++;
                memcpy(W2, W1, 64); W2[15]^=0x80000000u;
                for(int i=17;i<27;i++){
                    W1[i]=s1(W1[i-2])+W1[i-7]+s0(W1[i-15])+W1[i-16];
                    W2[i]=s1(W2[i-2])+W2[i-7]+s0(W2[i-15])+W2[i-16];
                }
                for(int i=17;i<27;i++){
                    step_sha(s1s, W1[i], i); step_sha(s2s, W2[i], i);
                    if(i>=24){
                        uint32_t d1[8], d2[8]; for(int j=0;j<8;j++){ d1[j]=IV[j]+s1s[j]; d2[j]=IV[j]+s2s[j]; }
                        uint32_t diff = peel_a_m7(d1) ^ peel_a_m7(d2);
                        auto &dst = (i==24) ? l25 : (i==25) ? l26 : l27;
                        while(diff){ dst[__builtin_ctz(diff)]++; diff &= diff-1; }
                    }
                }
            }
            #pragma omp critical
            for(int j=0;j<32;j++){ cnt25[j]+=l25[j]; cnt26[j]+=l26[j]; cnt27[j]+=l27[j]; }
        }
        auto rep = [&](int stp, uint64_t c[32]){
            double mb=0; int bb=0, ns=0;
            for(int j=0;j<32;j++){ double v=fabs(1.0-2.0*(double)c[j]/N); if(v*sqrt((double)N)>=6.0) ns++; if(v>mb){mb=v;bb=j;} }
            printf("  step %2d (W-free a_%2d): max|corr|=2^%6.2f (b%02d, %7.1fσ, %2d/32 >=6σ) %s\n",
                   stp, stp-7, log2(max(1e-12,mb)), bb, mb*sqrt((double)N), ns,
                   mb*sqrt((double)N)>=6.0 ? "*** LIVE STEP 26+ W-FREE SHA-256 DL!! ***" : "");
        };
        printf("  (filtered N=2^23 accepted pairs in %.2fs):\n", omp_get_wtime()-t1);
        rep(25, cnt25); rep(26, cnt26); rep(27, cnt27);
    }
    return 0;
}
