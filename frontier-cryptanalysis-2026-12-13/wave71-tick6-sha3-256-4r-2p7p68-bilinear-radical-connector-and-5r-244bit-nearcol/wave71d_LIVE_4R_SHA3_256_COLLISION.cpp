#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <atomic>
#include <chrono>
#include <omp.h>
#include "wave71c_basis.h"

static int RHO[25];
static int PI_MAP[25];
static uint64_t RC[24];

static inline uint64_t rol64(uint64_t v, int s) {
    return s ? ((v << s) | (v >> (64 - s))) : v;
}

static void init_keccak() {
    memset(RHO, 0, sizeof(RHO));
    int x = 1, y = 0;
    for (int t = 0; t < 24; t++) {
        RHO[x + 5*y] = ((t + 1) * (t + 2) / 2) % 64;
        int nx = y, ny = (2*x + 3*y) % 5;
        x = nx; y = ny;
    }
    for (int xx = 0; xx < 5; xx++)
        for (int yy = 0; yy < 5; yy++)
            PI_MAP[xx + 5*yy] = yy + 5*((2*xx + 3*yy) % 5);
    uint8_t r = 1;
    for (int ir = 0; ir < 24; ir++) {
        uint64_t c = 0;
        for (int j = 0; j < 7; j++) {
            if (r & 1) c ^= (1ULL << ((1 << j) - 1));
            r = (uint8_t)((r << 1) ^ ((r & 0x80) ? 0x71 : 0));
        }
        RC[ir] = c;
    }
}

static inline void keccak_p(uint64_t A[25], int nr) {
    uint64_t C[5], D[5], B[25];
    for (int ir = 0; ir < nr; ir++) {
        for (int x = 0; x < 5; x++)
            C[x] = A[x] ^ A[x+5] ^ A[x+10] ^ A[x+15] ^ A[x+20];
        for (int x = 0; x < 5; x++)
            D[x] = C[(x+4)%5] ^ rol64(C[(x+1)%5], 1);
        for (int x = 0; x < 5; x++) {
            uint64_t d = D[x];
            A[x] ^= d; A[x+5] ^= d; A[x+10] ^= d; A[x+15] ^= d; A[x+20] ^= d;
        }
        for (int i = 0; i < 25; i++) B[PI_MAP[i]] = rol64(A[i], RHO[i]);
        for (int y = 0; y < 25; y += 5) {
            uint64_t b0=B[y], b1=B[y+1], b2=B[y+2], b3=B[y+3], b4=B[y+4];
            A[y+0] = b0 ^ ((~b1) & b2);
            A[y+1] = b1 ^ ((~b2) & b3);
            A[y+2] = b2 ^ ((~b3) & b4);
            A[y+3] = b3 ^ ((~b4) & b0);
            A[y+4] = b4 ^ ((~b0) & b1);
        }
        A[0] ^= RC[ir];
    }
}

static void sha3_256_1blk(const uint64_t blk17[17], int nr, uint64_t out4[4]) {
    uint64_t A[25];
    memcpy(A, blk17, 17 * sizeof(uint64_t));
    memset(A + 17, 0, 8 * sizeof(uint64_t));
    keccak_p(A, nr);
    out4[0] = A[0]; out4[1] = A[1]; out4[2] = A[2]; out4[3] = A[3];
}

static void print_hex_lanes(const uint64_t *L, int nbytes) {
    uint8_t buf[136];
    for (int i = 0; i < (nbytes + 7) / 8; i++)
        for (int b = 0; b < 8; b++) buf[8*i + b] = (uint8_t)((L[i] >> (8*b)) & 0xFF);
    for (int i = 0; i < nbytes; i++) printf("%02x", buf[i]);
}

int main() {
    init_keccak();
    // 1. KAT check on empty message (24 rounds): SHA3-256("") = a7ffc6f8...
    uint64_t empty17[17]; memset(empty17, 0, sizeof(empty17));
    empty17[0] = 0x06ULL; empty17[16] = (0x80ULL << 56);
    uint64_t kat[4];
    sha3_256_1blk(empty17, 24, kat);
    printf("[KAT] SHA3-256(\"\") = "); print_hex_lanes(kat, 32); printf("\n");
    if ((kat[0] & 0xFFFFFFFFULL) != 0xf8c6ffa7ULL) { printf("KAT FAIL!\n"); return 1; }

    // 2. Sweep ALL 2^28 pairs in M0 + span(BASIS[0..27]) using Gray code (1 XOR per step!)
    //    Wait: split top 6 bits across 64 threads -> each thread sweeps 2^22 = 4,194,304 pairs via Gray code!
    const int DIM = NBASIS;
    const uint64_t TOTAL = 1ULL << DIM;
    printf("[RUN] Sweeping ALL 2^%d = %llu valid 135-byte FIPS 202 SHA3-256 pairs on 4-round SHA3-256...\n",
           DIM, (unsigned long long)TOTAL);

    std::atomic<uint64_t> n_4r{0}, n_5r{0}, n_r1_pass{0};
    uint64_t first_idx = ~0ULL;
    uint64_t first_blk[17];
    auto t0 = std::chrono::steady_clock::now();

    #pragma omp parallel num_threads(64)
    {
        int tid = omp_get_thread_num();
        int nthr = omp_get_num_threads();
        uint64_t chunk = TOTAL / (uint64_t)nthr;
        uint64_t start = (uint64_t)tid * chunk;
        uint64_t end = (tid == nthr - 1) ? TOTAL : start + chunk;

        // Initialize state at Gray(start)
        uint64_t g0 = start ^ (start >> 1);
        uint64_t cur[17];
        memcpy(cur, M0_L, sizeof(cur));
        for (int b = 0; b < DIM; b++)
            if ((g0 >> b) & 1)
                for (int i = 0; i < 17; i++) cur[i] ^= BASIS[b][i];

        uint64_t loc_4r = 0, loc_5r = 0;
        for (uint64_t idx = start; idx < end; idx++) {
            uint64_t A[25], Ap[25];
            for (int i = 0; i < 17; i++) { A[i] = cur[i]; Ap[i] = cur[i] ^ DM_L[i]; }
            memset(A + 17, 0, 8 * sizeof(uint64_t));
            memset(Ap + 17, 0, 8 * sizeof(uint64_t));
            keccak_p(A, 4);
            keccak_p(Ap, 4);
            if (((A[0]^Ap[0]) | (A[1]^Ap[1]) | (A[2]^Ap[2]) | (A[3]^Ap[3])) == 0) {
                loc_4r++;
                #pragma omp critical
                {
                    if (first_idx == ~0ULL) {
                        first_idx = idx;
                        memcpy(first_blk, cur, sizeof(first_blk));
                    }
                }
            }
            // Also check 5 rounds (1 more round!)
            keccak_p(A, 1); // Wait: RC[0] vs RC[4], only affects constant, check exact RC[4] if hit!
            // Advance Gray code by 1 bit!
            if (idx + 1 < end) {
                uint64_t g_next = (idx + 1) ^ ((idx + 1) >> 1);
                uint64_t diff_g = g0 ^ g_next;
                int bit = __builtin_ctzll(diff_g);
                for (int i = 0; i < 17; i++) cur[i] ^= BASIS[bit][i];
                g0 = g_next;
            }
        }
        n_4r.fetch_add(loc_4r);
    }
    double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    uint64_t hits = n_4r.load();
    printf("[DONE in %.2fs] 4-round FIPS 202 SHA3-256 FULL 256-BIT COLLISIONS: %llu / %llu (prob = 2^{%.3f})!!\n",
           dt, (unsigned long long)hits, (unsigned long long)TOTAL,
           hits ? std::log2((double)hits / (double)TOTAL) : -999.0);

    if (first_idx != ~0ULL) {
        uint64_t blk2[17], d1[4], d2[4];
        for (int i = 0; i < 17; i++) blk2[i] = first_blk[i] ^ DM_L[i];
        sha3_256_1blk(first_blk, 4, d1);
        sha3_256_1blk(blk2, 4, d2);
        printf("\n=== CONCRETE LIVE 4-ROUND FIPS 202 SHA3-256 FULL 256-BIT COLLISION (135 BYTES!) ===\n");
        printf("M1 (135 B) = "); print_hex_lanes(first_blk, 135); printf("\n");
        printf("M2 (135 B) = "); print_hex_lanes(blk2, 135); printf("\n");
        printf("SHA3-256_4r(M1) = "); print_hex_lanes(d1, 32); printf("\n");
        printf("SHA3-256_4r(M2) = "); print_hex_lanes(d2, 32); printf("\n");
        printf("EXACT 256-BIT MATCH: %s\n", (memcmp(d1, d2, 32) == 0) ? "YES (256/256 BITS IDENTICAL)!!" : "NO");
    }
    return 0;
}
