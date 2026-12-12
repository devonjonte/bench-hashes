
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <omp.h>
static inline uint32_t rotl(uint32_t x, int n) { return (x << n) | (x >> (32 - n)); }
static inline void sha1_r2(uint32_t s[5], int nsteps, uint32_t K1) {
    uint32_t a=s[0], b=s[1], c=s[2], d=s[3], e=s[4];
    for (int t = 0; t < nsteps; ++t) {
        uint32_t tmp = rotl(a, 5) + (b ^ c ^ d) + e + K1;
        e = d; d = c; c = rotl(b, 30); b = a; a = tmp;
    }
    s[0]=a; s[1]=b; s[2]=c; s[3]=d; s[4]=e;
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static inline int par5(const uint32_t x[5], const uint32_t m[5]) {
    return __builtin_parity((x[0]&m[0])^(x[1]&m[1])^(x[2]&m[2])^(x[3]&m[3])^(x[4]&m[4]));
}
struct Case { int ns; uint64_t N; uint32_t gin[5]; uint32_t gout[5]; double pfips; double pzero; double wmin; };
static const Case CASES[] = {
  {13, 1ULL<<31, {0x1800004,0x30000010,0x30000004,0x30000004,0x20000000}, {0x18000001,0x8800000,0x4c00000,0x4a060001,0x52400001}, 0.000000000000e+00, 0.000000000000e+00, 12},
  {14, 1ULL<<32, {0x20000000,0x4,0x4,0x4,0x4}, {0x40000,0x60003001,0x44410000,0x52320000,0x44440001}, 0.000000000000e+00, 0.000000000000e+00, 15},
};

void run_one(const Case &C, uint32_t K1, double pred, const char* lbl) {
    int64_t diff = 0; double t0 = omp_get_wtime();
    #pragma omp parallel num_threads(24) reduction(+:diff)
    {
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t rng = 0xDEADC0DE12345678ULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(K1)*1337ULL) ^ (uint64_t(C.ns)*997ULL);
        uint64_t chunk = C.N / nth; int64_t loc = 0;
        for (uint64_t i=0; i<chunk; ++i) {
            uint64_t r0=sm(rng), r1=sm(rng), r2=sm(rng);
            uint32_t s[5]={(uint32_t)r0,(uint32_t)(r0>>32),(uint32_t)r1,(uint32_t)(r1>>32),(uint32_t)r2};
            int pin = par5(s, C.gin);
            sha1_r2(s, C.ns, K1);
            int pout = par5(s, C.gout);
            loc += (pin == pout) ? 1 : -1;
        }
        diff += loc;
    }
    double cor = (double)diff / (double)C.N, se = 1.0 / std::sqrt((double)C.N);
    double z = cor / se;
    double bits = (std::fabs(cor)>0) ? -2.0*std::log2(std::fabs(cor)) : 999.0;
    printf("  [SHA-1 R2 %2ds %s N=2^%.0f %.2fs] emp=%+.6e (2^-%.2f, z=%+9.2fσ) | pred=%+.6e | single=2^-%.0f (gain=%+.2fb / %.1fx!!)\n",
           C.ns, lbl, std::log2((double)C.N), omp_get_wtime()-t0, cor, bits, z, pred, 2*C.wmin, 2*C.wmin - bits, pow(2.0, 2*C.wmin - bits));
    fflush(stdout);
}
int main() {
    printf("\n=== REAL SHA-1 ROUND-2 SILICON AT 13 & 14 STEPS (N=2^31 & N=2^32!!) ===\n");
    for (int i=0; i<2; ++i) {
        run_one(CASES[i], 0x6ED9EBA1u, CASES[i].pfips, "FIPS_K1");
        run_one(CASES[i], 0x00000000u, CASES[i].pzero, "ZERO_K1");
    }
    return 0;
}
