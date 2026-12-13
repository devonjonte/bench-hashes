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
static inline void salsa_4p5(uint32_t x[16]){
    salsa_r(x, 4);
    // half1 of Col5 (first two ops: b^=rol(a+d,7), c^=rol(b+a,9))
    auto h1=[&](int a,int b,int c,int d){ x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9); };
    h1(0,4,8,12); h1(5,9,13,1); h1(10,14,2,6); h1(15,3,7,11);
}
static inline void salsa_inv_col(uint32_t x[16]){ salsa_iqr(x,0,4,8,12); salsa_iqr(x,5,9,13,1); salsa_iqr(x,10,14,2,6); salsa_iqr(x,15,3,7,11); }
static inline void salsa_inv_row(uint32_t x[16]){ salsa_iqr(x,0,1,2,3); salsa_iqr(x,5,6,7,4); salsa_iqr(x,10,11,8,9); salsa_iqr(x,15,12,13,14); }
static inline void salsa_inv_half2_col(uint32_t x[16]){
    auto h2=[&](int a,int b,int c,int d){ x[a]^=rol32(x[d]+x[c],18); x[d]^=rol32(x[c]+x[b],13); };
    h2(0,4,8,12); h2(5,9,13,1); h2(10,14,2,6); h2(15,3,7,11);
}

static inline void chacha_qr(uint32_t x[16], int a, int b, int c, int d){
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],8);  x[c]+=x[d]; x[b]=rol32(x[b]^x[c],7);
}
static inline void chacha_r(uint32_t x[16], int nr){
    for(int r=0;r<nr;++r){
        if((r&1)==0){ chacha_qr(x,0,4,8,12); chacha_qr(x,1,5,9,13); chacha_qr(x,2,6,10,14); chacha_qr(x,3,7,11,15); }
        else        { chacha_qr(x,0,5,10,15); chacha_qr(x,1,6,11,12); chacha_qr(x,2,7,8,13); chacha_qr(x,3,4,9,14); }
    }
}
static inline void chacha_3p5(uint32_t x[16]){
    chacha_r(x, 3);
    auto h1=[&](int a,int b,int c,int d){ x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12); };
    h1(0,5,10,15); h1(1,6,11,12); h1(2,7,8,13); h1(3,4,9,14);
}
static inline void chacha_iqr(uint32_t x[16], int a, int b, int c, int d){
    x[b]=ror32(x[b],7)^x[c]; x[c]-=x[d]; x[d]=ror32(x[d],8)^x[a]; x[a]-=x[b];
    x[b]=ror32(x[b],12)^x[c]; x[c]-=x[d]; x[d]=ror32(x[d],16)^x[a]; x[a]-=x[b];
}
static inline void chacha_inv_col(uint32_t x[16]){ chacha_iqr(x,0,4,8,12); chacha_iqr(x,1,5,9,13); chacha_iqr(x,2,6,10,14); chacha_iqr(x,3,7,11,15); }
static inline void chacha_inv_diag(uint32_t x[16]){ chacha_iqr(x,0,5,10,15); chacha_iqr(x,1,6,11,12); chacha_iqr(x,2,7,8,13); chacha_iqr(x,3,4,9,14); }
static inline void chacha_inv_half2_diag(uint32_t x[16]){
    auto h2=[&](int a,int b,int c,int d){ x[b]=ror32(x[b],7)^x[c]; x[c]-=x[d]; x[d]=ror32(x[d],8)^x[a]; x[a]-=x[b]; };
    h2(0,5,10,15); h2(1,6,11,12); h2(2,7,8,13); h2(3,4,9,14);
}

int main(){
    // ================= 1. WAVE 46A: 8-ROUND (40.0%!) SALSA20 3.5r-INV (s_4.5) & 4.0r-INV (s_4.0) SMASH!! =================
    printf("=== 1. WAVE 46A: 8-ROUND (40.0%%!) SALSA20 3.5r-INVERSE (s_4.5) & 4.0r-INVERSE (s_4.0) SMASH ===\n");
    // Step 1a: Scan ALL 512 single bits of s_4.0 & s_4.5 for classic Salsa20 inputs in[7].b31 (Aumasson!) and in[8].b0 (our Wave 27B!)
    struct SHit { double c; int iw, ib, ow, ob; bool is45; };
    vector<SHit> sh40, sh45;
    for(auto [iw, ib] : vector<pair<int,int>>{{7,31},{8,0},{7,0},{8,31},{6,31},{9,0}}){
        uint64_t N=1ULL<<18; int64_t c40[512]={0}, c45[512]={0};
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x46A5400ULL ^ ((uint64_t)(iw*32+ib)<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int64_t l40[512]={0}, l45[512]={0};
            static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
            for(uint64_t it=0;it<N/nt;++it){
                uint32_t a[16], b[16];
                a[0]=CONSTS[0]; a[5]=CONSTS[1]; a[10]=CONSTS[2]; a[15]=CONSTS[3];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); a[idx[2*i]]=(uint32_t)r; a[idx[2*i+1]]=(uint32_t)(r>>32); }
                memcpy(b,a,64); b[iw]^=(1U<<ib);
                salsa_r(a,4); salsa_r(b,4);
                for(int w=0;w<16;++w){ uint32_t d=a[w]^b[w]; for(int k=0;k<32;++k) l40[32*w+k]+=(d>>k)&1; }
                auto h1=[&](uint32_t x[16],int p,int q,int r,int s){ x[q]^=rol32(x[p]+x[s],7); x[r]^=rol32(x[q]+x[p],9); };
                h1(a,0,4,8,12); h1(a,5,9,13,1); h1(a,10,14,2,6); h1(a,15,3,7,11);
                h1(b,0,4,8,12); h1(b,5,9,13,1); h1(b,10,14,2,6); h1(b,15,3,7,11);
                for(int w=0;w<16;++w){ uint32_t d=a[w]^b[w]; for(int k=0;k<32;++k) l45[32*w+k]+=(d>>k)&1; }
            }
            #pragma omp critical
            for(int k=0;k<512;++k){ c40[k]+=l40[k]; c45[k]+=l45[k]; }
        }
        for(int k=0;k<512;++k){
            double v40=fabs(1.0-2.0*(double)c40[k]/N), v45=fabs(1.0-2.0*(double)c45[k]/N);
            if(v40>=0.05) sh40.push_back({v40, iw, ib, k/32, k%32, false});
            if(v45>=0.03) sh45.push_back({v45, iw, ib, k/32, k%32, true});
        }
    }
    sort(sh40.begin(), sh40.end(), [](const SHit&x, const SHit&y){ return x.c > y.c; });
    sort(sh45.begin(), sh45.end(), [](const SHit&x, const SHit&y){ return x.c > y.c; });
    printf("  TOP s_4.0 hits (%zu >=0.05): ", sh40.size());
    for(int i=0;i<min(4,(int)sh40.size());++i) printf("in[%d].b%02d->s4[%d].b%02d(%.4f) ", sh40[i].iw, sh40[i].ib, sh40[i].ow, sh40[i].ob, sh40[i].c);
    printf("\n  TOP s_4.5 hits (%zu >=0.03): ", sh45.size());
    for(int i=0;i<min(4,(int)sh45.size());++i) printf("in[%d].b%02d->s4.5[%d].b%02d(%.4f) ", sh45[i].iw, sh45[i].ib, sh45[i].ow, sh45[i].ob, sh45[i].c);
    printf("\n");

    // Test 8-ROUND SALSA20 PNB on: (a) top 3 DISTINCT output words of s_4.5 (3.5r inv!) AND (b) top 2 DISTINCT output words of s_4.0 (4.0r inv!)!
    vector<SHit> picks;
    { set<int> sw; for(auto &h : sh45) if(!sw.count(h.ow) && picks.size()<4){ picks.push_back(h); sw.insert(h.ow); } }
    { set<int> sw; for(auto &h : sh40) if(!sw.count(h.ow) && picks.size()<7){ picks.push_back(h); sw.insert(h.ow); } }

    for(int pi=0; pi<(int)picks.size(); ++pi){
        auto H = picks[pi];
        vector<pair<double,int>> gam(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x46A8000ULL ^ ((uint64_t)pi<<52) ^ ((uint64_t)bit<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=SK_SALSA[bit/32], kb=bit%32;
            static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[H.iw]^=(1U<<H.ib);
                memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,8); salsa_r(z2,8);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                salsa_inv_row(t1); salsa_inv_col(t1); salsa_inv_row(t1);
                salsa_inv_row(t2); salsa_inv_col(t2); salsa_inv_row(t2);
                if(H.is45){ salsa_inv_half2_col(t1); salsa_inv_half2_col(t2); }
                else      { salsa_inv_col(t1); salsa_inv_col(t2); }
                int pt = ((t1[H.ow]^t2[H.ow])>>H.ob)&1;
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==H.iw)?in2[H.iw]:kg); }
                salsa_inv_row(g1); salsa_inv_col(g1); salsa_inv_row(g1);
                salsa_inv_row(g2); salsa_inv_col(g2); salsa_inv_row(g2);
                if(H.is45){ salsa_inv_half2_col(g1); salsa_inv_half2_col(g2); }
                else      { salsa_inv_col(g1); salsa_inv_col(g2); }
                int pf = ((g1[H.ow]^g2[H.ow])>>H.ob)&1;
                agree += (pt==pf);
            }
            gam[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam.begin(), gam.end());
        int n1=0, n8=0, n5=0, n3=0, n2=0;
        for(auto &p : gam){ if(p.first>=0.999) n1++; if(p.first>=0.8) n8++; if(p.first>=0.5) n5++; if(p.first>=0.3) n3++; if(p.first>=0.2) n2++; }
        printf("  8r SALSA20 (%s) in[%d].b%02d->[%2d].b%02d (fwd=%.4f): ex1:%2d | >=0.8:%2d | >=0.5:%2d | >=0.3:%2d | >=0.2:%2d\n",
               H.is45 ? "3.5r-inv s4.5" : "4.0r-inv s4.0", H.iw, H.ib, H.ow, H.ob, H.c, n1, n8, n5, n3, n2);
        if(n5 >= 25){
            for(int nsig : {180, 195, 205, 215, 225}){
                uint64_t N=1ULL<<24; int64_t ones=0;
                #pragma omp parallel reduction(+:ones)
                {
                    int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                    uint64_t rng=(0x46A8E00ULL ^ ((uint64_t)nsig<<40) ^ ((uint64_t)pi<<52)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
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
                        salsa_inv_row(g1); salsa_inv_col(g1); salsa_inv_row(g1);
                        salsa_inv_row(g2); salsa_inv_col(g2); salsa_inv_row(g2);
                        if(H.is45){ salsa_inv_half2_col(g1); salsa_inv_half2_col(g2); }
                        else      { salsa_inv_col(g1); salsa_inv_col(g2); }
                        ones += ((g1[H.ow]^g2[H.ow])>>H.ob)&1;
                    }
                }
                double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
                double dl=-2.0*log2(max(fabs(cor),1e-18))+3.0;
                printf("    *** 8r SALSA20 LIVE (nsig=%3d, %3d PNBs=0, N=2^24): corr=%+.6f (2^%.2f, %6.1f SIGMA!) -> TIME ~ 2^%.1f (%.1f bits < 2^256!!) ***\n",
                       nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z, nsig+dl, 256.0-(nsig+dl));
            }
        }
    }

    // ================= 2. WAVE 46B: EXHAUSTIVE 32,640 2-BIT s_3.5[4..11] (b,c-REG) SCAN ON CHACHA20!! =================
    printf("\n=== 2. WAVE 46B: EXHAUSTIVE 32,640 2-BIT s_3.5[4..11] (b,c-REG) SCAN ON CHACHA20 (N=2^18) ===\n");
    for(int ib : {6, 13, 14, 15, 21}){
        uint64_t N=1ULL<<18;
        vector<array<uint32_t,8>> diffs(N);
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x46B3500ULL ^ ((uint64_t)ib<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            uint64_t chunk=N/nt, s0=tid*chunk;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t a[16], b[16]; for(int i=0;i<4;++i) a[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); a[4+2*i]=(uint32_t)r; a[5+2*i]=(uint32_t)(r>>32); }
                memcpy(b,a,64); b[13]^=(1U<<ib);
                chacha_3p5(a); chacha_3p5(b);
                for(int w=0;w<8;++w) diffs[s0+it][w] = a[4+w]^b[4+w];
            }
        }
        // Pack into 64-bit bit-slices for instant popcount? With N=2^18, 256 bit-vectors of 4096 uint64_t -> 256x256 takes 0.05s!!
        int nw64 = N/64;
        vector<vector<uint64_t>> bs(256, vector<uint64_t>(nw64, 0ULL));
        #pragma omp parallel for schedule(static)
        for(int wi=0; wi<nw64; ++wi){
            uint64_t base=wi*64;
            for(int k=0;k<64;++k) for(int w=0;w<8;++w){
                uint32_t d=diffs[base+k][w];
                while(d){ int bt=__builtin_ctz(d); bs[w*32+bt][wi]|=(1ULL<<k); d&=d-1; }
            }
        }
        double best_z=0, best_c=0; int bi=0, bj=0, n6=0;
        #pragma omp parallel
        {
            double lz=0, lc=0; int li=0, lj=0, l6=0;
            #pragma omp for schedule(dynamic)
            for(int i=0;i<256;++i){
                const uint64_t *pi = bs[i].data();
                for(int j=i+1;j<256;++j){
                    const uint64_t *pj = bs[j].data();
                    uint64_t o=0;
                    for(int wi=0;wi<nw64;++wi) o += __builtin_popcountll(pi[wi]^pj[wi]);
                    double c=1.0-2.0*(double)o/N, z=fabs(c)*sqrt((double)N);
                    if(z>=6.0) l6++;
                    if(z>lz){ lz=z; lc=c; li=i; lj=j; }
                }
            }
            #pragma omp critical
            { n6+=l6; if(lz>best_z){ best_z=lz; best_c=lc; bi=li; bj=lj; } }
        }
        printf("  in[13].b%02d -> s3.5[4..11] (32,640 2-bit masks): hits>=6s: %4d | BEST (s3.5[%2d].b%02d ^ s3.5[%2d].b%02d): corr=%+.5f (%6.1fs!!)\n",
               ib, n6, 4+bi/32, bi%32, 4+bj/32, bj%32, best_c, best_z);
    }
    return 0;
}
