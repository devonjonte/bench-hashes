#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
using u32 = uint32_t;
using u64 = uint64_t;
static inline u32 rotr32(u32 x, int n) { return (x >> n) | (x << (32 - n)); }
static inline void G(u32 &a, u32 &b, u32 &c, u32 &d) {
    a += b; d = rotr32(d ^ a, 16);
    c += d; b = rotr32(b ^ c, 12);
    a += b; d = rotr32(d ^ a,  8);
    c += d; b = rotr32(b ^ c,  7);
}
static inline void b3_hr123_fold(const u32 in[16], u32 y[8]) {
    u32 v[16]; memcpy(v, in, 64);
    G(v[0],v[5],v[10],v[15]); G(v[1],v[6],v[11],v[12]); G(v[2],v[7],v[8],v[13]); G(v[3],v[4],v[9],v[14]);
    G(v[0],v[4],v[8],v[12]);  G(v[1],v[5],v[9],v[13]);  G(v[2],v[6],v[10],v[14]); G(v[3],v[7],v[11],v[15]);
    G(v[0],v[5],v[10],v[15]); G(v[1],v[6],v[11],v[12]); G(v[2],v[7],v[8],v[13]); G(v[3],v[4],v[9],v[14]);
    for (int i=0;i<8;i++) y[i] = v[i] ^ v[i+8];
}
int main() {
    // Search 2^24 random pairs (h0, h4, t0, dt0) for MINIMUM Hamming weight of (dv0, dv4, dv12) when dv8[31]==1!
    int best_hw = 999; array<u32,4> best_d = {0,0,0,0}; u32 best_dt = 0;
    #pragma omp parallel
    {
        int lhw = 999; array<u32,4> ld = {0,0,0,0}; u32 ldt = 0;
        mt19937_64 r(12345 + omp_get_thread_num());
        #pragma omp for schedule(static)
        for (u64 i = 0; i < (1ULL << 24); i++) {
            u32 h0=r(), h4=r(), t0=r();
            // Try single-bit and sparse dt0 (including dt0 = 1<<15, 1<<7, 1<<23, 1<<31, and random 1-2 bit dt0!)
            u32 dt0 = (i & 1) ? (1U << (r() & 31)) : ((1U << (r() & 31)) | (1U << (r() & 31)));
            u32 a1=h0,b1=h4,c1=0x6A09E667,d1=t0; G(a1,b1,c1,d1);
            u32 a2=h0,b2=h4,c2=0x6A09E667,d2=t0^dt0; G(a2,b2,c2,d2);
            u32 da=a1^a2, db=b1^b2, dc=c1^c2, dd=d1^d2;
            if (!((dc >> 31) & 1)) continue;
            int hw = __builtin_popcount(da) + __builtin_popcount(db) + __builtin_popcount(dd) + __builtin_popcount(dc & 0x7FFFFFFF);
            if (hw < lhw) { lhw=hw; ld={da,db,dc,dd}; ldt=dt0; }
        }
        #pragma omp critical
        if (lhw < best_hw) { best_hw=lhw; best_d=ld; best_dt=ldt; }
    }
    cout << "[BLAKE3 HR 0 min extra HW with dv8[31]==1] extra_HW=" << best_hw << " dt0=0x" << hex << best_dt
         << " dCol0=(" << best_d[0] << "," << best_d[1] << "," << best_d[2] << "," << best_d[3] << ")" << dec << endl;
    // Now test THIS EXACT best_d on HR 1..3 folded at N = 2^26 across ALL 256 folded output bits!
    constexpr u64 NS = 1ULL << 26;
    int64_t gcnt[256] = {0};
    #pragma omp parallel
    {
        int64_t lcnt[256] = {0}; mt19937_64 r(9999 + omp_get_thread_num());
        #pragma omp for schedule(static)
        for (u64 i = 0; i < NS; i++) {
            u32 s1[16], s2[16], y1[8], y2[8];
            for (int k=0;k<16;k+=2) { u64 z=r(); s1[k]=(u32)z; s1[k+1]=(u32)(z>>32); }
            memcpy(s2, s1, 64);
            s2[0]^=best_d[0]; s2[4]^=best_d[1]; s2[8]^=best_d[2]; s2[12]^=best_d[3];
            b3_hr123_fold(s1, y1); b3_hr123_fold(s2, y2);
            for (int ow=0;ow<8;ow++) { u32 d=y1[ow]^y2[ow]; for (int ob=0;ob<32;ob++) lcnt[ow*32+ob]+=((d>>ob)&1)?-1:1; }
        }
        #pragma omp critical
        for (int o=0;o<256;o++) gcnt[o]+=lcnt[o];
    }
    double bz=0,bc=0; int bo=-1;
    for (int o=0;o<256;o++) { double z=fabs((double)gcnt[o])/sqrt((double)NS); if (z>bz){bz=z;bo=o;bc=(double)gcnt[o]/NS;} }
    cout << "  HR 1..3 folded with best real HR 0 diff (N=2^26): max |z|=" << fixed << setprecision(2) << bz
         << " -> y[" << bo/32 << "][" << bo%32 << "] cor=" << scientific << setprecision(2) << bc << endl;
}
