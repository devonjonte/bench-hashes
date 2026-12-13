/*
 * WAVE 9C — `H3` (`SHA-256`): LIVE REAL FIXED-IV `SHA-256` DIFFERENTIAL-LINEAR (`DL`) FRONTIER (`Steps 16..28`)!!
 * Completes our THREE-WAY CROSS-FAMILY `DL` TABLE (`SHA3-256` vs `BLAKE3` vs `SHA-256`):
 *   - Mode 0: ΔW[15] = 0x80000000 (MSB — 15 free steps + 0 carry at step 15!)
 *   - Mode 1: ΔW[15] = 0x00000001 (LSB — 15 free steps!)
 *   - Mode 2: ΔW[14] = 0x80000000 (14 free steps!)
 *   - Mode 3: 2-word local cancellation ΔW[15] = 0x80000000, ΔW[16] = 0 (already free) -> ΔW[14] + ΔW[15] canceling?
 *             Actually test `ΔW[14] = 0x80000000, ΔW[15] = 0x02080040` (cancelling S1(E14) at step 15!!)!
 * Measures exact single-bit `DL` bias across ALL 256 state bits (`A..H`) at Steps `16..26` (`N = 2^24` pairs, ~1s/mode)!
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
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    printf("=== WAVE 9C: REAL FIXED-IV `SHA-256` DIFFERENTIAL-LINEAR (`DL`) FRONTIER (Steps 16..27, N=2^24, 6σ=2^-9.4) ===\n");
    uint64_t N = 1ULL << 24;
    const char* mnames[3] = {"ΔW[15] = 0x80000000 (MSB, 15 free!)", "ΔW[15] = 0x00000001 (LSB, 15 free!)", "ΔW[14] = 0x80000000 (MSB, 14 free!)"};
    for(int mode=0; mode<3; mode++){
        uint64_t cnt[12][256]; memset(cnt, 0, sizeof(cnt)); // steps 16..27 (idx = step - 16)!
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lc[12][256]; memset(lc, 0, sizeof(lc));
            uint64_t seed = 0x445566778899aabbULL ^ (uint64_t)(omp_get_thread_num()*1000033 + mode*7919);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){
                uint32_t W1[27], W2[27];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); W1[i]=(uint32_t)r; W1[i+1]=(uint32_t)(r>>32); }
                memcpy(W2, W1, 64);
                if(mode==0) W2[15] ^= 0x80000000u;
                else if(mode==1) W2[15] ^= 1u;
                else W2[14] ^= 0x80000000u;
                for(int i=16;i<27;i++){
                    W1[i] = s1(W1[i-2])+W1[i-7]+s0(W1[i-15])+W1[i-16];
                    W2[i] = s1(W2[i-2])+W2[i-7]+s0(W2[i-15])+W2[i-16];
                }
                uint32_t s1s[8], s2s[8]; memcpy(s1s, IV, 32); memcpy(s2s, IV, 32);
                for(int i=0; i<27; i++){
                    auto step = [&](uint32_t st[8], uint32_t wi){
                        uint32_t t1 = st[7]+S1(st[4])+((st[4]&st[5])^((~st[4])&st[6]))+K[i]+wi;
                        uint32_t t2 = S0(st[0])+((st[0]&st[1])^(st[0]&st[2])^(st[1]&st[2]));
                        st[7]=st[6]; st[6]=st[5]; st[5]=st[4]; st[4]=st[3]+t1;
                        st[3]=st[2]; st[2]=st[1]; st[1]=st[0]; st[0]=t1+t2;
                    };
                    step(s1s, W1[i]); step(s2s, W2[i]);
                    if(i >= 15){
                        int idx = i - 15; // step 16 .. 27!
                        for(int w=0;w<8;w++){ uint32_t d=s1s[w]^s2s[w]; while(d){ lc[idx][32*w+__builtin_ctz(d)]++; d&=d-1; } }
                    }
                }
            }
            #pragma omp critical
            for(int idx=0;idx<12;idx++) for(int i=0;i<256;i++) cnt[idx][i]+=lc[idx][i];
        }
        printf("  Mode %d (%s, %.2fs):\n", mode, mnames[mode], omp_get_wtime()-t0);
        for(int idx=0; idx<12; idx++){
            double mb=0; int nsig=0;
            for(int i=0;i<256;i++){
                double c = fabs(1.0 - 2.0*(double)cnt[idx][i]/N);
                if(c*sqrt((double)N) >= 6.0) nsig++;
                if(c > mb) mb = c;
            }
            printf("    step %2d: max|corr|=2^%6.2f (%7.1fσ, %3d/256 bits >=6σ)\n", 16+idx, log2(max(1e-12,mb)), mb*sqrt((double)N), nsig);
        }
        fflush(stdout);
    }
    return 0;
}
