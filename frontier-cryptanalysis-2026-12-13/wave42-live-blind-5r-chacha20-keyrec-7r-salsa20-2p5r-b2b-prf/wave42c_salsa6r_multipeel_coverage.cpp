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
static const uint32_t MASKS[5][16] = {
  {0,0,0,0,0,0,0,1,0,0,0,1,0,0,0,0x40000U},
  {0x40000U,0,0,0,0,0,0,0,1,0,0,0,1,0,0,0},
  {0,1,0,0,0,0x40000U,0,0,0,0,0,0,0,1,0,0},
  {0,0,1,0,0,0,0x2000U,0,0,0,0,0,0,0,1,0},
  {0,0,1,0,0,0,1,0,0,0,0x40000U,0,0,0,0,0}
};
int main(){
    // Check which secret key words (out of all 8 words = 256 bits) are covered by ALL 5 W_ks=0 5r peels on 6r Salsa20!
    // First check best input word/bit for each of the 5 peels at 5r (N=2^16)!
    bool covered_bit[8][32]={{0}}; int n_active_peels=0;
    for(int m=0; m<5; ++m){
        double best_c=0; int bw=-1, bb=-1;
        for(int iw=6; iw<=9; ++iw){
            for(int ib=0; ib<32; ++ib){
                uint64_t N=1ULL<<14; int64_t ones=0;
                #pragma omp parallel reduction(+:ones)
                {
                    int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                    uint64_t rng=(0x42C5A00ULL ^ ((uint64_t)(m*256+iw*32+ib)<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                    for(uint64_t it=0;it<N/nt;++it){
                        uint32_t in1[16], in2[16];
                        in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                        static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                        for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                        memcpy(in2,in1,64); in2[iw]^=(1U<<ib);
                        salsa_r(in1,5); salsa_r(in2,5);
                        int p=0; for(int i=0;i<16;++i) if(MASKS[m][i]) p^=__builtin_parity((in1[i]^in2[i])&MASKS[m][i]);
                        ones+=p;
                    }
                }
                double c=1.0-2.0*(double)ones/N;
                if(fabs(c)>fabs(best_c)){ best_c=c; bw=iw; bb=ib; }
            }
        }
        printf("  Peel #%d: BEST 5r input = in[%d].b%2d -> corr=%+.5f (%.1f sigma) | sig key bits (gamma<0.5):", m, bw, bb, best_c, fabs(best_c)*sqrt(16384.0));
        if(fabs(best_c) > 0.03){
            n_active_peels++;
            int cnt_s=0;
            for(int wi=0; wi<8; ++wi){
                int wcnt=0;
                for(int kb=0; kb<32; ++kb){
                    uint64_t N=1ULL<<12; int64_t ag=0;
                    uint64_t rng=(0x42C6A00ULL ^ ((uint64_t)(m*512+wi*32+kb)<<36))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                    int kw=SK_SALSA[wi];
                    for(uint64_t it=0;it<N;++it){
                        uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                        in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                        static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                        for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                        memcpy(in2,in1,64); in2[bw]^=(1U<<bb);
                        memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,6); salsa_r(z2,6);
                        for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                        salsa_inv_row(t1); salsa_inv_row(t2);
                        int pt=0; for(int i=0;i<16;++i) if(MASKS[m][i]) pt^=__builtin_parity((t1[i]^t2[i])&MASKS[m][i]);
                        for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==bw)?in2[bw]:kg); }
                        salsa_inv_row(g1); salsa_inv_row(g2);
                        int pf=0; for(int i=0;i<16;++i) if(MASKS[m][i]) pf^=__builtin_parity((g1[i]^g2[i])&MASKS[m][i]);
                        ag += (pt==pf);
                    }
                    double g = 2.0*(double)ag/N - 1.0;
                    if(g < 0.50){ covered_bit[wi][kb]=true; cnt_s++; wcnt++; }
                }
                if(wcnt>0) printf(" k[%d](%db)", SK_SALSA[wi], wcnt);
            }
            printf(" [tot=%d]\n", cnt_s);
        } else {
            printf(" (weak)\n");
        }
    }
    int tot_cov=0, words_cov=0;
    for(int wi=0; wi<8; ++wi){
        int wc=0; for(int kb=0;kb<32;++kb) if(covered_bit[wi][kb]) wc++;
        if(wc>0) words_cov++; tot_cov+=wc;
    }
    printf("  MULTI-PEEL UNION COVERAGE ON 6r SALSA20 (%d active peels): %d / 256 DISTINCT SECRET KEY BITS across %d / 8 KEY WORDS!!\n",
           n_active_peels, tot_cov, words_cov);
    return 0;
}
