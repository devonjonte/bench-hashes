
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <omp.h>
static const int RHO_K[5][5] = {{0,36,3,41,18},{1,44,10,45,2},{62,6,43,15,61},{28,55,25,21,56},{27,20,39,8,14}};
static inline uint32_t rotl32(uint32_t x, int n) { n &= 31; return n ? ((x<<n)|(x>>(32-n))) : x; }
static inline void kp800_2r(uint32_t A[25], uint32_t rc0, uint32_t rc1) {
    uint32_t rcs[2] = {rc0, rc1};
    for (int r=0; r<2; ++r) {
        uint32_t C[5], D[5], B[25];
        for (int x=0;x<5;++x) C[x]=A[5*x]^A[5*x+1]^A[5*x+2]^A[5*x+3]^A[5*x+4];
        for (int x=0;x<5;++x) D[x]=C[(x+4)%5]^rotl32(C[(x+1)%5],1);
        for (int x=0;x<5;++x) for (int y=0;y<5;++y) B[5*y+((2*x+3*y)%5)]=rotl32(A[5*x+y]^D[x], RHO_K[x][y]);
        for (int x=0;x<5;++x) for (int y=0;y<5;++y) A[5*x+y]=B[5*x+y]^((~B[5*((x+1)%5)+y])&B[5*((x+2)%5)+y]);
        A[0] ^= rcs[r];
    }
}
static inline uint64_t sm(uint64_t &s) { uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static const uint32_t GIN[25] = {0x100100u,0x100100u,0x100100u,0x101100u,0x100100u,0x800u,0x800u,0x800u,0x900u,0x800u,0x880u,0x880u,0x880u,0x880u,0x880u,0x200000u,0x200000u,0x200000u,0x200000u,0x200800u,0x1400u,0x1400u,0x1400u,0x1400u,0x201400u};
static const uint32_t GOUT[25] = {0x0u,0x0u,0x0u,0x40000000u,0x0u,0x0u,0x200u,0x0u,0x0u,0x1000u,0x0u,0x0u,0x0u,0x0u,0x0u,0x0u,0x0u,0x800u,0x0u,0x0u,0x8u,0x0u,0x0u,0x2000u,0x0u};
static inline int par25(const uint32_t A[25], const uint32_t M[25]) { uint32_t a=0; for(int i=0;i<25;++i) a^=(A[i]&M[i]); return __builtin_parity(a); }
void run_one(const char* lbl, uint32_t rc0, uint32_t rc1, double pred, uint64_t N) {
    int64_t diff=0; double t0=omp_get_wtime();
    #pragma omp parallel num_threads(24) reduction(+:diff)
    {
        int tid=omp_get_thread_num(), nth=omp_get_num_threads();
        uint64_t rng=0x800800CAFEULL^(uint64_t(tid+1)*0x9e3779b97f4a7c15ULL)^(uint64_t(rc0)*7919ULL);
        uint64_t ch=N/nth; int64_t loc=0;
        for (uint64_t i=0;i<ch;++i) {
            uint32_t A[25]; for(int w=0;w<12;++w){uint64_t r=sm(rng);A[2*w]=(uint32_t)r;A[2*w+1]=(uint32_t)(r>>32);} A[24]=(uint32_t)sm(rng);
            int pi=par25(A,GIN); kp800_2r(A,rc0,rc1); int po=par25(A,GOUT); loc+=(pi==po)?1:-1;
        }
        diff+=loc;
    }
    double cor=(double)diff/N, se=1.0/std::sqrt((double)N);
    printf("  [%s N=2^30 %.2fs] emp=%+.6e (z=%+7.2fσ) | ALL-W DRAT PRED=%+.6e (z_err=%+5.2fσ)!!\n", lbl, omp_get_wtime()-t0, cor, cor/se, pred, (cor-pred)/se);
    fflush(stdout);
}
int main() {
    run_one("Keccak-p[800] std  RC[0,1]  ", 0x00000001u, 0x00008082u, 0.000000000000e+00, 1ULL<<30);
    run_one("2026 MiniSHAKE128  RC[10,11]", 0x80008009u, 0x8000000au, 1.953125000000e-03, 1ULL<<30);
    return 0;
}
