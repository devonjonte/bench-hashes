#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
using u64 = uint64_t;
static const u64 ASCON_RC[12] = {0xf0,0xe1,0xd2,0xc3,0xb4,0xa5,0x96,0x87,0x78,0x69,0x5a,0x4b};
static const u64 ASCON_IV = 0x80400c0600000000ULL;
static inline u64 rotr(u64 x, int n) { return (x >> n) | (x << (64 - n)); }
static u64 invL0_rows[64];
void init_invL0() {
    u64 M[64], I[64];
    for (int i=0;i<64;i++) { M[i]=(1ULL<<i)|(1ULL<<((i+19)%64))|(1ULL<<((i+28)%64)); I[i]=1ULL<<i; }
    for (int col=0;col<64;col++) {
        int piv=col; while (!((M[piv]>>col)&1)) piv++;
        swap(M[col],M[piv]); swap(I[col],I[piv]);
        for (int r=0;r<64;r++) if (r!=col && ((M[r]>>col)&1)) { M[r]^=M[col]; I[r]^=I[col]; }
    }
    for (int i=0;i<64;i++) invL0_rows[i]=I[i];
}
static inline u64 inv_L0(u64 y) {
    u64 x=0; for (int i=0;i<64;i++) if (__builtin_parityll(invL0_rows[i]&y)) x|=(1ULL<<i); return x;
}
static inline u64 ascon128_prf(const u64 k[2], u64 tw, int N) {
    // Official Ascon-128 / Ascon-PRF init: x0 = IV, x1 = K0, x2 = K1, x3 = 0 (or P), x4 = tweak!
    u64 x0 = ASCON_IV, x1 = k[0], x2 = k[1], x3 = 0, x4 = tw;
    for (int r=0;r<N;r++) {
        x2 ^= ASCON_RC[r];
        x0^=x4; x4^=x3; x2^=x1;
        u64 t0=(~x0)&x1, t1=(~x1)&x2, t2=(~x2)&x3, t3=(~x3)&x4, t4=(~x4)&x0;
        x0^=t1; x1^=t2; x2^=t3; x3^=t4; x4^=t0;
        x1^=x0; x0^=x4; x3^=x2; x2=~x2;
        x0^=rotr(x0,19)^rotr(x0,28); x1^=rotr(x1,61)^rotr(x1,39);
        x2^=rotr(x2, 1)^rotr(x2, 6); x3^=rotr(x3,10)^rotr(x3,17); x4^=rotr(x4, 7)^rotr(x4,41);
    }
    return inv_L0(x0); // first 64-bit output word (peeled by public inv_L0!)
}
static inline u64 csum(const u64 k[2], u64 bw, const vector<int>& cb, int N) {
    int d=cb.size(); u64 tot=1ULL<<d; u64 acc=0;
    for (u64 m=0;m<tot;m++) {
        u64 tw=bw; for (int i=0;i<d;i++) if ((m>>i)&1) tw^=(1ULL<<cb[i]);
        acc ^= ascon128_prf(k, tw, N);
    }
    return acc;
}
struct Row128 { u64 v[2]; int rhs; };
static inline int msb128(const u64 v[2]) {
    if (v[1]) return 64 + 63 - __builtin_clzll(v[1]);
    if (v[0]) return 63 - __builtin_clzll(v[0]);
    return -1;
}

void test_ascon128(int N, int d, const vector<int>& pool, int max_cubes) {
    mt19937_64 rng(20261212 + N*73);
    u64 sk[2] = {rng(), rng()};
    vector<pair<vector<int>, u64>> jobs;
    int P = pool.size();
    if (P - d == 3) {
        for (int a=0;a<P && (int)jobs.size()<max_cubes;a++)
            for (int b=a+1;b<P && (int)jobs.size()<max_cubes;b++)
                for (int c=b+1;c<P && (int)jobs.size()<max_cubes;c++) {
                    vector<int> cb; for (int i=0;i<P;i++) if (i!=a&&i!=b&&i!=c) cb.push_back(pool[i]);
                    jobs.push_back({cb, 0});
                }
    } else {
        for (int k=0;k<max_cubes;k++) {
            vector<int> p=pool; shuffle(p.begin(),p.end(),rng);
            vector<int> cb(p.begin(), p.begin()+d); sort(cb.begin(), cb.end());
            jobs.push_back({cb, 0});
        }
    }
    u64 K0[36][2], K1[36][2], K2[36][2], K12[36][2];
    for (int t=0;t<36;t++) for (int i=0;i<2;i++) { K0[t][i]=rng(); K1[t][i]=rng(); K2[t][i]=rng(); K12[t][i]=K0[t][i]^K1[t][i]^K2[t][i]; }
    vector<Row128> eqs; int mis = 0;
    #pragma omp parallel for schedule(dynamic) reduction(+:mis)
    for (int ji=0;ji<(int)jobs.size();ji++) {
        const auto& cb=jobs[ji].first; u64 bw=jobs[ji].second;
        u64 lm=~0ULL, cm=~0ULL;
        for (int t=0;t<36;t++) {
            u64 f0=csum(K0[t],bw,cb,N), f1=csum(K1[t],bw,cb,N), f2=csum(K2[t],bw,cb,N), f12=csum(K12[t],bw,cb,N);
            lm &= ~(f0^f1^f2^f12); cm &= ~((f0^f1)|(f0^f2)|(f0^f12));
        }
        u64 m = lm & ~cm;
        if (!m) continue;
        vector<int> obs; while (m) { obs.push_back(__builtin_ctzll(m)); m &= m-1; }
        u64 z0[2]={0,0}; u64 fz=csum(z0,bw,cb,N), fs=csum(sk,bw,cb,N);
        vector<array<u64,2>> coeffs(obs.size(), {0,0});
        for (int kb=0;kb<128;kb++) {
            u64 ek[2]={0,0}; ek[kb/64]=1ULL<<(kb%64);
            u64 fk=csum(ek,bw,cb,N);
            for (int oi=0;oi<(int)obs.size();oi++)
                if (((fk^fz)>>obs[oi])&1) coeffs[oi][kb/64]|=(1ULL<<(kb%64));
        }
        vector<Row128> loc;
        for (int oi=0;oi<(int)obs.size();oi++) {
            int c0=(fz>>obs[oi])&1, act=(fs>>obs[oi])&1, pred=c0;
            for (int w=0;w<2;w++) pred^=(__builtin_popcountll(coeffs[oi][w]&sk[w])&1);
            if (pred!=act) mis++;
            Row128 r; r.v[0]=coeffs[oi][0]; r.v[1]=coeffs[oi][1]; r.rhs=act^c0;
            loc.push_back(r);
        }
        #pragma omp critical
        for (auto& r : loc) eqs.push_back(r);
    }
    map<int, Row128> piv;
    for (auto r : eqs) {
        while (true) {
            int p=msb128(r.v); if (p<0) break;
            auto it=piv.find(p);
            if (it==piv.end()) { piv[p]=r; break; }
            r.v[0]^=it->second.v[0]; r.v[1]^=it->second.v[1]; r.rhs^=it->second.rhs;
        }
    }
    cout << "[Ascon-128 PRF N=" << N << " d=" << d << " (" << jobs.size() << " cubes)] eqs=" << eqs.size() << " mis=" << mis
         << " => EXACT 128-bit key RANK = " << piv.size() << " / 128  (remaining brute-force = 2^" << (128 - piv.size()) << " << 2^128!!)" << endl;
}

int main() {
    init_invL0();
    vector<int> p19 = {0,1,2,3,4,6,7,8,9,10,11,12,13,14,15,16,17,18,19};
    test_ascon128(2, 2, p19, 150);
    test_ascon128(3, 4, p19, 300);
    test_ascon128(4, 8, p19, 400);
    test_ascon128(5, 16, p19, 400);
    // Also test N=6 d=19 (all 19 Layer-2 bits) on Ascon-128!
    mt19937_64 rng(999);
    u64 zm=~0ULL, cm=~0ULL, lm=~0ULL;
    for (int t=0;t<16;t++) {
        u64 k0[2]={rng(),rng()}, k1[2]={rng(),rng()}, k2[2]={rng(),rng()}, k12[2]={k0[0]^k1[0]^k2[0], k0[1]^k1[1]^k2[1]};
        u64 f0=csum(k0,0,p19,6), f1=csum(k1,0,p19,6), f2=csum(k2,0,p19,6), f12=csum(k12,0,p19,6);
        zm &= ~(f0|f1|f2|f12); cm &= ~((f0^f1)|(f0^f2)|(f0^f12)); lm &= ~(f0^f1^f2^f12);
    }
    cout << "[Ascon-128 PRF N=6 d=19 (16 trials)] ZERO=" << __builtin_popcountll(zm) << "/64 CONST="
         << __builtin_popcountll(cm) << "/64 TRUE-LIN=" << __builtin_popcountll(lm & ~cm) << "/64" << endl;
}
