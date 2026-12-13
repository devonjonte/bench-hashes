
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t CONSTS[4]={0x61707865U,0x3320646eU,0x79622d32U,0x6b206574U};
static const bool IS_PUB[16]={1,0,0,0,0,1,1,1,1,1,1,0,0,0,0,1};
static inline void salsa_qr(uint32_t x[16], int a, int b, int c, int d){
    x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9); x[d]^=rol32(x[c]+x[b],13); x[a]^=rol32(x[d]+x[c],18);
}
static inline void salsa_h2(uint32_t x[16], int a, int b, int c, int d){
    x[d]^=rol32(x[c]+x[b],13); x[a]^=rol32(x[d]+x[c],18);
}
static inline void salsa_rounds(uint32_t x[16], int nr){
    for(int r=0;r<nr;++r){
        if((r&1)==0){ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }
        else        { salsa_qr(x,0,1,2,3);  salsa_qr(x,5,6,7,4);  salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }
    }
}
static const int NM = 1;
static const int IN_BIT[NM][2] = {{9,13}};
static const uint32_t G6[NM][16] = {
  {0x00000000U,0x00000000U,0x00000000U,0x00000000U,0x00000000U,0x00000000U,0x00000000U,0x00000000U,0x00000001U,0x00002000U,0x00000000U,0x00000001U,0x00000000U,0x00000000U,0x00000000U,0x00000000U}
};

int main(){
    // 1. CAUSAL VERIFICATION: EVERY W_ks==0 1.5-ROUND PEEL MUST EQUAL EXACT +-1.000000 ON s_4.5 -> s_6_ks!
    {
        uint64_t rng = 0x35C5A6CAULL;
        for(int m=0; m<NM; ++m){
            int match = 0;
            for(int it=0; it<4096; ++it){
                uint32_t s[16]; for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); s[2*i]=(uint32_t)r; s[2*i+1]=(uint32_t)(r>>32); }
                int pin = (s[IN_BIT[m][0]] >> IN_BIT[m][1]) & 1;
                // Apply half2-Col5 + full-Row6!
                salsa_h2(s,0,4,8,12); salsa_h2(s,5,9,13,1); salsa_h2(s,10,14,2,6); salsa_h2(s,15,3,7,11);
                salsa_qr(s,0,1,2,3); salsa_qr(s,5,6,7,4); salsa_qr(s,10,11,8,9); salsa_qr(s,15,12,13,14);
                int pout = 0;
                for(int i=0;i<16;++i) if(G6[m][i]) pout ^= __builtin_parity(s[i] & G6[m][i]);
                if(pin == pout) match++;
            }
            assert(match == 4096 || match == 0);
        }
        printf("CAUSAL CHECK PASSED: ALL %d / %d 1.5-ROUND SALSA20 PEELS ARE EXACT 4096/4096 (|corr| == 1.000000)!!\n\n", NM, NM);
    }

    // 2. SCAN ALL 128 PUBLIC NONCE/COUNTER INPUT BITS (in[6..9].b0..31) x ALL NM W_ks==0 PEELS ON LIVE UNKNOWN-KEY 6r SALSA20 KEYSTREAM!
    uint64_t N = 1ULL<<22;
    double best_z = 0, best_c = 0; int bw=-1, bb=-1, bm=-1, n6=0;
    double t0 = omp_get_wtime();
    for(int w=6; w<=9; ++w){
        for(int b=0; b<32; ++b){
            int64_t cnt[64]={0};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x35C65A20ULL ^ ((uint64_t)(w*32+b)<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng=splitmix64(rng); int64_t lc[64]={0}; uint64_t chunk=N/nt;
                for(uint64_t it=0; it<chunk; ++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                    memcpy(in2, in1, 64); in2[w]^=(1U<<b);
                    memcpy(z1, in1, 64); memcpy(z2, in2, 64);
                    salsa_rounds(z1, 6); salsa_rounds(z2, 6);
                    // True unknown-key keystream K_i = z_i + in_i; attacker subtracts known public words (IS_PUB[i]) ONLY!
                    uint32_t d[16];
                    for(int i=0;i<16;++i){
                        uint32_t k1=z1[i]+in1[i], k2=z2[i]+in2[i];
                        if(IS_PUB[i]) d[i] = (k1 - in1[i]) ^ (k2 - in2[i]);
                        else          d[i] = k1 ^ k2; // secret key word: ONLY bit 0 of G6[m][i] is ever nonzero!
                    }
                    for(int m=0; m<NM; ++m){
                        int par=0;
                        for(int i=0;i<16;++i) if(G6[m][i]) par ^= __builtin_parity(d[i] & G6[m][i]);
                        lc[m] += par;
                    }
                }
                #pragma omp critical
                for(int m=0; m<NM; ++m) cnt[m]+=lc[m];
            }
            for(int m=0; m<NM; ++m){
                double cor=1.0-2.0*(double)cnt[m]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0){
                    n6++;
                    printf("  *** LIVE 6r UNKNOWN-KEY SALSA20 HIT!! in[%d].b%2d mask #%2d (s_4.5[%d].b%d): corr=%+.7f (2^%.2f, %7.1f SIGMA!!) ***\n",
                           w, b, m, IN_BIT[m][0], IN_BIT[m][1], cor, log2(fabs(cor)), z);
                }
                if(z>best_z){ best_z=z; best_c=cor; bw=w; bb=b; bm=m; }
            }
        }
    }
    printf("\nSCAN COMPLETE (%.2fs, %d combos, N=2^22): %d hits >= 6s | BEST: in[%d].b%d mask #%d (s_4.5[%d].b%d) corr=%+.7f (2^%.2f, %.2f SIGMA!!)\n",
           omp_get_wtime()-t0, 128*NM, n6, bw, bb, bm, IN_BIT[bm][0], IN_BIT[bm][1], best_c, log2(max(fabs(best_c),1e-18)), best_z);

    // 3. If ANY hit >= 6 sigma, immediately run FRESH-SEED N=2^27 CONFIRMATION + MATCHED CONTROL!
    if(best_z >= 6.0){
        uint64_t N2 = 1ULL<<27;
        for(int ctrl=0; ctrl<2; ++ctrl){
            int64_t ones=0; double ts=omp_get_wtime();
            int tw = (ctrl==0) ? bw : ((bw==9)?6:bw+1);
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(ctrl==0?0x35C6C0F1ULL:0x35C6C721ULL) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng=splitmix64(rng); uint64_t chunk=N2/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                    memcpy(in2, in1, 64); in2[tw]^=(1U<<bb);
                    memcpy(z1, in1, 64); memcpy(z2, in2, 64);
                    salsa_rounds(z1, 6); salsa_rounds(z2, 6);
                    int par=0;
                    for(int i=0;i<16;++i) if(G6[bm][i]){
                        uint32_t k1=z1[i]+in1[i], k2=z2[i]+in2[i];
                        uint32_t di = IS_PUB[i] ? ((k1-in1[i])^(k2-in2[i])) : (k1^k2);
                        par ^= __builtin_parity(di & G6[bm][i]);
                    }
                    ones += par;
                }
            }
            double cor=1.0-2.0*(double)ones/(double)N2, z=fabs(cor)*sqrt((double)N2);
            printf("  *** %s (N=2^27, %.2fs): in[%d].b%d mask #%d -> corr=%+.7f (2^%.2f, %8.1f SIGMA!!) ***\n",
                   ctrl==0?"FRESH CONFIRMATION 6r UNKNOWN-KEY SALSA20":"MATCHED CONTROL (shifted nonce word)",
                   omp_get_wtime()-ts, tw, bb, bm, cor, log2(max(fabs(cor),1e-18)), z);
        }
    }
    return 0;
}
