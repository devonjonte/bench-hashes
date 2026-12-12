#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t C_CONST[4] = {0x61707865U, 0x3320646eU, 0x79622d32U, 0x6b206574U};
static inline uint32_t rotl(uint32_t x, int n){ return (x << n) | (x >> (32 - n)); }
static inline void QR(uint32_t *x, int a, int b, int c, int d){
    x[a]+=x[b]; x[d]=rotl(x[d]^x[a],16); x[c]+=x[d]; x[b]=rotl(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rotl(x[d]^x[a], 8); x[c]+=x[d]; x[b]=rotl(x[b]^x[c], 7);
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
    // Measure exact Forward-PNB neutrality of all 64 bits of (k[0], k[4]) for 3-round 32 B folded ChaCha (dt[0][14] -> y[2][1])!
    // Rank all 64 bits by their impact on z_sep, then test setting the bottom M = 20, 24, 28, 32, 36, 40 neutral bits
    // simultaneously to RANDOM GARBAGE across 8 random masks!!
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

    // Compute KEY-INDEPENDENT Forward-PNB neutrality of every bit b in 0..63 by measuring P(wt1_true<=12 == wt1_flipped<=12) over 2^18 random keys+tweaks!!
    double pnb_prob[64];
    #pragma omp parallel for schedule(static)
    for(int b=0; b<64; b++){
        uint64_t s = 0x7777ULL ^ (b + 1) * 0x9e3779b97f4a7c15ULL;
        auto nx=[&](){s+=0x9e3779b97f4a7c15ULL;uint64_t z=s;z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);};
        long long same = 0, tot = 1 << 18;
        for(long long i=0;i<tot;i++){
            uint64_t rk = nx(); uint32_t k0=(uint32_t)rk, k4=(uint32_t)(rk>>32), t=(uint32_t)nx();
            auto get_in = [&](uint32_t a, uint32_t c){
                uint32_t xa[16]={C_CONST[0],0,0,0,a,0,0,0,c,0,0,0,t,0,0,0};
                uint32_t xb[16]={C_CONST[0],0,0,0,a,0,0,0,c,0,0,0,t^(1U<<14),0,0,0};
                QR(xa,0,4,8,12); QR(xb,0,4,8,12);
                int w=__builtin_popcount(xa[0]^xb[0])+__builtin_popcount(xa[4]^xb[4])+__builtin_popcount(xa[8]^xb[8])+__builtin_popcount(xa[12]^xb[12]);
                return w <= 12;
            };
            uint32_t fk0 = (b<32)?(k0^(1U<<b)):k0, fk4 = (b>=32)?(k4^(1U<<(b-32))):k4;
            if(get_in(k0,k4) == get_in(fk0,fk4)) same++;
        }
        pnb_prob[b] = (double)same / tot;
    }
    vector<pair<double,int>> ord;
    for(int b=0;b<64;b++) ord.push_back({pnb_prob[b], b});
    sort(ord.rbegin(), ord.rend()); // highest neutrality first!

    printf("=== FORWARD R1-PNB NEUTRALITY SPECTRUM (3-round 32 B folded ChaCha, dt[0][14] -> y[2][1]) ===\n");
    for(int m_pnb : {24, 28, 32, 36, 40, 44, 48}){
        uint32_t m0=0, m4=0;
        for(int i=0;i<m_pnb;i++){ int b=ord[i].second; if(b<32) m0|=(1U<<b); else m4|=(1U<<(b-32)); }
        // Test with ALL m_pnb neutral bits zeroed (0) AND with 4 random garbage assignments of all m_pnb neutral bits!
        mt19937 rng(20261212 + m_pnb);
        double z_zero = score_w(k[0] & ~m0, k[4] & ~m4);
        double z_avg = 0, z_min = 1e9;
        for(int t=0;t<4;t++){
            uint32_t r0 = rng(), r4 = rng();
            double z = score_w((k[0] & ~m0) | (r0 & m0), (k[4] & ~m4) | (r4 & m4));
            z_avg += z / 4.0; if(z < z_min) z_min = z;
        }
        printf("  m_PNB = %2d (sig = %2d bits!!, min_neut=%.3f): z(PNBs=0)=%+6.2f | avg z(rand PNBs)=%+6.2f (min=%+6.2f)\n",
               m_pnb, 64 - m_pnb, ord[m_pnb-1].first, z_zero, z_avg, z_min);
    }
}
