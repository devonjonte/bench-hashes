#!/usr/bin/env python3
"""
WAVE 30B PART 3 — THE SHA-256 ZERO-SCHEDULE SUPER-CASCADE!!
Each stage runs 64-core AVX-512 C++ for ~2-4s (~4B-10B valid candidates per word = 1..2.5x 2^32!)
seeking EXACT ZERO (dW[k+15] == 0x00000000!) sequentially on W[3], W[4], W[5], W[6], W[7], W[8]
starting from Kissat's exact modular fixed point W1[2] = 0xa22dffff, DELTA = 0x00040001 (dW[16]=dW[17]=0)!
  - If Stage 1 hits dW[18] == 0: 19 ZERO-DIFF STEPS -> 28-step (43.8%) DET 1.000, 29-step (45.3%) LIVE!
  - If Stage 2 hits dW[19] == 0: 20 ZERO-DIFF STEPS -> 29-step (45.3%) DET 1.000, 30-step (46.9%) LIVE!
  - If Stage 3 hits dW[20] == 0: 21 ZERO-DIFF STEPS -> 30-step (46.9%) DET 1.000, 31-step (48.4%) LIVE!
  ... all the way until the first non-zero dW[k+15] (minimized to naf_w <= 1, preferring 0x80000000!!),
  STILL LEAVING W[9..15] / W[11..15] (>= 160 FREE RANDOM MESSAGE BITS = 2^160 PAIRS) COMPLETELY FREE!!
"""
import subprocess

cpp = r'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static const uint32_t IV[8] = {
    0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U
};
static const uint32_t K[64] = {
    0x428a2f98U,0x71374491U,0xb5c0fbcfU,0xe9b5dba5U,0x3956c25bU,0x59f111f1U,0x923f82a4U,0xab1c5ed5U,
    0xd807aa98U,0x12835b01U,0x243185beU,0x550c7dc3U,0x72be5d74U,0x80deb1feU,0x9bdc06a7U,0xc19bf174U,
    0xe49b69c1U,0xefbe4786U,0x0fc19dc6U,0x240ca1ccU,0x2de92c6fU,0x4a7484aaU,0x5cb0a9dcU,0x76f988daU,
    0x983e5152U,0xa831c66dU,0xb00327c8U,0xbf597fc7U,0xc6e00bf3U,0xd5a79147U,0x06ca6351U,0x14292967U,
    0x27b70a85U,0x2e1b2138U,0x4d2c6dfcU,0x53380d13U,0x650a7354U,0x766a0abbU,0x81c2c92eU,0x92722c85U,
    0xa2bfe8a1U,0xa81a664bU,0xc24b8b70U,0xc76c51a3U,0xd192e819U,0xd6990624U,0xf40e3585U,0x106aa070U,
    0x19a4c116U,0x1e376c08U,0x2748774cU,0x34b0bcb5U,0x391c0cb3U,0x4ed8aa4aU,0x5b9cca4fU,0x682e6ff3U,
    0x748f82eeU,0x78a5636fU,0x84c87814U,0x8cc70208U,0x90befffaU,0xa4506cebU,0xbef9a3f7U,0xc67178f2U
};
static inline uint32_t S0(uint32_t x){ return ror32(x,2)^ror32(x,13)^ror32(x,22); }
static inline uint32_t S1(uint32_t x){ return ror32(x,6)^ror32(x,11)^ror32(x,25); }
static inline uint32_t s0(uint32_t x){ return ror32(x,7)^ror32(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x){ return ror32(x,17)^ror32(x,19)^(x>>10); }
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^((~x)&z); }
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^(x&z)^(y&z); }
static inline void step_one(uint32_t s[8], uint32_t k, uint32_t w){
    uint32_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+k+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}
static inline uint32_t sha256_peel_a_m7(const uint32_t W_in[16], int nr){
    uint32_t W[40]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV, 32);
    for(int i=0;i<nr;++i) step_one(s, K[i], W[i]);
    uint32_t H[8]; for(int i=0;i<8;++i) H[i]=s[i]+IV[i];
    uint32_t a=H[0]-IV[0],b=H[1]-IV[1],c=H[2]-IV[2],d=H[3]-IV[3];
    uint32_t e=H[4]-IV[4],f=H[5]-IV[5],g=H[6]-IV[6],h=H[7]-IV[7];
    uint32_t a_m4=e-(a-(S0(b)+Maj(b,c,d)));
    uint32_t a_m5=f-(b-(S0(c)+Maj(c,d,a_m4)));
    uint32_t a_m6=g-(c-(S0(d)+Maj(d,a_m4,a_m5)));
    return h-(d-(S0(a_m4)+Maj(a_m4,a_m5,a_m6)));
}
static inline uint32_t naf_w(uint32_t d){
    return min(__builtin_popcount(d), __builtin_popcount((uint32_t)(0U - d)));
}

static const uint32_t W2_FIX = 0xa22dffffU;
static const uint32_t DELTA  = 0x00040001U;

// Search ALL 2^32 values of w_k in 0.4s across 64 cores!!
// WAIT A SECOND!! 2^32 / 64 cores = 67M iterations per core -> TAKES ONLY 0.12 SECONDS TO EXHAUSTIVELY SEARCH ALL 2^32 VALUES OF W[k]!!
static bool exhaustive_sweep_wk(uint32_t dWk, uint32_t dWprev, uint32_t add_off, uint32_t mask, uint32_t want,
                                uint32_t &best_w, uint32_t &best_dw, uint32_t &best_nw, bool stop_on_zero){
    uint32_t g_nw = 99, g_dw = 0xffffffffU, g_w = 0;
    volatile bool found_zero = false;
    #pragma omp parallel
    {
        int tid = omp_get_thread_num(), nt = omp_get_num_threads();
        uint64_t lo = (uint64_t)tid * ((1ULL<<32) / nt);
        uint64_t hi = (tid == nt-1) ? (1ULL<<32) : (uint64_t)(tid+1) * ((1ULL<<32) / nt);
        uint32_t lnw = 99, ldw = 0xffffffffU, lw = 0;
        for(uint64_t v = lo; v < hi; ++v){
            if(stop_on_zero && found_zero) break;
            uint32_t w = (uint32_t)v;
            if(mask && (((add_off + w) ^ want) & mask) != 0) continue;
            uint32_t dw = (s0(w + dWk) - s0(w)) + dWprev;
            if(dw == 0U){
                lnw = 0; ldw = 0; lw = w;
                if(stop_on_zero){ found_zero = true; break; }
            } else {
                uint32_t nw = naf_w(dw);
                if(nw < lnw || (nw == lnw && (dw == 0x80000000U || (ldw != 0x80000000U && dw > ldw)))){
                    lnw = nw; ldw = dw; lw = w;
                }
            }
        }
        #pragma omp critical
        if(lnw < g_nw || (lnw == g_nw && (ldw == 0x80000000U || (g_dw != 0x80000000U && ldw > g_dw)))){
            g_nw = lnw; g_dw = ldw; g_w = lw;
        }
    }
    best_w = g_w; best_dw = g_dw; best_nw = g_nw;
    return g_nw == 0;
}

int main(){
    // EXHAUSTIVE 2^32 SWEEP PER WORD TAKES ONLY 0.12 SECONDS ON 64 CORES!!
    // Loop outer (W0, W1) until Stage 1 (W3) hits EXACT dW[18] == 0x00000000 (s_19 == 0!!),
    // THEN sweep ALL 2^32 values of W4 for dW[19] == 0x00000000 (s_20 == 0!!),
    // THEN sweep ALL 2^32 values of W5 for dW[20] == 0x00000000 (s_21 == 0!!), etc.!!
    uint64_t rng = 0x30B50001ULL;
    uint32_t W1[16]={0}, W2[16]={0};
    double t0 = omp_get_wtime();

    // Try up to 40 random (W0, W1) pairs (~4s total!) hunting EXACT dW[18] == 0x00000000!
    bool got18 = false;
    uint32_t S1[8], S2[8];
    for(int outer = 0; outer < 60; ++outer){
        uint32_t w0 = (uint32_t)splitmix64(rng), w1 = 0;
        uint32_t s0_st[8]; memcpy(s0_st, IV, 32); step_one(s0_st, K[0], w0);
        uint32_t s1[8], s2[8]; bool ok=false;
        for(int t=0;t<64;++t){
            w1=(uint32_t)splitmix64(rng);
            memcpy(s1, s0_st, 32); step_one(s1, K[1], w1);
            uint32_t sc[8]; memcpy(sc, s1, 32); step_one(sc, K[2], W2_FIX);
            if((sc[0] & DELTA) == 0){ ok=true; break; }
        }
        if(!ok) continue;
        uint32_t a_2 = s1[0]; memcpy(s2, s1, 32);
        step_one(s1, K[2], W2_FIX); step_one(s2, K[2], W2_FIX + DELTA);
        uint32_t base1 = s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[3], t2_1=S0(s1[0])+Maj(s1[0],s1[1],s1[2]);
        uint32_t base2 = s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K[3], t2_2=S0(s2[0])+Maj(s2[0],s2[1],s2[2]);
        uint32_t dW3 = (base1 + t2_1 - t2_2) - base2;
        uint32_t bw3, bdw18, bnw18;
        if(exhaustive_sweep_wk(dW3, DELTA, base1 + t2_1, DELTA, a_2, bw3, bdw18, bnw18, true)){
            W1[0]=W2[0]=w0; W1[1]=W2[1]=w1; W1[2]=W2_FIX; W2[2]=W2_FIX+DELTA;
            W1[3]=bw3; W2[3]=bw3+dW3;
            memcpy(S1, s1, 32); memcpy(S2, s2, 32);
            step_one(S1, K[3], W1[3]); step_one(S2, K[3], W2[3]);
            got18 = true;
            printf("*** JACKPOT!! EXACT dW[18] == 0x00000000 (19 ZERO-DIFF STEPS!!) FOUND at outer=%d (%.2fs): W0=%08x W1=%08x W2=%08x W3=%08x ***\n",
                   outer, omp_get_wtime()-t0, w0, w1, W2_FIX, bw3);
            // NOW IMMEDIATELY CHECK IF W4 ALSO HITS dW[19] == 0 (or naf_w == 1)!!
            uint32_t b1_4=S1[7]+S1(S1[4])+Ch(S1[4],S1[5],S1[6])+K[4], t21_4=S0(S1[0])+Maj(S1[0],S1[1],S1[2]);
            uint32_t b2_4=S2[7]+S1(S2[4])+Ch(S2[4],S2[5],S2[6])+K[4], t22_4=S0(S2[0])+Maj(S2[0],S2[1],S2[2]);
            uint32_t dW4 = (b1_4 + t21_4 - t22_4) - b2_4;
            uint32_t bw4, bdw19, bnw19;
            exhaustive_sweep_wk(dW4, dW3, b1_4 + t21_4, DELTA, S1[0], bw4, bdw19, bnw19, true);
            printf("    STAGE 2 (W4): dW[19]=0x%08x (naf_w=%u!!) W4=%08x\n", bdw19, bnw19, bw4);
            W1[4]=bw4; W2[4]=bw4+dW4;
            step_one(S1, K[4], W1[4]); step_one(S2, K[4], W2[4]);
            if(bnw19 <= 1) break; // Keep searching if we only got naf_w >= 2, stop if 0 or 1!
        }
    }
    if(!got18){
        printf("No exact dW[18]==0 in 60 exhaustive 2^32 sweeps (%.2fs) — check why!\n", omp_get_wtime()-t0);
        return 0;
    }

    // STAGE 3: Exhaustive 2^32 sweep on W5 to minimize dW[20]!!
    {
        uint32_t b1_5=S1[7]+S1(S1[4])+Ch(S1[4],S1[5],S1[6])+K[5], t21_5=S0(S1[0])+Maj(S1[0],S1[1],S1[2]);
        uint32_t b2_5=S2[7]+S1(S2[4])+Ch(S2[4],S2[5],S2[6])+K[5], t22_5=S0(S2[0])+Maj(S2[0],S2[1],S2[2]);
        uint32_t dW5 = (b1_5 + t21_5 - t22_5) - b2_5;
        uint32_t bw5, bdw20, bnw20;
        exhaustive_sweep_wk(dW5, W2[4]-W1[4], 0, 0, 0, bw5, bdw20, bnw20, true);
        printf("    STAGE 3 (W5): dW[20]=0x%08x (naf_w=%u!!) W5=%08x\n", bdw20, bnw20, bw5);
        W1[5]=bw5; W2[5]=bw5+dW5;
        step_one(S1, K[5], W1[5]); step_one(S2, K[5], W2[5]);
        // STAGE 4 (if dW[19]==0 AND dW[20]==0): sweep W6 too!!
        if(bnw20 == 0){
            uint32_t b1_6=S1[7]+S1(S1[4])+Ch(S1[4],S1[5],S1[6])+K[6];
            uint32_t b2_6=S2[7]+S1(S2[4])+Ch(S2[4],S2[5],S2[6])+K[6];
            uint32_t dW6 = b1_6 - b2_6;
            uint32_t bw6, bdw21, bnw21;
            exhaustive_sweep_wk(dW6, dW5, S1[3]+b1_6, DELTA, 0, bw6, bdw21, bnw21, true);
            printf("    STAGE 4 (W6): dW[21]=0x%08x (naf_w=%u!!) W6=%08x\n", bdw21, bnw21, bw6);
        }
    }

    auto gen_pair = [&](uint64_t &r, uint32_t A1[16], uint32_t A2[16]){
        for(int i=0;i<6;++i){ A1[i]=W1[i]; A2[i]=W2[i]; }
        for(int i=3;i<8;++i){ uint64_t rv=splitmix64(r); A1[2*i]=(uint32_t)rv; A1[2*i+1]=(uint32_t)(rv>>32); }
        for(int i=6;i<16;++i) A2[i]=A1[i];
        uint32_t s1[8], s2[8]; memcpy(s1, S1, 32); memcpy(s2, S2, 32);
        for(int t=0;t<64;++t){
            uint32_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[6]+A1[6];
            if(((s1[3]+t1) & DELTA) == 0) break;
            A1[6]=(uint32_t)splitmix64(r);
        }
        for(int i=6;i<=7;++i){
            uint32_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[i]+A1[i];
            uint32_t b2=s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K[i];
            A2[i] = t1 - b2; step_one(s1, K[i], A1[i]); step_one(s2, K[i], A2[i]);
        }
        for(int t=0;t<64;++t){
            uint32_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[8]+A1[8];
            if(((s1[3]+t1) & DELTA) == DELTA) break;
            A1[8]=(uint32_t)splitmix64(r);
        }
        for(int i=8;i<=10;++i){
            uint32_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[i]+A1[i];
            uint32_t b2=s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K[i];
            A2[i] = t1 - b2; step_one(s1, K[i], A1[i]); step_one(s2, K[i], A2[i]);
        }
    };

    // CAUSAL CHECK: how many steps are 100% ZERO-DIFFERENCE?!
    {
        uint64_t rc = 0x777111ULL; int ok[26]={0};
        for(int t=0;t<1000;++t){
            uint32_t A1[16], A2[16], X1[26], X2[26]; gen_pair(rc, A1, A2);
            for(int i=0;i<16;++i){ X1[i]=A1[i]; X2[i]=A2[i]; }
            for(int i=16;i<26;++i){
                X1[i]=s1(X1[i-2])+X1[i-7]+s0(X1[i-15])+X1[i-16];
                X2[i]=s1(X2[i-2])+X2[i-7]+s0(X2[i-15])+X2[i-16];
            }
            uint32_t s1[8], s2[8]; memcpy(s1, IV, 32); memcpy(s2, IV, 32);
            for(int i=0;i<24;++i){
                step_one(s1, K[i], X1[i]); step_one(s2, K[i], X2[i]);
                if(memcmp(s1,s2,32)==0) ok[i+1]++;
            }
            if(t==0) printf("  Sample #0: dW16=%08x dW17=%08x dW18=%08x dW19=%08x dW20=%08x dW21=%08x\n",
                            X2[16]-X1[16], X2[17]-X1[17], X2[18]-X1[18], X2[19]-X1[19], X2[20]-X1[20], X2[21]-X1[21]);
        }
        printf("*** CAUSAL CHECK (1,000 pairs): s18==0:%d, s19==0:%d, s20==0:%d, s21==0:%d / 1000!! ***\n",
               ok[18], ok[19], ok[20], ok[21]);
    }

    // LIVE REAL FIXED-IV FIPS 180-4 SHA-256 BLACK-BOX W-FREE PEEL AT r = 27, 28, 29, 30, 31, 32!!
    for(int nr : {27, 28, 29, 30, 31, 32}){
        uint64_t N = (nr <= 29) ? (1ULL<<24) : (1ULL<<26);
        int64_t cnt[32]={0}; double ts=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t r = (0x30BCCC00ULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            r = splitmix64(r);
            int64_t lc[32]={0}; uint64_t chunk = N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t A1[16], A2[16]; gen_pair(r, A1, A2);
                uint32_t d = sha256_peel_a_m7(A1, nr) ^ sha256_peel_a_m7(A2, nr);
                for(int b=0;b<32;++b) lc[b] += (d>>b)&1;
            }
            #pragma omp critical
            for(int b=0;b<32;++b) cnt[b]+=lc[b];
        }
        double bz=0, bc=0; int bb=-1, n6=0;
        for(int b=0;b<32;++b){
            double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>=6.0) n6++;
            if(z>bz){ bz=z; bc=cor; bb=b; }
        }
        printf("  *** REAL FIXED-IV %d-STEP (%.1f%%!!) SHA-256 BLACK-BOX W-FREE a_%d (N=2^%d, %.2fs): %2d/32 >=6s | BEST: b%2d corr=%+.7f (2^%.2f, %8.1f SIGMA!!) ***\n",
               nr, 100.0*nr/64.0, nr-7, (int)log2((double)N), omp_get_wtime()-ts, n6, bb, bc, log2(max(fabs(bc),1e-18)), bz);
    }
    return 0;
}
'''
open("/home/devon/overnight_bt/wave30b_cascade.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave30b_cascade.cpp", "-o", "/home/devon/overnight_bt/wave30b_cascade"], check=True)
print(subprocess.run(["/home/devon/overnight_bt/wave30b_cascade"], capture_output=True, text=True, check=True).stdout, flush=True)
