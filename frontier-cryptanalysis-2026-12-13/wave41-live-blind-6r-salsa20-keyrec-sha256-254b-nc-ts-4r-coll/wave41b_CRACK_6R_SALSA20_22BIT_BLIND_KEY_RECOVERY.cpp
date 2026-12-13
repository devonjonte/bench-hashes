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
    // First compute exact 256-bit PNB neutrality spectrum (reusing exact Row6 inverse for {2:1, 6:0x2000, 14:1}!)
    vector<pair<double,int>> gam(256);
    #pragma omp parallel for schedule(dynamic)
    for(int bit=0; bit<256; ++bit){
        uint64_t N=1ULL<<14; int64_t agree=0;
        uint64_t rng=(0x41B6A30ULL ^ ((uint64_t)bit<<40)) * 0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
        int kw=SK_SALSA[bit/32], kb=bit%32;
        for(uint64_t it=0;it<N;++it){
            uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
            in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
            static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
            for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
            memcpy(in2,in1,64); in2[8]^=1U;
            memcpy(z1,in1,64); memcpy(z2,in2,64);
            salsa_r(z1,6); salsa_r(z2,6);
            for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
            salsa_iqr(t1,0,1,2,3); salsa_iqr(t1,5,6,7,4); salsa_iqr(t1,15,12,13,14);
            salsa_iqr(t2,0,1,2,3); salsa_iqr(t2,5,6,7,4); salsa_iqr(t2,15,12,13,14);
            int p_true = ((t1[2]^t2[2])&1) ^ __builtin_parity((t1[6]^t2[6])&0x2000U) ^ ((t1[14]^t2[14])&1);
            for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==8)?in2[8]:kg); }
            salsa_iqr(g1,0,1,2,3); salsa_iqr(g1,5,6,7,4); salsa_iqr(g1,15,12,13,14);
            salsa_iqr(g2,0,1,2,3); salsa_iqr(g2,5,6,7,4); salsa_iqr(g2,15,12,13,14);
            int p_flip = ((g1[2]^g2[2])&1) ^ __builtin_parity((g1[6]^g2[6])&0x2000U) ^ ((g1[14]^g2[14])&1);
            agree += (p_true == p_flip);
        }
        gam[bit] = {2.0*(double)agree/N - 1.0, bit};
    }
    sort(gam.begin(), gam.end());

    // Partition the top NK=23 significant secret key bits into the 3 COMPLETELY INDEPENDENT Row6 groups:
    // Row 0: words {1, 2, 3} -> bit x[2].b0
    // Row 1: word  {4}       -> bit x[6].b13
    // Row 3: words {12, 13, 14} -> bit x[14].b0
    const int NK = 23;
    vector<pair<int,int>> R0, R1, R3;
    printf("Partitioning top %d significant secret key bits of 6-round Salsa20 across 3 independent Row6 rows:\n", NK);
    for(int i=0; i<NK; ++i){
        int kw = SK_SALSA[gam[i].second/32], kb = gam[i].second%32;
        if(kw==1 || kw==2 || kw==3) R0.push_back({kw, kb});
        else if(kw==4)              R1.push_back({kw, kb});
        else if(kw==12||kw==13||kw==14) R3.push_back({kw, kb});
        else assert(false);
    }
    int n0=R0.size(), n1=R1.size(), n3=R3.size();
    printf("  Row0 (k[1,2,3]): %d bits | Row1 (k[4]): %d bits | Row3 (k[12,13,14]): %d bits | TOTAL = %d bits (2^%d = %d candidates, 233 PNBs = 0!!)\n\n",
           n0, n1, n3, NK, NK, 1<<NK);

    // LIVE BLIND 23-BIT SECRET-KEY RECOVERY ACROSS 8 COMPLETELY RANDOM 256-BIT KEYS!!
    // N = 2^19 = 524,288 chosen-nonce black-box 6r Salsa20 keystream pairs per key (8,192 uint64_t words)!
    // Expected z-score of true 23-bit key: |corr| ~ 0.013 -> z ~ 0.013 * 724 ~ 9.4 SIGMA (far above 2^23 noise max ~5.2 sigma!!)!
    const int NP = 1 << 19;
    const int NW = NP / 64;
    int exact_keys = 0, tot_bits = 0; double t_all = omp_get_wtime();

    for(int trial=0; trial<8; ++trial){
        double tk = omp_get_wtime();
        uint64_t krng = 0x41B6C230ULL ^ (uint64_t)(trial+1)*0xd1b54a32d192ed03ULL; krng=splitmix64(krng);
        uint32_t TRUE_K[16]={0};
        for(int w : SK_SALSA) TRUE_K[w]=(uint32_t)splitmix64(krng);
        int t0_k=0, t1_k=0, t3_k=0;
        for(int j=0;j<n0;++j) if((TRUE_K[R0[j].first]>>R0[j].second)&1) t0_k|=(1<<j);
        for(int j=0;j<n1;++j) if((TRUE_K[R1[j].first]>>R1[j].second)&1) t1_k|=(1<<j);
        for(int j=0;j<n3;++j) if((TRUE_K[R3[j].first]>>R3[j].second)&1) t3_k|=(1<<j);

        // Generate NP black-box 6r Salsa20 keystream pairs (attacker ONLY sees keystream K1, K2 & public nonce pub!)
        struct RowData { uint32_t k1[16], k2[16], pub[4]; };
        vector<RowData> data(NP);
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x41B23001ULL ^ ((uint64_t)trial<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int lo=tid*(NP/nt), hi=(tid==nt-1)?NP:(tid+1)*(NP/nt);
            for(int idx=lo; idx<hi; ++idx){
                uint32_t in1[16], in2[16], z1[16], z2[16];
                in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                for(int w : SK_SALSA) in1[w]=TRUE_K[w];
                for(int i=0;i<4;++i) in1[6+i]=data[idx].pub[i]=(uint32_t)splitmix64(rng);
                memcpy(in2,in1,64); in2[8]^=1U;
                memcpy(z1,in1,64); memcpy(z2,in2,64);
                salsa_r(z1,6); salsa_r(z2,6);
                for(int i=0;i<16;++i){ data[idx].k1[i]=z1[i]+in1[i]; data[idx].k2[i]=z2[i]+in2[i]; }
            }
        }

        // Precompute bit-packed NW-word parity tables for Row0 (2^n0), Row1 (2^n1), Row3 (2^n3) independently!
        vector<uint64_t> A((size_t)(1<<n0)*NW, 0), B((size_t)(1<<n1)*NW, 0), C((size_t)(1<<n3)*NW, 0);
        #pragma omp parallel for schedule(static)
        for(int c0=0; c0<(1<<n0); ++c0){
            uint32_t gk[16]={0};
            for(int j=0;j<n0;++j) if((c0>>j)&1) gk[R0[j].first]|=(1U<<R0[j].second);
            uint64_t *dst = &A[(size_t)c0 * NW];
            for(int w=0; w<NW; ++w){
                uint64_t bits=0;
                for(int b=0; b<64; ++b){
                    const auto &P = data[w*64+b];
                    uint32_t x1[16], x2[16];
                    x1[0]=P.k1[0]-CONSTS[0]; x1[1]=P.k1[1]-gk[1]; x1[2]=P.k1[2]-gk[2]; x1[3]=P.k1[3]-gk[3];
                    x2[0]=P.k2[0]-CONSTS[0]; x2[1]=P.k2[1]-gk[1]; x2[2]=P.k2[2]-gk[2]; x2[3]=P.k2[3]-gk[3];
                    salsa_iqr(x1,0,1,2,3); salsa_iqr(x2,0,1,2,3);
                    if((x1[2]^x2[2])&1) bits |= (1ULL<<b);
                }
                dst[w] = bits;
            }
        }
        #pragma omp parallel for schedule(static)
        for(int c1=0; c1<(1<<n1); ++c1){
            uint32_t gk4=0;
            for(int j=0;j<n1;++j) if((c1>>j)&1) gk4|=(1U<<R1[j].second);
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
            uint32_t gk[16]={0};
            for(int j=0;j<n3;++j) if((c3>>j)&1) gk[R3[j].first]|=(1U<<R3[j].second);
            uint64_t *dst = &C[(size_t)c3 * NW];
            for(int w=0; w<NW; ++w){
                uint64_t bits=0;
                for(int b=0; b<64; ++b){
                    const auto &P = data[w*64+b];
                    uint32_t x1[16], x2[16];
                    x1[15]=P.k1[15]-CONSTS[3]; x1[12]=P.k1[12]-gk[12]; x1[13]=P.k1[13]-gk[13]; x1[14]=P.k1[14]-gk[14];
                    x2[15]=P.k2[15]-CONSTS[3]; x2[12]=P.k2[12]-gk[12]; x2[13]=P.k2[13]-gk[13]; x2[14]=P.k2[14]-gk[14];
                    salsa_iqr(x1,15,12,13,14); salsa_iqr(x2,15,12,13,14);
                    if((x1[14]^x2[14])&1) bits |= (1ULL<<b);
                }
                dst[w] = bits;
            }
        }

        // Exact score of true key (negative correlation -> maximize ones count, i.e. -(1 - 2*ones/NP) = 2*ones/NP - 1!)
        int64_t true_ones = 0;
        {
            const uint64_t *pa = &A[(size_t)t0_k*NW], *pb = &B[(size_t)t1_k*NW], *pc = &C[(size_t)t3_k*NW];
            for(int w=0; w<NW; ++w) true_ones += __builtin_popcountll(pa[w] ^ pb[w] ^ pc[w]);
        }

        // Exhaustive blind scan over ALL 2^NK = 8,388,608 candidates (c0, c1, c3)!!
        int64_t best_ones = -1; int b0=-1, b1=-1, b3=-1; int64_t better_cnt = 0;
        #pragma omp parallel reduction(+:better_cnt)
        {
            int64_t lbest = -1; int lb0=-1, lb1=-1, lb3=-1;
            vector<uint64_t> ab(NW);
            #pragma omp for schedule(static)
            for(int idx01 = 0; idx01 < (1<<(n0+n1)); ++idx01){
                int c0 = idx01 >> n1, c1 = idx01 & ((1<<n1)-1);
                const uint64_t *pa = &A[(size_t)c0*NW], *pb = &B[(size_t)c1*NW];
                for(int w=0; w<NW; ++w) ab[w] = pa[w] ^ pb[w];
                for(int c3 = 0; c3 < (1<<n3); ++c3){
                    const uint64_t *pc = &C[(size_t)c3*NW];
                    int64_t ones = 0;
                    for(int w=0; w<NW; ++w) ones += __builtin_popcountll(ab[w] ^ pc[w]);
                    if(ones > true_ones) better_cnt++;
                    if(ones > lbest){ lbest = ones; lb0=c0; lb1=c1; lb3=c3; }
                }
            }
            #pragma omp critical
            if(lbest > best_ones){ best_ones = lbest; b0=lb0; b1=lb1; b3=lb3; }
        }
        int right = NK - (__builtin_popcount((uint32_t)(b0^t0_k)) + __builtin_popcount((uint32_t)(b1^t1_k)) + __builtin_popcount((uint32_t)(b3^t3_k)));
        tot_bits += right;
        if(b0==t0_k && b1==t1_k && b3==t3_k) exact_keys++;
        double sc_true = 2.0*(double)true_ones/NP - 1.0, sc_best = 2.0*(double)best_ones/NP - 1.0;
        printf("  Key #%d (%.2fs): TRUE (%x,%x,%x) sc=%+.5f (%.1fs, RANK %lld / %d) | RECOVERED (%x,%x,%x) sc=%+.5f (%.1fs) | %2d/%d BITS EXACT!!\n",
               trial, omp_get_wtime()-tk, t0_k, t1_k, t3_k, sc_true, sc_true*sqrt((double)NP),
               (long long)(better_cnt+1), 1<<NK, b0, b1, b3, sc_best, sc_best*sqrt((double)NP), right, NK);
        fflush(stdout);
    }
    printf("\n*** GRAND RESULT: LIVE BLIND %d-BIT SECRET-KEY RECOVERY ON REAL 6-ROUND SALSA20 (8 RANDOM KEYS, %.2fs) ***\n", NK, omp_get_wtime()-t_all);
    printf("    EXACT %d/%d KEYS = %d / 8 | TOTAL RECOVERED KEY BITS = %d / %d (%.1f%%!!) ***\n",
           NK, NK, exact_keys, tot_bits, 8*NK, 100.0*tot_bits/(8*NK));
    return 0;
}
