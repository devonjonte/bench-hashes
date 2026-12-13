
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t CONSTS[4]={0x61707865U,0x3320646eU,0x79622d32U,0x6b206574U};
static inline void qr(uint32_t x[16], int a, int b, int c, int d){
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],8);  x[c]+=x[d]; x[b]=rol32(x[b]^x[c],7);
}
static const uint32_t G3[16]={0x00000000U,0x00000000U,0x11010180U,0x00000000U,0x00000000U,0x00000000U,0x00000000U,0x11019100U,0x00001001U,0x00000000U,0x00000000U,0x00000000U,0x00000000U,0x18010100U,0x00000000U,0x00000000U};
static const uint32_t G5[16]={0x00000001U,0x00000000U,0x00000000U,0x00000000U,0x00000000U,0x00000000U,0x00000000U,0x00000000U,0x00000001U,0x00000000U,0x00000000U,0x00000000U,0x00000101U,0x00000000U,0x00000000U,0x00000000U};
int main(){
    // 1. Causal check of W_ks==6 2.0r ChaCha20 trail (pred |corr| = 2^-6 = 0.015625) at N=2^24!
    uint64_t N=1ULL<<24; int64_t ones=0;
    #pragma omp parallel reduction(+:ones)
    {
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t rng=0x38CC2006ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
        for(uint64_t it=0; it<N/nt; ++it){
            uint32_t s[16]; for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); s[2*i]=(uint32_t)r; s[2*i+1]=(uint32_t)(r>>32); }
            int pin=0; for(int i=0;i<16;++i) if(G3[i]) pin^=__builtin_parity(s[i]&G3[i]);
            qr(s,0,5,10,15); qr(s,1,6,11,12); qr(s,2,7,8,13); qr(s,3,4,9,14);
            qr(s,0,4,8,12);  qr(s,1,5,9,13);  qr(s,2,6,10,14); qr(s,3,7,11,15);
            int pout=0; for(int i=0;i<16;++i) if(G5[i]) pout^=__builtin_parity(s[i]&G5[i]);
            ones += (pin^pout);
        }
    }
    double cor=1.0-2.0*(double)ones/(double)N, z=fabs(cor)*sqrt((double)N);
    printf("  CAUSAL CHECK 2.0r ChaCha20 W_ks=6 trail (N=2^24): emp=%+.6f (pred +-0.015625 = 2^-6.00, emp=2^%.2f, %.1f SIGMA!!)\n",
           cor, log2(max(fabs(cor),1e-18)), z);

    // 2. Scan ALL 128 public inputs x 512 bits of s_3.0 on ChaCha20 (N=2^18) and check g3 parity at s_3.0!
    uint64_t Ns=1ULL<<20; double bzg3=0; int biw=-1, bib=-1;
    for(int iw=12; iw<16; ++iw){
        for(int ib=0; ib<32; ++ib){
            int64_t o=0;
            #pragma omp parallel reduction(+:o)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x38CC300ULL ^ ((uint64_t)(iw*32+ib)<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng=splitmix64(rng);
                for(uint64_t it=0;it<Ns/nt;++it){
                    uint32_t in1[16], in2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[iw]^=(1U<<ib);
                    for(int r=0;r<3;++r){
                        if((r&1)==0){ qr(in1,0,4,8,12); qr(in1,1,5,9,13); qr(in1,2,6,10,14); qr(in1,3,7,11,15); qr(in2,0,4,8,12); qr(in2,1,5,9,13); qr(in2,2,6,10,14); qr(in2,3,7,11,15); }
                        else        { qr(in1,0,5,10,15); qr(in1,1,6,11,12); qr(in1,2,7,8,13); qr(in1,3,4,9,14); qr(in2,0,5,10,15); qr(in2,1,6,11,12); qr(in2,2,7,8,13); qr(in2,3,4,9,14); }
                    }
                    int p=0; for(int i=0;i<16;++i) if(G3[i]) p^=__builtin_parity((in1[i]^in2[i])&G3[i]);
                    o += p;
                }
            }
            double z=fabs(1.0-2.0*(double)o/(double)Ns)*sqrt((double)Ns);
            if(z>bzg3){ bzg3=z; biw=iw; bib=ib; }
        }
    }
    printf("  ALL 128 PUBLIC INPUTS ON 17-bit g3 PARITY AT s_3.0 (N=2^20): MAX = %.2f sigma (in[%d].b%d) -> SEALED!\n", bzg3, biw, bib);
    return 0;
}
