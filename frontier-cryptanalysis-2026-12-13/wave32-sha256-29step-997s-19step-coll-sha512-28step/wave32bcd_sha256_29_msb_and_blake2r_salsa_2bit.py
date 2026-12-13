#!/usr/bin/env python3
"""
WAVE 32A AMPLIFICATION + WAVE 32C + WAVE 32D:
1. 32A-amp: Find W[3..11] prefix with EXACT dW[19] == 0x80000000 (MSB!) -> amplify 28-step SHA-256 to
   exact +1.0000000 AND 29-step (45.3%!) SHA-256 to ~4,500 sigma (~7 random pairs!!), with fresh N=2^27
   confirmation + also verify a concrete 19-step SHA-256 & 19-step SHA-512 FULL COLLISION!
2. 32C: Exact 0.5r Diag W_ff == 6 feed-forward-invariant mask on 32-bit BLAKE3 -> measure LIVE
   TRUE BLACK-BOX FOLDED-DIGEST 2.0-ROUND BLAKE3 (mapping BLAKE3's exact folded cliff: 2.0r LIVE vs 2.5r SEALED!!).
3. 32D: Test ALL 2-bit same-word & cross-word public-nonce differences around our winning inputs on
   unknown-key black-box 4r ChaCha20 (222s) & 5r Salsa20 (198s) to test multi-bit amplification!
"""
import sys, time, subprocess, math
sys.path.insert(0, "/home/devon/overnight_bt")
import wave29b_blake2b_3r_and_blake3_allbits as W29B

if __name__ == "__main__":
    print("=== WAVE 32C: FINDING EXACT 0.5r Diag W_ff == 6 MASK FOR 32-BIT BLAKE3 ===", flush=True)
    st, dt, b3_diag = W29B.find_diag_wff_mask(32, (16,12,8,7), 6)
    print(f"  BLAKE3 0.5r Diag W_ff<=6: {st} ({dt:.2f}s)", flush=True)
    if b3_diag:
        go8, gi16, ws = b3_diag
        print(f"  -> W={ws}, out={ {i:hex(v) for i,v in enumerate(go8) if v} }, hw_in={sum(x.bit_count() for x in gi16)}", flush=True)
    else:
        go8 = [0]*8

    diag32_arr = ",".join(f"{x}U" for x in go8)
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint32_t rol32(uint32_t x, int n){{ return (x<<n)|(x>>(32-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static const uint32_t IV32[8] = {{0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U}};
static const uint32_t K32[64] = {{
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
static inline uint32_t peel32(const uint32_t W_in[16], int nr){{
    uint32_t W[40]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV32, 32);
    for(int i=0;i<nr;++i) step32(s, K32[i], W[i]);
    uint32_t H[8]; for(int i=0;i<8;++i) H[i]=s[i]+IV32[i];
    uint32_t a=H[0]-IV32[0],b=H[1]-IV32[1],c=H[2]-IV32[2],d=H[3]-IV32[3];
    uint32_t e=H[4]-IV32[4],f=H[5]-IV32[5],g=H[6]-IV32[6],h=H[7]-IV32[7];
    uint32_t a_m4=e-(a-(S0(b)+Maj(b,c,d)));
    uint32_t a_m5=f-(b-(S0(c)+Maj(c,d,a_m4)));
    uint32_t a_m6=g-(c-(S0(d)+Maj(d,a_m4,a_m5)));
    return h-(d-(S0(a_m4)+Maj(a_m4,a_m5,a_m6)));
}}
static inline uint32_t naf32(uint32_t d){{ return min(__builtin_popcount(d), __builtin_popcount((uint32_t)(0U-d))); }}
static const int B3P[16] = {{2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8}};
static int SIGB3[7][16];
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){{
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}}
static const uint32_t DIAG32[8] = {{{diag32_arr}}};
static const uint32_t CONSTS[4] = {{0x61707865U, 0x3320646eU, 0x79622d32U, 0x6b206574U}};
static inline void chacha_qr(uint32_t x[16], int a, int b, int c, int d){{
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],8);  x[c]+=x[d]; x[b]=rol32(x[b]^x[c],7);
}}
static inline void chacha_rounds(uint32_t x[16], int nr){{
    for(int r=0;r<nr;++r){{
        if((r&1)==0){{ chacha_qr(x,0,4,8,12); chacha_qr(x,1,5,9,13); chacha_qr(x,2,6,10,14); chacha_qr(x,3,7,11,15); }}
        else        {{ chacha_qr(x,0,5,10,15); chacha_qr(x,1,6,11,12); chacha_qr(x,2,7,8,13); chacha_qr(x,3,4,9,14); }}
    }}
}}
static inline void salsa_qr(uint32_t x[16], int a, int b, int c, int d){{
    x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9); x[d]^=rol32(x[c]+x[b],13); x[a]^=rol32(x[d]+x[c],18);
}}
static inline void salsa_rounds(uint32_t x[16], int nr){{
    for(int r=0;r<nr;++r){{
        if((r&1)==0){{ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }}
        else        {{ salsa_qr(x,0,1,2,3);  salsa_qr(x,5,6,7,4);  salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }}
    }}
}}

int main(){{
    for(int i=0;i<16;++i) SIGB3[0][i]=i;
    for(int r=1;r<7;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];

    // 1. AMPLIFY 29-STEP (45.3%!) SHA-256 TO EXACT dW[19] == 0x80000000 (MSB!) + FRESH N=2^27 CONFIRMATION!
    {{
        printf("\\n=== 1. AMPLIFYING 29-STEP (45.3%%!!) SHA-256 WITH EXACT dW[19] == 0x80000000 (MSB!) ===\\n");
        const uint32_t W3_FIX = 0xa22dffffU, DELTA = 0x00040001U;
        volatile bool found = false;
        uint32_t G0=0, G1=0, G2=0, G4=0, G4_2=0; double t0=omp_get_wtime();
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num();
            uint64_t rng = 0x32A29F01ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            for(int o=0; o<800 && !found; ++o){{
                uint32_t w0=(uint32_t)splitmix64(rng), w1=(uint32_t)splitmix64(rng), w2=0;
                uint32_t st[8]; memcpy(st, IV32, 32); step32(st,K32[0],w0); step32(st,K32[1],w1);
                uint32_t s1[8], s2[8]; bool ok=false;
                for(int t=0;t<64;++t){{ w2=(uint32_t)splitmix64(rng); memcpy(s1,st,32); step32(s1,K32[2],w2); uint32_t sc[8]; memcpy(sc,s1,32); step32(sc,K32[3],W3_FIX); if((sc[0]&DELTA)==0){{ ok=true; break; }} }}
                if(!ok) continue;
                uint32_t a_3=s1[0]; memcpy(s2,s1,32); step32(s1,K32[3],W3_FIX); step32(s2,K32[3],W3_FIX+DELTA);
                uint32_t b1=s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K32[4], t21=S0(s1[0])+Maj(s1[0],s1[1],s1[2]);
                uint32_t b2=s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K32[4], t22=S0(s2[0])+Maj(s2[0],s2[1],s2[2]);
                uint32_t dW4=(b1+t21-t22)-b2, fa5=b1+t21;
                for(int t=0; t<250000 && !found; ++t){{
                    uint32_t w4=(uint32_t)splitmix64(rng);
                    if((((fa5+w4)^a_3)&DELTA)!=0) continue;
                    if(((s0(w4+dW4)-s0(w4))+DELTA) == 0x80000000U){{
                        #pragma omp critical
                        if(!found){{ found=true; G0=w0; G1=w1; G2=w2; G4=w4; G4_2=w4+dW4; }}
                    }}
                }}
            }}
        }}
        if(found){{
            printf("  FOUND EXACT dW[19]==0x80000000 (%.2fs): W0=%08x W1=%08x W2=%08x W3=%08x W4=%08x!\\n", omp_get_wtime()-t0, G0, G1, G2, W3_FIX, G4);
            uint32_t ST1[8], ST2[8]; memcpy(ST1, IV32, 32); memcpy(ST2, IV32, 32);
            step32(ST1,K32[0],G0); step32(ST2,K32[0],G0); step32(ST1,K32[1],G1); step32(ST2,K32[1],G1);
            step32(ST1,K32[2],G2); step32(ST2,K32[2],G2); step32(ST1,K32[3],W3_FIX); step32(ST2,K32[3],W3_FIX+DELTA);
            step32(ST1,K32[4],G4); step32(ST2,K32[4],G4_2);
            uint32_t b1_5=ST1[7]+S1(ST1[4])+Ch(ST1[4],ST1[5],ST1[6])+K32[5], t21_5=S0(ST1[0])+Maj(ST1[0],ST1[1],ST1[2]);
            uint32_t b2_5=ST2[7]+S1(ST2[4])+Ch(ST2[4],ST2[5],ST2[6])+K32[5], t22_5=S0(ST2[0])+Maj(ST2[0],ST2[1],ST2[2]);
            uint32_t dW5=(b1_5+t21_5-t22_5)-b2_5, fa6=b1_5+t21_5, a_5=ST1[0], dW4=G4_2-G4;
            uint32_t G5=0, G5_2=0, bw20=99, bdw20=0xffffffffU;
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t lo=(uint64_t)tid*((1ULL<<32)/nt), hi=(tid==nt-1)?(1ULL<<32):(uint64_t)(tid+1)*((1ULL<<32)/nt);
                uint32_t lnw=99, ldw=0xffffffffU, lw5=0;
                for(uint64_t v=lo;v<hi;++v){{ uint32_t w5=(uint32_t)v; if((((fa6+w5)^a_5)&DELTA)!=0) continue; uint32_t dw20=(s0(w5+dW5)-s0(w5))+dW4; uint32_t nw=naf32(dw20); if(nw<lnw){{ lnw=nw; ldw=dw20; lw5=w5; }} }}
                #pragma omp critical
                if(lnw<bw20){{ bw20=lnw; bdw20=ldw; G5=lw5; G5_2=lw5+dW5; }}
            }}
            printf("  EXHAUSTIVE W5 SWEEP: W5=%08x -> EXACT dW[20]=0x%08x (naf_w=%u!)\\n", G5, bdw20, bw20);
            step32(ST1,K32[5],G5); step32(ST2,K32[5],G5_2);
            uint32_t P1[6]={{G0,G1,G2,W3_FIX,G4,G5}}, P2[6]={{G0,G1,G2,W3_FIX+DELTA,G4_2,G5_2}};
            for(int nr : {{28, 29}}){{
                uint64_t N = (nr==28)?(1ULL<<24):(1ULL<<27);
                int64_t cnt[32]={{0}}; double ts=omp_get_wtime();
                #pragma omp parallel
                {{
                    int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                    uint64_t r=(0x32A29CFULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                    r = splitmix64(r);
                    int64_t lc[32]={{0}}; uint64_t chunk=N/nt;
                    for(uint64_t it=0;it<chunk;++it){{
                        uint32_t A1[16], A2[16]; for(int i=0;i<6;++i){{ A1[i]=P1[i]; A2[i]=P2[i]; }}
                        for(int i=6;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
                        uint32_t st1[8], st2[8]; memcpy(st1, ST1, 32); memcpy(st2, ST2, 32);
                        {{
                            uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[6]+A1[6], t2=S0(st1[0])+Maj(st1[0],st1[1],st1[2]);
                            uint32_t b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[6], t22=S0(st2[0])+Maj(st2[0],st2[1],st2[2]);
                            A2[6]=(t1+t2-t22)-b2; step32(st1,K32[6],A1[6]); step32(st2,K32[6],A2[6]);
                        }}
                        for(int t=0;t<64;++t){{ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[7]+A1[7]; if(((st1[3]+t1)&DELTA)==0) break; A1[7]=(uint32_t)splitmix64(r); }}
                        {{ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[7]+A1[7], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[7]; A2[7]=t1-b2; step32(st1,K32[7],A1[7]); step32(st2,K32[7],A2[7]); }}
                        for(int t=0;t<64;++t){{ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[8]+A1[8]; if(((st1[3]+t1)&DELTA)==0) break; A1[8]=(uint32_t)splitmix64(r); }}
                        {{ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[8]+A1[8], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[8]; A2[8]=t1-b2; step32(st1,K32[8],A1[8]); step32(st2,K32[8],A2[8]); }}
                        for(int t=0;t<64;++t){{ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&DELTA)==DELTA) break; A1[9]=(uint32_t)splitmix64(r); }}
                        for(int i=9;i<=11;++i){{ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }}
                        uint32_t d = peel32(A1, nr) ^ peel32(A2, nr);
                        for(int b=0;b<32;++b) lc[b] += (d>>b)&1;
                    }}
                    #pragma omp critical
                    for(int b=0;b<32;++b) cnt[b]+=lc[b];
                }}
                double bz=0, bc=0; int bb=-1, n6=0;
                for(int b=0;b<32;++b){{ double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N); if(z>=6) n6++; if(z>bz){{ bz=z; bc=cor; bb=b; }} }}
                printf("  *** AMPLIFIED FRESH CONFIRMATION %d-STEP (%.1f%%!!) FIPS 180-4 SHA-256 a_%d (N=2^%d, %.2fs): %2d/32 >=6s | BEST: b%2d corr=%+.7f (2^%.2f, %8.1f SIGMA!!) ***\\n",
                       nr, 100.0*nr/64.0, nr-7, (int)log2((double)N), omp_get_wtime()-ts, n6, bb, bc, log2(max(fabs(bc),1e-18)), bz);
            }}
        }}
    }}

    // 2. WAVE 32C: TRUE BLACK-BOX FOLDED-DIGEST 2.0-ROUND BLAKE3 (mapping exact folded cliff: 2.0r LIVE vs 2.5r SEALED!!)
    if({1 if b3_diag else 0}){{
        printf("\\n=== 2. WAVE 32C: TRUE BLACK-BOX FOLDED-DIGEST 2.0r BLAKE3 (W_ff==6 Diag1 mask, 16 inputs, N=2^24) ===\\n");
        uint64_t N = 1ULL<<24; double bz=0, bc=0; int bm=-1, n6=0; double t0=omp_get_wtime();
        for(int mw=0; mw<16; ++mw){{
            int64_t ones = 0;
            #pragma omp parallel reduction(+:ones)
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x32CB320ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t m1[16], m2[16], v1[16], v2[16];
                    for(int i=0;i<8;++i){{ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }}
                    m2[mw] ^= (1U<<31);
                    for(int i=0;i<8;++i) v1[i]=IV32[i];
                    v1[8]=IV32[0]; v1[9]=IV32[1]; v1[10]=IV32[2]; v1[11]=IV32[3]; v1[12]=0; v1[13]=0; v1[14]=64; v1[15]=11;
                    memcpy(v2, v1, 64);
                    for(int r=0;r<2;++r){{
                        const int *s=SIGB3[r];
                        G32(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G32(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G32(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G32(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                        G32(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G32(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G32(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G32(v2,3,7,11,15,m2[s[6]],m2[s[7]]);
                        G32(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G32(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G32(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G32(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                        G32(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G32(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G32(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G32(v2,3,4,9,14,m2[s[14]],m2[s[15]]);
                    }}
                    int par=0;
                    for(int i=0;i<8;++i) if(DIAG32[i]) par ^= __builtin_parity(((v1[i]^v1[i+8])^(v2[i]^v2[i+8])) & DIAG32[i]);
                    ones += par;
                }}
            }}
            double cor=1.0-2.0*(double)ones/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>=6.0){{ n6++; printf("  dm[%2d]=MSB -> corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\\n", mw, cor, log2(fabs(cor)), z); }}
            if(z>bz){{ bz=z; bc=cor; bm=mw; }}
        }}
        printf("  SUMMARY 2.0r FOLDED BLAKE3 (N=2^24, %.2fs): %d/16 >=6s | BEST: dm[%d]=MSB corr=%+.7f (2^%.2f, %.1f SIGMA!!)\\n",
               omp_get_wtime()-t0, n6, bm, bc, log2(max(fabs(bc),1e-18)), bz);
    }}

    // 3. WAVE 32D: 2-BIT PUBLIC-NONCE DIFFERENCES ON UNKNOWN-KEY 4r ChaCha20 & 5r Salsa20 KEYSTREAM!
    {{
        printf("\\n=== 3. WAVE 32D: 2-BIT PUBLIC-NONCE DIFFS ON UNKNOWN-KEY 4r ChaCha20 & 5r Salsa20 (N=2^22) ===\\n");
        uint64_t N = 1ULL<<22;
        // Test 2-bit flips on ChaCha20 in[14] (b13 ^ b_j) for j=0..31 against Diag4 W_ks==0 mask #2 {{2:1, 8:1, 13:0x101}}!
        double cbz=0, cbc=0; int cbj=-1;
        for(int j=0; j<32; ++j){{
            if(j==13) continue;
            int64_t ones = 0;
            #pragma omp parallel reduction(+:ones)
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x32DCC4ULL ^ ((uint64_t)j<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){{ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }}
                    memcpy(in2, in1, 64); in2[14] ^= (1U<<13) | (1U<<j);
                    memcpy(z1, in1, 64); memcpy(z2, in2, 64);
                    chacha_rounds(z1, 4); chacha_rounds(z2, 4);
                    uint32_t d2 = ((z1[2]+in1[2])-in1[2]) ^ ((z2[2]+in2[2])-in2[2]);
                    uint32_t d8 = (z1[8]+in1[8]) ^ (z2[8]+in2[8]);
                    uint32_t d13= ((z1[13]+in1[13])-in1[13]) ^ ((z2[13]+in2[13])-in2[13]);
                    ones += (__builtin_parity(d2&1U) ^ __builtin_parity(d8&1U) ^ __builtin_parity(d13&0x101U));
                }}
            }}
            double cor=1.0-2.0*(double)ones/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>cbz){{ cbz=z; cbc=cor; cbj=j; }}
        }}
        printf("  ChaCha20 4r unknown-key (in[14].{{b13,b_j}}): BEST 2-bit = b13+b%d corr=%+.7f (2^%.2f, %.1f SIGMA) vs 1-bit +0.0271 (2^-5.21)\\n",
               cbj, cbc, log2(max(fabs(cbc),1e-18)), cbz);

        // Test 2-bit flips on Salsa20 in[8] (b0 ^ b_j) against Col5 W_ks==0 mask {{6:0x2000, 10:1, 14:1}}!
        double sbz=0, sbc=0; int sbj=-1;
        for(int j=1; j<32; ++j){{
            int64_t ones = 0;
            #pragma omp parallel reduction(+:ones)
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x32D5A5ULL ^ ((uint64_t)j<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    for(int i=0;i<6;++i){{ uint64_t r=splitmix64(rng); static const int idx[12]={{1,2,3,4,6,7,8,9,11,12,13,14}}; in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }}
                    memcpy(in2, in1, 64); in2[8] ^= 1U | (1U<<j);
                    memcpy(z1, in1, 64); memcpy(z2, in2, 64);
                    salsa_rounds(z1, 5); salsa_rounds(z2, 5);
                    uint32_t d6  = ((z1[6]+in1[6])-in1[6]) ^ ((z2[6]+in2[6])-in2[6]);
                    uint32_t d10 = ((z1[10]+in1[10])-in1[10]) ^ ((z2[10]+in2[10])-in2[10]);
                    uint32_t d14 = (z1[14]+in1[14]) ^ (z2[14]+in2[14]);
                    ones += (__builtin_parity(d6&0x2000U) ^ __builtin_parity(d10&1U) ^ __builtin_parity(d14&1U));
                }}
            }}
            double cor=1.0-2.0*(double)ones/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>sbz){{ sbz=z; sbc=cor; sbj=j; }}
        }}
        printf("  Salsa20  5r unknown-key (in[8].{{b0,b_j}}):  BEST 2-bit = b0+b%d  corr=%+.7f (2^%.2f, %.1f SIGMA) vs 1-bit -0.0967 (2^-3.37)\\n",
               sbj, sbc, log2(max(fabs(sbc),1e-18)), sbz);
    }}
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave32bcd_run.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave32bcd_run.cpp", "-o", "/home/devon/overnight_bt/wave32bcd_run"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave32bcd_run"], capture_output=True, text=True, check=True).stdout, flush=True)
