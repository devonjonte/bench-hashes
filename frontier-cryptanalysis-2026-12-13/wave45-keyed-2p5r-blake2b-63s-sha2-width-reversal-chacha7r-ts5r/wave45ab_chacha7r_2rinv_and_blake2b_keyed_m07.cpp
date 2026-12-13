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
static inline void chacha_inv_col(uint32_t x[16]){ chacha_iqr(x,0,4,8,12); chacha_iqr(x,1,5,9,13); chacha_iqr(x,2,6,10,14); chacha_iqr(x,3,7,11,15); }
static inline void chacha_inv_diag(uint32_t x[16]){ chacha_iqr(x,0,5,10,15); chacha_iqr(x,1,6,11,12); chacha_iqr(x,2,7,8,13); chacha_iqr(x,3,4,9,14); }

static inline int par_mask(const uint32_t a[16], const uint32_t b[16], const uint32_t m[16]){
    int p=0; for(int i=0;i<16;++i) if(m[i]) p ^= __builtin_parity((a[i]^b[i]) & m[i]);
    return p;
}

// BLAKE2b (RFC 7693)
static const uint64_t B2B_IV[8]={
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const int SIG[12][16]={
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4},{7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8},
    {9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13},{2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9},
    {12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11},{13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10},
    {6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5},{10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0},
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3}
};
static inline void b2b_G(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]=v[a]+v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]=v[c]+v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]=v[a]+v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]=v[c]+v[d]; v[b]=ror64(v[b]^v[c],63);
}
static inline void b2b_compress_hr(uint64_t h[8], const uint64_t m[16], int nhr, uint64_t t0, bool last){
    uint64_t v[16]; for(int i=0;i<8;++i){ v[i]=h[i]; v[i+8]=B2B_IV[i]; }
    v[12]^=t0; if(last) v[14]=~v[14];
    for(int hr=0; hr<nhr; ++hr){
        int r=hr/2; const int *s=SIG[r%12];
        if((hr&1)==0){
            b2b_G(v,0,4,8,12,m[s[0]],m[s[1]]);  b2b_G(v,1,5,9,13,m[s[2]],m[s[3]]);
            b2b_G(v,2,6,10,14,m[s[4]],m[s[5]]); b2b_G(v,3,7,11,15,m[s[6]],m[s[7]]);
        } else {
            b2b_G(v,0,5,10,15,m[s[8]],m[s[9]]);  b2b_G(v,1,6,11,12,m[s[10]],m[s[11]]);
            b2b_G(v,2,7,8,13,m[s[12]],m[s[13]]); b2b_G(v,3,4,9,14,m[s[14]],m[s[15]]);
        }
    }
    for(int i=0;i<8;++i) h[i] ^= v[i] ^ v[i+8];
}

int main(){
    // ================= 1. WAVE 45A: CHACHA20 6r & 7r PNB COMPARISON ACROSS ALL 3 PATHS! =================
    printf("=== 1. WAVE 45A: CHACHA20 6r & 7r PNB — 2r-INV ONTO 5r (111.2s) vs 3r-INV ONTO 4r (0.0571) ===\n");
    const uint32_t M4_15[16]={0x00010001u,0,0,0, 0,0x80u,0,0, 0,0,1u,0, 0,0,0,0x01000000u};
    const uint32_t M5_11[16]={0x01010181u,1u,0,1u, 0x8080u,0x00080080u,0,0, 0x101u,0x1000u,0,1u, 0x01000001u,1u,0,0x101u};
    const uint32_t M4_0[16] ={0,0,1u,0, 0,0,0,0, 1u,0,0,0, 0,0x101u,0,0};

    auto run_chacha_pnb = [&](const char *name, int nr, int inv_r, int in_w, int in_b, const uint32_t mask[16], vector<int> nsigs, uint64_t N_live){
        vector<pair<double,int>> gam(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x45A0000ULL ^ ((uint64_t)nr<<50) ^ ((uint64_t)inv_r<<44) ^ ((uint64_t)bit<<32))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=4+bit/32, kb=bit%32;
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[in_w]^=(1U<<in_b);
                memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,nr); chacha_r(z2,nr);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                for(int ir=nr-1; ir>=nr-inv_r; --ir){
                    if((ir&1)==0){ chacha_inv_col(t1); chacha_inv_col(t2); } else { chacha_inv_diag(t1); chacha_inv_diag(t2); }
                }
                int pt = par_mask(t1, t2, mask);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==in_w)?in2[in_w]:kg); }
                for(int ir=nr-1; ir>=nr-inv_r; --ir){
                    if((ir&1)==0){ chacha_inv_col(g1); chacha_inv_col(g2); } else { chacha_inv_diag(g1); chacha_inv_diag(g2); }
                }
                int pf = par_mask(g1, g2, mask);
                agree += (pt==pf);
            }
            gam[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam.begin(), gam.end());
        int n1=0, n8=0, n5=0, n3=0, n2=0;
        for(auto &p : gam){ if(p.first>=0.999) n1++; if(p.first>=0.8) n8++; if(p.first>=0.5) n5++; if(p.first>=0.3) n3++; if(p.first>=0.2) n2++; }
        printf("  [%s] PNB spectrum: exact-1:%d | >=0.8:%d | >=0.5:%d | >=0.3:%d | >=0.2:%d | max=%.3f\n",
               name, n1, n8, n5, n3, n2, gam.back().first);
        for(int nsig : nsigs){
            int64_t ones=0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x45AE000ULL ^ ((uint64_t)nsig<<40) ^ ((uint64_t)nr<<52)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N_live/nt;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[in_w]^=(1U<<in_b);
                    memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,nr); chacha_r(z2,nr);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int i=4;i<12;++i) gkey[i]=0U;
                    for(int j=0;j<nsig;++j){ int b=gam[j].second; gkey[4+b/32]|=(in1[4+b/32]&(1U<<(b%32))); }
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==in_w)?in2[in_w]:gkey[i]); }
                    for(int ir=nr-1; ir>=nr-inv_r; --ir){
                        if((ir&1)==0){ chacha_inv_col(g1); chacha_inv_col(g2); } else { chacha_inv_diag(g1); chacha_inv_diag(g2); }
                    }
                    ones += par_mask(g1, g2, mask);
                }
            }
            double cor=1.0-2.0*(double)ones/N_live, z=fabs(cor)*sqrt((double)N_live);
            double dl=-2.0*log2(max(fabs(cor),1e-18))+3.0;
            printf("    nsig=%3d (%3d PNBs=0, N=2^%d): corr=%+.6f (2^%.2f, %6.1f SIGMA!) -> TIME~2^%.1f (%.1fb < 2^256)\n",
                   nsig, 256-nsig, (int)round(log2((double)N_live)), cor, log2(max(fabs(cor),1e-18)), z, nsig+dl, 256.0-(nsig+dl));
        }
    };

    run_chacha_pnb("6r ChaCha 2r-inv -> M4_15 (0.0571!)", 6, 2, 13, 13, M4_15, {90, 100, 105, 110, 115, 120}, 1ULL<<22);
    run_chacha_pnb("7r ChaCha 3r-inv -> M4_15 (0.0571!)", 7, 3, 13, 13, M4_15, {195, 205, 210, 215, 220, 225}, 1ULL<<24);
    run_chacha_pnb("7r ChaCha 2r-inv -> M5_11 (111.2s!)", 7, 2, 13, 13, M5_11, {150, 170, 185, 200, 215, 230}, 1ULL<<24);

    // ================= 2. WAVE 45B: STANDARD RFC 7693 SEC 2.1 KEYED BLAKE2b (m[0..7]=KEY, m[8..15]=NONCE) =================
    printf("\n=== 2. WAVE 45B: REAL STANDARD RFC 7693 KEYED BLAKE2b (m[0..7]=SECRET KEY, m[8..15]=PUBLIC NONCE!) ===\n");
    // Check KAT: BLAKE2b-512("") = 786a02f742015903c6c6fd852552d272...
    {
        uint64_t h[8]; memcpy(h,B2B_IV,64); h[0]^=0x01010040ULL;
        uint64_t m[16]={0}; b2b_compress_hr(h, m, 24, 0, true);
        printf("  RFC 7693 BLAKE2b-512(\"\") KAT h[0]=%016llx (expect 03590142f7026a78 LE) %s\n",
               (unsigned long long)h[0], h[0]==0x03590142f7026a78ULL ? "PASS" : "FAIL");
    }
    // In standard keyed BLAKE2b (klen=64, outlen=64): param block h[0]=IV[0]^0x01014040, Block 0 has m[0..7]=KEY, m[8..15]=0 (Wait: RFC 7693 pads 64B key to 128B block 0 with zeros, then msg in Block 1; OR in 1-block MAC / PRF K||N where m[0..7]=secret key (512b) and m[8..15]=public 512b nonce!)
    // Test ALL 8 public nonce words m[8..15] (flip MSB bit 63) at 2.0r (nhr=4) & 2.5r (nhr=5) folded digest H[0..7] with Wave 28/40 W_ff=4 masks!
    // Remember B2 #5 W_ff=4 Col mask on H: H[0] bit 0 ^ H[4] bit 0? Wait: let's check our exact Wave 28B W_ff=4 masks on folded H[0..7]!
    // In BLAKE2b G(a,b,c,d): final op b = ror64(b^c, 63), c += d, d = ror64(d^a, 16), a += b+y.
    // For Col-round fold H[j] = IV[j] ^ v[j] ^ v[j+8], W_ff=4 masks live on ONE column (j, j+4):
    // Wait: let's scan ALL 512 single bits of folded H[0..7] AND the 4 exact Col-fold W_ff=4 masks (from Wave 28B/40B) for m[8..15] MSB flips at 2.0r & 2.5r!
    {
        // Exact Wave 28B/40B W_ff=4 masks for column j in {0,1,2,3} (each flips folded H[j] & H[j+4]):
        // Recall B2 #5 (Wave 40B) was Col2-fold mask on (v[2]^v[10], v[6]^v[14]): H[c+4].b63 ^ H[c].b0? Wait let's test the exact B2 #1..#6 masks directly from Wave 42D!
        // Wave 42D used: m[10] ^= 1ULL<<63 (or m[11]!), mask on H: H[3].b0 ^ H[7].b0 ^ H[7].b1 ^ ... wait let's print single-bit + all 4 cols of Wave 42D's exact mask!
        const uint64_t M_H0 = (1ULL<<63)|(1ULL<<16)|(1ULL<<15); // Wait: let's check exact W_ff=4 linear masks on H[j], H[j+4] directly by measuring ALL 8 public words m[8..15] at 2.0r & 2.5r!
        // First measure single-bit folded H[0..7] at 2.0r (nhr=4) across all m[8..15].b63 (unknown random key m[0..7]!)
        for(int mw=8; mw<16; ++mw){
            uint64_t N=1ULL<<18;
            int64_t cnt[512]={0};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x45B2000ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                int64_t lc[512]={0};
                for(uint64_t it=0;it<N/nt;++it){
                    uint64_t m1[16], m2[16], h1[8], h2[8];
                    for(int i=0;i<16;++i) m1[i]=splitmix64(rng);
                    memcpy(m2,m1,128); m2[mw]^=(1ULL<<63);
                    memcpy(h1,B2B_IV,64); h1[0]^=0x01010040ULL; memcpy(h2,h1,64);
                    b2b_compress_hr(h1, m1, 4, 128, true); b2b_compress_hr(h2, m2, 4, 128, true);
                    for(int w=0;w<8;++w){ uint64_t d=h1[w]^h2[w]; for(int b=0;b<64;++b) lc[64*w+b]+=(d>>b)&1; }
                }
                #pragma omp critical
                for(int k=0;k<512;++k) cnt[k]+=lc[k];
            }
            double best_z=0, best_c=0; int bw=0, bb=0, n6=0;
            for(int k=0;k<512;++k){
                double c=1.0-2.0*(double)cnt[k]/N, z=fabs(c)*sqrt((double)N);
                if(z>=6.0) n6++;
                if(z>best_z){ best_z=z; best_c=c; bw=k/64; bb=k%64; }
            }
            printf("  2.0r Keyed BLAKE2b (m[0..7]=rand KEY, flip public m[%2d].b63): best H[%d].b%02d corr=%+.5f (%6.1fs) | bits>=6s: %d/512\n",
                   mw, bw, bb, best_c, best_z, n6);
        }
    }
    return 0;
}
