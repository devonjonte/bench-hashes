#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t CONSTS[4]={0x61707865U,0x3320646eU,0x79622d32U,0x6b206574U};
static const int SK_SALSA[8]={1,2,3,4,11,12,13,14};

static inline void chacha_qr(uint32_t x[16], int a, int b, int c, int d){
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],8);  x[c]+=x[d]; x[b]=rol32(x[b]^x[c],7);
}
static inline void chacha_iqr(uint32_t x[16], int a, int b, int c, int d){
    x[b]=ror32(x[b],7)^x[c]; x[c]-=x[d]; x[d]=ror32(x[d],8)^x[a]; x[a]-=x[b];
    x[b]=ror32(x[b],12)^x[c]; x[c]-=x[d]; x[d]=ror32(x[d],16)^x[a]; x[a]-=x[b];
}
static inline void chacha_r(uint32_t x[16], int nr){
    for(int r=0;r<nr;++r){
        if((r&1)==0){ chacha_qr(x,0,4,8,12); chacha_qr(x,1,5,9,13); chacha_qr(x,2,6,10,14); chacha_qr(x,3,7,11,15); }
        else        { chacha_qr(x,0,5,10,15); chacha_qr(x,1,6,11,12); chacha_qr(x,2,7,8,13); chacha_qr(x,3,4,9,14); }
    }
}
static inline void chacha_inv_col(uint32_t x[16]){
    chacha_iqr(x,0,4,8,12); chacha_iqr(x,1,5,9,13); chacha_iqr(x,2,6,10,14); chacha_iqr(x,3,7,11,15);
}
static inline void chacha_inv_diag(uint32_t x[16]){
    chacha_iqr(x,0,5,10,15); chacha_iqr(x,1,6,11,12); chacha_iqr(x,2,7,8,13); chacha_iqr(x,3,4,9,14);
}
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
static inline void salsa_inv_col(uint32_t x[16]){
    salsa_iqr(x,0,4,8,12); salsa_iqr(x,5,9,13,1); salsa_iqr(x,10,14,2,6); salsa_iqr(x,15,3,7,11);
}
static inline void salsa_inv_row(uint32_t x[16]){
    salsa_iqr(x,0,1,2,3); salsa_iqr(x,5,6,7,4); salsa_iqr(x,10,11,8,9); salsa_iqr(x,15,12,13,14);
}
// SHA-256
static const uint32_t IV32[8]={0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const uint32_t K32[64]={
    0x428a2f98U,0x71374491U,0xb5c0fbcfU,0xe9b5dba5U,0x3956c25bU,0x59f111f1U,0x923f82a4U,0xab1c5ed5U,
    0xd807aa98U,0x12835b01U,0x243185beU,0x550c7dc3U,0x72be5d74U,0x80deb1feU,0x9bdc06a7U,0xc19bf174U,
    0xe49b69c1U,0xefbe4786U,0x0fc19dc6U,0x240ca1ccU,0x2de92c6fU,0x4a7484aaU,0x5cb0a9dcU,0x76f988daU,
    0x983e5152U,0xa831c66dU,0xb00327c8U,0xbf597fc7U,0xc6e00bf3U,0xd5a79147U,0x06ca6351U,0x14292967U,
    0x27b70a85U,0x2e1b2138U,0x4d2c6dfcU,0x53380d13U,0x650a7354U,0x766a0abbU,0x81c2c92eU,0x92722c85U,
    0xa2bfe8a1U,0xa81a664bU,0xc24b8b70U,0xc76c51a3U,0xd192e819U,0xd6990624U,0xf40e3585U,0x106aa070U,
    0x19a4c116U,0x1e376c08U,0x2748774cU,0x34b0bcb5U,0x391c0cb3U,0x4ed8aa4aU,0x5b9cca4fU,0x682e6ff3U,
    0x748f82eeU,0x78a5636fU,0x84c87814U,0x8cc70208U,0x90befffaU,0xa4506cebU,0xbef9a3f7U,0xc67178f2U
};
static inline uint32_t S0(uint32_t x){ return ror32(x,2)^ror32(x,13)^ror32(x,22); }
static inline uint32_t S1(uint32_t x){ return ror32(x,6)^ror32(x,11)^ror32(x,25); }
static inline uint32_t s0(uint32_t x){ return ror32(x,7)^ror32(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x){ return ror32(x,17)^ror32(x,19)^(x>>10); }
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^((~x)&z); }
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^(x&z)^(y&z); }
static inline void step32(uint32_t s[8], uint32_t k, uint32_t w){
    uint32_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+k+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}
static inline void sha256_hash(const uint32_t W_in[16], int nr, uint32_t H[8]){
    uint32_t W[64]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV32, 32);
    for(int i=0;i<nr;++i) step32(s, K32[i], W[i]);
    for(int i=0;i<8;++i) H[i]=s[i]+IV32[i];
}

int main(){
    // ================= 1. WAVE 44A PART 1: OPTIMAL 6-ROUND CHACHA20 PNB COMPLEXITY (nsig = 80..135) =================
    printf("=== 1. WAVE 44A-1: OPTIMIZING 6-ROUND RFC 8439 CHACHA20 PNB COMPLEXITY (nsig = 80..135) ===\n");
    {
        vector<pair<double,int>> gam6(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x44A6CC0ULL ^ ((uint64_t)bit<<40))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=4+bit/32, kb=bit%32;
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[14]^=(1U<<13);
                memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,6); chacha_r(z2,6);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                chacha_inv_diag(t1); chacha_inv_col(t1); chacha_inv_diag(t2); chacha_inv_col(t2);
                int pt = ((t1[2]^t2[2])&1) ^ ((t1[8]^t2[8])&1) ^ __builtin_parity((t1[13]^t2[13])&0x101U);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==14)?in2[14]:kg); }
                chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_diag(g2); chacha_inv_col(g2);
                int pf = ((g1[2]^g2[2])&1) ^ ((g1[8]^g2[8])&1) ^ __builtin_parity((g1[13]^g2[13])&0x101U);
                agree += (pt==pf);
            }
            gam6[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam6.begin(), gam6.end());
        for(int nsig : {90, 100, 105, 110, 115, 120, 125, 130, 135}){
            uint64_t N=1ULL<<22; int64_t ones=0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x44A6E00ULL ^ ((uint64_t)nsig<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N/nt;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[14]^=(1U<<13);
                    memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,6); chacha_r(z2,6);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int i=4;i<12;++i) gkey[i]=0U;
                    for(int j=0;j<nsig;++j){ int b=gam6[j].second; gkey[4+b/32]|=(in1[4+b/32]&(1U<<(b%32))); }
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==14)?in2[14]:gkey[i]); }
                    chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_diag(g2); chacha_inv_col(g2);
                    ones += ((g1[2]^g2[2])&1) ^ ((g1[8]^g2[8])&1) ^ __builtin_parity((g1[13]^g2[13])&0x101U);
                }
            }
            double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
            double data_log2 = -2.0 * log2(max(fabs(cor), 1e-18)) + 3.0; // ~8/eps^2 data for 100-bit margin
            double time_log2 = nsig + data_log2;
            printf("  6r ChaCha20 nsig=%3d (%3d PNBs=0): corr=%+.6f (2^%.2f, %5.1fs) -> est data~2^%.1f, TOTAL TIME~2^%.1f!!\n",
                   nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z, data_log2, time_log2);
        }
    }

    // ================= 2. WAVE 44A PART 2: 7-ROUND CHACHA20 (35.0%) & 8-ROUND SALSA20 (40.0%) PNB FRONTIER! =================
    printf("\n=== 2. WAVE 44A-2: 7-ROUND CHACHA20 (35.0%%!) & 8-ROUND SALSA20 (40.0%%!) PNB FRONTIER ===\n");
    // 2a. 7r ChaCha20 via 3-round inverse (Col7^{-1} o Diag6^{-1} o Col5^{-1}) -> 4r W_ks=0 distinguisher!
    {
        vector<pair<double,int>> gam7(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x44A7CC0ULL ^ ((uint64_t)bit<<40))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=4+bit/32, kb=bit%32;
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[14]^=(1U<<13);
                memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,7); chacha_r(z2,7);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                chacha_inv_col(t1); chacha_inv_diag(t1); chacha_inv_col(t1);
                chacha_inv_col(t2); chacha_inv_diag(t2); chacha_inv_col(t2);
                int pt = ((t1[2]^t2[2])&1) ^ ((t1[8]^t2[8])&1) ^ __builtin_parity((t1[13]^t2[13])&0x101U);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==14)?in2[14]:kg); }
                chacha_inv_col(g1); chacha_inv_diag(g1); chacha_inv_col(g1);
                chacha_inv_col(g2); chacha_inv_diag(g2); chacha_inv_col(g2);
                int pf = ((g1[2]^g2[2])&1) ^ ((g1[8]^g2[8])&1) ^ __builtin_parity((g1[13]^g2[13])&0x101U);
                agree += (pt==pf);
            }
            gam7[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam7.begin(), gam7.end());
        int n8=0, n5=0, n3=0, n2=0;
        for(auto &p : gam7){ if(p.first>=0.8) n8++; if(p.first>=0.5) n5++; if(p.first>=0.3) n3++; if(p.first>=0.2) n2++; }
        printf("  7r CHACHA20 PNB SPECTRUM (3r inv -> 4r W_ks=0): >=0.8:%d | >=0.5:%d | >=0.3:%d | >=0.2:%d | max_gamma=%.3f\n",
               n8, n5, n3, n2, gam7.back().first);
        if(n2 >= 10){
            for(int nsig : {200, 215, 225, 235}){
                uint64_t N=1ULL<<22; int64_t ones=0;
                #pragma omp parallel reduction(+:ones)
                {
                    int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                    uint64_t rng=(0x44A7E00ULL ^ ((uint64_t)nsig<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                    for(uint64_t it=0;it<N/nt;++it){
                        uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                        for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                        for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                        memcpy(in2,in1,64); in2[14]^=(1U<<13);
                        memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,7); chacha_r(z2,7);
                        for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                        uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                        for(int i=4;i<12;++i) gkey[i]=0U;
                        for(int j=0;j<nsig;++j){ int b=gam7[j].second; gkey[4+b/32]|=(in1[4+b/32]&(1U<<(b%32))); }
                        for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==14)?in2[14]:gkey[i]); }
                        chacha_inv_col(g1); chacha_inv_diag(g1); chacha_inv_col(g1);
                        chacha_inv_col(g2); chacha_inv_diag(g2); chacha_inv_col(g2);
                        ones += ((g1[2]^g2[2])&1) ^ ((g1[8]^g2[8])&1) ^ __builtin_parity((g1[13]^g2[13])&0x101U);
                    }
                }
                double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
                printf("    7r ChaCha20 LIVE JOINT BIAS (nsig=%3d, %2d PNBs=0, N=2^22): corr=%+.6f (2^%.2f, %5.1f SIGMA!)\n",
                       nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z);
            }
        }
    }
    // 2b. 8r Salsa20 via 3-round inverse (Row8^{-1} o Col7^{-1} o Row6^{-1}) -> 5r W_ks=0 distinguisher!
    {
        vector<pair<double,int>> gam8(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x44A85A0ULL ^ ((uint64_t)bit<<40))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=SK_SALSA[bit/32], kb=bit%32;
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[8]^=1U;
                memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,8); salsa_r(z2,8);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                salsa_inv_row(t1); salsa_inv_col(t1); salsa_inv_row(t1);
                salsa_inv_row(t2); salsa_inv_col(t2); salsa_inv_row(t2);
                int pt = ((t1[2]^t2[2])&1) ^ __builtin_parity((t1[6]^t2[6])&0x2000U) ^ ((t1[14]^t2[14])&1);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==8)?in2[8]:kg); }
                salsa_inv_row(g1); salsa_inv_col(g1); salsa_inv_row(g1);
                salsa_inv_row(g2); salsa_inv_col(g2); salsa_inv_row(g2);
                int pf = ((g1[2]^g2[2])&1) ^ __builtin_parity((g1[6]^g2[6])&0x2000U) ^ ((g1[14]^g2[14])&1);
                agree += (pt==pf);
            }
            gam8[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam8.begin(), gam8.end());
        int n8=0, n5=0, n3=0, n2=0;
        for(auto &p : gam8){ if(p.first>=0.8) n8++; if(p.first>=0.5) n5++; if(p.first>=0.3) n3++; if(p.first>=0.2) n2++; }
        printf("  8r SALSA20 PNB SPECTRUM (3r inv -> 5r W_ks=0): >=0.8:%d | >=0.5:%d | >=0.3:%d | >=0.2:%d | max_gamma=%.3f\n",
               n8, n5, n3, n2, gam8.back().first);
        if(n2 >= 10){
            for(int nsig : {200, 215, 225, 235}){
                uint64_t N=1ULL<<22; int64_t ones=0;
                #pragma omp parallel reduction(+:ones)
                {
                    int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                    uint64_t rng=(0x44A8E00ULL ^ ((uint64_t)nsig<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                    for(uint64_t it=0;it<N/nt;++it){
                        uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                        in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                        static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                        for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                        memcpy(in2,in1,64); in2[8]^=1U;
                        memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,8); salsa_r(z2,8);
                        for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                        uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                        for(int w : SK_SALSA) gkey[w]=0U;
                        for(int j=0;j<nsig;++j){ int b=gam8[j].second; int kw=SK_SALSA[b/32]; gkey[kw]|=(in1[kw]&(1U<<(b%32))); }
                        for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==8)?in2[8]:gkey[i]); }
                        salsa_inv_row(g1); salsa_inv_col(g1); salsa_inv_row(g1);
                        salsa_inv_row(g2); salsa_inv_col(g2); salsa_inv_row(g2);
                        ones += ((g1[2]^g2[2])&1) ^ __builtin_parity((g1[6]^g2[6])&0x2000U) ^ ((g1[14]^g2[14])&1);
                    }
                }
                double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
                printf("    8r Salsa20 LIVE JOINT BIAS (nsig=%3d, %2d PNBs=0, N=2^22): corr=%+.6f (2^%.2f, %5.1f SIGMA!)\n",
                       nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z);
            }
        }
    }

    // ================= 3. WAVE 44D: N=2^25 REAL FIXED-IV 25-STEP (39.1%) & 26-STEP (40.6%) SHA-256 NEAR-COLLISIONS =================
    printf("\n=== 3. WAVE 44D: N=2^25 REAL FIXED-IV 25-STEP (39.1%%!) & 26-STEP (40.6%%!) SHA-256 NEAR-COLLISIONS ===\n");
    {
        const uint32_t Q1[9]={0x3869349bU,0xea7c8130U,0x4ea18232U,0x6bed576bU,0x90524510U,0x31c2f77fU,0x06902e9aU,0x3ee03404U,0x160b24ceU};
        const uint32_t Q2[9]={0x3869349bU,0xea7c8130U,0x4ea18232U,0x6c019773U,0x5a9d26f0U,0x1845c004U,0x90fc3f22U,0x090d041cU,0x9fb115edU};
        uint32_t ST1[8], ST2[8]; memcpy(ST1,IV32,32); memcpy(ST2,IV32,32);
        for(int i=0;i<8;++i){ step32(ST1,K32[i],Q1[i]); step32(ST2,K32[i],Q2[i]); }
        uint32_t M8 = ST1[4] ^ ST2[4];
        step32(ST1,K32[8],Q1[8]); step32(ST2,K32[8],Q2[8]);
        for(int nr : {25, 26}){
            int best_hw = 999; uint32_t BH1[8], BH2[8]; uint64_t N = 1ULL<<25; double ts=omp_get_wtime();
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t r=(0x44D2500ULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; r=splitmix64(r);
                int lb=999; uint32_t lh1[8], lh2[8];
                for(uint64_t it=0; it<N/nt; ++it){
                    uint32_t A1[16], A2[16], H1[8], H2[8];
                    for(int i=0;i<9;++i){ A1[i]=Q1[i]; A2[i]=Q2[i]; }
                    for(int i=9;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
                    uint32_t st1[8], st2[8]; memcpy(st1,ST1,32); memcpy(st2,ST2,32);
                    for(int t=0;t<4096;++t){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&M8)==M8) break; A1[9]=(uint32_t)splitmix64(r); }
                    for(int i=9;i<=11;++i){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }
                    sha256_hash(A1, nr, H1); sha256_hash(A2, nr, H2);
                    int hw=0; for(int i=0;i<8;++i) hw+=__builtin_popcount(H1[i]^H2[i]);
                    if(hw < lb){ lb=hw; memcpy(lh1,H1,32); memcpy(lh2,H2,32); }
                }
                #pragma omp critical
                if(lb < best_hw){ best_hw=lb; memcpy(BH1,lh1,32); memcpy(BH2,lh2,32); }
            }
            printf("  %d-STEP (%.1f%%!) REAL FIXED-IV SHA-256 (N=2^25, %.2fs): MIN hw(H1^H2) = %2d / 256 (%3d / 256 MATCHING BITS!!)\n",
                   nr, 100.0*nr/64.0, omp_get_wtime()-ts, best_hw, 256-best_hw);
            printf("    dH ="); for(int i=0;i<8;++i) printf(" %08x", BH1[i]^BH2[i]); printf("\n");
        }
    }
    return 0;
}
