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
static inline u64 inv_L0(u64 y) {
    u64 x=0; for (int i=0;i<64;i++) if (__builtin_parityll(invL0_rows[i]&y)) x|=(1ULL<<i); return x;
}
static inline u64 ascon_eval(const u64 k[2], u64 tw, int N, int mode) {
    u64 x0, x1 = k[0], x2 = k[1], x3, x4;
    if (mode == 0) { x0 = 0x80400c0600000000ULL; x3 = 0; x4 = tw; }
    else           { x0 = tw; x3 = 0x0123456789abcdefULL; x4 = 0xfedcba9876543210ULL; }
    for (int r=0;r<N;r++) {
        x2 ^= ASCON_RC[r];
        x0^=x4; x4^=x3; x2^=x1;
        u64 t0=(~x0)&x1, t1=(~x1)&x2, t2=(~x2)&x3, t3=(~x3)&x4, t4=(~x4)&x0;
        x0^=t1; x1^=t2; x2^=t3; x3^=t4; x4^=t0;
        x1^=x0; x0^=x4; x3^=x2; x2=~x2;
        x0^=rotr(x0,19)^rotr(x0,28); x1^=rotr(x1,61)^rotr(x1,39);
        x2^=rotr(x2, 1)^rotr(x2, 6); x3^=rotr(x3,10)^rotr(x3,17); x4^=rotr(x4, 7)^rotr(x4,41);
    }
    return inv_L0(x0);
}
static inline u64 csum(const u64 k[2], const vector<int>& cb, int N, int mode) {
    int d=cb.size(); u64 tot=1ULL<<d; u64 acc=0;
    for (u64 m=0;m<tot;m++) {
        u64 tw=0; for (int i=0;i<d;i++) if ((m>>i)&1) tw|=(1ULL<<cb[i]);
        acc ^= ascon_eval(k, tw, N, mode);
    }
    return acc;
}
void check_mode(const string& name, int mode) {
    vector<int> p19 = {0,1,2,3,4,6,7,8,9,10,11,12,13,14,15,16,17,18,19};
    vector<int> cb(p19.begin(), p19.begin()+16);
    mt19937_64 rng(555 + mode);
    u64 nz = 0;
    for (int t=0;t<24;t++) { u64 k[2]={rng(),rng()}; nz |= csum(k, cb, 5, mode); }
    int dep[64] = {0}; u64 key_touched[2] = {0, 0};
    #pragma omp parallel for schedule(dynamic)
    for (int kb=0;kb<128;kb++) {
        mt19937_64 r2(60000 + mode*500 + kb); u64 chg = 0;
        for (int t=0;t<16;t++) {
            u64 k[2]={r2(),r2()}; u64 f1=csum(k,cb,5,mode);
            k[kb/64]^=(1ULL<<(kb%64)); u64 f2=csum(k,cb,5,mode);
            chg |= (f1^f2);
        }
        #pragma omp critical
        for (int b=0;b<64;b++) if ((chg>>b)&1) dep[b]++;
    }
    vector<pair<int,int>> v;
    for (int b=0;b<64;b++) if ((nz>>b)&1) v.push_back({dep[b], b});
    sort(v.begin(), v.end());
    cout << "[" << name << " N=5 d=16] non-zero bits=" << v.size() << "/64 | supports (out_bit: #key_bits): ";
    for (int i=0;i<min(12,(int)v.size());i++) cout << "b" << v[i].second << ":" << v[i].first << " ";
    cout << endl;
    // Also count how many DISTINCT key bits across K[0..127] appear in ANY non-constant superpoly across 8 distinct 16-D cubes!
    set<int> sparse_kbits;
    for (int drop = 0; drop < 8; drop++) {
        vector<int> c2; for (int i=0;i<19;i++) if (i!=drop && i!=drop+1 && i!=drop+2) c2.push_back(p19[i]);
        // Find bits with support <= 8 key bits!
        u64 sup_mask[64][2] = {{0}};
        #pragma omp parallel for schedule(dynamic)
        for (int kb=0;kb<128;kb++) {
            mt19937_64 r2(90000 + mode*5000 + drop*300 + kb); u64 chg=0;
            for (int t=0;t<12;t++) {
                u64 k[2]={r2(),r2()}; u64 f1=csum(k,c2,5,mode);
                k[kb/64]^=(1ULL<<(kb%64)); chg |= (f1^csum(k,c2,5,mode));
            }
            #pragma omp critical
            for (int b=0;b<64;b++) if ((chg>>b)&1) sup_mask[b][kb/64] |= (1ULL<<(kb%64));
        }
        for (int b=0;b<64;b++) {
            int cnt = __builtin_popcountll(sup_mask[b][0]) + __builtin_popcountll(sup_mask[b][1]);
            if (cnt >= 1 && cnt <= 6) {
                for (int kb=0;kb<128;kb++) if ((sup_mask[b][kb/64]>>(kb%64))&1) sparse_kbits.insert(kb);
            }
        }
    }
    cout << "  ==> Across just 8 16-D cubes: " << sparse_kbits.size() << " / 128 key bits appear in ULTRA-SPARSE (1..6-bit) superpolys at N=5!!" << endl;
}
int main() {
    init_invL0();
    check_mode("Ascon-128 PRF (x4=tw)", 0);
    check_mode("Ascon keyed-sponge (x0=tw)", 1);
}
