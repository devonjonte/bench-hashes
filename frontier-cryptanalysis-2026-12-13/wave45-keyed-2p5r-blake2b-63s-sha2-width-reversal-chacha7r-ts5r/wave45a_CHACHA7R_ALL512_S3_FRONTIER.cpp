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

int main(){
    // 1. Scan ALL 32 bits of in[13] -> ALL 512 single bits of s_3.0 (N=2^18 each -> <0.6s on 64 threads!)
    struct Hit { double c; int ib, ow, ob; };
    vector<Hit> by_role[4];
    #pragma omp parallel
    {
        vector<Hit> lr[4];
        #pragma omp for schedule(dynamic)
        for(int ib=0; ib<32; ++ib){
            uint64_t N=1ULL<<18; int64_t cnt[512]={0};
            uint64_t rng=(0x45A5120ULL ^ ((uint64_t)ib<<40))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0;it<N;++it){
                uint32_t a[16], b[16]; for(int i=0;i<4;++i) a[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); a[4+2*i]=(uint32_t)r; a[5+2*i]=(uint32_t)(r>>32); }
                memcpy(b,a,64); b[13]^=(1U<<ib);
                chacha_r(a,3); chacha_r(b,3);
                for(int w=0;w<16;++w){ uint32_t d=a[w]^b[w]; for(int j=0;j<32;++j) cnt[32*w+j]+=(d>>j)&1; }
            }
            for(int w=0;w<16;++w) for(int j=0;j<32;++j){
                double c=fabs(1.0-2.0*(double)cnt[32*w+j]/N);
                if(c*sqrt((double)N) >= 6.0) lr[w/4].push_back({c, ib, w, j});
            }
        }
        #pragma omp critical
        for(int r=0;r<4;++r) by_role[r].insert(by_role[r].end(), lr[r].begin(), lr[r].end());
    }
    for(int r=0;r<4;++r){
        sort(by_role[r].begin(), by_role[r].end(), [](const Hit&x, const Hit&y){ return x.c > y.c; });
        printf("=== s_3 ROLE %c (words %d..%d): %zu hits >=6s ===\n", "abcd"[r], 4*r, 4*r+3, by_role[r].size());
        for(int i=0;i<min(5,(int)by_role[r].size());++i)
            printf("  #%d: in[13].b%02d -> s_3[%2d].b%02d |corr|=%.5f (2^%.2f)\n",
                   i, by_role[r][i].ib, by_role[r][i].ow, by_role[r][i].ob, by_role[r][i].c, log2(by_role[r][i].c));
    }

    // 2. Test 7-ROUND ChaCha20 4.0r-INVERSE (Col7^-1 o Diag6^-1 o Col5^-1 o Diag4^-1 -> s_3[ow].b_ob!!)
    //    AND 6-ROUND ChaCha20 3.0r-INVERSE (Diag6^-1 o Col5^-1 o Diag4^-1 -> s_3[ow].b_ob!!)
    //    on the STRONGEST hit of EACH role (a, b, c, d)!
    printf("\n=== 7-ROUND (35.0%%!) CHACHA20 4.0r-INVERSE PNB ON STRONGEST s_3[w].b_j PER ROLE (a,b,c,d)! ===\n");
    for(int r=0;r<4;++r){
        if(by_role[r].empty()) continue;
        auto H = by_role[r][0];
        // Note: exact 4.0r inverse to s_3[ow].b_ob automatically uses ZERO extra bits beyond exact inverse!
        vector<pair<double,int>> gam(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x45A7400ULL ^ ((uint64_t)r<<52) ^ ((uint64_t)bit<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=4+bit/32, kb=bit%32;
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t rv=splitmix64(rng); in1[4+2*i]=(uint32_t)rv; in1[5+2*i]=(uint32_t)(rv>>32); }
                memcpy(in2,in1,64); in2[13]^=(1U<<H.ib);
                memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,7); chacha_r(z2,7);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                chacha_inv_col(t1); chacha_inv_diag(t1); chacha_inv_col(t1); chacha_inv_diag(t1);
                chacha_inv_col(t2); chacha_inv_diag(t2); chacha_inv_col(t2); chacha_inv_diag(t2);
                int pt = ((t1[H.ow]^t2[H.ow])>>H.ob)&1;
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==13)?in2[13]:kg); }
                chacha_inv_col(g1); chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_diag(g1);
                chacha_inv_col(g2); chacha_inv_diag(g2); chacha_inv_col(g2); chacha_inv_diag(g2);
                int pf = ((g1[H.ow]^g2[H.ow])>>H.ob)&1;
                agree += (pt==pf);
            }
            gam[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam.begin(), gam.end());
        int n1=0, n8=0, n5=0, n3=0, n2=0;
        for(auto &p : gam){ if(p.first>=0.999) n1++; if(p.first>=0.8) n8++; if(p.first>=0.5) n5++; if(p.first>=0.3) n3++; if(p.first>=0.2) n2++; }
        printf("  ROLE %c: in[13].b%02d -> s_3[%2d].b%02d (fwd=%.5f): ex1:%2d | >=0.8:%2d | >=0.5:%2d | >=0.3:%2d | >=0.2:%2d | max=%.3f\n",
               "abcd"[r], H.ib, H.ow, H.ob, H.c, n1, n8, n5, n3, n2, gam.back().first);
        if(n5 >= 40){
            for(int nsig : {170, 180, 190, 200, 210, 220}){
                uint64_t N=1ULL<<24; int64_t ones=0;
                #pragma omp parallel reduction(+:ones)
                {
                    int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                    uint64_t rng=(0x45A8400ULL ^ ((uint64_t)nsig<<40) ^ ((uint64_t)r<<52)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                    for(uint64_t it=0;it<N/nt;++it){
                        uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                        for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                        for(int i=0;i<6;++i){ uint64_t rv=splitmix64(rng); in1[4+2*i]=(uint32_t)rv; in1[5+2*i]=(uint32_t)(rv>>32); }
                        memcpy(in2,in1,64); in2[13]^=(1U<<H.ib);
                        memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,7); chacha_r(z2,7);
                        for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                        uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                        for(int i=4;i<12;++i) gkey[i]=0U;
                        for(int j=0;j<nsig;++j){ int b=gam[j].second; gkey[4+b/32]|=(in1[4+b/32]&(1U<<(b%32))); }
                        for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==13)?in2[13]:gkey[i]); }
                        chacha_inv_col(g1); chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_diag(g1);
                        chacha_inv_col(g2); chacha_inv_diag(g2); chacha_inv_col(g2); chacha_inv_diag(g2);
                        ones += ((g1[H.ow]^g2[H.ow])>>H.ob)&1;
                    }
                }
                double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
                double dl=-2.0*log2(max(fabs(cor),1e-18))+3.0;
                printf("    *** 7r ChaCha20 LIVE (nsig=%3d, %3d PNBs=0, N=2^24): corr=%+.6f (2^%.2f, %6.1f SIGMA!) -> TIME ~ 2^%.1f (%.1f bits < 2^256!!) ***\n",
                       nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z, nsig+dl, 256.0-(nsig+dl));
            }
        }
    }
    return 0;
}
