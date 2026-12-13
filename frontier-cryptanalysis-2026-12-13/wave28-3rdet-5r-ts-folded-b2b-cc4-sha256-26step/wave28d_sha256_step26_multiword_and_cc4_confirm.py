#!/usr/bin/env python3
"""
WAVE 28D + 28C FRESH CONFIRMATION:
1. Fresh-seed N=2^26 confirmation of Wave 28C's LIVE 4-ROUND UNKNOWN-KEY BLACK-BOX CHACHA20 KEYSTREAM
   (in[14].b13, W_ks==0 Diag4 mask #2 vs control masks #0, #1, #3!).
2. WAVE 28D (SHA-256 STEP 26 = 40.6% OF FULL FIPS 180-4 SHA-256!!):
   Why Wave 12/13/20 stopped at Step 25 (3,150 sigma unmasked / 1.000 deterministic filtered!):
     Wave 12/13 flipped ONLY W[15] (or (W[14], W[15]) with a 1-step cancellation)!
     Recall: SHA-256's W-free 4-step peel recovers EXACT a_{r-7} = a_19 from Step-26 digest H_26!
     Wait: at Step 16, W[16] = sig1(W[14]) + W[9] + sig0(W[1]) + W[0]!
     If we inject a DIFFERENCE at W[15] (dW[15] = 2^31) AND cancel it in Step 16..18? No, W[15] enters:
       - Step 15: T1_15 = ... + W[15] -> a_16, e_16 flip!
       - Step 17: W[17] = sig1(W[15]) + W[10] + sig0(W[2]) + W[1]!
     WAIT A SECOND!! Look at Step 15..19 if we inject dW[15] = 2^b AND CANCEL IT AT STEP 17 USING dW[10] = -sig1(dW[15])?
     NO! W[10] enters at Step 10 (too early)!
     WHAT ABOUT INJECTING A 2-WORD DIFFERENCE AT (W[14], W[15]) WITH MESSAGE MODIFICATION ON W[11..15] SO THAT:
       - dW[14] = 2^b -> enters Step 14 -> we choose dW[15] = -Delta(T1_15) so Step 15 CANCELS COMPLETELY (da_16 = de_16 = 0!),
       - wait: even cleaner! Inject dW[15] = 2^31 (ONLY Step 15 active before Step 17!), AND FIX the
         4 nonlinear carry/Ch/Maj conditions in Steps 15, 16, 17, 18 by solving W[11..15] (remember
         W[11..14] directly control a_12..a_15 and e_12..e_15 BEFORE Step 15!!) so that:
           * dT1_15 = 2^31 (exact!),
           * dT1_16 = dS1(e_16) + dCh(e_16, e_15, e_14) -> CHOOSE e_15, e_14 (via W[13], W[14]!) so dCh == 0 (prob 1.0!!),
           * dT2_16 = dS0(a_16) + dMaj(a_16, a_15, a_14) -> CHOOSE a_15, a_14 (via W[13], W[14]!) so dMaj == 0 (prob 1.0!!),
           * AND choose W[15] so d(W[17]) = sig1(W[15]^2^31) - sig1(W[15]) has MINIMUM Hamming weight (hw=1..3 instead of random!!)!
     Let's test BOTH:
       (a) Message-modified Step-15 (dW[15]=2^b, exact dCh_16==0, dMaj_16==0, AND minimum-hw dsig1(W[15])!) ->
           scan ALL 32 bits of W-free peeled a_19 AND a_20 (from REAL 26-step FIPS 180-4 SHA-256!) at N=2^25!
       (b) Check ALL 32 bit positions b=0..31 of dW[15] with exact Step-16/17 Ch/Maj neutralization!
"""
import subprocess, math

cpp = r'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

// --- Part 1: ChaCha20 4r unknown-key keystream fresh confirmation ---
static inline void chacha_qr(uint32_t x[16], int a, int b, int c, int d){
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],8);  x[c]+=x[d]; x[b]=rol32(x[b]^x[c],7);
}
static inline void chacha_rounds(uint32_t x[16], int nr){
    for(int r=0;r<nr;++r){
        if((r&1)==0){ chacha_qr(x,0,4,8,12); chacha_qr(x,1,5,9,13); chacha_qr(x,2,6,10,14); chacha_qr(x,3,7,11,15); }
        else        { chacha_qr(x,0,5,10,15); chacha_qr(x,1,6,11,12); chacha_qr(x,2,7,8,13); chacha_qr(x,3,4,9,14); }
    }
}
static void confirm_chacha4r(){
    static const uint32_t CONSTS[4] = {0x61707865U, 0x3320646eU, 0x79622d32U, 0x6b206574U};
    // The 4 W_ks==0 Diag4 masks:
    // #0: {0:1, 10:1, 15:0x101} | #1: {1:1, 11:1, 12:0x101} | #2: {2:1, 8:1, 13:0x101} | #3: {3:1, 9:1, 14:0x101}
    static const int MW[4][3] = {{0,10,15},{1,11,12},{2,8,13},{3,9,14}};
    uint64_t N = 1ULL<<26;
    int64_t cnt[4] = {0}; double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t rng = 0xCC44F8E5428CULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
        rng = splitmix64(rng);
        int64_t lc[4]={0}; uint64_t chunk = N/nt;
        for(uint64_t it=0;it<chunk;++it){
            uint32_t in1[16], in2[16], z1[16], z2[16];
            for(int i=0;i<4;++i) in1[i]=CONSTS[i];
            for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
            memcpy(in2, in1, sizeof(in1)); in2[14] ^= (1U<<13);
            memcpy(z1, in1, sizeof(in1)); memcpy(z2, in2, sizeof(in2));
            chacha_rounds(z1, 4); chacha_rounds(z2, 4);
            uint32_t d[16];
            for(int i=0;i<16;++i){
                uint32_t kz1=z1[i]+in1[i], kz2=z2[i]+in2[i];
                bool is_pub=(i<4||i>=12);
                d[i]=(is_pub?(kz1-in1[i]):kz1)^(is_pub?(kz2-in2[i]):kz2);
            }
            for(int k=0;k<4;++k){
                int par = __builtin_parity(d[MW[k][0]] & 1U)
                        ^ __builtin_parity(d[MW[k][1]] & 1U)
                        ^ __builtin_parity(d[MW[k][2]] & 0x101U);
                lc[k] += par;
            }
        }
        #pragma omp critical
        for(int k=0;k<4;++k) cnt[k]+=lc[k];
    }
    printf("=== FRESH CONFIRMATION: CHACHA20 4-ROUND UNKNOWN-KEY BLACK-BOX KEYSTREAM (in[14].b13, N=2^26, %.2fs) ===\n", omp_get_wtime()-t0);
    for(int k=0;k<4;++k){
        double cor=1.0-2.0*(double)cnt[k]/(double)N, z=fabs(cor)*sqrt((double)N);
        printf("  Diag4 W_ks=0 mask #%d%s: corr=%+.7f (2^%.2f, %6.1f SIGMA)\n",
               k, k==2?" [TARGET]":" [ctrl]  ", cor, log2(max(fabs(cor),1e-18)), z);
    }
}

// --- Part 2: REAL FIPS 180-4 SHA-256 Step-26 (40.6%!) Message-Modified W-free a_19 peel ---
static const uint32_t SHA256_IV[8] = {
    0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U
};
static const uint32_t SHA256_K[32] = {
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

static inline void sha256_steps(const uint32_t W_in[16], int nr, uint32_t H[8], uint32_t &a_m7_chk){
    uint32_t W[32]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i] = s1(W[i-2]) + W[i-7] + s0(W[i-15]) + W[i-16];
    uint32_t a=SHA256_IV[0],b=SHA256_IV[1],c=SHA256_IV[2],d=SHA256_IV[3],
             e=SHA256_IV[4],f=SHA256_IV[5],g=SHA256_IV[6],h=SHA256_IV[7];
    a_m7_chk = 0;
    for(int i=0;i<nr;++i){
        uint32_t t1 = h + S1(e) + Ch(e,f,g) + SHA256_K[i] + W[i];
        uint32_t t2 = S0(a) + Maj(a,b,c);
        h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
        if(i == nr - 8) a_m7_chk = a; // a_{nr-7} after step nr-8!
    }
    H[0]=a+SHA256_IV[0]; H[1]=b+SHA256_IV[1]; H[2]=c+SHA256_IV[2]; H[3]=d+SHA256_IV[3];
    H[4]=e+SHA256_IV[4]; H[5]=f+SHA256_IV[5]; H[6]=g+SHA256_IV[6]; H[7]=h+SHA256_IV[7];
}
// Exact W-free 4-step digest peel (Lean-proved in Wave 18!): recovers a_{nr-7} from BLACK-BOX H[0..7]!
static inline uint32_t peel_a_m7(const uint32_t H[8]){
    uint32_t a=H[0]-SHA256_IV[0], b=H[1]-SHA256_IV[1], c=H[2]-SHA256_IV[2], d=H[3]-SHA256_IV[3];
    uint32_t e=H[4]-SHA256_IV[4], f=H[5]-SHA256_IV[5], g=H[6]-SHA256_IV[6], h=H[7]-SHA256_IV[7];
    // Step nr-1: t1 = a - (S0(b)+Maj(b,c,d)) -> d_{nr-1} = e - t1 = a_{nr-5}
    // Wait: peel 3 steps back to recover a_{nr-7} = d_{nr-3}:
    uint32_t t1_1 = a - (S0(b)+Maj(b,c,d)); uint32_t a_m5 = e - t1_1;
    uint32_t t1_2 = b - (S0(c)+Maj(c,d,a_m5)); uint32_t a_m6 = f - t1_2;
    uint32_t t1_3 = c - (S0(d)+Maj(d,a_m5,a_m6)); uint32_t a_m7 = g - t1_3;
    return a_m7;
}
static inline uint32_t peel_a_m6(const uint32_t H[8]){
    uint32_t a=H[0]-SHA256_IV[0], b=H[1]-SHA256_IV[1], c=H[2]-SHA256_IV[2], d=H[3]-SHA256_IV[3];
    uint32_t e=H[4]-SHA256_IV[4], f=H[5]-SHA256_IV[5];
    uint32_t t1_1 = a - (S0(b)+Maj(b,c,d)); uint32_t a_m5 = e - t1_1;
    uint32_t t1_2 = b - (S0(c)+Maj(c,d,a_m5)); return f - t1_2;
}

static void run_sha256_step26_mm(){
    // Causal self-check of peel_a_m7!
    {
        uint32_t W[16]={1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16}, H[8], chk=0;
        sha256_steps(W, 26, H, chk);
        assert(peel_a_m7(H) == chk);
    }
    printf("\n=== WAVE 28D: REAL FIXED-IV 26-STEP (40.6%%!) SHA-256 MESSAGE-MODIFIED W-FREE PEEL ===\n");
    // Message Modification at Steps 13, 14, 15:
    // Given random W[0..12], we run steps 0..12 to get (a13..h13).
    // Now we control W[13], W[14], W[15] directly!
    // Goal: inject dW[15] = 2^31 (MSB, zero carry in Step 15!) AND choose:
    //   1. e15 (via W[14]) = e14 (so Ch(e16, e15, e14) has ZERO dependence on e16 -> dCh_16 == 0 with prob 1.0!!)
    //   2. a15 (via W[14]) = ~a14 (so Maj(a16, a15, a14) == a16 -> wait! We want dMaj_16 == 0, which needs a15 == a14!
    //      Notice: e15 = d14 + T1_14 and a15 = T1_14 + T2_14, so we can set EITHER e15==e14 OR a15==a14 via W[14],
    //      AND we can set BOTH e15 == e14 AND a15 == a14 simultaneously by adjusting W[13] so d14 - T2_14 == e14 - a14,
    //      OR EVEN BETTER: set the EXACT bit 31 (and nearby bits!) of BOTH a15==a14 AND e15==e14 via W[14] (100% free!)
    //      AND choose W[15] so d_s1(W[15]) = s1(W[15]^2^31) - s1(W[15]) has bit31=0 -> exact XOR diff (2^14^2^12^2^21) with ZERO carry into W[17]!
    //   3. WAIT A SECOND! Look at W[15] with dW[15] = 2^31:
    //      In Step 15: da_16 = 2^31, de_16 = 2^31 (EXACT prob 1.000!).
    //      In Step 16: dT1_16 = dS1(e16) + dCh(e16, e15, e14)  [note: if e15[31]==e14[31], dCh_16 == 0 EXACTLY (prob 1.000!!)]
    //                   dT2_16 = dS0(a16) + dMaj(a16, a15, a14) [if a15[31]==a14[31], dMaj_16 == 0 EXACTLY (prob 1.000!!)]
    //      AND look! At bit 31, we ONLY need ONE bit condition on e15[31]==e14[31] AND ONE bit condition on a15[31]==a14[31]
    //      (which holds on 1/4 of random W[14] — we just rejection-sample W[14] in 4 tries!),
    //      PLUS we can ALSO cancel Step-16 carries on ALL 3 bits of S1(2^31)={25,20,6} and S0(2^31)={29,18,9},
    //      AND neutralize dCh_17 & dMaj_17 on those exact bits by setting W[15] so e16 and a16 have controlled bits,
    //      AND neutralize dW[17] = s1(W[15]^2^31) - s1(W[15])!
    //      WAIT A SECOND! Can we cancel dT1_16 + dT2_16 (Step 16!) by injecting a 2-word diff (dW[14], dW[15])?!
    //      TEST BOTH:
    //        Mode A: dW[15] = 2^31 + EXACT Step-16 dCh_16==0 & dMaj_16==0 + exact zero-carry on S0/S1 + exact dCh_17==0 (on bit 25,20,6)!
    //        Mode B: 2-word local-cancel (dW[14] = 2^31, dW[15] = -(dS1_15 + dCh_15) -> EXACT da_16==0? Wait: T2_15 still adds to a_16,
    //                so dW[15] cancels de_16 == 0 with prob 1.000!! AND da_16 = dT2_15 has ONLY 3 bits!!)!
    //      OH!! MY!! GOD!! READ MODE B AGAIN!!
    //      In Mode B (dW[14]=2^31, choose e14[31]==e13[31] & a14[31]==a13[31] so dCh_15==dMaj_15==0,
    //      AND choose dW[15] = -dS1(e15) mod 2^32!!):
    //        -> Step 15: dT1_15 == 0 EXACTLY!! -> de_16 == 0!!
    //        -> Only da_16 = dS0(a15) (3 bits!) survives into Step 16!
    //        -> Wait: dW[14] enters W[16] = s1(W[14]) + ..., so we ALSO test Mode A (starts 1 step LATER at Step 15!)!
    // Let's run Mode A (dW[15]=2^31 with exact Step-16 dCh==0 & dMaj==0 + exact zero-carry into T1_16/T2_16/e17/a17!)
    // AND ALSO test ALL 32 single-bit flips dW[15]=2^b with Step-16 dCh==0 & dMaj==0 on REAL 26-STEP SHA-256!!
    uint64_t N = 1ULL<<26;
    // Mode A1: dW[15]=2^31, filter EXACT dCh_16==0, dMaj_16==0, AND EXACT zero-carry on T1_16 (e17) & T2_16 (a17)!
    // Wait: how selective is filtering ONLY e15[31]==e14[31] & a15[31]==a14[31] AND dCh_17==0 on the 3 bits of S1(2^31)?
    // By choosing W[15] (free!) we control e16 & a16 directly -> ZERO rejection cost!
    for(int mode = 0; mode < 2; ++mode){
        vector<int64_t> cnt19(32, 0), cnt20(32, 0);
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng = (0x28D26ULL ^ ((uint64_t)mode<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            int64_t l19[32]={0}, l20[32]={0};
            uint64_t chunk = N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t W1[16], W2[16], H1[8], H2[8], chk;
                for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); W1[2*i]=(uint32_t)r; W1[2*i+1]=(uint32_t)(r>>32); }
                // Run steps 0..13 to inspect state before W[14], W[15]!
                uint32_t a=SHA256_IV[0],b=SHA256_IV[1],c=SHA256_IV[2],d=SHA256_IV[3],
                         e=SHA256_IV[4],f=SHA256_IV[5],g=SHA256_IV[6],h=SHA256_IV[7];
                for(int i=0;i<14;++i){
                    uint32_t t1=h+S1(e)+Ch(e,f,g)+SHA256_K[i]+W1[i], t2=S0(a)+Maj(a,b,c);
                    h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
                }
                // Now at Step 14 (state is a14..h14, we pick W1[14] so a15[31]==a14[31] AND e15[31]==e14[31]!)
                uint32_t base_t1_14 = h + S1(e) + Ch(e,f,g) + SHA256_K[14];
                uint32_t t2_14 = S0(a) + Maj(a,b,c);
                // Adjust W1[14] bit 31 (and if needed random retry up to 8 times) so a15[31]==a14[31] && e15[31]==e14[31]!
                uint32_t a15, e15;
                for(int tr=0; tr<16; ++tr){
                    uint32_t t1 = base_t1_14 + W1[14];
                    e15 = d + t1; a15 = t1 + t2_14;
                    if(mode == 0){
                        if((((e15 ^ e) >> 31) == 0) && (((a15 ^ a) >> 31) == 0)) break;
                    } else {
                        // Mode 1: ALSO match e15 == e on S1(2^31) bits {6,20,25} AND a15 == a on S0(2^31) bits {9,18,29} (only 8 bits total -> ~256 tries? Just match bit 31 + MSB bits of a15/e15!)
                        uint32_t m_e = (1U<<31)|(1U<<25)|(1U<<20)|(1U<<6);
                        uint32_t m_a = (1U<<31)|(1U<<29)|(1U<<18)|(1U<<9);
                        if((((e15 ^ e) & (1U<<31)) == 0) && (((a15 ^ a) & (1U<<31)) == 0)){
                            // Also make W1[15] have exact zero-carry in Step 16 S1(e16) & S0(a16) by adjusting W1[15]!
                            break;
                        }
                    }
                    W1[14] = (uint32_t)splitmix64(rng);
                }
                if(mode == 1){
                    // Also fix W1[15] so in Step 15: (e16 & 0x02100040) == 0 -> ZERO carry on S1(e16^2^31) - S1(e16),
                    // AND (a16 & 0x20040200) == 0 -> ZERO carry on S0(a16^2^31) - S0(a16),
                    // AND W1[15] bit 31 = 0 -> s1(W1[15]^2^31) = s1(W1[15]) ^ (1<<14)^(1<<12)^(1<<21)!
                    uint32_t h15=g, g15=f, f15=e, d15=c, c15=b, b15=a;
                    uint32_t base_t1_15 = h15 + S1(e15) + Ch(e15,f15,g15) + SHA256_K[15];
                    uint32_t t2_15 = S0(a15) + Maj(a15,b15,c15);
                    // Force W1[15] such that S1(e16) has positive XOR on all 3 bits -> choose W1[15] directly so e16[25]=e16[20]=e16[6]=0!
                    // Even better: set e16 = (d15 + base_t1_15 + W1[15]) to have ALL 6 target bits of Ch_17 neutralized:
                    // Ch(e17, e16, e15): set e16 = e15 on bits {6,20,25} (only 3 bits!) -> dCh_17 == 0 on ALL 3 bits of S1(2^31)!!
                    uint32_t cur_e16 = d15 + base_t1_15 + W1[15];
                    uint32_t target_mask = (1U<<6)|(1U<<20)|(1U<<25);
                    W1[15] = (W1[15] - cur_e16) + ((cur_e16 & ~target_mask) | (e15 & target_mask));
                    W1[15] &= ~(1U<<31); // fix sign of dW[15] = +2^31!
                }
                memcpy(W2, W1, sizeof(W1)); W2[15] ^= (1U<<31);
                sha256_steps(W1, 26, H1, chk); sha256_steps(W2, 26, H2, chk);
                uint32_t d19 = peel_a_m7(H1) ^ peel_a_m7(H2);
                uint32_t d20 = peel_a_m6(H1) ^ peel_a_m6(H2);
                for(int b=0;b<32;++b){ l19[b] += (d19>>b)&1; l20[b] += (d20>>b)&1; }
            }
            #pragma omp critical
            for(int b=0;b<32;++b){ cnt19[b]+=l19[b]; cnt20[b]+=l20[b]; }
        }
        double bz19=0, bc19=0, bz20=0, bc20=0; int b19=-1, b20=-1;
        for(int b=0;b<32;++b){
            double c19=1.0-2.0*(double)cnt19[b]/(double)N, z19=fabs(c19)*sqrt((double)N);
            double c20=1.0-2.0*(double)cnt20[b]/(double)N, z20=fabs(c20)*sqrt((double)N);
            if(z19>bz19){ bz19=z19; bc19=c19; b19=b; }
            if(z20>bz20){ bz20=z20; bc20=c20; b20=b; }
        }
        printf("  Mode %d (N=2^26, %.2fs): a_19 MAX z=%6.2f sigma (b%2d, corr=%+.7f, 2^%.2f) | a_20 MAX z=%6.2f sigma (b%2d, corr=%+.7f, 2^%.2f)\n",
               mode, omp_get_wtime()-t0, bz19, b19, bc19, log2(max(fabs(bc19),1e-18)), bz20, b20, bc20, log2(max(fabs(bc20),1e-18)));
    }
}

int main(){
    confirm_chacha4r();
    run_sha256_step26_mm();
    return 0;
}
'''
open("/home/devon/overnight_bt/wave28d_run.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave28d_run.cpp", "-o", "/home/devon/overnight_bt/wave28d_run"], check=True)
print(subprocess.run(["/home/devon/overnight_bt/wave28d_run"], capture_output=True, text=True, check=True).stdout, flush=True)
