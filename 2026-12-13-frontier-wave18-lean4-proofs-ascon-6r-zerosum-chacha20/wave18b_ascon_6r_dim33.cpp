#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint64_t RC[12] = {0xf0,0xe1,0xd2,0xc3,0xb4,0xa5,0x96,0x87,0x78,0x69,0x5a,0x4b};
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline void ascon_p6(uint64_t s[5]){
    for(int r = 6; r < 12; r++){
        s[2] ^= RC[r];
        s[0]^=s[4]; s[4]^=s[3]; s[2]^=s[1];
        uint64_t t0=(~s[0])&s[1], t1=(~s[1])&s[2], t2=(~s[2])&s[3], t3=(~s[3])&s[4], t4=(~s[4])&s[0];
        s[0]^=t1; s[1]^=t2; s[2]^=t3; s[3]^=t4; s[4]^=t0;
        s[1]^=s[0]; s[0]^=s[4]; s[3]^=s[2]; s[2]=~s[2];
        s[0]^=ror64(s[0],19)^ror64(s[0],28); s[1]^=ror64(s[1],61)^ror64(s[1],39);
        s[2]^=ror64(s[2], 1)^ror64(s[2], 6); s[3]^=ror64(s[3],10)^ror64(s[3],17);
        s[4]^=ror64(s[4], 7)^ror64(s[4],41);
    }
}
int main(){
    const uint64_t IV[5] = {0x9b1e5494e934d681ULL,0x4bc3a01e333751d2ULL,0xae65396c6b34b81aULL,0x3c7fd4a4d56a4db3ULL,0x1a5c464906c5976dULL};
    for(int dim : {32, 33}){
        uint64_t S = 1ULL << dim, xsum[5] = {0};
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lx[5] = {0};
            #pragma omp for schedule(static)
            for(uint64_t v = 0; v < S; v++){
                uint64_t a[5] = {IV[0] ^ v, IV[1], IV[2], IV[3], IV[4]};
                ascon_p6(a);
                lx[0]^=a[0]; lx[1]^=a[1]; lx[2]^=a[2]; lx[3]^=a[3]; lx[4]^=a[4];
            }
            #pragma omp critical
            for(int w=0;w<5;w++) xsum[w] ^= lx[w];
        }
        int nz_r = __builtin_popcountll(xsum[0]);
        int nz_a = 0; for(int w=0;w<5;w++) nz_a += __builtin_popcountll(xsum[w]);
        printf("  Ascon-Hash256 r=6 dim=%2d (2^%2d calls, %5.2fs): rate_nz=%2d/64, full320_nz=%3d/320 %s\n",
               dim, dim, omp_get_wtime()-t0, nz_r, nz_a,
               nz_a == 0 ? "*** LIVE ALL-320-BIT 6-ROUND (50.0%!) EXACT ZERO-SUM!! ***" : "(CAUSAL NONZERO CONTROL)");
    }
    return 0;
}
