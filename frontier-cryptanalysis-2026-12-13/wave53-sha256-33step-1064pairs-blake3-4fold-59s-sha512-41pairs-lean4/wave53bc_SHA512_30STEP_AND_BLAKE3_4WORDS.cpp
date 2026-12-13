#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
// SHA-512
static const uint64_t IV64[8]={
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const uint64_t K64[36]={
    0x428a2f98d728ae22ULL,0x7137449123ef65cdULL,0xb5c0fbcfec4d3b2fULL,0xe9b5dba58189dbbcULL,
    0x3956c25bf348b538ULL,0x59f111f1b605d019ULL,0x923f82a4af194f9bULL,0xab1c5ed5da6d8118ULL,
    0xd807aa98a3030242ULL,0x12835b0145706fbeULL,0x243185be4ee4b28cULL,0x550c7dc3d5ffb4e2ULL,
    0x72be5d74f27b896fULL,0x80deb1fe3b1696b1ULL,0x9bdc06a725c71235ULL,0xc19bf174cf692694ULL,
    0xe49b69c19ef14ad2ULL,0xefbe4786384f25e3ULL,0x0fc19dc68b8cd5b5ULL,0x240ca1cc77ac9c65ULL,
    0x2de92c6f592b0275ULL,0x4a7484aa6ea6e483ULL,0x5cb0a9dcbd41fbd4ULL,0x76f988da831153b5ULL,
    0x983e5152ee66dfabULL,0xa831c66d2db43210ULL,0xb00327c898fb213fULL,0xbf597fc7beef0ee4ULL,
    0xc6e00bf33da88fc2ULL,0xd5a79147930aa725ULL,0x06ca6351e003826fULL,0x142929670a0e6e70ULL,
    0x27b70a8546d22ffcULL,0x2e1b21385c26c926ULL,0x4d2c6dfc5ac42aedULL,0x53380d139d95b3dfULL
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
    uint64_t W[36]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1_64(W[i-2])+W[i-7]+s0_64(W[i-15])+W[i-16];
    uint64_t s[8]; memcpy(s,IV64,64);
    for(int i=0;i<nr;++i) step64(s,K64[i],W[i]);
    for(int i=0;i<8;++i) H[i]=s[i]+IV64[i];
}
static inline uint64_t peel64_m7(const uint64_t H[8]){
    uint64_t a=H[0]-IV64[0],b=H[1]-IV64[1],c=H[2]-IV64[2],d=H[3]-IV64[3];
    uint64_t e=H[4]-IV64[4],f=H[5]-IV64[5],g=H[6]-IV64[6],h=H[7]-IV64[7];
    uint64_t a_m4=e-(a-(S0_64(b)+Maj64(b,c,d)));
    uint64_t a_m5=f-(b-(S0_64(c)+Maj64(c,d,a_m4)));
    uint64_t a_m6=g-(c-(S0_64(d)+Maj64(d,a_m4,a_m5)));
    return h-(d-(S0_64(a_m4)+Maj64(a_m4,a_m5,a_m6)));
}
static inline int naf64(uint64_t x){
    int w=0;
    while(x){ if(x&1){ int z=2-(int)(x&3); x=(uint64_t)((int64_t)x-z); w++; } x>>=1; }
    return w;
}
// BLAKE3
static const uint32_t B3_IV[8]={0x6A09E667U,0xBB67AE85U,0x3C6EF372U,0xA54FF53AU,0x510E527FU,0x9B05688CU,0x1F83D9ABU,0x5BE0CD19U};
static const int B3_PERM[16]={2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline void b3_G(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]=v[a]+v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]=v[c]+v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]=v[a]+v[b]+y; v[d]=ror32(v[d]^v[a], 8); v[c]=v[c]+v[d]; v[b]=ror32(v[b]^v[c], 7);
}
static inline void b3_2r(const uint32_t cv[8], const uint32_t m_in[16], uint32_t flags, uint32_t out[8]){
    uint32_t v[16], m[16], nm[16];
    for(int i=0;i<8;++i) v[i]=cv[i];
    v[8]=B3_IV[0]; v[9]=B3_IV[1]; v[10]=B3_IV[2]; v[11]=B3_IV[3];
    v[12]=0; v[13]=0; v[14]=64; v[15]=flags;
    memcpy(m, m_in, 64);
    for(int r=0; r<2; ++r){
        b3_G(v,0,4,8,12,m[0],m[1]); b3_G(v,1,5,9,13,m[2],m[3]);
        b3_G(v,2,6,10,14,m[4],m[5]); b3_G(v,3,7,11,15,m[6],m[7]);
        b3_G(v,0,5,10,15,m[8],m[9]); b3_G(v,1,6,11,12,m[10],m[11]);
        b3_G(v,2,7,8,13,m[12],m[13]); b3_G(v,3,4,9,14,m[14],m[15]);
        for(int i=0;i<16;++i) nm[i]=m[B3_PERM[i]];
        memcpy(m, nm, 64);
    }
    for(int i=0;i<8;++i) out[i] = v[i] ^ v[i+8];
}

int main(){
    // ================= 1. WAVE 53B: ALL 4 COLUMN-SKIPPING WORDS (m[8], m[9], m[11], m[15]) ON 2.0r OFFICIAL BLAKE3! =================
    printf("=== 1. WAVE 53B: ALL 4 COLUMN-SKIPPING WORDS (m[8], m[9], m[11], m[15]) ON 2.0r OFFICIAL BLAKE3 (N=2^24) ===\n");
    for(int mw : {8, 9, 11, 15, 10, 12, 13, 14}){
        uint64_t N=1ULL<<24; int64_t cnt[256]={0};
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x53BB320ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int64_t lc[256]={0};
            for(uint64_t it=0;it<N/nt;++it){
                uint32_t m1[16], m2[16], o1[8], o2[8];
                for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=(uint32_t)r; m1[2*i+1]=(uint32_t)(r>>32); }
                memcpy(m2,m1,64); m2[mw]^=(1U<<31);
                b3_2r(B3_IV, m1, 11U, o1); b3_2r(B3_IV, m2, 11U, o2);
                for(int w=0;w<8;++w){ uint32_t d=o1[w]^o2[w]; for(int k=0;k<32;++k) lc[32*w+k]+=(d>>k)&1; }
            }
            #pragma omp critical
            for(int k=0;k<256;++k) cnt[k]+=lc[k];
        }
        double bz=0, bc=0; int bk=0, n6=0;
        for(int k=0;k<256;++k){ double c=1.0-2.0*(double)cnt[k]/N, z=fabs(c)*sqrt((double)N); if(z>=6.0) n6++; if(z>bz){ bz=z; bc=c; bk=k; } }
        printf("  2.0r BLAKE3 m[%2d].b31 (N=2^24): bits>=6s=%3d/256 | PEAK out[%d].b%02d = %+.6f (2^%.2f, %6.1f SIGMA!!)\n",
               mw, n6, bk/32, bk%32, bc, log2(max(fabs(bc),1e-18)), bz);
        fflush(stdout);
    }

    // ================= 2. WAVE 53C: LIVE 30/80-STEP (37.5%!!) REAL FIXED-IV SHA-512 HUNT VIA W[12..15] CONDITIONING! =================
    printf("\n=== 2. WAVE 53C: HUNTING LIVE 30/80-STEP (37.5%%!!) REAL FIXED-IV SHA-512 VIA W[12..15] CONDITIONING! ===\n");
    {
        // Causal check peel64_m7(H_30) == a_23!
        { uint64_t W[16]={0x6162638000000000ULL,0,0,0,0,0,0,0,0,0,0,0,0,0,0,24}, H30[8], H23[8];
          sha512_nr(W, 30, H30); sha512_nr(W, 23, H23); assert(peel64_m7(H30) == (H23[0]-IV64[0])); }

        const uint64_t W0=0x87fd93c30335d2bfULL, W1=0x7596f0f14f02f61cULL, W2=0xee6dad36581fffe9ULL;
        const uint64_t W3=0xfefbf7dfbf7e5fbcULL, DELTA=0x0200100080020408ULL;
        const uint64_t W4=0x39c19fe0229d0c50ULL, dW4=0x8e02c3f77087d3d8ULL;
        uint64_t S1[8], S2[8]; memcpy(S1,IV64,64); memcpy(S2,IV64,64);
        uint64_t P1[12]={W0,W1,W2,W3,W4}, P2[12]={W0,W1,W2,W3+DELTA,W4+dW4};
        for(int i=0;i<5;++i){ step64(S1,K64[i],P1[i]); step64(S2,K64[i],P2[i]); }
        uint64_t b1_5=S1[7]+S1_64(S1[4])+Ch64(S1[4],S1[5],S1[6])+K64[5], t21_5=S0_64(S1[0])+Maj64(S1[0],S1[1],S1[2]);
        uint64_t b2_5=S2[7]+S1_64(S2[4])+Ch64(S2[4],S2[5],S2[6])+K64[5], t22_5=S0_64(S2[0])+Maj64(S2[0],S2[1],S2[2]);
        uint64_t dW5 = b1_5 + t21_5 - t22_5 - b2_5;
        uint64_t fa6 = b1_5 + t21_5, a5 = S1[0];
        // Optimize W[5] for MINIMUM NAF weight of dW[20] (2^26 samples -> < 0.5s!)
        uint64_t bestW5=0, best_dw20=~0ULL; int best_n20=99;
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(); uint64_t r=0x53C5120ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; r=splitmix64(r);
            int lb=99; uint64_t lw=0, ldw=0;
            for(int it=0;it<(1<<20);++it){
                uint64_t w5=splitmix64(r);
                if((((fa6+w5)^a5)&DELTA)!=0) continue;
                uint64_t dw20=(s0_64(w5+dW5)-s0_64(w5))+dW4;
                int nw=naf64(dw20);
                if(nw<lb){ lb=nw; lw=w5; ldw=dw20; }
            }
            #pragma omp critical
            if(lb<best_n20){ best_n20=lb; bestW5=lw; best_dw20=ldw; }
        }
        P1[5]=bestW5; P2[5]=bestW5+dW5;
        step64(S1,K64[5],P1[5]); step64(S2,K64[5],P2[5]);
        // Fix ONE valid prefix P1[6..11], P2[6..11] ONCE so s_12 == 0 identically (leaves 256 bits W[12..15] 100% FREE!)
        uint64_t r0=0x53C1200ULL;
        for(int i=6;i<12;++i) P1[i]=P2[i]=splitmix64(r0);
        {
            uint64_t t1=S1[7]+S1_64(S1[4])+Ch64(S1[4],S1[5],S1[6])+K64[6]+P1[6], t2=S0_64(S1[0])+Maj64(S1[0],S1[1],S1[2]);
            uint64_t b2=S2[7]+S1_64(S2[4])+Ch64(S2[4],S2[5],S2[6])+K64[6], t22=S0_64(S2[0])+Maj64(S2[0],S2[1],S2[2]);
            P2[6]=(t1+t2-t22)-b2; step64(S1,K64[6],P1[6]); step64(S2,K64[6],P2[6]);
        }
        for(int t=0;t<4096;++t){ uint64_t t1=S1[7]+S1_64(S1[4])+Ch64(S1[4],S1[5],S1[6])+K64[7]+P1[7]; if(((S1[3]+t1)&DELTA)==0) break; P1[7]=splitmix64(r0); }
        { uint64_t t1=S1[7]+S1_64(S1[4])+Ch64(S1[4],S1[5],S1[6])+K64[7]+P1[7], b2=S2[7]+S1_64(S2[4])+Ch64(S2[4],S2[5],S2[6])+K64[7]; P2[7]=t1-b2; step64(S1,K64[7],P1[7]); step64(S2,K64[7],P2[7]); }
        for(int t=0;t<4096;++t){ uint64_t t1=S1[7]+S1_64(S1[4])+Ch64(S1[4],S1[5],S1[6])+K64[8]+P1[8]; if(((S1[3]+t1)&DELTA)==0) break; P1[8]=splitmix64(r0); }
        { uint64_t t1=S1[7]+S1_64(S1[4])+Ch64(S1[4],S1[5],S1[6])+K64[8]+P1[8], b2=S2[7]+S1_64(S2[4])+Ch64(S2[4],S2[5],S2[6])+K64[8]; P2[8]=t1-b2; step64(S1,K64[8],P1[8]); step64(S2,K64[8],P2[8]); }
        for(int t=0;t<4096;++t){ uint64_t t1=S1[7]+S1_64(S1[4])+Ch64(S1[4],S1[5],S1[6])+K64[9]+P1[9]; if(((S1[3]+t1)&DELTA)==DELTA) break; P1[9]=splitmix64(r0); }
        for(int i=9;i<=11;++i){ uint64_t t1=S1[7]+S1_64(S1[4])+Ch64(S1[4],S1[5],S1[6])+K64[i]+P1[i], b2=S2[7]+S1_64(S2[4])+Ch64(S2[4],S2[5],S2[6])+K64[i]; P2[i]=t1-b2; step64(S1,K64[i],P1[i]); step64(S2,K64[i],P2[i]); }
        assert(memcmp(S1,S2,64)==0);
        printf("  SHA-512 best W[5]=%016llx -> dW[20]=%016llx (naf64=%d!!)\n", (unsigned long long)bestW5, (unsigned long long)best_dw20, best_n20);

        // Compare mode 0 (unconditioned W[12..15]) vs mode 1 (W[12..15] conditioned for low hw(da21)+hw(de21) <= 18, keeping >=2^246 valid pairs!) at 29 & 30 STEPS!
        // Wait: check what dW[20] is! If best_dw20 has hw=11..13, then zero-carry at Step 20 gives hw(da21)=hw(de21)=hw(dW20), AND we can condition
        // on (hw(da21^dW20)==0 && hw(de21^dW20)==0)? Wait: hw=13 would take 2^26! Instead condition on hw(da21)+hw(de21) <= 2*best_n20 + 4 (fast ~1/20 accept rate!),
        // PLUS Ch_21==0 & Maj_21==0 on the lowest 4 active bits of dW20!
        uint64_t low4_mask = 0; { uint64_t tmp = best_dw20; for(int c=0; c<4 && tmp; ++c){ uint64_t lsb = tmp & (-tmp); low4_mask |= lsb; tmp ^= lsb; } }
        for(int mode : {0, 1}){
            for(int nr : {29, 30}){
                uint64_t N = (nr==29) ? (1ULL<<22) : (1ULL<<25);
                int64_t cnt[64]={0}; double ts=omp_get_wtime();
                #pragma omp parallel
                {
                    int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                    uint64_t r=(0x53C3000ULL ^ ((uint64_t)mode<<50) ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; r=splitmix64(r);
                    int64_t lc[64]={0};
                    for(uint64_t it=0; it<N/nt; ){
                        uint64_t A1[16], A2[16], W1[22], W2[22];
                        for(int i=0;i<12;++i){ A1[i]=P1[i]; A2[i]=P2[i]; W1[i]=P1[i]; W2[i]=P2[i]; }
                        for(int i=12;i<16;++i) A1[i]=A2[i]=W1[i]=W2[i]=splitmix64(r);
                        if(mode==1){
                            for(int i=16;i<21;++i){ W1[i]=s1_64(W1[i-2])+W1[i-7]+s0_64(W1[i-15])+W1[i-16]; W2[i]=s1_64(W2[i-2])+W2[i-7]+s0_64(W2[i-15])+W2[i-16]; }
                            uint64_t f1[8], f2[8]; memcpy(f1,S1,64); memcpy(f2,S2,64);
                            for(int i=12;i<21;++i){ step64(f1,K64[i],W1[i]); step64(f2,K64[i],W2[i]); }
                            // Fast 8-bit W[12..15] filter on top 4 active bits: zero carry + Ch_21/Maj_21 absorption!
                            if(((f1[0]^f2[0]) & low4_mask) != low4_mask) continue;
                            if(((f1[4]^f2[4]) & low4_mask) != low4_mask) continue;
                            if(((f1[5]^f1[6]) & low4_mask) != 0) continue;
                            if(((f1[1]^f1[2]) & low4_mask) != 0) continue;
                        }
                        uint64_t H1[8], H2[8]; sha512_nr(A1, nr, H1); sha512_nr(A2, nr, H2);
                        uint64_t da = peel64_m7(H1) ^ peel64_m7(H2);
                        for(int b=0;b<64;++b) lc[b]+=(da>>b)&1;
                        ++it;
                    }
                    #pragma omp critical
                    for(int b=0;b<64;++b) cnt[b]+=lc[b];
                }
                double bz=0, bc=0; int bb=0, n6=0;
                for(int b=0;b<64;++b){ double c=1.0-2.0*(double)cnt[b]/N, z=fabs(c)*sqrt((double)N); if(z>=6.0) n6++; if(z>bz){ bz=z; bc=c; bb=b; } }
                printf("  SHA-512 %d-STEP (%.1f%%!) mode=%d (N=2^%d, %.2fs): bits>=6s=%2d/64 | PEAK a_%d.b%02d = %+.6f (2^%.2f, %7.1f SIGMA!!)\n",
                       nr, 100.0*nr/80.0, mode, (int)round(log2((double)N)), omp_get_wtime()-ts, n6, nr-7, bb, bc, log2(max(fabs(bc),1e-18)), bz);
                fflush(stdout);
            }
        }
    }
    return 0;
}
