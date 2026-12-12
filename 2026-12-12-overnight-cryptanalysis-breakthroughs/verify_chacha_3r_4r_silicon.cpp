
    #include <cstdint>
    #include <cstdio>
    #include <cmath>
    #include <omp.h>
    
    static inline uint32_t rotl32(uint32_t x, int n) { return (x << n) | (x >> (32 - n)); }
    static inline void qr(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d) {
        a += b; d ^= a; d = rotl32(d, 16);
        c += d; b ^= c; b = rotl32(b, 12);
        a += b; d ^= a; d = rotl32(d, 8);
        c += d; b ^= c; b = rotl32(b, 7);
    }
    static inline void chacha_nr(uint32_t x[16], int nr) {
        for (int r = 0; r < nr; ++r) {
            if ((r & 1) == 0) {
                qr(x[0],x[4],x[8],x[12]); qr(x[1],x[5],x[9],x[13]);
                qr(x[2],x[6],x[10],x[14]); qr(x[3],x[7],x[11],x[15]);
            } else {
                qr(x[0],x[5],x[10],x[15]); qr(x[1],x[6],x[11],x[12]);
                qr(x[2],x[7],x[8],x[13]);  qr(x[3],x[4],x[9],x[14]);
            }
        }
    }
    static inline uint64_t splitmix64(uint64_t &s) {
        uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
        z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
        return z ^ (z >> 31);
    }
    static inline int parity16(const uint32_t x[16], const uint32_t m[16]) {
        uint32_t acc = 0;
        for (int i = 0; i < 16; ++i) acc ^= (x[i] & m[i]);
        return __builtin_parity(acc);
    }
    struct Case {
        const char* name; int nr; uint64_t N;
        uint32_t gin[16]; uint32_t gout[16];
        double pred_signed; double pred_pars_abs; double pred_single_abs;
    };
    static const Case CASES[] = {
  {"cc_hr3_m0_w6", 3, 1ULL<<30, {0x19,0x0,0x0,0x0,0x100011,0x0,0x0,0x0,0x180000,0x0,0x0,0x0,0x10,0x0,0x0,0x0}, {0x1,0x0,0x1000,0x10001,0x80080,0x4000040,0x0,0x80,0x1000,0x80000080,0x1000,0x1,0x1,0xc00c0,0x101000,0x1000000}, -2.081298828125e-02, 1.613737801233e-02, 1.562500000000e-02},
  {"cc_hr3_m12_w10", 3, 1ULL<<30, {0x19800180,0x0,0x0,0x0,0x11801100,0x0,0x0,0x0,0x1800,0x0,0x0,0x0,0x10000100,0x0,0x0,0x0}, {0x1000100,0x10001,0x0,0x1,0xc0000000,0xc8008c,0x4000000,0x0,0x1800000,0x18001000,0x80080,0x1,0x10000,0x18001,0xc0,0x101}, 1.728057861328e-03, 1.041659876452e-03, 9.765625000000e-04},
  {"cc_hr3_m4_w13", 3, 1ULL<<32, {0x20220203,0x0,0x0,0x0,0x20322233,0x0,0x0,0x0,0x2002020,0x0,0x0,0x0,0x30200303,0x0,0x0,0x0}, {0x0,0x1001,0x10001,0x0,0x40,0x0,0x80,0x0,0x800c0000,0x1801,0x1,0x0,0x80000,0x101901,0x1000000,0x0}, 2.856254577637e-04, 1.344772734927e-04, 1.220703125000e-04},
};

    static const uint32_t RFC_CONST[4] = {0x61707865u, 0x3320646eu, 0x79622d32u, 0x6b206574u};
    void run_mode(const Case &C, int mode) {
        int64_t diff = 0;
        double t0 = omp_get_wtime();
        #pragma omp parallel num_threads(24) reduction(+:diff)
        {
            int tid = omp_get_thread_num();
            int nth = omp_get_num_threads();
            uint64_t rng = 0xCAFEBABE12345678ULL ^ (uint64_t(tid + 1) * 0x9e3779b97f4a7c15ULL) ^ (uint64_t(mode) * 0x517cc1b727220a95ULL);
            uint64_t chunk = C.N / nth;
            int64_t local = 0;
            for (uint64_t i = 0; i < chunk; ++i) {
                uint32_t x[16];
                for (int w = 0; w < 8; ++w) {
                    uint64_t r = splitmix64(rng);
                    x[2*w] = (uint32_t)r; x[2*w+1] = (uint32_t)(r >> 32);
                }
                if (mode == 1) { for (int w = 0; w < 4; ++w) x[w] = RFC_CONST[w]; }
                else if (mode == 2) { for (int w = 0; w < 4; ++w) x[w] = 0; }
                int pin = parity16(x, C.gin);
                chacha_nr(x, C.nr);
                int pout = parity16(x, C.gout);
                local += (pin == pout) ? 1 : -1;
            }
            diff += local;
        }
        double dt = omp_get_wtime() - t0;
        double cor = (double)diff / (double)C.N;
        double se = 1.0 / std::sqrt((double)C.N);
        double z = cor / se;
        double z_pred = (cor - C.pred_signed) / se;
        double bits = (std::fabs(cor) > 0) ? -2.0 * std::log2(std::fabs(cor)) : 999.0;
        const char* mname = (mode==0) ? "PERM_512b" : (mode==1 ? "RFC8439_C" : "ZERO_C   ");
        printf("  [%s] %s N=2^%.0f (%.2fs): emp=%+.6e (2^-%.2f, z=%+9.2fσ) | pred=%+.6e (z_err=%+6.2fσ) | single=%.4e pars=%.4e\n",
               mname, C.name, std::log2((double)C.N), dt, cor, bits, z, C.pred_signed, z_pred, C.pred_single_abs, C.pred_pars_abs);
        fflush(stdout);
    }
    int main() {
        int nc = sizeof(CASES)/sizeof(CASES[0]);
        for (int i = 0; i < nc; ++i) {
            printf("\n=== SILICON: %s (ChaCha %d rounds) ===\n", CASES[i].name, CASES[i].nr);
            run_mode(CASES[i], 0);
            run_mode(CASES[i], 1);
            run_mode(CASES[i], 2);
        }
        return 0;
    }
    