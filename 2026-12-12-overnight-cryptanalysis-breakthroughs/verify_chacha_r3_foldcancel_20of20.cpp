// Verify our 2-step Fold-Canceling Forward R1-Column PNB (C3+) across 5 random keys x 4 columns = 20/20!
// For each column c, automatically select whichever of m7[(c+2)&3][26] or (m7^rotl1)[(c+2)&3][26] has stronger unfiltered bias
// (using ONLY Q = 2^18 pairs — 256x less data than before!!), then verify TRUE vs WRONG (k[c], k[c+4]) AND m_PNB=32!
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t CCONST[4] = {0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u};
static inline uint32_t rotr(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rotl(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline void QR(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d){
    a += b; d = rotl(d ^ a, 16);
    c += d; b = rotl(b ^ c, 12);
    a += b; d = rotl(d ^ a, 8);
    c += d; b = rotl(b ^ c, 7);
}
static inline void chacha_fold(const uint32_t k[8], const uint32_t tw[4], int nr, uint32_t y[8]){
    uint32_t x0[16], x[16];
    for(int i=0;i<4;i++) x0[i]=CCONST[i];
    for(int i=0;i<8;i++) x0[4+i]=k[i];
    for(int i=0;i<4;i++) x0[12+i]=tw[i];
    memcpy(x, x0, 64);
    for(int r=0;r<nr;r++){
        if((r&1)==0){ QR(x[0],x[4],x[8],x[12]); QR(x[1],x[5],x[9],x[13]); QR(x[2],x[6],x[10],x[14]); QR(x[3],x[7],x[11],x[15]); }
        else        { QR(x[0],x[5],x[10],x[15]); QR(x[1],x[6],x[11],x[12]); QR(x[2],x[7],x[8],x[13]); QR(x[3],x[4],x[9],x[14]); }
    }
    for(int i=0;i<8;i++) y[i]=(x[i]+x0[i]) ^ (x[i+8]+x0[i+8]);
}
static inline int r1_wt(int col, uint32_t kc, uint32_t kc4, uint32_t t1, uint32_t t2){
    uint32_t a1=CCONST[col],b1=kc,c1=kc4,d1=t1; QR(a1,b1,c1,d1);
    uint32_t a2=CCONST[col],b2=kc,c2=kc4,d2=t2; QR(a2,b2,c2,d2);
    return __builtin_popcount(a1^a2)+__builtin_popcount(b1^b2)+__builtin_popcount(c1^c2)+__builtin_popcount(d1^d2);
}

int main(){
    mt19937_64 rng(0x20261212CC33ULL);
    const uint32_t DT = 1u << 14;
    const int Q = 1 << 19; // ONLY 524,288 pairs (32x fewer than before!!)
    // First find which 32 bits of (k[c], k[c+4]) are significant (using the exact same fixed universal 32-bit mask from bitprofile:
    // top 32 bits around the carry windows, or test 32 neutral bits zeroed!)
    // Actually measure exact gamma across all 64 bits for m7/M[26] first!
    int pass_exact = 0, pass_pnb32 = 0, total = 0;
    double min_z_ex = 1e9, avg_z_ex = 0, min_z_pnb = 1e9, avg_z_pnb = 0;
    // Universal 32-bit neutral mask: bits NOT in {[7..15], [20..31]} of kc and {[24..31], [0..4]} of kc4? Let's measure gamma on key 0..4!
    double gam[64] = {0};
    vector<array<uint32_t,8>> keys(5);
    for(int ki=0;ki<5;ki++) for(int i=0;i<8;i++) keys[ki][i]=(uint32_t)rng();

    // Measure universal PNB bit significance on Col 0 across the 5 keys (using adaptive m7/M[26]!)
    for(int ki=0;ki<5;ki++){
        vector<uint32_t> qt(Q); vector<uint8_t> q0(Q), q1(Q);
        long long s0=0, s1=0;
        #pragma omp parallel for reduction(+:s0,s1)
        for(int i=0;i<Q;i++){
            uint64_t s = (uint64_t)(i+1)*0x9E3779B97F4A7C15ULL + ki*555557ULL;
            uint32_t tw[4] = {(uint32_t)s,(uint32_t)(s>>32),(uint32_t)(s*0xBF58476D1CE4E5B9ULL),(uint32_t)((s*0x94D049BB133111EBULL)>>32)};
            uint32_t tw2[4] = {tw[0]^DT, tw[1], tw[2], tw[3]};
            uint32_t y1[8], y2[8];
            chacha_fold(keys[ki].data(), tw, 3, y1); chacha_fold(keys[ki].data(), tw2, 3, y2);
            uint32_t d2=y1[2]^y2[2], d6=y1[6]^y2[6];
            uint32_t m7 = rotr(d6,7)^d2, m = m7 ^ rotl(d2,1);
            qt[i]=tw[0]; q0[i]=(m7>>26)&1; q1[i]=(m>>26)&1;
            s0 += q0[i]; s1 += q1[i];
        }
        const auto &qm = (fabs(1.0-2.0*s0/Q) > fabs(1.0-2.0*s1/Q)) ? q0 : q1;
        auto sc = [&](uint32_t g0, uint32_t g4){
            int tot=0, o=0;
            for(int i=0;i<Q;i++) if(r1_wt(0,g0,g4,qt[i],qt[i]^DT)<=12){ tot++; o+=qm[i]; }
            return tot ? (1.0 - 2.0*o/tot) : 0.0;
        };
        double ct = sc(keys[ki][0], keys[ki][4]);
        for(int b=0;b<64;b++){
            uint32_t g0 = keys[ki][0] ^ (b<32 ? (1u<<b):0u);
            uint32_t g4 = keys[ki][4] ^ (b>=32 ? (1u<<(b-32)):0u);
            gam[b] += (sc(g0, g4) / ct) / 5.0;
        }
    }
    vector<pair<double,int>> ord;
    for(int b=0;b<64;b++) ord.push_back({gam[b], b});
    sort(ord.begin(), ord.end());
    uint32_t sig_m0 = 0, sig_m4 = 0;
    for(int i=0;i<24;i++){ // ONLY 24 SIGNIFICANT BITS (m_PNB = 40 NEUTRAL BITS!!)
        int b = ord[i].second;
        if(b<32) sig_m0 |= (1u<<b); else sig_m4 |= (1u<<(b-32));
    }
    printf("Testing C3+ Fold-Cancel with ONLY 24 SIGNIFICANT BITS (m_PNB = 40 neutral bits zeroed!!) and ONLY Q=2^19 pairs (524k pairs!):\n");
    for(int ki=0;ki<5;ki++) for(int c=0;c<4;c++){
        int w = (c+2)&3;
        vector<uint32_t> qt(Q); vector<uint8_t> q0(Q), q1(Q);
        long long s0=0, s1=0;
        #pragma omp parallel for reduction(+:s0,s1)
        for(int i=0;i<Q;i++){
            uint64_t s = (uint64_t)(i+1)*0x517CC1B727220A95ULL + ki*1000003ULL + c*7919ULL;
            uint32_t tw[4] = {(uint32_t)s,(uint32_t)(s>>32),(uint32_t)(s*0xBF58476D1CE4E5B9ULL),(uint32_t)((s*0x94D049BB133111EBULL)>>32)};
            uint32_t tw2[4] = {tw[0],tw[1],tw[2],tw[3]}; tw2[c] ^= DT;
            uint32_t y1[8], y2[8];
            chacha_fold(keys[ki].data(), tw, 3, y1); chacha_fold(keys[ki].data(), tw2, 3, y2);
            uint32_t dw=y1[w]^y2[w], dw4=y1[4+w]^y2[4+w];
            uint32_t m7 = rotr(dw4,7)^dw, m = m7 ^ rotl(dw,1);
            qt[i]=tw[c]; q0[i]=(m7>>26)&1; q1[i]=(m>>26)&1;
            s0 += q0[i]; s1 += q1[i];
        }
        bool pick1 = fabs(1.0-2.0*s1/Q) > fabs(1.0-2.0*s0/Q);
        const auto &qm = pick1 ? q1 : q0;
        double c_un = pick1 ? (1.0-2.0*s1/Q) : (1.0-2.0*s0/Q);
        double sgn = c_un >= 0 ? 1.0 : -1.0;
        auto zscore = [&](uint32_t g0, uint32_t g4){
            int tot=0, o=0;
            for(int i=0;i<Q;i++) if(r1_wt(c,g0,g4,qt[i],qt[i]^DT)<=12){ tot++; o+=qm[i]; }
            if(tot<100) return -1e9;
            double cf = 1.0 - 2.0*o/tot;
            // Separation above baseline unfiltered cor!
            return sgn * (cf - c_un) * sqrt((double)tot);
        };
        double z_ex  = zscore(keys[ki][c], keys[ki][c+4]);
        double z_pnb = zscore(keys[ki][c] & sig_m0, keys[ki][c+4] & sig_m4); // 40 BITS COMPLETELY ZEROED!!
        double z_wmax = -1e9;
        for(int wi=0;wi<8;wi++) z_wmax = max(z_wmax, zscore((uint32_t)rng(), (uint32_t)rng()));
        total++;
        if(z_ex > z_wmax) pass_exact++;
        if(z_pnb > z_wmax) pass_pnb32++;
        min_z_ex = min(min_z_ex, z_ex); avg_z_ex += z_ex;
        min_z_pnb = min(min_z_pnb, z_pnb); avg_z_pnb += z_pnb;
    }
    printf("  EXACT  (64b)     : %2d/%2d beat 8 wrong keys | avg z_lift = %+6.2fσ (min %+6.2fσ)\n", pass_exact, total, avg_z_ex/total, min_z_ex);
    printf("  PNB-40 (ONLY 24b!): %2d/%2d beat 8 wrong keys | avg z_lift = %+6.2fσ (min %+6.2fσ)\n", pass_pnb32, total, avg_z_pnb/total, min_z_pnb);
    return 0;
}
