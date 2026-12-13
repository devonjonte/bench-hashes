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
static inline void chacha_r(uint32_t x[16], int nr){
    for(int r=0;r<nr;++r){
        if((r&1)==0){ qr(x,0,4,8,12); qr(x,1,5,9,13); qr(x,2,6,10,14); qr(x,3,7,11,15); }
        else        { qr(x,0,5,10,15); qr(x,1,6,11,12); qr(x,2,7,8,13); qr(x,3,4,9,14); }
    }
}
static inline void half1_qr(uint32_t x[16], int a, int b, int c, int d){
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12);
}
int main(){
    // 1. CAUSAL VERIFICATION OF THE W_ks==1 1.5-ROUND LINEAR TRAIL (s_3.5 -> s_5_ks)!
    {
        uint64_t N=1ULL<<22; int64_t ones=0;
        #pragma omp parallel reduction(+:ones)
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng = 0x34DCC15ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0; it<N/nt; ++it){
                uint32_t s[16]; for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); s[2*i]=(uint32_t)r; s[2*i+1]=(uint32_t)(r>>32); }
                int pin = __builtin_parity(s[0]&0x1800000U) ^ __builtin_parity(s[5]&0x1000000U) ^ __builtin_parity(s[10]&1U) ^ __builtin_parity(s[15]&0x1000000U);
                // Apply half2-Diag4 + Col5
                auto h2=[&](int a,int b,int c,int d){ s[a]+=s[b]; s[d]=rol32(s[d]^s[a],8); s[c]+=s[d]; s[b]=rol32(s[b]^s[c],7); };
                h2(0,5,10,15); h2(1,6,11,12); h2(2,7,8,13); h2(3,4,9,14);
                qr(s,0,4,8,12); qr(s,1,5,9,13); qr(s,2,6,10,14); qr(s,3,7,11,15);
                int pout = __builtin_parity(s[2]&1U) ^ __builtin_parity(s[10]&1U) ^ __builtin_parity(s[14]&0x101U);
                ones += (pin ^ pout);
            }
        }
        double cor=1.0-2.0*(double)ones/(double)N, z=fabs(cor)*sqrt((double)N);
        printf("CAUSAL CHECK 1.5r TRAIL (s_3.5 -> s_5_ks, W_ks=1 => pred |corr|=0.500): emp=%+.6f (%.1f SIGMA!!)\n", cor, z);
    }

    // 2. TEST ALL 128 PUBLIC-NONCE INPUT BITS ON BOTH s_3.5 PARITY AND LIVE 5r UNKNOWN-KEY ChaCha20 KEYSTREAM (ALL 4 COL ROTATIONS)!
    // Notice g_5 = {2:1, 10:1, 14:0x101} is Col 2; rotating c in {0,1,2,3} gives {c:1, c+8:1, c+12:0x101}!
    // Wait: words c (const 0..3) and c+12 (pub 12..15) are public-subtracted; c+8 (secret 8..11) uses bit 0 directly!
    uint64_t N=1ULL<<23; double bz5=0, bz35=0; int bw5=-1, bb5=-1, bc5=-1, bw35=-1, bb35=-1, bc35=-1;
    for(int w=12; w<16; ++w){
        for(int b=0; b<32; ++b){
            int64_t c5[4]={0}, c35[4]={0};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x34DCC50ULL ^ ((uint64_t)(w*32+b)<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng=splitmix64(rng); int64_t l5[4]={0}, l35[4]={0}; uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t in1[16], in2[16], x1[16], x2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2, in1, 64); in2[w]^=(1U<<b);
                    memcpy(x1, in1, 64); memcpy(x2, in2, 64);
                    chacha_r(x1, 3); chacha_r(x2, 3);
                    half1_qr(x1,0,5,10,15); half1_qr(x1,1,6,11,12); half1_qr(x1,2,7,8,13); half1_qr(x1,3,4,9,14);
                    half1_qr(x2,0,5,10,15); half1_qr(x2,1,6,11,12); half1_qr(x2,2,7,8,13); half1_qr(x2,3,4,9,14);
                    // 4 diag rotations of g_3.5: diag d has (d, 4+(d+1)%4, 8+(d+2)%4, 12+(d+3)%4)
                    for(int d=0;d<4;++d){
                        int ia=d, ib=4+(d+1)%4, ic=8+(d+2)%4, id_=12+(d+3)%4;
                        l35[d] += __builtin_parity((x1[ia]^x2[ia])&0x1800000U) ^ __builtin_parity((x1[ib]^x2[ib])&0x1000000U)
                                ^ __builtin_parity((x1[ic]^x2[ic])&1U) ^ __builtin_parity((x1[id_]^x2[id_])&0x1000000U);
                    }
                    // Finish half2-Diag4 + Col5!
                    auto h2=[&](uint32_t s[16], int a,int b_,int c,int d){ s[a]+=s[b_]; s[d]=rol32(s[d]^s[a],8); s[c]+=s[d]; s[b_]=rol32(s[b_]^s[c],7); };
                    h2(x1,0,5,10,15); h2(x1,1,6,11,12); h2(x1,2,7,8,13); h2(x1,3,4,9,14);
                    h2(x2,0,5,10,15); h2(x2,1,6,11,12); h2(x2,2,7,8,13); h2(x2,3,4,9,14);
                    qr(x1,0,4,8,12); qr(x1,1,5,9,13); qr(x1,2,6,10,14); qr(x1,3,7,11,15);
                    qr(x2,0,4,8,12); qr(x2,1,5,9,13); qr(x2,2,6,10,14); qr(x2,3,7,11,15);
                    for(int c=0;c<4;++c){
                        uint32_t d0 = ((x1[c]+in1[c])-in1[c]) ^ ((x2[c]+in2[c])-in2[c]);
                        uint32_t d8 = (x1[c+8]+in1[c+8]) ^ (x2[c+8]+in2[c+8]);
                        uint32_t d12= ((x1[c+12]+in1[c+12])-in1[c+12]) ^ ((x2[c+12]+in2[c+12])-in2[c+12]);
                        l5[c] += __builtin_parity(d0&1U) ^ __builtin_parity(d8&1U) ^ __builtin_parity(d12&0x101U);
                    }
                }
                #pragma omp critical
                for(int c=0;c<4;++c){ c5[c]+=l5[c]; c35[c]+=l35[c]; }
            }
            for(int c=0;c<4;++c){
                double z35=fabs(1.0-2.0*(double)c35[c]/(double)N)*sqrt((double)N);
                double z5 =fabs(1.0-2.0*(double)c5[c]/(double)N)*sqrt((double)N);
                if(z35>bz35){ bz35=z35; bw35=w; bb35=b; bc35=c; }
                if(z5>bz5){ bz5=z5; bw5=w; bb5=b; bc5=c; }
            }
        }
    }
    printf("ALL 128 PUBLIC INPUTS x 4 ROTS (N=2^23): s_3.5 5-bit mask max=%.2f sigma (in[%d].b%d diag=%d) | LIVE 5r UNKNOWN-KEY ChaCha20 max=%.2f sigma (in[%d].b%d col=%d)\n",
           bz35, bw35, bb35, bc35, bz5, bw5, bb5, bc5);
    return 0;
}
