#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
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

static void build_midpoint(const bool is_pnb[256], uint32_t mid[8], bool lower=false){
    memset(mid, 0, 32);
    for(int w=0;w<8;++w){
        int b=0;
        while(b<32){
            if(!is_pnb[32*w+b]){ ++b; continue; }
            int e=b; while(e<32 && is_pnb[32*w+e]) ++e;
            // Contiguous run [b..e-1]: upper midpoint = bit (e-1) = 1; lower midpoint = bits [b..e-2] = 1!
            if(!lower) mid[w] |= (1U<<(e-1));
            else       for(int j=b; j<e-1; ++j) mid[w] |= (1U<<j);
            b = e;
        }
    }
}

// BLAKE2b
static const uint64_t IV64[8]={
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const int SIG[2][16]={{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3}};
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}
static inline void b2b_2r(const uint64_t m[16], uint64_t H[8]){
    uint64_t v[16]; for(int i=0;i<8;++i){ v[i]=IV64[i]; v[i+8]=IV64[i]; }
    v[0]^=0x01010040ULL; v[12]^=128ULL; v[14]=~v[14];
    for(int r=0;r<2;++r){
        const int *s=SIG[r];
        G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]); G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]);
        G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]); G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]);
    }
    for(int i=0;i<8;++i) H[i]=IV64[i]^((i==0)?0x01010040ULL:0ULL)^v[i]^v[i+8];
}

int main(){
    // ================= 1. WAVE 49A-1: GREEDY CO-ADAPTIVE MIDPOINT-PNB ON 6r ChaCha20 (SUB-2^128!!) =================
    printf("=== 1. WAVE 49A-1: GREEDY CO-ADAPTIVE MIDPOINT-PNB ON 6r RFC 8439 CHACHA20 (TARGET: < 2^128!!) ===\n");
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
        bool is_pnb[256]={false}; for(int j=110;j<256;++j) is_pnb[gam[j].second]=true;
        vector<int> pool; for(int j=80;j<110;++j) pool.push_back(gam[j].second);
        int cur_nsig = 110;
        for(int step=0; step<18; ++step){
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
            is_pnb[best_b]=true; cur_nsig--;
            pool.erase(remove(pool.begin(), pool.end(), best_b), pool.end());
            if(cur_nsig==104 || cur_nsig==100 || cur_nsig==96 || cur_nsig==92){
                for(bool low : {false, true}){
                    if(low && cur_nsig!=100) continue; // head-to-head upper vs lower midpoint check at nsig=100!
                    uint32_t mid[8]; build_midpoint(is_pnb, mid, low);
                    uint64_t N=1ULL<<25; int64_t ones=0;
                    #pragma omp parallel reduction(+:ones)
                    {
                        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                        uint64_t rng=(0x49AF600ULL ^ ((uint64_t)cur_nsig<<40) ^ ((uint64_t)low<<36)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                        for(uint64_t it=0;it<N/nt;++it){
                            uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                            for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                            for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                            memcpy(in2,in1,64); in2[14]^=(1U<<13);
                            memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,6); chacha_r(z2,6);
                            for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                            uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                            for(int i=0;i<8;++i) gkey[4+i]=mid[i];
                            for(int b=0;b<256;++b) if(!is_pnb[b]) gkey[4+b/32]|=(in1[4+b/32]&(1U<<(b%32)));
                            for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==14)?in2[14]:gkey[i]); }
                            chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_diag(g2); chacha_inv_col(g2);
                            ones += ((g1[2]^g2[2])&1)^((g1[8]^g2[8])&1)^__builtin_parity((g1[13]^g2[13])&0x101U);
                        }
                    }
                    double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
                    double dl=-2.0*log2(max(fabs(cor),1e-18))+3.0;
                    printf("  6r ChaCha20 GREEDY [%s] nsig=%3d (%3d PNBs, FRESH N=2^25): corr=%+.6f (2^%.2f, %6.1f SIGMA!) -> TIME ~ 2^%.1f (%.1fb < 2^256!!)\n",
                           low?"LOWER 7fff":"UPPER 8000", cur_nsig, 256-cur_nsig, cor, log2(max(fabs(cor),1e-18)), z, cur_nsig+dl, 256.0-(cur_nsig+dl));
                    fflush(stdout);
                }
            }
        }
    }

    // ================= 2. WAVE 49A-2: GREEDY CO-ADAPTIVE MIDPOINT-PNB ON 7r Salsa20 (SUB-2^128!!) =================
    printf("\n=== 2. WAVE 49A-2: GREEDY CO-ADAPTIVE MIDPOINT-PNB ON 7r SALSA20 (TARGET: < 2^128!!) ===\n");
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
                memcpy(in2,in1,64); in2[8]^=1U;
                memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,7); salsa_r(z2,7);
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
        int cur_nsig = 120;
        for(int step=0; step<18; ++step){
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
                    memcpy(in2,in1,64); in2[8]^=1U;
                    memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,7); salsa_r(z2,7);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int i=0;i<8;++i) gkey[SK_SALSA[i]]=mid[i];
                    for(int b=0;b<256;++b) if(!tp[b]){ int kw=SK_SALSA[b/32]; gkey[kw]|=(in1[kw]&(1U<<(b%32))); }
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==8)?in2[8]:gkey[i]); }
                    salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g2); salsa_inv_row(g2);
                    ones += ((g1[2]^g2[2])&1)^__builtin_parity((g1[6]^g2[6])&0x2000U)^((g1[14]^g2[14])&1);
                }
                double c = -(1.0-2.0*(double)ones/N);
                #pragma omp critical
                if(c>best_c){ best_c=c; best_b=cand; }
            }
            is_pnb[best_b]=true; cur_nsig--;
            pool.erase(remove(pool.begin(), pool.end(), best_b), pool.end());
            if(cur_nsig==114 || cur_nsig==110 || cur_nsig==106 || cur_nsig==102){
                uint32_t mid[8]; build_midpoint(is_pnb, mid);
                uint64_t N=1ULL<<25; int64_t ones=0;
                #pragma omp parallel reduction(+:ones)
                {
                    int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                    uint64_t rng=(0x49AF700ULL ^ ((uint64_t)cur_nsig<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                    static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                    for(uint64_t it=0;it<N/nt;++it){
                        uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                        in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                        for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                        memcpy(in2,in1,64); in2[8]^=1U;
                        memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,7); salsa_r(z2,7);
                        for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                        uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                        for(int i=0;i<8;++i) gkey[SK_SALSA[i]]=mid[i];
                        for(int b=0;b<256;++b) if(!is_pnb[b]){ int kw=SK_SALSA[b/32]; gkey[kw]|=(in1[kw]&(1U<<(b%32))); }
                        for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==8)?in2[8]:gkey[i]); }
                        salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g2); salsa_inv_row(g2);
                        ones += ((g1[2]^g2[2])&1)^__builtin_parity((g1[6]^g2[6])&0x2000U)^((g1[14]^g2[14])&1);
                    }
                }
                double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
                double dl=-2.0*log2(max(fabs(cor),1e-18))+3.0;
                printf("  7r Salsa20  GREEDY [UPPER 8000] nsig=%3d (%3d PNBs, FRESH N=2^25): corr=%+.6f (2^%.2f, %6.1f SIGMA!) -> TIME ~ 2^%.1f (%.1fb < 2^256!!)\n",
                       cur_nsig, 256-cur_nsig, cor, log2(max(fabs(cor),1e-18)), z, cur_nsig+dl, 256.0-(cur_nsig+dl));
                fflush(stdout);
            }
        }
    }

    // ================= 3. WAVE 49A-3: GREEDY CO-ADAPTIVE MIDPOINT-PNB ON 7r ChaCha20 (TARGET: < 2^240!!) =================
    printf("\n=== 3. WAVE 49A-3: GREEDY CO-ADAPTIVE MIDPOINT-PNB ON 7r RFC 8439 CHACHA20 (TARGET: < 2^240!!) ===\n");
    {
        vector<pair<double,int>> gam(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x49A7C00ULL ^ ((uint64_t)bit<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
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
                int pt=((t1[2]^t2[2])&1)^((t1[8]^t2[8])&1)^__builtin_parity((t1[13]^t2[13])&0x101U);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==14)?in2[14]:kg); }
                chacha_inv_col(g1); chacha_inv_diag(g1); chacha_inv_col(g1);
                chacha_inv_col(g2); chacha_inv_diag(g2); chacha_inv_col(g2);
                int pf=((g1[2]^g2[2])&1)^((g1[8]^g2[8])&1)^__builtin_parity((g1[13]^g2[13])&0x101U);
                agree += (pt==pf);
            }
            gam[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam.begin(), gam.end());
        bool is_pnb[256]={false}; for(int j=225;j<256;++j) is_pnb[gam[j].second]=true;
        vector<int> pool; for(int j=195;j<225;++j) pool.push_back(gam[j].second);
        int cur_nsig = 225;
        for(int step=0; step<13; ++step){
            int best_b=-1; double best_c=-1;
            #pragma omp parallel for schedule(dynamic)
            for(int pi=0; pi<(int)pool.size(); ++pi){
                int cand=pool[pi]; bool tp[256]; memcpy(tp,is_pnb,256); tp[cand]=true;
                uint32_t mid[8]; build_midpoint(tp, mid);
                uint64_t N=1ULL<<19; int64_t ones=0;
                uint64_t rng=(0x49AA7C0ULL ^ ((uint64_t)step<<44) ^ ((uint64_t)pi<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[14]^=(1U<<13);
                    memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,7); chacha_r(z2,7);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int i=0;i<8;++i) gkey[4+i]=mid[i];
                    for(int b=0;b<256;++b) if(!tp[b]) gkey[4+b/32]|=(in1[4+b/32]&(1U<<(b%32)));
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==14)?in2[14]:gkey[i]); }
                    chacha_inv_col(g1); chacha_inv_diag(g1); chacha_inv_col(g1);
                    chacha_inv_col(g2); chacha_inv_diag(g2); chacha_inv_col(g2);
                    ones += ((g1[2]^g2[2])&1)^((g1[8]^g2[8])&1)^__builtin_parity((g1[13]^g2[13])&0x101U);
                }
                double c=1.0-2.0*(double)ones/N;
                #pragma omp critical
                if(c>best_c){ best_c=c; best_b=cand; }
            }
            is_pnb[best_b]=true; cur_nsig--;
            pool.erase(remove(pool.begin(), pool.end(), best_b), pool.end());
            if(cur_nsig==220 || cur_nsig==217 || cur_nsig==214 || cur_nsig==212){
                uint32_t mid[8]; build_midpoint(is_pnb, mid);
                uint64_t N=1ULL<<25; int64_t ones=0;
                #pragma omp parallel reduction(+:ones)
                {
                    int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                    uint64_t rng=(0x49AF7C0ULL ^ ((uint64_t)cur_nsig<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                    for(uint64_t it=0;it<N/nt;++it){
                        uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                        for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                        for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                        memcpy(in2,in1,64); in2[14]^=(1U<<13);
                        memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,7); chacha_r(z2,7);
                        for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                        uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                        for(int i=0;i<8;++i) gkey[4+i]=mid[i];
                        for(int b=0;b<256;++b) if(!is_pnb[b]) gkey[4+b/32]|=(in1[4+b/32]&(1U<<(b%32)));
                        for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==14)?in2[14]:gkey[i]); }
                        chacha_inv_col(g1); chacha_inv_diag(g1); chacha_inv_col(g1);
                        chacha_inv_col(g2); chacha_inv_diag(g2); chacha_inv_col(g2);
                        ones += ((g1[2]^g2[2])&1)^((g1[8]^g2[8])&1)^__builtin_parity((g1[13]^g2[13])&0x101U);
                    }
                }
                double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
                double dl=-2.0*log2(max(fabs(cor),1e-18))+3.0;
                printf("  7r ChaCha20 GREEDY [UPPER 8000] nsig=%3d (%2d PNBs, FRESH N=2^25): corr=%+.6f (2^%.2f, %6.1f SIGMA!) -> TIME ~ 2^%.1f (%.1fb < 2^256!!)\n",
                       cur_nsig, 256-cur_nsig, cor, log2(max(fabs(cor),1e-18)), z, cur_nsig+dl, 256.0-(cur_nsig+dl));
                fflush(stdout);
            }
        }
    }

    // ================= 4. WAVE 49D: 2.0r RFC 7693 BLAKE2b 512-BIT FOLDED-DIGEST NEAR-COLLISION =================
    printf("\n=== 4. WAVE 49D: 2.0r RFC 7693 BLAKE2b 512-BIT FOLDED-DIGEST NEAR-COLLISION (N=2^24) ===\n");
    for(int mode : {0, 1}){ // 0: dm[11]=MSB; 1: random-pair control (dm[0]=1)
        uint64_t N=1ULL<<24; int best_hw=999; double sum_hw=0;
        #pragma omp parallel reduction(min:best_hw) reduction(+:sum_hw)
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x49DB200ULL ^ ((uint64_t)mode<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0; it<N/nt; ++it){
                uint64_t m1[16], m2[16], h1[8], h2[8];
                for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                if(mode==0) m2[11]^=(1ULL<<63); else m2[0]^=1ULL;
                b2b_2r(m1,h1); b2b_2r(m2,h2);
                int hw=0; for(int i=0;i<8;++i) hw+=__builtin_popcountll(h1[i]^h2[i]);
                if(hw<best_hw) best_hw=hw; sum_hw+=hw;
            }
        }
        printf("  2.0r BLAKE2b (%s, N=2^24): mean_hw=%.2f/512 | MIN hw=%3d/512 (%3d/512 MATCHING BITS!!)\n",
               mode==0?"dm[11]=MSB":"control   ", sum_hw/N, best_hw, 512-best_hw);
    }
    return 0;
}
