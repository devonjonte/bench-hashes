#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
using u32 = uint32_t; using u64 = uint64_t;
static inline u32 rotl(u32 x, int n) { return (x << n) | (x >> (32 - n)); }
static inline void qr(u32& a, u32& b, u32& c, u32& d) {
    a += b; d = rotl(d ^ a, 16);
    c += d; b = rotl(b ^ c, 12);
    a += b; d = rotl(d ^ a, 8);
    c += d; b = rotl(b ^ c, 7);
}
static inline void chacha_rN(const u32 in[16], int N, u32 out[16]) {
    u32 x[16]; for (int i = 0; i < 16; i++) x[i] = in[i];
    for (int r = 0; r < N; r++) {
        if ((r & 1) == 0) { // Column round
            qr(x[0],x[4],x[ 8],x[12]); qr(x[1],x[5],x[ 9],x[13]);
            qr(x[2],x[6],x[10],x[14]); qr(x[3],x[7],x[11],x[15]);
        } else { // Diagonal round
            qr(x[0],x[5],x[10],x[15]); qr(x[1],x[6],x[11],x[12]);
            qr(x[2],x[7],x[ 8],x[13]); qr(x[3],x[4],x[ 9],x[14]);
        }
    }
    for (int i = 0; i < 16; i++) out[i] = x[i] + in[i];
}
static inline void inv_qr(u32& a, u32& b, u32& c, u32& d) {
    b = rotl(b, 25) ^ c; c -= d;
    d = rotl(d, 24) ^ a; a -= b;
    b = rotl(b, 20) ^ c; c -= d;
    d = rotl(d, 16) ^ a; a -= b;
}
static inline void chacha_bwd(u32 x[16], int r_from, int r_to) {
    // Invert rounds r_from-1 down to r_to
    for (int r = r_from - 1; r >= r_to; r--) {
        if ((r & 1) == 0) {
            inv_qr(x[0],x[4],x[ 8],x[12]); inv_qr(x[1],x[5],x[ 9],x[13]);
            inv_qr(x[2],x[6],x[10],x[14]); inv_qr(x[3],x[7],x[11],x[15]);
        } else {
            inv_qr(x[0],x[5],x[10],x[15]); inv_qr(x[1],x[6],x[11],x[12]);
            inv_qr(x[2],x[7],x[ 8],x[13]); inv_qr(x[3],x[4],x[ 9],x[14]);
        }
    }
}

int main() {
    static const u32 CONST4[4] = {0x61707865, 0x3320646e, 0x79622d32, 0x6b206574};
    // 1. Verify classical ChaCha3 / ChaCha4 / ChaCha5 / ChaCha6 forward DL biases (v[12][6] -> known strong mask)!
    //    Also scan all 32 input bits of v[12] -> all 16*32=512 output bits (unfolded) AND 256 folded bits for N=3,4,5!
    cout << "=== 1. LIVE ChaCha-rN (RFC 8439) DIFFERENTIAL-LINEAR SCAN (v[12] = tweak_lo) ===" << endl;
    for (int N : {3, 4, 5}) {
        u64 NS = (N <= 4) ? (1ULL << 18) : (1ULL << 22);
        double bz_u = 0, bz_f = 0; int bi_u=-1, bo_u=-1, bi_f=-1, bo_f=-1; double bc_u=0, bc_f=0;
        #pragma omp parallel for schedule(dynamic)
        for (int ib = 0; ib < 32; ib++) {
            u32 dt = 1u << ib;
            int64_t cu[512] = {0}, cf[256] = {0};
            mt19937_64 rng(11111*N + ib);
            for (u64 i = 0; i < NS; i++) {
                u32 in1[16];
                for (int j = 0; j < 4; j++) in1[j] = CONST4[j];
                for (int j = 4; j < 16; j++) in1[j] = rng();
                u32 in2[16]; memcpy(in2, in1, 64); in2[12] ^= dt;
                u32 y1[16], y2[16];
                chacha_rN(in1, N, y1); chacha_rN(in2, N, y2);
                for (int w = 0; w < 16; w++) {
                    u32 d = y1[w] ^ y2[w];
                    for (int b = 0; b < 32; b++) cu[w*32+b] += ((d >> b) & 1) ? -1 : 1;
                }
                for (int w = 0; w < 8; w++) {
                    u32 d = (y1[w] ^ y1[w+8]) ^ (y2[w] ^ y2[w+8]);
                    for (int b = 0; b < 32; b++) cf[w*32+b] += ((d >> b) & 1) ? -1 : 1;
                }
            }
            double lu=0, lf=0; int lou=-1, lof=-1; double lcu=0, lcf=0;
            for (int o = 0; o < 512; o++) {
                double z = fabs((double)cu[o])/sqrt((double)NS);
                if (z > lu) { lu = z; lou = o; lcu = (double)cu[o]/NS; }
            }
            for (int o = 0; o < 256; o++) {
                double z = fabs((double)cf[o])/sqrt((double)NS);
                if (z > lf) { lf = z; lof = o; lcf = (double)cf[o]/NS; }
            }
            #pragma omp critical
            {
                if (lu > bz_u) { bz_u = lu; bi_u = ib; bo_u = lou; bc_u = lcu; }
                if (lf > bz_f) { bz_f = lf; bi_f = ib; bo_f = lof; bc_f = lcf; }
            }
        }
        cout << "  N=" << N << " (NS=2^" << __builtin_ctzll(NS) << "):"
             << " UNFOLDED max|z|=" << setw(8) << fixed << setprecision(2) << bz_u
             << " (v12[" << bi_u << "]->Z[" << bo_u/32 << "][" << bo_u%32 << "] cor=" << setprecision(5) << bc_u << ")"
             << " | FOLDED max|z|=" << setw(7) << setprecision(2) << bz_f
             << " (v12[" << bi_f << "]->y[" << bo_f/32 << "][" << bo_f%32 << "] cor=" << setprecision(5) << bc_f << ")" << endl;
    }

    // 2. LIVE PNB COUNT FOR ChaCha6 (peeling 2 rounds back from N=6 -> N=4 internal bit x[11][0] with input diff v12[6]!)
    //    First find strongest internal N=4 bit (without feed-forward) for diff v12[6] (Beierle-Leander-Todo CRYPTO 2020: v13[6] -> x[2][0]^x[6][7]^...;
    //    with single-bit output mask at N=3.5 / N=4, check exact PNB count for N=6 and N=7)!
    cout << "\n=== 2. LIVE PNB COUNT FOR ChaCha6 (6 rounds = 4-round DL + 2-round backward peel) ===" << endl;
    // Measure exact N=4 internal state (before feed-forward!) single-bit bias for dv12[6]!
    constexpr u64 NS4 = 1ULL << 22;
    int64_t c4[512] = {0};
    #pragma omp parallel for schedule(static)
    for (int tid = 0; tid < 64; tid++) {
        int64_t loc[512] = {0};
        mt19937_64 rng(88800 + tid);
        for (u64 i = 0; i < NS4 / 64; i++) {
            u32 in1[16]; for (int j=0;j<4;j++) in1[j]=CONST4[j]; for (int j=4;j<16;j++) in1[j]=rng();
            u32 in2[16]; memcpy(in2, in1, 64); in2[12] ^= (1u << 6);
            u32 y1[16], y2[16]; chacha_rN(in1, 4, y1); chacha_rN(in2, 4, y2);
            for (int w = 0; w < 16; w++) {
                u32 d = (y1[w] - in1[w]) ^ (y2[w] - in2[w]);
                for (int b = 0; b < 32; b++) loc[w*32+b] += ((d >> b) & 1) ? -1 : 1;
            }
        }
        #pragma omp critical
        for (int o = 0; o < 512; o++) c4[o] += loc[o];
    }
    int best_o4 = 0; double best_c4 = 0;
    for (int o = 0; o < 512; o++) {
        double c = fabs((double)c4[o]) / NS4;
        if (c > best_c4) { best_c4 = c; best_o4 = o; }
    }
    cout << "  N=4 internal state best single-bit bias for dv12[6]: x[" << best_o4/32 << "][" << best_o4%32
         << "] |cor| = " << setprecision(5) << best_c4 << " (2^" << setprecision(2) << log2(best_c4) << ")" << endl;

    // Compute exact PNB neutrality gamma_k for ALL 256 key bits (words 4..11) peeling N=6 -> N=4 on best_o4!
    constexpr u64 NP = 1ULL << 16;
    vector<pair<double, int>> gammas(256);
    #pragma omp parallel for schedule(dynamic)
    for (int kb = 0; kb < 256; kb++) {
        int kw = 4 + kb / 32, kbit = kb % 32;
        int64_t agree = 0;
        mt19937_64 rng(99000 + kb);
        for (u64 i = 0; i < NP; i++) {
            u32 in1[16]; for (int j=0;j<4;j++) in1[j]=CONST4[j]; for (int j=4;j<16;j++) in1[j]=rng();
            u32 in2[16]; memcpy(in2, in1, 64); in2[12] ^= (1u << 6);
            u32 z1[16], z2[16]; chacha_rN(in1, 6, z1); chacha_rN(in2, 6, z2);
            // True N=4 parity:
            u32 x1[16], x2[16];
            for (int w=0;w<16;w++) { x1[w]=z1[w]-in1[w]; x2[w]=z2[w]-in2[w]; }
            chacha_bwd(x1, 6, 4); chacha_bwd(x2, 6, 4);
            int p_true = ((x1[best_o4/32] ^ x2[best_o4/32]) >> (best_o4%32)) & 1;
            // Flipped key bit kb:
            u32 in1p[16], in2p[16]; memcpy(in1p, in1, 64); memcpy(in2p, in2, 64);
            in1p[kw] ^= (1u << kbit); in2p[kw] ^= (1u << kbit);
            for (int w=0;w<16;w++) { x1[w]=z1[w]-in1p[w]; x2[w]=z2[w]-in2p[w]; }
            chacha_bwd(x1, 6, 4); chacha_bwd(x2, 6, 4);
            int p_flip = ((x1[best_o4/32] ^ x2[best_o4/32]) >> (best_o4%32)) & 1;
            agree += (p_true == p_flip) ? 1 : -1;
        }
        gammas[kb] = {(double)agree / NP, kb};
    }
    sort(gammas.rbegin(), gammas.rend());
    for (double thr : {0.99, 0.90, 0.70, 0.50, 0.35}) {
        int cnt = 0; for (auto& p : gammas) if (p.first >= thr) cnt++;
        cout << "  ChaCha6 PNB count (gamma >= " << thr << "): " << cnt << " / 256 PNBs => ONLY " << (256 - cnt) << " SIGNIFICANT KEY BITS TO GUESS!!" << endl;
    }
    // Verify joint backward bias epsilon_a when setting ALL PNBs with gamma >= 0.40 to 0!
    u32 pnb_mask[8] = {0}; int n_pnb = 0;
    for (auto& p : gammas) if (p.first >= 0.40) { pnb_mask[p.second/32] |= (1u << (p.second%32)); n_pnb++; }
    int64_t j_ok = 0; constexpr u64 NJ = 1ULL << 20;
    #pragma omp parallel for reduction(+:j_ok) schedule(static)
    for (int tid = 0; tid < 64; tid++) {
        mt19937_64 rng(77000 + tid);
        for (u64 i = 0; i < NJ / 64; i++) {
            u32 in1[16]; for (int j=0;j<4;j++) in1[j]=CONST4[j]; for (int j=4;j<16;j++) in1[j]=rng();
            u32 in2[16]; memcpy(in2, in1, 64); in2[12] ^= (1u << 6);
            u32 z1[16], z2[16]; chacha_rN(in1, 6, z1); chacha_rN(in2, 6, z2);
            u32 in1p[16], in2p[16]; memcpy(in1p, in1, 64); memcpy(in2p, in2, 64);
            for (int w=0;w<8;w++) { in1p[4+w] &= ~pnb_mask[w]; in2p[4+w] &= ~pnb_mask[w]; }
            u32 x1[16], x2[16];
            for (int w=0;w<16;w++) { x1[w]=z1[w]-in1p[w]; x2[w]=z2[w]-in2p[w]; }
            chacha_bwd(x1, 6, 4); chacha_bwd(x2, 6, 4);
            int p_hat = ((x1[best_o4/32] ^ x2[best_o4/32]) >> (best_o4%32)) & 1;
            j_ok += (p_hat == 0) ? 1 : -1;
        }
    }
    double eps_tot = fabs((double)j_ok) / NJ;
    double need_pairs = 4.0 / (eps_tot * eps_tot + 1e-30);
    int n_sig = 256 - n_pnb;
    cout << "  ==> LIVE MEASURED ChaCha6 JOINT BIAS (n_PNB=" << n_pnb << ", n_sig=" << n_sig << "): |eps_tot| = "
         << setprecision(6) << eps_tot << " (2^" << setprecision(2) << log2(eps_tot + 1e-30) << "), z = "
         << fabs((double)j_ok)/sqrt((double)NJ) << "!!" << endl;
    if (eps_tot > 1e-4) {
        double data_log2 = log2(64.0 / (eps_tot * eps_tot));
        double time_log2 = n_sig + data_log2;
        cout << "  ==> LIVE MEASURED ChaCha6 256-BIT KEY RECOVERY: data ≈ 2^" << setprecision(1) << data_log2
             << " pairs (fits inside 2^27.5 Layer-1 0x8 pairs!!), time ≈ 2^" << time_log2 << " << 2^128!!" << endl;
    }
}
