#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
using u64 = uint64_t;
static inline u64 rotl64(u64 x, int n) { return (x << n) | (x >> (64 - n)); }
static const u64 KRC[24] = {
    0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL,
    0x000000000000808bULL,0x0000000080000001ULL,0x8000000080008081ULL,0x8000000000008009ULL,
    0x000000000000008aULL,0x0000000000000088ULL,0x0000000080008009ULL,0x800000008000000aULL,
    0x000000008000808bULL,0x000000000000008bULL,0x0000000000008089ULL,0x8000000000008003ULL,
    0x0000000000008002ULL,0x0000000000000080ULL,0x000000000000800aULL,0x800000008000000aULL,
    0x8000000080008081ULL,0x0000000000008080ULL,0x0000000080000001ULL,0x8000000080008008ULL
};
static const int KRHO[25] = {0,1,62,28,27,36,44,6,55,20,3,10,43,25,39,41,45,15,21,8,18,2,61,56,14};
static inline void keccak_r5(const u64 sk[4], u64 tw, u64 out[4]) {
    u64 a[25]={0}, c[5], d[5], b[25];
    for (int i=0;i<4;i++) a[i]=sk[i];
    a[4]=tw; a[5]=0x06; a[16]=1ULL<<63;
    for (int r=0;r<5;r++) {
        for (int x=0;x<5;x++) c[x]=a[x]^a[x+5]^a[x+10]^a[x+15]^a[x+20];
        for (int x=0;x<5;x++) d[x]=c[(x+4)%5]^rotl64(c[(x+1)%5],1);
        for (int i=0;i<25;i++) a[i]^=d[i%5];
        for (int x=0;x<5;x++) for (int y=0;y<5;y++) b[y+5*((2*x+3*y)%5)]=rotl64(a[x+5*y],KRHO[x+5*y]);
        for (int y=0;y<5;y++) for (int x=0;x<5;x++) a[x+5*y]=b[x+5*y]^((~b[(x+1)%5+5*y])&b[(x+2)%5+5*y]);
        a[0]^=KRC[r];
    }
    for (int i=0;i<4;i++) out[i]=a[i];
}
int main() {
    vector<int> p19 = {0,1,2,3,4,6,7,8,9,10,11,12,13,14,15,16,17,18,19};
    // I_11 = {0,1,2,3,4,6,7,8,14,18,19}; remaining 8 bits = {9,10,11,12,13,15,16,17}
    vector<int> base = {0,1,2,3,4,6,7,8,14,18,19};
    vector<int> extra = {9,10,11,12,13,15,16,17};
    mt19937_64 rng(999);
    for (int add : {5, 6, 7}) {
        vector<int> cb = base;
        for (int i=0;i<add;i++) cb.push_back(extra[i]);
        int d = cb.size();
        u64 zm[4]={~0ULL,~0ULL,~0ULL,~0ULL}, lm[4]={~0ULL,~0ULL,~0ULL,~0ULL}, cm[4]={~0ULL,~0ULL,~0ULL,~0ULL};
        for (int t=0;t<12;t++) {
            u64 k0[4],k1[4],k2[4],k12[4];
            for (int i=0;i<4;i++) { k0[i]=rng(); k1[i]=rng(); k2[i]=rng(); k12[i]=k0[i]^k1[i]^k2[i]; }
            auto cs = [&](const u64 k[4], u64 res[4]) {
                u64 a0=0,a1=0,a2=0,a3=0; u64 tot=1ULL<<d;
                #pragma omp parallel for reduction(^:a0,a1,a2,a3)
                for (u64 m=0;m<tot;m++) {
                    u64 tw=0; for (int i=0;i<d;i++) if ((m>>i)&1) tw|=(1ULL<<cb[i]);
                    u64 o[4]; keccak_r5(k, tw, o); a0^=o[0]; a1^=o[1]; a2^=o[2]; a3^=o[3];
                }
                res[0]=a0; res[1]=a1; res[2]=a2; res[3]=a3;
            };
            u64 f0[4],f1[4],f2[4],f12[4]; cs(k0,f0); cs(k1,f1); cs(k2,f2); cs(k12,f12);
            for (int w=0;w<4;w++) {
                zm[w]&=~(f0[w]|f1[w]|f2[w]|f12[w]);
                cm[w]&=~((f0[w]^f1[w])|(f0[w]^f2[w])|(f0[w]^f12[w]));
                lm[w]&=~(f0[w]^f1[w]^f2[w]^f12[w]);
            }
        }
        int zc=0,cc=0,lc=0;
        for (int w=0;w<4;w++) { zc+=__builtin_popcountll(zm[w]); cc+=__builtin_popcountll(cm[w]); lc+=__builtin_popcountll(lm[w]&~cm[w]); }
        cout << "[SHA-3 N=5 min-R0-conflict d=" << d << "] ZERO=" << zc << "/256 CONST=" << cc << "/256 TRUE-LIN=" << lc << "/256" << endl;
    }
}
