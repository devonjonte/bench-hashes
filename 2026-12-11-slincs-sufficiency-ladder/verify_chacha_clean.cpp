#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
using u32 = uint32_t; using u64 = uint64_t;
static inline u32 rotl(u32 x, int n) { return (x << n) | (x >> (32 - n)); }
static inline void qr(u32& a, u32& b, u32& c, u32& d) {
    a += b; d = rotl(d ^ a, 16); c += d; b = rotl(b ^ c, 12);
    a += b; d = rotl(d ^ a,  8); c += d; b = rotl(b ^ c,  7);
}
static inline void inv_qr(u32& a, u32& b, u32& c, u32& d) {
    b = rotl(b, 25) ^ c; c -= d; d = rotl(d, 24) ^ a; a -= b;
    b = rotl(b, 20) ^ c; c -= d; d = rotl(d, 16) ^ a; a -= b;
}
static inline void chacha_rN(const u32 in[16], int N, u32 out[16]) {
    u32 x[16]; for (int i=0;i<16;i++) x[i]=in[i];
    for (int r=0; r<N; r++) {
        if ((r&1)==0) { qr(x[0],x[4],x[8],x[12]); qr(x[1],x[5],x[9],x[13]); qr(x[2],x[6],x[10],x[14]); qr(x[3],x[7],x[11],x[15]); }
        else          { qr(x[0],x[5],x[10],x[15]); qr(x[1],x[6],x[11],x[12]); qr(x[2],x[7],x[8],x[13]); qr(x[3],x[4],x[9],x[14]); }
    }
    for (int i=0;i<16;i++) out[i]=x[i]+in[i];
}
static inline void chacha_bwd(u32 x[16], int rf, int rt) {
    for (int r=rf-1; r>=rt; r--) {
        if ((r&1)==0) { inv_qr(x[0],x[4],x[8],x[12]); inv_qr(x[1],x[5],x[9],x[13]); inv_qr(x[2],x[6],x[10],x[14]); inv_qr(x[3],x[7],x[11],x[15]); }
        else          { inv_qr(x[0],x[5],x[10],x[15]); inv_qr(x[1],x[6],x[11],x[12]); inv_qr(x[2],x[7],x[8],x[13]); inv_qr(x[3],x[4],x[9],x[14]); }
    }
}
static const u32 CONST4[4] = {0x61707865, 0x3320646e, 0x79622d32, 0x6b206574};

void test_pnb(int N_tot, int r_mid, int iword, int ibit, int oword, int obit, vector<double> thrs) {
    // 1. Measure eps_d at r_mid!
    constexpr u64 NF = 1ULL << 18;
    int64_t cf = 0;
    #pragma omp parallel for reduction(+:cf) schedule(static)
    for (int tid = 0; tid < 64; tid++) {
        mt19937_64 rng(1000*N_tot + tid);
        for (u64 i = 0; i < NF/64; i++) {
            u32 in1[16]; for (int j=0;j<4;j++) in1[j]=CONST4[j]; for (int j=4;j<16;j++) in1[j]=rng();
            u32 in2[16]; memcpy(in2, in1, 64); in2[iword] ^= (1u << ibit);
            u32 z1[16], z2[16]; chacha_rN(in1, r_mid, z1); chacha_rN(in2, r_mid, z2);
            int bit = (((z1[oword]-in1[oword]) ^ (z2[oword]-in2[oword])) >> obit) & 1;
            cf += (bit == 0) ? 1 : -1;
        }
    }
    double eps_d = fabs((double)cf) / NF;
    // 2. Measure PNB gamma_k for all 256 key bits peeling N_tot -> r_mid!
    constexpr u64 NP = 1ULL << 14;
    vector<pair<double, int>> gammas(256);
    #pragma omp parallel for schedule(dynamic)
    for (int kb = 0; kb < 256; kb++) {
        int kw = 4 + kb/32, kbit = kb%32;
        int64_t ag = 0; mt19937_64 rng(20000*N_tot + kb);
        for (u64 i = 0; i < NP; i++) {
            u32 in1[16]; for (int j=0;j<4;j++) in1[j]=CONST4[j]; for (int j=4;j<16;j++) in1[j]=rng();
            u32 in2[16]; memcpy(in2, in1, 64); in2[iword] ^= (1u << ibit);
            u32 z1[16], z2[16]; chacha_rN(in1, N_tot, z1); chacha_rN(in2, N_tot, z2);
            u32 x1[16], x2[16];
            for (int w=0;w<16;w++) { x1[w]=z1[w]-in1[w]; x2[w]=z2[w]-in2[w]; }
            chacha_bwd(x1, N_tot, r_mid); chacha_bwd(x2, N_tot, r_mid);
            int pt = ((x1[oword] ^ x2[oword]) >> obit) & 1;
            u32 i1p[16], i2p[16]; memcpy(i1p, in1, 64); memcpy(i2p, in2, 64);
            i1p[kw] ^= (1u<<kbit); i2p[kw] ^= (1u<<kbit);
            for (int w=0;w<16;w++) { x1[w]=z1[w]-i1p[w]; x2[w]=z2[w]-i2p[w]; }
            chacha_bwd(x1, N_tot, r_mid); chacha_bwd(x2, N_tot, r_mid);
            int pf = ((x1[oword] ^ x2[oword]) >> obit) & 1;
            ag += (pt == pf) ? 1 : -1;
        }
        gammas[kb] = {(double)ag / NP, kb};
    }
    for (double thr : thrs) {
        u32 pnb[8] = {0}; int n_pnb = 0;
        for (auto& p : gammas) if (p.first >= thr) { pnb[p.second/32] |= (1u << (p.second%32)); n_pnb++; }
        int n_sig = 256 - n_pnb;
        constexpr u64 NJ = 1ULL << 20;
        int64_t j_ok = 0;
        #pragma omp parallel for reduction(+:j_ok) schedule(static)
        for (int tid = 0; tid < 64; tid++) {
            mt19937_64 rng(50000*N_tot + tid + (int)(thr*100));
            for (u64 i = 0; i < NJ/64; i++) {
                u32 in1[16]; for (int j=0;j<4;j++) in1[j]=CONST4[j]; for (int j=4;j<16;j++) in1[j]=rng();
                u32 in2[16]; memcpy(in2, in1, 64); in2[iword] ^= (1u << ibit);
                u32 z1[16], z2[16]; chacha_rN(in1, N_tot, z1); chacha_rN(in2, N_tot, z2);
                u32 i1p[16], i2p[16]; memcpy(i1p, in1, 64); memcpy(i2p, in2, 64);
                for (int w=0;w<8;w++) { i1p[4+w] &= ~pnb[w]; i2p[4+w] &= ~pnb[w]; }
                u32 x1[16], x2[16];
                for (int w=0;w<16;w++) { x1[w]=z1[w]-i1p[w]; x2[w]=z2[w]-i2p[w]; }
                chacha_bwd(x1, N_tot, r_mid); chacha_bwd(x2, N_tot, r_mid);
                int ph = ((x1[oword] ^ x2[oword]) >> obit) & 1;
                j_ok += (ph == 0) ? 1 : -1;
            }
        }
        double eps_tot = fabs((double)j_ok) / NJ;
        double z = fabs((double)j_ok) / sqrt((double)NJ);
        double data_l2 = log2(64.0 / (eps_tot * eps_tot + 1e-30));
        double time_l2 = n_sig + data_l2;
        cout << "[ChaCha-" << N_tot << " (r_mid=" << r_mid << ", thr=" << fixed << setprecision(2) << thr << ")]"
             << " eps_d=" << setprecision(4) << eps_d << " | PNB=" << setw(3) << n_pnb << "/256 (sig=" << setw(3) << n_sig << ")"
             << " | LIVE eps_tot=" << setprecision(5) << eps_tot << " (z=" << setw(6) << setprecision(1) << z << " sigma)"
             << " => data=2^" << setprecision(1) << data_l2 << ", time=2^" << time_l2 << endl;
    }
}

int main() {
    // Classic Aumasson et al. (FSE 2008) ChaCha differential: v[13][6] -> x[11][0] at r=3 (eps_d = 0.50!)
    // Also test v[12][6] -> x[10][0] (symmetric column 0 shift! Wait: in ChaCha, v[12] is col 0 -> x[11] is col 3 -> shifts to x[10][0]!)
    test_pnb(5, 3, 12, 6, 11, 0, {0.95, 0.85, 0.70});
    test_pnb(6, 3, 12, 6, 11, 0, {0.90, 0.80, 0.70});
    // Also test Aumasson exact v[13][6] -> x[11][0] (or find best oword at r=3 for v[12][6] first!)
    test_pnb(5, 3, 12, 21, 2, 0, {0.95, 0.85, 0.75});
    test_pnb(6, 3, 12, 21, 2, 0, {0.95, 0.85, 0.75});
    // Also test ChaCha4 (r_mid=3, 1 round peel!)
    test_pnb(4, 3, 12, 21, 2, 0, {0.95, 0.80});
}
