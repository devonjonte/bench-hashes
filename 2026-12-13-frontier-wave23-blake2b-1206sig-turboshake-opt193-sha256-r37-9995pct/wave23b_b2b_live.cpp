
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void G(uint64_t s[16], int a, int b, int c, int d){
    s[a]+=s[b]; s[d]=ror64(s[d]^s[a],32); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],24);
    s[a]+=s[b]; s[d]=ror64(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],63);
}
static inline void b2b_hr(uint64_t s[16], int nhr){
    for(int r=0; r<nhr; r++){
        if((r&1)==0){ G(s,0,4,8,12); G(s,1,5,9,13); G(s,2,6,10,14); G(s,3,7,11,15); }
        else        { G(s,0,5,10,15); G(s,1,6,11,12); G(s,2,7,8,13); G(s,3,4,9,14); }
    }
}
struct Case { const char *lbl; int nhr, iw, ib, tw; uint64_t m[16]; };
int main(){
    Case cs[2] = { {"B2B_2.5r_1rLAT", 5, 8, 63, 1, {0x0000000000000001ULL,0x0000000000000000ULL,0x0000000000000001ULL,0x0001800100010001ULL,0x0000020000000002ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0002000000000002ULL,0x0000010000000000ULL,0x0000000000000000ULL,0x0000000000000001ULL,0x0001000000000001ULL,0x0000000000000001ULL,0x0000000000000000ULL,0x0001000000000001ULL,0x0000000000010001ULL}},{"B2B_3.0r_1rLAT", 6, 0, 32, 1, {0x0000000000000001ULL,0x0000000000000000ULL,0x0000000000000001ULL,0x0001800100010001ULL,0x0002000000000002ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000020000000002ULL,0x0000010000000000ULL,0x0001000000000001ULL,0x0000000000000001ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000001ULL,0x0000000000010001ULL,0x0001000000000001ULL}} };
    printf("\n=== WAVE 23B-3: LIVE REAL `64`-BIT `BLAKE2b` `2.5r` & **`3.0r`** `SAT`-MASKED `DL` ===\n");
    for(int ci=0; ci<2; ci++){
        auto &tc = cs[ci];
        uint64_t N = (tc.nhr == 5) ? (1ULL << 26) : (1ULL << 29);
        int64_t bias = 0; double t0 = omp_get_wtime();
        #pragma omp parallel reduction(+:bias)
        {
            uint64_t seed=0x23b32026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + ci*997);
            uint64_t per_t = N / omp_get_num_threads(); int64_t lb = 0;
            for(uint64_t k=0;k<per_t;k++){
                uint64_t s1[16], s2[16];
                for(int i=0;i<16;i++) s1[i]=splitmix64(seed);
                memcpy(s2,s1,128); s2[tc.iw]^=(1ULL<<tc.ib);
                b2b_hr(s1, tc.nhr); b2b_hr(s2, tc.nhr);
                int p = 0;
                for(int i=0;i<16;i++) if(tc.m[i]) p ^= __builtin_popcountll((s1[i]^s2[i]) & tc.m[i]);
                lb += (p & 1) ? -1 : 1;
            }
            bias += lb;
        }
        double emp = (double)bias / N, z = fabs(emp) * sqrt((double)N);
        printf("  %-16s (%.1fr, Δs[%2d].b%02d, LAT_w=%2d, N=2^%2d, %4.2fs): emp=%+.7f (2^%6.2f, %7.1fσ!!) %s\n",
               tc.lbl, tc.nhr*0.5, tc.iw, tc.ib, tc.tw, (int)round(log2((double)N)), omp_get_wtime()-t0,
               emp, log2(max(1e-12,fabs(emp))), z,
               z >= 6.0 ? "*** LIVE BLAKE2b SAT-MASKED DL BREAKTHROUGH!! ***" : "");
    }
    return 0;
}
