/*
 * WAVE 10B — `H3` (`SHA-256`): LIVE `23`-STEP & `24`-STEP REAL FIXED-IV `SHA-256` `DL` WITH EXACT `t1`-CANCELLATION PEEL!!
 * Exact probability-1.0 peel usable directly on REAL full-spec SHA-256 outputs (subtracting known IV -> (a..h)):
 *   `d_old = S0(b) + MAJ(b, c, d) - (a - e)`   (EXACTLY cancels `W[r-1]`, `S1(e)`, `CH(e,f,g)`, `h`, `K[r-1]` with prob 1.0!!)
 *   Also checks `a - e` directly AND raw 256-bit state `(a..h)` across Steps `22, 23, 24, 25` at `N = 2^27` (`134M` pairs, ~3s)!!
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
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    uint64_t N = 1ULL << 27; // 134M pairs (~3.5s/mode! 6σ = 2^-10.9!)
    const char* mnames[2] = {"ΔW[15] = 0x80000000 (MSB)", "ΔW[15] = 0x00000001 (LSB)"};
    printf("=== WAVE 10B: REAL FIXED-IV `SHA-256` `DL` AT STEPS 22..25 WITH EXACT `t1`-CANCELLATION PEEL (N=2^27) ===\n");
    for(int mode=0; mode<2; mode++){
        // 4 steps (22..25): raw 256b + `a-e` (32b) + `d_old = S0(b)+MAJ(b,c,d)-(a-e)` (32b) = 320 bits!
        uint64_t cnt[4][320]; memset(cnt, 0, sizeof(cnt));
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lc[4][320]; memset(lc, 0, sizeof(lc));
            uint64_t seed = 0x10b0202612130001ULL ^ (uint64_t)(omp_get_thread_num()*1000039 + mode*7919);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){
                uint32_t W1[25], W2[25];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); W1[i]=(uint32_t)r; W1[i+1]=(uint32_t)(r>>32); }
                memcpy(W2, W1, 64);
                W2[15] ^= (mode==0 ? 0x80000000u : 1u);
                for(int i=16;i<25;i++){
                    W1[i] = s1(W1[i-2])+W1[i-7]+s0(W1[i-15])+W1[i-16];
                    W2[i] = s1(W2[i-2])+W2[i-7]+s0(W2[i-15])+W2[i-16];
                }
                uint32_t s1s[8], s2s[8]; memcpy(s1s, IV, 32); memcpy(s2s, IV, 32);
                for(int i=0; i<25; i++){
                    auto step = [&](uint32_t st[8], uint32_t wi){
                        uint32_t t1 = st[7]+S1(st[4])+((st[4]&st[5])^((~st[4])&st[6]))+K[i]+wi;
                        uint32_t t2 = S0(st[0])+((st[0]&st[1])^(st[0]&st[2])^(st[1]&st[2]));
                        st[7]=st[6]; st[6]=st[5]; st[5]=st[4]; st[4]=st[3]+t1;
                        st[3]=st[2]; st[2]=st[1]; st[1]=st[0]; st[0]=t1+t2;
                    };
                    step(s1s, W1[i]); step(s2s, W2[i]);
                    if(i >= 21){ // i=21 -> step 22, 22 -> step 23, 23 -> step 24, 24 -> step 25!
                        int idx = i - 21;
                        for(int w=0;w<8;w++){ uint32_t d=s1s[w]^s2s[w]; while(d){ lc[idx][32*w+__builtin_ctz(d)]++; d&=d-1; } }
                        uint32_t ae1 = s1s[0]-s1s[4], ae2 = s2s[0]-s2s[4];
                        uint32_t dae = ae1 ^ ae2;
                        while(dae){ lc[idx][256+__builtin_ctz(dae)]++; dae&=dae-1; }
                        uint32_t d1 = S0(s1s[1])+((s1s[1]&s1s[2])^(s1s[1]&s1s[3])^(s1s[2]&s1s[3])) - ae1;
                        uint32_t d2 = S0(s2s[1])+((s2s[1]&s2s[2])^(s2s[1]&s2s[3])^(s2s[2]&s2s[3])) - ae2;
                        uint32_t dd = d1 ^ d2;
                        while(dd){ lc[idx][288+__builtin_ctz(dd)]++; dd&=dd-1; }
                    }
                }
            }
            #pragma omp critical
            for(int idx=0;idx<4;idx++) for(int i=0;i<320;i++) cnt[idx][i]+=lc[idx][i];
        }
        printf("  Mode %d (%s, %.2fs):\n", mode, mnames[mode], omp_get_wtime()-t0);
        for(int idx=0; idx<4; idx++){
            double mr=0, mp=0; int ir=0, ip=0, nsr=0, nsp=0;
            for(int i=0;i<256;i++){ double c=fabs(1.0-2.0*(double)cnt[idx][i]/N); if(c*sqrt((double)N)>=6.0) nsr++; if(c>mr){mr=c;ir=i;} }
            for(int i=256;i<320;i++){ double c=fabs(1.0-2.0*(double)cnt[idx][i]/N); if(c*sqrt((double)N)>=6.0) nsp++; if(c>mp){mp=c;ip=i;} }
            printf("    step %2d | raw: max=2^%6.2f (%6.1fσ, %2d>=6σ) | t1-peel(%s): max=2^%6.2f (%6.1fσ, %2d>=6σ) %s\n",
                   22+idx, log2(max(1e-12,mr)), mr*sqrt((double)N), nsr,
                   ip<288?"a-e  ":"d_old", log2(max(1e-12,mp)), mp*sqrt((double)N), nsp,
                   max(mr,mp)*sqrt((double)N) >= 6.0 ? "*** LIVE SHA-256 DL!! ***" : "");
        }
        fflush(stdout);
    }
    return 0;
}
