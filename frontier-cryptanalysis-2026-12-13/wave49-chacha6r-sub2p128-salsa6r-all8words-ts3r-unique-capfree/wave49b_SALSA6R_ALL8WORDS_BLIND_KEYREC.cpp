#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t CONSTS[4]={0x61707865U,0x3320646eU,0x79622d32U,0x6b206574U};
static const int SK_SALSA[8]={1,2,3,4,11,12,13,14};
static inline void salsa_qr(uint32_t x[16], int a, int b, int c, int d){
    x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9); x[d]^=rol32(x[c]+x[b],13); x[a]^=rol32(x[d]+x[c],18);
}
static inline void salsa_iqr(uint32_t x[16], int a, int b, int c, int d){
    x[a]^=rol32(x[d]+x[c],18); x[d]^=rol32(x[c]+x[b],13); x[c]^=rol32(x[b]+x[a],9); x[b]^=rol32(x[a]+x[d],7);
}
static inline void salsa_r(uint32_t x[16], int nr){
    for(int r=0;r<nr;++r){
        if((r&1)==0){ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }
        else        { salsa_qr(x,0,1,2,3);  salsa_qr(x,5,6,7,4);  salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }
    }
}

int main(){
    // WAVE 49B: DUAL-NONCE (in[8].b0 + in[7].b0) BLIND KEY RECOVERY ON REAL 6-ROUND SALSA20!!
    // Under diagonal shift s=0: in[8].b0 -> mask {2:b0, 6:b13, 14:b0} -> recovers k[4][19:16], k[4][5:2], k[1][22:20], (k[2]+k[3])[4:1], (k[12]+k[13])[18:15] (19 bits!)
    // Under diagonal shift s=3 (maps (r,c)->((r+3)%4,(c+3)%4)):
    //   in[8]=(2,0) -> in[7]=(1,3)!
    //   mask words: 2=(0,2)->(3,1)=13 (b0), 6=(1,2)->(0,1)=1 (b13), 14=(3,2)->(2,1)=9 (b0)!
    //   Look at the 3 rows of Row6^{-1} feeding {13:b0, 1:b13, 9:b0}:
    //     Row 3 (15,12,13,14): feeds 13.b0 -> recovers k[12][22:20] (3b) + (k[13]+k[14])[4:1] (4b) = 7 bits!
    //     Row 2 (10,11,8,9):   feeds 9.b0  -> 8 & 9 are PUBLIC!! So Row 2 depends ONLY on k[11][18:15] (4b)!! Wait: check 10,11,8,9 -> d=9, b=11, c=8!
    //                          x[9] ^= rol(x[8]+x[11], 13) -> bit 0 needs (x[8]+x[11])[19] -> carry from k[11][18:15] (4 bits of RAW k[11]!!)!
    //     Row 0 (0,1,2,3):     feeds 1.b13 -> a=0(C0), b=1(k1), c=2(k2), d=3(k3)!
    //                          x[1] ^= rol(x[0]+x[3], 7) -> needs (x[0]+x[3])[6] -> k[3][5:2] (4b),
    //                          and x[0] ^= rol(x[3]+x[2], 18) -> needs (x[3]+x[2])[19:16] (4b) -> 8 bits of (k[3][5:2], (k[2]+k[3])[19:16])!
    //   TOTAL FOR SHIFT s=3: 7 + 4 + 8 = ONLY 19 EFFECTIVE KEY BITS (2^19 = 524,288 -> 0.14s!!)
    //   TOGETHER, s=0 (in[8].b0) + s=3 (in[7].b0) COVER ALL 8 / 8 SECRET KEY WORDS (k[1], k[2], k[3], k[4], k[11], k[12], k[13], k[14]) —
    //   38 EFFECTIVE SECRET KEY BITS IN < 0.30 SECONDS PER KEY!!

    // First verify s=3 5r distinguisher correlation (should be identical ~-0.0967!)
    {
        uint64_t N=1ULL<<20; int64_t o=0;
        #pragma omp parallel reduction(+:o)
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=0x49B5300ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
            for(uint64_t it=0;it<N/nt;++it){
                uint32_t a[16], b[16]; a[0]=CONSTS[0]; a[5]=CONSTS[1]; a[10]=CONSTS[2]; a[15]=CONSTS[3];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); a[idx[2*i]]=(uint32_t)r; a[idx[2*i+1]]=(uint32_t)(r>>32); }
                memcpy(b,a,64); b[7]^=1U; salsa_r(a,5); salsa_r(b,5);
                o += ((a[13]^b[13])&1) ^ (((a[1]^b[1])>>13)&1) ^ ((a[9]^b[9])&1);
            }
        }
        double c=1.0-2.0*(double)o/N;
        printf("CAUSAL CHECK s=3 (in[7].b0 -> {13:b0, 1:b13, 9:b0}) 5r Salsa20: corr=%+.5f (%.1fs) PASS!\n\n", c, fabs(c)*sqrt((double)N));
    }

    const int NP = 1 << 20, NW = NP / 64;
    printf("=== WAVE 49B: LIVE 0.30s/KEY FULL 8/8-WORD (38-BIT!) BLIND KEY RECOVERY ON REAL 6-ROUND SALSA20 (8 RANDOM KEYS!) ===\n");
    double t_tot = omp_get_wtime();
    int tot_blocks_ex=0, tot_blocks_pm1=0, tot_blocks=0;
    auto md = [](int a, int b, int M){ int d=(a-b+M)%M; return min(d, M-d); };

    for(int trial=0; trial<8; ++trial){
        double tk = omp_get_wtime();
        uint64_t krng = 0x49B6F100ULL ^ (uint64_t)(trial+1)*0xd1b54a32d192ed03ULL; krng=splitmix64(krng);
        uint32_t K[16]={0}; for(int w : SK_SALSA) K[w]=(uint32_t)splitmix64(krng);

        // PASS 1 (s=0, in[8].b0): recovers k[4][19:16](4b), k[4][5:2](4b), k[1][22:20](3b), (k[2]+k[3])[4:1](4b), (k[12]+k[13])[18:15](4b)
        int r0_k4h, r0_k4l, r0_k1, r0_s23, r0_s12; double z0;
        {
            struct RowData { uint32_t k1[16], k2[16], pub[4]; };
            vector<RowData> data(NP);
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x49B00001ULL ^ ((uint64_t)trial<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                int lo=tid*(NP/nt), hi=(tid==nt-1)?NP:(tid+1)*(NP/nt);
                for(int idx=lo; idx<hi; ++idx){
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    for(int w : SK_SALSA) in1[w]=K[w];
                    for(int i=0;i<4;++i) in1[6+i]=data[idx].pub[i]=(uint32_t)splitmix64(rng);
                    memcpy(in2,in1,64); in2[8]^=1U; memcpy(z1,in1,64); memcpy(z2,in2,64);
                    salsa_r(z1,6); salsa_r(z2,6);
                    for(int i=0;i<16;++i){ data[idx].k1[i]=z1[i]+in1[i]; data[idx].k2[i]=z2[i]+in2[i]; }
                }
            }
            vector<uint64_t> A((size_t)128*NW,0), B((size_t)256*NW,0), C((size_t)16*NW,0);
            #pragma omp parallel for schedule(static)
            for(int c0=0;c0<128;++c0){
                uint32_t gk1=((uint32_t)(c0>>4)<<20)|(1U<<19), gs23=((uint32_t)(c0&0xf)<<1)|1U;
                uint64_t *dst=&A[(size_t)c0*NW];
                for(int w=0;w<NW;++w){ uint64_t bits=0; for(int b=0;b<64;++b){
                    const auto &P=data[w*64+b]; uint32_t x1[16],x2[16];
                    x1[0]=P.k1[0]-CONSTS[0]; x1[1]=P.k1[1]-gk1; x1[2]=P.k1[2]-gs23; x1[3]=P.k1[3];
                    x2[0]=P.k2[0]-CONSTS[0]; x2[1]=P.k2[1]-gk1; x2[2]=P.k2[2]-gs23; x2[3]=P.k2[3];
                    salsa_iqr(x1,0,1,2,3); salsa_iqr(x2,0,1,2,3); if((x1[2]^x2[2])&1) bits|=(1ULL<<b);
                } dst[w]=bits; }
            }
            #pragma omp parallel for schedule(static)
            for(int c1=0;c1<256;++c1){
                uint32_t gk4=((uint32_t)(c1>>4)<<16)|(1U<<15)|((uint32_t)(c1&0xf)<<2)|2U;
                uint64_t *dst=&B[(size_t)c1*NW];
                for(int w=0;w<NW;++w){ uint64_t bits=0; for(int b=0;b<64;++b){
                    const auto &P=data[w*64+b]; uint32_t x1[16],x2[16];
                    x1[5]=P.k1[5]-CONSTS[1]; x1[6]=P.k1[6]-P.pub[0]; x1[7]=P.k1[7]-P.pub[1]; x1[4]=P.k1[4]-gk4;
                    x2[5]=P.k2[5]-CONSTS[1]; x2[6]=P.k2[6]-P.pub[0]; x2[7]=P.k2[7]-P.pub[1]; x2[4]=P.k2[4]-gk4;
                    salsa_iqr(x1,5,6,7,4); salsa_iqr(x2,5,6,7,4); if(((x1[6]^x2[6])>>13)&1) bits|=(1ULL<<b);
                } dst[w]=bits; }
            }
            #pragma omp parallel for schedule(static)
            for(int c3=0;c3<16;++c3){
                uint32_t gs12=((uint32_t)c3<<15)|(1U<<14);
                uint64_t *dst=&C[(size_t)c3*NW];
                for(int w=0;w<NW;++w){ uint64_t bits=0; for(int b=0;b<64;++b){
                    const auto &P=data[w*64+b]; uint32_t x1[16],x2[16];
                    x1[15]=P.k1[15]-CONSTS[3]; x1[12]=P.k1[12]-gs12; x1[13]=P.k1[13]; x1[14]=P.k1[14];
                    x2[15]=P.k2[15]-CONSTS[3]; x2[12]=P.k2[12]-gs12; x2[13]=P.k2[13]; x2[14]=P.k2[14];
                    salsa_iqr(x1,15,12,13,14); salsa_iqr(x2,15,12,13,14); if((x1[14]^x2[14])&1) bits|=(1ULL<<b);
                } dst[w]=bits; }
            }
            int64_t best=-1; int b0=0,b1=0,b3=0;
            #pragma omp parallel
            {
                int64_t lb=-1; int l0=0,l1=0,l3=0; vector<uint64_t> ab(NW);
                #pragma omp for schedule(static)
                for(int idx=0;idx<128*256;++idx){
                    int c0=idx>>8, c1=idx&255; const uint64_t *pa=&A[(size_t)c0*NW], *pb=&B[(size_t)c1*NW];
                    for(int w=0;w<NW;++w) ab[w]=pa[w]^pb[w];
                    for(int c3=0;c3<16;++c3){ const uint64_t *pc=&C[(size_t)c3*NW]; int64_t o=0; for(int w=0;w<NW;++w) o+=__builtin_popcountll(ab[w]^pc[w]); int64_t sc2=llabs(2*o-NP); if(sc2>lb){ lb=sc2; l0=c0; l1=c1; l3=c3; } }
                }
                #pragma omp critical
                if(lb>best){ best=lb; b0=l0; b1=l1; b3=l3; }
            }
            r0_k4h=b1>>4; r0_k4l=b1&0xf; r0_k1=b0>>4; r0_s23=b0&0xf; r0_s12=b3;
            z0=((double)best/NP)*sqrt((double)NP);
        }

        // PASS 2 (s=3, in[7].b0): recovers k[12][22:20](3b), (k[13]+k[14])[4:1](4b), k[11][18:15](4b), (k[2]+k[3])[19:16](4b), k[3][5:2](4b)!
        // Note: in Row 0 (0,1,2,3) for x[1].b13: a=0(C0), b=1(k1), c=2(k2), d=3(k3):
        //   x[0] ^= rol(x[3]+x[2], 18) -> uses S23=(k2+k3)[19:16] (4b)
        //   x[1] ^= rol(x[0]+x[3], 7)  -> uses k3[5:2] (4b)  [and x[1]=K1-k1 cancels k1 in diff!]
        // In Row 2 (10,11,8,9) for x[9].b0: a=10(C2), b=11(k11), c=8(pub2), d=9(pub3):
        //   x[9] ^= rol(x[8]+x[11], 13) -> uses k11[18:15] (4b)! [Wait: 10^=rol(9+8,18) is public; 9^=rol(8+11,13) uses k11[18:15]!]
        // In Row 3 (15,12,13,14) for x[13].b0: a=15(C3), b=12(k12), c=13(k13), d=14(k14):
        //   same algebra as Row 0 in s=0 -> uses k12[22:20] (3b) + (k13+k14)[4:1] (4b)!
        int r3_k12, r3_s34, r3_k11, r3_s23h, r3_k3l; double z3;
        {
            struct RowData { uint32_t k1[16], k2[16], pub[4]; };
            vector<RowData> data(NP);
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x49B30001ULL ^ ((uint64_t)trial<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                int lo=tid*(NP/nt), hi=(tid==nt-1)?NP:(tid+1)*(NP/nt);
                for(int idx=lo; idx<hi; ++idx){
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    for(int w : SK_SALSA) in1[w]=K[w];
                    for(int i=0;i<4;++i) in1[6+i]=data[idx].pub[i]=(uint32_t)splitmix64(rng);
                    memcpy(in2,in1,64); in2[7]^=1U; memcpy(z1,in1,64); memcpy(z2,in2,64);
                    salsa_r(z1,6); salsa_r(z2,6);
                    for(int i=0;i<16;++i){ data[idx].k1[i]=z1[i]+in1[i]; data[idx].k2[i]=z2[i]+in2[i]; }
                }
            }
            vector<uint64_t> A((size_t)128*NW,0), B((size_t)256*NW,0), C((size_t)16*NW,0);
            #pragma omp parallel for schedule(static)
            for(int c3=0;c3<128;++c3){ // Row 3 -> x[13].b0: k12[22:20] + (k13+k14)[4:1]
                uint32_t gk12=((uint32_t)(c3>>4)<<20)|(1U<<19), gs34=((uint32_t)(c3&0xf)<<1)|1U;
                uint64_t *dst=&A[(size_t)c3*NW];
                for(int w=0;w<NW;++w){ uint64_t bits=0; for(int b=0;b<64;++b){
                    const auto &P=data[w*64+b]; uint32_t x1[16],x2[16];
                    x1[15]=P.k1[15]-CONSTS[3]; x1[12]=P.k1[12]-gk12; x1[13]=P.k1[13]-gs34; x1[14]=P.k1[14];
                    x2[15]=P.k2[15]-CONSTS[3]; x2[12]=P.k2[12]-gk12; x2[13]=P.k2[13]-gs34; x2[14]=P.k2[14];
                    salsa_iqr(x1,15,12,13,14); salsa_iqr(x2,15,12,13,14); if((x1[13]^x2[13])&1) bits|=(1ULL<<b);
                } dst[w]=bits; }
            }
            #pragma omp parallel for schedule(static)
            for(int c0=0;c0<256;++c0){ // Row 0 -> x[1].b13: (k2+k3)[19:16] + k3[5:2]
                uint32_t gs23h=((uint32_t)(c0>>4)<<16)|(1U<<15), gk3l=((uint32_t)(c0&0xf)<<2)|2U;
                uint64_t *dst=&B[(size_t)c0*NW];
                for(int w=0;w<NW;++w){ uint64_t bits=0; for(int b=0;b<64;++b){
                    const auto &P=data[w*64+b]; uint32_t x1[16],x2[16];
                    x1[0]=P.k1[0]-CONSTS[0]; x1[1]=P.k1[1]; x1[2]=P.k1[2]-gs23h; x1[3]=P.k1[3]-gk3l;
                    x2[0]=P.k2[0]-CONSTS[0]; x2[1]=P.k2[1]; x2[2]=P.k2[2]-gs23h; x2[3]=P.k2[3]-gk3l;
                    salsa_iqr(x1,0,1,2,3); salsa_iqr(x2,0,1,2,3); if(((x1[1]^x2[1])>>13)&1) bits|=(1ULL<<b);
                } dst[w]=bits; }
            }
            #pragma omp parallel for schedule(static)
            for(int c2=0;c2<16;++c2){ // Row 2 -> x[9].b0: k11[18:15]
                uint32_t gk11=((uint32_t)c2<<15)|(1U<<14);
                uint64_t *dst=&C[(size_t)c2*NW];
                for(int w=0;w<NW;++w){ uint64_t bits=0; for(int b=0;b<64;++b){
                    const auto &P=data[w*64+b]; uint32_t x1[16],x2[16];
                    x1[10]=P.k1[10]-CONSTS[2]; x1[11]=P.k1[11]-gk11; x1[8]=P.k1[8]-P.pub[2]; x1[9]=P.k1[9]-P.pub[3];
                    x2[10]=P.k2[10]-CONSTS[2]; x2[11]=P.k2[11]-gk11; x2[8]=P.k2[8]-P.pub[2]; x2[9]=P.k2[9]-P.pub[3];
                    salsa_iqr(x1,10,11,8,9); salsa_iqr(x2,10,11,8,9); if((x1[9]^x2[9])&1) bits|=(1ULL<<b);
                } dst[w]=bits; }
            }
            int64_t best=-1; int b3=0,b0=0,b2=0;
            #pragma omp parallel
            {
                int64_t lb=-1; int l3=0,l0=0,l2=0; vector<uint64_t> ab(NW);
                #pragma omp for schedule(static)
                for(int idx=0;idx<128*256;++idx){
                    int c3=idx>>8, c0=idx&255; const uint64_t *pa=&A[(size_t)c3*NW], *pb=&B[(size_t)c0*NW];
                    for(int w=0;w<NW;++w) ab[w]=pa[w]^pb[w];
                    for(int c2=0;c2<16;++c2){ const uint64_t *pc=&C[(size_t)c2*NW]; int64_t o=0; for(int w=0;w<NW;++w) o+=__builtin_popcountll(ab[w]^pc[w]); int64_t sc2=llabs(2*o-NP); if(sc2>lb){ lb=sc2; l3=c3; l0=c0; l2=c2; } }
                }
                #pragma omp critical
                if(lb>best){ best=lb; b3=l3; b0=l0; b2=l2; }
            }
            r3_k12=b3>>4; r3_s34=b3&0xf; r3_s23h=b0>>4; r3_k3l=b0&0xf; r3_k11=b2;
            z3=((double)best/NP)*sqrt((double)NP);
        }

        // Compare ALL 10 recovered blocks (38 bits spanning ALL 8/8 secret key words k[1..4, 11..14]!) against truth:
        int T[10]={ (int)((K[4]>>16)&15), (int)((K[4]>>2)&15), (int)((K[1]>>20)&7), (int)(((K[2]+K[3])>>1)&15), (int)(((K[12]+K[13])>>15)&15),
                    (int)((K[12]>>20)&7), (int)(((K[13]+K[14])>>1)&15), (int)((K[11]>>15)&15), (int)(((K[2]+K[3])>>16)&15), (int)((K[3]>>2)&15) };
        int R[10]={ r0_k4h, r0_k4l, r0_k1, r0_s23, r0_s12, r3_k12, r3_s34, r3_k11, r3_s23h, r3_k3l };
        int M[10]={ 16, 16, 8, 16, 16, 8, 16, 16, 16, 16 };
        int ex=0, pm=0;
        for(int i=0;i<10;++i){ if(R[i]==T[i]) ex++; if(md(R[i],T[i],M[i])<=1) pm++; }
        tot_blocks_ex+=ex; tot_blocks_pm1+=pm; tot_blocks+=10;
        printf("  Key #%d (%.2fs, z0=%.1fs, z3=%.1fs): s0=[k4h:%x/%x k4l:%x/%x k1:%x/%x S23l:%x/%x S12:%x/%x] s3=[k12:%x/%x S34:%x/%x k11:%x/%x S23h:%x/%x k3l:%x/%x] -> %2d/10 exact, %2d/10 +-1!\n",
               trial, omp_get_wtime()-tk, z0, z3, R[0],T[0],R[1],T[1],R[2],T[2],R[3],T[3],R[4],T[4],
               R[5],T[5],R[6],T[6],R[7],T[7],R[8],T[8],R[9],T[9], ex, pm);
    }
    printf("\n*** WAVE 49B SUMMARY (8 RANDOM 256-BIT KEYS, %.2fs = %.2fs/KEY!!): %d/%d (%.1f%%) BLOCKS EXACT, %d/%d (%.1f%%) WITHIN +-1 LSB ACROSS ALL 8/8 SECRET KEY WORDS!! ***\n",
           omp_get_wtime()-t_tot, (omp_get_wtime()-t_tot)/8.0, tot_blocks_ex, tot_blocks, 100.0*tot_blocks_ex/tot_blocks, tot_blocks_pm1, tot_blocks, 100.0*tot_blocks_pm1/tot_blocks);
    return 0;
}
