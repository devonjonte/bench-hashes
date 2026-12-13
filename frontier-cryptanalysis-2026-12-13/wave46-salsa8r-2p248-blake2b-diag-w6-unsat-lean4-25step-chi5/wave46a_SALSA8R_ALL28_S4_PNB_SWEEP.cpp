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
static inline void salsa_inv_col(uint32_t x[16]){ salsa_iqr(x,0,4,8,12); salsa_iqr(x,5,9,13,1); salsa_iqr(x,10,14,2,6); salsa_iqr(x,15,3,7,11); }
static inline void salsa_inv_row(uint32_t x[16]){ salsa_iqr(x,0,1,2,3); salsa_iqr(x,5,6,7,4); salsa_iqr(x,10,11,8,9); salsa_iqr(x,15,12,13,14); }

int main(){
    // 1. Collect ALL >=0.05 s_4.0 single-bit hits for in[7].b31 & in[8].b31 & in[8].b0 (and also Aumasson's classic in[7].b31 -> s_4[1].b14!)
    struct Hit { double c; int iw, ib, ow, ob; int n5, n3, n2; };
    vector<Hit> hits;
    for(auto [iw, ib] : vector<pair<int,int>>{{7,31},{8,31},{8,0},{7,0}}){
        uint64_t N=1ULL<<18; int64_t c40[512]={0};
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x46A4000ULL ^ ((uint64_t)(iw*32+ib)<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int64_t l40[512]={0}; static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
            for(uint64_t it=0;it<N/nt;++it){
                uint32_t a[16], b[16]; a[0]=CONSTS[0]; a[5]=CONSTS[1]; a[10]=CONSTS[2]; a[15]=CONSTS[3];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); a[idx[2*i]]=(uint32_t)r; a[idx[2*i+1]]=(uint32_t)(r>>32); }
                memcpy(b,a,64); b[iw]^=(1U<<ib);
                salsa_r(a,4); salsa_r(b,4);
                for(int w=0;w<16;++w){ uint32_t d=a[w]^b[w]; for(int k=0;k<32;++k) l40[32*w+k]+=(d>>k)&1; }
            }
            #pragma omp critical
            for(int k=0;k<512;++k) c40[k]+=l40[k];
        }
        for(int k=0;k<512;++k){
            double v=fabs(1.0-2.0*(double)c40[k]/N);
            if(v>=0.04) hits.push_back({v, iw, ib, k/32, k%32, 0, 0, 0});
        }
    }
    printf("=== WAVE 46A-3: SWEEPING 8r SALSA20 4.0r-INV PNB SPECTRUM ACROSS ALL %zu STRONG s_4.0 HITS! ===\n", hits.size());
    for(size_t hi=0; hi<hits.size(); ++hi){
        auto &H = hits[hi];
        int n5=0, n3=0, n2=0;
        #pragma omp parallel for reduction(+:n5,n3,n2) schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<11; int64_t agree=0;
            uint64_t rng=(0x46A9900ULL ^ ((uint64_t)hi<<44) ^ ((uint64_t)bit<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=SK_SALSA[bit/32], kb=bit%32;
            static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[H.iw]^=(1U<<H.ib);
                memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,8); salsa_r(z2,8);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                salsa_inv_row(t1); salsa_inv_col(t1); salsa_inv_row(t1); salsa_inv_col(t1);
                salsa_inv_row(t2); salsa_inv_col(t2); salsa_inv_row(t2); salsa_inv_col(t2);
                int pt = ((t1[H.ow]^t2[H.ow])>>H.ob)&1;
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==H.iw)?in2[H.iw]:kg); }
                salsa_inv_row(g1); salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g1);
                salsa_inv_row(g2); salsa_inv_col(g2); salsa_inv_row(g2); salsa_inv_col(g2);
                int pf = ((g1[H.ow]^g2[H.ow])>>H.ob)&1;
                agree += (pt==pf);
            }
            double gm = 2.0*(double)agree/N - 1.0;
            if(gm>=0.5) n5++; if(gm>=0.3) n3++; if(gm>=0.2) n2++;
        }
        H.n5=n5; H.n3=n3; H.n2=n2;
    }
    sort(hits.begin(), hits.end(), [](const Hit&x, const Hit&y){ return (x.n5!=y.n5)?(x.n5>y.n5):(x.c>y.c); });
    printf("  TOP 8 BY PNB COUNT ON 8-ROUND (40.0%%!) SALSA20:\n");
    for(int i=0;i<min(8,(int)hits.size());++i)
        printf("    #%d: in[%d].b%02d -> s_4[%2d].b%02d (fwd=%.4f): >=0.5:%2d | >=0.3:%2d | >=0.2:%2d\n",
               i, hits[i].iw, hits[i].ib, hits[i].ow, hits[i].ob, hits[i].c, hits[i].n5, hits[i].n3, hits[i].n2);

    // Run FULL HIGH-PRECISION LIVE 8-ROUND (40.0%!) SALSA20 PNB ON TOP #0 AND #1!!
    for(int hi=0; hi<min(2, (int)hits.size()); ++hi){
        auto H = hits[hi];
        vector<pair<double,int>> gam(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x46AB800ULL ^ ((uint64_t)hi<<52) ^ ((uint64_t)bit<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=SK_SALSA[bit/32], kb=bit%32;
            static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[H.iw]^=(1U<<H.ib);
                memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,8); salsa_r(z2,8);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                salsa_inv_row(t1); salsa_inv_col(t1); salsa_inv_row(t1); salsa_inv_col(t1);
                salsa_inv_row(t2); salsa_inv_col(t2); salsa_inv_row(t2); salsa_inv_col(t2);
                int pt = ((t1[H.ow]^t2[H.ow])>>H.ob)&1;
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==H.iw)?in2[H.iw]:kg); }
                salsa_inv_row(g1); salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g1);
                salsa_inv_row(g2); salsa_inv_col(g2); salsa_inv_row(g2); salsa_inv_col(g2);
                int pf = ((g1[H.ow]^g2[H.ow])>>H.ob)&1;
                agree += (pt==pf);
            }
            gam[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam.begin(), gam.end());
        printf("\n  LIVE 8r SALSA20 (N=2^25) ON WINNER #%d: in[%d].b%02d -> s_4[%2d].b%02d (fwd=%.4f, n5=%d, n3=%d):\n",
               hi, H.iw, H.ib, H.ow, H.ob, H.c, H.n5, H.n3);
        for(int nsig : {205, 212, 218, 224, 230}){
            uint64_t N=1ULL<<25; int64_t ones=0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x46AC800ULL ^ ((uint64_t)nsig<<40) ^ ((uint64_t)hi<<52)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                for(uint64_t it=0;it<N/nt;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[H.iw]^=(1U<<H.ib);
                    memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,8); salsa_r(z2,8);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int w : SK_SALSA) gkey[w]=0U;
                    for(int j=0;j<nsig;++j){ int b=gam[j].second; int kw=SK_SALSA[b/32]; gkey[kw]|=(in1[kw]&(1U<<(b%32))); }
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==H.iw)?in2[H.iw]:gkey[i]); }
                    salsa_inv_row(g1); salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g1);
                    salsa_inv_row(g2); salsa_inv_col(g2); salsa_inv_row(g2); salsa_inv_col(g2);
                    ones += ((g1[H.ow]^g2[H.ow])>>H.ob)&1;
                }
            }
            double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
            double dl=-2.0*log2(max(fabs(cor),1e-18))+3.0;
            printf("    nsig=%3d (%2d PNBs=0): corr=%+.6f (2^%.2f, %6.1f SIGMA!) -> TIME ~ 2^%.1f (%.1f bits < 2^256!!)\n",
                   nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z, nsig+dl, 256.0-(nsig+dl));
        }
    }
    return 0;
}
