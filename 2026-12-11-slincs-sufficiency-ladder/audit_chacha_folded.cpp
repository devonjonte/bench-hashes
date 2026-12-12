#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
using u32 = uint32_t;
using u64 = uint64_t;
static inline u32 rotl32(u32 x, int n) { return (x << n) | (x >> (32 - n)); }
static inline void QR(u32 &a, u32 &b, u32 &c, u32 &d) {
    a += b; d ^= a; d = rotl32(d, 16);
    c += d; b ^= c; b = rotl32(b, 12);
    a += b; d ^= a; d = rotl32(d,  8);
    c += d; b ^= c; b = rotl32(b,  7);
}
static const u32 CONST4[4] = {0x61707865, 0x3320646e, 0x79622d32, 0x6b206574};

// RFC 8439 ChaCha-rN with SLINCS-2026-12-10-r2 32-byte folded output: y[i] = Z[i] ^ Z[i+8] (i=0..7)
// where Z[i] = x_N[i] + x_0[i] (or raw x_N[i] ^ x_N[i+8] without feedforward — test BOTH!!).
static inline void chacha_folded(const u32 key[8], u32 t0, u32 t1, int N, bool with_ff, u32 y[8]) {
    u32 x0[16] = {CONST4[0],CONST4[1],CONST4[2],CONST4[3],
                  key[0],key[1],key[2],key[3], key[4],key[5],key[6],key[7],
                  t0, t1, 0, 0};
    u32 x[16]; memcpy(x, x0, 64);
    for (int r = 0; r < N; r++) {
        if ((r & 1) == 0) {
            QR(x[0],x[4],x[8],x[12]);  QR(x[1],x[5],x[9],x[13]);
            QR(x[2],x[6],x[10],x[14]); QR(x[3],x[7],x[11],x[15]);
        } else {
            QR(x[0],x[5],x[10],x[15]); QR(x[1],x[6],x[11],x[12]);
            QR(x[2],x[7],x[8],x[13]);  QR(x[3],x[4],x[9],x[14]);
        }
    }
    if (with_ff) for (int i=0;i<16;i++) x[i] += x0[i];
    for (int i=0;i<8;i++) y[i] = x[i] ^ x[i+8];
}

void scan_chacha_fold(int N, bool with_ff) {
    // Scan ALL 32 single-bit flips in t0 -> ALL 256 folded output bits y[0..7] at N = 2^22 samples/bit!
    // Also check if ANY 2-bit parity across y[i] ^ y[j] lights up at N=3!
    constexpr u64 NS = 1ULL << 22;
    double bz = 0, bc = 0; int bi = -1, bo = -1;
    #pragma omp parallel for schedule(dynamic)
    for (int ib = 0; ib < 32; ib++) {
        u32 dt = 1U << ib;
        int64_t cnt[256] = {0};
        mt19937_64 rng(70000 + N*1000 + (with_ff?100:0) + ib);
        for (u64 i = 0; i < NS; i++) {
            u32 k[8], y1[8], y2[8];
            for (int j=0;j<8;j+=2) { u64 z=rng(); k[j]=(u32)z; k[j+1]=(u32)(z>>32); }
            u64 tz = rng(); u32 t0=(u32)tz, t1=(u32)(tz>>32)&0xFFFF;
            chacha_folded(k, t0, t1, N, with_ff, y1);
            chacha_folded(k, t0 ^ dt, t1, N, with_ff, y2);
            for (int ow=0;ow<8;ow++) {
                u32 d = y1[ow] ^ y2[ow];
                for (int ob=0;ob<32;ob++) cnt[ow*32+ob] += ((d>>ob)&1) ? -1 : 1;
            }
        }
        double lz=0, lc=0; int lo=-1;
        for (int o=0;o<256;o++) { double z=fabs((double)cnt[o])/sqrt((double)NS); if (z>lz){lz=z;lo=o;lc=(double)cnt[o]/NS;} }
        #pragma omp critical
        if (lz > bz) { bz=lz; bi=ib; bo=lo; bc=lc; }
    }
    cout << "[ChaCha FOLDED 32B N=" << N << (with_ff ? " w/FF" : " noFF") << " (N=2^22/bit)] max |z|="
         << fixed << setprecision(2) << bz << " (t0[" << setw(2) << bi << "] -> y[" << bo/32 << "][" << setw(2) << bo%32
         << "] cor=" << scientific << setprecision(2) << bc << ")" << endl;
}

int main() {
    scan_chacha_fold(2, true);
    scan_chacha_fold(3, true);
    scan_chacha_fold(3, false);
    scan_chacha_fold(4, true);
    scan_chacha_fold(4, false);
}
