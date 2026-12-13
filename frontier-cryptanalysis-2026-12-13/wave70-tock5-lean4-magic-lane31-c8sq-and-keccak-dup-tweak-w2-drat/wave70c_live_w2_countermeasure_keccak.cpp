#include <initializer_list>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <omp.h>

static const int RHO_T[5][5] = {
    {0,36,3,41,18},{1,44,10,45,2},{62,6,43,15,61},{28,55,25,21,56},{27,20,39,8,14}
};
static uint64_t RC64[24];
static uint32_t RC32[24];
static void init_rc() {
    uint32_t R = 1;
    for (int ir = 0; ir < 24; ++ir) {
        uint64_t r64 = 0; uint32_t r32 = 0;
        for (int j = 0; j < 7; ++j) {
            if (R & 1) { r64 |= (1ULL << ((1 << j) - 1)); if (j <= 5) r32 |= (1u << ((1 << j) - 1)); }
            R <<= 1; if (R & 0x100) R ^= 0x171;
        }
        RC64[ir] = r64; RC32[ir] = r32;
    }
}
static inline uint64_t rol64(uint64_t x, int r) { return r ? ((x << r) | (x >> (64 - r))) : x; }
static inline uint32_t rol32(uint32_t x, int r) { return r ? ((x << r) | (x >> (32 - r))) : x; }
static inline uint64_t splitmix64(uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}
static inline void keccak1600(uint64_t A[25], int r_start, int nr) {
    uint64_t C[5], D[5], B[25];
    for (int ir = r_start; ir < r_start + nr; ++ir) {
        for (int x = 0; x < 5; ++x) C[x] = A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
        for (int x = 0; x < 5; ++x) D[x] = C[(x+4)%5] ^ rol64(C[(x+1)%5], 1);
        for (int x = 0; x < 5; ++x) for (int y = 0; y < 5; ++y) A[x+5*y] ^= D[x];
        for (int x = 0; x < 5; ++x) for (int y = 0; y < 5; ++y) B[y+5*((2*x+3*y)%5)] = rol64(A[x+5*y], RHO_T[x][y]);
        for (int y = 0; y < 5; ++y) {
            int o = 5*y; uint64_t b0=B[o],b1=B[o+1],b2=B[o+2],b3=B[o+3],b4=B[o+4];
            A[o]=b0^((~b1)&b2); A[o+1]=b1^((~b2)&b3); A[o+2]=b2^((~b3)&b4); A[o+3]=b3^((~b4)&b0); A[o+4]=b4^((~b0)&b1);
        }
        A[0] ^= RC64[ir];
    }
}
static inline void keccak800(uint32_t A[25], int r_start, int nr) {
    uint32_t C[5], D[5], B[25];
    for (int ir = r_start; ir < r_start + nr; ++ir) {
        for (int x = 0; x < 5; ++x) C[x] = A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
        for (int x = 0; x < 5; ++x) D[x] = C[(x+4)%5] ^ rol32(C[(x+1)%5], 1);
        for (int x = 0; x < 5; ++x) for (int y = 0; y < 5; ++y) A[x+5*y] ^= D[x];
        for (int x = 0; x < 5; ++x) for (int y = 0; y < 5; ++y) B[y+5*((2*x+3*y)%5)] = rol32(A[x+5*y], RHO_T[x][y]&31);
        for (int y = 0; y < 5; ++y) {
            int o = 5*y; uint32_t b0=B[o],b1=B[o+1],b2=B[o+2],b3=B[o+3],b4=B[o+4];
            A[o]=b0^((~b1)&b2); A[o+1]=b1^((~b2)&b3); A[o+2]=b2^((~b3)&b4); A[o+3]=b3^((~b4)&b0); A[o+4]=b4^((~b0)&b1);
        }
        A[0] ^= RC32[ir];
    }
}

static int zbits64(const uint64_t s[4]) {
    int nz = 0; for (int i = 0; i < 4; ++i) nz += __builtin_popcountll(s[i]); return 256 - nz;
}
static int zbits32(const uint32_t s[8]) {
    int nz = 0; for (int i = 0; i < 8; ++i) nz += __builtin_popcount(s[i]); return 256 - nz;
}

int main() {
    init_rc();
    // KAT check: SHA3-256("abc")
    uint64_t K[25] = {0}; K[0]=0x06636261ULL; K[16]=0x8000000000000000ULL;
    keccak1600(K, 0, 24);
    if (K[0] != 0xb225e24fa75d983aULL) { fprintf(stderr, "KAT FAIL\n"); exit(1); }
    printf("KAT PASS! Testing W2 countermeasures on 4r & 5r SHA3-256 & TurboSHAKE128 (8 unknown keys, d=17 & d=16 & d=9)!\n\n");

    uint64_t rng = 0x70c000001ULL;
    // Test 1: Magic Lane (3, 1) (index 8): adversarial d=17 cube = ALL 16 max-indep bits {0..7, 24..31} + 1 extra bit {8}!
    //   Also test d=16 = {0..7, 24..31} at 4r & 5r!
    // Test 2: Duplicated Tweak dup2 (0,0)+(1,0) (index 0 & 1): d=9, d=16, d=17 at 4r & 5r!
    // Test 3: Duplicated Tweak dup3 (0,0)+(1,0)+(2,0) (index 0,1,2): d=9, d=16, d=17 at 4r & 5r!
    const int l31_bits[17] = {0,1,2,3,4,5,6,7, 24,25,26,27,28,29,30,31, 8};

    for (int mode = 0; mode < 2; ++mode) {
        const char* pname = (mode == 0) ? "SHA3-256" : "TurboSHAKE128";
        int r_start = (mode == 0) ? 0 : 12;
        uint64_t base[25] = {0};
        // Secret 256-bit key in row y=2 (lanes 10..13), pad in 14 & rate-end!
        for (int w = 0; w < 4; ++w) { rng = splitmix64(rng); base[10 + w] = rng; }
        base[14] = (mode == 0) ? 0x06ULL : 0x1fULL;
        base[mode == 0 ? 16 : 20] = 0x8000000000000000ULL;

        auto run_cfg = [&](const char* cname, int nlanes, const int* lanes, const int* bits, int d, int nr) {
            uint64_t s0=0,s1=0,s2=0,s3=0, N = 1ULL << d;
            #pragma omp parallel reduction(^:s0,s1,s2,s3)
            {
                uint64_t A[25];
                #pragma omp for schedule(static)
                for (uint64_t m = 0; m < N; ++m) {
                    memcpy(A, base, sizeof(A));
                    uint64_t twk = 0;
                    for (int b = 0; b < d; ++b) if ((m >> b) & 1ULL) twk |= (1ULL << bits[b]);
                    for (int l = 0; l < nlanes; ++l) A[lanes[l]] ^= twk;
                    keccak1600(A, r_start, nr);
                    s0^=A[0]; s1^=A[1]; s2^=A[2]; s3^=A[3];
                }
            }
            uint64_t s[4] = {s0,s1,s2,s3};
            printf("  [%13s | %-22s] r=%d d=%2d: %3d / 256 zero bits\n", pname, cname, nr, d, zbits64(s));
            fflush(stdout);
        };

        int l_20[1] = {2}, l_31[1] = {8}, l_d2[2] = {0, 1}, l_d3[3] = {0, 1, 2};
        int even17[17]; for (int i=0;i<17;++i) even17[i]=2*i;
        int seq17[17];  for (int i=0;i<17;++i) seq17[i]=i;
        run_cfg("UNHARDENED lane (2,0)", 1, l_20, even17, 17, 5);
        run_cfg("MAGIC LANE (3,1) adv",  1, l_31, l31_bits, 17, 5);
        run_cfg("MAGIC LANE (3,1) d=16", 1, l_31, l31_bits, 16, 4);
        run_cfg("dup2 (0,0)+(1,0)",      2, l_d2, seq17, 17, 5);
        run_cfg("dup2 (0,0)+(1,0) 4r",   2, l_d2, seq17, 16, 4);
        run_cfg("dup2 (0,0)+(1,0) 4r",   2, l_d2, seq17, 17, 4);
        run_cfg("dup3 (0,0)+(1,0)+(2,0)",3, l_d3, seq17, 17, 5);
        run_cfg("dup3 (0,0)+(1,0)+(2,0)",3, l_d3, seq17, 16, 4);
        run_cfg("dup3 (0,0)+(1,0)+(2,0)",3, l_d3, seq17, 17, 4);
        printf("\n");
    }

    // MiniSHAKE128 (f[800]): compact 8B (58-bit) non-co-column (0,0)+(1,0) at 5r (d=17) vs 4r (d=17)!
    uint32_t b8[25] = {0};
    for (int w = 0; w < 8; ++w) { rng = splitmix64(rng); b8[5+w] = (uint32_t)rng; }
    b8[13] = 0x1fu; b8[16] = 0x80000000u;
    for (int nr : {4, 5}) {
        uint32_t s[8] = {0}; uint64_t N = 1ULL << 17;
        #pragma omp parallel
        {
            uint32_t ls[8]={0}, A[25];
            #pragma omp for schedule(static)
            for (uint64_t m = 0; m < N; ++m) {
                memcpy(A, b8, sizeof(A));
                // 9 bits in (0,0) + 8 bits in (1,0) = 17 bits in 8B non-co-column tweak!
                A[0] ^= (uint32_t)(m & 0x1ffu);
                A[1] ^= (uint32_t)((m >> 9) & 0xffu);
                keccak800(A, 12, nr);
                for (int i=0;i<8;++i) ls[i]^=A[i];
            }
            #pragma omp critical
            for (int i=0;i<8;++i) s[i]^=ls[i];
        }
        printf("  [MiniSHAKE128  | 8B (0,0)+(1,0)        ] r=%d d=17: %3d / 256 zero bits\n", nr, zbits32(s));
    }
    return 0;
}
