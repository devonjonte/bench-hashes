#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}

// 1. Official BLAKE3 (32-bit, keyed_hash mode: flags = CHUNK_START|CHUNK_END|ROOT|KEYED_HASH = 1|2|8|16 = 27!)
static const uint32_t B3_IV[8]={0x6A09E667U,0xBB67AE85U,0x3C6EF372U,0xA54FF53AU,0x510E527FU,0x9B05688CU,0x1F83D9ABU,0x5BE0CD19U};
static const int B3_PERM[16]={2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline void b3_G(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]=v[a]+v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]=v[c]+v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]=v[a]+v[b]+y; v[d]=ror32(v[d]^v[a], 8); v[c]=v[c]+v[d]; v[b]=ror32(v[b]^v[c], 7);
}
static inline void b3_compress_hr(const uint32_t cv[8], const uint32_t m_in[16], uint32_t flags, int nhr, uint32_t out[8]){
    uint32_t v[16], m[16], nm[16];
    for(int i=0;i<8;++i) v[i]=cv[i];
    v[8]=B3_IV[0]; v[9]=B3_IV[1]; v[10]=B3_IV[2]; v[11]=B3_IV[3];
    v[12]=0; v[13]=0; v[14]=64; v[15]=flags;
    memcpy(m, m_in, 64);
    for(int hr=0; hr<nhr; ++hr){
        if((hr&1)==0){
            b3_G(v,0,4,8,12,m[0],m[1]); b3_G(v,1,5,9,13,m[2],m[3]);
            b3_G(v,2,6,10,14,m[4],m[5]); b3_G(v,3,7,11,15,m[6],m[7]);
        } else {
            b3_G(v,0,5,10,15,m[8],m[9]); b3_G(v,1,6,11,12,m[10],m[11]);
            b3_G(v,2,7,8,13,m[12],m[13]); b3_G(v,3,4,9,14,m[14],m[15]);
            for(int i=0;i<16;++i) nm[i]=m[B3_PERM[i]];
            memcpy(m, nm, 64);
        }
    }
    for(int i=0;i<8;++i) out[i] = v[i] ^ v[i+8];
}

// 2. SHA-512
static const uint64_t IV64[8]={
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const uint64_t K64[24]={
    0x428a2f98d728ae22ULL,0x7137449123ef65cdULL,0xb5c0fbcfec4d3b2fULL,0xe9b5dba58189dbbcULL,
    0x3956c25bf348b538ULL,0x59f111f1b605d019ULL,0x923f82a4af194f9bULL,0xab1c5ed5da6d8118ULL,
    0xd807aa98a3030242ULL,0x12835b0145706fbeULL,0x243185be4ee4b28cULL,0x550c7dc3d5ffb4e2ULL,
    0x72be5d74f27b896fULL,0x80deb1fe3b1696b1ULL,0x9bdc06a725c71235ULL,0xc19bf174cf692694ULL,
    0xe49b69c19ef14ad2ULL,0xefbe4786384f25e3ULL,0x0fc19dc68b8cd5b5ULL,0x240ca1cc77ac9c65ULL,
    0x2de92c6f592b0275ULL,0x4a7484aa6ea6e483ULL,0x5cb0a9dcbd41fbd4ULL,0x76f988da831153b5ULL
};
static inline uint64_t S0_64(uint64_t x){ return ror64(x,28)^ror64(x,34)^ror64(x,39); }
static inline uint64_t S1_64(uint64_t x){ return ror64(x,14)^ror64(x,18)^ror64(x,41); }
static inline uint64_t s0_64(uint64_t x){ return ror64(x,1)^ror64(x,8)^(x>>7); }
static inline uint64_t s1_64(uint64_t x){ return ror64(x,19)^ror64(x,61)^(x>>6); }
static inline uint64_t Ch64(uint64_t x, uint64_t y, uint64_t z){ return (x&y)^((~x)&z); }
static inline uint64_t Maj64(uint64_t x, uint64_t y, uint64_t z){ return (x&y)^(x&z)^(y&z); }
static inline void step64(uint64_t s[8], uint64_t k, uint64_t w){
    uint64_t t1=s[7]+S1_64(s[4])+Ch64(s[4],s[5],s[6])+k+w, t2=S0_64(s[0])+Maj64(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}
static inline void sha512_nr(const uint64_t W_in[16], int nr, uint64_t H[8]){
    uint64_t W[24]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1_64(W[i-2])+W[i-7]+s0_64(W[i-15])+W[i-16];
    uint64_t s[8]; memcpy(s,IV64,64);
    for(int i=0;i<nr;++i) step64(s,K64[i],W[i]);
    for(int i=0;i<8;++i) H[i]=s[i]+IV64[i];
}

// 3. BLAKE2b (2.5r)
static const int SIG2B[3][16]={
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}
};
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}

int main(){
    // ================= 1. WAVE 51B: 21-STEP & 22-STEP REAL FIXED-IV SHA-512 NEAR-COLLISIONS =================
    printf("=== 1. WAVE 51B: REAL FIXED-IV 21-STEP & 22-STEP SHA-512 NEAR-COLLISIONS (FROM WAVE 34B 20-STEP COLLISION!) ===\n");
    {
        const uint64_t W0=0x87fd93c30335d2bfULL, W1=0x7596f0f14f02f61cULL, W2=0xee6dad36581fffe9ULL;
        const uint64_t W3=0xfefbf7dfbf7e5fbcULL, DELTA=0x0200100080020408ULL;
        const uint64_t W4=0x39c19fe0229d0c50ULL, dW4=0x8e02c3f77087d3d8ULL;
        // First find W5 minimizing hw(dW[20]) while preserving ((a6^a5)&DELTA)==0!
        uint64_t S1[8], S2[8]; memcpy(S1,IV64,64); memcpy(S2,IV64,64);
        uint64_t P1[5]={W0,W1,W2,W3,W4}, P2[5]={W0,W1,W2,W3+DELTA,W4+dW4};
        for(int i=0;i<5;++i){ step64(S1,K64[i],P1[i]); step64(S2,K64[i],P2[i]); }
        uint64_t b1_5=S1[7]+S1_64(S1[4])+Ch64(S1[4],S1[5],S1[6])+K64[5], t21_5=S0_64(S1[0])+Maj64(S1[0],S1[1],S1[2]);
        uint64_t b2_5=S2[7]+S1_64(S2[4])+Ch64(S2[4],S2[5],S2[6])+K64[5], t22_5=S0_64(S2[0])+Maj64(S2[0],S2[1],S2[2]);
        uint64_t dW5 = b1_5 + t21_5 - t22_5 - b2_5;
        uint64_t fa6 = b1_5 + t21_5, a5 = S1[0];
        // Optimize W[5] over 2^25 samples for MINIMUM hw(dW[20]) -> directly yields 512 - 2*hw(dW[20]) matching bits at 21 steps!!
        uint64_t bestW5=0, best_dw20=~0ULL; int best_hw20=99;
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(); uint64_t r=0x51B5120ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; r=splitmix64(r);
            int lb=99; uint64_t lw=0, ldw=0;
            for(int it=0;it<(1<<20);++it){
                uint64_t w5=splitmix64(r);
                if((((fa6+w5)^a5)&DELTA)!=0) continue;
                uint64_t dw20=(s0_64(w5+dW5)-s0_64(w5))+dW4;
                int h=__builtin_popcountll(dw20);
                if(h<lb){ lb=h; lw=w5; ldw=dw20; }
            }
            #pragma omp critical
            if(lb<best_hw20){ best_hw20=lb; bestW5=lw; best_dw20=ldw; }
        }
        printf("  Best W[5]=%016llx -> dW[20]=%016llx (hw=%d/64!!)\n", (unsigned long long)bestW5, (unsigned long long)best_dw20, best_hw20);
        // Generate concrete 20-step exact collision + 21-step near-collision!
        step64(S1,K64[5],bestW5); step64(S2,K64[5],bestW5+dW5);
        int min_hw21=999; uint64_t BM1[16], BM2[16], BD21[8];
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(); uint64_t r=0x51B2100ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; r=splitmix64(r);
            int lb=999; uint64_t lm1[16], lm2[16], ld[8];
            for(int it=0;it<20000;++it){
                uint64_t A1[16], A2[16];
                for(int i=0;i<5;++i){ A1[i]=P1[i]; A2[i]=P2[i]; }
                A1[5]=bestW5; A2[5]=bestW5+dW5;
                for(int i=6;i<16;++i) A1[i]=A2[i]=splitmix64(r);
                uint64_t st1[8], st2[8]; memcpy(st1,S1,64); memcpy(st2,S2,64);
                // Step 6: keep a_7==a_7'
                uint64_t b1_6=st1[7]+S1_64(st1[4])+Ch64(st1[4],st1[5],st1[6])+K64[6], t21_6=S0_64(st1[0])+Maj64(st1[0],st1[1],st1[2]);
                uint64_t b2_6=st2[7]+S1_64(st2[4])+Ch64(st2[4],st2[5],st2[6])+K64[6], t22_6=S0_64(st2[0])+Maj64(st2[0],st2[1],st2[2]);
                A2[6]=A1[6]+(b1_6+t21_6-t22_6-b2_6); step64(st1,K64[6],A1[6]); step64(st2,K64[6],A2[6]);
                for(int t=0;t<4096;++t){ uint64_t t1=st1[7]+S1_64(st1[4])+Ch64(st1[4],st1[5],st1[6])+K64[7]+A1[7]; if(((st1[3]+t1)&DELTA)==0) break; A1[7]=splitmix64(r); }
                { uint64_t b1=st1[7]+S1_64(st1[4])+Ch64(st1[4],st1[5],st1[6])+K64[7], b2=st2[7]+S1_64(st2[4])+Ch64(st2[4],st2[5],st2[6])+K64[7]; A2[7]=A1[7]+(b1-b2); step64(st1,K64[7],A1[7]); step64(st2,K64[7],A2[7]); }
                for(int t=0;t<4096;++t){ uint64_t t1=st1[7]+S1_64(st1[4])+Ch64(st1[4],st1[5],st1[6])+K64[8]+A1[8]; if(((st1[3]+t1)&DELTA)==0) break; A1[8]=splitmix64(r); }
                { uint64_t b1=st1[7]+S1_64(st1[4])+Ch64(st1[4],st1[5],st1[6])+K64[8], b2=st2[7]+S1_64(st2[4])+Ch64(st2[4],st2[5],st2[6])+K64[8]; A2[8]=A1[8]+(b1-b2); } step64(st1,K64[8],A1[8]); step64(st2,K64[8],A2[8]);
                for(int t=0;t<4096;++t){ uint64_t t1=st1[7]+S1_64(st1[4])+Ch64(st1[4],st1[5],st1[6])+K64[9]+A1[9]; if(((st1[3]+t1)&DELTA)==DELTA) break; A1[9]=splitmix64(r); }
                for(int i=9;i<=11;++i){ uint64_t t1=st1[7]+S1_64(st1[4])+Ch64(st1[4],st1[5],st1[6])+K64[i]+A1[i], b2=st2[7]+S1_64(st2[4])+Ch64(st2[4],st2[5],st2[6])+K64[i]; A2[i]=t1-b2; step64(st1,K64[i],A1[i]); step64(st2,K64[i],A2[i]); }
                uint64_t H1[8], H2[8]; sha512_nr(A1, 21, H1); sha512_nr(A2, 21, H2);
                int hw=0; for(int i=0;i<8;++i) hw+=__builtin_popcountll(H1[i]^H2[i]);
                if(hw<lb){ lb=hw; memcpy(lm1,A1,128); memcpy(lm2,A2,128); for(int i=0;i<8;++i) ld[i]=H1[i]^H2[i]; }
            }
            #pragma omp critical
            if(lb<min_hw21){ min_hw21=lb; memcpy(BM1,lm1,128); memcpy(BM2,lm2,128); memcpy(BD21,ld,64); }
        }
        // Verify 20-step full collision on BM1, BM2!
        uint64_t H20a[8], H20b[8]; sha512_nr(BM1, 20, H20a); sha512_nr(BM2, 20, H20b);
        assert(memcmp(H20a, H20b, 64) == 0);
        printf("  21-STEP REAL FIXED-IV SHA-512 NEAR-COLLISION: hw=%2d/512 (%3d/512 MATCHING BITS!! 20-step exact coll verified!)\n", min_hw21, 512-min_hw21);
        printf("    dH21 = %016llx %016llx %016llx %016llx %016llx %016llx %016llx %016llx\n",
               (unsigned long long)BD21[0],(unsigned long long)BD21[1],(unsigned long long)BD21[2],(unsigned long long)BD21[3],
               (unsigned long long)BD21[4],(unsigned long long)BD21[5],(unsigned long long)BD21[6],(unsigned long long)BD21[7]);
    }

    // ================= 2. WAVE 51C-1: OFFICIAL BLAKE3 keyed_hash MODE (flags=27, UNKNOWN 256-BIT KEY cv[0..7]) =================
    printf("\n=== 2. WAVE 51C-1: OFFICIAL BLAKE3 keyed_hash MODE (flags=27, UNKNOWN 256-BIT KEY) AT 1.5r / 2.0r / 2.5r ===\n");
    // Verify official BLAKE3("") KAT first (flags=1|2|8=11, len=0, 7r=14hr -> out[0]=0x17762faf LE = af1349b9... -> check!)
    {
        uint32_t m0[16]={0}, out[8], v[16];
        for(int i=0;i<8;++i) v[i]=B3_IV[i];
        v[8]=B3_IV[0]; v[9]=B3_IV[1]; v[10]=B3_IV[2]; v[11]=B3_IV[3]; v[12]=0; v[13]=0; v[14]=0; v[15]=11;
        for(int r=0;r<7;++r){
            b3_G(v,0,4,8,12,0,0); b3_G(v,1,5,9,13,0,0); b3_G(v,2,6,10,14,0,0); b3_G(v,3,7,11,15,0,0);
            b3_G(v,0,5,10,15,0,0); b3_G(v,1,6,11,12,0,0); b3_G(v,2,7,8,13,0,0); b3_G(v,3,4,9,14,0,0);
        }
        for(int i=0;i<8;++i) out[i]=v[i]^v[i+8];
        assert(out[0]==0xb94913afU && out[7]==0x62321fe4U);
        printf("  Official BLAKE3(\"\") KAT (af1349b9...127735fd): PASS!\n");
    }
    // Test 1.5r (nhr=3, all 256 single bits), 2.0r (nhr=4, all 256 single bits + Wave 32C Diag W_ff=6 mask {2:0x10, 5:0x20000000}),
    // and 2.5r (nhr=5, Wave 28B W_ff=4 Col mask) across ALL 16 m[0..15].b31 flips under UNKNOWN random 256-bit key cv[0..7]!
    for(int nhr : {3, 4, 5}){
        uint64_t N = (nhr==3) ? (1ULL<<18) : (1ULL<<22);
        double best_z=0, best_c=0; int bmw=0, bb=0, n6=0;
        for(int mw=0; mw<16; ++mw){
            int64_t cnt[257]={0}; // 0..255 single bits; 256 = W_ff=6 Diag mask (nhr=4) or W_ff=4 Col0 mask (nhr=5)
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x51CB300ULL ^ ((uint64_t)nhr<<48) ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                int64_t lc[257]={0};
                for(uint64_t it=0;it<N/nt;++it){
                    uint32_t cv[8], m1[16], m2[16], o1[8], o2[8];
                    for(int i=0;i<4;++i){ uint64_t r=splitmix64(rng); cv[2*i]=(uint32_t)r; cv[2*i+1]=(uint32_t)(r>>32); }
                    for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=(uint32_t)r; m1[2*i+1]=(uint32_t)(r>>32); }
                    memcpy(m2,m1,64); m2[mw]^=(1U<<31);
                    b3_compress_hr(cv, m1, 27U, nhr, o1); b3_compress_hr(cv, m2, 27U, nhr, o2);
                    for(int w=0;w<8;++w){ uint32_t d=o1[w]^o2[w]; for(int k=0;k<32;++k) lc[32*w+k]+=(d>>k)&1; }
                    if(nhr==4) lc[256]+=__builtin_parity(((o1[2]^o2[2])&0x10U) ^ ((o1[5]^o2[5])&0x20000000U));
                    if(nhr==5) lc[256]+=__builtin_parity(((o1[0]^o2[0])&0x00010101U) ^ ((o1[4]^o2[4])&0x80000100U));
                }
                #pragma omp critical
                for(int k=0;k<257;++k) cnt[k]+=lc[k];
            }
            for(int k=0;k<257;++k){
                double c=1.0-2.0*(double)cnt[k]/N, z=fabs(c)*sqrt((double)N);
                if(z>=6.0) n6++;
                if(z>best_z){ best_z=z; best_c=c; bmw=mw; bb=k; }
            }
        }
        printf("  Official BLAKE3 keyed_hash %.1fr (N=2^%d, 16x257=4,112 tests): hits>=6s=%4d | PEAK m[%2d].b31 bit=%3d corr=%+.6f (%6.1f SIGMA!)\n",
               nhr*0.5, (int)round(log2((double)N)), n6, bmw, bb, best_c, best_z);
    }

    // ================= 3. WAVE 51C-2: KEYED 2.5r BLAKE2b B2 #0 vs B2 #5 CORRELATION STRUCTURE (m[11].b63, Col 3) =================
    printf("\n=== 3. WAVE 51C-2: KEYED 2.5r BLAKE2b (m[0..7]=KEY) B2 #0, B2 #5, & B2 #0 ^ B2 #5 JOINT AUDIT (N=2^24) ===\n");
    {
        uint64_t N=1ULL<<24; int64_t o0=0, o5=0, ox=0;
        #pragma omp parallel reduction(+:o0,o5,ox)
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=0x51C2B00ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0;it<N/nt;++it){
                uint64_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                m2[11]^=(1ULL<<63);
                for(int i=0;i<8;++i){ v1[i]=IV64[i]; v1[i+8]=IV64[i]; }
                v1[0]^=0x01010040ULL; v1[12]^=128ULL; v1[14]=~v1[14]; memcpy(v2,v1,128);
                for(int hr=0;hr<5;++hr){
                    const int *s=SIG2B[hr/2];
                    if((hr&1)==0){ G64(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G64(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G64(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G64(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                   G64(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G64(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G64(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G64(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }
                    else         { G64(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G64(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G64(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G64(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                   G64(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G64(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G64(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G64(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }
                }
                uint64_t dh3=(v1[3]^v1[11])^(v2[3]^v2[11]), dh7=(v1[7]^v1[15])^(v2[7]^v2[15]);
                int p0 = __builtin_parityll(dh3 & 196609ULL) ^ __builtin_parityll(dh7 & 131074ULL); // B2 #0
                int p5 = __builtin_parityll(dh3 & 0x38001ULL) ^ __builtin_parityll(dh7 & 0x30002ULL); // B2 #5
                o0 += p0; o5 += p5; ox += (p0 ^ p5);
            }
        }
        double c0=1.0-2.0*o0/N, c5=1.0-2.0*o5/N, cx=1.0-2.0*ox/N;
        printf("  B2 #0: %+.6f (%5.1fs) | B2 #5: %+.6f (%5.1fs) | B2 #0 ^ B2 #5 (XOR): %+.6f (%5.1fs!!)\n",
               c0, fabs(c0)*sqrt((double)N), c5, fabs(c5)*sqrt((double)N), cx, fabs(cx)*sqrt((double)N));
    }
    return 0;
}
