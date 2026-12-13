#include <bits/stdc++.h>
using namespace std;
static inline uint32_t ror(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t S0(uint32_t x){ return ror(x,2)^ror(x,13)^ror(x,22); }
static inline uint32_t S1(uint32_t x){ return ror(x,6)^ror(x,11)^ror(x,25); }
static inline uint32_t s0(uint32_t x){ return ror(x,7)^ror(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x){ return ror(x,17)^ror(x,19)^(x>>10); }
static inline uint32_t CH(uint32_t x,uint32_t y,uint32_t z){ return (x&y)^((~x)&z); }
static inline uint32_t MAJ(uint32_t x,uint32_t y,uint32_t z){ return (x&y)^(x&z)^(y&z); }

int main(){
    const uint32_t K38[38] = {
        0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb
    };
    uint32_t PCV[8] = {2510440793u,3020242837u,468731710u,514538364u,1695310803u,3863559483u,3976220445u,3950947027u};
    uint32_t PMX[16] = {3171188373u,499730577u,1270760843u,3353099274u,2338469345u,2641768686u,1453171616u,2497556930u,1179538525u,2818885938u,2901196405u,3358065010u,2588764008u,370382130u,3758975641u,1605534331u};
    uint32_t PMY[16] = {3171188373u,499730577u,1270760843u,3353099274u,2338469345u,2641768686u,1453171616u,3034427842u,1108237405u,2282015026u,2850925791u,3357543794u,2588764008u,370382130u,3758975641u,1542621819u};
    auto trace = [&](uint32_t* m, uint32_t A[42], uint32_t E[42], uint32_t W[38]){
        for(int i=0;i<16;i++) W[i]=m[i];
        for(int i=16;i<38;i++) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
        for(int i=0;i<4;i++){ A[3-i]=PCV[i]; E[3-i]=PCV[4+i]; } // offset +4: idx i+4 is step i!
        for(int i=0;i<38;i++){
            E[i+4] = A[i]+E[i]+S1(E[i+3])+CH(E[i+3],E[i+2],E[i+1])+K38[i]+W[i];
            A[i+4] = E[i+4]-A[i]+S0(A[i+3])+MAJ(A[i+3],A[i+2],A[i+1]);
        }
    };
    uint32_t Ax[42],Ex[42],Wx[38], Ay[42],Ey[42],Wy[38];
    trace(PMX,Ax,Ex,Wx); trace(PMY,Ay,Ey,Wy);
    uint32_t D15 = Wy[15]-Wx[15];
    uint32_t ds0_15 = s0(Wy[15])-s0(Wx[15]);
    uint32_t ds1_15 = s1(Wy[15])-s1(Wx[15]);
    uint32_t bEx15 = Ax[15]+Ex[15]+S1(Ex[18])+CH(Ex[18],Ex[17],Ex[16])+K38[15];
    uint32_t bEy15 = Ay[15]+Ey[15]+S1(Ey[18])+CH(Ey[18],Ey[17],Ey[16])+K38[15];
    uint32_t bAx15 = -Ax[15]+S0(Ax[18])+MAJ(Ax[18],Ax[17],Ax[16]);
    uint32_t bAy15 = -Ay[15]+S0(Ay[18])+MAJ(Ay[18],Ay[17],Ay[16]);
    uint32_t dE15_x = Ex[19]^Ey[19], dA15_x = Ax[19]^Ay[19];
    uint32_t dSC15 = (S1(Ey[19])+CH(Ey[19],Ey[18],Ey[17])) - (S1(Ex[19])+CH(Ex[19],Ex[18],Ex[17]));
    uint32_t dSM15 = (S0(Ay[19])+MAJ(Ay[19],Ay[18],Ay[17])) - (S0(Ax[19])+MAJ(Ax[19],Ax[18],Ax[17]));

    // EXHAUSTIVE EXACT COUNT OVER ALL 2^32 VALUES OF `w = W[15]` ON 64 CORES (< 0.4 SECONDS)!!
    uint64_t ok_s0=0, ok_s1=0, ok_s01=0, ok_ae=0, ok_sc=0, ok_sm=0, ok_all=0, ok_exact=0;
    #pragma omp parallel for reduction(+:ok_s0,ok_s1,ok_s01,ok_ae,ok_sc,ok_sm,ok_all,ok_exact) schedule(static)
    for(uint64_t wi=0; wi<(1ULL<<32); wi++){
        uint32_t w = (uint32_t)wi, wy = w + D15;
        bool bs0 = (s0(wy)-s0(w)) == ds0_15;
        bool bs1 = (s1(wy)-s1(w)) == ds1_15;
        uint32_t ex = bEx15 + w, ey = bEy15 + wy;
        uint32_t ax = ex + bAx15, ay = ey + bAy15;
        bool bae = ((ex^ey)==dE15_x) && ((ax^ay)==dA15_x);
        if(bs0) ok_s0++;
        if(bs1) ok_s1++;
        if(bs0 && bs1) ok_s01++;
        if(bae){
            ok_ae++;
            bool bsc = ((S1(ey)+CH(ey,Ey[18],Ey[17])) - (S1(ex)+CH(ex,Ex[18],Ex[17]))) == dSC15;
            bool bsm = ((S0(ay)+MAJ(ay,Ay[18],Ay[17])) - (S0(ax)+MAJ(ax,Ax[18],Ax[17]))) == dSM15;
            if(bsc) ok_sc++;
            if(bsm) ok_sm++;
            if(bsc && bsm) ok_exact++;
            if(bs0 && bs1 && bsc && bsm) ok_all++;
        }
    }
    double N = 4294967296.0;
    printf("=== EXHAUSTIVE 2^32 EXACT COUNT FOR SHA-256-r39 SHIFTED-(+1) P8 ROW 15 ===\n");
    printf("  s0 exact:        %12llu / 2^32 = 2^%.4f\n", (unsigned long long)ok_s0, log2(ok_s0/N));
    printf("  s1 exact:        %12llu / 2^32 = 2^%.4f\n", (unsigned long long)ok_s1, log2(ok_s1/N));
    printf("  s0 & s1 exact:   %12llu / 2^32 = 2^%.4f\n", (unsigned long long)ok_s01, log2(ok_s01/N));
    printf("  A15 & E15 exact: %12llu / 2^32 = 2^%.4f\n", (unsigned long long)ok_ae, log2(ok_ae/N));
    printf("  AE & dSC15:      %12llu / 2^32 = 2^%.4f\n", (unsigned long long)ok_sc, log2(max((uint64_t)1,ok_sc)/N));
    printf("  AE & dSM15:      %12llu / 2^32 = 2^%.4f\n", (unsigned long long)ok_sm, log2(max((uint64_t)1,ok_sm)/N));
    printf("  AE & dSC & dSM:  %12llu / 2^32 = 2^%.4f\n", (unsigned long long)ok_exact, log2(max((uint64_t)1,ok_exact)/N));
    printf("  ALL (s0,s1,AE,SC,SM): %7llu / 2^32 = %s\n", (unsigned long long)ok_all,
           ok_all ? ("2^" + to_string(log2(ok_all/N))).c_str() : "EXACTLY 0 OUT OF 2^32 (ONLY Wx[15] ITSELF?)");
    return 0;
}
