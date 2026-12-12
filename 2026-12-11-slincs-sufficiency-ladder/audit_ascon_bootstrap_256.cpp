#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
using u64 = uint64_t;
static const u64 ASCON_RC[12] = {0xf0,0xe1,0xd2,0xc3,0xb4,0xa5,0x96,0x87,0x78,0x69,0x5a,0x4b};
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
static inline u64 inv_L0(u64 y) { u64 x=0; for (int i=0;i<64;i++) if (__builtin_parityll(invL0_rows[i]&y)) x|=(1ULL<<i); return x; }

// Ascon-Hash256(sk_seed || tweak): after absorbing 256-bit sk_seed (4 calls to p^N),
// state is 320-bit secret (s0, s1, s2, s3, s4); then x0 = s0 ^ tweak, run p^N, output = inv_L0(x0)!
// (Also check 256-bit key in x1..x4 with x0 = tweak directly, i.e., 256 unknown bits instead of 320!)
static inline u64 ascon_h256(const u64 s[5], u64 tw, int N) {
    u64 x0=s[0]^tw, x1=s[1], x2=s[2], x3=s[3], x4=s[4];
    for (int r=0;r<N;r++) {
        x2 ^= ASCON_RC[r]; x0^=x4; x4^=x3; x2^=x1;
        u64 t0=(~x0)&x1, t1=(~x1)&x2, t2=(~x2)&x3, t3=(~x3)&x4, t4=(~x4)&x0;
        x0^=t1; x1^=t2; x2^=t3; x3^=t4; x4^=t0; x1^=x0; x0^=x4; x3^=x2; x2=~x2;
        x0^=rotr(x0,19)^rotr(x0,28); x1^=rotr(x1,61)^rotr(x1,39);
        x2^=rotr(x2, 1)^rotr(x2, 6); x3^=rotr(x3,10)^rotr(x3,17); x4^=rotr(x4, 7)^rotr(x4,41);
    }
    return inv_L0(x0);
}
struct Row320 { u64 v[5]; int rhs; };
static inline int msb320(const u64 v[5]) { for (int w=4;w>=0;w--) if (v[w]) return w*64+63-__builtin_clzll(v[w]); return -1; }
void build_ns320(const map<int, Row320>& piv, vector<array<u64,5>>& nb, u64 xp[5], vector<int>& fcol, int nbits) {
    map<int, Row320> rref = piv; vector<int> pcols; for (auto& kv : rref) pcols.push_back(kv.first);
    for (int i=0;i<(int)pcols.size();i++) {
        int pc=pcols[i];
        for (int j=i+1;j<(int)pcols.size();j++) {
            int hc=pcols[j];
            if ((rref[hc].v[pc/64]>>(pc%64))&1) {
                for (int w=0;w<5;w++) rref[hc].v[w]^=rref[pc].v[w]; rref[hc].rhs^=rref[pc].rhs;
            }
        }
    }
    for (int w=0;w<5;w++) xp[w]=0;
    for (auto& kv : rref) if (kv.second.rhs) xp[kv.first/64]|=(1ULL<<(kv.first%64));
    nb.clear(); fcol.clear();
    for (int f=0;f<nbits;f++) {
        if (rref.count(f)) continue;
        fcol.push_back(f); array<u64,5> b={0,0,0,0,0}; b[f/64]|=(1ULL<<(f%64));
        for (auto& kv : rref) if ((kv.second.v[f/64]>>(f%64))&1) b[kv.first/64]|=(1ULL<<(kv.first%64));
        nb.push_back(b);
    }
}

void bootstrap_h256(int N, vector<int> dims, bool fix_s0) {
    int nbits = fix_s0 ? 256 : 320;
    mt19937_64 rng(9900 + N*37 + (fix_s0 ? 1 : 0));
    u64 sk[5] = { fix_s0 ? 0ULL : rng(), rng(), rng(), rng(), rng() };
    // Shift indexing so active secret bits are 0..nbits-1 (if fix_s0, map bit b -> word 1+b/64)
    auto to_st = [&](const u64 x[5], u64 st[5]) {
        if (fix_s0) { st[0]=0; for (int w=0;w<4;w++) st[w+1]=x[w]; }
        else        { for (int w=0;w<5;w++) st[w]=x[w]; }
    };
    u64 sk_x[5]={0};
    if (fix_s0) { for (int w=0;w<4;w++) sk_x[w]=sk[w+1]; } else { for (int w=0;w<5;w++) sk_x[w]=sk[w]; }

    vector<int> p19 = {0,1,2,3,4,6,7,8,9,10,11,12,13,14,15,16,17,18,19};
    vector<pair<vector<int>, u64>> jobs;
    for (int d : dims) {
        int lim = (d <= 8) ? 200 : 120;
        for (int k=0;k<lim;k++) {
            vector<int> p=p19; shuffle(p.begin(),p.end(),rng);
            vector<int> cb(p.begin(), p.begin()+d); sort(cb.begin(), cb.end());
            u64 bw=0; for (int i=d;i<19;i++) if (rng()&1) bw|=(1ULL<<p[i]);
            jobs.push_back({cb, bw});
        }
    }
    auto csum = [&](const u64 x[5], u64 bw, const vector<int>& cb) {
        u64 st[5]; to_st(x, st);
        u64 acc=0; int d=cb.size(); u64 tot=1ULL<<d;
        for (u64 m=0;m<tot;m++) {
            u64 tw=bw; for (int i=0;i<d;i++) if ((m>>i)&1) tw^=(1ULL<<cb[i]);
            acc ^= ascon_h256(st, tw, N);
        }
        return acc;
    };
    map<int, Row320> piv; int tot_mis=0;
    for (int iter=0; iter<5; iter++) {
        vector<array<u64,5>> nb; u64 xp[5]; vector<int> fcol;
        build_ns320(piv, nb, xp, fcol, nbits);
        int dim = nb.size(); if (dim == 0) break;
        u64 K0[32][5], K1[32][5], K2[32][5], K12[32][5];
        for (int t=0;t<32;t++) {
            for (int a=0;a<3;a++) {
                u64* dst=(a==0)?K0[t]:(a==1)?K1[t]:K2[t]; for (int w=0;w<5;w++) dst[w]=xp[w];
                for (auto& b:nb) if (rng()&1) for (int w=0;w<5;w++) dst[w]^=b[w];
            }
            for (int w=0;w<5;w++) K12[t][w]=K0[t][w]^K1[t][w]^K2[t][w];
        }
        vector<Row320> neqs; int mis=0;
        #pragma omp parallel for schedule(dynamic) reduction(+:mis)
        for (int ji=0;ji<(int)jobs.size();ji++) {
            const auto& cb=jobs[ji].first; u64 bw=jobs[ji].second;
            u64 lm=~0ULL, cm=~0ULL;
            for (int t=0;t<32;t++) {
                u64 f0=csum(K0[t],bw,cb), f1=csum(K1[t],bw,cb), f2=csum(K2[t],bw,cb), f12=csum(K12[t],bw,cb);
                lm &= ~(f0^f1^f2^f12); cm &= ~((f0^f1)|(f0^f2)|(f0^f12));
            }
            u64 m = lm & ~cm; if (!m) continue;
            vector<int> obs; while (m) { obs.push_back(__builtin_ctzll(m)); m &= m-1; }
            u64 fxp=csum(xp,bw,cb), fs=csum(sk_x,bw,cb);
            vector<array<u64,5>> coeffs(obs.size(), {0,0,0,0,0});
            for (int j=0;j<dim;j++) {
                u64 kp[5]; for (int w=0;w<5;w++) kp[w]=xp[w]^nb[j][w];
                u64 fk=csum(kp,bw,cb);
                for (int oi=0;oi<(int)obs.size();oi++)
                    if (((fk^fxp)>>obs[oi])&1) coeffs[oi][fcol[j]/64]|=(1ULL<<(fcol[j]%64));
            }
            vector<Row320> loc;
            for (int oi=0;oi<(int)obs.size();oi++) {
                int c0=(fxp>>obs[oi])&1, act=(fs>>obs[oi])&1, pred=c0;
                for (int w=0;w<5;w++) pred^=(__builtin_popcountll(coeffs[oi][w]&sk_x[w])&1);
                if (pred!=act) mis++;
                Row320 r; for (int w=0;w<5;w++) r.v[w]=coeffs[oi][w]; r.rhs=act^c0; loc.push_back(r);
            }
            #pragma omp critical
            for (auto& r:loc) neqs.push_back(r);
        }
        tot_mis += mis;
        int pr = piv.size();
        for (auto r : neqs) {
            while (true) {
                int p=msb320(r.v); if (p<0) break;
                auto it=piv.find(p); if (it==piv.end()) { piv[p]=r; break; }
                for (int w=0;w<5;w++) r.v[w]^=it->second.v[w]; r.rhs^=it->second.rhs;
            }
        }
        if ((int)piv.size() == pr) break;
    }
    cout << "[" << (fix_s0 ? "Ascon-256key (x0=tw, x1..x4=256b sk)" : "Ascon-Hash256 (320b secret state)")
         << " N=" << N << "] mis=" << tot_mis << " => RECOVERED RANK = " << piv.size() << " / " << nbits
         << " (remaining = 2^" << (nbits - piv.size()) << ")" << endl;
}

int main() {
    init_invL0();
    cout << "=== 1. Ascon-256key (x0=tweak, x1..x4=256-bit sk_seed) ITERATIVE CUBE-BOOTSTRAP ===" << endl;
    bootstrap_h256(2, {2, 1}, true);
    bootstrap_h256(3, {4, 3, 2, 1}, true);
    bootstrap_h256(4, {8, 7, 6, 5}, true);
    cout << "\n=== 2. Ascon-Hash256(sk_seed || tweak) (320-bit secret state s0..s4) ITERATIVE CUBE-BOOTSTRAP ===" << endl;
    bootstrap_h256(2, {2, 1}, false);
    bootstrap_h256(3, {4, 3, 2, 1}, false);
    bootstrap_h256(4, {8, 7, 6, 5}, false);
}
