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
    // Coordinate ascent over PNB constant vector C in {0,1}^|PNB| (starting from upper midpoint 0x8000...)
    // Train on Seed A (N=2^20), ALWAYS verify on completely fresh independent Seed B (N=2^26)!
    printf("=== WAVE 51A: COORDINATE-ASCENT OPTIMAL PNB CONSTANT VECTOR C* BEYOND MIDPOINT (TRAIN N=2^20 -> FRESH VERIFY N=2^26!) ===\n");

    auto optimize_cipher = [&](const char *lbl, bool is_salsa, int nr, int nsig, double sign_dir){
        // 1. Compute PNB ranking
        vector<pair<double,int>> gam(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x51A0000ULL ^ ((uint64_t)is_salsa<<56) ^ ((uint64_t)nr<<48) ^ ((uint64_t)bit<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw = is_salsa ? SK_SALSA[bit/32] : (4+bit/32), kb=bit%32;
            static const int sidx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                if(!is_salsa){
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[14]^=(1U<<13);
                    memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,nr); chacha_r(z2,nr);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                    if(nr==7){ chacha_inv_col(t1); chacha_inv_col(t2); }
                    chacha_inv_diag(t1); chacha_inv_col(t1); chacha_inv_diag(t2); chacha_inv_col(t2);
                    int pt=((t1[2]^t2[2])&1)^((t1[8]^t2[8])&1)^__builtin_parity((t1[13]^t2[13])&0x101U);
                    for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==14)?in2[14]:kg); }
                    if(nr==7){ chacha_inv_col(g1); chacha_inv_col(g2); }
                    chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_diag(g2); chacha_inv_col(g2);
                    int pf=((g1[2]^g2[2])&1)^((g1[8]^g2[8])&1)^__builtin_parity((g1[13]^g2[13])&0x101U);
                    agree += (pt==pf);
                } else {
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[sidx[2*i]]=(uint32_t)r; in1[sidx[2*i+1]]=(uint32_t)(r>>32); }
                    int iw=(nr==8)?7:8; memcpy(in2,in1,64); in2[iw]^=1U;
                    memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,nr); salsa_r(z2,nr);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                    if(nr==8){ salsa_inv_row(t1); salsa_inv_col(t1); salsa_inv_row(t1); salsa_inv_col(t1);
                               salsa_inv_row(t2); salsa_inv_col(t2); salsa_inv_row(t2); salsa_inv_col(t2); }
                    else     { salsa_inv_col(t1); salsa_inv_row(t1); salsa_inv_col(t2); salsa_inv_row(t2); }
                    int pt=(nr==8)?(((t1[1]^t2[1])>>13)&1):(((t1[2]^t2[2])&1)^__builtin_parity((t1[6]^t2[6])&0x2000U)^((t1[14]^t2[14])&1));
                    for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==iw)?in2[iw]:kg); }
                    if(nr==8){ salsa_inv_row(g1); salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g1);
                               salsa_inv_row(g2); salsa_inv_col(g2); salsa_inv_row(g2); salsa_inv_col(g2); }
                    else     { salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g2); salsa_inv_row(g2); }
                    int pf=(nr==8)?(((g1[1]^g2[1])>>13)&1):(((g1[2]^g2[2])&1)^__builtin_parity((g1[6]^g2[6])&0x2000U)^((g1[14]^g2[14])&1));
                    agree += (pt==pf);
                }
            }
            gam[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam.begin(), gam.end());
        bool is_pnb[256]={false}; vector<int> pnb_bits;
        for(int j=nsig; j<256; ++j){ is_pnb[gam[j].second]=true; pnb_bits.push_back(gam[j].second); }
        uint32_t C_mid[8], C_opt[8];
        build_midpoint(is_pnb, C_mid); memcpy(C_opt, C_mid, 32);

        auto eval_C = [&](const uint32_t C[8], uint64_t N, uint64_t seed_base) -> double {
            int64_t ones=0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=seed_base ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                static const int sidx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                for(uint64_t it=0; it<N/nt; ++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    if(!is_salsa){
                        for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                        for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                        memcpy(in2,in1,64); in2[14]^=(1U<<13);
                        memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,nr); chacha_r(z2,nr);
                        for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                        uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                        for(int i=0;i<8;++i) gkey[4+i]=C[i];
                        for(int b=0;b<256;++b) if(!is_pnb[b]) gkey[4+b/32]|=(in1[4+b/32]&(1U<<(b%32)));
                        for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==14)?in2[14]:gkey[i]); }
                        if(nr==7){ chacha_inv_col(g1); chacha_inv_col(g2); }
                        chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_diag(g2); chacha_inv_col(g2);
                        ones += ((g1[2]^g2[2])&1)^((g1[8]^g2[8])&1)^__builtin_parity((g1[13]^g2[13])&0x101U);
                    } else {
                        in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                        for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[sidx[2*i]]=(uint32_t)r; in1[sidx[2*i+1]]=(uint32_t)(r>>32); }
                        int iw=(nr==8)?7:8; memcpy(in2,in1,64); in2[iw]^=1U;
                        memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,nr); salsa_r(z2,nr);
                        for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                        uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                        for(int i=0;i<8;++i) gkey[SK_SALSA[i]]=C[i];
                        for(int b=0;b<256;++b) if(!is_pnb[b]){ int kw=SK_SALSA[b/32]; gkey[kw]|=(in1[kw]&(1U<<(b%32))); }
                        for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==iw)?in2[iw]:gkey[i]); }
                        if(nr==8){ salsa_inv_row(g1); salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g1);
                                   salsa_inv_row(g2); salsa_inv_col(g2); salsa_inv_row(g2); salsa_inv_col(g2); }
                        else     { salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g2); salsa_inv_row(g2); }
                        ones += (nr==8)?(((g1[1]^g2[1])>>13)&1):(((g1[2]^g2[2])&1)^__builtin_parity((g1[6]^g2[6])&0x2000U)^((g1[14]^g2[14])&1));
                    }
                }
            }
            return 1.0 - 2.0*(double)ones/N;
        };

        // Coordinate ascent over all PNB bits using COMMON RANDOM NUMBERS (same Seed A = 0x51A7777ULL!)
        // Wait: using identical Seed A across flip tests eliminates Monte Carlo variance completely between C and C^e_b!!
        uint64_t seedA = 0x51A7777ULL ^ ((uint64_t)is_salsa<<56) ^ ((uint64_t)nr<<48) ^ ((uint64_t)nsig<<36);
        double cur_v = sign_dir * eval_C(C_opt, 1ULL<<20, seedA);
        int flips = 0;
        for(int b : pnb_bits){
            C_opt[b/32] ^= (1U<<(b%32));
            double v = sign_dir * eval_C(C_opt, 1ULL<<20, seedA);
            if(v > cur_v + 0.00015){ cur_v = v; flips++; } // require real margin above CRN jitter
            else C_opt[b/32] ^= (1U<<(b%32));
        }
        // FRESH INDEPENDENT SEED B (N = 2^26 = 67.1M pairs!) comparing MIDPOINT vs COORD-ASCENT C*!
        uint64_t seedB = 0x51AF999ULL ^ ((uint64_t)is_salsa<<56) ^ ((uint64_t)nr<<48) ^ ((uint64_t)nsig<<36);
        uint64_t Nf = 1ULL<<26;
        double cm = eval_C(C_mid, Nf, seedB);
        double co = eval_C(C_opt, Nf, seedB ^ 0x123456789ULL);
        double dlm = -2.0*log2(max(fabs(cm),1e-18))+3.0, dlo = -2.0*log2(max(fabs(co),1e-18))+3.0;
        printf("  %-20s (nsig=%3d, flips=%2d/%3zu) FRESH N=2^26:\n", lbl, nsig, flips, pnb_bits.size());
        printf("    MIDPOINT: corr=%+.6f (2^%.2f, %6.1fs) -> TIME~2^%.1f\n", cm, log2(max(fabs(cm),1e-18)), fabs(cm)*sqrt((double)Nf), nsig+dlm);
        printf("    OPT C*  : corr=%+.6f (2^%.2f, %6.1fs) -> TIME~2^%.1f (ratio=%.3fx!!)\n", co, log2(max(fabs(co),1e-18)), fabs(co)*sqrt((double)Nf), nsig+dlo, fabs(co)/max(fabs(cm),1e-18));
        fflush(stdout);
    };

    optimize_cipher("8r Salsa20",  true,  8, 224, -1.0);
    optimize_cipher("7r ChaCha20", false, 7, 222, +1.0);
    optimize_cipher("7r Salsa20",  true,  7, 115, -1.0);
    optimize_cipher("6r ChaCha20", false, 6, 110, +1.0);
    return 0;
}
