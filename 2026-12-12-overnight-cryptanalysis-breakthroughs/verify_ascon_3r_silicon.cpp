
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <omp.h>
static inline uint64_t rotr64(uint64_t x, int n) { return (x >> n) | (x << (64 - n)); }
static const uint64_t RC[3] = {0xf0ULL, 0xe1ULL, 0xd2ULL};
static inline void ascon_3r(uint64_t x[5], bool use_rc) {
    for (int r = 0; r < 3; ++r) {
        if (use_rc) x[2] ^= RC[r];
        x[0] ^= x[4]; x[4] ^= x[3]; x[2] ^= x[1];
        uint64_t t0 = (~x[0]) & x[1], t1 = (~x[1]) & x[2], t2 = (~x[2]) & x[3], t3 = (~x[3]) & x[4], t4 = (~x[4]) & x[0];
        x[0] ^= t1; x[1] ^= t2; x[2] ^= t3; x[3] ^= t4; x[4] ^= t0;
        x[1] ^= x[0]; x[0] ^= x[4]; x[3] ^= x[2]; x[2] = ~x[2];
        if (r < 2) {
        x[0] ^= rotr64(x[0], 19) ^ rotr64(x[0], 28);
        x[1] ^= rotr64(x[1], 61) ^ rotr64(x[1], 39);
        x[2] ^= rotr64(x[2],  1) ^ rotr64(x[2],  6);
        x[3] ^= rotr64(x[3], 10) ^ rotr64(x[3], 17);
        x[4] ^= rotr64(x[4],  7) ^ rotr64(x[4], 41);
        }
    }
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static const uint64_t GIN[5]  = {0x100001ULL,0x200800040012001ULL,0x200800040012041ULL,0x1100001ULL,0x1000001ULL};
static const uint64_t GOUT[5] = {0x0ULL,0x0ULL,0x40ULL,0x40ULL,0x0ULL};
static inline int par5(const uint64_t x[5], const uint64_t m[5]) {
    return __builtin_parityll((x[0]&m[0])^(x[1]&m[1])^(x[2]&m[2])^(x[3]&m[3])^(x[4]&m[4]));
}
void run_one(bool use_rc, double pred, uint64_t N) {
    int64_t diff = 0; double t0 = omp_get_wtime();
    #pragma omp parallel num_threads(24) reduction(+:diff)
    {
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t rng = 0xA5C00003CAFEBABEULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(use_rc)*7919ULL);
        uint64_t chunk = N / nth; int64_t loc = 0;
        for (uint64_t i=0; i<chunk; ++i) {
            uint64_t x[5] = {sm(rng), sm(rng), sm(rng), sm(rng), sm(rng)};
            int pin = par5(x, GIN);
            ascon_3r(x, use_rc);
            int pout = par5(x, GOUT);
            loc += (pin == pout) ? 1 : -1;
        }
        diff += loc;
    }
    double cor = (double)diff / (double)N, se = 1.0 / std::sqrt((double)N);
    printf("  [NIST Ascon 3r %s N=2^33 %.2fs] emp=%+.6e (2^-%.2f, z=%+7.2fσ) | pred=%+.6e (z_err=%+5.2fσ)!!\n",
           use_rc?"REAL_RC":"ZERO_RC", omp_get_wtime()-t0, cor, -2.0*std::log2(std::fabs(cor)), cor/se, pred, (cor-pred)/se);
    fflush(stdout);
}
int main() {
    printf("=== LIVE REAL-SILICON 3-ROUND NIST SP 800-232 Ascon (N=2^33 = 8.59B samples!!) ===\n");
    run_one(true,  -6.103515625e-5, 1ULL << 33);
    run_one(false, +6.103515625e-5, 1ULL << 33);
    return 0;
}
