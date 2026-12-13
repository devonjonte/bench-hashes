// Wave 60B: Probe R = 1..12 Dual-Pipe MD2 for:
// 1. Exact byte-carry uniformity & collision rate (testing if R=9 carries have any bias/non-uniformity!)
// 2. Single-byte B[15] differential & linear bias on Dual-Pipe MD2 at R = 1..10 (N = 2^22 pairs!)
// 3. Single-pipe R=5 blind 128-bit secret-key recovery? Wait: R=5 is 2^32 (~4B), let's time 1M to check, and run exact R=1..4!
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <omp.h>

static const uint8_t SBOX[256] = {
  41, 46, 67, 201, 162, 216, 124, 1, 61, 54, 84, 161, 236, 240, 6,
  19, 98, 167, 5, 243, 192, 199, 115, 140, 152, 147, 43, 217, 188,
  76, 130, 202, 30, 155, 87, 60, 253, 212, 224, 22, 103, 66, 111, 24,
  138, 23, 229, 18, 190, 78, 196, 214, 218, 158, 222, 73, 160, 251,
  245, 142, 187, 47, 238, 122, 169, 104, 121, 145, 21, 178, 7, 63,
  148, 194, 16, 137, 11, 34, 95, 33, 128, 127, 93, 154, 90, 144, 50,
  39, 53, 62, 204, 231, 191, 247, 151, 3, 255, 25, 48, 179, 72, 165,
  181, 209, 215, 94, 146, 42, 172, 86, 170, 198, 79, 184, 56, 210,
  150, 164, 125, 182, 118, 252, 107, 226, 156, 116, 4, 241, 69, 157,
  112, 89, 100, 113, 135, 32, 134, 91, 207, 101, 230, 45, 168, 2, 27,
  96, 37, 173, 174, 176, 185, 246, 28, 70, 97, 105, 52, 64, 126, 15,
  85, 71, 163, 35, 221, 81, 175, 58, 195, 92, 249, 206, 186, 197,
  234, 38, 44, 83, 13, 110, 133, 40, 132, 9, 211, 223, 205, 244, 65,
  129, 77, 82, 106, 220, 55, 200, 108, 193, 171, 250, 36, 225, 123,
  8, 12, 189, 177, 74, 120, 136, 149, 139, 227, 99, 232, 109, 233,
  203, 213, 254, 59, 0, 29, 57, 242, 239, 183, 14, 102, 88, 208, 228,
  166, 119, 114, 248, 235, 117, 75, 10, 49, 68, 80, 180, 143, 237,
  31, 26, 219, 153, 141, 51, 159, 17, 131, 20
};
static const uint8_t CONST_A[16] = {
    0x5a,0xa5,0x3c,0xc3,0x69,0x96,0x0f,0xf0,
    0x12,0x34,0x56,0x78,0x9a,0xbc,0xde,0xf1
};
static inline uint64_t splitmix64(uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}
static inline void md2_compress(const uint8_t cv[16], const uint8_t blk[16], int R, uint8_t out[16]) {
    uint8_t X[48];
    for (int i = 0; i < 16; i++) { X[i]=cv[i]; X[16+i]=blk[i]; X[32+i]=cv[i]^blk[i]; }
    uint8_t t = 0;
    for (int j = 0; j < R; j++) {
        for (int k = 0; k < 48; k++) t = X[k] ^= SBOX[t];
        t = (uint8_t)(t + j);
    }
    memcpy(out, X, 16);
}
static inline void dual_pipe_md2(const uint8_t KA[16], const uint8_t KB[16], const uint8_t blk[16], int R, uint8_t out[16]) {
    uint8_t oA[16], oB[16], blkB[16];
    for (int i = 0; i < 16; i++) blkB[i] = blk[i] ^ CONST_A[i];
    md2_compress(KA, blk, R, oA);
    md2_compress(KB, blkB, R, oB);
    for (int i = 0; i < 16; i++) out[i] = oA[i] ^ oB[i];
}

int main() {
    uint8_t KA[16], KB[16];
    uint64_t s = 0xdeadbeef20261213ULL;
    for (int i = 0; i < 16; i++) { s = splitmix64(s); KA[i] = s & 0xff; }
    for (int i = 0; i < 16; i++) { s = splitmix64(s); KB[i] = s & 0xff; }

    // 1. Differential-linear bias scan on Dual-Pipe MD2 for R = 2..11 (ΔB[15]=0x01 and ΔB[0]=0x01, N=2^22 pairs!)
    printf("=== 1. DUAL-PIPE MD2 DIFFERENTIAL-LINEAR SCAN (N=2^22 pairs, ΔB[15]=0x01 & ΔB[0]=0x01, 128 out bits) ===\n");
    const uint64_t N = 1ULL << 22;
    for (int R = 2; R <= 11; R++) {
        int64_t cnt_hi[128] = {0}, cnt_lo[128] = {0};
        #pragma omp parallel
        {
            int tid = omp_get_thread_num();
            int nt = omp_get_num_threads();
            uint64_t rng = (0x987654321ULL + R * 997) ^ ((uint64_t)(tid + 1) * 0xd1b54a32d192ed03ULL);
            rng = splitmix64(rng);
            int64_t lhi[128] = {0}, llo[128] = {0};
            uint64_t per = N / nt;
            for (uint64_t i = 0; i < per; i++) {
                uint8_t B[16], B1[16], B2[16], Y0[16], Y1[16], Y2[16];
                rng = splitmix64(rng); memcpy(B, &rng, 8);
                rng = splitmix64(rng); memcpy(B + 8, &rng, 8);
                memcpy(B1, B, 16); B1[15] ^= 1;
                memcpy(B2, B, 16); B2[0]  ^= 1;
                dual_pipe_md2(KA, KB, B, R, Y0);
                dual_pipe_md2(KA, KB, B1, R, Y1);
                dual_pipe_md2(KA, KB, B2, R, Y2);
                for (int b = 0; b < 16; b++) {
                    uint8_t d1 = Y0[b] ^ Y1[b], d2 = Y0[b] ^ Y2[b];
                    for (int k = 0; k < 8; k++) {
                        lhi[8*b+k] += ((d1 >> k) & 1) ? -1 : 1;
                        llo[8*b+k] += ((d2 >> k) & 1) ? -1 : 1;
                    }
                }
            }
            #pragma omp critical
            for (int j = 0; j < 128; j++) { cnt_hi[j] += lhi[j]; cnt_lo[j] += llo[j]; }
        }
        double max_z_hi = 0, max_z_lo = 0; int nh_hi = 0, nh_lo = 0;
        for (int j = 0; j < 128; j++) {
            double z1 = fabs((double)cnt_hi[j]) / sqrt((double)N);
            double z2 = fabs((double)cnt_lo[j]) / sqrt((double)N);
            if (z1 > max_z_hi) max_z_hi = z1;
            if (z2 > max_z_lo) max_z_lo = z2;
            if (z1 >= 6.0) nh_hi++;
            if (z2 >= 6.0) nh_lo++;
        }
        printf("  R=%2d/18 | ΔB[15]=1: max_z=%7.2fσ (%3d/128 >=6σ) | ΔB[0]=1: max_z=%7.2fσ (%3d/128 >=6σ)\n",
               R, max_z_hi, nh_hi, max_z_lo, nh_lo);
    }

    // 2. Check if B[15] differential can produce ZERO difference in t_1^(A) AND t_1^(B) simultaneously!
    // Wait: if B[15] flips ONLY B[15], then X_0[31] flips and X_0[47] flips!
    // For X_1[47] to NOT change (Δt_1 == 0!), we need S[X_1[30]] unchanged -> X_1[31] changes by Δ -> propagates across X_1[32..47]!!
    // Check collision rate of t_1^(A) and t_1^(B) when flipping B[15] vs random!
    uint64_t t1_eq_A = 0, t1_eq_both = 0;
    for (uint64_t i = 0; i < (1ULL << 20); i++) {
        uint8_t B[16], B1[16];
        s = splitmix64(s); memcpy(B, &s, 8); s = splitmix64(s); memcpy(B+8, &s, 8);
        memcpy(B1, B, 16); B1[15] ^= 1;
        // check t_1 directly:
        auto get_t1 = [](const uint8_t cv[16], const uint8_t blk[16]) -> uint8_t {
            uint8_t X[48];
            for (int j=0;j<16;j++){X[j]=cv[j];X[16+j]=blk[j];X[32+j]=cv[j]^blk[j];}
            uint8_t t=0; for(int k=0;k<48;k++) t=X[k]^=SBOX[t]; return t;
        };
        uint8_t BA[16], B1A[16];
        for (int j=0;j<16;j++){BA[j]=B[j]^CONST_A[j]; B1A[j]=B1[j]^CONST_A[j];}
        bool eqA = (get_t1(KA, B) == get_t1(KA, B1));
        bool eqB = (get_t1(KB, BA) == get_t1(KB, B1A));
        if (eqA) t1_eq_A++;
        if (eqA && eqB) t1_eq_both++;
    }
    printf("\n=== 2. SINGLE-BYTE ΔB[15]=1 CARRY-CANCEL RATE (N=2^20) ===\n");
    printf("  P(Δt_1^A == 0) = %.6f (expected 1/256 = 0.003906) | P(both == 0) = %.6f (expected 1/65536 = 0.000015)\n",
           (double)t1_eq_A / (1<<20), (double)t1_eq_both / (1<<20));
    return 0;
}
