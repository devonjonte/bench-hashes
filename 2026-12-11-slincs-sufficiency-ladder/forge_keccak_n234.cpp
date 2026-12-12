#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
using u64 = uint64_t;
static const u64 RC[12] = {
    0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808AULL,0x8000000080008000ULL,
    0x000000000000808BULL,0x0000000080000001ULL,0x8000000080008081ULL,0x0000000000008009ULL,
    0x000000000000008AULL,0x0000000000000088ULL,0x0000000080008009ULL,0x000000008000800AULL
};
static const int RHO[5][5] = {
    { 0, 36,  3, 41, 18},
    { 1, 44, 10, 45,  2},
    {62,  6, 43, 15, 61},
    {28, 55, 25, 21, 56},
    {27, 20, 39,  8, 14}
};
static inline u64 rotl(u64 x, int n) { return n ? ((x << n) | (x >> (64 - n))) : x; }
static inline void keccak_rN(const u64 in[25], int N, u64 out[4]) {
    u64 A[5][5];
    for (int y = 0; y < 5; y++) for (int x = 0; x < 5; x++) A[x][y] = in[x + 5*y];
    for (int r = 0; r < N; r++) {
        u64 C[5], D[5], B[5][5];
        for (int x = 0; x < 5; x++) C[x] = A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4];
        for (int x = 0; x < 5; x++) D[x] = C[(x+4)%5] ^ rotl(C[(x+1)%5], 1);
        for (int x = 0; x < 5; x++)
            for (int y = 0; y < 5; y++)
                B[y][(2*x + 3*y) % 5] = rotl(A[x][y] ^ D[x], RHO[x][y]);
        for (int x = 0; x < 5; x++)
            for (int y = 0; y < 5; y++)
                A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y]) & B[(x+2)%5][y]);
        A[0][0] ^= RC[r];
    }
    for (int x = 0; x < 4; x++) out[x] = A[x][0];
}
struct Out4 { u64 w[4]; };
static inline Out4 eval_prf(const u64 sk[4], u64 tw, int N) {
    u64 st[25] = {0};
    for (int i = 0; i < 4; i++) st[i] = sk[i];
    st[4] = tw; st[12] = 0x1fULL; st[16] = 1ULL << 63;
    Out4 o; keccak_rN(st, N, o.w); return o;
}
static inline Out4 cube_sum_seq(const u64 sk[4], u64 base_tw, const vector<int>& cbits, int N) {
    int d = cbits.size(); u64 tot = 1ULL << d;
    u64 a0=0, a1=0, a2=0, a3=0;
    u64 st[25] = {0};
    for (int i = 0; i < 4; i++) st[i] = sk[i];
    st[12] = 0x1fULL; st[16] = 1ULL << 63;
    for (u64 m = 0; m < tot; m++) {
        u64 tw = base_tw;
        for (int i = 0; i < d; i++) if ((m >> i) & 1) tw ^= (1ULL << cbits[i]);
        st[4] = tw;
        u64 o[4]; keccak_rN(st, N, o);
        a0 ^= o[0]; a1 ^= o[1]; a2 ^= o[2]; a3 ^= o[3];
    }
    return {{a0, a1, a2, a3}};
}
struct Row { u64 v[4]; int rhs; };
static inline int msb256(const u64 v[4]) {
    for (int w = 3; w >= 0; w--) if (v[w]) return w*64 + 63 - __builtin_clzll(v[w]);
    return -1;
}
void build_nullspace(const map<int, Row>& piv, vector<array<u64,4>>& nb, u64 xp[4], vector<int>& fcol) {
    map<int, Row> rref = piv;
    vector<int> pcols; for (auto& kv : rref) pcols.push_back(kv.first);
    for (int i = 0; i < (int)pcols.size(); i++) {
        int pc = pcols[i];
        for (int j = i + 1; j < (int)pcols.size(); j++) {
            int hc = pcols[j];
            if ((rref[hc].v[pc/64] >> (pc%64)) & 1) {
                for (int w = 0; w < 4; w++) rref[hc].v[w] ^= rref[pc].v[w];
                rref[hc].rhs ^= rref[pc].rhs;
            }
        }
    }
    for (int w = 0; w < 4; w++) xp[w] = 0;
    for (auto& kv : rref) if (kv.second.rhs) xp[kv.first/64] |= (1ULL << (kv.first%64));
    nb.clear(); fcol.clear();
    for (int f = 0; f < 256; f++) {
        if (rref.count(f)) continue;
        fcol.push_back(f);
        array<u64,4> b = {0,0,0,0};
        b[f/64] |= (1ULL << (f%64));
        for (auto& kv : rref)
            if ((kv.second.v[f/64] >> (f%64)) & 1) b[kv.first/64] |= (1ULL << (kv.first%64));
        nb.push_back(b);
    }
}
void recover_full_sk(int N, const vector<pair<vector<int>, u64>>& jobs0, const vector<pair<vector<int>, u64>>& jobs1) {
    auto t0 = chrono::steady_clock::now();
    mt19937_64 rng(20261211 + N * 97);
    u64 secret_sk[4]; for (int i = 0; i < 4; i++) secret_sk[i] = rng();
    Out4 target_y0 = eval_prf(secret_sk, 0, N);
    Out4 target_y1 = eval_prf(secret_sk, 1, N);

    map<int, Row> piv;
    int total_eqs = 0, total_mis = 0;
    for (int iter = 0; iter < 5; iter++) {
        vector<array<u64,4>> nb; u64 xp[4]; vector<int> fcol;
        build_nullspace(piv, nb, xp, fcol);
        int dim = nb.size();
        if (dim <= 18) break; // <= 2^18 takes < 10 ms to finish exactly!

        u64 K0[36][4], K1[36][4], K2[36][4], K12[36][4];
        for (int t = 0; t < 36; t++) {
            for (int a = 0; a < 3; a++) {
                u64* dst = (a==0)?K0[t]:(a==1)?K1[t]:K2[t];
                for (int w = 0; w < 4; w++) dst[w] = xp[w];
                for (const auto& b : nb) if (rng() & 1) for (int w = 0; w < 4; w++) dst[w] ^= b[w];
            }
            for (int w = 0; w < 4; w++) K12[t][w] = K0[t][w]^K1[t][w]^K2[t][w];
        }
        vector<pair<vector<int>, u64>> cur_jobs = jobs0;
        if (iter >= 1) cur_jobs.insert(cur_jobs.end(), jobs1.begin(), jobs1.end());

        struct NewEq { u64 v[4]; int rhs; };
        vector<NewEq> new_eqs;
        int mis = 0;
        #pragma omp parallel for schedule(dynamic) reduction(+:mis)
        for (int ji = 0; ji < (int)cur_jobs.size(); ji++) {
            const auto& c = cur_jobs[ji].first; u64 bw = cur_jobs[ji].second;
            u64 lin_m[4]={~0ULL,~0ULL,~0ULL,~0ULL}, const_m[4]={~0ULL,~0ULL,~0ULL,~0ULL};
            for (int t = 0; t < 36; t++) {
                auto f0  = cube_sum_seq(K0[t],  bw, c, N);
                auto f1  = cube_sum_seq(K1[t],  bw, c, N);
                auto f2  = cube_sum_seq(K2[t],  bw, c, N);
                auto f12 = cube_sum_seq(K12[t], bw, c, N);
                for (int w = 0; w < 4; w++) {
                    lin_m[w]   &= ~(f0.w[w]^f1.w[w]^f2.w[w]^f12.w[w]);
                    const_m[w] &= ~((f0.w[w]^f1.w[w]) | (f0.w[w]^f2.w[w]) | (f0.w[w]^f12.w[w]));
                }
            }
            vector<int> obs;
            for (int w = 0; w < 4; w++) {
                u64 m = lin_m[w] & ~const_m[w];
                while (m) { int b = __builtin_ctzll(m); obs.push_back(w*64 + b); m &= m - 1; }
            }
            if (obs.empty()) continue;
            auto f_xp  = cube_sum_seq(xp,        bw, c, N);
            auto f_sec = cube_sum_seq(secret_sk, bw, c, N);
            vector<array<u64,4>> coeffs(obs.size(), {0,0,0,0});
            for (int j = 0; j < dim; j++) {
                u64 kp[4]; for (int w = 0; w < 4; w++) kp[w] = xp[w] ^ nb[j][w];
                auto fk = cube_sum_seq(kp, bw, c, N);
                for (int oi = 0; oi < (int)obs.size(); oi++) {
                    int ob = obs[oi], w = ob/64, b = ob%64;
                    if (((fk.w[w] ^ f_xp.w[w]) >> b) & 1) coeffs[oi][fcol[j]/64] |= (1ULL << (fcol[j]%64));
                }
            }
            vector<NewEq> loc;
            for (int oi = 0; oi < (int)obs.size(); oi++) {
                int ob = obs[oi], w = ob/64, b = ob%64;
                int c0 = (f_xp.w[w] >> b) & 1;
                int actual = (f_sec.w[w] >> b) & 1;
                int pred = c0;
                for (int ww = 0; ww < 4; ww++) pred ^= (__builtin_popcountll(coeffs[oi][ww] & secret_sk[ww]) & 1);
                if (pred != actual) mis++;
                NewEq ne; for (int ww = 0; ww < 4; ww++) ne.v[ww] = coeffs[oi][ww]; ne.rhs = actual ^ c0;
                loc.push_back(ne);
            }
            #pragma omp critical
            for (auto& ne : loc) new_eqs.push_back(ne);
        }
        total_eqs += new_eqs.size(); total_mis += mis;
        int prev_r = piv.size();
        for (const auto& ne : new_eqs) {
            Row r; for (int w = 0; w < 4; w++) r.v[w] = ne.v[w]; r.rhs = ne.rhs;
            while (true) {
                int p = msb256(r.v); if (p < 0) break;
                auto it = piv.find(p);
                if (it == piv.end()) { piv[p] = r; break; }
                for (int w = 0; w < 4; w++) r.v[w] ^= it->second.v[w];
                r.rhs ^= it->second.rhs;
            }
        }
        if ((int)piv.size() == prev_r) break;
    }
    // Finish remaining free bits by exact exhaustive check against target_y0, target_y1!
    vector<array<u64,4>> nb; u64 xp[4]; vector<int> fcol;
    build_nullspace(piv, nb, xp, fcol);
    int dim = nb.size();
    u64 rec_sk[4] = {0,0,0,0};
    atomic<bool> found{false};
    #pragma omp parallel for schedule(static)
    for (u64 m = 0; m < (1ULL << dim); m++) {
        if (found.load(memory_order_relaxed)) continue;
        u64 cand[4] = {xp[0], xp[1], xp[2], xp[3]};
        for (int j = 0; j < dim; j++) if ((m >> j) & 1) for (int w = 0; w < 4; w++) cand[w] ^= nb[j][w];
        auto y0 = eval_prf(cand, 0, N);
        if (y0.w[0] == target_y0.w[0] && y0.w[1] == target_y0.w[1] && y0.w[2] == target_y0.w[2] && y0.w[3] == target_y0.w[3]) {
            auto y1 = eval_prf(cand, 1, N);
            if (y1.w[0] == target_y1.w[0] && y1.w[1] == target_y1.w[1] && y1.w[2] == target_y1.w[2] && y1.w[3] == target_y1.w[3]) {
                #pragma omp critical
                if (!found.exchange(true)) for (int w = 0; w < 4; w++) rec_sk[w] = cand[w];
            }
        }
    }
    bool exact = found.load() && memcmp(rec_sk, secret_sk, 32) == 0;
    double dt = chrono::duration<double>(chrono::steady_clock::now() - t0).count();
    cout << "[VERIFIED LIVE N=" << N << "] eqs=" << total_eqs << " mis=" << total_mis
         << " linear_rank=" << piv.size() << "/256 + 2^" << dim << " tail => EXACT 256/256-BIT sk_seed RECOVERED="
         << (exact ? "TRUE" : "FALSE") << " in " << fixed << setprecision(2) << dt << "s!!" << endl;
    assert(exact);
}

int main() {
    vector<int> all19 = {0,1,2,3,4,6,7,8,9,10,11,12,13,14,15,16,17,18,19};
    vector<pair<int,int>> pairs = {{0,9},{1,10},{2,11},{3,12},{4,13},{6,15},{7,16},{8,17}};

    // N = 2: 2-D cubes (iter 0) + 1-D cubes (iter 1)
    vector<pair<vector<int>, u64>> j2_0, j2_1;
    for (int i = 0; i < 19; i++) for (int j = i+1; j < 19; j++) j2_0.push_back({{all19[i], all19[j]}, 0});
    for (int i = 0; i < 19; i++) j2_1.push_back({{all19[i]}, 0});
    recover_full_sk(2, j2_0, j2_1);

    // N = 3: 5-D (2p+1) cubes (iter 0) + 4-D (2p) cubes (iter 1)
    vector<pair<vector<int>, u64>> j3_0, j3_1;
    for (int i = 0; i < 8; i++) for (int j = i+1; j < 8; j++) {
        vector<int> bc = {pairs[i].first, pairs[i].second, pairs[j].first, pairs[j].second};
        j3_1.push_back({bc, 0});
        for (int b : {14, 18, 19}) { auto c = bc; c.push_back(b); j3_0.push_back({c, 0}); }
    }
    recover_full_sk(3, j3_0, j3_1);

    // N = 4: 12-D (6p x16off) cubes (iter 0) + 11-D (5p+1) cubes (iter >= 1)
    vector<pair<vector<int>, u64>> j4_0, j4_1;
    for (int i = 0; i < 8; i++) for (int j = i+1; j < 8; j++) {
        vector<int> c;
        for (int k = 0; k < 8; k++) if (k != i && k != j) { c.push_back(pairs[k].first); c.push_back(pairs[k].second); }
        vector<int> rem = {pairs[i].first, pairs[i].second, pairs[j].first, pairs[j].second, 14, 18, 19};
        for (int om = 0; om < 128; om += 8) {
            u64 bw = 0; for (int b = 0; b < 7; b++) if ((om >> b) & 1) bw |= (1ULL << rem[b]);
            j4_0.push_back({c, bw});
        }
    }
    for (int i = 0; i < 8; i++) for (int j = i+1; j < 8; j++) for (int k = j+1; k < 8; k++) {
        vector<int> c;
        for (int t = 0; t < 8; t++) if (t != i && t != j && t != k) { c.push_back(pairs[t].first); c.push_back(pairs[t].second); }
        c.push_back(pairs[i].first);
        j4_1.push_back({c, 0});
    }
    recover_full_sk(4, j4_0, j4_1);
}
