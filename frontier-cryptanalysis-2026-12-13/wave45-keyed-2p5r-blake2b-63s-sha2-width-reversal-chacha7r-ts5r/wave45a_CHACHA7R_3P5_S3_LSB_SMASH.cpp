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
static inline void chacha_half2_iqr(uint32_t x[16], int a, int b, int c, int d){
    x[b]=ror32(x[b],7)^x[c]; x[c]-=x[d]; x[d]=ror32(x[d],8)^x[a]; x[a]-=x[b];
}
static inline void chacha_r(uint32_t x[16], int nr){
    for(int r=0;r<nr;++r){
        if((r&1)==0){ chacha_qr(x,0,4,8,12); chacha_qr(x,1,5,9,13); chacha_qr(x,2,6,10,14); chacha_qr(x,3,7,11,15); }
        else        { chacha_qr(x,0,5,10,15); chacha_qr(x,1,6,11,12); chacha_qr(x,2,7,8,13); chacha_qr(x,3,4,9,14); }
    }
}
static inline void chacha_inv_col(uint32_t x[16]){ chacha_iqr(x,0,4,8,12); chacha_iqr(x,1,5,9,13); chacha_iqr(x,2,6,10,14); chacha_iqr(x,3,7,11,15); }
static inline void chacha_inv_diag(uint32_t x[16]){ chacha_iqr(x,0,5,10,15); chacha_iqr(x,1,6,11,12); chacha_iqr(x,2,7,8,13); chacha_iqr(x,3,4,9,14); }
static inline void chacha_inv_half2_diag(uint32_t x[16]){ chacha_half2_iqr(x,0,5,10,15); chacha_half2_iqr(x,1,6,11,12); chacha_half2_iqr(x,2,7,8,13); chacha_half2_iqr(x,3,4,9,14); }

// Exact prob-1.000 linear peel of s_3[w].b0 across half1_Diag4 -> 2 or 3 bits at s_3.5!
static const int DIAGS[4][4]={{0,5,10,15},{1,6,11,12},{2,7,8,13},{3,4,9,14}};
static inline int s3_lsb_from_s3p5(const uint32_t x[16], int w){
    // Find which diag contains w:
    for(int d=0;d<4;++d){
        int a=DIAGS[d][0], b=DIAGS[d][1], c=DIAGS[d][2], e=DIAGS[d][3];
        if(w==c) return ((x[c]^x[e])&1);                 // c_in.b0 = c_out.b0 ^ d_out.b0 (2 bits!)
        if(w==b) return (((x[b]>>12)^x[c])&1);           // b_in.b0 = b_out.b12 ^ c_out.b0 (2 bits!)
        if(w==e) return (((x[e]>>16)^x[a])&1);           // d_in.b0 = d_out.b16 ^ a_out.b0 (2 bits!)
        if(w==a) return ((x[a]^(x[b]>>12)^x[c])&1);      // a_in.b0 = a_out.b0 ^ b_in.b0 (3 bits!)
    }
    return 0;
}

int main(){
    // 0. Causal exactness check: verify s3_lsb_from_s3p5 == s_3[w].b0 on 10,000 random states for ALL 16 words!
    {
        uint64_t rng=0x45A001ULL;
        for(int it=0;it<1000;++it){
            uint32_t a[16], b[16];
            for(int i=0;i<16;++i) a[i]=(uint32_t)splitmix64(rng);
            memcpy(b,a,64);
            chacha_r(a,3); chacha_r(b,7);
            chacha_inv_col(b); chacha_inv_diag(b); chacha_inv_col(b); chacha_inv_half2_diag(b);
            for(int w=0;w<16;++w) if(s3_lsb_from_s3p5(b,w) != (int)(a[w]&1)){ printf("BUG w=%d!\n", w); return 1; }
        }
        printf("CAUSAL CHECK PASSED (16,000/16,000 exact bit-0 match: s_3[w].b0 == s3_lsb_from_s3p5(inv_3.5(s_7))!!)\n");
    }

    // 1. Scan ALL 128 public input bits in[12..15] x ALL 16 words s_3[0..15].b0 (N=2^16)!
    struct Cand { double c; int iw, ib, ow; };
    vector<Cand> cands;
    #pragma omp parallel
    {
        vector<Cand> lc;
        #pragma omp for schedule(dynamic)
        for(int idx=0; idx<128; ++idx){
            int iw=12+idx/32, ib=idx%32;
            uint64_t N=1ULL<<16; int64_t cnt[16]={0};
            uint64_t rng=(0x45A3000ULL ^ ((uint64_t)idx<<40))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0;it<N;++it){
                uint32_t a[16], b[16]; for(int i=0;i<4;++i) a[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); a[4+2*i]=(uint32_t)r; a[5+2*i]=(uint32_t)(r>>32); }
                memcpy(b,a,64); b[iw]^=(1U<<ib);
                chacha_r(a,3); chacha_r(b,3);
                for(int w=0;w<16;++w) cnt[w]+=(a[w]^b[w])&1;
            }
            for(int w=0;w<16;++w){
                double c=fabs(1.0-2.0*(double)cnt[w]/N);
                if(c >= 0.03) lc.push_back({c, iw, ib, w});
            }
        }
        #pragma omp critical
        cands.insert(cands.end(), lc.begin(), lc.end());
    }
    sort(cands.begin(), cands.end(), [](const Cand&x, const Cand&y){ return x.c > y.c; });
    printf("\n=== TOP 10 s_3[w].b0 CHACHA20 DISTINGUISHERS (EXACT 2/3-BIT s_3.5 PEEL!) ===\n");
    for(int i=0;i<min(10,(int)cands.size());++i)
        printf("  #%d: in[%2d].b%02d -> s_3[%2d].b00 (role %c) |corr|=%.5f (2^%.2f)\n",
               i, cands[i].iw, cands[i].ib, cands[i].ow, "abcd"[cands[i].ow/4], cands[i].c, log2(cands[i].c));

    // 2. Pick top unique role/word candidates (e.g., strongest c-reg, b-reg, d-reg, a-reg!) and run 7-ROUND ChaCha20 3.5r-inv PNB!!
    vector<Cand> pick; set<int> seen_role;
    for(auto &cd : cands){
        int role = cd.ow/4;
        if(seen_role.count(role) < 2 && (int)pick.size() < 4){
            // avoid identical (iw,ib,ow)
            bool dup=false; for(auto &p : pick) if(p.ow/4==role && p.ib==cd.ib) dup=true;
            if(!dup){ pick.push_back(cd); seen_role.insert(role); }
        }
    }
    // Actually pick top 1 per role (a,b,c,d):
    pick.clear(); seen_role.clear();
    for(auto &cd : cands){ int role=cd.ow/4; if(!seen_role.count(role)){ pick.push_back(cd); seen_role.insert(role); } }

    printf("\n=== 7-ROUND (35.0%%!) RFC 8439 CHACHA20 3.5r-INVERSE PNB ON ALL 4 REGISTER ROLES (a,b,c,d)! ===\n");
    for(int pi=0; pi<(int)pick.size(); ++pi){
        auto C = pick[pi];
        vector<pair<double,int>> gam(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x45AF700ULL ^ ((uint64_t)pi<<52) ^ ((uint64_t)bit<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=4+bit/32, kb=bit%32;
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[C.iw]^=(1U<<C.ib);
                memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,7); chacha_r(z2,7);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                chacha_inv_col(t1); chacha_inv_diag(t1); chacha_inv_col(t1); chacha_inv_half2_diag(t1);
                chacha_inv_col(t2); chacha_inv_diag(t2); chacha_inv_col(t2); chacha_inv_half2_diag(t2);
                int pt = s3_lsb_from_s3p5(t1, C.ow) ^ s3_lsb_from_s3p5(t2, C.ow);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==C.iw)?in2[C.iw]:kg); }
                chacha_inv_col(g1); chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_half2_diag(g1);
                chacha_inv_col(g2); chacha_inv_diag(g2); chacha_inv_col(g2); chacha_inv_half2_diag(g2);
                int pf = s3_lsb_from_s3p5(g1, C.ow) ^ s3_lsb_from_s3p5(g2, C.ow);
                agree += (pt==pf);
            }
            gam[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam.begin(), gam.end());
        int n1=0, n8=0, n5=0, n3=0, n2=0;
        for(auto &p : gam){ if(p.first>=0.999) n1++; if(p.first>=0.8) n8++; if(p.first>=0.5) n5++; if(p.first>=0.3) n3++; if(p.first>=0.2) n2++; }
        printf("  ROLE %c: in[%2d].b%02d -> s_3[%2d].b00 (fwd=%.4f): ex1:%2d | >=0.8:%2d | >=0.5:%2d | >=0.3:%2d | >=0.2:%2d\n",
               "abcd"[C.ow/4], C.iw, C.ib, C.ow, C.c, n1, n8, n5, n3, n2);
        if(n5 >= 35){
            for(int nsig : {175, 185, 195, 205, 215, 225}){
                uint64_t N=1ULL<<24; int64_t ones=0;
                #pragma omp parallel reduction(+:ones)
                {
                    int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                    uint64_t rng=(0x45AE700ULL ^ ((uint64_t)nsig<<40) ^ ((uint64_t)pi<<52)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                    for(uint64_t it=0;it<N/nt;++it){
                        uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                        for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                        for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                        memcpy(in2,in1,64); in2[C.iw]^=(1U<<C.ib);
                        memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,7); chacha_r(z2,7);
                        for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                        uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                        for(int i=4;i<12;++i) gkey[i]=0U;
                        for(int j=0;j<nsig;++j){ int b=gam[j].second; gkey[4+b/32]|=(in1[4+b/32]&(1U<<(b%32))); }
                        for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==C.iw)?in2[C.iw]:gkey[i]); }
                        chacha_inv_col(g1); chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_half2_diag(g1);
                        chacha_inv_col(g2); chacha_inv_diag(g2); chacha_inv_col(g2); chacha_inv_half2_diag(g2);
                        ones += s3_lsb_from_s3p5(g1, C.ow) ^ s3_lsb_from_s3p5(g2, C.ow);
                    }
                }
                double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
                double dl=-2.0*log2(max(fabs(cor),1e-18))+3.0;
                printf("    *** 7r LIVE (nsig=%3d, %3d PNBs=0, N=2^24): corr=%+.6f (2^%.2f, %6.1f SIGMA!) -> TIME ~ 2^%.1f (%.1f bits < 2^256!!) ***\n",
                       nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z, nsig+dl, 256.0-(nsig+dl));
            }
        }
    }
    return 0;
}
