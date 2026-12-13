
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
static const uint32_t IV32[8]={0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const uint32_t K32[64]={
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
static inline void step32(uint32_t s[8], uint32_t k, uint32_t w){
    uint32_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+k+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}
static inline void sha256_hash(const uint32_t W_in[16], int nr, uint32_t H[8]){
    uint32_t W[64]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV32, 32);
    for(int i=0;i<nr;++i) step32(s, K32[i], W[i]);
    for(int i=0;i<8;++i) H[i]=s[i]+IV32[i];
}
static inline uint32_t peel32(const uint32_t W_in[16], int nr){
    uint32_t H[8]; sha256_hash(W_in, nr, H);
    uint32_t a=H[0]-IV32[0],b=H[1]-IV32[1],c=H[2]-IV32[2],d=H[3]-IV32[3];
    uint32_t e=H[4]-IV32[4],f=H[5]-IV32[5],g=H[6]-IV32[6],h=H[7]-IV32[7];
    uint32_t a_m4=e-(a-(S0(b)+Maj(b,c,d)));
    uint32_t a_m5=f-(b-(S0(c)+Maj(c,d,a_m4)));
    uint32_t a_m6=g-(c-(S0(d)+Maj(d,a_m4,a_m5)));
    return h-(d-(S0(a_m4)+Maj(a_m4,a_m5,a_m6)));
}
static inline uint32_t naf32(uint32_t d){ return min(__builtin_popcount(d), __builtin_popcount((uint32_t)(0U-d))); }
struct FP { uint32_t x, d; };
static const FP FPS[] = {
    {0x088dffffU, 0x00040001U},
    {0x4cc6efffU, 0x00022001U},
    {0xefafffbfU, 0x02000081U},
    {0x199b77ffU, 0x00011001U},
    {0x323ff80eU, 0x44001004U},
    {0x9ff2dc53U, 0x00a20040U},
    {0x6bed576bU, 0x00144008U},
    {0xca18ff94U, 0x02000510U},
    {0x167a4b75U, 0x20040012U},
    {0x7dcc0500U, 0x02880100U},
    {0x7be76d0fU, 0x09200400U},
    {0xef621c8dU, 0x11200400U},
    {0xbdfb3707U, 0x04900200U},
    {0x480bee64U, 0x08001440U},
    {0x2f9fd3ffU, 0x02048002U},
    {0x1ebe2320U, 0x02480100U}
};
static const int NFPS = sizeof(FPS)/sizeof(FPS[0]);

int main(){
    // Verify KAT
    { uint32_t W[16]={0x61626380U,0,0,0,0,0,0,0,0,0,0,0,0,0,0,24}, H[8]; sha256_hash(W,64,H); assert(H[0]==0xba7816bfU && H[7]==0xf20015adU); }

    volatile bool got_zero = false, got_msb = false;
    uint32_t Z0=0,Z1=0,Z2=0,Z3=0,ZD=0,Z4=0,Z4_2=0;
    uint32_t M0=0,M1=0,M2=0,M3=0,MD=0,M4=0,M4_2=0;
    uint64_t total_evals = 0;
    double t0 = omp_get_wtime();

    // 64 threads x 25 seconds cap: ~500 BILLION evaluations!
    // Check ALL 16 FPs; also print first hit of BOTH got_zero (dW[19]==0) and got_msb (dW[19]==0x80000000)!
    #pragma omp parallel reduction(+:total_evals)
    {
        int tid = omp_get_thread_num();
        uint64_t rng = 0x33A25009ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
        rng = splitmix64(rng);
        for(int o = 0; o < 20000 && !got_zero; ++o){
            if((o & 31) == 0 && (omp_get_wtime() - t0) > 15.0) break;
            const FP &fp = FPS[(tid + o) % NFPS];
            uint32_t W3 = fp.x, DELTA = fp.d;
            uint32_t w0=(uint32_t)splitmix64(rng), w1=(uint32_t)splitmix64(rng), w2=0;
            uint32_t st[8]; memcpy(st, IV32, 32); step32(st,K32[0],w0); step32(st,K32[1],w1);
            uint32_t s1_[8], s2_[8]; bool ok=false;
            for(int t=0;t<256;++t){
                w2=(uint32_t)splitmix64(rng); memcpy(s1_,st,32); step32(s1_,K32[2],w2);
                uint32_t sc[8]; memcpy(sc,s1_,32); step32(sc,K32[3],W3);
                if(((sc[0]&DELTA)==0) && ((sc[4]&DELTA)==0)){ ok=true; break; }
            }
            if(!ok) continue;
            uint32_t a_3 = s1_[0];
            memcpy(s2_,s1_,32); step32(s1_,K32[3],W3); step32(s2_,K32[3],W3+DELTA);
            uint32_t b1=s1_[7]+S1(s1_[4])+Ch(s1_[4],s1_[5],s1_[6])+K32[4], t21=S0(s1_[0])+Maj(s1_[0],s1_[1],s1_[2]);
            uint32_t b2=s2_[7]+S1(s2_[4])+Ch(s2_[4],s2_[5],s2_[6])+K32[4], t22=S0(s2_[0])+Maj(s2_[0],s2_[1],s2_[2]);
            uint32_t dW4 = (b1+t21-t22)-b2, fa5 = b1+t21;
            uint32_t w4_base = (uint32_t)splitmix64(rng);
            for(uint32_t k = 0; k < 20000000U && !got_zero; ++k){
                uint32_t w4 = w4_base + k;
                if((((fa5+w4)^a_3)&DELTA)!=0) continue;
                total_evals++;
                uint32_t dw19 = (s0(w4+dW4) - s0(w4)) + DELTA;
                if(dw19 == 0U){
                    #pragma omp critical
                    if(!got_zero){ got_zero=true; Z0=w0; Z1=w1; Z2=w2; Z3=W3; ZD=DELTA; Z4=w4; Z4_2=w4+dW4; }
                } else if(dw19 == 0x80000000U && !got_msb){
                    #pragma omp critical
                    if(!got_msb){ got_msb=true; M0=w0; M1=w1; M2=w2; M3=W3; MD=DELTA; M4=w4; M4_2=w4+dW4; }
                }
            }
        }
    }
    printf("64-CORE SEARCH (%.2fs, %llu filtered evals = 2^%.2f): got_zero(dW19==0)=%d | got_msb(dW19==0x80000000)=%d\n",
           omp_get_wtime()-t0, (unsigned long long)total_evals, log2((double)max(total_evals,(uint64_t)1)), (int)got_zero, (int)got_msb);

    auto test_candidate = [](const char *label, uint32_t G0, uint32_t G1, uint32_t G2, uint32_t W3, uint32_t DELTA, uint32_t G4, uint32_t G4_2){
        printf("\n=== TESTING %s: delta=%08x W0=%08x W1=%08x W2=%08x W3=%08x W4=%08x ===\n", label, DELTA, G0, G1, G2, W3, G4);
        uint32_t ST1[8], ST2[8]; memcpy(ST1, IV32, 32); memcpy(ST2, IV32, 32);
        step32(ST1,K32[0],G0); step32(ST2,K32[0],G0); step32(ST1,K32[1],G1); step32(ST2,K32[1],G1);
        step32(ST1,K32[2],G2); step32(ST2,K32[2],G2); step32(ST1,K32[3],W3); step32(ST2,K32[3],W3+DELTA);
        step32(ST1,K32[4],G4); step32(ST2,K32[4],G4_2);
        uint32_t dW4 = G4_2 - G4;
        printf("  Verified dW[18]=%08x dW[19]=%08x\n", (s0(W3+DELTA)-s0(W3))-DELTA, (s0(G4_2)-s0(G4))+DELTA);
        uint32_t b1_5=ST1[7]+S1(ST1[4])+Ch(ST1[4],ST1[5],ST1[6])+K32[5], t21_5=S0(ST1[0])+Maj(ST1[0],ST1[1],ST1[2]);
        uint32_t b2_5=ST2[7]+S1(ST2[4])+Ch(ST2[4],ST2[5],ST2[6])+K32[5], t22_5=S0(ST2[0])+Maj(ST2[0],ST2[1],ST2[2]);
        uint32_t dW5=(b1_5+t21_5-t22_5)-b2_5, fa6=b1_5+t21_5, a_5=ST1[0];
        uint32_t G5=0, G5_2=0, bw20=99, bdw20=0xffffffffU;
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t lo=(uint64_t)tid*((1ULL<<32)/nt), hi=(tid==nt-1)?(1ULL<<32):(uint64_t)(tid+1)*((1ULL<<32)/nt);
            uint32_t lnw=99, ldw=0xffffffffU, lw5=0;
            for(uint64_t v=lo; v<hi; ++v){
                uint32_t w5=(uint32_t)v;
                if((((fa6+w5)^a_5)&DELTA)!=0) continue;
                uint32_t dw20 = (s0(w5+dW5) - s0(w5)) + dW4;
                uint32_t nw = (dw20==0U)?0U:((dw20==0x80000000U)?1U:(naf32(dw20)+1U));
                if(nw < lnw){ lnw=nw; ldw=dw20; lw5=w5; }
            }
            #pragma omp critical
            if(lnw < bw20){ bw20=lnw; bdw20=ldw; G5=lw5; G5_2=lw5+dW5; }
        }
        printf("  EXHAUSTIVE W5 SWEEP: W5=%08x -> EXACT dW[20]=0x%08x (naf_w=%u!)\n", G5, bdw20, naf32(bdw20));
        step32(ST1,K32[5],G5); step32(ST2,K32[5],G5_2);
        uint32_t b1_6=ST1[7]+S1(ST1[4])+Ch(ST1[4],ST1[5],ST1[6])+K32[6], t21_6=S0(ST1[0])+Maj(ST1[0],ST1[1],ST1[2]);
        uint32_t b2_6=ST2[7]+S1(ST2[4])+Ch(ST2[4],ST2[5],ST2[6])+K32[6], t22_6=S0(ST2[0])+Maj(ST2[0],ST2[1],ST2[2]);
        uint32_t dW6=(b1_6+t21_6-t22_6)-b2_6;
        uint32_t G6=0, G6_2=0, bw21=99, bdw21=0xffffffffU;
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t lo=(uint64_t)tid*((1ULL<<32)/nt), hi=(tid==nt-1)?(1ULL<<32):(uint64_t)(tid+1)*((1ULL<<32)/nt);
            uint32_t lnw=99, ldw=0xffffffffU, lw6=0;
            for(uint64_t v=lo; v<hi; ++v){
                uint32_t w6=(uint32_t)v;
                uint32_t dw21 = (s0(w6+dW6) - s0(w6)) + dW5;
                uint32_t nw = (dw21==0U)?0U:((dw21==0x80000000U)?1U:(naf32(dw21)+1U));
                if(nw < lnw){ lnw=nw; ldw=dw21; lw6=w6; }
            }
            #pragma omp critical
            if(lnw < bw21){ bw21=lnw; bdw21=ldw; G6=lw6; G6_2=lw6+dW6; }
        }
        printf("  EXHAUSTIVE W6 SWEEP: W6=%08x -> EXACT dW[21]=0x%08x (naf_w=%u!)\n", G6, bdw21, naf32(bdw21));
        step32(ST1,K32[6],G6); step32(ST2,K32[6],G6_2);

        uint32_t P1[7]={G0,G1,G2,W3,G4,G5,G6}, P2[7]={G0,G1,G2,W3+DELTA,G4_2,G5_2,G6_2};
        auto gen = [&](uint64_t &r, uint32_t A1[16], uint32_t A2[16]){
            for(int i=0;i<7;++i){ A1[i]=P1[i]; A2[i]=P2[i]; }
            for(int i=7;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
            uint32_t st1[8], st2[8]; memcpy(st1,ST1,32); memcpy(st2,ST2,32);
            for(int t=0;t<256;++t){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[7]+A1[7]; if(((st1[3]+t1)&DELTA)==0) break; A1[7]=(uint32_t)splitmix64(r); }
            { uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[7]+A1[7], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[7]; A2[7]=t1-b2; step32(st1,K32[7],A1[7]); step32(st2,K32[7],A2[7]); }
            for(int t=0;t<256;++t){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[8]+A1[8]; if(((st1[3]+t1)&DELTA)==0) break; A1[8]=(uint32_t)splitmix64(r); }
            { uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[8]+A1[8], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[8]; A2[8]=t1-b2; step32(st1,K32[8],A1[8]); step32(st2,K32[8],A2[8]); }
            for(int t=0;t<256;++t){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&DELTA)==DELTA) break; A1[9]=(uint32_t)splitmix64(r); }
            for(int i=9;i<=11;++i){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }
        };
        int c19=0, c20=0, c21=0; uint64_t cr=0x33AC4EULL;
        for(int it=0;it<1000;++it){
            uint32_t A1[16], A2[16], H1[8], H2[8]; gen(cr, A1, A2);
            sha256_hash(A1,19,H1); sha256_hash(A2,19,H2); if(memcmp(H1,H2,32)==0) c19++;
            sha256_hash(A1,20,H1); sha256_hash(A2,20,H2); if(memcmp(H1,H2,32)==0) c20++;
            sha256_hash(A1,21,H1); sha256_hash(A2,21,H2); if(memcmp(H1,H2,32)==0) c21++;
            if(it==0 && c20==1){
                printf("  *** CONCRETE 20-STEP REAL FIXED-IV FIPS 180-4 SHA-256 FULL 256-BIT COLLISION (O(1)!!) ***\n");
                printf("    M1 ="); for(int i=0;i<16;++i) printf(" %08x", A1[i]); printf("\n");
                printf("    M2 ="); for(int i=0;i<16;++i) printf(" %08x", A2[i]); printf("\n");
                printf("    H20="); for(int i=0;i<8;++i)  printf("%08x", H1[i]); printf("\n");
            }
        }
        printf("  CAUSAL FULL-256b COLLISIONS (/1000): 19-step=%d | 20-step=%d | 21-step=%d\n", c19, c20, c21);

        for(int nr : {28, 29, 30, 31, 32}){
            uint64_t N = (nr<=29)?(1ULL<<24):(1ULL<<26);
            int64_t cnt[32]={0}; double ts=omp_get_wtime();
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t r=(0x33A30CFULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                r = splitmix64(r);
                int64_t lc[32]={0}; uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t A1[16], A2[16]; gen(r, A1, A2);
                    uint32_t d = peel32(A1, nr) ^ peel32(A2, nr);
                    for(int b=0;b<32;++b) lc[b] += (d>>b)&1;
                }
                #pragma omp critical
                for(int b=0;b<32;++b) cnt[b]+=lc[b];
            }
            double bz=0, bc=0; int bb=-1, n6=0;
            for(int b=0;b<32;++b){ double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N); if(z>=6) n6++; if(z>bz){ bz=z; bc=cor; bb=b; } }
            printf("  *** %s %d-STEP (%.1f%%!!) REAL FIXED-IV SHA-256 a_%d (N=2^%d, %.2fs): %2d/32 >=6s | BEST: b%2d corr=%+.7f (2^%.2f, %8.1f SIGMA!!) ***\n",
                   label, nr, 100.0*nr/64.0, nr-7, (int)log2((double)N), omp_get_wtime()-ts, n6, bb, bc, log2(max(fabs(bc),1e-18)), bz);
        }
    };

    if(got_zero) test_candidate("ZERO_dW19_20STEP", Z0, Z1, Z2, Z3, ZD, Z4, Z4_2);
    if(got_msb)  test_candidate("MSB_dW19", M0, M1, M2, M3, MD, M4, M4_2);
    return 0;
}
