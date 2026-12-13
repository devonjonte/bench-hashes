
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint64_t RC[12] = {0xf0,0xe1,0xd2,0xc3,0xb4,0xa5,0x96,0x87,0x78,0x69,0x5a,0x4b};
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline void ascon_sbox(uint64_t s[5]){
    s[0]^=s[4]; s[4]^=s[3]; s[2]^=s[1];
    uint64_t t0=(~s[0])&s[1], t1=(~s[1])&s[2], t2=(~s[2])&s[3], t3=(~s[3])&s[4], t4=(~s[4])&s[0];
    s[0]^=t1; s[1]^=t2; s[2]^=t3; s[3]^=t4; s[4]^=t0;
    s[1]^=s[0]; s[0]^=s[4]; s[3]^=s[2]; s[2]=~s[2];
}
static inline void ascon_lin(uint64_t s[5]){
    s[0]^=ror64(s[0],19)^ror64(s[0],28); s[1]^=ror64(s[1],61)^ror64(s[1],39);
    s[2]^=ror64(s[2], 1)^ror64(s[2], 6); s[3]^=ror64(s[3],10)^ror64(s[3],17);
    s[4]^=ror64(s[4], 7)^ror64(s[4],41);
}
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static void test_trail(const char *lbl, int nr, const uint64_t ain[5], const uint64_t bout[5], int tw, uint64_t N){
    int64_t bias = 0; double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:bias)
    {
        uint64_t seed = 0x16a02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nr*97);
        uint64_t per_t = N / omp_get_num_threads(); int64_t lb = 0;
        for(uint64_t k=0; k<per_t; k++){
            uint64_t s[5]; for(int i=0;i<5;i++) s[i]=splitmix64(seed);
            int p = 0;
            for(int i=0;i<5;i++) if(ain[i]) p ^= __builtin_popcountll(s[i] & ain[i]);
            for(int r=0; r<nr; r++){
                s[2] ^= RC[12-nr+r]; ascon_sbox(s);
                if(r < nr-1) ascon_lin(s);
            }
            for(int i=0;i<5;i++) if(bout[i]) p ^= __builtin_popcountll(s[i] & bout[i]);
            lb += (p & 1) ? -1 : 1;
        }
        bias += lb;
    }
    double c = (double)bias / (double)N, pred = pow(2.0, -tw/2.0);
    printf("  %s (N=2^%2d, %.2fs): emp_corr=%+.7f (2^%6.2f, %6.1fσ) | single_trail=2^-%4.1f | HULL_RATIO = %.4fx!!\n",
           lbl, (int)round(log2((double)N)), omp_get_wtime()-t0, c, log2(max(1e-12,fabs(c))),
           fabs(c)*sqrt((double)N), tw/2.0, fabs(c)/pred);
}
int main(){
    const uint64_t a2[5] = { 0x0000000010080001ULL,0x0000000000000000ULL,0x0000000010080001ULL,0x0000000010080001ULL,0x0000000000000000ULL };
    const uint64_t b2[5] = { 0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000000001ULL,0x0000000000000001ULL,0x0000000000000000ULL };
    const uint64_t a3[5] = { 0x0000022000000001ULL,0x0000800240020401ULL,0x0000800240820401ULL,0x0000022000000001ULL,0x0000000000000001ULL };
    const uint64_t b3[5] = { 0x0000000000000000ULL,0x0000000000000000ULL,0x0000000000800000ULL,0x0000000000800000ULL,0x0000000000000000ULL };
    printf("=== WAVE 16A-2: LIVE REAL 320-BIT `Ascon-p` LINEAR-HULL VERIFICATION ===\n");
    test_trail("Ascon-p 2r LAT=8", 2, a2, b2, 8, 1ULL << 27);
    test_trail("Ascon-p 3r LAT_opt", 3, a3, b3, 28, 1ULL << 31);
    return 0;
}
