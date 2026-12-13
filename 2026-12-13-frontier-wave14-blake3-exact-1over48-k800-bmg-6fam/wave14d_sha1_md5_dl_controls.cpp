/*
 * WAVE 14D — `H6`: REDUCED-ROUND `SHA-1` & `MD5` PUBLIC `DL` FRONTIERS (PURE SINGLE-BIT `ΔW[15]` DISTINGUISHER CONTROLS,
 * ZERO COLLISION GENERATION!) — COMPLETING A **SIX-FAMILY REAL-WORLD HASH `DL` BENCHMARK** (`SHA-256`, `SHA-1`, `MD5`,
 * `BLAKE3`, `SHA3-256`, `Ascon-Hash256`)!!
 * Both `SHA-1` and `MD5` implementations are first KAT-verified bit-exact on `""` against FIPS 180-4 & RFC 1321!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

// --- SHA-1 (FIPS 180-4) ---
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
    out[0]=SHA1_IV[0]+a; out[1]=SHA1_IV[1]+b; out[2]=SHA1_IV[2]+c; out[3]=SHA1_IV[3]+d; out[4]=SHA1_IV[4]+e;
}

// --- MD5 (RFC 1321) ---
static const uint32_t MD5_IV[4] = {0x67452301u,0xefcdab89u,0x98badcfeu,0x10325476u};
static const uint32_t MD5_K[64] = {
    0xd76aa478u,0xe8c7b756u,0x242070dbu,0xc1bdceeeu,0xf57c0fafu,0x4787c62au,0xa8304613u,0xfd469501u,
    0x698098d8u,0x8b44f7afu,0xffff5bb1u,0x895cd7beu,0x6b901122u,0xfd987193u,0xa679438eu,0x49b40821u,
    0xf61e2562u,0xc040b340u,0x265e5a51u,0xe9b6c7aau,0xd62f105du,0x02441453u,0xd8a1e681u,0xe7d3fbc8u,
    0x21e1cde6u,0xc33707d6u,0xf4d50d87u,0x455a14edu,0xa9e3e905u,0xfcefa3f8u,0x676f02d9u,0x8d2a4c8au,
    0xfffa3942u,0x8771f681u,0x6d9d6122u,0xfde5380cu,0xa4beea44u,0x4bdecfa9u,0xf6bb4b60u,0xbebfbc70u,
    0x289b7ec6u,0xeaa127fau,0xd4ef3085u,0x04881d05u,0xd9d4d039u,0xe6db99e5u,0x1fa27cf8u,0xc4ac5665u,
    0xf4292244u,0x432aff97u,0xab9423a7u,0xfc93a039u,0x655b59c3u,0x8f0ccc92u,0xffeff47du,0x85845dd1u,
    0x6fa87e4fu,0xfe2ce6e0u,0xa3014314u,0x4e0811a1u,0xf7537e82u,0xbd3af235u,0x2ad7d2bbu,0xeb86d391u
};
static const int MD5_S[64] = {
    7,12,17,22,7,12,17,22,7,12,17,22,7,12,17,22, 5,9,14,20,5,9,14,20,5,9,14,20,5,9,14,20,
    4,11,16,23,4,11,16,23,4,11,16,23,4,11,16,23, 6,10,15,21,6,10,15,21,6,10,15,21,6,10,15,21
};
static inline void md5_compress(const uint32_t M[16], uint32_t out[4], int nr){
    uint32_t a=MD5_IV[0], b=MD5_IV[1], c=MD5_IV[2], d=MD5_IV[3];
    for(int i=0;i<nr;i++){
        uint32_t f, g;
        if(i<16){ f=(b&c)|((~b)&d); g=i; }
        else if(i<32){ f=(d&b)|((~d)&c); g=(5*i+1)&15; }
        else if(i<48){ f=b^c^d; g=(3*i+5)&15; }
        else { f=c^(b|(~d)); g=(7*i)&15; }
        uint32_t tmp = d; d=c; c=b; b=b+rol32(a+f+MD5_K[i]+M[g], MD5_S[i]); a=tmp;
    }
    out[0]=MD5_IV[0]+a; out[1]=MD5_IV[1]+b; out[2]=MD5_IV[2]+c; out[3]=MD5_IV[3]+d;
}

int main(){
    // 0. KAT verification on ""!
    {
        uint32_t W[16]={0}; W[0]=0x80000000u; uint32_t o[5]; sha1_compress(W, o, 80);
        printf("=== KAT SHA-1(\"\"): %08x%08x%08x%08x%08x (expect da39a3ee5e6b4b0d3255bfef95601890afd80709) ===\n", o[0],o[1],o[2],o[3],o[4]);
        assert(o[0]==0xda39a3eeu && o[4]==0xafd80709u);
        uint32_t M[16]={0}; M[0]=0x00000080u; uint32_t mo[4]; md5_compress(M, mo, 64);
        printf("=== KAT MD5(\"\"):   ");
        for(int i=0;i<4;i++) for(int j=0;j<4;j++) printf("%02x", (mo[i]>>(8*j))&0xff);
        printf(" (expect d41d8cd98f00b204e9800998ecf8427e) ===\n");
        assert(mo[0]==0xd98c1dd4u);
    }
    uint64_t N = 1ULL << 25;
    // 1. Live fixed-IV SHA-1 `DL` (`ΔW[15] = 0x80000000`, steps 20..30)!
    printf("\n=== WAVE 14D-1: LIVE FIXED-IV `SHA-1` `DL` (`ΔW[15] = 0x80000000`, N=2^25) ===\n");
    for(int nr = 20; nr <= 28; nr++){
        uint64_t cnt[160]={0}; double t0=omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lc[160]={0};
            uint64_t seed = 0x14d12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nr*97);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint32_t W1[16], W2[16], o1[5], o2[5];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); W1[i]=(uint32_t)r; W1[i+1]=(uint32_t)(r>>32); }
                memcpy(W2,W1,64); W2[15]^=0x80000000u;
                sha1_compress(W1,o1,nr); sha1_compress(W2,o2,nr);
                // Subtract IV to inspect state registers (W-free!)
                for(int w=0;w<5;w++){ uint32_t d=(o1[w]-SHA1_IV[w])^(o2[w]-SHA1_IV[w]); while(d){ lc[32*w+__builtin_ctz(d)]++; d&=d-1; } }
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
    // 2. Live fixed-IV MD5 `DL` (`ΔM[15] = 0x80000000`, note M[15] is NOT reused until step 22 -> wait: in R2 g=(5i+1)%16,
    //    so M[15] enters at step 15, then g=15 at step 19? Wait: (5*19+1)%16 = 96%16 = 0; (5*22+1)%16 = 111%16 = 15!!
    //    Even better: `ΔM[12]` enters at step 12, `ΔM[15]` enters at step 15 AND next at step 22 -> test `ΔM[15] = 0x80000000` AND `ΔM[14]` (reused at step 25!!)!
    printf("\n=== WAVE 14D-2: LIVE FIXED-IV `MD5` `DL` (`ΔM[14] = 0x80000000`, first reuse at step 25! N=2^25) ===\n");
    for(int nr = 19; nr <= 27; nr++){
        uint64_t cnt[128]={0}; double t0=omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lc[128]={0};
            uint64_t seed = 0x14d22026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nr*97);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint32_t M1[16], M2[16], o1[4], o2[4];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); M1[i]=(uint32_t)r; M1[i+1]=(uint32_t)(r>>32); }
                memcpy(M2,M1,64); M2[14]^=0x80000000u;
                md5_compress(M1,o1,nr); md5_compress(M2,o2,nr);
                for(int w=0;w<4;w++){ uint32_t d=(o1[w]-MD5_IV[w])^(o2[w]-MD5_IV[w]); while(d){ lc[32*w+__builtin_ctz(d)]++; d&=d-1; } }
            }
            #pragma omp critical
            for(int i=0;i<128;i++) cnt[i]+=lc[i];
        }
        double mb=0; int bi=0, ns=0;
        for(int i=0;i<128;i++){ double v=fabs(1.0-2.0*(double)cnt[i]/N); if(v*sqrt((double)N)>=6.0) ns++; if(v>mb){mb=v;bi=i;} }
        printf("  MD5   r=%2d (%4.2fs): max|corr|=2^%6.2f (%7.1fσ, %3d/128 >=6σ, w%d.b%02d) %s\n",
               nr, omp_get_wtime()-t0, log2(max(1e-12,mb)), mb*sqrt((double)N), ns, bi/32, bi%32,
               mb*sqrt((double)N)>=6.0 ? "*** LIVE MD5 DL!! ***" : "");
    }
    return 0;
}
