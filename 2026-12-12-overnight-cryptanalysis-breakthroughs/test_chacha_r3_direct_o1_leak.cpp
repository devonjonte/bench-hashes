// WAVE-3 BREAKTHROUGH CHECK:
// Does conditioning our 739σ fold-canceling mask M_c = rotr(dy[4+w],7) ^ dy[w] ^ rotl(dy[w],1)
// on SINGLE PUBLIC TWEAK BITS t0[b] directly leak a1[b] (= (CCONST[c]+k[c])[b]) and k[c+4][b] in O(1) time
// across ALL 32 bit positions and ALL keys (Key #0..#9)?!
// Also check WHY Key #0 and Key #3 were quiet on bit 26: check ALL 32 output bits of M_0 for dt = 1<<14!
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

int main(){
    mt19937_64 rng(0x20261212EAEAULL);
    const int Q = 1 << 20;
    // Check 10 random keys for dt = 1<<14 -> check M_0[26] AND M_0[27] AND M_0[25] AND unrotated y[2][1] AND rotr(y[6],7)^y[2]!
    // Wait: why did Key #0 and Key #3 have 0 hits on M_0[26]? Print overall cor(M_0[26]) AND best bit of M_0 for ALL 10 keys!!
    printf("=== 10 Random Keys: dt = 1<<14 on 3-Round 32B-Folded ChaCha (N=2^20 pairs) ===\n");
    for(int ki=0;ki<10;ki++){
        uint32_t sk[8]; for(int i=0;i<8;i++) sk[i]=(uint32_t)rng();
        uint32_t a1 = CCONST[0] + sk[0];
        long long tot_m[32]={0}, n1_b[32]={0}, o1_b[32]={0}, n0_b[32]={0}, o0_b[32]={0};
        long long m7_tot[32]={0};
        #pragma omp parallel
        {
            long long lm[32]={0}, lm7[32]={0}, ln0[32]={0}, lo0[32]={0}, ln1[32]={0}, lo1[32]={0};
            #pragma omp for
            for(int i=0;i<Q;i++){
                uint64_t s = (uint64_t)(i+1) * 0x517CC1B727220A95ULL + ki*1000003ULL;
                uint32_t tw[4]  = {(uint32_t)s, (uint32_t)(s>>32), (uint32_t)(s*0xBF58476D1CE4E5B9ULL), (uint32_t)((s*0x94D049BB133111EBULL)>>32)};
                uint32_t tw2[4] = {tw[0]^(1u<<14), tw[1], tw[2], tw[3]};
                uint32_t y1[8], y2[8];
                chacha_fold(sk, tw, 3, y1); chacha_fold(sk, tw2, 3, y2);
                uint32_t d2 = y1[2]^y2[2], d6 = y1[6]^y2[6];
                uint32_t m7 = rotr(d6, 7) ^ d2;
                uint32_t m  = m7 ^ rotl(d2, 1);
                for(int b=0;b<32;b++){ lm[b] += (m>>b)&1; lm7[b] += (m7>>b)&1; }
                int mv = (m >> 26) & 1;
                for(int b=0;b<32;b++){
                    if((tw[0]>>b)&1){ ln1[b]++; lo1[b]+=mv; }
                    else            { ln0[b]++; lo0[b]+=mv; }
                }
            }
            #pragma omp critical
            for(int b=0;b<32;b++){ tot_m[b]+=lm[b]; m7_tot[b]+=lm7[b]; n0_b[b]+=ln0[b]; o0_b[b]+=lo0[b]; n1_b[b]+=ln1[b]; o1_b[b]+=lo1[b]; }
        }
        double c26 = 1.0 - 2.0*tot_m[26]/Q;
        double bm=0, bm7=0; int bb=-1, bb7=-1;
        for(int b=0;b<32;b++){
            double cm = fabs(1.0-2.0*tot_m[b]/Q), cm7 = fabs(1.0-2.0*m7_tot[b]/Q);
            if(cm>bm){ bm=cm; bb=b; }
            if(cm7>bm7){ bm7=cm7; bb7=b; }
        }
        // Check t0[13] and t0[15] z-scores on M_0[26]:
        auto zbit = [&](int b){
            double c0 = 1.0 - 2.0*o0_b[b]/n0_b[b], c1 = 1.0 - 2.0*o1_b[b]/n1_b[b];
            return (c0 - c1) * sqrt((double)Q / 4.0);
        };
        printf("  Key #%d: M[26]=%+.4f (best M[%2d]=%.4f, m7[%2d]=%.4f) | z(t0[13])=%+6.1fσ (a1^k4=%d) z(t0[15])=%+6.1fσ (a1[15]=%d) | k0[10..11]=%d%d k4[30]=%d\n",
               ki, c26, bb, bm, bb7, bm7, zbit(13), ((a1>>13)^(sk[4]>>29))&1, zbit(15), (a1>>15)&1,
               (sk[0]>>11)&1, (sk[0]>>10)&1, (sk[4]>>30)&1);
    }
    return 0;
}
