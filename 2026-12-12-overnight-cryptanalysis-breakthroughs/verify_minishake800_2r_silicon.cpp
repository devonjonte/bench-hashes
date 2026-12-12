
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
static const uint32_t RC32[24] = {
    0x00000001u, 0x00008082u, 0x0000808au, 0x80008000u, 0x0000808bu, 0x80000001u,
    0x80008081u, 0x00008009u, 0x0000008au, 0x00000088u, 0x80008009u, 0x8000000au,
    0x8000808bu, 0x0000008bu, 0x00008089u, 0x00008003u, 0x00008002u, 0x00000080u,
    0x0000800au, 0x8000000au, 0x80008081u, 0x00008080u, 0x80000001u, 0x80008008u
};
static inline uint32_t rotl32(uint32_t x, int n) { n &= 31; return n ? ((x << n) | (x >> (32 - n))) : x; }
static inline void kp800_2r(uint32_t A[25], uint32_t rc0, uint32_t rc1) {
    uint32_t rcs[2] = {rc0, rc1};
    for (int r = 0; r < 2; ++r) {
        uint32_t C[5], D[5], B[25];
        for (int x=0;x<5;++x) C[x] = A[5*x]^A[5*x+1]^A[5*x+2]^A[5*x+3]^A[5*x+4];
        for (int x=0;x<5;++x) D[x] = C[(x+4)%5] ^ rotl32(C[(x+1)%5], 1);
        for (int x=0;x<5;++x) for (int y=0;y<5;++y) {
            B[5*y + ((2*x + 3*y) % 5)] = rotl32(A[5*x + y] ^ D[x], RHO_K[x][y]);
        }
        for (int x=0;x<5;++x) for (int y=0;y<5;++y) {
            A[5*x + y] = B[5*x + y] ^ ((~B[5*((x+1)%5) + y]) & B[5*((x+2)%5) + y]);
        }
        A[0] ^= rcs[r];
    }
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static const uint32_t GIN[25]  = {0x80000020,0x90000020,0x80000060,0x80800020,0x80000020,0x8420020,0x8420020,0x88420020,0x8420020,0x8420000,0x40008210,0x40008210,0x40008210,0x40028210,0x40008210,0x10000,0x10200,0x10000,0x10000,0x18000,0x10804140,0x10804140,0x10804140,0x10804140,0x10804140};
static const uint32_t GOUT[25] = {0x0,0x0,0x0,0x0,0x0,0x200000,0x0,0x8000,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x200000,0x2000,0x0,0x1000000,0x0,0x200000,0x0,0x0,0x0,0x4};
static inline int par25(const uint32_t A[25], const uint32_t M[25]) {
    uint32_t acc = 0;
    for (int i=0;i<25;++i) acc ^= (A[i] & M[i]);
    return __builtin_parity(acc);
}
void run_rc(const char* lbl, uint32_t rc0, uint32_t rc1, uint64_t N) {
    int64_t diff = 0; double t0 = omp_get_wtime();
    #pragma omp parallel num_threads(24) reduction(+:diff)
    {
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t rng = 0x20260800CAFEBABEULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(rc0)*7919ULL) ^ (uint64_t(rc1)*1337ULL);
        uint64_t chunk = N / nth; int64_t loc = 0;
        for (uint64_t it = 0; it < chunk; ++it) {
            uint32_t A[25];
            for (int w=0;w<12;++w) { uint64_t r=sm(rng); A[2*w]=(uint32_t)r; A[2*w+1]=(uint32_t)(r>>32); }
            A[24] = (uint32_t)sm(rng);
            int pin = par25(A, GIN);
            kp800_2r(A, rc0, rc1);
            int pout = par25(A, GOUT);
            loc += (pin == pout) ? 1 : -1;
        }
        diff += loc;
    }
    double cor = (double)diff / (double)N, se = 1.0 / std::sqrt((double)N);
    double z = cor / se;
    double pred = +1.8310546875e-4; // 2^-12 - 2^-14 = +3/16384 = +1.831055e-4 (2^-24.83)!
    double z_pred = (cor - pred) / se;
    double z_pars = (std::fabs(cor) - 2.51583e-4) / se;
    double bits = (std::fabs(cor)>0) ? -2.0*std::log2(std::fabs(cor)) : 999.0;
    printf("  [MiniSHAKE128 2r %s N=2^%.0f %.2fs] emp=%+.6e (2^-%.2f, z=%+7.2fσ) | pred=%+.6e (z_err=%+5.2fσ, z_vs_pars=%+5.2fσ!!)\n",
           lbl, std::log2((double)N), omp_get_wtime()-t0, cor, bits, z, pred, z_pred, z_pars);
    fflush(stdout);
}
int main() {
    printf("=== BREAKTHROUGH 30: REAL 2026 MiniSHAKE128 (Keccak-p[800]) 2-ROUND SILICON (N=2^32 = 4.29B!!) ===\n");
    run_rc("RC[0,1] (std)  ", RC32[0],  RC32[1],  1ULL<<32);
    run_rc("RC[10,11](Mini)", RC32[10], RC32[11], 1ULL<<32);
    run_rc("RC[0,0] (zero) ", 0u,       0u,       1ULL<<32);
    return 0;
}
