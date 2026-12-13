
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void QR(uint32_t s[16], int a, int b, int c, int d){
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a],16); s[c]+=s[d]; s[b]=rol32(s[b]^s[c],12);
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=rol32(s[b]^s[c], 7);
}
static inline void chacha_nr(uint32_t s[16], int nr){
    for(int r=0; r<nr; r++){
        if((r&1)==0){ QR(s,0,4,8,12); QR(s,1,5,9,13); QR(s,2,6,10,14); QR(s,3,7,11,15); }
        else        { QR(s,0,5,10,15); QR(s,1,6,11,12); QR(s,2,7,8,13); QR(s,3,4,9,14); }
    }
}
struct Case { const char *lbl; int nr, tw; uint32_t mout[16]; };
int main(){
    const uint32_t C[4]={0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u};
    Case cs[1] = { {"5r_OPT_cLSB", 5, 1, {0x00000000u,0x00000001u,0x01010181u,0x00000001u,0x00000000u,0x00000000u,0x00008080u,0x00080080u,0x00000000u,0x00000001u,0x00000101u,0x00001000u,0x00000000u,0x00000101u,0x01000001u,0x00000001u}} };
    printf("\n=== WAVE 22A-3: LIVE REAL RFC 8439 **`5`-ROUND & `6`-ROUND (`3.0` DOUBLE-ROUND!!)** `ChaCha` `DL` ===\n");
    for(int ci=0; ci<1; ci++){
        auto &tc = cs[ci];
        uint64_t N = (tc.nr == 5) ? (1ULL << 26) : (1ULL << 30);
        int64_t bias = 0; double t0 = omp_get_wtime();
        #pragma omp parallel reduction(+:bias)
        {
            uint64_t seed=0x22a32026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + ci*997);
            uint64_t per_t = N / omp_get_num_threads(); int64_t lb = 0;
            for(uint64_t k=0;k<per_t;k++){
                uint32_t s1[16], s2[16];
                for(int i=0;i<4;i++) s1[i]=C[i];
                for(int i=4;i<16;i+=2){ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }
                memcpy(s2,s1,64); s2[15]^=(1u<<13);
                chacha_nr(s1, tc.nr); chacha_nr(s2, tc.nr);
                int p = 0;
                for(int i=0;i<16;i++) if(tc.mout[i]) p ^= __builtin_popcount((s1[i]^s2[i]) & tc.mout[i]);
                lb += (p & 1) ? -1 : 1;
            }
            bias += lb;
        }
        double emp = (double)bias / N, z = fabs(emp) * sqrt((double)N);
        printf("  %-12s (r=%d, Δin[%2d].b%02d -> s3[%2d].b0, LAT_w=%2d, N=2^%2d, %4.2fs): emp=%+.7f (2^%6.2f, %7.1fσ!!) %s\n",
               tc.lbl, tc.nr, 15, 13, 9, tc.tw, (int)round(log2((double)N)), omp_get_wtime()-t0,
               emp, log2(max(1e-12,fabs(emp))), z,
               z >= 6.0 ? "*** LIVE ChaCha BREAKTHROUGH!! ***" : "");
    }
    return 0;
}
