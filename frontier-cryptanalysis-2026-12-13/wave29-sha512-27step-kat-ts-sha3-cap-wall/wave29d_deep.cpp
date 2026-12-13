
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static inline void salsa_qr(uint32_t x[16], int a, int b, int c, int d){
    x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9); x[d]^=rol32(x[c]+x[b],13); x[a]^=rol32(x[d]+x[c],18);
}
static inline void salsa_rounds(uint32_t x[16], int nr){
    for(int r=0;r<nr;++r){
        if((r&1)==0){ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }
        else        { salsa_qr(x,0,1,2,3);  salsa_qr(x,5,6,7,4);  salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }
    }
}
static inline void chacha_qr(uint32_t x[16], int a, int b, int c, int d){
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],8);  x[c]+=x[d]; x[b]=rol32(x[b]^x[c],7);
}
static inline void chacha_rounds(uint32_t x[16], int nr){
    for(int r=0;r<nr;++r){
        if((r&1)==0){ chacha_qr(x,0,4,8,12); chacha_qr(x,1,5,9,13); chacha_qr(x,2,6,10,14); chacha_qr(x,3,7,11,15); }
        else        { chacha_qr(x,0,5,10,15); chacha_qr(x,1,6,11,12); chacha_qr(x,2,7,8,13); chacha_qr(x,3,4,9,14); }
    }
}
static const uint32_t CONSTS[4] = {0x61707865U, 0x3320646eU, 0x79622d32U, 0x6b206574U};
static const int NC = 12;
static const uint32_t CM[12][16] = { {65537U,0U,0U,0U,0U,0U,0U,0U,1U,0U,0U,0U,16777473U,0U,0U,0U}, {1U,0U,0U,0U,0U,0U,0U,0U,1U,0U,0U,0U,257U,0U,0U,0U}, {65536U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,16777216U,0U,0U,0U}, {0U,65537U,0U,0U,0U,0U,0U,0U,0U,1U,0U,0U,0U,16777473U,0U,0U}, {0U,1U,0U,0U,0U,0U,0U,0U,0U,1U,0U,0U,0U,257U,0U,0U}, {0U,65536U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,16777216U,0U,0U}, {0U,0U,65537U,0U,0U,0U,0U,0U,0U,0U,1U,0U,0U,0U,16777473U,0U}, {0U,0U,1U,0U,0U,0U,0U,0U,0U,0U,1U,0U,0U,0U,257U,0U}, {0U,0U,65536U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,16777216U,0U}, {0U,0U,0U,65537U,0U,0U,0U,0U,0U,0U,0U,1U,0U,0U,0U,16777473U}, {0U,0U,0U,1U,0U,0U,0U,0U,0U,0U,0U,1U,0U,0U,0U,257U}, {0U,0U,0U,65536U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,16777216U} };
static const int NS = 16;
static const uint32_t SM[16][16] = { {262144U,0U,1U,1U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U}, {0U,0U,0U,0U,0U,0U,128U,0U,0U,0U,0U,0U,0U,0U,0U,0U}, {0U,0U,0U,0U,0U,0U,1U,512U,0U,0U,0U,0U,0U,0U,0U,0U}, {0U,0U,0U,0U,0U,0U,129U,512U,0U,0U,0U,0U,0U,0U,0U,0U}, {0U,0U,0U,0U,1U,262144U,0U,1U,0U,0U,0U,0U,0U,0U,0U,0U}, {0U,0U,0U,0U,1U,262144U,128U,1U,0U,0U,0U,0U,0U,0U,0U,0U}, {0U,0U,0U,0U,1U,262144U,129U,513U,0U,0U,0U,0U,0U,0U,0U,0U}, {0U,0U,0U,0U,1U,262144U,1U,513U,0U,0U,0U,0U,0U,0U,0U,0U}, {0U,0U,0U,0U,0U,0U,0U,0U,513U,8192U,0U,0U,0U,0U,0U,0U}, {0U,0U,0U,0U,0U,0U,0U,0U,513U,1U,262144U,1U,0U,0U,0U,0U}, {0U,0U,0U,0U,0U,0U,0U,0U,0U,8193U,262144U,1U,0U,0U,0U,0U}, {0U,0U,0U,0U,0U,0U,0U,0U,512U,0U,0U,1U,0U,0U,0U,0U}, {0U,0U,0U,0U,0U,0U,0U,0U,1U,8192U,0U,1U,0U,0U,0U,0U}, {0U,0U,0U,0U,0U,0U,0U,0U,1U,1U,262144U,0U,0U,0U,0U,0U}, {0U,0U,0U,0U,0U,0U,0U,0U,512U,8193U,262144U,0U,0U,0U,0U,0U}, {0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,1U,1U,262144U} };
int main(){
    // 1. ChaCha20 5r ALL 12 W_ks==0 masks x ALL 128 single-bit pub inputs at N=2^25 (100%-disjoint!)
    {
        uint64_t N = 1ULL<<25; double bz=0, bc=0; int bw=-1, bb=-1, bk=-1, n6=0; double t0=omp_get_wtime();
        for(int pw=12; pw<=15; ++pw) for(int pb=0; pb<32; ++pb){
            int64_t cnt[16]={0};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x29DC5ULL ^ ((uint64_t)(pw*32+pb)<<32)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                int64_t lc[16]={0}; uint64_t chunk = N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], d[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2, in1, 64); in2[pw] ^= (1U<<pb);
                    memcpy(z1, in1, 64); memcpy(z2, in2, 64);
                    chacha_rounds(z1, 5); chacha_rounds(z2, 5);
                    for(int i=0;i<16;++i){ uint32_t kz1=z1[i]+in1[i], kz2=z2[i]+in2[i]; bool p=(i<4||i>=12); d[i]=(p?(kz1-in1[i]):kz1)^(p?(kz2-in2[i]):kz2); }
                    for(int k=0;k<NC;++k){ int par=0; for(int i=0;i<16;++i) if(CM[k][i]) par^=__builtin_parity(d[i]&CM[k][i]); lc[k]+=par; }
                }
                #pragma omp critical
                for(int k=0;k<NC;++k) cnt[k]+=lc[k];
            }
            for(int k=0;k<NC;++k){
                double cor=1.0-2.0*(double)cnt[k]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) n6++;
                if(z>bz){ bz=z; bc=cor; bw=pw; bb=pb; bk=k; }
            }
        }
        printf("  *** CHACHA20 5R UNKNOWN-KEY (ALL %d W_ks==0 masks x 128 inputs, N=2^25, %.2fs): %d/1536 >=6s | BEST: in[%d].b%d mask#%d corr=%+.7f (2^%.2f, %.2f SIGMA) ***\n",
               NC, omp_get_wtime()-t0, n6, bw, bb, bk, bc, log2(max(fabs(bc),1e-18)), bz);
    }
    // 2. Salsa20 6r ALL 16 W_ks==0 masks x ALL 128 single-bit pub inputs at N=2^25!
    {
        uint64_t N = 1ULL<<25; double bz=0, bc=0; int bw=-1, bb=-1, bk=-1, n6=0; double t0=omp_get_wtime();
        for(int pw=6; pw<=9; ++pw) for(int pb=0; pb<32; ++pb){
            int64_t cnt[20]={0};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x29D56ULL ^ ((uint64_t)(pw*32+pb)<<32)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                int64_t lc[20]={0}; uint64_t chunk = N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], d[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    for(int i=0;i<6;++i){
                        uint64_t r=splitmix64(rng);
                        static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                        in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32);
                    }
                    memcpy(in2, in1, 64); in2[pw] ^= (1U<<pb);
                    memcpy(z1, in1, 64); memcpy(z2, in2, 64);
                    salsa_rounds(z1, 6); salsa_rounds(z2, 6);
                    for(int i=0;i<16;++i){ uint32_t kz1=z1[i]+in1[i], kz2=z2[i]+in2[i]; bool p=(i==0||i==5||i==6||i==7||i==8||i==9||i==10||i==15); d[i]=(p?(kz1-in1[i]):kz1)^(p?(kz2-in2[i]):kz2); }
                    for(int k=0;k<NS;++k){ int par=0; for(int i=0;i<16;++i) if(SM[k][i]) par^=__builtin_parity(d[i]&SM[k][i]); lc[k]+=par; }
                }
                #pragma omp critical
                for(int k=0;k<NS;++k) cnt[k]+=lc[k];
            }
            for(int k=0;k<NS;++k){
                double cor=1.0-2.0*(double)cnt[k]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) n6++;
                if(z>bz){ bz=z; bc=cor; bw=pw; bb=pb; bk=k; }
            }
        }
        printf("  *** SALSA20 6R UNKNOWN-KEY (ALL %d W_ks==0 masks x 128 inputs, N=2^25, %.2fs): %d/2048 >=6s | BEST: in[%d].b%d mask#%d corr=%+.7f (2^%.2f, %.2f SIGMA) ***\n",
               NS, omp_get_wtime()-t0, n6, bw, bb, bk, bc, log2(max(fabs(bc),1e-18)), bz);
    }
    return 0;
}
