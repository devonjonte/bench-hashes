// Diagnose WHICH exact key bits of (k[0], k[4]) are uniquely identified (RANK #1!) by 3-round 32B-folded ChaCha
// using dt = 1<<14 (and ALL 32 rotations!) with our 739σ fold-canceling mask M_c = rotr(dy[6],7)^dy[2]^rotl(dy[2],1)[26]!
// Remember: in c1 = k4 + d1 (where d1 = rotl(t0 ^ a1, 16)), flipping d1[30] produces NO carry to bit 31 iff:
//     k4[30] ^ carry_in_30(k4[29..0], (t0^a1)[13..0]) == 0!
// Look at bit 29 alone: carry_in_30 = maj(k4[29], t0[13]^a1[13], carry_in_29)!
// Wait: for a FIXED t0[13], does the correlation depend on t0[13], t0[12], t0[11], t0[10], t0[9], t0[8]?
// YES!! Let's literally measure the correlation CONDITIONED ON EACH SINGLE PUBLIC BIT t0[b] (b=0..31)!!
// If cor(t0[b]=0) != cor(t0[b]=1), THAT DIRECTLY LEAKS a1[b] (i.e. k0!) IN O(1) TIME WITHOUT ANY SEARCH!!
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
    const uint32_t DT = 1u << 14;
    const int Q = 1 << 20; // 1M pairs -> 0.05s!
    // Check across 4 random keys WHICH bits of t0 modulate cor(M_0[26]) AND HOW they depend on (a1, k4)!!
    for(int ki=0;ki<4;ki++){
        uint32_t sk[8]; for(int i=0;i<8;i++) sk[i]=(uint32_t)rng();
        uint32_t a1 = CCONST[0] + sk[0];
        long long n0[32]={0}, o0[32]={0}, n1[32]={0}, o1[32]={0};
        #pragma omp parallel
        {
            long long ln0[32]={0}, lo0[32]={0}, ln1[32]={0}, lo1[32]={0};
            #pragma omp for
            for(int i=0;i<Q;i++){
                uint64_t s = (uint64_t)(i+1) * 0x517CC1B727220A95ULL + ki*1000003ULL;
                uint32_t tw[4]  = {(uint32_t)s, (uint32_t)(s>>32), (uint32_t)(s*0xBF58476D1CE4E5B9ULL), (uint32_t)((s*0x94D049BB133111EBULL)>>32)};
                uint32_t tw2[4] = {tw[0]^DT, tw[1], tw[2], tw[3]};
                uint32_t y1[8], y2[8];
                chacha_fold(sk, tw, 3, y1); chacha_fold(sk, tw2, 3, y2);
                uint32_t d2 = y1[2]^y2[2], d6 = y1[6]^y2[6];
                uint32_t m = rotr(d6, 7) ^ d2 ^ rotl(d2, 1);
                int mv = (m >> 26) & 1;
                for(int b=0;b<32;b++){
                    if((tw[0]>>b)&1){ ln1[b]++; lo1[b]+=mv; }
                    else            { ln0[b]++; lo0[b]+=mv; }
                }
            }
            #pragma omp critical
            for(int b=0;b<32;b++){ n0[b]+=ln0[b]; o0[b]+=lo0[b]; n1[b]+=ln1[b]; o1[b]+=lo1[b]; }
        }
        printf("=== Key #%d: a1=%08x k0=%08x k4=%08x ===\n", ki, a1, sk[0], sk[4]);
        for(int b=0;b<32;b++){
            double c0 = 1.0 - 2.0*o0[b]/n0[b], c1 = 1.0 - 2.0*o1[b]/n1[b];
            double z = (c0 - c1) * sqrt((double)Q / 4.0);
            if(fabs(z) > 4.0){
                int pb = (b + 16) & 31;
                printf("  t0[%2d]: c(0)=%+.4f c(1)=%+.4f (z=%+6.1fσ) | a1[%2d]=%d, k4[%2d]=%d, a1^k4=%d\n",
                       b, c0, c1, z, b, (a1>>b)&1, pb, (sk[4]>>pb)&1, ((a1>>b)^(sk[4]>>pb))&1);
            }
        }
    }
    return 0;
}
