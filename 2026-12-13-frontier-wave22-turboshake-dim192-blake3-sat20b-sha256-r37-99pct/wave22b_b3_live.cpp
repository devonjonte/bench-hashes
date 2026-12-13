
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void G(uint32_t s[16], int a, int b, int c, int d){
    s[a]+=s[b]; s[d]=ror32(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror32(s[b]^s[c],12);
    s[a]+=s[b]; s[d]=ror32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=ror32(s[b]^s[c], 7);
}
static inline void b3_hr(uint32_t s[16], int nhr){
    for(int r=0; r<nhr; r++){
        if((r&1)==0){ G(s,0,4,8,12); G(s,1,5,9,13); G(s,2,6,10,14); G(s,3,7,11,15); }
        else        { G(s,0,5,10,15); G(s,1,6,11,12); G(s,2,7,8,13); G(s,3,4,9,14); }
    }
}
struct Case { const char *lbl; int nhr, iw, ib, tw; uint32_t m[16]; };
int main(){
    Case cs[2] = { {"B3_2.5r_1rLAT", 5, 8, 28, 1, {0x00000001u,0x00000000u,0x00000001u,0x01810101u,0x02002000u,0x00000000u,0x00000000u,0x02020000u,0x00100000u,0x00000000u,0x00000001u,0x01000001u,0x00000001u,0x00000000u,0x01000001u,0x00000101u}},{"B3_3.0r_via2.0", 6, 0, 29, 1, {0x00000001u,0x00000000u,0x00000001u,0x01810101u,0x02020000u,0x00000000u,0x00000000u,0x02002000u,0x00100000u,0x01000001u,0x00000001u,0x00000000u,0x00000000u,0x00000001u,0x00000101u,0x01000001u}} };
    printf("\n=== WAVE 22B-3: LIVE REAL `BLAKE3` `2.5r` & **`3.0r`** `SAT`-MASKED `c`-REGISTER `DL` ===\n");
    for(int ci=0; ci<2; ci++){
        auto &tc = cs[ci];
        uint64_t N = (tc.nhr == 5) ? (1ULL << 26) : (1ULL << 29);
        int64_t bias = 0; double t0 = omp_get_wtime();
        #pragma omp parallel reduction(+:bias)
        {
            uint64_t seed=0x22b32026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + ci*997);
            uint64_t per_t = N / omp_get_num_threads(); int64_t lb = 0;
            for(uint64_t k=0;k<per_t;k++){
                uint32_t s1[16], s2[16];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }
                memcpy(s2,s1,64); s2[tc.iw]^=(1u<<tc.ib);
                b3_hr(s1, tc.nhr); b3_hr(s2, tc.nhr);
                int p = 0;
                for(int i=0;i<16;i++) if(tc.m[i]) p ^= __builtin_popcount((s1[i]^s2[i]) & tc.m[i]);
                lb += (p & 1) ? -1 : 1;
            }
            bias += lb;
        }
        double emp = (double)bias / N, z = fabs(emp) * sqrt((double)N);
        printf("  %-16s (%.1fr, Δs[%2d].b%02d, LAT_w=%2d, N=2^%2d, %4.2fs): emp=%+.7f (2^%6.2f, %7.1fσ!!) %s\n",
               tc.lbl, tc.nhr*0.5, tc.iw, tc.ib, tc.tw, (int)round(log2((double)N)), omp_get_wtime()-t0,
               emp, log2(max(1e-12,fabs(emp))), z,
               z >= 6.0 ? "*** LIVE BLAKE3 SAT-MASKED DL BREAKTHROUGH!! ***" : "");
    }
    return 0;
}
