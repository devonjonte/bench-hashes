#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
using u64 = uint64_t;
static inline u64 rotl(u64 x, int n) { return (x << n) | (x >> (64 - n)); }
static inline u64 rotr(u64 x, int n) { return (x >> n) | (x << (64 - n)); }

// ---- 1. Keccak-f[1600] 0x8 WOTS_PRF restricted to ONLY chain_idx in 0..34 (5-bit tweak: bits 0..4!) ----
static const u64 KRC[24] = {
    0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL,
    0x000000000000808bULL,0x0000000080000001ULL,0x8000000080008081ULL,0x8000000000008009ULL,
    0x000000000000008aULL,0x0000000000000088ULL,0x0000000080008009ULL,0x000000008000000aULL,
    0x000000008000808bULL,0x800000000000008bULL,0x8000000000008089ULL,0x8000000000008003ULL,
    0x8000000000008002ULL,0x8000000000000080ULL,0x000000000000800aULL,0x800000008000000aULL,
    0x8000000080008081ULL,0x8000000000008080ULL,0x0000000080000001ULL,0x8000000080008008ULL
};
static const int KRHO[25] = {0,1,62,28,27,36,44,6,55,20,3,10,43,25,39,41,45,15,21,8,18,2,61,56,14};
static inline void keccak_rN(u64 a[25], int N) {
    u64 c[5], d[5], b[25];
    for (int r=0;r<N;r++) {
        for (int x=0;x<5;x++) c[x]=a[x]^a[x+5]^a[x+10]^a[x+15]^a[x+20];
        for (int x=0;x<5;x++) d[x]=c[(x+4)%5]^rotl(c[(x+1)%5],1);
        for (int i=0;i<25;i++) a[i]^=d[i%5];
        for (int x=0;x<5;x++) for (int y=0;y<5;y++) b[y+5*((2*x+3*y)%5)]=rotl(a[x+5*y],KRHO[x+5*y]);
        for (int y=0;y<5;y++) for (int x=0;x<5;x++) a[x+5*y]=b[x+5*y]^((~b[(x+1)%5+5*y])&b[(x+2)%5+5*y]);
        a[0]^=KRC[r];
    }
}
static inline void keccak_prf(const u64 sk[4], u64 chain_idx, int N, u64 out[4]) {
    u64 st[25] = {0};
    for (int i=0;i<4;i++) st[i] = sk[i];
    st[4] = chain_idx; st[5] = 0x06; st[16] = 1ULL << 63;
    keccak_rN(st, N);
    for (int i=0;i<4;i++) out[i] = st[i];
}
struct Row256 { u64 v[4]; int rhs; };
static inline int msb256(const u64 v[4]) { for (int w=3;w>=0;w--) if (v[w]) return w*64+63-__builtin_clzll(v[w]); return -1; }

void test_keccak_kdf(int N) {
    // Only chain_idx in 0..34 exist! That gives ALL subsets of {0,1,2,3,4} (32 outputs, 1x 5-D cube, 5x 4-D cubes, etc.)
    // Check max linear rank recoverable across ALL cubes of dim 1..5 inside chain_idx in 0..31!
    mt19937_64 rng(1234 + N*17);
    u64 sk[4] = {rng(), rng(), rng(), rng()};
    u64 K0[32][4], K1[32][4], K2[32][4], K12[32][4];
    for (int t=0;t<32;t++) for (int i=0;i<4;i++) { K0[t][i]=rng(); K1[t][i]=rng(); K2[t][i]=rng(); K12[t][i]=K0[t][i]^K1[t][i]^K2[t][i]; }
    vector<pair<vector<int>, u64>> cubes;
    for (int mask = 1; mask < 32; mask++) {
        vector<int> cb; for (int b=0;b<5;b++) if ((mask>>b)&1) cb.push_back(b);
        int comp = (~mask) & 31;
        for (int sub = comp; ; sub = (sub - 1) & comp) {
            cubes.push_back({cb, (u64)sub});
            if (sub == 0) break;
        }
    }
    auto csum = [&](const u64 k[4], u64 bw, const vector<int>& cb, u64 out[4]) {
        out[0]=out[1]=out[2]=out[3]=0;
        int d=cb.size(); u64 tot=1ULL<<d;
        for (u64 m=0;m<tot;m++) {
            u64 tw=bw; for (int i=0;i<d;i++) if ((m>>i)&1) tw^=(1ULL<<cb[i]);
            u64 o[4]; keccak_prf(k, tw, N, o);
            for (int w=0;w<4;w++) out[w]^=o[w];
        }
    };
    map<int, Row256> piv; int tot_eq=0;
    for (auto& job : cubes) {
        const auto& cb = job.first; u64 bw = job.second;
        u64 lm[4]={~0ULL,~0ULL,~0ULL,~0ULL}, cm[4]={~0ULL,~0ULL,~0ULL,~0ULL};
        for (int t=0;t<32;t++) {
            u64 f0[4],f1[4],f2[4],f12[4];
            csum(K0[t],bw,cb,f0); csum(K1[t],bw,cb,f1); csum(K2[t],bw,cb,f2); csum(K12[t],bw,cb,f12);
            for (int w=0;w<4;w++) { lm[w]&=~(f0[w]^f1[w]^f2[w]^f12[w]); cm[w]&=~((f0[w]^f1[w])|(f0[w]^f2[w])|(f0[w]^f12[w])); }
        }
        vector<int> obs;
        for (int w=0;w<4;w++) { u64 m=lm[w]&~cm[w]; while (m) { obs.push_back(w*64+__builtin_ctzll(m)); m&=m-1; } }
        if (obs.empty()) continue;
        u64 z0[4]={0,0,0,0}, fz[4], fs[4];
        csum(z0,bw,cb,fz); csum(sk,bw,cb,fs);
        vector<array<u64,4>> coeffs(obs.size(), {0,0,0,0});
        for (int kb=0;kb<256;kb++) {
            u64 ek[4]={0,0,0,0}; ek[kb/64]=1ULL<<(kb%64); u64 fk[4]; csum(ek,bw,cb,fk);
            for (int oi=0;oi<(int)obs.size();oi++) {
                int ob=obs[oi]; if (((fk[ob/64]^fz[ob/64])>>(ob%64))&1) coeffs[oi][kb/64]|=(1ULL<<(kb%64));
            }
        }
        for (int oi=0;oi<(int)obs.size();oi++) {
            tot_eq++;
            Row256 r; for (int w=0;w<4;w++) r.v[w]=coeffs[oi][w];
            int ob=obs[oi]; r.rhs = (((fs[ob/64]^fz[ob/64])>>(ob%64))&1);
            while (true) {
                int p=msb256(r.v); if (p<0) break;
                auto it=piv.find(p); if (it==piv.end()) { piv[p]=r; break; }
                for (int w=0;w<4;w++) r.v[w]^=it->second.v[w]; r.rhs^=it->second.rhs;
            }
        }
    }
    cout << "[2-Level KDF (32 outputs) SHA-3/Keccak N=" << N << "] ALL 211 sub-cubes (d=1..5) => eqs=" << tot_eq
         << " EXACT 256-bit sk_leaf RANK = " << piv.size() << " / 256 (remaining = 2^" << (256 - piv.size()) << ")!" << endl;
}

// ---- 2. Ascon-p[12] restricted to ONLY chain_idx in 0..34 (5 bits!) ----
static const u64 ASCON_RC[12] = {0xf0,0xe1,0xd2,0xc3,0xb4,0xa5,0x96,0x87,0x78,0x69,0x5a,0x4b};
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
static inline u64 ascon256_prf(const u64 sk[4], u64 tw, int N) {
    u64 x0=tw, x1=sk[0], x2=sk[1], x3=sk[2], x4=sk[3];
    for (int r=0;r<N;r++) {
        x2 ^= ASCON_RC[r]; x0^=x4; x4^=x3; x2^=x1;
        u64 t0=(~x0)&x1, t1=(~x1)&x2, t2=(~x2)&x3, t3=(~x3)&x4, t4=(~x4)&x0;
        x0^=t1; x1^=t2; x2^=t3; x3^=t4; x4^=t0; x1^=x0; x0^=x4; x3^=x2; x2=~x2;
        x0^=rotr(x0,19)^rotr(x0,28); x1^=rotr(x1,61)^rotr(x1,39);
        x2^=rotr(x2, 1)^rotr(x2, 6); x3^=rotr(x3,10)^rotr(x3,17); x4^=rotr(x4, 7)^rotr(x4,41);
    }
    return inv_L0(x0);
}
void test_ascon_kdf(int N) {
    mt19937_64 rng(7777 + N*31);
    u64 K0[32][4], K1[32][4], K2[32][4], K12[32][4];
    for (int t=0;t<32;t++) for (int i=0;i<4;i++) { K0[t][i]=rng(); K1[t][i]=rng(); K2[t][i]=rng(); K12[t][i]=K0[t][i]^K1[t][i]^K2[t][i]; }
    int lin_bits = 0, nz_cubes = 0;
    for (int mask = 1; mask < 32; mask++) {
        vector<int> cb; for (int b=0;b<5;b++) if ((mask>>b)&1) cb.push_back(b);
        u64 lm=~0ULL, cm=~0ULL, zm=~0ULL;
        for (int t=0;t<32;t++) {
            auto cs = [&](const u64 k[4]) {
                u64 acc=0; int d=cb.size();
                for (u64 m=0;m<(1ULL<<d);m++) { u64 tw=0; for (int i=0;i<d;i++) if ((m>>i)&1) tw|=(1ULL<<cb[i]); acc^=ascon256_prf(k,tw,N); }
                return acc;
            };
            u64 f0=cs(K0[t]), f1=cs(K1[t]), f2=cs(K2[t]), f12=cs(K12[t]);
            zm&=~(f0|f1|f2|f12); cm&=~((f0^f1)|(f0^f2)|(f0^f12)); lm&=~(f0^f1^f2^f12);
        }
        if (zm != ~0ULL) nz_cubes++;
        lin_bits += __builtin_popcountll(lm & ~cm);
    }
    cout << "[2-Level KDF (32 outputs, 256b sk_leaf) Ascon N=" << N << "] non-zero sub-cubes=" << nz_cubes
         << "/31, TRUE-LIN output bits across ALL d=1..5=" << lin_bits << endl;
}

int main() {
    init_invL0();
    test_keccak_kdf(2);
    test_keccak_kdf(3);
    test_keccak_kdf(4);
    test_ascon_kdf(2);
    test_ascon_kdf(3);
    test_ascon_kdf(4);
    test_ascon_kdf(5);
}
