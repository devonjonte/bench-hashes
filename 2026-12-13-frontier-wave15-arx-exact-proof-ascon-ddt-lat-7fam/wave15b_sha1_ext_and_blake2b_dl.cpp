/*
 * WAVE 15B — COMPLETING THE SEVEN-FAMILY REAL-WORLD HASH `DL` BENCHMARK:
 *   1) Extending `SHA-1` (`ΔW[15] = MSB`) across Steps `28..38` to find its exact `DL` cliff!
 *   2) NEW CANDIDATE `H7`: RFC 7693 `BLAKE2b` (`64`-bit ARX, rotations `32, 24, 16, 63`, KAT-verified on `""`!)
 *      measuring live fixed-IV `DL` (`r = 1.5, 2.0, 2.5, 3.0`, single-bit `Δm[15]` & `Δm[14]`!)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

// --- SHA-1 ---
static const uint32_t SHA1_IV[5] = {0x67452301u,0xefcdab89u,0x98badcfeu,0x10325476u,0xc3d2e1f0u};
static inline void sha1_compress(const uint32_t W_in[16], uint32_t out[5], int nr){
    uint32_t W[80]; memcpy(W, W_in, 64);
    for(int i=16;i<nr;i++) W[i]=rol32(W[i-3]^W[i-8]^W[i-14]^W[i-16], 1);
    uint32_t a=SHA1_IV[0], b=SHA1_IV[1], c=SHA1_IV[2], d=SHA1_IV[3], e=SHA1_IV[4];
    for(int i=0;i<nr;i++){
        uint32_t f, k;
        if(i<20){ f=(b&c)|((~b)&d); k=0x5a827999u; }
        else if(i<40){ f=b^c^d; k=0x6ed9eba1u; }
        else if(i<60){ f=(b&c)|(b&d)|(c&d); k=0x8f1bbcdcu; }
        else { f=b^c^d; k=0xca62c1d6u; }
        uint32_t t = rol32(a,5) + f + e + k + W[i];
        e=d; d=c; c=rol32(b,30); b=a; a=t;
    }
    out[0]=a; out[1]=b; out[2]=c; out[3]=d; out[4]=e;
}

// --- BLAKE2b (RFC 7693, 64-bit ARX, rotations 32, 24, 16, 63) ---
static const uint64_t B2B_IV[8] = {
    0x6a09e667f3bcc908ULL, 0xbb67ae8584caa73bULL, 0x3c6ef372fe94f82bULL, 0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL, 0x9b05688c2b3e6c1fULL, 0x1f83d9abfb41bd6bULL, 0x5be0cd19137e2179ULL
};
static const uint8_t B2B_SIGMA[12][16] = {
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}, {14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}, {7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8},
    {9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13}, {2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9},
    {12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11}, {13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10},
    {6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5}, {10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0},
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}, {14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3}
};
static inline void B2B_G(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]=v[a]+v[b]+x; v[d]=ror64(v[d]^v[a], 32);
    v[c]=v[c]+v[d];   v[b]=ror64(v[b]^v[c], 24);
    v[a]=v[a]+v[b]+y; v[d]=ror64(v[d]^v[a], 16);
    v[c]=v[c]+v[d];   v[b]=ror64(v[b]^v[c], 63);
}
static inline void blake2b_compress_hr(const uint64_t m[16], uint64_t h_out[8], int n_hr, uint64_t t_bytes){
    uint64_t h[8]; memcpy(h, B2B_IV, 64); h[0] ^= 0x01010040ULL; // 64-byte digest, fanout=1, depth=1
    uint64_t v[16];
    for(int i=0;i<8;i++){ v[i]=h[i]; v[i+8]=B2B_IV[i]; }
    v[12] ^= t_bytes; v[14] = ~v[14]; // final block
    for(int hr=0; hr<n_hr; hr++){
        const uint8_t *s = B2B_SIGMA[hr/2];
        if((hr & 1) == 0){
            B2B_G(v,0,4,8,12,m[s[0]],m[s[1]]); B2B_G(v,1,5,9,13,m[s[2]],m[s[3]]);
            B2B_G(v,2,6,10,14,m[s[4]],m[s[5]]); B2B_G(v,3,7,11,15,m[s[6]],m[s[7]]);
        } else {
            B2B_G(v,0,5,10,15,m[s[8]],m[s[9]]); B2B_G(v,1,6,11,12,m[s[10]],m[s[11]]);
            B2B_G(v,2,7,8,13,m[s[12]],m[s[13]]); B2B_G(v,3,4,9,14,m[s[14]],m[s[15]]);
        }
    }
    for(int i=0;i<8;i++) h_out[i] = h[i] ^ v[i] ^ v[i+8];
}

int main(){
    // 0. KAT verification of RFC 7693 BLAKE2b-512("") = 786a02f742015903c6c6fd852552d272...
    {
        uint64_t m[16]={0}, ho[8]; blake2b_compress_hr(m, ho, 24, 0);
        printf("=== KAT BLAKE2b-512(\"\"): ");
        for(int i=0;i<2;i++) for(int j=0;j<8;j++) printf("%02x", (unsigned)((ho[i]>>(8*j))&0xff));
        printf(" (expect 786a02f742015903c6c6fd852552d272) ===\n");
        assert((ho[0] & 0xffffffffULL) == 0xf7026a78ULL);
    }
    uint64_t N = 1ULL << 25;
    // 1. SHA-1 Steps 28..36!
    printf("\n=== WAVE 15B-1: `SHA-1` (`ΔW[15] = MSB`) STEPS 28..36 (`N = 2^25`) ===\n");
    for(int nr = 28; nr <= 36; nr++){
        uint64_t cnt[160]={0}; double t0=omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lc[160]={0};
            uint64_t seed = 0x15b12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nr*97);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint32_t W1[16], W2[16], o1[5], o2[5];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); W1[i]=(uint32_t)r; W1[i+1]=(uint32_t)(r>>32); }
                memcpy(W2,W1,64); W2[15]^=0x80000000u;
                sha1_compress(W1,o1,nr); sha1_compress(W2,o2,nr);
                for(int w=0;w<5;w++){ uint32_t d=o1[w]^o2[w]; while(d){ lc[32*w+__builtin_ctz(d)]++; d&=d-1; } }
            }
            #pragma omp critical
            for(int i=0;i<160;i++) cnt[i]+=lc[i];
        }
        double mb=0; int bi=0, ns=0;
        for(int i=0;i<160;i++){ double v=fabs(1.0-2.0*(double)cnt[i]/N); if(v*sqrt((double)N)>=6.0) ns++; if(v>mb){mb=v;bi=i;} }
        printf("  SHA-1 r=%2d (%4.2fs): max|corr|=2^%6.2f (%7.1fσ, %3d/160 >=6σ, w%d.b%02d) %s\n",
               nr, omp_get_wtime()-t0, log2(max(1e-12,mb)), mb*sqrt((double)N), ns, bi/32, bi%32,
               mb*sqrt((double)N)>=6.0 ? "*** LIVE SHA-1 DL!! ***" : "");
    }
    // 2. BLAKE2b (64-bit ARX!) FIXED-IV `DL` (`r = 1.5, 2.0, 2.5, 3.0`, `Δm[15] = MSB` = enters LATE in R0 diag G3 + R1 col G2!)
    //    Wait: in BLAKE2b, which message word enters LATEST in R0? `m[15]` enters R0 Diag G3 (second message word `y`!),
    //    AND `m[3]` enters R0 Col G1 (`y`) AND R1 Diag G3 (`y` = LAST word of R1!!)!
    //    Test BOTH `Δm[15] = 1ULL<<63` (enters late R0) AND `Δm[13] = 1ULL<<63` (enters R0 Diag G2 `y`, R1 Col G3 `x`) AND `Δm[14] = 1ULL<<63`!
    printf("\n=== WAVE 15B-2: LIVE FIXED-IV `BLAKE2b` (64-BIT ARX, 12r FULL) `DL` (`N = 2^25`) ===\n");
    for(int mw : {15, 13, 3}){
        for(int nhr : {3, 4, 5, 6}){ // 1.5r, 2.0r, 2.5r, 3.0r
            uint64_t cnt[512]={0}; double t0=omp_get_wtime();
            #pragma omp parallel
            {
                uint64_t lc[512]={0};
                uint64_t seed = 0x15b22026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + mw*1009 + nhr*97);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint64_t m1[16], m2[16], o1[8], o2[8];
                    for(int i=0;i<16;i++) m1[i]=splitmix64(seed);
                    memcpy(m2,m1,128); m2[mw]^=(1ULL<<63);
                    blake2b_compress_hr(m1,o1,nhr,128); blake2b_compress_hr(m2,o2,nhr,128);
                    for(int w=0;w<8;w++){ uint64_t d=o1[w]^o2[w]; while(d){ lc[64*w+__builtin_ctzll(d)]++; d&=d-1; } }
                }
                #pragma omp critical
                for(int i=0;i<512;i++) cnt[i]+=lc[i];
            }
            double mb=0; int bi=0, ns=0;
            for(int i=0;i<512;i++){ double v=fabs(1.0-2.0*(double)cnt[i]/N); if(v*sqrt((double)N)>=6.0) ns++; if(v>mb){mb=v;bi=i;} }
            printf("  BLAKE2b Δm[%2d]=MSB r=%.1f (%4.2fs): max|corr|=2^%6.2f (%7.1fσ, %3d/512 >=6σ, h%d.b%02d) %s\n",
                   mw, nhr*0.5, omp_get_wtime()-t0, log2(max(1e-12,mb)), mb*sqrt((double)N), ns, bi/64, bi%64,
                   mb*sqrt((double)N)>=6.0 ? "*** LIVE BLAKE2b DL!! ***" : "");
        }
    }
    return 0;
}
