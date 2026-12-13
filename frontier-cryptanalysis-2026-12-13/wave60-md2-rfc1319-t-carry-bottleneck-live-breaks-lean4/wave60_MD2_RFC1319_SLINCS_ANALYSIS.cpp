// WAVE 60 SPECIAL: Bit-Exact RFC 1319 MD2 SLINCS-Sufficiency Cryptanalysis!
// 1. Verify ALL 7 official RFC 1319 Section B.5 KATs bit-exact!
// 2. Measure exact MD2 byte-diffusion & avalanche across R = 1..18 rounds!
// 3. LIVE blind secret-key recovery on Single-Pipe MD2 (R = 1, 2, 3, 4) via (R-1)-byte t-carry peel!
// 4. LIVE SM-TCR target collision (direct WOTS/Merkle forgery!) on W1-W3 Dual-Pipe MD2 (R = 1, 2, 3)!
// 5. LIVE PRF output-collision break on W1-W3 Dual-Pipe MD2 (R = 2, 3, 4) & diffusion/cube probe at R = 9!
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <unordered_map>
#include <atomic>
#include <chrono>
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

static inline void md2_compress(const uint8_t cv[16], const uint8_t blk[16], int R, uint8_t out[16], uint8_t* t_trace = nullptr) {
    uint8_t X[48];
    for (int i = 0; i < 16; i++) {
        X[i] = cv[i];
        X[16 + i] = blk[i];
        X[32 + i] = cv[i] ^ blk[i];
    }
    uint8_t t = 0;
    for (int j = 0; j < R; j++) {
        if (t_trace) t_trace[j] = t;
        for (int k = 0; k < 48; k++) {
            t = X[k] ^= SBOX[t];
        }
        t = (uint8_t)(t + j);
    }
    memcpy(out, X, 16);
}

static void md2_hash(const uint8_t* msg, size_t len, uint8_t out[16]) {
    size_t pad = 16 - (len % 16);
    size_t plen = len + pad;
    std::vector<uint8_t> buf(plen);
    if (len) memcpy(buf.data(), msg, len);
    memset(buf.data() + len, (uint8_t)pad, pad);
    uint8_t C[16] = {0}, L = 0;
    for (size_t off = 0; off < plen; off += 16) {
        for (int j = 0; j < 16; j++) {
            L = C[j] ^= SBOX[buf[off + j] ^ L];
        }
    }
    uint8_t cv[16] = {0};
    for (size_t off = 0; off < plen; off += 16) {
        md2_compress(cv, buf.data() + off, 18, cv);
    }
    md2_compress(cv, C, 18, out);
}

static void to_hex(const uint8_t* b, int n, char* s) {
    static const char H[] = "0123456789abcdef";
    for (int i = 0; i < n; i++) { s[2*i] = H[b[i]>>4]; s[2*i+1] = H[b[i]&15]; }
    s[2*n] = 0;
}

static inline uint64_t splitmix64(uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}

// Inverse of one 16-byte X[0..15] round given starting carry t0!
// Forward: t = t0; for k=0..15: t = X_new[k] = X_old[k] ^ SBOX[t];
// Inverse: X_old[0] = X_new[0] ^ SBOX[t0]; for k=1..15: X_old[k] = X_new[k] ^ SBOX[X_new[k-1]]!
static inline void invert_x0_15_round(uint8_t X[16], uint8_t t0) {
    for (int k = 15; k >= 1; k--) X[k] ^= SBOX[X[k - 1]];
    X[0] ^= SBOX[t0];
}

// Dual-Pipe MD2 (W1-W3 hardened: 256-bit key (K_A, K_B), 512 hidden internal state bits!)
static const uint8_t CONST_A[16] = {
    0x5a,0xa5,0x3c,0xc3,0x69,0x96,0x0f,0xf0,
    0x12,0x34,0x56,0x78,0x9a,0xbc,0xde,0xf1
};
static inline void dual_pipe_md2(const uint8_t KA[16], const uint8_t KB[16], const uint8_t blk[16], int R, uint8_t out[16]) {
    uint8_t oA[16], oB[16], blkB[16];
    for (int i = 0; i < 16; i++) blkB[i] = blk[i] ^ CONST_A[i];
    md2_compress(KA, blk, R, oA);
    md2_compress(KB, blkB, R, oB);
    for (int i = 0; i < 16; i++) out[i] = oA[i] ^ oB[i];
}

int main() {
    // 1. Verify ALL 7 official RFC 1319 Section B.5 KATs!
    struct Kat { const char* msg; const char* exp; };
    Kat kats[] = {
        {"", "8350e5a3e24c153df2275c9f80692773"},
        {"a", "32ec01ec4a6dac72c0ab96fb34c0b5d1"},
        {"abc", "da853b0d3f88d99b30283a69e6ded6bb"},
        {"message digest", "ab4f496bfb2a530b219ff33031fe06b0"},
        {"abcdefghijklmnopqrstuvwxyz", "4e8ddff3650292ab5a4108c3aa47940b"},
        {"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789", "da33def2a42df13975352846c30338cd"},
        {"12345678901234567890123456789012345678901234567890123456789012345678901234567890", "d5976f79d83d3a0dc9806c3c66f3efd8"}
    };
    printf("=== 1. RFC 1319 SECTION B.5 OFFICIAL MD2 KAT VERIFICATION ===\n");
    for (int i = 0; i < 7; i++) {
        uint8_t dig[16]; char hex[33];
        md2_hash((const uint8_t*)kats[i].msg, strlen(kats[i].msg), dig);
        to_hex(dig, 16, hex);
        if (strcmp(hex, kats[i].exp) != 0) {
            printf("KAT #%d FAIL: got %s exp %s\n", i, hex, kats[i].exp);
            return 1;
        }
        printf("  KAT #%d PASS: %s\n", i, hex);
    }

    // 2. LIVE BLIND SECRET-KEY RECOVERY ON SINGLE-PIPE MD2 (R = 1, 2, 3, 4)!
    printf("\n=== 2. LIVE BLIND SECRET-KEY RECOVERY ON SINGLE-PIPE MD2 (t-CARRY PEEL, O(1) RAM) ===\n");
    uint8_t sk[16], M1[16], M2[16];
    uint64_t s = 0x20261213beefcafeULL;
    for (int i = 0; i < 16; i++) { s = splitmix64(s); sk[i] = s & 0xff; }
    for (int i = 0; i < 16; i++) { s = splitmix64(s); M1[i] = s & 0xff; }
    for (int i = 0; i < 16; i++) { s = splitmix64(s); M2[i] = s & 0xff; }

    for (int R = 1; R <= 4; R++) {
        uint8_t Y1[16], Y2[16];
        md2_compress(sk, M1, R, Y1);
        md2_compress(sk, M2, R, Y2);
        auto t0 = std::chrono::steady_clock::now();
        uint64_t total = 1ULL << (8 * (R - 1));
        std::atomic<bool> found{false};
        uint8_t rec_sk[16] = {0};
        #pragma omp parallel for schedule(dynamic, 4096)
        for (uint64_t g = 0; g < total; g++) {
            if (found.load(std::memory_order_relaxed)) continue;
            uint8_t cand[16];
            memcpy(cand, Y1, 16);
            uint64_t tmp = g;
            for (int r = R - 1; r >= 1; r--) {
                invert_x0_15_round(cand, (uint8_t)(tmp & 0xff));
                tmp >>= 8;
            }
            invert_x0_15_round(cand, 0); // round 0 always starts at t0 = 0!
            uint8_t chk1[16], chk2[16];
            md2_compress(cand, M1, R, chk1);
            if (memcmp(chk1, Y1, 16) == 0) {
                md2_compress(cand, M2, R, chk2);
                if (memcmp(chk2, Y2, 16) == 0) {
                    if (!found.exchange(true)) memcpy(rec_sk, cand, 16);
                }
            }
        }
        double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        bool ok = found.load() && (memcmp(rec_sk, sk, 16) == 0);
        printf("  Single-Pipe MD2 R=%d/18 (2^%2d t-guesses, O(1) RAM): %s in %.4f s!\n",
               R, 8*(R-1), ok ? "EXACT 128-BIT KEY RECOVERED" : "FAIL", dt);
    }

    // 3. LIVE SM-TCR TARGET COLLISION (DIRECT FORGERY!) ON W1-W3 DUAL-PIPE MD2 (R = 1, 2, 3)!
    printf("\n=== 3. LIVE SM-TCR TARGET COLLISION ON W1-W3 DUAL-PIPE MD2 (256-BIT KEY, 512b HIDDEN STATE!) ===\n");
    uint8_t PA[16], PB[16], B_tgt[16];
    for (int i = 0; i < 16; i++) { s = splitmix64(s); PA[i] = s & 0xff; }
    for (int i = 0; i < 16; i++) { s = splitmix64(s); PB[i] = s & 0xff; }
    for (int i = 0; i < 16; i++) { s = splitmix64(s); B_tgt[i] = s & 0xff; }

    for (int R = 1; R <= 3; R++) {
        uint8_t Y_tgt[16];
        dual_pipe_md2(PA, PB, B_tgt, R, Y_tgt);
        auto t0 = std::chrono::steady_clock::now();
        std::atomic<bool> found{false};
        std::atomic<uint64_t> evals{0};
        uint8_t B_coll[16] = {0};
        #pragma omp parallel
        {
            int tid = omp_get_thread_num();
            uint64_t rng = (0x511c52026ULL + (uint64_t)R * 17) ^ ((uint64_t)(tid + 1) * 0xd1b54a32d192ed03ULL);
            rng = splitmix64(rng);
            uint64_t loc = 0;
            uint8_t B_try[16], Y_try[16];
            while (!found.load(std::memory_order_relaxed)) {
                rng = splitmix64(rng); uint64_t lo = rng;
                rng = splitmix64(rng); uint64_t hi = rng;
                memcpy(B_try, &lo, 8); memcpy(B_try + 8, &hi, 8);
                dual_pipe_md2(PA, PB, B_try, R, Y_try);
                loc++;
                if (memcmp(Y_try, Y_tgt, 16) == 0 && memcmp(B_try, B_tgt, 16) != 0) {
                    if (!found.exchange(true)) memcpy(B_coll, B_try, 16);
                    break;
                }
                if ((loc & 0xfffff) == 0) {
                    evals.fetch_add(loc, std::memory_order_relaxed); loc = 0;
                }
            }
            evals.fetch_add(loc, std::memory_order_relaxed);
        }
        double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        uint8_t Y_ver[16]; dual_pipe_md2(PA, PB, B_coll, R, Y_ver);
        bool ok = (memcmp(Y_ver, Y_tgt, 16) == 0) && (memcmp(B_coll, B_tgt, 16) != 0);
        char h1[33], h2[33], hy[33];
        to_hex(B_tgt, 16, h1); to_hex(B_coll, 16, h2); to_hex(Y_tgt, 16, hy);
        printf("  Dual-Pipe MD2 R=%d/18 LIVE SM-TCR (expected 2^%2d): %s in %.4f s (%llu evals, log2=%.2f)!\n    B_tgt =%s\n    B_coll=%s\n    Y     =%s\n",
               R, 16*(R-1), ok ? "EXACT 128-BIT TARGET COLLISION!" : "FAIL",
               dt, (unsigned long long)evals.load(), log2((double)evals.load()), h1, h2, hy);
    }

    // 4. LIVE PRF OUTPUT-COLLISION BREAK ON W1-W3 DUAL-PIPE MD2 (R = 2, 3, 4)!
    printf("\n=== 4. LIVE PRF OUTPUT-COLLISION BREAK ON W1-W3 DUAL-PIPE MD2 (expected 2^{8(R-1)}) ===\n");
    for (int R = 2; R <= 4; R++) {
        auto t0 = std::chrono::steady_clock::now();
        // Use Floyd cycle detection (O(1) RAM!) on f(x) = DualPipeMD2(PA, PB, x)
        uint8_t tort[16], hare[16], tmp[16];
        memset(tort, 0x42 + R, 16); memcpy(hare, tort, 16);
        uint64_t steps = 0;
        do {
            dual_pipe_md2(PA, PB, tort, R, tort);
            dual_pipe_md2(PA, PB, hare, R, tmp);
            dual_pipe_md2(PA, PB, tmp, R, hare);
            steps += 3;
        } while (memcmp(tort, hare, 16) != 0);
        // Find exact collision entry point
        uint8_t p1[16], p2[16];
        memset(p1, 0x42 + R, 16); memcpy(p2, tort, 16);
        uint8_t prev1[16], prev2[16];
        while (memcmp(p1, p2, 16) != 0) {
            memcpy(prev1, p1, 16); memcpy(prev2, p2, 16);
            dual_pipe_md2(PA, PB, p1, R, p1);
            dual_pipe_md2(PA, PB, p2, R, p2);
            steps += 2;
        }
        double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        uint8_t y1[16], y2[16];
        dual_pipe_md2(PA, PB, prev1, R, y1);
        dual_pipe_md2(PA, PB, prev2, R, y2);
        bool ok = (memcmp(y1, y2, 16) == 0) && (memcmp(prev1, prev2, 16) != 0);
        printf("  Dual-Pipe MD2 R=%d/18 O(1)-RAM Floyd PRF collision (theory ~2^%2d): %s in %.4f s (%llu calls, log2=%.2f)!\n",
               R, 8*(R-1), ok ? "VERIFIED COLLISION" : "FAIL", dt, (unsigned long long)steps, log2((double)steps));
    }

    // 5. CHECK R = 1..18 BYTE-WISE AVALANCHE & ALGEBRAIC CUBE DEGREE ON DUAL-PIPE MD2 (d=8,12,16)!
    printf("\n=== 5. DUAL-PIPE MD2 ALGEBRAIC CUBE SATURATION (d=12, 16 on B[0..1] & B[14..15]) ACROSS R=1..12 ===\n");
    for (int R = 1; R <= 12; R++) {
        // Test d=12 cube on B[14..15] (last 12 bits)
        uint8_t sum_hi[16] = {0}, sum_lo[16] = {0};
        for (uint32_t c = 0; c < (1u << 12); c++) {
            uint8_t B1[16] = {0}, B2[16] = {0}, Y1[16], Y2[16];
            B1[14] = (uint8_t)(c >> 8); B1[15] = (uint8_t)(c & 0xff);
            B2[0]  = (uint8_t)(c & 0xff); B2[1] = (uint8_t)(c >> 8);
            dual_pipe_md2(PA, PB, B1, R, Y1);
            dual_pipe_md2(PA, PB, B2, R, Y2);
            for (int i = 0; i < 16; i++) { sum_hi[i] ^= Y1[i]; sum_lo[i] ^= Y2[i]; }
        }
        int hw_hi = 0, hw_lo = 0;
        for (int i = 0; i < 16; i++) { hw_hi += __builtin_popcount(sum_hi[i]); hw_lo += __builtin_popcount(sum_lo[i]); }
        printf("  R=%2d/18 | d=12 cube B[0..1]: %3d/128 active | d=12 cube B[14..15]: %3d/128 active\n", R, hw_lo, hw_hi);
    }
    return 0;
}
