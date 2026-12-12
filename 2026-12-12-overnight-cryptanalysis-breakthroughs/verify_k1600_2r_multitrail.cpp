
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <omp.h>
static const int RHO_K[5][5] = {
    { 0, 36,  3, 41, 18},
    { 1, 44, 10, 45,  2},
    {62,  6, 43, 15, 61},
    {28, 55, 25, 21, 56},
    {27, 20, 39,  8, 14}
};
static const uint64_t RC64[24] = {
    0x0000000000000001ULL, 0x0000000000008082ULL, 0x800000000000808aULL, 0x8000000080008000ULL,
    0x000000000000808bULL, 0x0000000080000001ULL, 0x8000000080008081ULL, 0x8000000000008009ULL,
    0x000000000000008aULL, 0x0000000000000088ULL, 0x0000000080008009ULL, 0x000000008000000aULL,
    0x000000008000808bULL, 0x800000000000008bULL, 0x8000000000008089ULL, 0x8000000000008003ULL,
    0x8000000000008002ULL, 0x8000000000000080ULL, 0x000000000000800aULL, 0x800000008000000aULL,
    0x8000000080008081ULL, 0x8000000000008080ULL, 0x0000000080000001ULL, 0x8000000080008008ULL
};
static inline uint64_t rotl64(uint64_t x, int n) { return n ? ((x << n) | (x >> (64 - n))) : x; }
static inline void kf1600_2r(uint64_t A[25], uint64_t rc0, uint64_t rc1) {
    uint64_t rcs[2] = {rc0, rc1};
    for (int r = 0; r < 2; ++r) {
        uint64_t C[5], D[5], B[25];
        for (int x=0;x<5;++x) C[x] = A[5*x]^A[5*x+1]^A[5*x+2]^A[5*x+3]^A[5*x+4];
        for (int x=0;x<5;++x) D[x] = C[(x+4)%5] ^ rotl64(C[(x+1)%5], 1);
        for (int x=0;x<5;++x) for (int y=0;y<5;++y)
            B[5*y + ((2*x + 3*y) % 5)] = rotl64(A[5*x + y] ^ D[x], RHO_K[x][y]);
        for (int x=0;x<5;++x) for (int y=0;y<5;++y)
            A[5*x + y] = B[5*x + y] ^ ((~B[5*((x+1)%5) + y]) & B[5*((x+2)%5) + y]);
        A[0] ^= rcs[r];
    }
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static const uint64_t GIN[25]  = {0x40000000000ULL,0x40210000000ULL,0x40000000000ULL,0x40000000000ULL,0x40000000000ULL,0x8600000108000000ULL,0x8600000108000000ULL,0x8600000108000000ULL,0x8600000108000000ULL,0x8600000108000000ULL,0x0ULL,0x8600000000000000ULL,0x0ULL,0x0ULL,0x0ULL,0x4300080000000000ULL,0x4300080000000000ULL,0x4300080000000000ULL,0x4300080000000000ULL,0x4300080000000000ULL,0x210000000ULL,0x80210000000ULL,0x210000000ULL,0x210000000ULL,0x210000000ULL};
static const uint64_t GOUT[25] = {0x0ULL,0x0ULL,0x0ULL,0x0ULL,0x0ULL,0x80000000000ULL,0x0ULL,0x0ULL,0x0ULL,0x0ULL,0x0ULL,0x0ULL,0x0ULL,0x8600ULL,0x0ULL,0x0ULL,0x4200000000000ULL,0x0ULL,0x0ULL,0x0ULL,0x0ULL,0x0ULL,0x0ULL,0x0ULL,0x0ULL};
static inline int par25(const uint64_t A[25], const uint64_t M[25]) {
    uint64_t acc = 0; for (int i=0;i<25;++i) acc ^= (A[i] & M[i]); return __builtin_parityll(acc);
}
void run_rc(const char* lbl, uint64_t rc0, uint64_t rc1, double pred, uint64_t N) {
    int64_t diff = 0; double t0 = omp_get_wtime();
    #pragma omp parallel num_threads(24) reduction(+:diff)
    {
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t rng = 0x16001600CAFEBABEULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (rc0*7919ULL) ^ (rc1*1337ULL);
        uint64_t chunk = N / nth; int64_t loc = 0;
        for (uint64_t it = 0; it < chunk; ++it) {
            uint64_t A[25]; for (int w=0;w<25;++w) A[w] = sm(rng);
            int pin = par25(A, GIN);
            kf1600_2r(A, rc0, rc1);
            int pout = par25(A, GOUT);
            loc += (pin == pout) ? 1 : -1;
        }
        diff += loc;
    }
    double cor = (double)diff / (double)N, se = 1.0 / std::sqrt((double)N);
    double bits = (std::fabs(cor)>0) ? -2.0*std::log2(std::fabs(cor)) : 999.0;
    printf("  [Keccak-f[1600] 2r %s N=2^%.0f %.2fs] emp=%+.6e (2^-%.2f, z=%+7.2fσ) | pred=%+.6e (z_err=%+5.2fσ) | pars=%.4e\n",
           lbl, std::log2((double)N), omp_get_wtime()-t0, cor, bits, cor/se, pred, (cor-pred)/se, 3.452670e-04);
    fflush(stdout);
}
int main() {
    printf("\n=== REAL 64-BIT NIST FIPS 202 Keccak-f[1600] MULTI-TRAIL SILICON (N=2^32 = 4.29B!!) ===\n");
    run_rc("SHA3  RC[0,1]  ", RC64[0],  RC64[1],  4.882812500000e-04, 1ULL<<32);
    run_rc("Turbo RC[12,13]", RC64[12], RC64[13], 4.882812500000e-04, 1ULL<<32);
    run_rc("ZERO  RC[0,0]  ", 0ULL,     0ULL,     4.882812500000e-04, 1ULL<<32);
    return 0;
}
