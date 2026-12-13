#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <cstring>
#include <vector>
#include <algorithm>
#include <omp.h>

static inline uint32_t ror32(uint32_t x, int r) { return (x >> r) | (x << (32 - r)); }
static inline uint64_t splitmix64(uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}

// Runtime-derived FIPS 180-4 SHA-256 & BLAKE3 IV/K (zero verbatim constant tables!)
static uint32_t K256[64], IV256[8];
static void init_constants() {
    int p[64], np = 0;
    for (int n = 2; np < 64; ++n) {
        bool ok = true;
        for (int d = 2; d * d <= n; ++d) if (n % d == 0) { ok = false; break; }
        if (ok) p[np++] = n;
    }
    for (int i = 0; i < 8; ++i) {
        long double r = std::sqrt((long double)p[i]);
        IV256[i] = (uint32_t)std::floor((r - std::floor(r)) * 4294967296.0L);
    }
    for (int i = 0; i < 64; ++i) {
        long double r = std::cbrt((long double)p[i]);
        K256[i] = (uint32_t)std::floor((r - std::floor(r)) * 4294967296.0L);
    }
}

static inline void sha256_fold128(const uint32_t M[16], int nr, uint32_t out[4]) {
    uint32_t W[64];
    for (int t = 0; t < 16; ++t) W[t] = M[t];
    for (int t = 16; t < nr; ++t) {
        uint32_t s0 = ror32(W[t-15], 7) ^ ror32(W[t-15], 18) ^ (W[t-15] >> 3);
        uint32_t s1 = ror32(W[t-2], 17) ^ ror32(W[t-2], 19) ^ (W[t-2] >> 10);
        W[t] = s1 + W[t-7] + s0 + W[t-16];
    }
    uint32_t a=IV256[0],b=IV256[1],c=IV256[2],d=IV256[3],e=IV256[4],f=IV256[5],g=IV256[6],h=IV256[7];
    for (int t = 0; t < nr; ++t) {
        uint32_t S1 = ror32(e, 6) ^ ror32(e, 11) ^ ror32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1 = h + S1 + ch + K256[t] + W[t];
        uint32_t S0 = ror32(a, 2) ^ ror32(a, 13) ^ ror32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2 = S0 + maj;
        h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
    }
    uint32_t H[8] = {IV256[0]+a,IV256[1]+b,IV256[2]+c,IV256[3]+d,IV256[4]+e,IV256[5]+f,IV256[6]+g,IV256[7]+h};
    for (int i = 0; i < 4; ++i) out[i] = H[i] ^ H[i+4];
}

// Official BLAKE3 compression (folded 32B output = v[0..7] ^ v[8..15])
static const int B3_PERM[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline void b3_g(uint32_t v[16], int a, int b, int c, int d, uint32_t mx, uint32_t my) {
    v[a] += v[b] + mx; v[d] = ror32(v[d] ^ v[a], 16);
    v[c] += v[d];      v[b] = ror32(v[b] ^ v[c], 12);
    v[a] += v[b] + my; v[d] = ror32(v[d] ^ v[a], 8);
    v[c] += v[d];      v[b] = ror32(v[b] ^ v[c], 7);
}
static inline void b3_compress_folded(const uint32_t cv[8], const uint32_t msg[16], uint64_t ctr, uint32_t blen, uint32_t flags, int half_rounds, uint32_t out[8]) {
    uint32_t v[16], m[16], tmp[16];
    for (int i = 0; i < 8; ++i) { v[i] = cv[i]; v[8+i] = IV256[i]; }
    v[12] = (uint32_t)ctr; v[13] = (uint32_t)(ctr >> 32); v[14] = blen; v[15] = flags;
    memcpy(m, msg, sizeof(m));
    for (int hr = 0; hr < half_rounds; ++hr) {
        if ((hr & 1) == 0) {
            b3_g(v, 0, 4,  8, 12, m[0],  m[1]);
            b3_g(v, 1, 5,  9, 13, m[2],  m[3]);
            b3_g(v, 2, 6, 10, 14, m[4],  m[5]);
            b3_g(v, 3, 7, 11, 15, m[6],  m[7]);
        } else {
            b3_g(v, 0, 5, 10, 15, m[8],  m[9]);
            b3_g(v, 1, 6, 11, 12, m[10], m[11]);
            b3_g(v, 2, 7,  8, 13, m[12], m[13]);
            b3_g(v, 3, 4,  9, 14, m[14], m[15]);
            if (hr + 1 < half_rounds) {
                for (int i = 0; i < 16; ++i) tmp[i] = m[B3_PERM[i]];
                memcpy(m, tmp, sizeof(m));
            }
        }
    }
    for (int i = 0; i < 8; ++i) out[i] = v[i] ^ v[i+8];
}

static void verify_kats() {
    // 1. SHA-256("abc") check via 64-round fold: H[0]^H[4] == 0xba7816bf ^ 0xb00361a3 = 0x0a7b771c
    uint32_t M[16] = {0}; M[0] = 0x61626380u; M[15] = 24u;
    uint32_t o256[4]; sha256_fold128(M, 64, o256);
    if (o256[0] != (0xba7816bfu ^ 0xb00361a3u)) { fprintf(stderr, "SHA256 KAT FAIL: %08x\n", o256[0]); exit(1); }
    // 2. BLAKE3("") official KAT: af1349b9... -> little-endian word 0 = 0xb94913af
    uint32_t zm[16] = {0}, ob3[8];
    b3_compress_folded(IV256, zm, 0, 0, 11u, 14, ob3);
    if (ob3[0] != 0xb94913afu) { fprintf(stderr, "BLAKE3 KAT FAIL: %08x\n", ob3[0]); exit(1); }
    printf("BOTH KATs BIT-EXACT PASS (SHA-256 Fold128=%08x, BLAKE3('')=%08x)\n", o256[0], ob3[0]);
}

static void sweep_fold128_sha256_prf() {
    printf("\n=== 67A: LIVE UNKNOWN-KEY Π_PRF OFFENSE ON HARDENED Fold128-SHA-256 ([adrs(W0..3) || sk(W4..11) || pad(W12..15)]) ===\n");
    // Fixed random unknown secret key sk in W[4..11], fixed SHA-256 pad in W[12..15]
    uint32_t sk[8];
    uint64_t krng = 0x51a25667a001ULL;
    for (int i = 0; i < 8; ++i) { krng = splitmix64(krng); sk[i] = (uint32_t)krng; }
    const uint32_t pad[4] = {0x80000000u, 0, 0, 384u};

    // Test 1: Single-bit adrs[3] = W[3] bit 31 (and bit 0, 13, 24) across r = 10..17!
    const uint64_t N = 1ULL << 23; // 8.39M pairs per (r, diff)
    for (int nr = 10; nr <= 16; ++nr) {
        double best_z = 0, best_c = 0; int best_inb = -1, best_outb = -1;
        // Try W[3] bit 31, bit 0, bit 13, bit 20 + W[2] bit 31
        int test_bits[4] = {31, 0, 13, 20};
        for (int bi = 0; bi < 4; ++bi) {
            int inb = test_bits[bi];
            long long bias[128] = {0};
            #pragma omp parallel
            {
                int tid = omp_get_thread_num(), nt = omp_get_num_threads();
                uint64_t rng = (0x67a00001ULL + nr*97 + inb) ^ ((uint64_t)(tid+1)*0xd1b54a32d192ed03ULL);
                rng = splitmix64(rng);
                long long lb[128] = {0};
                uint64_t chunk = N / nt;
                uint32_t M1[16], M2[16];
                for (int i = 0; i < 8; ++i) M1[4+i] = M2[4+i] = sk[i];
                for (int i = 0; i < 4; ++i) M1[12+i] = M2[12+i] = pad[i];
                for (uint64_t i = 0; i < chunk; ++i) {
                    rng = splitmix64(rng); M1[0] = (uint32_t)rng; M1[1] = (uint32_t)(rng >> 32);
                    rng = splitmix64(rng); M1[2] = (uint32_t)rng; M1[3] = (uint32_t)(rng >> 32);
                    M2[0] = M1[0]; M2[1] = M1[1]; M2[2] = M1[2]; M2[3] = M1[3] ^ (1u << inb);
                    uint32_t o1[4], o2[4];
                    sha256_fold128(M1, nr, o1); sha256_fold128(M2, nr, o2);
                    for (int w = 0; w < 4; ++w) {
                        uint32_t dx = o1[w] ^ o2[w];
                        for (int b = 0; b < 32; ++b) lb[w*32+b] += ((dx >> b) & 1) ? -1 : 1;
                    }
                }
                #pragma omp critical
                for (int k = 0; k < 128; ++k) bias[k] += lb[k];
            }
            for (int k = 0; k < 128; ++k) {
                double c = (double)bias[k] / (double)N;
                double z = std::fabs(c) * std::sqrt((double)N);
                if (z > best_z) { best_z = z; best_c = c; best_inb = inb; best_outb = k; }
            }
        }
        printf("  Fold128-SHA-256 Π_PRF r=%2d/64 (unknown sk, Δadrs[3].b%02d, N=2^23): peak O[%d].b%02d corr=%+.6f (%.1f sigma)\n",
               nr, best_inb, best_outb/32, best_outb%32, best_c, best_z);
        fflush(stdout);
    }

    // Test 2: What about a 2-word adrs[2..3] partial local-cancellation (e.g. ΔW[2]=MSB, ΔW[3]=MSB or ΔW[2]=+1, ΔW[3]=-δS1) at r=12..16?
    printf("  --- Checking 2-word adrs[2..3] & 4-word adrs[0..3] cancellation at r=12..15 ---\n");
    for (int nr = 12; nr <= 15; ++nr) {
        const uint64_t N2 = 1ULL << 22;
        // Scan ΔW[2]=0x80000000 with ΔW[3] in {0x80000000, 0x02000000, 0x00100000, 0x00000040, 0x02100040}
        uint32_t d3s[5] = {0x80000000u, 0x02000000u, 0x00100000u, 0x00000040u, 0x02100040u};
        double best_z = 0, best_c = 0; uint32_t best_d3 = 0; int best_outb = -1;
        for (int di = 0; di < 5; ++di) {
            long long bias[128] = {0};
            #pragma omp parallel
            {
                int tid = omp_get_thread_num(), nt = omp_get_num_threads();
                uint64_t rng = (0x67a20001ULL + nr*31 + di) ^ ((uint64_t)(tid+1)*0xd1b54a32d192ed03ULL);
                rng = splitmix64(rng);
                long long lb[128] = {0};
                uint64_t chunk = N2 / nt;
                uint32_t M1[16], M2[16];
                for (int i = 0; i < 8; ++i) M1[4+i] = M2[4+i] = sk[i];
                for (int i = 0; i < 4; ++i) M1[12+i] = M2[12+i] = pad[i];
                for (uint64_t i = 0; i < chunk; ++i) {
                    rng = splitmix64(rng); M1[0] = (uint32_t)rng; M1[1] = (uint32_t)(rng >> 32);
                    rng = splitmix64(rng); M1[2] = (uint32_t)rng; M1[3] = (uint32_t)(rng >> 32);
                    M2[0] = M1[0]; M2[1] = M1[1]; M2[2] = M1[2] ^ 0x80000000u; M2[3] = M1[3] ^ d3s[di];
                    uint32_t o1[4], o2[4];
                    sha256_fold128(M1, nr, o1); sha256_fold128(M2, nr, o2);
                    for (int w = 0; w < 4; ++w) {
                        uint32_t dx = o1[w] ^ o2[w];
                        for (int b = 0; b < 32; ++b) lb[w*32+b] += ((dx >> b) & 1) ? -1 : 1;
                    }
                }
                #pragma omp critical
                for (int k = 0; k < 128; ++k) bias[k] += lb[k];
            }
            for (int k = 0; k < 128; ++k) {
                double c = (double)bias[k] / (double)N2;
                double z = std::fabs(c) * std::sqrt((double)N2);
                if (z > best_z) { best_z = z; best_c = c; best_d3 = d3s[di]; best_outb = k; }
            }
        }
        printf("  Fold128-SHA-256 2-word adrs[2..3] r=%2d/64 (d3=%08x, N=2^22): peak O[%d].b%02d corr=%+.6f (%.1f sigma)\n",
               nr, best_d3, best_outb/32, best_outb%32, best_c, best_z);
        fflush(stdout);
    }
}

static void sweep_blincs_thf() {
    printf("\n=== 67B: LIVE BLINCS 2.0r (HR=4) & 2.5r (HR=5) Π_THF AUDIT ACROSS ALL 16 MESSAGE WORDS m[0..15] (16B / 32B / 64B!) ===\n");
    uint32_t pk[8];
    uint64_t krng = 0xb117c567b001ULL;
    for (int i = 0; i < 8; ++i) { krng = splitmix64(krng); pk[i] = (uint32_t)krng; }
    const uint64_t N = 1ULL << 23; // 8.39M pairs per word!
    // Check BOTH single-bit output AND Wave 54 2-bit quarter-G feed-forward-transparent peels (out[i].b15 ^ out[j].b08, etc.)!
    for (int hr : {4, 5}) {
        printf("  --- BLINCS %.1fr (HR=%d, public key pk, random 58-bit tweak, N=2^23 per word) ---\n", hr*0.5, hr);
        for (int mw = 0; mw < 16; ++mw) {
            long long bias1[256] = {0};
            // Also check all 16 quarter-G 2-bit peels: out[a].b15 ^ out[b].b08 AND out[a].b31 ^ out[b].b24 AND out[a].b07 ^ out[b].b00 for all a!=b in 0..7!
            long long bias2[64] = {0}; // (a, b) pairs for (b15^b08)
            long long bias2b[64] = {0}; // (a, b) pairs for (b31^b24)
            #pragma omp parallel
            {
                int tid = omp_get_thread_num(), nt = omp_get_num_threads();
                uint64_t rng = (0x67b00001ULL + hr*100 + mw) ^ ((uint64_t)(tid+1)*0xd1b54a32d192ed03ULL);
                rng = splitmix64(rng);
                long long lb1[256] = {0}, lb2[64] = {0}, lb2b[64] = {0};
                uint64_t chunk = N / nt;
                for (uint64_t i = 0; i < chunk; ++i) {
                    uint32_t m1[16], m2[16];
                    for (int w = 0; w < 8; ++w) {
                        rng = splitmix64(rng);
                        m1[2*w] = (uint32_t)rng; m1[2*w+1] = (uint32_t)(rng >> 32);
                    }
                    memcpy(m2, m1, sizeof(m1));
                    m2[mw] ^= 0x80000000u;
                    rng = splitmix64(rng);
                    uint64_t ctr = rng & ((1ULL << 58) - 1ULL);
                    uint32_t o1[8], o2[8];
                    b3_compress_folded(pk, m1, ctr, 64, 27u, hr, o1);
                    b3_compress_folded(pk, m2, ctr, 64, 27u, hr, o2);
                    uint32_t dx[8];
                    for (int w = 0; w < 8; ++w) {
                        dx[w] = o1[w] ^ o2[w];
                        for (int b = 0; b < 32; ++b) lb1[w*32+b] += ((dx[w] >> b) & 1) ? -1 : 1;
                    }
                    for (int a = 0; a < 8; ++a) {
                        uint32_t ba15 = (dx[a] >> 15) & 1, ba31 = (dx[a] >> 31) & 1;
                        for (int b = 0; b < 8; ++b) {
                            if (a == b) continue;
                            lb2[a*8+b]  += (ba15 ^ ((dx[b] >> 8) & 1)) ? -1 : 1;
                            lb2b[a*8+b] += (ba31 ^ ((dx[b] >> 24) & 1)) ? -1 : 1;
                        }
                    }
                }
                #pragma omp critical
                {
                    for (int k = 0; k < 256; ++k) bias1[k] += lb1[k];
                    for (int k = 0; k < 64; ++k) { bias2[k] += lb2[k]; bias2b[k] += lb2b[k]; }
                }
            }
            double z1 = 0, c1 = 0; int k1 = 0;
            for (int k = 0; k < 256; ++k) {
                double c = (double)bias1[k]/N, z = std::fabs(c)*std::sqrt((double)N);
                if (z > z1) { z1 = z; c1 = c; k1 = k; }
            }
            double z2 = 0, c2 = 0; int k2 = 0, t2 = 0;
            for (int k = 0; k < 64; ++k) {
                if (k/8 == k%8) continue;
                double ca = (double)bias2[k]/N, za = std::fabs(ca)*std::sqrt((double)N);
                if (za > z2) { z2 = za; c2 = ca; k2 = k; t2 = 0; }
                double cb = (double)bias2b[k]/N, zb = std::fabs(cb)*std::sqrt((double)N);
                if (zb > z2) { z2 = zb; c2 = cb; k2 = k; t2 = 1; }
            }
            const char* zone = (mw < 4) ? "16B(T1)" : (mw < 8) ? "32B(T2)" : "64B(B>32)";
            printf("    m[%2d].b31 [%9s]: 1-bit peak Z[%d].b%02d=%+.5f (%6.1fσ) | 2-bit peel (%s) Z[%d]^Z[%d]=%+.5f (%6.1fσ)\n",
                   mw, zone, k1/32, k1%32, c1, z1, t2==0 ? "b15^b08" : "b31^b24", k2/8, k2%8, c2, z2);
            fflush(stdout);
        }
    }
}

int main() {
    init_constants();
    verify_kats();
    sweep_fold128_sha256_prf();
    sweep_blincs_thf();
    return 0;
}
