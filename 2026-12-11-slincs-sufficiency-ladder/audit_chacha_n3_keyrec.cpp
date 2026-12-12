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
static inline void chacha_fold_r3(const u32 key[8], u32 t0, u32 t1, u32 y[8]) {
    u32 x0[16] = {CONST4[0],CONST4[1],CONST4[2],CONST4[3],
                  key[0],key[1],key[2],key[3], key[4],key[5],key[6],key[7], t0,t1,0,0};
    u32 x[16]; memcpy(x, x0, 64);
    QR(x[0],x[4],x[8],x[12]);  QR(x[1],x[5],x[9],x[13]);  QR(x[2],x[6],x[10],x[14]); QR(x[3],x[7],x[11],x[15]);
    QR(x[0],x[5],x[10],x[15]); QR(x[1],x[6],x[11],x[12]); QR(x[2],x[7],x[8],x[13]);  QR(x[3],x[4],x[9],x[14]);
    QR(x[0],x[4],x[8],x[12]);  QR(x[1],x[5],x[9],x[13]);  QR(x[2],x[6],x[10],x[14]); QR(x[3],x[7],x[11],x[15]);
    for (int i=0;i<16;i++) x[i] += x0[i];
    for (int i=0;i<8;i++) y[i] = x[i] ^ x[i+8];
}
int main() {
    // 1. Confirm t0[14] -> y[2][1] at N = 2^26 (and check ALL 256 bits for t0[14] and peeled r=1,2)!
    constexpr u64 NS = 1ULL << 26;
    int64_t gcnt[256] = {0};
    #pragma omp parallel
    {
        int64_t lcnt[256] = {0}; mt19937_64 r(12345 + omp_get_thread_num());
        #pragma omp for schedule(static)
        for (u64 i=0;i<NS;i++) {
            u32 k[8], y1[8], y2[8];
            for (int j=0;j<8;j+=2) { u64 z=r(); k[j]=(u32)z; k[j+1]=(u32)(z>>32); }
            u64 tz=r(); u32 t0=(u32)tz, t1=(u32)(tz>>32)&0xFFFF;
            chacha_fold_r3(k, t0, t1, y1); chacha_fold_r3(k, t0^(1U<<14), t1, y2);
            for (int ow=0;ow<8;ow++) { u32 d=y1[ow]^y2[ow]; for (int ob=0;ob<32;ob++) lcnt[ow*32+ob]+=((d>>ob)&1)?-1:1; }
        }
        #pragma omp critical
        for (int o=0;o<256;o++) gcnt[o]+=lcnt[o];
    }
    double bz=0, bc=0; int bo=-1;
    for (int o=0;o<256;o++) { double z=fabs((double)gcnt[o])/sqrt((double)NS); if (z>bz){bz=z;bo=o;bc=(double)gcnt[o]/NS;} }
    cout << "[ChaCha FOLDED 32B N=3 t0[14] (N=2^26)] max |z|=" << fixed << setprecision(2) << bz
         << " -> y[" << bo/32 << "][" << bo%32 << "] cor=" << scientific << setprecision(2) << bc << endl;
    // 2. Check N=3 folded key-dependency: does y[2][1] diff depend on k[0], k[4] (Col 0)?
    //    If yes, guessing 64b (k0, k4) + 64b (k1, k5) leaves 128b (k2,k6,k3,k7) — test if FIXED key gives SAME or OPPOSITE sign!
    mt19937_64 rng(777);
    cout << "  Per-key cor(t0[14] -> y[2][1]) across 8 fixed random 256-bit keys (N=2^21 each): ";
    for (int kt=0;kt<8;kt++) {
        u32 k[8]; for (int j=0;j<8;j++) k[j]=rng();
        int64_t c = 0;
        #pragma omp parallel for reduction(+:c)
        for (u64 i=0;i<(1ULL<<21);i++) {
            u32 y1[8], y2[8]; u32 t0 = (u32)(i * 2654435761ULL + kt);
            chacha_fold_r3(k, t0, 0, y1); chacha_fold_r3(k, t0^(1U<<14), 0, y2);
            c += (((y1[2]^y2[2])>>1)&1) ? -1 : 1;
        }
        cout << fixed << setprecision(4) << (double)c / (1ULL<<21) << " ";
    }
    cout << endl;
}
