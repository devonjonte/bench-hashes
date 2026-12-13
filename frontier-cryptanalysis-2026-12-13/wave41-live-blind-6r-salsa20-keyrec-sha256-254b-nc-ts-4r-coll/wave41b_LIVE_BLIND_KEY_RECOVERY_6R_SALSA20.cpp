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
static inline void salsa_inv_row(uint32_t x[16]){
    salsa_iqr(x,0,1,2,3); salsa_iqr(x,5,6,7,4); salsa_iqr(x,10,11,8,9); salsa_iqr(x,15,12,13,14);
}

int main(){
    // 1. Causal check: verify TRUE 5r Salsa20 distinguisher (in[8].b0 -> {2:1, 6:0x2000, 14:1}) via 6r backward Row6 inverse!
    // Also scan ALL 128 public bits? No, Wave 27B used in[8].b0 (check in[6..9].b0 to confirm exact winning bit!).
    int win_iw = 8; double win_c = 0;
    for(int iw=6; iw<=9; ++iw){
        uint64_t N=1ULL<<18; int64_t ones=0;
        #pragma omp parallel reduction(+:ones)
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x41B65A0ULL ^ ((uint64_t)iw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0;it<N/nt;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16];
                in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[iw]^=1U;
                memcpy(z1,in1,64); memcpy(z2,in2,64);
                salsa_r(z1,6); salsa_r(z2,6);
                salsa_inv_row(z1); salsa_inv_row(z2);
                ones += ((z1[2]^z2[2])&1) ^ __builtin_parity((z1[6]^z2[6])&0x2000U) ^ ((z1[14]^z2[14])&1);
            }
        }
        double c = 1.0 - 2.0*(double)ones/N;
        printf("  6r->5r Salsa20 check in[%d].b0 -> {2:1, 6:0x2000, 14:1}: corr=%+.6f (%.1f SIGMA!)\n", iw, c, fabs(c)*sqrt((double)N));
        if(fabs(c) > fabs(win_c)){ win_c = c; win_iw = iw; }
    }
    int sign_dir = (win_c >= 0) ? 1 : -1;

    // 2. Measure EXACT 256-bit PNB neutrality spectrum gamma_i for {2:1, 6:0x2000, 14:1} on 6r Salsa20!
    vector<pair<double,int>> gam(256);
    #pragma omp parallel for schedule(dynamic)
    for(int bit=0; bit<256; ++bit){
        uint64_t N = 1ULL<<14; int64_t agree = 0;
        uint64_t rng = (0x41B6A30ULL ^ ((uint64_t)bit<<40)) * 0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
        int kw = SK_SALSA[bit/32], kb = bit%32;
        for(uint64_t it=0; it<N; ++it){
            uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
            in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
            static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
            for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
            memcpy(in2,in1,64); in2[win_iw]^=1U;
            memcpy(z1,in1,64); memcpy(z2,in2,64);
            salsa_r(z1,6); salsa_r(z2,6);
            for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
            salsa_inv_row(t1); salsa_inv_row(t2);
            int p_true = ((t1[2]^t2[2])&1) ^ __builtin_parity((t1[6]^t2[6])&0x2000U) ^ ((t1[14]^t2[14])&1);
            for(int i=0;i<16;++i){
                uint32_t kg = in1[i] ^ ((i==kw)?(1U<<kb):0U);
                g1[i] = k1[i] - kg;
                g2[i] = k2[i] - ((i==win_iw)?in2[win_iw]:kg);
            }
            salsa_inv_row(g1); salsa_inv_row(g2);
            int p_flip = ((g1[2]^g2[2])&1) ^ __builtin_parity((g1[6]^g2[6])&0x2000U) ^ ((g1[14]^g2[14])&1);
            agree += (p_true == p_flip);
        }
        gam[bit] = {2.0*(double)agree/N - 1.0, bit};
    }
    sort(gam.begin(), gam.end());
    int n_ex1=0, n_g08=0, n_g05=0;
    for(auto &p : gam){ if(p.first>0.9999) n_ex1++; if(p.first>=0.80) n_g08++; if(p.first>=0.50) n_g05++; }
    printf("\n=== 6r SALSA20 EXACT PNB SPECTRUM (in[%d].b0, base 5r=%+.5f): exact-1.0=%d/256 | >=0.8: %d/256 | >=0.5: %d/256 | SIGNIFICANT (<0.5): %d/256 ===\n",
           win_iw, win_c, n_ex1, n_g08, n_g05, 256-n_g05);
    printf("  Top 20 significant key bits:");
    for(int i=0;i<20;++i) printf(" k[%d].b%d(%.2f)", SK_SALSA[gam[i].second/32], gam[i].second%32, gam[i].first);
    printf("\n");

    // 3. Measure EXACT JOINT BACKWARD BIAS eps_joint for nsig = 10, 12, 14, 16, 20, 24 (setting ALL remaining 256-nsig PNBs to 0!!)!
    for(int nsig : {10, 12, 14, 16, 20, 24}){
        uint64_t N=1ULL<<21; int64_t ones=0;
        #pragma omp parallel reduction(+:ones)
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x41B6E00ULL ^ ((uint64_t)nsig<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0;it<N/nt;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[win_iw]^=1U;
                memcpy(z1,in1,64); memcpy(z2,in2,64);
                salsa_r(z1,6); salsa_r(z2,6);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                for(int w : SK_SALSA) gkey[w]=0U;
                for(int j=0;j<nsig;++j){ int b=gam[j].second; int kw=SK_SALSA[b/32], kb=b%32; gkey[kw] |= (in1[kw] & (1U<<kb)); }
                for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==win_iw)?in2[win_iw]:gkey[i]); }
                salsa_inv_row(g1); salsa_inv_row(g2);
                ones += ((g1[2]^g2[2])&1) ^ __builtin_parity((g1[6]^g2[6])&0x2000U) ^ ((g1[14]^g2[14])&1);
            }
        }
        double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
        printf("  6r Salsa20 JOINT BACKWARD BIAS (nsig=%2d true, %d PNBs=0, N=2^21): corr=%+.6f (2^%.2f, %7.1f SIGMA!!)\n",
               nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z);
    }

    // 4. LIVE BLIND SECRET-KEY RECOVERY OF 14 SIGNIFICANT KEY BITS (2^14 = 16,384 CANDIDATES, ALL OTHER 242 KEY BITS = 0!!)
    //    ACROSS 10 COMPLETELY RANDOM 256-BIT SECRET KEYS ON REAL 6-ROUND SALSA20!!
    {
        const int NK = 14;
        const int NP = 1 << 17; // 131,072 chosen-nonce black-box 6r Salsa20 keystream pairs per key!
        printf("\n=== LIVE BLIND SECRET-KEY RECOVERY ON REAL 6-ROUND SALSA20 (NK=%d KEY BITS, 242 PNBs=0, N=%d PAIRS/KEY, 10 RANDOM KEYS!!) ===\n", NK, NP);
        int exact_keys = 0, tot_bits = 0; double t0 = omp_get_wtime();
        for(int trial=0; trial<10; ++trial){
            uint64_t krng = 0x41B65A20ULL ^ (uint64_t)(trial+1)*0xd1b54a32d192ed03ULL; krng=splitmix64(krng);
            uint32_t TRUE_K[16]={0};
            for(int w : SK_SALSA) TRUE_K[w]=(uint32_t)splitmix64(krng);
            uint32_t true_sig = 0;
            for(int j=0;j<NK;++j){ int b=gam[j].second; if((TRUE_K[SK_SALSA[b/32]]>>(b%32))&1) true_sig|=(1U<<j); }

            struct Pair { uint32_t k1[16], k2[16], pub[4]; };
            vector<Pair> data(NP);
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x41B60001ULL ^ ((uint64_t)trial<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                int lo=tid*(NP/nt), hi=(tid==nt-1)?NP:(tid+1)*(NP/nt);
                for(int idx=lo; idx<hi; ++idx){
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    for(int w : SK_SALSA) in1[w]=TRUE_K[w];
                    for(int i=0;i<4;++i) in1[6+i]=data[idx].pub[i]=(uint32_t)splitmix64(rng);
                    memcpy(in2,in1,64); in2[win_iw]^=1U;
                    memcpy(z1,in1,64); memcpy(z2,in2,64);
                    salsa_r(z1,6); salsa_r(z2,6);
                    for(int i=0;i<16;++i){ data[idx].k1[i]=z1[i]+in1[i]; data[idx].k2[i]=z2[i]+in2[i]; }
                }
            }
            vector<double> scores(1<<NK);
            #pragma omp parallel for schedule(static)
            for(int cand=0; cand<(1<<NK); ++cand){
                uint32_t gk[16]={0};
                for(int j=0;j<NK;++j) if((cand>>j)&1){ int b=gam[j].second; gk[SK_SALSA[b/32]]|=(1U<<(b%32)); }
                int64_t ones=0;
                for(int idx=0; idx<NP; ++idx){
                    const auto &P = data[idx];
                    auto inv_bit = [&](const uint32_t K[16], bool flip){
                        uint32_t x[16];
                        x[0]=K[0]-CONSTS[0]; x[5]=K[5]-CONSTS[1]; x[10]=K[10]-CONSTS[2]; x[15]=K[15]-CONSTS[3];
                        for(int w : SK_SALSA) x[w]=K[w]-gk[w];
                        for(int i=0;i<4;++i) x[6+i]=K[6+i]-(P.pub[i]^((flip && (6+i)==win_iw)?1U:0U));
                        // Only invert the 3 rows touching words 2, 6, 14!
                        salsa_iqr(x,0,1,2,3); salsa_iqr(x,5,6,7,4); salsa_iqr(x,15,12,13,14);
                        return (x[2]&1) ^ __builtin_parity(x[6]&0x2000U) ^ (x[14]&1);
                    };
                    ones += (inv_bit(P.k1, false) ^ inv_bit(P.k2, true));
                }
                scores[cand] = sign_dir * (1.0 - 2.0*(double)ones/NP);
            }
            double best_sc=-1e9, true_sc=scores[true_sig]; int best_cand=-1, rank_true=1;
            for(int cand=0; cand<(1<<NK); ++cand){
                if(scores[cand]>best_sc){ best_sc=scores[cand]; best_cand=cand; }
                if(scores[cand]>true_sc) rank_true++;
            }
            int right = NK - __builtin_popcount((uint32_t)(best_cand ^ true_sig));
            tot_bits += right; if(best_cand == (int)true_sig) exact_keys++;
            printf("  Key #%d: true=0x%04x (sc=%+.5f, rank=%4d/16384) | recovered=0x%04x (sc=%+.5f) | %2d/%d bits exact!!\n",
                   trial, true_sig, true_sc, rank_true, best_cand, best_sc, right, NK);
        }
        printf("  *** LIVE 6r SALSA20 BLIND KEY RECOVERY (10 RANDOM KEYS, %.2fs): EXACT %d/%d KEYS = %d/10 | BITS = %d/%d (%.1f%%!!) ***\n",
               omp_get_wtime()-t0, NK, NK, exact_keys, tot_bits, 10*NK, 100.0*tot_bits/(10*NK));
    }
    return 0;
}
