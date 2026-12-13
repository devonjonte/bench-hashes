
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t CONSTS[4]={0x61707865U,0x3320646eU,0x79622d32U,0x6b206574U};
static inline void salsa_qr(uint32_t x[16], int a, int b, int c, int d){
    x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9); x[d]^=rol32(x[c]+x[b],13); x[a]^=rol32(x[d]+x[c],18);
}
static inline void salsa_4r(uint32_t x[16]){
    for(int r=0;r<4;++r){
        if((r&1)==0){ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }
        else        { salsa_qr(x,0,1,2,3);  salsa_qr(x,5,6,7,4);  salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }
    }
}
int main(){
    uint64_t N = 1ULL<<18;
    bool hit[16][32]={{0}};
    double max_c[16][32]={{0}};
    for(int iw=6; iw<=9; ++iw){
        for(int ib=0; ib<32; ++ib){
            int64_t cnt[16][32]={{0}};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x36B405AULL ^ ((uint64_t)(iw*32+ib)<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng=splitmix64(rng); int64_t lc[16][32]={{0}}; uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t in1[16], in2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                    memcpy(in2, in1, 64); in2[iw]^=(1U<<ib);
                    salsa_4r(in1); salsa_4r(in2);
                    for(int ow=0;ow<16;++ow){ uint32_t d=in1[ow]^in2[ow]; for(int ob=0;ob<32;++ob) lc[ow][ob]+=(d>>ob)&1; }
                }
                #pragma omp critical
                for(int ow=0;ow<16;++ow) for(int ob=0;ob<32;++ob) cnt[ow][ob]+=lc[ow][ob];
            }
            for(int ow=0;ow<16;++ow) for(int ob=0;ob<32;++ob){
                double cor=1.0-2.0*(double)cnt[ow][ob]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=7.0){ hit[ow][ob]=true; if(fabs(cor)>max_c[ow][ob]) max_c[ow][ob]=fabs(cor); }
            }
        }
    }
    int tot=0;
    for(int ow=0;ow<16;++ow) for(int ob=0;ob<32;++ob) if(hit[ow][ob]){ tot++; printf("B:%d:%d:%.4f\n", ow, ob, max_c[ow][ob]); }
    printf("SUMMARY: %d / 512 distinct s_4.0 bits biased >= 7 sigma (N=2^18)\n", tot);
    return 0;
}
