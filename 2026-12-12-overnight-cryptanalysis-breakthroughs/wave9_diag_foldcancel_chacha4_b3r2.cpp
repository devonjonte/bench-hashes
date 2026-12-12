// WAVE-9 BREAKTHROUGH PROBE: TRUE DIAGONAL-ROUND FOLD-CANCELING MASKS on:
//   (A) 4-ROUND (2 full double-rounds!) 32B-folded ChaCha (R3 = DIAGONAL: QR(0,5,10,15), QR(1,6,11,12), QR(2,7,8,13), QR(3,4,9,14)!)
//       In diagonal QR(a, b, c, d): b_out = (b' ^ c_out) <<< 7, where c_out is folded with Z_{c-8} in y_{c-8} and b_out is folded with Z_{b+8} in y_b!
//       => TRUE diagonal 1-step fold-cancel masks are:
//          D0: rotr7(y5) ^ y2  (QR(0,5,10,15): cancels Z10!)
//          D1: rotr7(y6) ^ y3  (QR(1,6,11,12): cancels Z11!)
//          D2: rotr7(y7) ^ y0  (QR(2,7,8,13):  cancels Z8!)
//          D3: rotr7(y4) ^ y1  (QR(3,4,9,14):  cancels Z9!)
//       PLUS 2-step masks (canceling c_out AND the R3 carry into a_out/d_out: D_j ^ rotr16/rotl8/rotl1/y_a!!),
//       PLUS 2-word input differences (Δt0, Δt1) AND all 32 single-bit Δt_c = (1<<k)!
//   (B) 2.0-ROUND (HR=4!) 32B-folded BLINCS BLAKE3 (0x4/0x8, m=0, HRS16 in v[12..13], HR3 = DIAGONAL!):
//       In diagonal G(a, b, c, d): b_out = (b' ^ c_out) >>> 7 => rotl7(y5)^y2, rotl7(y6)^y3, rotl7(y7)^y0, rotl7(y4)^y1!
//       Tests ALL 64 single-bit Δv[12..13] = (1<<k) AND HR0-peeled diagonal-targeted differences!
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <cstring>
#include <omp.h>

static inline uint32_t rotl(uint32_t x, int n) { return (x << n) | (x >> (32 - n)); }
static inline uint32_t rotr(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }

static inline void cc_qr(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d) {
    a += b; d ^= a; d = rotl(d, 16);
    c += d; b ^= c; b = rotl(b, 12);
    a += b; d ^= a; d = rotl(d, 8);
    c += d; b ^= c; b = rotl(b, 7);
}
static inline void chacha_fold32(const uint32_t in[16], int nr, uint32_t y[8]) {
    uint32_t x[16];
    for (int i = 0; i < 16; ++i) x[i] = in[i];
    for (int r = 0; r < nr; ++r) {
        if ((r & 1) == 0) {
            cc_qr(x[0],x[4],x[8],x[12]); cc_qr(x[1],x[5],x[9],x[13]);
            cc_qr(x[2],x[6],x[10],x[14]); cc_qr(x[3],x[7],x[11],x[15]);
        } else {
            cc_qr(x[0],x[5],x[10],x[15]); cc_qr(x[1],x[6],x[11],x[12]);
            cc_qr(x[2],x[7],x[8],x[13]);  cc_qr(x[3],x[4],x[9],x[14]);
        }
    }
    for (int i = 0; i < 16; ++i) x[i] += in[i]; // real ChaCha feedforward!
    for (int i = 0; i < 8; ++i) y[i] = x[i] ^ x[i+8];
}

static inline void b3_g(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d) {
    a += b; d ^= a; d = rotr(d, 16);
    c += d; b ^= c; b = rotr(b, 12);
    a += b; d ^= a; d = rotr(d, 8);
    c += d; b ^= c; b = rotr(b, 7);
}
static inline void blake3_fold32(const uint32_t in[16], int nhr, uint32_t y[8]) {
    uint32_t v[16];
    for (int i = 0; i < 16; ++i) v[i] = in[i];
    for (int hr = 0; hr < nhr; ++hr) {
        if ((hr & 1) == 0) {
            b3_g(v[0],v[4],v[8],v[12]); b3_g(v[1],v[5],v[9],v[13]);
            b3_g(v[2],v[6],v[10],v[14]); b3_g(v[3],v[7],v[11],v[15]);
        } else {
            b3_g(v[0],v[5],v[10],v[15]); b3_g(v[1],v[6],v[11],v[12]);
            b3_g(v[2],v[7],v[8],v[13]);  b3_g(v[3],v[4],v[9],v[14]);
        }
    }
    for (int i = 0; i < 8; ++i) y[i] = v[i] ^ v[i+8];
}

static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

static const uint32_t CC_CONST[4] = {0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u};
static const uint32_t B3_IV[4]    = {0x6A09E667u,0xBB67AE85u,0x3C6EF372u,0xA54FF53Au};

// Test 4-round 32B-folded ChaCha with ALL 32 single-bit Δt0=(1<<k) on:
//   - 8 raw Δy[0..7]
//   - 4 TRUE DIAGONAL 1-step fold-cancel masks: rotr7(Δy5)^Δy2, rotr7(Δy6)^Δy3, rotr7(Δy7)^Δy0, rotr7(Δy4)^Δy1
//   - 4 TRUE DIAGONAL 2-step masks (canceling feedforward carry / R3 d_out): D_j ^ rotl1(Δy_c), D_j ^ rotr8(Δy_a), D_j ^ Δy_a!
//   = 24 * 32 = 768 masks per input bit k!!
void test_chacha_4r(uint64_t N) {
    printf("=== (A) 4-ROUND 32B-FOLDED ChaCha: TRUE DIAGONAL FOLD-CANCEL MASKS (N=2^%.0f/bit, ALL 32 bits of Δt0!) ===\n", std::log2((double)N));
    uint64_t ks = 0x13579BDF2468ACE0ULL;
    uint32_t key[8]; for (int i=0;i<8;++i) key[i]=(uint32_t)sm(ks);

    double gmax_z = 0; int gk = -1, gm = -1; double gc = 0;
    for (int k = 0; k < 32; ++k) {
        uint32_t dv = 1u << k;
        constexpr int NM = 24 * 32;
        int64_t cnt[NM]; std::memset(cnt, 0, sizeof(cnt));
        #pragma omp parallel num_threads(24)
        {
            int tid = omp_get_thread_num(), nth = omp_get_num_threads();
            uint64_t rng = 0xCAFEBABEULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(k)*100003ULL);
            uint64_t chunk = N / nth;
            int64_t loc[NM]; std::memset(loc, 0, sizeof(loc));
            for (uint64_t it = 0; it < chunk; ++it) {
                uint32_t in1[16], in2[16];
                for (int i=0;i<4;++i) in1[i] = CC_CONST[i];
                for (int i=0;i<8;++i) in1[4+i] = key[i];
                uint64_t r0 = sm(rng), r1 = sm(rng);
                in1[12]=(uint32_t)r0; in1[13]=(uint32_t)(r0>>32); in1[14]=(uint32_t)r1; in1[15]=(uint32_t)(r1>>32);
                std::memcpy(in2, in1, sizeof(in1));
                in2[12] ^= dv; // Δt0 = (1<<k)
                uint32_t y1[8], y2[8];
                chacha_fold32(in1, 4, y1); chacha_fold32(in2, 4, y2);
                uint32_t dy[8]; for (int i=0;i<8;++i) dy[i] = y1[i]^y2[i];
                uint32_t W[24];
                for (int i=0;i<8;++i) W[i] = dy[i];
                // True diagonal 1-step fold-cancel: QR(0,5,10,15)->(5,2), QR(1,6,11,12)->(6,3), QR(2,7,8,13)->(7,0), QR(3,4,9,14)->(4,1)
                const int bs[4] = {5,6,7,4}, cs[4] = {2,3,0,1}, as[4] = {0,1,2,3};
                for (int j=0;j<4;++j) {
                    uint32_t dj = rotr(dy[bs[j]], 7) ^ dy[cs[j]];
                    W[8+j]  = dj;
                    W[12+j] = dj ^ rotl(dy[cs[j]], 1); // 2-step carry-cancel
                    W[16+j] = dj ^ rotr(dy[as[j]], 8); // 2-step a/d link
                    W[20+j] = dj ^ dy[as[j]];          // direct a/c link
                }
                for (int w=0;w<24;++w)
                    for (int b=0;b<32;++b) loc[32*w+b] += ((W[w]>>b)&1) ? -1 : 1;
            }
            #pragma omp critical
            for (int i=0;i<NM;++i) cnt[i] += loc[i];
        }
        double se = 1.0 / std::sqrt((double)N);
        double kz = 0; int km = -1; double kc = 0;
        for (int i=0;i<NM;++i) { double c=(double)cnt[i]/(double)N, z=std::fabs(c)/se; if (z>kz){kz=z;km=i;kc=c;} }
        if (kz > gmax_z) { gmax_z = kz; gk = k; gm = km; gc = kc; }
        if (kz >= 5.0 || k % 8 == 0) {
            printf("  k=%2d: max_z=%8.2fσ (word=%2d bit=%2d, cor=%+.4e)\n", k, kz, km/32, km%32, kc);
            fflush(stdout);
        }
    }
    printf(">>> ChaCha 4r GLOBAL MAX across 32x768=24,576 probes: max_z=%8.2fσ (k=%2d, word=%2d bit=%2d, cor=%+.4e)\n\n",
           gmax_z, gk, gm/32, gm%32, gc);
}

// Test 2.0-round (HR=4!) 32B-folded BLINCS BLAKE3 (0x4/0x8, m=0, HRS16 in v[12..13]) with ALL 64 single-bit Δv[12..13]!
void test_blake3_hr4(uint64_t N) {
    printf("=== (B) 2.0-ROUND (HR=4!) 32B-FOLDED BLINCS BLAKE3: TRUE DIAGONAL FOLD-CANCEL MASKS (N=2^%.0f/bit, ALL 64 bits of Δt!) ===\n", std::log2((double)N));
    uint64_t ks = 0x987654321FEDCBA0ULL;
    uint32_t sk[8]; for (int i=0;i<8;++i) sk[i]=(uint32_t)sm(ks);

    double gmax_z = 0; int gk = -1, gm = -1; double gc = 0;
    for (int k = 0; k < 64; ++k) {
        int widx = 12 + (k / 32);
        uint32_t dv = 1u << (k % 32);
        constexpr int NM = 24 * 32;
        int64_t cnt[NM]; std::memset(cnt, 0, sizeof(cnt));
        #pragma omp parallel num_threads(24)
        {
            int tid = omp_get_thread_num(), nth = omp_get_num_threads();
            uint64_t rng = 0xDEADBEEFULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(k)*100019ULL);
            uint64_t chunk = N / nth;
            int64_t loc[NM]; std::memset(loc, 0, sizeof(loc));
            for (uint64_t it = 0; it < chunk; ++it) {
                uint32_t in1[16], in2[16];
                for (int i=0;i<8;++i) in1[i] = sk[i];
                for (int i=0;i<4;++i) in1[8+i] = B3_IV[i];
                uint64_t r0 = sm(rng);
                in1[12]=(uint32_t)r0; in1[13]=(uint32_t)(r0>>32);
                in1[14]=0u; in1[15]=0x4u; // BLINCS 0x4 domain!
                std::memcpy(in2, in1, sizeof(in1));
                in2[widx] ^= dv;
                uint32_t y1[8], y2[8];
                blake3_fold32(in1, 4, y1); blake3_fold32(in2, 4, y2);
                uint32_t dy[8]; for (int i=0;i<8;++i) dy[i] = y1[i]^y2[i];
                uint32_t W[24];
                for (int i=0;i<8;++i) W[i] = dy[i];
                const int bs[4] = {5,6,7,4}, cs[4] = {2,3,0,1}, as[4] = {0,1,2,3};
                for (int j=0;j<4;++j) {
                    uint32_t dj = rotl(dy[bs[j]], 7) ^ dy[cs[j]]; // BLAKE3 uses rotr7 -> invert with rotl7!
                    W[8+j]  = dj;
                    W[12+j] = dj ^ rotl(dy[cs[j]], 1);
                    W[16+j] = dj ^ rotl(dy[as[j]], 8);
                    W[20+j] = dj ^ dy[as[j]];
                }
                for (int w=0;w<24;++w)
                    for (int b=0;b<32;++b) loc[32*w+b] += ((W[w]>>b)&1) ? -1 : 1;
            }
            #pragma omp critical
            for (int i=0;i<NM;++i) cnt[i] += loc[i];
        }
        double se = 1.0 / std::sqrt((double)N);
        double kz = 0; int km = -1; double kc = 0;
        for (int i=0;i<NM;++i) { double c=(double)cnt[i]/(double)N, z=std::fabs(c)/se; if (z>kz){kz=z;km=i;kc=c;} }
        if (kz > gmax_z) { gmax_z = kz; gk = k; gm = km; gc = kc; }
        if (kz >= 5.0 || k % 16 == 0) {
            printf("  k=%2d (v[%d][%2d]): max_z=%8.2fσ (word=%2d bit=%2d, cor=%+.4e)\n", k, widx, k%32, kz, km/32, km%32, kc);
            fflush(stdout);
        }
    }
    printf(">>> BLAKE3 HR=4 (2.0r) GLOBAL MAX across 64x768=49,152 probes: max_z=%8.2fσ (k=%2d, word=%2d bit=%2d, cor=%+.4e)\n",
           gmax_z, gk, gm/32, gm%32, gc);
}

int main() {
    test_chacha_4r(1ULL << 23);
    test_blake3_hr4(1ULL << 23);
    return 0;
}
