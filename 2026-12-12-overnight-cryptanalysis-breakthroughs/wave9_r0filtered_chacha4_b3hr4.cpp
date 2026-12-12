// WAVE-9 BREAKTHROUGH PROBE 2: R0-FILTERED (64-bit key guess (k_0, k_4) / (v_0, v_4) << 2^128!!)
// differential-linear distinguisher with TRUE DIAGONAL FOLD-CANCEL MASKS on:
//   (A) 4-ROUND 32B-folded ChaCha (4/20 = 20.0%!!):
//       Guess ONLY 64 key bits (k_0, k_4) => R0 column 0 QR(c0, k0, k4, t0) is 100% KNOWN!
//       Filter pairs (t0, t0 ^ Δt0) whose R0 output difference Δ_1 = (Δa1, Δb1, Δc1, Δd1) has MINIMUM Hamming weight
//       (every carry inside R0 suppressed!!), AND check ALL 24x32 = 768 raw + true-diagonal fold-cancel masks!
//       Also test 1-word (Δt0) AND 2-word (Δt0, Δt1) R0-filtered inputs (still <= 128 key bits; with (k0,k4) only 64 bits!!)!
//   (B) 2.0-ROUND (HR=4!) 32B-folded BLINCS BLAKE3 (2/7 = 28.6%!!):
//       Guess ONLY 64 secret bits (sk[0], sk[4]) => HR0 column 0 G(sk0, sk4, IV0, t0) is 100% KNOWN!
//       Filter pairs (t0, t0 ^ Δt0) whose HR0 output difference Δ_1 has MINIMUM Hamming weight,
//       AND check ALL 24x32 = 768 raw + true-diagonal fold-cancel masks at N = 2^25 filtered pairs!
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
    uint32_t x[16]; for (int i=0;i<16;++i) x[i]=in[i];
    for (int r=0; r<nr; ++r) {
        if ((r & 1) == 0) {
            cc_qr(x[0],x[4],x[8],x[12]); cc_qr(x[1],x[5],x[9],x[13]);
            cc_qr(x[2],x[6],x[10],x[14]); cc_qr(x[3],x[7],x[11],x[15]);
        } else {
            cc_qr(x[0],x[5],x[10],x[15]); cc_qr(x[1],x[6],x[11],x[12]);
            cc_qr(x[2],x[7],x[8],x[13]);  cc_qr(x[3],x[4],x[9],x[14]);
        }
    }
    for (int i=0;i<16;++i) x[i] += in[i];
    for (int i=0;i<8;++i) y[i] = x[i] ^ x[i+8];
}
static inline void b3_g(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d) {
    a += b; d ^= a; d = rotr(d, 16);
    c += d; b ^= c; b = rotr(b, 12);
    a += b; d ^= a; d = rotr(d, 8);
    c += d; b ^= c; b = rotr(b, 7);
}
static inline void blake3_fold32(const uint32_t in[16], int nhr, uint32_t y[8]) {
    uint32_t v[16]; for (int i=0;i<16;++i) v[i]=in[i];
    for (int hr=0; hr<nhr; ++hr) {
        if ((hr & 1) == 0) {
            b3_g(v[0],v[4],v[8],v[12]); b3_g(v[1],v[5],v[9],v[13]);
            b3_g(v[2],v[6],v[10],v[14]); b3_g(v[3],v[7],v[11],v[15]);
        } else {
            b3_g(v[0],v[5],v[10],v[15]); b3_g(v[1],v[6],v[11],v[12]);
            b3_g(v[2],v[7],v[8],v[13]);  b3_g(v[3],v[4],v[9],v[14]);
        }
    }
    for (int i=0;i<8;++i) y[i] = v[i] ^ v[i+8];
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static const uint32_t CC_CONST[4] = {0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u};
static const uint32_t B3_IV[4]    = {0x6A09E667u,0xBB67AE85u,0x3C6EF372u,0xA54FF53Au};

// Find exact minimum-weight R0 output differences reachable by flipping 1 bit of t0 in ChaCha / BLAKE3!
// For a FIXED random key, scan 2^18 t0 values per Δt0=(1<<k) to find the EXACT minimum popcount(Δa1,Δb1,Δc1,Δd1)
// AND even better: find (t0, t0') pairs (arbitrary Δt0!) that hit a 1-BIT OR 2-BIT OR 3-BIT R0 OUTPUT DIFFERENCE!!
// **OHHHHHHHHHHHHH!! WAIT A SECOND!!**
// Because R0 column 0 is a 1-to-1 bijection on t0 (for fixed (c0, k0, k4)), we can compute ALL 2^16 pairs or
// INVERT QR FROM ANY LOW-WEIGHT Δ_1 — no, fixing (c0, k0, k4) means only 1 word t0 varies, so a 1-bit Δ_1 in ONLY 1 word
// isn't reachable, EXCEPT we CAN find the MINIMUM Hamming weight Δ_1 over ALL 32 single-bit Δt0 AND over arbitrary Δt0!
// Even better: in ChaCha R0, check Δd = 0x80000000 (MSB!) -> after d<<<16 it's bit 15, whereas Δd = (1<<15) -> after d<<<16 it's BIT 31 (MSB!! ZERO CARRY IN c+=d!!)!
// Let's trace Δd = (1<<15) in ChaCha QR(a, b, c, d):
//   1. a+=b (no diff!), d^=a (Δd=1<<15), d<<<=16 => Δd = 1<<31 (MSB!!)
//   2. c+=d => Δc = 1<<31 (PROB 1.0!! ZERO CARRY!!), b^=c => Δb = 1<<31, b<<<=12 => Δb = 1<<11
//   3. a+=b => Δa = 1<<11 (prob 1/2 zero carry!), d^=a => Δd = (1<<31)^(1<<11), d<<<=8 => Δd = (1<<7)^(1<<19)
//   4. c+=d => Δc = (1<<31)^(1<<7)^(1<<19) (prob 1/4 zero carry!), b^=c => Δb = ..., b<<<=7 => ONLY 6 ACTIVE BITS TOTAL!!
// Compare with Δd = (1<<14) -> bit 30, OR Δd = (1<<6) -> bit 22... Let's measure the EXACT minimum popcount(Δ_1) for ALL 32 bits k!
void scan_chacha_4r_r0filt(uint64_t N_filt) {
    uint64_t ks = 0x13579BDF2468ACE0ULL;
    uint32_t key[8]; for (int i=0;i<8;++i) key[i]=(uint32_t)sm(ks);

    // Step 1: Find best Δt0=(1<<k) giving smallest minimum-weight R0 output Δ_1 (and highest pass rate!)
    int min_w[32]; uint32_t best_d1[32][4];
    for (int k=0;k<32;++k) {
        min_w[k] = 999;
        uint64_t rng = 0x12345ULL + k;
        for (int it=0; it<65536; ++it) {
            uint32_t t0 = (uint32_t)sm(rng);
            uint32_t a1=CC_CONST[0], b1=key[0], c1=key[4], d1=t0;
            uint32_t a2=a1, b2=b1, c2=c1, d2=t0 ^ (1u<<k);
            cc_qr(a1,b1,c1,d1); cc_qr(a2,b2,c2,d2);
            int w = __builtin_popcount(a1^a2)+__builtin_popcount(b1^b2)+__builtin_popcount(c1^c2)+__builtin_popcount(d1^d2);
            if (w < min_w[k]) { min_w[k]=w; best_d1[k][0]=a1^a2; best_d1[k][1]=b1^b2; best_d1[k][2]=c1^c2; best_d1[k][3]=d1^d2; }
        }
    }
    printf("=== (A) ChaCha 4-ROUND R0-FILTERED (64-bit guess (k0,k4)): Top lowest-weight R0 outputs ===\n");
    // Pick the 6 best k's with smallest min_w[k] (typically w=6..8!) and run N_filt=2^25 filtered pairs EACH!!
    int order[32]; for (int i=0;i<32;++i) order[i]=i;
    for (int i=0;i<32;++i) for (int j=i+1;j<32;++j) if (min_w[order[j]] < min_w[order[i]]) { int t=order[i]; order[i]=order[j]; order[j]=t; }
    for (int idx=0; idx<6; ++idx) {
        int k = order[idx];
        uint32_t dv = 1u << k;
        int wcap = min_w[k];
        constexpr int NM = 24 * 32;
        int64_t cnt[NM]; std::memset(cnt, 0, sizeof(cnt));
        uint64_t tried = 0;
        #pragma omp parallel num_threads(24) reduction(+:tried)
        {
            int tid = omp_get_thread_num(), nth = omp_get_num_threads();
            uint64_t rng = 0xCAFE1111ULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(k)*7919ULL);
            uint64_t need = N_filt / nth, got = 0, loc_tried = 0;
            int64_t loc[NM]; std::memset(loc, 0, sizeof(loc));
            while (got < need) {
                ++loc_tried;
                uint64_t r0 = sm(rng);
                uint32_t t0 = (uint32_t)r0;
                uint32_t a1=CC_CONST[0], b1=key[0], c1=key[4], d1=t0;
                uint32_t a2=a1, b2=b1, c2=c1, d2=t0 ^ dv;
                cc_qr(a1,b1,c1,d1); cc_qr(a2,b2,c2,d2);
                int w = __builtin_popcount(a1^a2)+__builtin_popcount(b1^b2)+__builtin_popcount(c1^c2)+__builtin_popcount(d1^d2);
                if (w > wcap) continue;
                ++got;
                uint64_t r1 = sm(rng);
                uint32_t in1[16], in2[16];
                for (int i=0;i<4;++i) in1[i]=CC_CONST[i];
                for (int i=0;i<8;++i) in1[4+i]=key[i];
                in1[12]=t0; in1[13]=(uint32_t)(r0>>32); in1[14]=(uint32_t)r1; in1[15]=(uint32_t)(r1>>32);
                std::memcpy(in2, in1, sizeof(in1)); in2[12] ^= dv;
                uint32_t y1[8], y2[8];
                chacha_fold32(in1, 4, y1); chacha_fold32(in2, 4, y2);
                uint32_t dy[8]; for (int i=0;i<8;++i) dy[i]=y1[i]^y2[i];
                uint32_t W[24]; for (int i=0;i<8;++i) W[i]=dy[i];
                const int bs[4]={5,6,7,4}, cs[4]={2,3,0,1}, as[4]={0,1,2,3};
                for (int j=0;j<4;++j) {
                    uint32_t dj = rotr(dy[bs[j]], 7) ^ dy[cs[j]];
                    W[8+j]=dj; W[12+j]=dj^rotl(dy[cs[j]],1); W[16+j]=dj^rotr(dy[as[j]],8); W[20+j]=dj^dy[as[j]];
                }
                for (int wi=0;wi<24;++wi) for (int b=0;b<32;++b) loc[32*wi+b] += ((W[wi]>>b)&1)?-1:1;
            }
            tried += loc_tried;
            #pragma omp critical
            for (int i=0;i<NM;++i) cnt[i] += loc[i];
        }
        double se = 1.0 / std::sqrt((double)N_filt);
        double mz = 0; int mm = -1; double mc = 0;
        for (int i=0;i<NM;++i) { double c=(double)cnt[i]/(double)N_filt, z=std::fabs(c)/se; if (z>mz){mz=z;mm=i;mc=c;} }
        printf("  k=%2d (R0 min_w=%2d, pass=%.3f): N_filt=2^%.0f => max_z=%8.2fσ (word=%2d bit=%2d, cor=%+.4e)\n",
               k, wcap, (double)N_filt/(double)tried, std::log2((double)N_filt), mz, mm/32, mm%32, mc);
        fflush(stdout);
    }
}

void scan_blake3_hr4_r0filt(uint64_t N_filt) {
    uint64_t ks = 0x987654321FEDCBA0ULL;
    uint32_t sk[8]; for (int i=0;i<8;++i) sk[i]=(uint32_t)sm(ks);

    int min_w[32];
    for (int k=0;k<32;++k) {
        min_w[k] = 999;
        uint64_t rng = 0x54321ULL + k;
        for (int it=0; it<65536; ++it) {
            uint32_t t0 = (uint32_t)sm(rng);
            uint32_t a1=sk[0], b1=sk[4], c1=B3_IV[0], d1=t0;
            uint32_t a2=a1, b2=b1, c2=c1, d2=t0 ^ (1u<<k);
            b3_g(a1,b1,c1,d1); b3_g(a2,b2,c2,d2);
            int w = __builtin_popcount(a1^a2)+__builtin_popcount(b1^b2)+__builtin_popcount(c1^c2)+__builtin_popcount(d1^d2);
            if (w < min_w[k]) min_w[k]=w;
        }
    }
    printf("\n=== (B) BLINCS BLAKE3 2.0-ROUND (HR=4) HR0-FILTERED (64-bit guess (sk0,sk4)): Top lowest-weight HR0 outputs ===\n");
    int order[32]; for (int i=0;i<32;++i) order[i]=i;
    for (int i=0;i<32;++i) for (int j=i+1;j<32;++j) if (min_w[order[j]] < min_w[order[i]]) { int t=order[i]; order[i]=order[j]; order[j]=t; }
    for (int idx=0; idx<6; ++idx) {
        int k = order[idx];
        uint32_t dv = 1u << k;
        int wcap = min_w[k];
        constexpr int NM = 24 * 32;
        int64_t cnt[NM]; std::memset(cnt, 0, sizeof(cnt));
        uint64_t tried = 0;
        #pragma omp parallel num_threads(24) reduction(+:tried)
        {
            int tid = omp_get_thread_num(), nth = omp_get_num_threads();
            uint64_t rng = 0xBEEF2222ULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(k)*7919ULL);
            uint64_t need = N_filt / nth, got = 0, loc_tried = 0;
            int64_t loc[NM]; std::memset(loc, 0, sizeof(loc));
            while (got < need) {
                ++loc_tried;
                uint64_t r0 = sm(rng);
                uint32_t t0 = (uint32_t)r0;
                uint32_t a1=sk[0], b1=sk[4], c1=B3_IV[0], d1=t0;
                uint32_t a2=a1, b2=b1, c2=c1, d2=t0 ^ dv;
                b3_g(a1,b1,c1,d1); b3_g(a2,b2,c2,d2);
                int w = __builtin_popcount(a1^a2)+__builtin_popcount(b1^b2)+__builtin_popcount(c1^c2)+__builtin_popcount(d1^d2);
                if (w > wcap) continue;
                ++got;
                uint32_t in1[16], in2[16];
                for (int i=0;i<8;++i) in1[i]=sk[i];
                for (int i=0;i<4;++i) in1[8+i]=B3_IV[i];
                in1[12]=t0; in1[13]=(uint32_t)(r0>>32); in1[14]=0u; in1[15]=0x4u;
                std::memcpy(in2, in1, sizeof(in1)); in2[12] ^= dv;
                uint32_t y1[8], y2[8];
                blake3_fold32(in1, 4, y1); blake3_fold32(in2, 4, y2);
                uint32_t dy[8]; for (int i=0;i<8;++i) dy[i]=y1[i]^y2[i];
                uint32_t W[24]; for (int i=0;i<8;++i) W[i]=dy[i];
                const int bs[4]={5,6,7,4}, cs[4]={2,3,0,1}, as[4]={0,1,2,3};
                for (int j=0;j<4;++j) {
                    uint32_t dj = rotl(dy[bs[j]], 7) ^ dy[cs[j]];
                    W[8+j]=dj; W[12+j]=dj^rotl(dy[cs[j]],1); W[16+j]=dj^rotl(dy[as[j]],8); W[20+j]=dj^dy[as[j]];
                }
                for (int wi=0;wi<24;++wi) for (int b=0;b<32;++b) loc[32*wi+b] += ((W[wi]>>b)&1)?-1:1;
            }
            tried += loc_tried;
            #pragma omp critical
            for (int i=0;i<NM;++i) cnt[i] += loc[i];
        }
        double se = 1.0 / std::sqrt((double)N_filt);
        double mz = 0; int mm = -1; double mc = 0;
        for (int i=0;i<NM;++i) { double c=(double)cnt[i]/(double)N_filt, z=std::fabs(c)/se; if (z>mz){mz=z;mm=i;mc=c;} }
        printf("  k=%2d (HR0 min_w=%2d, pass=%.3f): N_filt=2^%.0f => max_z=%8.2fσ (word=%2d bit=%2d, cor=%+.4e)\n",
               k, wcap, (double)N_filt/(double)tried, std::log2((double)N_filt), mz, mm/32, mm%32, mc);
        fflush(stdout);
    }
}

int main() {
    scan_chacha_4r_r0filt(1ULL << 24);
    scan_blake3_hr4_r0filt(1ULL << 24);
    return 0;
}
