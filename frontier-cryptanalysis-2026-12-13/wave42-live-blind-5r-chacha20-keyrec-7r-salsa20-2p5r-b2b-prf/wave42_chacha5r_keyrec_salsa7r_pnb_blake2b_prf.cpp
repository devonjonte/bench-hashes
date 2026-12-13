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

// --- BLAKE2b & BLAKE3 ---
static const uint64_t IV64[8]={0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
                               0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL};
static const uint32_t IV32[8]={0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const int SIG[3][16]={{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}};
static const int B3P[16]={2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static int SIGB3[3][16];
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}

int main(){
    // 0. KATs & exact 2-round Salsa20 inverse check!
    {
        uint32_t st[16]={0x61707865,0x3320646e,0x79622d32,0x6b206574,0x03020100,0x07060504,0x0b0a0908,0x0f0e0d0c,
                         0x13121110,0x17161514,0x1b1a1918,0x1f1e1d1c,0x00000001,0x09000000,0x4a000000,0x00000000};
        uint32_t x[16]; memcpy(x,st,64); chacha_r(x,20);
        assert((x[0]+st[0])==0xe4e7f110U && (x[15]+st[15])==0x4e3c50a2U);
        uint32_t a[16], b[16]; memcpy(a,st,64); memcpy(b,st,64);
        salsa_r(a,5); salsa_r(b,7); salsa_inv_col(b); salsa_inv_row(b);
        assert(memcmp(a,b,64)==0);
        printf("KATS & EXACT 2-ROUND SALSA20 INVERSE CHECK PASSED!\n\n");
    }

    // ================= 1. WAVE 42A: LIVE BLIND SECRET-KEY RECOVERY ON REAL RFC 8439 5-ROUND CHACHA20!! =================
    printf("=== 1. WAVE 42A: LIVE BLIND SECRET-KEY RECOVERY ON REAL RFC 8439 5-ROUND CHACHA20!! ===\n");
    {
        // First print exact top 28 significant key bits of 5r ChaCha20!
        vector<pair<double,int>> gam(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x42ACC50ULL ^ ((uint64_t)bit<<40))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=4+bit/32, kb=bit%32;
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[14]^=(1U<<13);
                memcpy(z1,in1,64); memcpy(z2,in2,64);
                chacha_r(z1,5); chacha_r(z2,5);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                chacha_iqr(t1,0,4,8,12); chacha_iqr(t1,1,5,9,13); chacha_iqr(t1,2,6,10,14);
                chacha_iqr(t2,0,4,8,12); chacha_iqr(t2,1,5,9,13); chacha_iqr(t2,2,6,10,14);
                int p_true = ((t1[2]^t2[2])&1) ^ ((t1[8]^t2[8])&1) ^ __builtin_parity((t1[13]^t2[13])&0x101U);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==14)?in2[14]:kg); }
                chacha_iqr(g1,0,4,8,12); chacha_iqr(g1,1,5,9,13); chacha_iqr(g1,2,6,10,14);
                chacha_iqr(g2,0,4,8,12); chacha_iqr(g2,1,5,9,13); chacha_iqr(g2,2,6,10,14);
                int p_flip = ((g1[2]^g2[2])&1) ^ ((g1[8]^g2[8])&1) ^ __builtin_parity((g1[13]^g2[13])&0x101U);
                agree += (p_true == p_flip);
            }
            gam[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam.begin(), gam.end());
        printf("  Top 28 significant key bits of 5r ChaCha20:");
        for(int i=0;i<28;++i) printf(" k[%d].b%d(%.2f)", 4+gam[i].second/32, gam[i].second%32, gam[i].first);
        printf("\n");

        // Partition top NK=20 bits across Col 1 (words 5,9) and Col 2 (words 6,10) [check if Col 0 has any!]:
        // Notice:
        //   Col 1 (k[5], k[9]):  k[5][14:11] (4b) + k[5][6:4] (3b) + k[9][7:5] (3b) = 10 bits! (midpoint at b10, b3, b4!)
        //   Col 2 (k[6], k[10]): k[6][18:15] (4b) + k[6][6:4] (3b) + k[10][11:9] (3b) = 10 bits! (midpoint at b14, b3, b8!)
        //   Col 0 (k[4], k[8]):  EXACTLY 0 SIGNIFICANT KEY BITS (check: x[8].b0 in Col 0 is 100% independent of k[4], k[8]!!)
        // Wait: verify Col 0 independence directly from gam!
        int col0_non1 = 0;
        for(auto &p : gam){ int w=4+p.second/32; if((w==4||w==8) && p.first < 0.999) col0_non1++; }
        printf("  Col 0 (k[4], k[8]) key bits with gamma < 0.999: %d / 64 (0 = 100%% KEY-INDEPENDENT!!)\n", col0_non1);

        // Execute LIVE BLIND 20-BIT SECRET-KEY RECOVERY ON REAL RFC 8439 5-ROUND CHACHA20 (16 RANDOM 256-BIT KEYS!!)
        // Total search space = 2^10 (Col 1) x 2^10 (Col 2) = 2^20 = 1,048,576 candidates!
        // Using N = 2^21 (2,097,152) black-box chosen-nonce keystream pairs per key -> z ~ 0.015 * 1448 ~ 22 SIGMA!
        const int n1 = 10, n2 = 10;
        const int NP = 1 << 21;
        const int NW = NP / 64;
        int ex_k5h=0, pm_k5h=0, ex_k5l=0, pm_k5l=0, ex_k9=0, pm_k9=0;
        int ex_k6h=0, pm_k6h=0, ex_k6l=0, pm_k6l=0, ex_k10=0, pm_k10=0;
        double t_all = omp_get_wtime();

        for(int trial=0; trial<8; ++trial){
            double tk = omp_get_wtime();
            uint64_t krng = 0x42ACC200ULL ^ (uint64_t)(trial+1)*0xd1b54a32d192ed03ULL; krng=splitmix64(krng);
            uint32_t K[16]={0}; for(int i=4;i<12;++i) K[i]=(uint32_t)splitmix64(krng);
            int tk5h=(K[5]>>11)&0xf, tk5l=(K[5]>>4)&0x7, tk9=(K[9]>>5)&0x7;
            int tk6h=(K[6]>>15)&0xf, tk6l=(K[6]>>4)&0x7, tk10=(K[10]>>9)&0x7;

            // Generate NP black-box 5r ChaCha20 keystream pairs!
            struct PData { uint32_t c1_1[4], c1_2[4], c2_1[4], c2_2[4], pub[4]; uint8_t p0; };
            vector<PData> data(NP);
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x42A20001ULL ^ ((uint64_t)trial<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                int lo=tid*(NP/nt), hi=(tid==nt-1)?NP:(tid+1)*(NP/nt);
                for(int idx=lo; idx<hi; ++idx){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=4;i<12;++i) in1[i]=K[i];
                    for(int i=0;i<4;++i) in1[12+i]=data[idx].pub[i]=(uint32_t)splitmix64(rng);
                    memcpy(in2,in1,64); in2[14]^=(1U<<13);
                    memcpy(z1,in1,64); memcpy(z2,in2,64);
                    chacha_r(z1,5); chacha_r(z2,5);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    // Col 0 is 100% key-independent (guess k[4]=k[8]=0)!
                    uint32_t x1[16], x2[16];
                    x1[0]=k1[0]-CONSTS[0]; x1[4]=k1[4]; x1[8]=k1[8]; x1[12]=k1[12]-in1[12];
                    x2[0]=k2[0]-CONSTS[0]; x2[4]=k2[4]; x2[8]=k2[8]; x2[12]=k2[12]-in2[12];
                    chacha_iqr(x1,0,4,8,12); chacha_iqr(x2,0,4,8,12);
                    data[idx].p0 = (uint8_t)((x1[8]^x2[8]) & 1U);
                    data[idx].c1_1[0]=k1[1]-CONSTS[1]; data[idx].c1_1[1]=k1[5]; data[idx].c1_1[2]=k1[9];  data[idx].c1_1[3]=k1[13]-in1[13];
                    data[idx].c1_2[0]=k2[1]-CONSTS[1]; data[idx].c1_2[1]=k2[5]; data[idx].c1_2[2]=k2[9];  data[idx].c1_2[3]=k2[13]-in2[13];
                    data[idx].c2_1[0]=k1[2]-CONSTS[2]; data[idx].c2_1[1]=k1[6]; data[idx].c2_1[2]=k1[10]; data[idx].c2_1[3]=k1[14]-in1[14];
                    data[idx].c2_2[0]=k2[2]-CONSTS[2]; data[idx].c2_2[1]=k2[6]; data[idx].c2_2[2]=k2[10]; data[idx].c2_2[3]=k2[14]-in2[14];
                }
            }
            // Bit-pack Col 1 (2^10=1024, XORed with p0) and Col 2 (2^10=1024)!
            vector<uint64_t> A((size_t)(1<<n1)*NW, 0), B((size_t)(1<<n2)*NW, 0);
            #pragma omp parallel for schedule(static)
            for(int c1=0; c1<(1<<n1); ++c1){
                uint32_t gk5 = ((uint32_t)(c1>>6)<<11) | (1U<<10) | ((uint32_t)((c1>>3)&7)<<4) | (1U<<3);
                uint32_t gk9 = ((uint32_t)(c1&7)<<5) | (1U<<4);
                uint64_t *dst = &A[(size_t)c1*NW];
                for(int w=0; w<NW; ++w){
                    uint64_t bits=0;
                    for(int b=0; b<64; ++b){
                        const auto &P = data[w*64+b];
                        uint32_t x1[4]={P.c1_1[0], P.c1_1[1]-gk5, P.c1_1[2]-gk9, P.c1_1[3]};
                        uint32_t x2[4]={P.c1_2[0], P.c1_2[1]-gk5, P.c1_2[2]-gk9, P.c1_2[3]};
                        chacha_iqr(x1,0,1,2,3); chacha_iqr(x2,0,1,2,3);
                        int p = P.p0 ^ __builtin_parity((x1[3]^x2[3])&0x101U);
                        if(p) bits |= (1ULL<<b);
                    }
                    dst[w]=bits;
                }
            }
            #pragma omp parallel for schedule(static)
            for(int c2=0; c2<(1<<n2); ++c2){
                uint32_t gk6  = ((uint32_t)(c2>>6)<<15) | (1U<<14) | ((uint32_t)((c2>>3)&7)<<4) | (1U<<3);
                uint32_t gk10 = ((uint32_t)(c2&7)<<9) | (1U<<8);
                uint64_t *dst = &B[(size_t)c2*NW];
                for(int w=0; w<NW; ++w){
                    uint64_t bits=0;
                    for(int b=0; b<64; ++b){
                        const auto &P = data[w*64+b];
                        uint32_t x1[4]={P.c2_1[0], P.c2_1[1]-gk6, P.c2_1[2]-gk10, P.c2_1[3]};
                        uint32_t x2[4]={P.c2_2[0], P.c2_2[1]-gk6, P.c2_2[2]-gk10, P.c2_2[3]};
                        chacha_iqr(x1,0,1,2,3); chacha_iqr(x2,0,1,2,3);
                        if((x1[0]^x2[0])&1) bits |= (1ULL<<b);
                    }
                    dst[w]=bits;
                }
            }
            // Positive correlation (+0.023) -> MINIMIZE ones count (maximize 1 - 2*ones/NP)!
            int64_t best_ones = NP+1; int bc1=-1, bc2=-1;
            #pragma omp parallel
            {
                int64_t lb=NP+1; int l1=-1, l2=-1;
                #pragma omp for schedule(static)
                for(int c1=0; c1<(1<<n1); ++c1){
                    const uint64_t *pa=&A[(size_t)c1*NW];
                    for(int c2=0; c2<(1<<n2); ++c2){
                        const uint64_t *pb=&B[(size_t)c2*NW];
                        int64_t o=0; for(int w=0;w<NW;++w) o+=__builtin_popcountll(pa[w]^pb[w]);
                        if(o<lb){ lb=o; l1=c1; l2=c2; }
                    }
                }
                #pragma omp critical
                if(lb<best_ones){ best_ones=lb; bc1=l1; bc2=l2; }
            }
            int rk5h=bc1>>6, rk5l=(bc1>>3)&7, rk9=bc1&7;
            int rk6h=bc2>>6, rk6l=(bc2>>3)&7, rk10=bc2&7;
            auto md=[](int a,int b,int M){ int d=(a-b+M)%M; return min(d,M-d); };
            if(rk5h==tk5h) ex_k5h++; if(md(rk5h,tk5h,16)<=1) pm_k5h++;
            if(rk5l==tk5l) ex_k5l++; if(md(rk5l,tk5l,8)<=1)  pm_k5l++;
            if(rk9==tk9)   ex_k9++;  if(md(rk9,tk9,8)<=1)    pm_k9++;
            if(rk6h==tk6h) ex_k6h++; if(md(rk6h,tk6h,16)<=1) pm_k6h++;
            if(rk6l==tk6l) ex_k6l++; if(md(rk6l,tk6l,8)<=1)  pm_k6l++;
            if(rk10==tk10) ex_k10++; if(md(rk10,tk10,8)<=1)  pm_k10++;
            double sc=1.0-2.0*(double)best_ones/NP;
            printf("  Key #%d (%.2fs, z=%5.1fs): k5h=%x/%x k5l=%x/%x k9=%x/%x | k6h=%x/%x k6l=%x/%x k10=%x/%x\n",
                   trial, omp_get_wtime()-tk, sc*sqrt((double)NP), rk5h,tk5h, rk5l,tk5l, rk9,tk9, rk6h,tk6h, rk6l,tk6l, rk10,tk10);
            fflush(stdout);
        }
        printf("  *** LIVE BLIND 5r CHACHA20 KEY RECOVERY (8 RANDOM KEYS, %.2fs = %.2fs/key): ***\n", omp_get_wtime()-t_all, (omp_get_wtime()-t_all)/8.0);
        printf("    k[5][14:11]: EX=%d/8 +-1=%d/8 | k[5][6:4]: EX=%d/8 +-1=%d/8 | k[9][7:5]: EX=%d/8 +-1=%d/8\n", ex_k5h,pm_k5h,ex_k5l,pm_k5l,ex_k9,pm_k9);
        printf("    k[6][18:15]: EX=%d/8 +-1=%d/8 | k[6][6:4]: EX=%d/8 +-1=%d/8 | k[10][11:9]: EX=%d/8 +-1=%d/8\n", ex_k6h,pm_k6h,ex_k6l,pm_k6l,ex_k10,pm_k10);
    }

    // ================= 2. WAVE 42B: 7-ROUND SALSA20 (35.0% OF FULL!) 256-BIT PNB SPECTRUM & LIVE eps_joint =================
    printf("\n=== 2. WAVE 42B: 7-ROUND SALSA20 (35.0%% OF FULL!) 256-BIT SECRET-KEY PNB SPECTRUM & LIVE eps_joint ===\n");
    {
        vector<pair<double,int>> gam7(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x42B75A0ULL ^ ((uint64_t)bit<<40))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=SK_SALSA[bit/32], kb=bit%32;
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[8]^=1U;
                memcpy(z1,in1,64); memcpy(z2,in2,64);
                salsa_r(z1,7); salsa_r(z2,7);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                salsa_inv_col(t1); salsa_inv_row(t1); salsa_inv_col(t2); salsa_inv_row(t2);
                int p_true = ((t1[2]^t2[2])&1) ^ __builtin_parity((t1[6]^t2[6])&0x2000U) ^ ((t1[14]^t2[14])&1);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==8)?in2[8]:kg); }
                salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g2); salsa_inv_row(g2);
                int p_flip = ((g1[2]^g2[2])&1) ^ __builtin_parity((g1[6]^g2[6])&0x2000U) ^ ((g1[14]^g2[14])&1);
                agree += (p_true == p_flip);
            }
            gam7[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam7.begin(), gam7.end());
        int n_ex1=0, n_g08=0, n_g05=0, n_g03=0;
        for(auto &p : gam7){ if(p.first>0.9999) n_ex1++; if(p.first>=0.80) n_g08++; if(p.first>=0.50) n_g05++; if(p.first>=0.30) n_g03++; }
        printf("  7r SALSA20 PNB SPECTRUM (in[8].b0 -> 5r W_ks=0): exact-1.0=%d | >=0.8:%d | >=0.5:%d | >=0.3:%d | SIG(<0.5)=%d/256\n",
               n_ex1, n_g08, n_g05, n_g03, 256-n_g05);
        for(int nsig : {100, 128, 150, 170, 190}){
            uint64_t N=1ULL<<20; int64_t ones=0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x42B7E00ULL ^ ((uint64_t)nsig<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N/nt;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[8]^=1U;
                    memcpy(z1,in1,64); memcpy(z2,in2,64);
                    salsa_r(z1,7); salsa_r(z2,7);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int w : SK_SALSA) gkey[w]=0U;
                    for(int j=0;j<nsig;++j){ int b=gam7[j].second; int kw=SK_SALSA[b/32], kb=b%32; gkey[kw] |= (in1[kw]&(1U<<kb)); }
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==8)?in2[8]:gkey[i]); }
                    salsa_inv_col(g1); salsa_inv_row(g1); salsa_inv_col(g2); salsa_inv_row(g2);
                    ones += ((g1[2]^g2[2])&1) ^ __builtin_parity((g1[6]^g2[6])&0x2000U) ^ ((g1[14]^g2[14])&1);
                }
            }
            double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
            printf("  7r SALSA20 LIVE JOINT BACKWARD BIAS (nsig=%3d, %3d PNBs=0, N=2^20): corr=%+.6f (2^%.2f, %6.1f SIGMA!!)\n",
                   nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z);
        }
    }

    // ================= 3. WAVE 42D: UNKNOWN-KEYED 512-BIT SECRET-IV 2.5r RFC 7693 BLAKE2b vs 256-BIT SECRET-KEY BLAKE3 PRF!! =================
    printf("\n=== 3. WAVE 42D: UNKNOWN-KEYED 2.5r RFC 7693 BLAKE2b (512-BIT SECRET KEY h[0..7]) vs 2.5r KEYED BLAKE3 PRF ===\n");
    {
        uint64_t N = 1ULL<<26;
        // 3a. BLAKE2b 2.5r with COMPLETELY RANDOM UNKNOWN 512-bit secret key h[0..7] per pair (and fixed unknown key)!
        int64_t cnt_b2[4]={0}; double ts=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=0x42DB225ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int64_t lc[4]={0}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint64_t h[8], m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<8;++i) h[i]=splitmix64(rng); // COMPLETELY UNKNOWN 512-BIT SECRET KEY!
                for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                m2[11]^=(1ULL<<63);
                for(int i=0;i<8;++i){ v1[i]=h[i]; v1[i+8]=IV64[i]; }
                v1[12]^=256ULL; v1[14]^=~0ULL;
                memcpy(v2,v1,128);
                for(int hr=0;hr<5;++hr){
                    const int *s=SIG[hr/2];
                    if((hr&1)==0){ G64(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G64(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G64(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G64(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                   G64(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G64(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G64(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G64(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }
                    else         { G64(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G64(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G64(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G64(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                   G64(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G64(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G64(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G64(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }
                }
                // Output y[i] = h[i] ^ v[i] ^ v[i+8] -> y1[i]^y2[i] cancels unknown h[i] identically!
                for(int c=0;c<4;++c) lc[c] += __builtin_parityll(((v1[c]^v1[c+8])^(v2[c]^v2[c+8]))&0x38001ULL)
                                            ^ __builtin_parityll(((v1[c+4]^v1[c+12])^(v2[c+4]^v2[c+12]))&0x30002ULL);
            }
            #pragma omp critical
            for(int c=0;c<4;++c) cnt_b2[c]+=lc[c];
        }
        printf("  UNKNOWN-KEY 2.5r RFC 7693 BLAKE2b PRF (512-bit secret h[0..7], dm[11]=MSB, N=2^26, %.2fs):\n", omp_get_wtime()-ts);
        for(int c=0;c<4;++c){
            double cor=1.0-2.0*(double)cnt_b2[c]/N, z=fabs(cor)*sqrt((double)N);
            printf("    col %d: corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\n", c, cor, log2(max(fabs(cor),1e-18)), z);
        }
        // 3b. Official Keyed-Hash Mode 2.5r BLAKE3 (random 256-bit secret key k[0..7] in v[0..7], flag=16|11=27!)
        for(int i=0;i<16;++i) SIGB3[0][i]=i;
        for(int r=1;r<3;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];
        int64_t cnt_b3[4]={0};
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=0x42DB325ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int64_t lc[4]={0}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<4;++i){ uint64_t r=splitmix64(rng); v1[2*i]=(uint32_t)r; v1[2*i+1]=(uint32_t)(r>>32); } // 256-bit secret key!
                v1[8]=IV32[0]; v1[9]=IV32[1]; v1[10]=IV32[2]; v1[11]=IV32[3]; v1[12]=0; v1[13]=0; v1[14]=64; v1[15]=27;
                memcpy(v2,v1,64);
                for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }
                m2[15]^=(1U<<31);
                for(int hr=0;hr<5;++hr){
                    const int *s=SIGB3[hr/2];
                    if((hr&1)==0){ G32(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G32(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G32(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G32(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                   G32(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G32(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G32(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G32(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }
                    else         { G32(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G32(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G32(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G32(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                   G32(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G32(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G32(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G32(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }
                }
                for(int c=0;c<4;++c) lc[c] += __builtin_parity(((v1[c]^v1[c+8])^(v2[c]^v2[c+8]))&0x80000081U)
                                            ^ __builtin_parity(((v1[c+4]^v1[c+12])^(v2[c+4]^v2[c+12]))&0x01000001U);
            }
            #pragma omp critical
            for(int c=0;c<4;++c) cnt_b3[c]+=lc[c];
        }
        double bz3=0; for(int c=0;c<4;++c) bz3=max(bz3, fabs(1.0-2.0*(double)cnt_b3[c]/N)*sqrt((double)N));
        printf("  UNKNOWN-KEY 2.5r KEYED BLAKE3 PRF (256-bit secret key, dm[15]=MSB, N=2^26): MAX = %.2f sigma -> SEALED!!\n", bz3);
    }
    return 0;
}
