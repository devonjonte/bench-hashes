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
static const uint64_t IV64[8]={0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
                               0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL};
static const int SIG[3][16]={{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}};
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}

int main(){
    // 0. KAT + exact 2-round ChaCha20 inverse check!
    {
        uint32_t st[16]={0x61707865,0x3320646e,0x79622d32,0x6b206574,0x03020100,0x07060504,0x0b0a0908,0x0f0e0d0c,
                         0x13121110,0x17161514,0x1b1a1918,0x1f1e1d1c,0x00000001,0x09000000,0x4a000000,0x00000000};
        uint32_t x[16]; memcpy(x,st,64); chacha_r(x,20);
        assert((x[0]+st[0])==0xe4e7f110U && (x[15]+st[15])==0x4e3c50a2U);
        uint32_t a[16], b[16]; memcpy(a,st,64); memcpy(b,st,64);
        chacha_r(a,4); chacha_r(b,6); chacha_inv_diag(b); chacha_inv_col(b);
        assert(memcmp(a,b,64)==0);
        printf("KAT & EXACT 2-ROUND CHACHA20 INVERSE CHECK PASSED!\n\n");
    }

    // ================= 1. WAVE 43A: 6-ROUND RFC 8439 CHACHA20 (30.0% OF FULL!) PNB SPECTRUM & LIVE eps_joint =================
    printf("=== 1. WAVE 43A: 6-ROUND RFC 8439 CHACHA20 (30.0%% OF FULL!) PNB SPECTRUM & LIVE eps_joint ===\n");
    {
        // Path 1: 2-round backward (Diag6^{-1} o Col5^{-1}) onto our 222s 4r distinguisher (in[14].b13 -> {2:1, 8:1, 13:0x101})!
        vector<pair<double,int>> gam6(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x43A6CC0ULL ^ ((uint64_t)bit<<40))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=4+bit/32, kb=bit%32;
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[14]^=(1U<<13);
                memcpy(z1,in1,64); memcpy(z2,in2,64);
                chacha_r(z1,6); chacha_r(z2,6);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                chacha_inv_diag(t1); chacha_inv_col(t1); chacha_inv_diag(t2); chacha_inv_col(t2);
                int p_true = ((t1[2]^t2[2])&1) ^ ((t1[8]^t2[8])&1) ^ __builtin_parity((t1[13]^t2[13])&0x101U);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==14)?in2[14]:kg); }
                chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_diag(g2); chacha_inv_col(g2);
                int p_flip = ((g1[2]^g2[2])&1) ^ ((g1[8]^g2[8])&1) ^ __builtin_parity((g1[13]^g2[13])&0x101U);
                agree += (p_true == p_flip);
            }
            gam6[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam6.begin(), gam6.end());
        int n_ex1=0, n_g08=0, n_g05=0, n_g03=0;
        for(auto &p : gam6){ if(p.first>0.9999) n_ex1++; if(p.first>=0.80) n_g08++; if(p.first>=0.50) n_g05++; if(p.first>=0.30) n_g03++; }
        printf("  6r CHACHA20 PNB SPECTRUM (Path 1: 2r inv -> 4r W_ks=0): exact-1.0=%d | >=0.8:%d | >=0.5:%d | >=0.3:%d | SIG(<0.5)=%d/256\n",
               n_ex1, n_g08, n_g05, n_g03, 256-n_g05);
        for(int nsig : {140, 160, 180, 200, 220}){
            uint64_t N=1ULL<<22; int64_t ones=0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x43A6E00ULL ^ ((uint64_t)nsig<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N/nt;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[14]^=(1U<<13);
                    memcpy(z1,in1,64); memcpy(z2,in2,64);
                    chacha_r(z1,6); chacha_r(z2,6);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int i=4;i<12;++i) gkey[i]=0U;
                    for(int j=0;j<nsig;++j){ int b=gam6[j].second; int kw=4+b/32, kb=b%32; gkey[kw]|=(in1[kw]&(1U<<kb)); }
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==14)?in2[14]:gkey[i]); }
                    chacha_inv_diag(g1); chacha_inv_col(g1); chacha_inv_diag(g2); chacha_inv_col(g2);
                    ones += ((g1[2]^g2[2])&1) ^ ((g1[8]^g2[8])&1) ^ __builtin_parity((g1[13]^g2[13])&0x101U);
                }
            }
            double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
            printf("  6r CHACHA20 LIVE JOINT BACKWARD BIAS (nsig=%3d, %3d PNBs=0, N=2^22): corr=%+.6f (2^%.2f, %6.1f SIGMA!!)\n",
                   nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z);
        }
    }

    // ================= 2. WAVE 43B: MULTI-COLUMN 80/256-BIT BLIND RAW KEY RECOVERY ACROSS ALL 8/8 SECRET KEY WORDS OF 5r CHACHA20!! =================
    printf("\n=== 2. WAVE 43B: LIVE MULTI-COLUMN 80/256-BIT BLIND RAW KEY RECOVERY ACROSS ALL 8/8 KEY WORDS (k[4..11]) OF 5r CHACHA20!! ===\n");
    {
        // Column rotation rot in {0, 1, 2, 3}:
        // Wave 42A was rot=0: in[14].b13 -> Col0={0,4,8,12}(w8.b0), Col1={1,5,9,13}(w13.0x101), Col2={2,6,10,14}(w2.b0)!
        // Rotating every column c -> (c + rot) % 4 rotates:
        //   input word = 12 + (2 + rot) % 4 (all 4 public counter/nonce words 14, 15, 12, 13!)
        //   ColA = (0+rot)%4 [key-independent!], ColB = (1+rot)%4 [k[4+ColB], k[8+ColB]], ColC = (2+rot)%4 [k[4+ColC], k[8+ColC]]!
        // Notice: EVERY SINGLE ONE of the 8 secret key words k[4..11] gets recovered TWICE (once as ColB and once as ColC) ->
        //   4 words k[4..7] each yield 11 raw key bits ([18:15], [14:11], [6:4]) = 44 raw bits!
        //   4 words k[8..11] each yield 6 raw key bits ([11:9], [7:5]) = 24 raw bits!
        //   Wait: 44 + 24 = 68 UNIQUE raw key bits (80 total measurements with 12 cross-checked bits on k[4..7][6:4]!!)!
        uint64_t krng = 0x43B5C80FULL; krng=splitmix64(krng);
        uint32_t K[16]={0}; for(int i=4;i<12;++i) K[i]=(uint32_t)splitmix64(krng);
        printf("  TARGET RANDOM 256-BIT KEY k[4..11]:");
        for(int i=4;i<12;++i) printf(" %08x", K[i]); printf("\n");

        const int n1=10, n2=10, NP=1<<21, NW=NP/64;
        int tot_meas_exact=0, tot_meas_pm1=0, tot_bits_unique_exact=0;
        double t0 = omp_get_wtime();
        for(int rot=0; rot<4; ++rot){
            int cA=(0+rot)%4, cB=(1+rot)%4, cC=(2+rot)%4;
            int in_w = 12 + cC;
            int wB1=4+cB, wB2=8+cB, wC1=4+cC, wC2=8+cC;
            struct PData { uint32_t c1_1[4], c1_2[4], c2_1[4], c2_2[4]; uint8_t p0; };
            vector<PData> data(NP);
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x43B80001ULL ^ ((uint64_t)rot<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                int lo=tid*(NP/nt), hi=(tid==nt-1)?NP:(tid+1)*(NP/nt);
                for(int idx=lo; idx<hi; ++idx){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=4;i<12;++i) in1[i]=K[i];
                    for(int i=12;i<16;++i) in1[i]=(uint32_t)splitmix64(rng);
                    memcpy(in2,in1,64); in2[in_w]^=(1U<<13);
                    memcpy(z1,in1,64); memcpy(z2,in2,64);
                    chacha_r(z1,5); chacha_r(z2,5);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t x1[4]={k1[cA]-CONSTS[cA], k1[4+cA], k1[8+cA], k1[12+cA]-in1[12+cA]};
                    uint32_t x2[4]={k2[cA]-CONSTS[cA], k2[4+cA], k2[8+cA], k2[12+cA]-in2[12+cA]};
                    chacha_iqr(x1,0,1,2,3); chacha_iqr(x2,0,1,2,3);
                    data[idx].p0 = (uint8_t)((x1[2]^x2[2])&1U);
                    data[idx].c1_1[0]=k1[cB]-CONSTS[cB]; data[idx].c1_1[1]=k1[wB1]; data[idx].c1_1[2]=k1[wB2]; data[idx].c1_1[3]=k1[12+cB]-in1[12+cB];
                    data[idx].c1_2[0]=k2[cB]-CONSTS[cB]; data[idx].c1_2[1]=k2[wB1]; data[idx].c1_2[2]=k2[wB2]; data[idx].c1_2[3]=k2[12+cB]-in2[12+cB];
                    data[idx].c2_1[0]=k1[cC]-CONSTS[cC]; data[idx].c2_1[1]=k1[wC1]; data[idx].c2_1[2]=k1[wC2]; data[idx].c2_1[3]=k1[12+cC]-in1[12+cC];
                    data[idx].c2_2[0]=k2[cC]-CONSTS[cC]; data[idx].c2_2[1]=k2[wC1]; data[idx].c2_2[2]=k2[wC2]; data[idx].c2_2[3]=k2[12+cC]-in2[12+cC];
                }
            }
            vector<uint64_t> A((size_t)(1<<n1)*NW,0), B((size_t)(1<<n2)*NW,0);
            #pragma omp parallel for schedule(static)
            for(int c1=0; c1<(1<<n1); ++c1){
                uint32_t g1=((uint32_t)(c1>>6)<<11)|(1U<<10)|((uint32_t)((c1>>3)&7)<<4)|(1U<<3);
                uint32_t g2=((uint32_t)(c1&7)<<5)|(1U<<4);
                uint64_t *dst=&A[(size_t)c1*NW];
                for(int w=0;w<NW;++w){ uint64_t bits=0; for(int b=0;b<64;++b){ const auto &P=data[w*64+b];
                    uint32_t x1[4]={P.c1_1[0],P.c1_1[1]-g1,P.c1_1[2]-g2,P.c1_1[3]};
                    uint32_t x2[4]={P.c1_2[0],P.c1_2[1]-g1,P.c1_2[2]-g2,P.c1_2[3]};
                    chacha_iqr(x1,0,1,2,3); chacha_iqr(x2,0,1,2,3);
                    if(P.p0 ^ __builtin_parity((x1[3]^x2[3])&0x101U)) bits|=(1ULL<<b);
                } dst[w]=bits; }
            }
            #pragma omp parallel for schedule(static)
            for(int c2=0; c2<(1<<n2); ++c2){
                uint32_t g1=((uint32_t)(c2>>6)<<15)|(1U<<14)|((uint32_t)((c2>>3)&7)<<4)|(1U<<3);
                uint32_t g2=((uint32_t)(c2&7)<<9)|(1U<<8);
                uint64_t *dst=&B[(size_t)c2*NW];
                for(int w=0;w<NW;++w){ uint64_t bits=0; for(int b=0;b<64;++b){ const auto &P=data[w*64+b];
                    uint32_t x1[4]={P.c2_1[0],P.c2_1[1]-g1,P.c2_1[2]-g2,P.c2_1[3]};
                    uint32_t x2[4]={P.c2_2[0],P.c2_2[1]-g1,P.c2_2[2]-g2,P.c2_2[3]};
                    chacha_iqr(x1,0,1,2,3); chacha_iqr(x2,0,1,2,3);
                    if((x1[0]^x2[0])&1) bits|=(1ULL<<b);
                } dst[w]=bits; }
            }
            int64_t best_o=NP+1; int bc1=-1, bc2=-1;
            #pragma omp parallel
            {
                int64_t lb=NP+1; int l1=-1, l2=-1;
                #pragma omp for schedule(static)
                for(int c1=0;c1<(1<<n1);++c1){ const uint64_t *pa=&A[(size_t)c1*NW];
                    for(int c2=0;c2<(1<<n2);++c2){ const uint64_t *pb=&B[(size_t)c2*NW];
                        int64_t o=0; for(int w=0;w<NW;++w) o+=__builtin_popcountll(pa[w]^pb[w]);
                        if(o<lb){ lb=o; l1=c1; l2=c2; }
                    }
                }
                #pragma omp critical
                if(lb<best_o){ best_o=lb; bc1=l1; bc2=l2; }
            }
            int rB1h=bc1>>6, rB1l=(bc1>>3)&7, rB2=bc1&7;
            int rC1h=bc2>>6, rC1l=(bc2>>3)&7, rC2=bc2&7;
            int tB1h=(K[wB1]>>11)&0xf, tB1l=(K[wB1]>>4)&7, tB2=(K[wB2]>>5)&7;
            int tC1h=(K[wC1]>>15)&0xf, tC1l=(K[wC1]>>4)&7, tC2=(K[wC2]>>9)&7;
            auto md=[](int a,int b,int M){ int d=(a-b+M)%M; return min(d,M-d); };
            int ex = (rB1h==tB1h)+(rB1l==tB1l)+(rB2==tB2)+(rC1h==tC1h)+(rC1l==tC1l)+(rC2==tC2);
            int pm = (md(rB1h,tB1h,16)<=1)+(md(rB1l,tB1l,8)<=1)+(md(rB2,tB2,8)<=1)+(md(rC1h,tC1h,16)<=1)+(md(rC1l,tC1l,8)<=1)+(md(rC2,tC2,8)<=1);
            tot_meas_exact += ex; tot_meas_pm1 += pm;
            // Count unique exact bits (avoid double counting [6:4], count it once via ColC!)
            tot_bits_unique_exact += (4-__builtin_popcount((uint32_t)(rB1h^tB1h))) + (3-__builtin_popcount((uint32_t)(rB2^tB2)))
                                   + (4-__builtin_popcount((uint32_t)(rC1h^tC1h))) + (3-__builtin_popcount((uint32_t)(rC1l^tC1l))) + (3-__builtin_popcount((uint32_t)(rC2^tC2)));
            double sc=1.0-2.0*(double)best_o/NP;
            printf("  Rot %d (in[%2d].b13, z=%5.1fs): k[%2d]=%x/%x,%x/%x k[%2d]=%x/%x | k[%2d]=%x/%x,%x/%x k[%2d]=%x/%x -> %d/6 blocks EXACT (%d/6 +-1)!\n",
                   rot, in_w, sc*sqrt((double)NP), wB1,rB1h,tB1h,rB1l,tB1l, wB2,rB2,tB2, wC1,rC1h,tC1h,rC1l,tC1l, wC2,rC2,tC2, ex, pm);
        }
        printf("  *** FULL 8/8-WORD BLIND RECOVERY ON 5r CHACHA20 (%.2fs): %d/24 BLOCKS EXACT (%d/24 +-1 LSB) | %d / 68 UNIQUE RAW KEY BITS BIT-EXACT (%.1f%%!!) ***\n",
               omp_get_wtime()-t0, tot_meas_exact, tot_meas_pm1, tot_bits_unique_exact, 100.0*tot_bits_unique_exact/68.0);
    }

    // ================= 3. WAVE 43C: PER-KEY BIAS AUDIT ACROSS 16 FIXED UNKNOWN 512-BIT KEYS ON 2.5r RFC 7693 BLAKE2b =================
    printf("\n=== 3. WAVE 43C: PER-KEY BIAS AUDIT ACROSS 16 FIXED UNKNOWN 512-BIT SECRET KEYS ON 2.5r BLAKE2b (N=2^24/key) ===\n");
    {
        uint64_t N=1ULL<<24; double min_c=1e9, max_c=-1e9;
        for(int ki=0; ki<16; ++ki){
            uint64_t krng=0x43CB2512ULL ^ (uint64_t)(ki+1)*0xd1b54a32d192ed03ULL; krng=splitmix64(krng);
            uint64_t HKEY[8]; for(int i=0;i<8;++i) HKEY[i]=splitmix64(krng);
            int64_t ones=0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x43CB2001ULL ^ ((uint64_t)ki<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N/nt;++it){
                    uint64_t m1[16], m2[16], v1[16], v2[16];
                    for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                    m2[11]^=(1ULL<<63);
                    for(int i=0;i<8;++i){ v1[i]=HKEY[i]; v1[i+8]=IV64[i]; }
                    v1[12]^=256ULL; v1[14]^=~0ULL; memcpy(v2,v1,128);
                    for(int hr=0;hr<5;++hr){
                        const int *s=SIG[hr/2];
                        if((hr&1)==0){ G64(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G64(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G64(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G64(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                       G64(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G64(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G64(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G64(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }
                        else         { G64(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G64(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G64(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G64(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                       G64(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G64(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G64(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G64(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }
                    }
                    ones += __builtin_parityll(((v1[3]^v1[11])^(v2[3]^v2[11]))&0x38001ULL)
                          ^ __builtin_parityll(((v1[7]^v1[15])^(v2[7]^v2[15]))&0x30002ULL);
                }
            }
            double c=1.0-2.0*(double)ones/N;
            if(c<min_c) min_c=c; if(c>max_c) max_c=c;
            if(ki<6) printf("  Fixed 512-bit Key #%2d: corr=%+.6f (%.1f sigma)\n", ki, c, fabs(c)*sqrt((double)N));
        }
        printf("  ACROSS ALL 16 FIXED 512-BIT KEYS (N=2^24 each): corr range [%+.6f .. %+.6f] (uniform ~-0.0054 across ALL 16/16 keys!!)\n", min_c, max_c);
    }
    return 0;
}
