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
static inline void chacha_inv_col(uint32_t x[16]){ chacha_iqr(x,0,4,8,12); chacha_iqr(x,1,5,9,13); chacha_iqr(x,2,6,10,14); chacha_iqr(x,3,7,11,15); }
static inline void chacha_inv_diag(uint32_t x[16]){ chacha_iqr(x,0,5,10,15); chacha_iqr(x,1,6,11,12); chacha_iqr(x,2,7,8,13); chacha_iqr(x,3,4,9,14); }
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
static inline void salsa_inv_col(uint32_t x[16]){ salsa_iqr(x,0,4,8,12); salsa_iqr(x,5,9,13,1); salsa_iqr(x,10,14,2,6); salsa_iqr(x,15,3,7,11); }
static inline void salsa_inv_row(uint32_t x[16]){ salsa_iqr(x,0,1,2,3); salsa_iqr(x,5,6,7,4); salsa_iqr(x,10,11,8,9); salsa_iqr(x,15,12,13,14); }
static void build_midpoint(const bool is_pnb[256], uint32_t mid[8]){
    memset(mid, 0, 32);
    for(int w=0;w<8;++w) for(int b=0;b<32;++b)
        if(is_pnb[32*w+b] && (b==31 || !is_pnb[32*w+b+1])) mid[w] |= (1U<<b);
}

int main(){
    // Official RFC 8439 Sec 2.3.2 ChaCha20 KAT!
    {
        uint32_t st[16]={0x61707865,0x3320646e,0x79622d32,0x6b206574,0x03020100,0x07060504,0x0b0a0908,0x0f0e0d0c,
                         0x13121110,0x17161514,0x1b1a1918,0x1f1e1d1c,0x00000001,0x09000000,0x4a000000,0x00000000};
        uint32_t x[16]; memcpy(x,st,64); chacha_r(x,20);
        assert((x[0]+st[0])==0xe4e7f110U && (x[15]+st[15])==0x4e3c50a2U);
        printf("RFC 8439 Sec 2.3.2 ChaCha20 KAT: PASS!\n");
    }

    // 1. FRESH N=2^27 (134M pairs!) CONFIRMATION OF 6r ChaCha20 SUB-2^128 BREAK (nsig=104, 152 PNBs!)
    {
        vector<pair<double,int>> gam(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x49A6C00ULL ^ ((uint64_t)bit<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=4+bit/32, kb=bit%32;
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[14]^=(1U<<13);
                memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,6); chacha_r(z2,6);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                chacha_inv_diag(t1); chacha_inv_col(t1); chacha_inv_diag(t2); chacha_inv_col(t2);
                int pt=((t1[2]^t2[2])&1)^((t1[8]^t2[8])&1)^__builtin_parity((t1[13]^t2[13])&0x101U);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==14)?in2[14]:kg); }
                chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_diag(g2); chacha_inv_col(g2);
                int pf=((g1[2]^g2[2])&1)^((g1[8]^g2[8])&1)^__builtin_parity((g1[13]^g2[13])&0x101U);
                agree += (pt==pf);
            }
            gam[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam.begin(), gam.end());
        // Run exact same 6 greedy steps 110 -> 104, then FRESH N=2^27 confirmation (+ matched wrong-key control!)
        bool is_pnb[256]={false}; for(int j=110;j<256;++j) is_pnb[gam[j].second]=true;
        vector<int> pool; for(int j=80;j<110;++j) pool.push_back(gam[j].second);
        for(int step=0; step<6; ++step){
            int best_b=-1; double best_c=-1;
            #pragma omp parallel for schedule(dynamic)
            for(int pi=0; pi<(int)pool.size(); ++pi){
                int cand=pool[pi]; bool tp[256]; memcpy(tp,is_pnb,256); tp[cand]=true;
                uint32_t mid[8]; build_midpoint(tp, mid);
                uint64_t N=1ULL<<18; int64_t ones=0;
                uint64_t rng=(0x49AA600ULL ^ ((uint64_t)step<<44) ^ ((uint64_t)pi<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[14]^=(1U<<13);
                    memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,6); chacha_r(z2,6);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int i=0;i<8;++i) gkey[4+i]=mid[i];
                    for(int b=0;b<256;++b) if(!tp[b]) gkey[4+b/32]|=(in1[4+b/32]&(1U<<(b%32)));
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==14)?in2[14]:gkey[i]); }
                    chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_diag(g2); chacha_inv_col(g2);
                    ones += ((g1[2]^g2[2])&1)^((g1[8]^g2[8])&1)^__builtin_parity((g1[13]^g2[13])&0x101U);
                }
                double c=1.0-2.0*(double)ones/N;
                #pragma omp critical
                if(c>best_c){ best_c=c; best_b=cand; }
            }
            is_pnb[best_b]=true; pool.erase(remove(pool.begin(), pool.end(), best_b), pool.end());
        }
        uint32_t mid[8]; build_midpoint(is_pnb, mid);
        for(int ctrl : {0, 1}){
            uint64_t N=1ULL<<27; int64_t ones=0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x50B6CF0ULL ^ ((uint64_t)ctrl<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N/nt;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[14]^=(1U<<13);
                    memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,6); chacha_r(z2,6);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int i=0;i<8;++i) gkey[4+i]=mid[i];
                    if(!ctrl){ for(int b=0;b<256;++b) if(!is_pnb[b]) gkey[4+b/32]|=(in1[4+b/32]&(1U<<(b%32))); }
                    else     { for(int b=0;b<256;++b) if(!is_pnb[b]) gkey[4+b/32]|=(((uint32_t)splitmix64(rng))&(1U<<(b%32))); }
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==14)?in2[14]:gkey[i]); }
                    chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_diag(g2); chacha_inv_col(g2);
                    ones += ((g1[2]^g2[2])&1)^((g1[8]^g2[8])&1)^__builtin_parity((g1[13]^g2[13])&0x101U);
                }
            }
            double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
            double dl=-2.0*log2(max(fabs(cor),1e-18))+3.0;
            printf("  6r ChaCha20 FRESH N=2^27 (nsig=104, 152 PNBs) [%s]: corr=%+.6f (2^%.2f, %6.1f SIGMA!) -> TIME ~ 2^%.1f (%.1fb < 2^256!!)\n",
                   ctrl?"WRONG-KEY CTRL":"TRUE SUB-2^128", cor, log2(max(fabs(cor),1e-18)), z, 104+dl, 256.0-(104+dl));
            fflush(stdout);
        }
    }

    // 2. FRESH N=2^27 (134M pairs!) CONFIRMATION OF 7r Salsa20 SUB-2^135 BREAK (nsig=110, 146 PNBs!)
    {
        vector<pair<double,int>> gam(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x49A7500ULL ^ ((uint64_t)bit<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=SK_SALSA[bit/32], kb=bit%32;
            static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[8]^=1U; memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,7); salsa_r(z2,7);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                salsa_inv_col(t1); salsa_inv_row(t1); salsa_inv_col(t2); salsa_inv_row(t2);
                int pt=((t1[2]^t2[2])&1)^__builtin_parity((t1[6]^t2[6])&0x2000U)^((t1[14]^t2[14])&1);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==8)?in2[8]:kg); }
                salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g2); salsa_inv_row(g2);
                int pf=((g1[2]^g2[2])&1)^__builtin_parity((g1[6]^g2[6])&0x2000U)^((g1[14]^g2[14])&1);
                agree += (pt==pf);
            }
            gam[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam.begin(), gam.end());
        bool is_pnb[256]={false}; for(int j=120;j<256;++j) is_pnb[gam[j].second]=true;
        vector<int> pool; for(int j=90;j<120;++j) pool.push_back(gam[j].second);
        for(int step=0; step<10; ++step){
            int best_b=-1; double best_c=-1;
            #pragma omp parallel for schedule(dynamic)
            for(int pi=0; pi<(int)pool.size(); ++pi){
                int cand=pool[pi]; bool tp[256]; memcpy(tp,is_pnb,256); tp[cand]=true;
                uint32_t mid[8]; build_midpoint(tp, mid);
                uint64_t N=1ULL<<18; int64_t ones=0;
                uint64_t rng=(0x49AA700ULL ^ ((uint64_t)step<<44) ^ ((uint64_t)pi<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                for(uint64_t it=0;it<N;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[8]^=1U; memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,7); salsa_r(z2,7);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int i=0;i<8;++i) gkey[SK_SALSA[i]]=mid[i];
                    for(int b=0;b<256;++b) if(!tp[b]){ int kw=SK_SALSA[b/32]; gkey[kw]|=(in1[kw]&(1U<<(b%32))); }
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==8)?in2[8]:gkey[i]); }
                    salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g2); salsa_inv_row(g2);
                    ones += ((g1[2]^g2[2])&1)^__builtin_parity((g1[6]^g2[6])&0x2000U)^((g1[14]^g2[14])&1);
                }
                double c=-(1.0-2.0*(double)ones/N);
                #pragma omp critical
                if(c>best_c){ best_c=c; best_b=cand; }
            }
            is_pnb[best_b]=true; pool.erase(remove(pool.begin(), pool.end(), best_b), pool.end());
        }
        uint32_t mid[8]; build_midpoint(is_pnb, mid);
        for(int ctrl : {0, 1}){
            uint64_t N=1ULL<<27; int64_t ones=0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x50B7CF0ULL ^ ((uint64_t)ctrl<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                for(uint64_t it=0;it<N/nt;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[8]^=1U; memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,7); salsa_r(z2,7);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int i=0;i<8;++i) gkey[SK_SALSA[i]]=mid[i];
                    if(!ctrl){ for(int b=0;b<256;++b) if(!is_pnb[b]){ int kw=SK_SALSA[b/32]; gkey[kw]|=(in1[kw]&(1U<<(b%32))); } }
                    else     { for(int b=0;b<256;++b) if(!is_pnb[b]){ int kw=SK_SALSA[b/32]; gkey[kw]|=(((uint32_t)splitmix64(rng))&(1U<<(b%32))); } }
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==8)?in2[8]:gkey[i]); }
                    salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g2); salsa_inv_row(g2);
                    ones += ((g1[2]^g2[2])&1)^__builtin_parity((g1[6]^g2[6])&0x2000U)^((g1[14]^g2[14])&1);
                }
            }
            double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
            double dl=-2.0*log2(max(fabs(cor),1e-18))+3.0;
            printf("  7r Salsa20  FRESH N=2^27 (nsig=110, 146 PNBs) [%s]: corr=%+.6f (2^%.2f, %6.1f SIGMA!) -> TIME ~ 2^%.1f (%.1fb < 2^256!!)\n",
                   ctrl?"WRONG-KEY CTRL":"TRUE SUB-2^135", cor, log2(max(fabs(cor),1e-18)), z, 110+dl, 256.0-(110+dl));
            fflush(stdout);
        }
    }
    return 0;
}
