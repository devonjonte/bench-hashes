
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint64_t RC[12] = {0xf0,0xe1,0xd2,0xc3,0xb4,0xa5,0x96,0x87,0x78,0x69,0x5a,0x4b};
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline void ascon_p_nr(uint64_t s[5], int nr){
    for(int r = 12 - nr; r < 12; r++){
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
    const int C0 = 0, U0 = 5;
    // Build base state `BASE[0..4]` with slice value `C0` pre-adjusted by `RC[5]` on row 2 so input to S-box 0 is EXACTLY `C0` on ALL 64 slices!
    uint64_t BASE[5] = {0};
    for(int w=0; w<5; w++) BASE[w] = ((C0 >> w) & 1) ? ~0ULL : 0ULL;
    BASE[2] ^= RC[12 - 7]; // pre-cancel RC[5] = 0xa5!
    // Sanity check 2nd-order finite difference after 2 rounds (r=5,6) on random 64-bit `(v1, v2)`!
    {
        uint64_t v1 = 0x123456789abcdef0ULL, v2 = 0xfedcba9876543211ULL;
        auto eval2 = [&](uint64_t v, uint64_t out[5]){
            for(int w=0;w<5;w++) out[w] = BASE[w] ^ (((U0>>w)&1) ? v : 0ULL);
            for(int r=5;r<7;r++){
                out[2]^=RC[r]; out[0]^=out[4]; out[4]^=out[3]; out[2]^=out[1];
                uint64_t t0=(~out[0])&out[1], t1=(~out[1])&out[2], t2=(~out[2])&out[3], t3=(~out[3])&out[4], t4=(~out[4])&out[0];
                out[0]^=t1; out[1]^=t2; out[2]^=t3; out[3]^=t4; out[4]^=t0;
                out[1]^=out[0]; out[0]^=out[4]; out[3]^=out[2]; out[2]=~out[2];
                out[0]^=ror64(out[0],19)^ror64(out[0],28); out[1]^=ror64(out[1],61)^ror64(out[1],39);
                out[2]^=ror64(out[2], 1)^ror64(out[2], 6); out[3]^=ror64(out[3],10)^ror64(out[3],17);
                out[4]^=ror64(out[4], 7)^ror64(out[4],41);
            }
        };
        uint64_t a[5], b[5], c[5], d[5]; eval2(0,a); eval2(v1,b); eval2(v2,c); eval2(v1^v2,d);
        int nz=0; for(int w=0;w<5;w++) nz+=__builtin_popcountll(a[w]^b[w]^c[w]^d[w]);
        printf("=== SANITY: 64-bit 2R-linear structure on Ascon-p has 2nd-order diff nz = %d/320 (EXACT deg(2r)==1!!) ===\n", nz);
        assert(nz == 0);
    }
    printf("=== WAVE 19A-2: LIVE `7`-ROUND (`58.3%%` OF FULL `12`-ROUND!!) ALL-`320`-BIT `Ascon-p` ZERO-SUM ===\n");
    for(int dim : {31, 32, 33}){
        uint64_t S = 1ULL << dim, xsum[5] = {0};
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lx[5] = {0};
            #pragma omp for schedule(static)
            for(uint64_t v = 0; v < S; v++){
                uint64_t s[5];
                for(int w=0;w<5;w++) s[w] = BASE[w] ^ (((U0>>w)&1) ? v : 0ULL);
                ascon_p_nr(s, 7);
                for(int w=0;w<5;w++) lx[w] ^= s[w];
            }
            #pragma omp critical
            for(int w=0;w<5;w++) xsum[w] ^= lx[w];
        }
        int nz = 0; for(int w=0;w<5;w++) nz += __builtin_popcountll(xsum[w]);
        printf("  Ascon-p r=7 dim=%2d (2^%2d calls, %5.2fs): full320_nz=%3d/320 %s\n",
               dim, dim, omp_get_wtime()-t0, nz,
               nz == 0 ? "*** LIVE ALL-320-BIT 7-ROUND (58.3%!) EXACT ZERO-SUM!! ***" : "(CAUSAL NONZERO CONTROL)");
    }
    return 0;
}
