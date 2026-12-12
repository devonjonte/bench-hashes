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

static inline void ascon_state_rN(const u64 k[2], u64 tw, int N, u64 out[5]) {
    u64 x0 = 0x80400c0600000000ULL, x1 = k[0], x2 = k[1], x3 = 0, x4 = tw;
    for (int r=0;r<N;r++) {
        x2 ^= ASCON_RC[r];
        x0^=x4; x4^=x3; x2^=x1;
        u64 t0=(~x0)&x1, t1=(~x1)&x2, t2=(~x2)&x3, t3=(~x3)&x4, t4=(~x4)&x0;
        x0^=t1; x1^=t2; x2^=t3; x3^=t4; x4^=t0;
        x1^=x0; x0^=x4; x3^=x2; x2=~x2;
        x0^=rotr(x0,19)^rotr(x0,28); x1^=rotr(x1,61)^rotr(x1,39);
        x2^=rotr(x2, 1)^rotr(x2, 6); x3^=rotr(x3,10)^rotr(x3,17); x4^=rotr(x4, 7)^rotr(x4,41);
    }
    out[0]=inv_L0(x0); out[1]=x1; out[2]=x2; out[3]=x3; out[4]=x4;
}

int main() {
    init_invL0();
    vector<int> p19 = {0,1,2,3,4,6,7,8,9,10,11,12,13,14,15,16,17,18,19};
    mt19937_64 rng(20261212);
    // 1. Exact R1 conflict graph (check FULL 320-bit state after N=2 rounds for 2-D cube {i, j}!)
    int adj_full[19] = {0}, adj_x0[19] = {0};
    for (int i=0;i<19;i++) for (int j=i+1;j<19;j++) {
        bool cf=false, cx=false;
        for (int t=0;t<8;t++) {
            u64 k[2]={rng(),rng()}, acc[5]={0};
            for (int m=0;m<4;m++) {
                u64 tw=((m&1)?(1ULL<<p19[i]):0)|((m&2)?(1ULL<<p19[j]):0);
                u64 o[5]; ascon_state_rN(k, tw, 2, o);
                for (int w=0;w<5;w++) acc[w]^=o[w];
            }
            if (acc[0]) cx=true;
            if (acc[0]|acc[1]|acc[2]|acc[3]|acc[4]) cf=true;
        }
        if (cf) { adj_full[i]|=(1<<j); adj_full[j]|=(1<<i); }
        if (cx) { adj_x0[i]|=(1<<j); adj_x0[j]|=(1<<i); }
    }
    int ef=0, ex=0; for (int i=0;i<19;i++) { ef+=__builtin_popcount(adj_full[i]); ex+=__builtin_popcount(adj_x0[i]); }
    int best_sz=0, best_m=0;
    for (int m=1;m<(1<<19);m++) {
        int sz=__builtin_popcount(m); if (sz<=best_sz) continue;
        bool ok=true; for (int i=0;i<19;i++) if (((m>>i)&1)&&(adj_full[i]&m)) { ok=false; break; }
        if (ok) { best_sz=sz; best_m=m; }
    }
    cout << "Ascon-128 PRF (x4=tw) R1 (N=2) conflict edges: FULL-STATE=" << ef/2 << "/171, x0-only=" << ex/2 << "/171" << endl;
    cout << "  EXACT MAX R1-INDEPENDENT SET (deg(N=2)==1 across full state!): size = " << best_sz << " bits -> ";
    vector<int> indep;
    for (int i=0;i<19;i++) if ((best_m>>i)&1) { indep.push_back(p19[i]); cout << p19[i] << " "; }
    cout << endl;

    // 2. Also check conditional-cube: for each edge (i, j) in adj_full, does the quadratic term in R1 depend on key K (so setting 1 key condition kills it!)?
    //    Check at N=2 whether 2-D cube {i, j} is EVER zero for some keys!
    //    Wait: in Ascon R0 (x4=tw): x0^=x4, x4^=x3(=0), x2^=x1, t0=~(IV^tw)&K0, t3=~0&tw=tw, t4=~tw&(IV^tw)=0!
    //    Notice x4 enters t0 multiplied by K0 (KEY BIT!!) and t3 linearly!
    //    So in R1, EVERY quadratic term from t0 is MULTIPLIED BY K0[i] * K0[j] (CAN BE KILLED BY KEY BIT = 0)!!
    //    TEST THIS LIVE!! Fix K0 = 0 (all 64 bits of K0 zero -> kills ALL t0 terms!) and check N=6 d=16..19 cube sum!!
    cout << "\n=== 2. CONDITIONAL CUBE CHECK ON Ascon-128 PRF N=6 (setting K0 bits = 0 to kill R0/R1 quadratic terms!) ===" << endl;
    auto test_n6 = [&](const string& lbl, u64 k0_mask, const vector<int>& cb) {
        u64 zm=~0ULL, cm=~0ULL, lm=~0ULL;
        for (int t=0;t<16;t++) {
            u64 k0[2]={rng()&k0_mask, rng()}, k1[2]={rng()&k0_mask, rng()}, k2[2]={rng()&k0_mask, rng()};
            u64 k12[2]={k0[0]^k1[0]^k2[0], k0[1]^k1[1]^k2[1]};
            auto cs = [&](const u64 k[2]) {
                u64 acc=0; int d=cb.size(); u64 tot=1ULL<<d;
                #pragma omp parallel for reduction(^:acc)
                for (u64 m=0;m<tot;m++) {
                    u64 tw=0; for (int i=0;i<d;i++) if ((m>>i)&1) tw|=(1ULL<<cb[i]);
                    u64 o[5]; ascon_state_rN(k, tw, 6, o); acc ^= o[0];
                }
                return acc;
            };
            u64 f0=cs(k0), f1=cs(k1), f2=cs(k2), f12=cs(k12);
            zm &= ~(f0|f1|f2|f12); cm &= ~((f0^f1)|(f0^f2)|(f0^f12)); lm &= ~(f0^f1^f2^f12);
        }
        cout << "  " << setw(38) << left << lbl << " d=" << cb.size()
             << ": ZERO=" << __builtin_popcountll(zm) << "/64 CONST=" << __builtin_popcountll(cm)
             << "/64 TRUE-LIN=" << __builtin_popcountll(lm & ~cm) << "/64" << endl;
    };
    test_n6("N=6 K0=0 (all 64b zero!) d=17", 0ULL, vector<int>(p19.begin(), p19.begin()+17));
    test_n6("N=6 K0=0 (all 64b zero!) d=19", 0ULL, p19);
    // Also test K1=0 (x2=0) and K0=all-1!
    for (int mode = 0; mode < 2; mode++) {
        u64 zm=~0ULL;
        for (int t=0;t<8;t++) {
            u64 k[2] = { mode==0 ? ~0ULL : rng(), mode==0 ? rng() : 0ULL };
            u64 acc=0; u64 tot=1ULL<<19;
            #pragma omp parallel for reduction(^:acc)
            for (u64 m=0;m<tot;m++) {
                u64 tw=0; for (int i=0;i<19;i++) if ((m>>i)&1) tw|=(1ULL<<p19[i]);
                u64 o[5]; ascon_state_rN(k, tw, 6, o); acc ^= o[0];
            }
            zm &= ~acc;
        }
        cout << "  N=6 d=19 " << (mode==0 ? "K0=0xFFFF..FFFF" : "K1=0x0000..0000") << ": ZERO=" << __builtin_popcountll(zm) << "/64" << endl;
    }
}
