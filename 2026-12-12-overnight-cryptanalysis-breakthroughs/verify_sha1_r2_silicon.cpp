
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
    uint32_t acc = (x[0]&m[0])^(x[1]&m[1])^(x[2]&m[2])^(x[3]&m[3])^(x[4]&m[4]);
    return __builtin_parity(acc);
}
struct Case { int ns; uint64_t N; uint32_t gin[5]; uint32_t gout[5]; double pfips; double pzero; };
static const Case CASES[] = {
  {6, 1ULL<<28, {0x8000005,0xc000000,0x1,0x1,0x0}, {0x1,0x8000000,0x800000,0x2060001,0x800001}, 7.446289062500e-02, 3.337402343750e-01},
  {8, 1ULL<<28, {0x4,0x0,0x0,0x0,0x0}, {0x40000001,0xb000000,0x18000000,0x22000001,0x22000001}, -2.141113281250e-01, 3.337402343750e-01},
  {10, 1ULL<<28, {0x4,0x0,0x0,0x0,0x0}, {0x0,0x2000001,0x52060000,0x42400000,0x12000001}, 7.690429687500e-02, -5.126953125000e-03},
  {12, 1ULL<<30, {0x1000004,0x20000010,0x20000004,0x20000004,0x20000000}, {0x0,0x2000001,0x52060000,0x42000000,0x12000001}, 8.125305175781e-04, 1.766204833984e-03},
};

void run_one(const Case &C, uint32_t K1, double pred, const char* lbl) {
    int64_t diff = 0; double t0 = omp_get_wtime();
    #pragma omp parallel num_threads(24) reduction(+:diff)
    {
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t rng = 0xBEEFCAFE12345678ULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(K1)*1337ULL) ^ (uint64_t(C.ns)*997ULL);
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
    double z = cor / se, zerr = (cor - pred) / se;
    double bits = (std::fabs(cor)>0) ? -2.0*std::log2(std::fabs(cor)) : 999.0;
    printf("  [SHA-1 R2 %2ds %s N=2^%.0f %.2fs] emp=%+.6e (2^-%.2f, z=%+9.2fσ) | pred=%+.6e (z_err=%+6.2fσ)\n",
           C.ns, lbl, std::log2((double)C.N), omp_get_wtime()-t0, cor, bits, z, pred, zerr);
    fflush(stdout);
}
int main() {
    printf("\n=== REAL SHA-1 ROUND-2 SILICON VERIFICATION (K1=0x6ED9EBA1 vs K1=0!) ===\n");
    for (int i=0; i<(int)(sizeof(CASES)/sizeof(CASES[0])); ++i) {
        run_one(CASES[i], 0x6ED9EBA1u, CASES[i].pfips, "FIPS_K1");
        run_one(CASES[i], 0x00000000u, CASES[i].pzero, "ZERO_K1");
    }
    return 0;
}
