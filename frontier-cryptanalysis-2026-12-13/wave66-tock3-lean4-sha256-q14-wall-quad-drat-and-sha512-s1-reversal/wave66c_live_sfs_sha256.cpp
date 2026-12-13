#include <cstdlib>
#include <cstdio>
#include <cstdint>
#include <cmath>
#include <cstring>
#include <vector>
#include <omp.h>

static inline uint32_t ror32(uint32_t x, int r) { return (x >> r) | (x << (32 - r)); }
static inline uint64_t splitmix64(uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}

static uint32_t K[64];
static uint32_t IV[8];

static void init_fips_constants() {
    // Compute first 64 primes and derive FIPS 180-4 IV (sqrt) and K (cbrt) at runtime
    int primes[64], np = 0;
    for (int n = 2; np < 64; ++n) {
        bool ok = true;
        for (int d = 2; d * d <= n; ++d) if (n % d == 0) { ok = false; break; }
        if (ok) primes[np++] = n;
    }
    for (int i = 0; i < 8; ++i) {
        long double r = std::sqrt((long double)primes[i]);
        r -= std::floor(r);
        IV[i] = (uint32_t)std::floor(r * 4294967296.0L);
    }
    for (int i = 0; i < 64; ++i) {
        long double r = std::cbrt((long double)primes[i]);
        r -= std::floor(r);
        K[i] = (uint32_t)std::floor(r * 4294967296.0L);
    }
}

static void expand_msg(const uint32_t M[16], uint32_t W[64]) {
    for (int t = 0; t < 16; ++t) W[t] = M[t];
    for (int t = 16; t < 64; ++t) {
        uint32_t s0 = ror32(W[t-15], 7) ^ ror32(W[t-15], 18) ^ (W[t-15] >> 3);
        uint32_t s1 = ror32(W[t-2], 17) ^ ror32(W[t-2], 19) ^ (W[t-2] >> 10);
        W[t] = s1 + W[t-7] + s0 + W[t-16];
    }
}

static void step_range(uint32_t st[8], const uint32_t W[64], int t0, int t1) {
    uint32_t a=st[0],b=st[1],c=st[2],d=st[3],e=st[4],f=st[5],g=st[6],h=st[7];
    for (int t = t0; t < t1; ++t) {
        uint32_t S1 = ror32(e, 6) ^ ror32(e, 11) ^ ror32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1v = h + S1 + ch + K[t] + W[t];
        uint32_t S0 = ror32(a, 2) ^ ror32(a, 13) ^ ror32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2v = S0 + maj;
        h = g; g = f; f = e; e = d + t1v; d = c; c = b; b = a; a = t1v + t2v;
    }
    st[0]=a;st[1]=b;st[2]=c;st[3]=d;st[4]=e;st[5]=f;st[6]=g;st[7]=h;
}

static void verify_kat() {
    uint32_t M[16] = {0}; M[0] = 0x61626380u; M[15] = 24u;
    uint32_t W[64]; expand_msg(M, W);
    uint32_t st[8]; memcpy(st, IV, sizeof(IV));
    step_range(st, W, 0, 64);
    for (int i = 0; i < 8; ++i) st[i] += IV[i];
    if (st[0] != 0xba7816bfu || st[7] != 0xf20015adu) {
        fprintf(stderr, "KAT FAIL: %08x ... %08x\n", st[0], st[7]);
        std::exit(1);
    }
    printf("SHA-256('abc') runtime-derived KAT PASS: %08x...%08x\n", st[0], st[7]);
}

static void run_sfs(const char* name, const uint32_t MA[16], const uint32_t MB[16], int start_t, int end_max) {
    uint32_t WA[64], WB[64]; expand_msg(MA, WA); expand_msg(MB, WB);
    // Verify deterministic SFS collision length starting from random s_{start_t} (identical state at start_t)
    const uint64_t N = 1ULL << 24;
    printf("\n=== LIVE SFS CHECK: %s (start state s_%d, N=2^24) ===\n", name, start_t);
    for (int tend = start_t + 13; tend <= end_max; ++tend) {
        uint64_t eq_cnt = 0;
        long long bit_bias[256] = {0};
        #pragma omp parallel reduction(+:eq_cnt)
        {
            int tid = omp_get_thread_num();
            int nt  = omp_get_num_threads();
            uint64_t rng = 0x66c202612130001ULL ^ ((uint64_t)(tid + 1) * 0xd1b54a32d192ed03ULL);
            rng = splitmix64(rng);
            long long local_b[256] = {0};
            uint64_t chunk = N / nt;
            for (uint64_t i = 0; i < chunk; ++i) {
                uint32_t sa[8], sb[8];
                for (int w = 0; w < 4; ++w) {
                    rng = splitmix64(rng);
                    sa[2*w] = (uint32_t)rng; sa[2*w+1] = (uint32_t)(rng >> 32);
                }
                memcpy(sb, sa, sizeof(sa));
                step_range(sa, WA, start_t, tend);
                step_range(sb, WB, start_t, tend);
                bool eq = (memcmp(sa, sb, sizeof(sa)) == 0);
                if (eq) eq_cnt++;
                for (int w = 0; w < 8; ++w) {
                    uint32_t dx = sa[w] ^ sb[w];
                    for (int b = 0; b < 32; ++b) local_b[w*32+b] += ((dx >> b) & 1) ? -1 : 1;
                }
            }
            #pragma omp critical
            for (int k = 0; k < 256; ++k) bit_bias[k] += local_b[k];
        }
        int best_k = 0; double best_z = 0.0, best_c = 0.0;
        for (int k = 0; k < 256; ++k) {
            double c = (double)bit_bias[k] / (double)N;
            double z = std::fabs(c) * std::sqrt((double)N);
            if (z > best_z) { best_z = z; best_c = c; best_k = k; }
        }
        printf("  steps [%2d..%2d) (%2d steps from s_%d): exact_coll=%llu/%llu | peak bit w%d.b%02d corr=%+.6f (%.1f sigma)\n",
               start_t, tend, tend - start_t, start_t, (unsigned long long)eq_cnt, (unsigned long long)N,
               best_k/32, best_k%32, best_c, best_z);
        fflush(stdout);
    }
}

int main() {
    init_fips_constants();
    verify_kat();
    const uint32_t M39A[16] = {0x3828ab9c,0x17cc55bb,0x6a066c70,0x0fd4edbf,0x111f9e1c,0xc8daef5b,0x9a10d39a,0x9ce7b673,0x944f55ac,0xfd8ad589,0x7959a608,0xae1746b2,0x3463ba0e,0x661ee85d,0x106a6b8d,0x5114b9db};
    const uint32_t M39B[16] = {0xb563c4a0,0xf2d9936e,0xad2d231c,0x7843f453,0x704cf40e,0xc5e59465,0x995aee7e,0x4f119a3b,0x0b543f71,0x6b13de5c,0x909c6f80,0x5a8f602d,0x7990e0b8,0x661fa391,0xd06a158e,0x5111b9db};
    const uint32_t M40A[16] = {0xd2425962,0xfbb3fdad,0xfd56d3cf,0x301cf52e,0xda964213,0x60d2e21c,0x86b0a67c,0xab8c68a3,0x7ea09297,0xfb047561,0x1ad3521c,0x671a4f1a,0xbdec1bcd,0xa2ea56f2,0x180a5536,0xa9180b5d};
    const uint32_t M40B[16] = {0xb34bf4f4,0x6002e572,0x6e8aabaf,0x79ce454c,0xd7c8ed55,0x031c58be,0xe88cd6f2,0x759971aa,0x3d1bd965,0x80f5d133,0xdf284eb0,0xa6755852,0x9699e490,0xc7ca5a02,0x6888f973,0x8917d85d};
    run_sfs("w65a_r39_s16_t3 (NAF=3 across W[16..38])", M39A, M39B, 16, 40);
    run_sfs("w65a_r40_s18_t6 (15-zero W[17..31], NAF=6)", M40A, M40B, 17, 43);
    return 0;
}
