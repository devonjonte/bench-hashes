/*
 * WAVE 20D — `SHA-256`:
 * EXHAUSTIVE ALL-`2,016` `2`-BIT `W`-FREE LINEAR MASKS ACROSS `(a_19, a_20)` (`peel_a_m7`, `peel_a_m6`)
 * AT **STEP `26`** OF REAL FIXED-IV `SHA-256` (`N = 2^25` pairs, `ΔW[15] = MSB` + `ΔW[15] = 1<<13`)!!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t IV[8] = {0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u};
static const uint32_t K[26] = {
    0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
    0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
    0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau,
    0x983e5152u,0xa831c66du
};
static inline uint32_t ror(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t S0(uint32_t x){ return ror(x,2)^ror(x,13)^ror(x,22); }
static inline uint32_t S1(uint32_t x){ return ror(x,6)^ror(x,11)^ror(x,25); }
static inline uint32_t s0(uint32_t x){ return ror(x,7)^ror(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x){ return ror(x,17)^ror(x,19)^(x>>10); }
static inline uint32_t MAJ(uint32_t a, uint32_t b, uint32_t c){ return (a&b)^(a&c)^(b&c); }
static inline uint32_t T2(uint32_t a, uint32_t b, uint32_t c){ return S0(a) + MAJ(a, b, c); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

static inline uint64_t peel_a19_a20(const uint32_t d[8]){
    uint32_t a0=d[0]-IV[0], a1=d[1]-IV[1], a2=d[2]-IV[2], a3=d[3]-IV[3];
    uint32_t e0=d[4]-IV[4], e1=d[5]-IV[5], e2=d[6]-IV[6], e3=d[7]-IV[7];
    uint32_t a4=T2(a1,a2,a3)-(a0-e0), a5=T2(a2,a3,a4)-(a1-e1), a6=T2(a3,a4,a5)-(a2-e2);
    uint32_t a7=T2(a4,a5,a6)-(a3-e3);
    return (uint64_t)a7 | ((uint64_t)a6 << 32); // low 32 = a_19 (peel_a_m7), high 32 = a_20 (peel_a_m6)!
}
static inline void step_sha(uint32_t st[8], uint32_t wi, int i){
    uint32_t t1=st[7]+S1(st[4])+((st[4]&st[5])^((~st[4])&st[6]))+K[i]+wi;
    uint32_t t2=T2(st[0],st[1],st[2]);
    st[7]=st[6]; st[6]=st[5]; st[5]=st[4]; st[4]=st[3]+t1;
    st[3]=st[2]; st[2]=st[1]; st[1]=st[0]; st[0]=t1+t2;
}

int main(){
    uint64_t N = 1ULL << 25;
    printf("=== WAVE 20D: ALL 2,016 `2`-BIT `W`-FREE `(a_19, a_20)` MASKS AT STEP `26` OF REAL `SHA-256` (N=2^25) ===\n");
    for(int b : {31, 13}){
        uint32_t mask = 1u << b;
        uint64_t cnt1[64]={0}, cnt2[64][64]; memset(cnt2, 0, sizeof(cnt2));
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t l1[64]={0}, l2[64][64]; memset(l2, 0, sizeof(l2));
            uint64_t seed = 0x20d02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + b*9973);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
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
                uint64_t x = peel_a19_a20(d1) ^ peel_a19_a20(d2);
                // Fast O(hw^2) update for `cnt2[i][j]` (count of `x[i]==1 && x[j]==1`; then `P(x[i]^x[j]==1) = P(i)+P(j)-2P(i&j)`!):
                int bits[64], nb=0;
                uint64_t t=x; while(t){ int idx=__builtin_ctzll(t); bits[nb++]=idx; l1[idx]++; t&=t-1; }
                for(int p=0;p<nb;p++){ int bi=bits[p]; for(int q=p+1;q<nb;q++) l2[bi][bits[q]]++; }
            }
            #pragma omp critical
            {
                for(int i=0;i<64;i++){ cnt1[i]+=l1[i]; for(int j=i+1;j<64;j++) cnt2[i][j]+=l2[i][j]; }
            }
        }
        double mb=0; int bi=0, bj=0, nsig=0;
        for(int i=0;i<64;i++) for(int j=i+1;j<64;j++){
            uint64_t xor_cnt = cnt1[i] + cnt1[j] - 2*cnt2[i][j];
            double v = fabs(1.0 - 2.0*(double)xor_cnt/N);
            if(v*sqrt((double)N) >= 6.0) nsig++;
            if(v > mb){ mb=v; bi=i; bj=j; }
        }
        printf("  ΔW[15]=1<<%2d (%.2fs): %4d/2016 2-bit masks >=6σ | max=2^%6.2f (%6.1fσ, (%s.b%02d ^ %s.b%02d)) %s\n",
               b, omp_get_wtime()-t0, nsig, log2(max(1e-12,mb)), mb*sqrt((double)N),
               bi<32?"a19":"a20", bi&31, bj<32?"a19":"a20", bj&31,
               mb*sqrt((double)N)>=6.0 ? "*** LIVE 26-STEP 2-BIT SHA-256 DL!! ***" : "");
    }
    return 0;
}
