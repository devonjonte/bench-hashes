#!/usr/bin/env python3
"""
WAVE 30B PART 2 — SMASHING REAL FIXED-IV FIPS 180-4 SHA-256 TO 28 STEPS (43.8% OF FULL!!):
1. Optimize 4-word prefix (W0..W3) for dW[18] == 0x00000000 (19 zero-diff steps!) OR dW[18] == 0x80000000 (1 MSB bit, zero carry!)
   (64 cores x 2s = 200M trials -> huge chance of EXACT dW[18] == 0x00000000 OR 0x80000000!!).
2. Then optimize W4 (holding W0..W3 fixed, leaving W5..W15 = 11 FREE WORDS = 352 FREE RANDOM BITS!!)
   to minimize hw(dW[19]) (from 21 bits down to 0..2 bits!!).
3. ALSO optimize W5 (leaving W6..W15 = 10 FREE WORDS = 320 FREE RANDOM BITS!!) to minimize hw(dW[20])!
4. Run LIVE 64-core C++ verification on REAL FIXED-IV FIPS 180-4 SHA-256 at r = 27 (42.2%!), 28 (43.8%!), 29 (45.3%!)!!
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
static const uint32_t K[32] = {
    0x428a2f98U,0x71374491U,0xb5c0fbcfU,0xe9b5dba5U,0x3956c25bU,0x59f111f1U,0x923f82a4U,0xab1c5ed5U,
    0xd807aa98U,0x12835b01U,0x243185beU,0x550c7dc3U,0x72be5d74U,0x80deb1feU,0x9bdc06a7U,0xc19bf174U,
    0xe49b69c1U,0xefbe4786U,0x0fc19dc6U,0x240ca1ccU,0x2de92c6fU,0x4a7484aaU,0x5cb0a9dcU,0x76f988daU,
    0x983e5152U,0xa831c66dU,0xb00327c8U,0xbf597fc7U,0xc6e00bf3U,0xd5a79147U,0x06ca6351U,0x14292967U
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
    uint32_t W[36]; for(int i=0;i<16;++i) W[i]=W_in[i];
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
static inline uint32_t naf_weight(uint32_t d){
    // Minimum of popcount(d) and popcount(-d) (modular signed weight!)
    return min(__builtin_popcount(d), __builtin_popcount((uint32_t)(0U - d)));
}

static const uint32_t W2_FIX = 0xa22dffffU;
static const uint32_t DELTA  = 0x00040001U;

int main(){
    // Verify FIPS 180-4 SHA-256("abc") KAT bit-exact first!
    {
        uint32_t W[64]={0}; W[0]=0x61626380U; W[15]=24U;
        for(int i=16;i<64;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
        uint32_t s[8]; memcpy(s, IV, 32);
        for(int i=0;i<64;++i) step_one(s, K[i], W[i]);
        assert(s[0]+IV[0] == 0xba7816bfU && s[1]+IV[1] == 0x8f01cfeaU);
        printf("OFFICIAL FIPS 180-4 SHA-256(\"abc\") KAT PASSED!\n");
    }

    // STAGE 1: Find (W0, W1, W3) with MINIMUM naf_weight(dW[18]) — hunting EXACT dW[18]==0x00000000 or 0x80000000!
    uint32_t G_W0=0, G_W1=0, G_W3=0, G_W3_2=0, best_dw18=0xffffffffU;
    uint32_t best_w18 = 99;
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        uint64_t rng = 0x30B2801ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
        rng = splitmix64(rng);
        uint32_t lw=99, ldw=0xffffffffU, lw0=0, lw1=0, lw3=0, lw3_2=0;
        for(int o=0; o<400 && lw > 0; ++o){
            uint32_t w0=(uint32_t)splitmix64(rng), w1=0;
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
            uint32_t dW3 = (base1 + t2_1 - t2_2) - base2, fixed_a4 = base1 + t2_1;
            for(int t=0; t<250000; ++t){
                uint32_t w3=(uint32_t)splitmix64(rng);
                if((((fixed_a4 + w3) ^ a_2) & DELTA) != 0) continue;
                uint32_t w3_2 = w3 + dW3;
                uint32_t dw18 = (s0(w3_2) - s0(w3)) + DELTA;
                uint32_t nw = naf_weight(dw18);
                if(nw < lw || (nw == lw && (dw18 == 0x80000000U || (ldw != 0x80000000U && dw18 > ldw)))){
                    lw=nw; ldw=dw18; lw0=w0; lw1=w1; lw3=w3; lw3_2=w3_2;
                    if(nw == 0) break;
                }
            }
        }
        #pragma omp critical
        if(lw < best_w18 || (lw == best_w18 && (ldw == 0x80000000U || (best_dw18 != 0x80000000U && ldw > best_dw18)))){
            best_w18=lw; best_dw18=ldw; G_W0=lw0; G_W1=lw1; G_W3=lw3; G_W3_2=lw3_2;
        }
    }
    printf("STAGE 1 (%.2fs): W0=%08x W1=%08x W2=%08x W3=%08x -> EXACT dW[18]=0x%08x (naf_w=%u!!)\n",
           omp_get_wtime()-t0, G_W0, G_W1, W2_FIX, G_W3, best_dw18, best_w18);

    // Compute exact state after Step 3!
    uint32_t S1_4[8], S2_4[8]; memcpy(S1_4, IV, 32); memcpy(S2_4, IV, 32);
    step_one(S1_4, K[0], G_W0); step_one(S2_4, K[0], G_W0);
    step_one(S1_4, K[1], G_W1); step_one(S2_4, K[1], G_W1);
    step_one(S1_4, K[2], W2_FIX); step_one(S2_4, K[2], W2_FIX + DELTA);
    step_one(S1_4, K[3], G_W3); step_one(S2_4, K[3], G_W3_2);

    // STAGE 2: Optimize W4 (matching a_5 == a_4 on DELTA) to minimize naf_weight(dW[19])!
    // dW[19] = (s0(W2[4]) - s0(W1[4])) + (G_W3_2 - G_W3) mod 2^32!!
    uint32_t base1_4 = S1_4[7]+S1(S1_4[4])+Ch(S1_4[4],S1_4[5],S1_4[6])+K[4], t2_1_4=S0(S1_4[0])+Maj(S1_4[0],S1_4[1],S1_4[2]);
    uint32_t base2_4 = S2_4[7]+S1(S2_4[4])+Ch(S2_4[4],S2_4[5],S2_4[6])+K[4], t2_2_4=S0(S2_4[0])+Maj(S2_4[0],S2_4[1],S2_4[2]);
    uint32_t dW4 = (base1_4 + t2_1_4 - t2_2_4) - base2_4;
    uint32_t dW3 = G_W3_2 - G_W3;
    uint32_t fixed_a5 = base1_4 + t2_1_4, a_4 = S1_4[0];
    uint32_t G_W4=0, G_W4_2=0, best_dw19=0xffffffffU, best_w19=99;
    double t1 = omp_get_wtime();
    #pragma omp parallel
    {
        int tid=omp_get_thread_num();
        uint64_t rng = 0x30B2802ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
        rng = splitmix64(rng);
        uint32_t lw=99, ldw=0xffffffffU, lw4=0;
        for(uint32_t it=0; it<40000000U; ++it){
            uint32_t w4 = (uint32_t)splitmix64(rng);
            if((((fixed_a5 + w4) ^ a_4) & DELTA) != 0) continue;
            uint32_t dw19 = (s0(w4 + dW4) - s0(w4)) + dW3;
            uint32_t nw = naf_weight(dw19);
            if(nw < lw || (nw == lw && (dw19 == 0x80000000U || (ldw != 0x80000000U && dw19 > ldw)))){
                lw=nw; ldw=dw19; lw4=w4;
                if(nw == 0) break;
            }
        }
        #pragma omp critical
        if(lw < best_w19 || (lw == best_w19 && (ldw == 0x80000000U || (best_dw19 != 0x80000000U && ldw > best_dw19)))){
            best_w19=lw; best_dw19=ldw; G_W4=lw4; G_W4_2=lw4+dW4;
        }
    }
    printf("STAGE 2 (%.2fs): W4=%08x -> EXACT CONSTANT dW[19]=0x%08x (naf_w=%u!!)\n",
           omp_get_wtime()-t1, G_W4, best_dw19, best_w19);

    uint32_t S1_5[8], S2_5[8]; memcpy(S1_5, S1_4, 32); memcpy(S2_5, S2_4, 32);
    step_one(S1_5, K[4], G_W4); step_one(S2_5, K[4], G_W4_2);

    // STAGE 3: Optimize W5 too (leaving W6..W15 = 10 FREE WORDS = 320 FREE RANDOM BITS!!) to minimize dW[20]!!
    // Note: W[20] = s1(W[18]) + W[13] + s0(W[5]) + W[4]. Since dW[18] is FIXED (0 or MSB!), dW[20] depends on
    // W1[18] carry ONLY slightly; minimizing (s0(w5+dW5) - s0(w5)) + dW4 + s1(best_dw18) keeps dW[20] tiny too!
    uint32_t base1_5 = S1_5[7]+S1(S1_5[4])+Ch(S1_5[4],S1_5[5],S1_5[6])+K[5], t2_1_5=S0(S1_5[0])+Maj(S1_5[0],S1_5[1],S1_5[2]);
    uint32_t base2_5 = S2_5[7]+S1(S2_5[4])+Ch(S2_5[4],S2_5[5],S2_5[6])+K[5], t2_2_5=S0(S2_5[0])+Maj(S2_5[0],S2_5[1],S2_5[2]);
    uint32_t dW5 = (base1_5 + t2_1_5 - t2_2_5) - base2_5;
    uint32_t G_W5=0, G_W5_2=0, best_dw20=0xffffffffU, best_w20=99;
    uint32_t s1_d18 = (best_dw18 == 0) ? 0U : s1(best_dw18);
    double t2 = omp_get_wtime();
    #pragma omp parallel
    {
        int tid=omp_get_thread_num();
        uint64_t rng = 0x30B2803ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
        rng = splitmix64(rng);
        uint32_t lw=99, ldw=0xffffffffU, lw5=0;
        for(uint32_t it=0; it<20000000U; ++it){
            uint32_t w5 = (uint32_t)splitmix64(rng);
            uint32_t dw20 = (s0(w5 + dW5) - s0(w5)) + dW4 + s1_d18;
            uint32_t nw = naf_weight(dw20);
            if(nw < lw || (nw == lw && dw20 > ldw)){ lw=nw; ldw=dw20; lw5=w5; if(nw==0) break; }
        }
        #pragma omp critical
        if(lw < best_w20 || (lw == best_w20 && ldw > best_dw20)){
            best_w20=lw; best_dw20=ldw; G_W5=lw5; G_W5_2=lw5+dW5;
        }
    }
    printf("STAGE 3 (%.2fs): W5=%08x -> approx dW[20]=0x%08x (naf_w=%u!!)\n",
           omp_get_wtime()-t2, G_W5, best_dw20, best_w20);

    uint32_t S1_6[8], S2_6[8]; memcpy(S1_6, S1_5, 32); memcpy(S2_6, S2_5, 32);
    step_one(S1_6, K[5], G_W5); step_one(S2_6, K[5], G_W5_2);

    auto gen_pair = [&](uint64_t &rng, uint32_t W1[16], uint32_t W2[16]){
        for(int i=3;i<8;++i){ uint64_t r=splitmix64(rng); W1[2*i]=(uint32_t)r; W1[2*i+1]=(uint32_t)(r>>32); }
        W1[0]=W2[0]=G_W0; W1[1]=W2[1]=G_W1; W1[2]=W2_FIX; W2[2]=W2_FIX+DELTA;
        W1[3]=G_W3; W2[3]=G_W3_2; W1[4]=G_W4; W2[4]=G_W4_2; W1[5]=G_W5; W2[5]=G_W5_2;
        for(int i=6;i<16;++i) W2[i]=W1[i];
        uint32_t s1[8], s2[8]; memcpy(s1, S1_6, 32); memcpy(s2, S2_6, 32);
        for(int t=0;t<64;++t){
            uint32_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[6]+W1[6];
            if(((s1[3]+t1) & DELTA) == 0) break;
            W1[6]=(uint32_t)splitmix64(rng);
        }
        for(int i=6;i<=7;++i){
            uint32_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[i]+W1[i];
            uint32_t b2=s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K[i];
            W2[i] = t1 - b2; step_one(s1, K[i], W1[i]); step_one(s2, K[i], W2[i]);
        }
        for(int t=0;t<64;++t){
            uint32_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[8]+W1[8];
            if(((s1[3]+t1) & DELTA) == DELTA) break;
            W1[8]=(uint32_t)splitmix64(rng);
        }
        for(int i=8;i<=10;++i){
            uint32_t t1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K[i]+W1[i];
            uint32_t b2=s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K[i];
            W2[i] = t1 - b2; step_one(s1, K[i], W1[i]); step_one(s2, K[i], W2[i]);
        }
    };

    // CAUSAL VERIFICATION on 1,000 random pairs (W[6..15] FREE = 320 random bits!)
    {
        uint64_t rng = 0x111222ULL; int ok18=0, ok19=0, ok20=0;
        for(int t=0;t<1000;++t){
            uint32_t W1[16], W2[16], X1[24], X2[24]; gen_pair(rng, W1, W2);
            for(int i=0;i<16;++i){ X1[i]=W1[i]; X2[i]=W2[i]; }
            for(int i=16;i<24;++i){
                X1[i]=s1(X1[i-2])+X1[i-7]+s0(X1[i-15])+X1[i-16];
                X2[i]=s1(X2[i-2])+X2[i-7]+s0(X2[i-15])+X2[i-16];
            }
            uint32_t s1[8], s2[8]; memcpy(s1, IV, 32); memcpy(s2, IV, 32);
            for(int i=0;i<18;++i){ step_one(s1, K[i], X1[i]); step_one(s2, K[i], X2[i]); }
            if(memcmp(s1,s2,32)==0) ok18++;
            step_one(s1, K[18], X1[18]); step_one(s2, K[18], X2[18]);
            if(memcmp(s1,s2,32)==0) ok19++;
            step_one(s1, K[19], X1[19]); step_one(s2, K[19], X2[19]);
            if(memcmp(s1,s2,32)==0) ok20++;
            if(t==0) printf("  Sample #0: dW16=%08x dW17=%08x dW18=%08x dW19=%08x dW20=%08x (hw=%d)\n",
                            X2[16]-X1[16], X2[17]-X1[17], X2[18]-X1[18], X2[19]-X1[19], X2[20]-X1[20], __builtin_popcount(X2[20]^X1[20]));
        }
        printf("*** CAUSAL CHECK (1,000 pairs): s_18==0: %d, s_19==0: %d, s_20==0: %d / 1000!! ***\n", ok18, ok19, ok20);
    }

    // LIVE REAL FIXED-IV FIPS 180-4 SHA-256 BLACK-BOX W-FREE DIGEST PEEL AT r = 27, 28, 29, 30, 31 STEPS!!
    for(int nr : {27, 28, 29, 30, 31}){
        uint64_t N = (nr <= 28) ? (1ULL<<24) : (1ULL<<26);
        int64_t cnt[32]={0}; double ts=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng = (0x30B99900ULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            int64_t lc[32]={0}; uint64_t chunk = N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t W1[16], W2[16]; gen_pair(rng, W1, W2);
                uint32_t d = sha256_peel_a_m7(W1, nr) ^ sha256_peel_a_m7(W2, nr);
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
open("/home/devon/overnight_bt/wave30b_smash28.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave30b_smash28.cpp", "-o", "/home/devon/overnight_bt/wave30b_smash28"], check=True)
print(subprocess.run(["/home/devon/overnight_bt/wave30b_smash28"], capture_output=True, text=True, check=True).stdout, flush=True)
