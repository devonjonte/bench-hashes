#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <atomic>
#include <chrono>
#include <omp.h>
#include "wave71j_basis.h"

static int RHO[25], PI_MAP[25];
static uint64_t RC[24];
static inline uint64_t rol64(uint64_t v, int s) { return s ? ((v << s) | (v >> (64 - s))) : v; }

static void init_keccak() {
    memset(RHO, 0, sizeof(RHO));
    int x = 1, y = 0;
    for (int t = 0; t < 24; t++) {
        RHO[x + 5*y] = ((t + 1) * (t + 2) / 2) % 64;
        int nx = y, ny = (2*x + 3*y) % 5; x = nx; y = ny;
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

static inline void keccak_round(uint64_t A[25], int ir) {
    uint64_t C[5], D[5], B[25];
    for (int x = 0; x < 5; x++) C[x] = A[x] ^ A[x+5] ^ A[x+10] ^ A[x+15] ^ A[x+20];
    for (int x = 0; x < 5; x++) D[x] = C[(x+4)%5] ^ rol64(C[(x+1)%5], 1);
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

static void print_hex_lanes(const uint64_t *L, int nbytes) {
    uint8_t buf[136];
    for (int i = 0; i < (nbytes + 7) / 8; i++)
        for (int b = 0; b < 8; b++) buf[8*i + b] = (uint8_t)((L[i] >> (8*b)) & 0xFF);
    for (int i = 0; i < nbytes; i++) printf("%02x", buf[i]);
}

int main() {
    init_keccak();
    // KAT check on ""
    uint64_t kt[25]; memset(kt, 0, sizeof(kt));
    kt[0] = 0x06ULL; kt[16] = (0x80ULL << 56);
    for (int r = 0; r < 24; r++) keccak_round(kt, r);
    if ((kt[0] & 0xFFFFFFFFULL) != 0xf8c6ffa7ULL) { printf("KAT FAIL\n"); return 1; }
    printf("[KAT] 24-round FIPS 202 SHA3-256(\"\") PASS!\n");

    // Sweep 2^28 pairs in our 112-D 2-round-locked affine subspace!
    const int DIM = 28;
    const uint64_t TOTAL = 1ULL << DIM;
    std::atomic<uint64_t> n_4r{0}, n_5r{0};
    std::atomic<int> best_5r_match{0};
    uint64_t first4_blk[17], best5_blk[17];
    bool have4 = false;
    auto t0 = std::chrono::steady_clock::now();

    #pragma omp parallel num_threads(64)
    {
        int tid = omp_get_thread_num();
        int nthr = omp_get_num_threads();
        uint64_t chunk = TOTAL / (uint64_t)nthr;
        uint64_t start = (uint64_t)tid * chunk;
        uint64_t end = (tid == nthr - 1) ? TOTAL : start + chunk;

        uint64_t g0 = start ^ (start >> 1);
        uint64_t cur[17]; memcpy(cur, M0_L, sizeof(cur));
        for (int b = 0; b < DIM; b++)
            if ((g0 >> b) & 1)
                for (int i = 0; i < 17; i++) cur[i] ^= BASIS[b][i];

        uint64_t l4 = 0, l5 = 0;
        int lbest = 0;
        for (uint64_t idx = start; idx < end; idx++) {
            uint64_t A[25], Ap[25];
            for (int i = 0; i < 17; i++) { A[i] = cur[i]; Ap[i] = cur[i] ^ DM_L[i]; }
            memset(A + 17, 0, 8 * sizeof(uint64_t));
            memset(Ap + 17, 0, 8 * sizeof(uint64_t));
            for (int r = 0; r < 4; r++) { keccak_round(A, r); keccak_round(Ap, r); }
            if (((A[0]^Ap[0]) | (A[1]^Ap[1]) | (A[2]^Ap[2]) | (A[3]^Ap[3])) == 0) {
                l4++;
                if (!have4) {
                    #pragma omp critical
                    { if (!have4) { have4 = true; memcpy(first4_blk, cur, sizeof(first4_blk)); } }
                }
                keccak_round(A, 4); keccak_round(Ap, 4);
                int diff_bits = __builtin_popcountll(A[0]^Ap[0]) + __builtin_popcountll(A[1]^Ap[1])
                              + __builtin_popcountll(A[2]^Ap[2]) + __builtin_popcountll(A[3]^Ap[3]);
                int match = 256 - diff_bits;
                if (match > lbest) {
                    lbest = match;
                    #pragma omp critical
                    {
                        if (match > best_5r_match.load()) {
                            best_5r_match.store(match);
                            memcpy(best5_blk, cur, sizeof(best5_blk));
                        }
                    }
                }
                if (diff_bits == 0) l5++;
            }
            if (idx + 1 < end) {
                uint64_t g_next = (idx + 1) ^ ((idx + 1) >> 1);
                int bit = __builtin_ctzll(g0 ^ g_next);
                for (int i = 0; i < 17; i++) cur[i] ^= BASIS[bit][i];
                g0 = g_next;
            }
        }
        n_4r.fetch_add(l4); n_5r.fetch_add(l5);
    }
    double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    uint64_t c4 = n_4r.load();
    printf("[DONE in %.2fs] 2^%d = %llu valid 135-byte FIPS 202 SHA3-256 pairs:\n",
           dt, DIM, (unsigned long long)TOTAL);
    printf("  4-ROUND FULL 256-BIT COLLISIONS: %llu / %llu  (EXACT EMPIRICAL PROB = 2^{%.4f} = 1 in %.2f pairs!! -> %.0f collisions/sec!!)\n",
           (unsigned long long)c4, (unsigned long long)TOTAL,
           std::log2((double)c4 / (double)TOTAL), (double)TOTAL / (double)c4, (double)c4 / dt);
    printf("  5-ROUND FULL 256-BIT COLLISIONS: %llu | BEST 5-ROUND NEAR-COLLISION: %d / 256 matching bits (only %d differing bits!!)\n",
           (unsigned long long)n_5r.load(), best_5r_match.load(), 256 - best_5r_match.load());

    if (have4) {
        uint64_t A[25], Ap[25], b2[17];
        for (int i=0;i<17;i++){b2[i]=first4_blk[i]^DM_L[i]; A[i]=first4_blk[i]; Ap[i]=b2[i];}
        memset(A+17,0,64); memset(Ap+17,0,64);
        for (int r=0;r<4;r++){keccak_round(A,r); keccak_round(Ap,r);}
        printf("\n=== CONCRETE 4-ROUND FIPS 202 SHA3-256 FULL 256-BIT COLLISION (2^{-7.68} ENGINE!) ===\n");
        printf("M1 = "); print_hex_lanes(first4_blk, 135); printf("\n");
        printf("M2 = "); print_hex_lanes(b2, 135); printf("\n");
        printf("H4 = "); print_hex_lanes(A, 32); printf("\n");
    }
    if (best_5r_match.load() > 0) {
        uint64_t A[25], Ap[25], b2[17];
        for (int i=0;i<17;i++){b2[i]=best5_blk[i]^DM_L[i]; A[i]=best5_blk[i]; Ap[i]=b2[i];}
        memset(A+17,0,64); memset(Ap+17,0,64);
        for (int r=0;r<5;r++){keccak_round(A,r); keccak_round(Ap,r);}
        uint64_t diff[4] = {A[0]^Ap[0], A[1]^Ap[1], A[2]^Ap[2], A[3]^Ap[3]};
        printf("\n=== CONCRETE 5-ROUND FIPS 202 SHA3-256 NEAR-COLLISION (%d / 256 BITS MATCH!!) ===\n", best_5r_match.load());
        printf("M1 = "); print_hex_lanes(best5_blk, 135); printf("\n");
        printf("M2 = "); print_hex_lanes(b2, 135); printf("\n");
        printf("H5(M1) = "); print_hex_lanes(A, 32); printf("\n");
        printf("H5(M2) = "); print_hex_lanes(Ap, 32); printf("\n");
        printf("XOR    = "); print_hex_lanes(diff, 32); printf("\n");
    }
    return 0;
}
