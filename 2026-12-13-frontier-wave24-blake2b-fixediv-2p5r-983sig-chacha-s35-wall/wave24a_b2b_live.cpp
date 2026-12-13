
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint64_t B2B_IV[8] = {0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL};
static const uint8_t SIG[3][16] = {{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}};
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void G(uint64_t s[16], int a, int b, int c, int d, uint64_t mx, uint64_t my){
    s[a]+=s[b]+mx; s[d]=ror64(s[d]^s[a],32); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],24);
    s[a]+=s[b]+my; s[d]=ror64(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],63);
}
static inline void b2b_hr_m(uint64_t v[16], const uint64_t m[16], int nhr){
    for(int hr=0; hr<nhr; hr++){
        const uint8_t *s = SIG[hr/2];
        if((hr&1)==0){ G(v,0,4,8,12,m[s[0]],m[s[1]]); G(v,1,5,9,13,m[s[2]],m[s[3]]); G(v,2,6,10,14,m[s[4]],m[s[5]]); G(v,3,7,11,15,m[s[6]],m[s[7]]); }
        else         { G(v,0,5,10,15,m[s[8]],m[s[9]]); G(v,1,6,11,12,m[s[10]],m[s[11]]); G(v,2,7,8,13,m[s[12]],m[s[13]]); G(v,3,4,9,14,m[s[14]],m[s[15]]); }
    }
}
int main(){
    const uint64_t M30[16] = {0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000000ULL};
    const uint64_t M25[16] = {0x0000000000000001ULL,0x0000000000000000ULL,0x0000000000000001ULL,0x0001800100010001ULL,0x0000020000000002ULL,0x0000000000000000ULL,0x0000000000000000ULL,0x0002000000000002ULL,0x0000010000000000ULL,0x0000000000000000ULL,0x0000000000000001ULL,0x0001000000000001ULL,0x0000000000000001ULL,0x0000000000000000ULL,0x0001000000000001ULL,0x0000000000010001ULL};
    // 1. LIVE 3.0r BLAKE2b PERMUTATION (if best found!)
    if(0){
        uint64_t N = 1ULL << 30; int64_t bias = 0; double t0 = omp_get_wtime();
        #pragma omp parallel reduction(+:bias)
        {
            uint64_t seed=0x24a12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
            uint64_t per_t = N / omp_get_num_threads(); int64_t lb = 0; uint64_t zm[16]={0};
            for(uint64_t k=0;k<per_t;k++){
                uint64_t s1[16], s2[16]; for(int i=0;i<16;i++) s1[i]=splitmix64(seed);
                memcpy(s2,s1,128); s2[8]^=(1ULL<<63);
                b2b_hr_m(s1, zm, 6); b2b_hr_m(s2, zm, 6);
                int p=0; for(int i=0;i<16;i++) if(M30[i]) p^=__builtin_popcountll((s1[i]^s2[i])&M30[i]);
                lb += (p&1)?-1:1;
            }
            bias += lb;
        }
        double emp = (double)bias / N, z = fabs(emp)*sqrt((double)N);
        printf("=== WAVE 24A-2: LIVE FULL `3.0r` (`6` HR) `BLAKE2b` `DL` (tw=-1, N=2^30, %.2fs): emp=%+.7f (2^%6.2f, %7.1fσ!!) %s ===\n",
               omp_get_wtime()-t0, emp, log2(max(1e-12,fabs(emp))), z, z>=6.0 ? "*** LIVE 3.0r BLAKE2b DL!! ***" : "");
    }
    // 2. LIVE REAL FIXED-IV RFC 7693 `BLAKE2b` `2.5r` (testing `Δm[w] = MSB` across ALL 16 message words on internal state `v` with M25!)
    printf("=== WAVE 24A-3: LIVE REAL FIXED-IV RFC 7693 `BLAKE2b` `2.5r` (`LAT_w=1` `20`-BIT MASK, N=2^25/word) ===\n");
    uint64_t N2 = 1ULL << 25;
    for(int mw=0; mw<16; mw++){
        int64_t bias = 0;
        #pragma omp parallel reduction(+:bias)
        {
            uint64_t seed=0x24a22026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + mw*997);
            uint64_t per_t = N2 / omp_get_num_threads(); int64_t lb = 0;
            for(uint64_t k=0;k<per_t;k++){
                uint64_t m1[16], m2[16]; for(int i=0;i<16;i++) m1[i]=splitmix64(seed);
                memcpy(m2,m1,128); m2[mw]^=(1ULL<<63);
                uint64_t v1[16], v2[16];
                for(int i=0;i<8;i++){ v1[i]=B2B_IV[i]; v1[i+8]=B2B_IV[i]; }
                v1[0]^=0x01010040ULL; v1[12]^=128ULL; v1[14]=~v1[14];
                memcpy(v2,v1,128);
                b2b_hr_m(v1, m1, 5); b2b_hr_m(v2, m2, 5);
                int p=0; for(int i=0;i<16;i++) if(M25[i]) p^=__builtin_popcountll((v1[i]^v2[i])&M25[i]);
                lb += (p&1)?-1:1;
            }
            bias += lb;
        }
        double emp = (double)bias / N2, z = fabs(emp)*sqrt((double)N2);
        if(z >= 5.0 || mw == 15)
            printf("  FIXED-IV BLAKE2b 2.5r Δm[%2d]=MSB: emp=%+.7f (2^%6.2f, %7.1fσ!!) %s\n",
                   mw, emp, log2(max(1e-12,fabs(emp))), z, z>=6.0 ? "*** LIVE 2.5r FIXED-IV BLAKE2b DL!! ***" : "");
    }
    return 0;
}
