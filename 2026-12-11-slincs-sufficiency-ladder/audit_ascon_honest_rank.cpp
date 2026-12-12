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

// Ascon-128 PRF: x0=IV, x1=K0, x2=K1, x3=0, x4=tw; return inv_L0(x0) after N rounds!
static inline u64 ascon128(u64 k0, u64 k1, u64 tw, int N) {
    u64 x0=0x80400c0600000000ULL, x1=k0, x2=k1, x3=0, x4=tw;
    for (int r=0;r<N;r++) {
        x2 ^= ASCON_RC[r]; x0^=x4; x4^=x3; x2^=x1;
        u64 t0=(~x0)&x1, t1=(~x1)&x2, t2=(~x2)&x3, t3=(~x3)&x4, t4=(~x4)&x0;
        x0^=t1; x1^=t2; x2^=t3; x3^=t4; x4^=t0; x1^=x0; x0^=x4; x3^=x2; x2=~x2;
        x0^=rotr(x0,19)^rotr(x0,28); x1^=rotr(x1,61)^rotr(x1,39);
        x2^=rotr(x2, 1)^rotr(x2, 6); x3^=rotr(x3,10)^rotr(x3,17); x4^=rotr(x4, 7)^rotr(x4,41);
    }
    return inv_L0(x0);
}

// Also test Ascon-128 PRF returning ALL 128 output bits (x0, x1) (or 256b = 4 squeezes) — wait: in Ascon-PRF, tag is squeezed from x0, then p^N, x0!
// Let us check BOTH: (1) ONLY x0 (64b after N rounds), (2) FULL Iterative Cube-Bootstrap on Ascon-128 (128-bit key) at N=2, 3, 4!
struct Row128 { u64 v[2]; int rhs; };
static inline int msb128(const u64 v[2]) { return v[1] ? 64+63-__builtin_clzll(v[1]) : (v[0] ? 63-__builtin_clzll(v[0]) : -1); }
void build_ns128(const map<int, Row128>& piv, vector<array<u64,2>>& nb, u64 xp[2], vector<int>& fcol) {
    map<int, Row128> rref = piv; vector<int> pcols; for (auto& kv : rref) pcols.push_back(kv.first);
    for (int i=0;i<(int)pcols.size();i++) {
        int pc=pcols[i];
        for (int j=i+1;j<(int)pcols.size();j++) {
            int hc=pcols[j];
            if ((rref[hc].v[pc/64]>>(pc%64))&1) {
                rref[hc].v[0]^=rref[pc].v[0]; rref[hc].v[1]^=rref[pc].v[1]; rref[hc].rhs^=rref[pc].rhs;
            }
        }
    }
    xp[0]=xp[1]=0; for (auto& kv : rref) if (kv.second.rhs) xp[kv.first/64]|=(1ULL<<(kv.first%64));
    nb.clear(); fcol.clear();
    for (int f=0;f<128;f++) {
        if (rref.count(f)) continue;
        fcol.push_back(f); array<u64,2> b={0,0}; b[f/64]|=(1ULL<<(f%64));
        for (auto& kv : rref) if ((kv.second.v[f/64]>>(f%64))&1) b[kv.first/64]|=(1ULL<<(kv.first%64));
        nb.push_back(b);
    }
}

void bootstrap_ascon128(int N, vector<int> dims) {
    mt19937_64 rng(20261212 + N*101);
    u64 sk[2] = {rng(), rng()};
    vector<int> p19 = {0,1,2,3,4,6,7,8,9,10,11,12,13,14,15,16,17,18,19};
    vector<pair<vector<int>, u64>> jobs;
    for (int d : dims) {
        int lim = (d <= 8) ? 200 : 120;
        for (int k=0;k<lim;k++) {
            vector<int> p=p19; shuffle(p.begin(),p.end(),rng);
            vector<int> cb(p.begin(), p.begin()+d); sort(cb.begin(), cb.end());
            u64 bw = 0;
            for (int i=d;i<19;i++) if (rng()&1) bw |= (1ULL<<p[i]);
            jobs.push_back({cb, bw});
        }
    }
    auto csum = [&](const u64 k[2], u64 bw, const vector<int>& cb) {
        u64 acc=0; int d=cb.size(); u64 tot=1ULL<<d;
        for (u64 m=0;m<tot;m++) {
            u64 tw=bw; for (int i=0;i<d;i++) if ((m>>i)&1) tw^=(1ULL<<cb[i]);
            acc ^= ascon128(k[0], k[1], tw, N);
        }
        return acc;
    };
    map<int, Row128> piv; int tot_mis=0;
    for (int iter=0; iter<5; iter++) {
        vector<array<u64,2>> nb; u64 xp[2]; vector<int> fcol;
        build_ns128(piv, nb, xp, fcol);
        int dim = nb.size(); if (dim == 0) break;
        u64 K0[32][2], K1[32][2], K2[32][2], K12[32][2];
        for (int t=0;t<32;t++) {
            for (int a=0;a<3;a++) {
                u64* dst=(a==0)?K0[t]:(a==1)?K1[t]:K2[t]; dst[0]=xp[0]; dst[1]=xp[1];
                for (auto& b:nb) if (rng()&1) { dst[0]^=b[0]; dst[1]^=b[1]; }
            }
            K12[t][0]=K0[t][0]^K1[t][0]^K2[t][0]; K12[t][1]=K0[t][1]^K1[t][1]^K2[t][1];
        }
        vector<Row128> neqs; int mis=0;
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
            u64 fxp=csum(xp,bw,cb), fs=csum(sk,bw,cb);
            vector<array<u64,2>> coeffs(obs.size(), {0,0});
            for (int j=0;j<dim;j++) {
                u64 kp[2]={xp[0]^nb[j][0], xp[1]^nb[j][1]};
                u64 fk=csum(kp,bw,cb);
                for (int oi=0;oi<(int)obs.size();oi++)
                    if (((fk^fxp)>>obs[oi])&1) coeffs[oi][fcol[j]/64]|=(1ULL<<(fcol[j]%64));
            }
            vector<Row128> loc;
            for (int oi=0;oi<(int)obs.size();oi++) {
                int c0=(fxp>>obs[oi])&1, act=(fs>>obs[oi])&1, pred=c0;
                pred^=(__builtin_popcountll(coeffs[oi][0]&sk[0])&1)^(__builtin_popcountll(coeffs[oi][1]&sk[1])&1);
                if (pred!=act) mis++;
                Row128 r; r.v[0]=coeffs[oi][0]; r.v[1]=coeffs[oi][1]; r.rhs=act^c0; loc.push_back(r);
            }
            #pragma omp critical
            for (auto& r:loc) neqs.push_back(r);
        }
        tot_mis += mis;
        int pr = piv.size();
        for (auto r : neqs) {
            while (true) {
                int p=msb128(r.v); if (p<0) break;
                auto it=piv.find(p); if (it==piv.end()) { piv[p]=r; break; }
                r.v[0]^=it->second.v[0]; r.v[1]^=it->second.v[1]; r.rhs^=it->second.rhs;
            }
        }
        if ((int)piv.size() == pr) break;
    }
    cout << "[BOOTSTRAP Ascon-128 (128b key) N=" << N << "] mis=" << tot_mis
         << " => EXACT RECOVERED KEY RANK = " << piv.size() << " / 128  (remaining brute-force = 2^" << (128 - piv.size()) << ")" << endl;
}

// Now ALSO check Ascon-Hash256 (320-bit secret state (s0..s4), x0 = s0 ^ tw):
// How many of the 320 secret state bits are EVER touched by 1-bit/low-support superpolys at N=5 across 16 diverse 16-D cubes?
void check_hash256_n5_total_bits() {
    vector<int> p19 = {0,1,2,3,4,6,7,8,9,10,11,12,13,14,15,16,17,18,19};
    set<int> touched; int eqs_le6 = 0, eqs_1b = 0;
    for (int d0=0; d0<16; d0++) {
        vector<int> c2;
        for (int i=0;i<19;i++) if (i!=d0 && i!=((d0+5)%19) && i!=((d0+11)%19)) c2.push_back(p19[i]);
        u64 sm[64][5] = {{0}};
        #pragma omp parallel for schedule(dynamic)
        for (int sb=0;sb<320;sb++) {
            mt19937_64 r2(44000 + d0*500 + sb); u64 chg=0;
            for (int t=0;t<8;t++) {
                u64 s[5]={r2(),r2(),r2(),r2(),r2()};
                auto cs = [&](const u64 st[5]) {
                    u64 acc=0;
                    for (u64 m=0;m<(1ULL<<16);m++) {
                        u64 tw=0; for (int i=0;i<16;i++) if ((m>>i)&1) tw|=(1ULL<<c2[i]);
                        u64 x0=st[0]^tw, x1=st[1], x2=st[2], x3=st[3], x4=st[4];
                        for (int r=0;r<5;r++) {
                            x2^=ASCON_RC[r]; x0^=x4; x4^=x3; x2^=x1;
                            u64 t0=(~x0)&x1, t1=(~x1)&x2, t2=(~x2)&x3, t3=(~x3)&x4, t4=(~x4)&x0;
                            x0^=t1; x1^=t2; x2^=t3; x3^=t4; x4^=t0; x1^=x0; x0^=x4; x3^=x2; x2=~x2;
                            x0^=rotr(x0,19)^rotr(x0,28); x1^=rotr(x1,61)^rotr(x1,39);
                            x2^=rotr(x2, 1)^rotr(x2, 6); x3^=rotr(x3,10)^rotr(x3,17); x4^=rotr(x4, 7)^rotr(x4,41);
                        }
                        acc ^= inv_L0(x0);
                    }
                    return acc;
                };
                u64 f1 = cs(s); s[sb/64] ^= (1ULL<<(sb%64)); chg |= (f1 ^ cs(s));
            }
            #pragma omp critical
            for (int b=0;b<64;b++) if ((chg>>b)&1) sm[b][sb/64] |= (1ULL<<(sb%64));
        }
        for (int b=0;b<64;b++) {
            int cnt=0; for (int w=0;w<5;w++) cnt+=__builtin_popcountll(sm[b][w]);
            if (cnt == 1) eqs_1b++;
            if (cnt >= 1 && cnt <= 6) {
                eqs_le6++;
                for (int sb=0;sb<320;sb++) if ((sm[b][sb/64]>>(sb%64))&1) touched.insert(sb);
            }
        }
    }
    cout << "[Ascon-Hash256 (320b secret state) N=5 across 16 16-D cubes] 1-bit eqs=" << eqs_1b
         << ", <=6-bit eqs=" << eqs_le6 << " touching ONLY " << touched.size() << " / 320 state bits (remaining >= 2^" << (320 - touched.size()) << " >> 2^128!!)" << endl;
}

int main() {
    init_invL0();
    bootstrap_ascon128(2, {2, 1});
    bootstrap_ascon128(3, {4, 3, 2, 1});
    bootstrap_ascon128(4, {8, 7, 6, 5});
    check_hash256_n5_total_bits();
}
