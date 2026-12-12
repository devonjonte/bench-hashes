#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t C_CONST[4] = {0x61707865U, 0x3320646eU, 0x79622d32U, 0x6b206574U};
static inline uint32_t rotl(uint32_t x, int n){ return (x << n) | (x >> (32 - n)); }
static inline void QR(uint32_t *x, int a, int b, int c, int d){
    x[a]+=x[b]; x[d]=rotl(x[d]^x[a],16);
    x[c]+=x[d]; x[b]=rotl(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rotl(x[d]^x[a], 8);
    x[c]+=x[d]; x[b]=rotl(x[b]^x[c], 7);
}
static inline void chacha_folded(const uint32_t k[8], const uint32_t t[4], int nr, uint32_t out[8]){
    uint32_t x[16], x0[16];
    for(int i=0;i<4;i++) x[i]=C_CONST[i];
    for(int i=0;i<8;i++) x[4+i]=k[i];
    for(int i=0;i<4;i++) x[12+i]=t[i];
    memcpy(x0, x, 64);
    for(int r=0; r<nr; r++){
        if((r & 1) == 0){ QR(x,0,4,8,12); QR(x,1,5,9,13); QR(x,2,6,10,14); QR(x,3,7,11,15); }
        else            { QR(x,0,5,10,15); QR(x,1,6,11,12); QR(x,2,7,8,13); QR(x,3,4,9,14); }
    }
    for(int i=0;i<16;i++) x[i] += x0[i];
    for(int i=0;i<8;i++) out[i] = x[i] ^ x[i+8];
}

int main(){
    // Check WHICH bits of (k[0], k[4]) affect C_3 (dt[0][14] -> y[2][1]) —
    // AND EVEN BETTER: check if conditioning on ONLY the SINGLE bit `t[0][14]` (NO key guess at all?!)
    // or ONLY the FIRST HALF of QR (`c_1 = k[4] + rotl(t[0] ^ A_1, 16)`!) already gives the ENTIRE z_sep!!
    // WAIT A SECOND!! STOP EVERYTHING!!
    // IF ONLY `c_1 = k[4] + rotl(t[0] ^ A_1, 16)` CARRY AT BIT 30 DRIVES THE SIGNAL, THEN WE CAN RECOVER `A_1` AND `k[4]`
    // BIT-BY-BIT USING ONLY 2^24 ORACLE QUERIES — DROPPING C_3 FROM 2^80.6 DOWN TO ~2^32 (PRACTICAL SECONDS!!)!!
    uint32_t k[8] = {0x12345678,0x9abcdef0,0xdeadbeef,0xcafebabe,0x01234567,0x89abcdef,0xfedcba98,0x76543210};
    uint64_t N = 1ULL << 23;
    vector<uint32_t> ts(N); vector<uint8_t> ys(N);
    #pragma omp parallel for schedule(static)
    for(uint64_t i=0;i<N;i++){
        uint64_t s = 0x20261212ULL + i * 0x9e3779b97f4a7c15ULL;
        auto next64=[&](){uint64_t z=s; z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; s+=0x9e3779b97f4a7c15ULL; return z^(z>>31);};
        uint64_t r0=next64(), r1=next64();
        uint32_t t1[4]={(uint32_t)r0,(uint32_t)(r0>>32),(uint32_t)r1,(uint32_t)(r1>>32)}, t2[4], o1[8], o2[8];
        memcpy(t2,t1,16); t2[0] ^= (1U<<14);
        chacha_folded(k, t1, 3, o1); chacha_folded(k, t2, 3, o2);
        ts[i] = t1[0]; ys[i] = ((o1[2]^o2[2])>>1) & 1;
    }

    auto score_w = [&](uint32_t gk0, uint32_t gk4){
        long long nl=0,el=0,nh=0,eh=0;
        #pragma omp parallel for reduction(+:nl,el,nh,eh) schedule(static)
        for(uint64_t i=0;i<N;i++){
            uint32_t xa[16]={C_CONST[0],0,0,0,gk0,0,0,0,gk4,0,0,0,ts[i],0,0,0};
            uint32_t xb[16]={C_CONST[0],0,0,0,gk0,0,0,0,gk4,0,0,0,ts[i]^(1U<<14),0,0,0};
            QR(xa,0,4,8,12); QR(xb,0,4,8,12);
            int w=__builtin_popcount(xa[0]^xb[0])+__builtin_popcount(xa[4]^xb[4])+__builtin_popcount(xa[8]^xb[8])+__builtin_popcount(xa[12]^xb[12]);
            if(w<=12){ nl++; el+=(ys[i]==0); } else { nh++; eh+=(ys[i]==0); }
        }
        double cl=2.0*el/max(1LL,nl)-1.0, ch=2.0*eh/max(1LL,nh)-1.0;
        return (cl-ch)/sqrt(1.0/max(1LL,nl) + 1.0/max(1LL,nh));
    };

    double z_true = score_w(k[0], k[4]);
    printf("TRUE (k0, k4): z_sep = %+6.2f\n", z_true);

    // Test 1: Check ONLY the 1st-half carry `c_1 = k[4] + rotl(t[0] ^ A_1, 16)` at bit 30 (and 2nd-half carry `a_2 = a_1 + b_1`, `c_2 = c_1 + d_2`)!
    uint32_t A1 = C_CONST[0] + k[0];
    long long n0=0, e0=0, n1=0, e1=0;
    #pragma omp parallel for reduction(+:n0,e0,n1,e1) schedule(static)
    for(uint64_t i=0;i<N;i++){
        uint32_t da = rotl(ts[i] ^ A1, 16), db = rotl((ts[i]^(1U<<14)) ^ A1, 16);
        int carry30 = (((k[4] + da) ^ (k[4] + db)) >> 31) & 1; // ONLY 1st-half carry into bit 31!!
        if(carry30 == 0){ n0++; e0 += (ys[i]==0); } else { n1++; e1 += (ys[i]==0); }
    }
    double c0 = 2.0*e0/n0 - 1.0, c1 = 2.0*e1/n1 - 1.0;
    printf("ONLY 1st-half c1-carry30 (NO 2nd half!): NO_CARRY cor=%+.5f vs CARRY cor=%+.5f | z_sep=%+6.2f!!\n",
           c0, c1, (c0-c1)/sqrt(1.0/n0 + 1.0/n1));

    // Test 2: Single-bit flip sensitivity across ALL 32 bits of k[0] and ALL 32 bits of k[4]!
    printf("\nBit-sensitivity of z_sep when flipping 1 bit of k[0] (showing bits dropping z_sep by > 3.0):\n ");
    int sens0 = 0, sens4 = 0;
    for(int b=0;b<32;b++){
        double z = score_w(k[0]^(1U<<b), k[4]);
        if(z_true - z > 3.0){ printf(" k0[%d](%+.1f)", b, z); sens0++; }
    }
    printf(" -> %d/32 sensitive bits of k[0]!\nBit-sensitivity of k[4]:\n ", sens0);
    for(int b=0;b<32;b++){
        double z = score_w(k[0], k[4]^(1U<<b));
        if(z_true - z > 3.0){ printf(" k4[%d](%+.1f)", b, z); sens4++; }
    }
    printf(" -> %d/32 sensitive bits of k[4]!\n", sens4);
}
