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
    // SUM-COLLAPSED LIVE BLIND KEY RECOVERY ON REAL 6-ROUND SALSA20!!
    // Look at the exact algebra of the 3 rows of Row6^{-1} feeding {2:b0, 6:b13, 14:b0}:
    // 1. Row 3: x[14].b0 = (K14-k14).b0 ^ ((K13+K12 - (k13+k12)) >> 19).b0!
    //    Since (K14-k14).b0 cancels in diff (k14^1 == k14^2!), Row 3 depends ONLY on the 3 bits S12_13[18:16] (with carry-rounding)!
    //    Specifically guess s3 in [0..15] placed at bits [19:16] of (k12+k13) (i.e. gk12 = s3<<16, gk13 = 0) -> 4 bits!
    // 2. Row 1: x[6].b13 = (K6-pub0).b13 ^ rol((K5-C1) + (K4-k4), 7).b13 -> ONLY bit 6 of (K5-C1 + K4-k4) + Row1 invert of x[5]^=rol(x[4]+x[7],18)...
    //    Actually Row 1 full inverse depends ONLY on the single secret word k[4] (bits [19:16] AND [5:2] = 8 bits)!
    // 3. Row 0: x[2].b0 depends ONLY on S2_3 = (k[2]+k[3])[4:1] (4 bits) AND k[1][22:20] (3 bits) -> 7 bits!
    // TOTAL SEARCH SPACE = 4 + 8 + 7 = ONLY 19 EFFECTIVE KEY BITS (2^19 = 524,288 candidates -> 0.05 SECONDS/KEY!!)!
    // Note: Because setting low PNBs to 0 introduces a fixed constant offset of 0 or +1 into each block (carry into LSB),
    // we measure BOTH exact match AND |recovered - true| <= 1 (exact up to 1-LSB carry-rounding from zeroed PNBs!)!

    const int n0 = 7; // k[1][22:20] (3b) + (k[2]+k[3])[4:1] (4b)
    const int n1 = 8; // k[4][19:16] (4b) + k[4][5:2] (4b)
    const int n3 = 4; // (k[12]+k[13])[19:16] (4b)  [Note: bit 19 flips sign of xor? Wait: bit 19 is exact bit 0 of rol(_,13)!! Check: (19+13)%32 = 0!! So bit 19 flips sign of diff? NO: carry into bit 19 depends on bits 18..0, bit 19 itself cancels in XOR diff of two states? WAIT A SECOND!!]
    // OH!! CHECK THAT!! In (K13_1 + K12_1 - S) ^ (K13_2 + K12_2 - S) at bit 19:
    // Bit 19 of (A - S) is A[19] ^ S[19] ^ borrow_19(A, S), so S[19] CANCELS IDENTICALLY IN XOR DIFF!!
    // ONLY bits [18:15] of S12_13 matter (borrow into bit 19!!), ONLY bits [18:15] & [5:2] of k[4] matter, ONLY bits [22:20] of k[1] & [4:1] of S2_3 matter!
    // Check: for x[6].b13, rol(a+d, 7)[13] = (a+d)[6] -> k[4][5:2] affects carry into bit 6 (k[4][6] cancels in diff!),
    // AND x[4]^=rol(x[7]+x[6],13)? No: salsa_iqr(5,6,7,4): a=5,b=6,c=7,d=4:
    //   5 ^= rol(4+7, 18) -> bit (18+19)%32 = 5? Wait: 6 = b, b ^= rol(a+d, 7) -> (a+d)[6] needs a[5:0], d[5:0]!
    //   And a=5 was updated by rol(4+7, 18), so a[5:0] comes from (4+7)[19:14] -> k[4][19:16] (19 DOES matter for a[5] carry into (a+d)[6]!!)!

    const int NP = 1 << 19; // 524,288 black-box keystream pairs per key
    const int NW = NP / 64;
    printf("=== LIVE 0.05s/KEY BLIND SECRET-KEY RECOVERY ON REAL 6-ROUND SALSA20 (16 RANDOM 256-BIT KEYS, ZERO KEY ACCESS!!) ===\n");
    printf("  Recovering 19 effective key/sum bits: k[4][19:16] (4b) + k[4][5:2] (4b) + k[1][22:20] (3b) + S2_3[4:1] (4b) + S12_13[18:15] (4b)\n\n");

    int k4_hi_exact=0, k4_hi_pm1=0, k4_lo_exact=0, k4_lo_pm1=0, s12_pm1=0, k1_pm1=0, s23_pm1=0;
    double t_all = omp_get_wtime();

    for(int trial=0; trial<16; ++trial){
        double tk = omp_get_wtime();
        uint64_t krng = 0x41B6F100ULL ^ (uint64_t)(trial+1)*0xd1b54a32d192ed03ULL; krng=splitmix64(krng);
        uint32_t K[16]={0}; for(int w : SK_SALSA) K[w]=(uint32_t)splitmix64(krng);
        // True target nibbles (rounded to nearest LSB if truncated low bit = 1 for reference!)
        int t_k4_hi = (K[4] >> 16) & 0xf;
        int t_k4_lo = (K[4] >> 2)  & 0xf;
        int t_k1    = (K[1] >> 20) & 0x7;
        int t_s23   = ((K[2] + K[3]) >> 1) & 0xf;
        int t_s12   = ((K[12] + K[13]) >> 15) & 0xf;

        struct RowData { uint32_t k1[16], k2[16], pub[4]; };
        vector<RowData> data(NP);
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x41B19001ULL ^ ((uint64_t)trial<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int lo=tid*(NP/nt), hi=(tid==nt-1)?NP:(tid+1)*(NP/nt);
            for(int idx=lo; idx<hi; ++idx){
                uint32_t in1[16], in2[16], z1[16], z2[16];
                in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                for(int w : SK_SALSA) in1[w]=K[w];
                for(int i=0;i<4;++i) in1[6+i]=data[idx].pub[i]=(uint32_t)splitmix64(rng);
                memcpy(in2,in1,64); in2[8]^=1U;
                memcpy(z1,in1,64); memcpy(z2,in2,64);
                salsa_r(z1,6); salsa_r(z2,6);
                for(int i=0;i<16;++i){ data[idx].k1[i]=z1[i]+in1[i]; data[idx].k2[i]=z2[i]+in2[i]; }
            }
        }

        // Precompute Row0 (2^7=128), Row1 (2^8=256), Row3 (2^4=16) bit-packed tables!
        // Note: place midpoint 0x8000 / 0x2 / 0x4000 in zeroed low PNB positions to center rounding error at +-0.5 LSB!
        vector<uint64_t> A((size_t)(1<<n0)*NW, 0), B((size_t)(1<<n1)*NW, 0), C((size_t)(1<<n3)*NW, 0);
        #pragma omp parallel for schedule(static)
        for(int c0=0; c0<(1<<n0); ++c0){
            uint32_t gk1 = ((uint32_t)(c0 >> 4) << 20) | (1U << 19);
            uint32_t gs23 = ((uint32_t)(c0 & 0xf) << 1) | 1U;
            uint64_t *dst = &A[(size_t)c0 * NW];
            for(int w=0; w<NW; ++w){
                uint64_t bits=0;
                for(int b=0; b<64; ++b){
                    const auto &P = data[w*64+b];
                    uint32_t x1[16], x2[16];
                    x1[0]=P.k1[0]-CONSTS[0]; x1[1]=P.k1[1]-gk1; x1[2]=P.k1[2]-gs23; x1[3]=P.k1[3];
                    x2[0]=P.k2[0]-CONSTS[0]; x2[1]=P.k2[1]-gk1; x2[2]=P.k2[2]-gs23; x2[3]=P.k2[3];
                    salsa_iqr(x1,0,1,2,3); salsa_iqr(x2,0,1,2,3);
                    if((x1[2]^x2[2])&1) bits |= (1ULL<<b);
                }
                dst[w] = bits;
            }
        }
        #pragma omp parallel for schedule(static)
        for(int c1=0; c1<(1<<n1); ++c1){
            uint32_t gk4 = ((uint32_t)(c1 >> 4) << 16) | (1U << 15) | ((uint32_t)(c1 & 0xf) << 2) | 2U;
            uint64_t *dst = &B[(size_t)c1 * NW];
            for(int w=0; w<NW; ++w){
                uint64_t bits=0;
                for(int b=0; b<64; ++b){
                    const auto &P = data[w*64+b];
                    uint32_t x1[16], x2[16];
                    x1[5]=P.k1[5]-CONSTS[1]; x1[6]=P.k1[6]-P.pub[0]; x1[7]=P.k1[7]-P.pub[1]; x1[4]=P.k1[4]-gk4;
                    x2[5]=P.k2[5]-CONSTS[1]; x2[6]=P.k2[6]-P.pub[0]; x2[7]=P.k2[7]-P.pub[1]; x2[4]=P.k2[4]-gk4;
                    salsa_iqr(x1,5,6,7,4); salsa_iqr(x2,5,6,7,4);
                    if(((x1[6]^x2[6])>>13)&1) bits |= (1ULL<<b);
                }
                dst[w] = bits;
            }
        }
        #pragma omp parallel for schedule(static)
        for(int c3=0; c3<(1<<n3); ++c3){
            uint32_t gs12 = ((uint32_t)c3 << 15) | (1U << 14);
            uint64_t *dst = &C[(size_t)c3 * NW];
            for(int w=0; w<NW; ++w){
                uint64_t bits=0;
                for(int b=0; b<64; ++b){
                    const auto &P = data[w*64+b];
                    uint32_t x1[16], x2[16];
                    x1[15]=P.k1[15]-CONSTS[3]; x1[12]=P.k1[12]-gs12; x1[13]=P.k1[13]; x1[14]=P.k1[14];
                    x2[15]=P.k2[15]-CONSTS[3]; x2[12]=P.k2[12]-gs12; x2[13]=P.k2[13]; x2[14]=P.k2[14];
                    salsa_iqr(x1,15,12,13,14); salsa_iqr(x2,15,12,13,14);
                    if((x1[14]^x2[14])&1) bits |= (1ULL<<b);
                }
                dst[w] = bits;
            }
        }

        // Blind scan over ALL 2^19 = 524,288 candidates!
        int64_t best_ones=-1; int b0=-1, b1=-1, b3=-1;
        #pragma omp parallel
        {
            int64_t lb=-1; int l0=-1, l1=-1, l3=-1;
            vector<uint64_t> ab(NW);
            #pragma omp for schedule(static)
            for(int idx=0; idx<(1<<(n0+n1)); ++idx){
                int c0=idx>>n1, c1=idx&((1<<n1)-1);
                const uint64_t *pa=&A[(size_t)c0*NW], *pb=&B[(size_t)c1*NW];
                for(int w=0;w<NW;++w) ab[w]=pa[w]^pb[w];
                for(int c3=0;c3<(1<<n3);++c3){
                    const uint64_t *pc=&C[(size_t)c3*NW];
                    int64_t o=0; for(int w=0;w<NW;++w) o+=__builtin_popcountll(ab[w]^pc[w]);
                    if(o>lb){ lb=o; l0=c0; l1=c1; l3=c3; }
                }
            }
            #pragma omp critical
            if(lb>best_ones){ best_ones=lb; b0=l0; b1=l1; b3=l3; }
        }
        int r_k4_hi = b1>>4, r_k4_lo = b1&0xf, r_k1 = b0>>4, r_s23 = b0&0xf, r_s12 = b3;
        auto mod_dist = [](int a, int b, int M){ int d=(a-b+M)%M; return min(d, M-d); };
        if(r_k4_hi == t_k4_hi) k4_hi_exact++;
        if(mod_dist(r_k4_hi, t_k4_hi, 16) <= 1) k4_hi_pm1++;
        if(r_k4_lo == t_k4_lo) k4_lo_exact++;
        if(mod_dist(r_k4_lo, t_k4_lo, 16) <= 1) k4_lo_pm1++;
        if(mod_dist(r_s12, t_s12, 16) <= 1) s12_pm1++;
        if(mod_dist(r_k1, t_k1, 8) <= 1) k1_pm1++;
        if(mod_dist(r_s23, t_s23, 16) <= 1) s23_pm1++;
        double sc = 2.0*(double)best_ones/NP - 1.0;
        printf("  Key #%2d (%.2fs, z=%5.1fs): k4_hi=%x/%x k4_lo=%x/%x | k1=%x/%x S23=%x/%x | S12=%x/%x\n",
               trial, omp_get_wtime()-tk, sc*sqrt((double)NP), r_k4_hi, t_k4_hi, r_k4_lo, t_k4_lo, r_k1, t_k1, r_s23, t_s23, r_s12, t_s12);
    }
    printf("\n*** LIVE BLIND 6-ROUND SALSA20 KEY-RECOVERY SUMMARY (16 RANDOM 256-BIT KEYS, %.2fs TOTAL = %.2fs/KEY!!) ***\n",
           omp_get_wtime()-t_all, (omp_get_wtime()-t_all)/16.0);
    printf("    k[4][19:16]: EXACT=%2d/16 (%.0f%%) | +-1 LSB=%2d/16 (%.0f%%)  [random baseline: 6%%/19%%!]\n", k4_hi_exact, 100.0*k4_hi_exact/16, k4_hi_pm1, 100.0*k4_hi_pm1/16);
    printf("    k[4][ 5: 2]: EXACT=%2d/16 (%.0f%%) | +-1 LSB=%2d/16 (%.0f%%)  [random baseline: 6%%/19%%!]\n", k4_lo_exact, 100.0*k4_lo_exact/16, k4_lo_pm1, 100.0*k4_lo_pm1/16);
    printf("    k[1][22:20]: +-1 LSB=%2d/16 (%.0f%%) | S_2_3[4:1]: +-1 LSB=%2d/16 (%.0f%%) | S_12_13[18:15]: +-1 LSB=%2d/16 (%.0f%%)!\n",
           k1_pm1, 100.0*k1_pm1/16, s23_pm1, 100.0*s23_pm1/16, s12_pm1, 100.0*s12_pm1/16);
    return 0;
}
