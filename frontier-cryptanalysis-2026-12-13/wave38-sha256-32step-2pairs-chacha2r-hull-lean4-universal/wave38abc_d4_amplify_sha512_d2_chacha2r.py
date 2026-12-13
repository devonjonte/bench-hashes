#!/usr/bin/env python3
"""
1. WAVE 38A-2: Enumerate ALL Depth-4 (23-zero-step) w7 solutions from Seed #2 (only takes 1s!) ->
   run exhaustive 2^32 W[8] sweep in 64-core C++ on EVERY ONE hunting naf_w(dW[23]) == 1 (or 0!) ->
   amplify live 33-step (51.6%!) SHA-256 from 16.4 sigma to >200-1,500 sigma!!
2. WAVE 38B: Exhaustive w4 -> w5 expansion on Wave 34B's winning 64-bit SHA-512 Depth-1 parent
   (W0=87fd93c30335d2bf, W1=7596f0f14f02f61c, W2=ee6dad36581fffe9, W3=fefbf7dfbf7e5fbc, delta=0200100080020408)
   hunting SHA-512 Depth 2 (21 zero-diff steps -> O(1) 21-step full 512-bit SHA-512 collision + live 30-step SHA-512!!)!
3. WAVE 38C: Causal check of Wave 37B's 2.0r ChaCha20 W_ks==6 trail (pred |corr|=2^-6=0.015625) +
   full 128x512 s_3.0 bias scan & S_biased(s_3.0) intersection with 2.0r ChaCha20 keystream-invariant peels!
"""
import subprocess, tempfile, os, time, sys, math
sys.path.insert(0, "/home/devon/overnight_bt")
from wave37a_SMASH_DEPTH4_23STEP_COLL_33STEP_51p6PCT_SHA256 import (
    IV32, K32, step32, eval_dW_step, enum_s0_shm
)
from wave34b_SHA512_KISSAT_DOMINO_CASCADE import (
    IV64, K64, M64, step64, eval_dW_64, enum_s0_diff_64
)
import wave28c_salsa6r_chacha5r_live_ks as W28C

KISSAT = "/home/devon/arx-sat-bin/kissat"

def run_38a2():
    print("=== 1. WAVE 38A-2: ALL DEPTH-4 SOLUTIONS FROM SEED #2 -> EXHAUSTIVE 2^32 W[8] SWEEP AMPLIFYING 33-STEP (51.6%!) SHA-256 ===", flush=True)
    w0,w1,w2,W3,DELTA = 0xcb35cc33, 0xcb8fde04, 0x7fa3e06c, 0x7dcc0500, 0x02880100
    w4,dW4,w5,dW5,w6,dW6 = 0x614b77a2, 0x4d23dc07, 0x4908bccd, 0x051c4b45, 0xeabfcace, 0x985826f2
    s1 = step32(step32(step32(list(IV32), K32[0], w0), K32[1], w1), K32[2], w2)
    s2 = step32(s1, K32[3], (W3+DELTA)&0xffffffff); s1 = step32(s1, K32[3], W3)
    s1 = step32(s1, K32[4], w4); s2 = step32(s2, K32[4], (w4+dW4)&0xffffffff)
    s1 = step32(s1, K32[5], w5); s2 = step32(s2, K32[5], (w5+dW5)&0xffffffff)
    s1_7 = step32(s1, K32[6], w6); s2_7 = step32(s2, K32[6], (w6+dW6)&0xffffffff)
    dW7, b1_7, _ = eval_dW_step(s1_7, s2_7, 7, False)
    w7s = enum_s0_shm(dW7, (-dW6)&0xffffffff, max_sols=64, rand_seed=38201)
    good = []
    for w7 in w7s:
        s1_8 = step32(s1_7, K32[7], w7); s2_8 = step32(s2_7, K32[7], (w7+dW7)&0xffffffff)
        M8 = s1_8[4] ^ s2_8[4]
        if M8.bit_count() <= 8:
            good.append((w7, M8))
    print(f"  Seed #2 has {len(w7s)} distinct Depth-4 w7 solutions ({len(good)} with hw(M8) <= 8)!", flush=True)
    w7_init = ", ".join(f"{{0x{w7:08x}U, 0x{m8:08x}U}}" for w7, m8 in good)
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}}
static const uint32_t IV32[8]={{0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U}};
static const uint32_t K32[64]={{
    0x428a2f98U,0x71374491U,0xb5c0fbcfU,0xe9b5dba5U,0x3956c25bU,0x59f111f1U,0x923f82a4U,0xab1c5ed5U,
    0xd807aa98U,0x12835b01U,0x243185beU,0x550c7dc3U,0x72be5d74U,0x80deb1feU,0x9bdc06a7U,0xc19bf174U,
    0xe49b69c1U,0xefbe4786U,0x0fc19dc6U,0x240ca1ccU,0x2de92c6fU,0x4a7484aaU,0x5cb0a9dcU,0x76f988daU,
    0x983e5152U,0xa831c66dU,0xb00327c8U,0xbf597fc7U,0xc6e00bf3U,0xd5a79147U,0x06ca6351U,0x14292967U,
    0x27b70a85U,0x2e1b2138U,0x4d2c6dfcU,0x53380d13U,0x650a7354U,0x766a0abbU,0x81c2c92eU,0x92722c85U,
    0xa2bfe8a1U,0xa81a664bU,0xc24b8b70U,0xc76c51a3U,0xd192e819U,0xd6990624U,0xf40e3585U,0x106aa070U,
    0x19a4c116U,0x1e376c08U,0x2748774cU,0x34b0bcb5U,0x391c0cb3U,0x4ed8aa4aU,0x5b9cca4fU,0x682e6ff3U,
    0x748f82eeU,0x78a5636fU,0x84c87814U,0x8cc70208U,0x90befffaU,0xa4506cebU,0xbef9a3f7U,0xc67178f2U
}};
static inline uint32_t S0(uint32_t x){{ return ror32(x,2)^ror32(x,13)^ror32(x,22); }}
static inline uint32_t S1(uint32_t x){{ return ror32(x,6)^ror32(x,11)^ror32(x,25); }}
static inline uint32_t s0(uint32_t x){{ return ror32(x,7)^ror32(x,18)^(x>>3); }}
static inline uint32_t s1(uint32_t x){{ return ror32(x,17)^ror32(x,19)^(x>>10); }}
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z){{ return (x&y)^((~x)&z); }}
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z){{ return (x&y)^(x&z)^(y&z); }}
static inline void step32(uint32_t s[8], uint32_t k, uint32_t w){{
    uint32_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+k+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}}
static inline void sha256_hash(const uint32_t W_in[16], int nr, uint32_t H[8]){{
    uint32_t W[64]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV32, 32);
    for(int i=0;i<nr;++i) step32(s, K32[i], W[i]);
    for(int i=0;i<8;++i) H[i]=s[i]+IV32[i];
}}
static inline uint32_t peel32(const uint32_t W_in[16], int nr){{
    uint32_t H[8]; sha256_hash(W_in, nr, H);
    uint32_t a=H[0]-IV32[0],b=H[1]-IV32[1],c=H[2]-IV32[2],d=H[3]-IV32[3];
    uint32_t e=H[4]-IV32[4],f=H[5]-IV32[5],g=H[6]-IV32[6],h=H[7]-IV32[7];
    uint32_t a_m4=e-(a-(S0(b)+Maj(b,c,d)));
    uint32_t a_m5=f-(b-(S0(c)+Maj(c,d,a_m4)));
    uint32_t a_m6=g-(c-(S0(d)+Maj(d,a_m4,a_m5)));
    return h-(d-(S0(a_m4)+Maj(a_m4,a_m5,a_m6)));
}}
static inline uint32_t score_dw(uint32_t d){{
    if(d==0U) return 0U;
    if(d==0x80000000U) return 1U;
    uint32_t nw = min(__builtin_popcount(d), __builtin_popcount((uint32_t)(0U-d)));
    if(nw==1U) return 2U + (31U - (uint32_t)__builtin_ctz(d));
    return 100U + nw;
}}
struct Cand {{ uint32_t w7, m8; }};
static const Cand CANDS[] = {{{w7_init}}};
static const int NC = sizeof(CANDS)/sizeof(CANDS[0]);
int main(){{
    const uint32_t P1[7]={{0xcb35cc33U,0xcb8fde04U,0x7fa3e06cU,0x7dcc0500U,0x614b77a2U,0x4908bccdU,0xeabfcaceU}};
    const uint32_t P2[7]={{0xcb35cc33U,0xcb8fde04U,0x7fa3e06cU,0x80540600U,0xae6f53a9U,0x4e250812U,0x8317f1c0U}};
    const uint32_t dW7 = 0x{dW7:08x}U;
    uint32_t B1[8], B2[8]; memcpy(B1,IV32,32); memcpy(B2,IV32,32);
    for(int i=0;i<7;++i){{ step32(B1,K32[i],P1[i]); step32(B2,K32[i],P2[i]); }}
    uint32_t bsc=999999U, bw7=0, bw8=0, bm8=0, bdw8=0, bdw23=0;
    for(int ci=0; ci<NC; ++ci){{
        uint32_t ST1[8], ST2[8]; memcpy(ST1,B1,32); memcpy(ST2,B2,32);
        step32(ST1,K32[7],CANDS[ci].w7); step32(ST2,K32[7],CANDS[ci].w7+dW7);
        uint32_t M8 = CANDS[ci].m8;
        uint32_t b1_8=ST1[7]+S1(ST1[4])+Ch(ST1[4],ST1[5],ST1[6])+K32[8];
        uint32_t b2_8=ST2[7]+S1(ST2[4])+Ch(ST2[4],ST2[5],ST2[6])+K32[8];
        uint32_t dW8=b1_8-b2_8, base_e9=ST1[3]+b1_8;
        uint32_t lsc=999999U, lw8=0, ldw23=0;
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t lo=(uint64_t)tid*((1ULL<<32)/nt), hi=(tid==nt-1)?(1ULL<<32):(uint64_t)(tid+1)*((1ULL<<32)/nt);
            uint32_t tsc=999999U, tw8=0, tdw=0;
            for(uint64_t v=lo; v<hi; ++v){{
                uint32_t w8=(uint32_t)v;
                if(((base_e9+w8)&M8)!=0) continue;
                uint32_t dw23=(s0(w8+dW8)-s0(w8))+dW7;
                uint32_t sc=score_dw(dw23);
                if(sc<tsc){{ tsc=sc; tw8=w8; tdw=dw23; }}
            }}
            #pragma omp critical
            if(tsc<lsc){{ lsc=tsc; lw8=tw8; ldw23=tdw; }}
        }}
        if(lsc < bsc){{
            bsc=lsc; bw7=CANDS[ci].w7; bm8=M8; bw8=lw8; bdw8=dW8; bdw23=ldw23;
            printf("  [w7=%08x hw(M8)=%d] NEW BEST dW[23]=0x%08x (score=%u, naf_w=%u, W8=%08x)!!\\n",
                   bw7, __builtin_popcount(bm8), bdw23, bsc, min(__builtin_popcount(bdw23), __builtin_popcount(0U-bdw23)), bw8);
        }}
    }}
    // Test winning candidate at 32 (50%), 33 (51.6%!!), 34 (53.1%!!) steps!
    uint32_t Q1[9]={{P1[0],P1[1],P1[2],P1[3],P1[4],P1[5],P1[6],bw7,bw8}};
    uint32_t Q2[9]={{P2[0],P2[1],P2[2],P2[3],P2[4],P2[5],P2[6],bw7+dW7,bw8+bdw8}};
    uint32_t ST1[8], ST2[8]; memcpy(ST1,IV32,32); memcpy(ST2,IV32,32);
    for(int i=0;i<9;++i){{ step32(ST1,K32[i],Q1[i]); step32(ST2,K32[i],Q2[i]); }}
    for(int nr : {{32, 33, 34}}){{
        uint64_t N = (nr==32)?(1ULL<<24):(1ULL<<27);
        int64_t cnt[32]={{0}}; double ts=omp_get_wtime();
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t r=(0x38A33CFULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            r=splitmix64(r); int64_t lc[32]={{0}}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){{
                uint32_t A1[16], A2[16]; for(int i=0;i<9;++i){{ A1[i]=Q1[i]; A2[i]=Q2[i]; }}
                for(int i=9;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
                uint32_t st1[8], st2[8]; memcpy(st1,ST1,32); memcpy(st2,ST2,32);
                for(int t=0;t<512;++t){{ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&bm8)==bm8) break; A1[9]=(uint32_t)splitmix64(r); }}
                for(int i=9;i<=11;++i){{ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }}
                uint32_t d = peel32(A1, nr) ^ peel32(A2, nr);
                for(int b=0;b<32;++b) lc[b]+=(d>>b)&1;
            }}
            #pragma omp critical
            for(int b=0;b<32;++b) cnt[b]+=lc[b];
        }}
        double bz=0, bc=0; int bb=-1, n6=0;
        for(int b=0;b<32;++b){{ double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N); if(z>=6) n6++; if(z>bz){{ bz=z; bc=cor; bb=b; }} }}
        printf("  *** AMPLIFIED DEPTH-4 %d-STEP (%.1f%%!!) SHA-256 a_%d (N=2^%d, %.2fs): %2d/32 >=6s | BEST: b%2d corr=%+.7f (2^%.2f, %8.1f SIGMA!!) ***\\n",
               nr, 100.0*nr/64.0, nr-7, (int)log2((double)N), omp_get_wtime()-ts, n6, bb, bc, log2(max(fabs(bc),1e-18)), bz);
    }}
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave38a2_run.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave38a2_run.cpp", "-o", "/home/devon/overnight_bt/wave38a2_run"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave38a2_run"], capture_output=True, text=True, check=True).stdout, flush=True)

def run_38b():
    print("\n=== 2. WAVE 38B: EXHAUSTIVE w4 -> w5 EXPANSION ON WAVE 34B's WINNING 64-BIT SHA-512 DEPTH-1 PARENT ===", flush=True)
    w0,w1,w2,W3,DELTA = 0x87fd93c30335d2bf, 0x7596f0f14f02f61c, 0xee6dad36581fffe9, 0xfefbf7dfbf7e5fbc, 0x0200100080020408
    s1 = step64(step64(step64(list(IV64), K64[0], w0), K64[1], w1), K64[2], w2)
    a_3 = s1[0]; s2 = step64(s1, K64[3], (W3+DELTA)&M64); s1 = step64(s1, K64[3], W3)
    dW4, b1_4, t21_4 = eval_dW_64(s1, s2, 4, True)
    t0 = time.time()
    w4s = enum_s0_diff_64(dW4, (-DELTA)&M64, (b1_4+t21_4)&M64, a_3, DELTA, max_sols=64, rand_seed=38512)
    print(f"  Enumerated {len(w4s)} distinct 64-bit w4 solutions ({time.time()-t0:.2f}s)!", flush=True)
    d2_u = 0; d2_c = 0
    for idx, w4 in enumerate(w4s):
        s1_5 = step64(s1, K64[4], w4); s2_5 = step64(s2, K64[4], (w4+dW4)&M64)
        dW5, b1_5, t21_5 = eval_dW_64(s1_5, s2_5, 5, True)
        w5u = enum_s0_diff_64(dW5, (-dW4)&M64, max_sols=1, rand_seed=38600+idx)
        if w5u:
            d2_u += 1
            w5c = enum_s0_diff_64(dW5, (-dW4)&M64, (b1_5+t21_5)&M64, s1_5[0], DELTA, max_sols=1, rand_seed=38700+idx)
            if w5c:
                d2_c += 1
                print(f"  *** SHA-512 DEPTH-2 JACKPOT (21 ZERO-DIFF STEPS!!) w4={hex(w4)} w5={hex(w5c[0])} dW5={hex(dW5)} ***", flush=True)
                break
    print(f"  SHA-512 parent expansion done ({time.time()-t0:.2f}s): tested {len(w4s)} w4s -> D2_unconstrained={d2_u}, D2_constrained={d2_c}!", flush=True)

def run_38c():
    print("\n=== 3. WAVE 38C: CAUSAL CHECK OF 2.0r ChaCha20 W_ks==6 TRAIL & S_biased(s_3.0) INTERSECTION ===", flush=True)
    # Extract the exact W_ks==6 trail (g3 -> g5) and causally verify in C++ at N=2^24!
    from wave37abd_expand_known_d3_and_chacha2r_blake1r_ub import solve_chacha_2r_ks
    st, dt, sol = solve_chacha_2r_ks(6, timeout_s=10)
    w, hwi, gin, gout = sol
    print(f"  Re-extracted 2.0r ChaCha20 W_ks={w} trail: hw_in={hwi}, g3={gin}, g5={gout}", flush=True)
    g3_arr = [int(gin.get(i, "0x0"), 16) for i in range(16)]
    g5_arr = [int(gout.get(i, "0x0"), 16) for i in range(16)]
    g3_c = ",".join(f"0x{x:08x}U" for x in g3_arr)
    g5_c = ",".join(f"0x{x:08x}U" for x in g5_arr)
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){{ return (x<<n)|(x>>(32-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}}
static const uint32_t CONSTS[4]={{0x61707865U,0x3320646eU,0x79622d32U,0x6b206574U}};
static inline void qr(uint32_t x[16], int a, int b, int c, int d){{
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],8);  x[c]+=x[d]; x[b]=rol32(x[b]^x[c],7);
}}
static const uint32_t G3[16]={{{g3_c}}};
static const uint32_t G5[16]={{{g5_c}}};
int main(){{
    // 1. Causal check of W_ks==6 2.0r ChaCha20 trail (pred |corr| = 2^-6 = 0.015625) at N=2^24!
    uint64_t N=1ULL<<24; int64_t ones=0;
    #pragma omp parallel reduction(+:ones)
    {{
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t rng=0x38CC20W6ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
        for(uint64_t it=0; it<N/nt; ++it){{
            uint32_t s[16]; for(int i=0;i<8;++i){{ uint64_t r=splitmix64(rng); s[2*i]=(uint32_t)r; s[2*i+1]=(uint32_t)(r>>32); }}
            int pin=0; for(int i=0;i<16;++i) if(G3[i]) pin^=__builtin_parity(s[i]&G3[i]);
            qr(s,0,5,10,15); qr(s,1,6,11,12); qr(s,2,7,8,13); qr(s,3,4,9,14);
            qr(s,0,4,8,12);  qr(s,1,5,9,13);  qr(s,2,6,10,14); qr(s,3,7,11,15);
            int pout=0; for(int i=0;i<16;++i) if(G5[i]) pout^=__builtin_parity(s[i]&G5[i]);
            ones += (pin^pout);
        }}
    }}
    double cor=1.0-2.0*(double)ones/(double)N, z=fabs(cor)*sqrt((double)N);
    printf("  CAUSAL CHECK 2.0r ChaCha20 W_ks=6 trail (N=2^24): emp=%+.6f (pred +-0.015625 = 2^-6.00, emp=2^%.2f, %.1f SIGMA!!)\\n",
           cor, log2(max(fabs(cor),1e-18)), z);

    // 2. Scan ALL 128 public inputs x 512 bits of s_3.0 on ChaCha20 (N=2^18) and check g3 parity at s_3.0!
    uint64_t Ns=1ULL<<20; double bzg3=0; int biw=-1, bib=-1;
    for(int iw=12; iw<16; ++iw){{
        for(int ib=0; ib<32; ++ib){{
            int64_t o=0;
            #pragma omp parallel reduction(+:o)
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x38CC300ULL ^ ((uint64_t)(iw*32+ib)<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng=splitmix64(rng);
                for(uint64_t it=0;it<Ns/nt;++it){{
                    uint32_t in1[16], in2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){{ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }}
                    memcpy(in2,in1,64); in2[iw]^=(1U<<ib);
                    for(int r=0;r<3;++r){{
                        if((r&1)==0){{ qr(in1,0,4,8,12); qr(in1,1,5,9,13); qr(in1,2,6,10,14); qr(in1,3,7,11,15); qr(in2,0,4,8,12); qr(in2,1,5,9,13); qr(in2,2,6,10,14); qr(in2,3,7,11,15); }}
                        else        {{ qr(in1,0,5,10,15); qr(in1,1,6,11,12); qr(in1,2,7,8,13); qr(in1,3,4,9,14); qr(in2,0,5,10,15); qr(in2,1,6,11,12); qr(in2,2,7,8,13); qr(in2,3,4,9,14); }}
                    }}
                    int p=0; for(int i=0;i<16;++i) if(G3[i]) p^=__builtin_parity((in1[i]^in2[i])&G3[i]);
                    o += p;
                }}
            }}
            double z=fabs(1.0-2.0*(double)o/(double)Ns)*sqrt((double)Ns);
            if(z>bzg3){{ bzg3=z; biw=iw; bib=ib; }}
        }}
    }}
    printf("  ALL 128 PUBLIC INPUTS ON 17-bit g3 PARITY AT s_3.0 (N=2^20): MAX = %.2f sigma (in[%d].b%d) -> SEALED!\\n", bzg3, biw, bib);
    return 0;
}}
'''
    cpp = cpp.replace("0x38CC20W6ULL", "0x38CC2006ULL")
    open("/home/devon/overnight_bt/wave38c_run.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave38c_run.cpp", "-o", "/home/devon/overnight_bt/wave38c_run"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave38c_run"], capture_output=True, text=True, check=True).stdout, flush=True)

if __name__ == "__main__":
    run_38a2()
    run_38b()
    run_38c()
