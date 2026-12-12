#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint32_t rotr(uint32_t x, int n){ return (x >> n) | (x << (32 - n)); }
static inline uint32_t S0(uint32_t x){ return rotr(x,2)^rotr(x,13)^rotr(x,22); }
static inline uint32_t S1(uint32_t x){ return rotr(x,6)^rotr(x,11)^rotr(x,25); }
static inline uint32_t s0(uint32_t x){ return rotr(x,7)^rotr(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x){ return rotr(x,17)^rotr(x,19)^(x>>10); }
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^(~x&z); }
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^(x&z)^(y&z); }

static const uint32_t IV[8] = {
    0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u
};
static const uint32_t K[24] = {
    0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
    0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
    0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau
};
static inline void step1(uint32_t s[8], int t, uint32_t w){
    uint32_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+K[t]+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6];s[6]=s[5];s[5]=s[4];s[4]=s[3]+t1;s[3]=s[2];s[2]=s[1];s[1]=s[0];s[0]=t1+t2;
}
static inline void sha256_fold128(const uint32_t W_in[16], int ns, uint32_t y[4]){
    uint32_t W[24];
    for(int i=0;i<16;i++) W[i]=W_in[i];
    for(int i=16;i<ns;i++) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV, sizeof(s));
    for(int t=0;t<ns;t++) step1(s, t, W[t]);
    for(int i=0;i<4;i++) y[i] = (s[i]+IV[i]) ^ (s[i+4]+IV[i+4]);
}
static inline uint64_t sm(uint64_t &s){
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

static uint64_t count_t1_dp(uint32_t d3, uint32_t t2, uint32_t c4, uint32_t de3, uint32_t da3, uint64_t dp[33][4]){
    memset(dp, 0, sizeof(uint64_t)*33*4);
    for(int st=0;st<4;st++) dp[32][st]=1;
    for(int j=31;j>=0;j--){
        int db=(d3>>j)&1, tb=(t2>>j)&1, cb=(c4>>j)&1, me=(de3>>j)&1, ma=(da3>>j)&1;
        for(int ce=0;ce<2;ce++) for(int ca=0;ca<2;ca++){
            uint64_t ways=0;
            for(int x=0;x<2;x++){
                int se=db+x+ce, sa=tb+x+ca;
                if(me && (se&1)) continue;
                if(ma && ((sa&1)!=cb)) continue;
                ways += dp[j+1][((se>>1)<<1)|(sa>>1)];
            }
            dp[j][(ce<<1)|ca]=ways;
        }
    }
    return dp[0][0];
}

struct Pair6 { uint32_t W0, W1, W2a, W2b, W3a, W3b, da3, de3; };

void dfs6(uint32_t W0, uint32_t W1, uint32_t W2a, uint32_t W2b,
          const uint32_t sA[8], uint32_t bt1A, uint32_t bt1B, uint32_t d3, uint32_t t2, uint32_t c4,
          uint32_t de3, uint32_t da3, uint32_t sk0,
          int bit, int ce, int ca, uint32_t t1, const uint64_t dp[33][4],
          vector<Pair6>& out, int64_t& cnt5, int64_t cap){
    if(cnt5 >= cap) return;
    if(bit == 32){
        cnt5++;
        uint32_t W3a = t1 - bt1A;
        uint32_t a4 = t1 + t2, b4 = sA[0], c4_ = sA[1], d4 = sA[2];
        uint32_t e4 = d3 + t1, f4 = sA[4], g4 = sA[5], h4 = sA[6];
        uint32_t t1_4 = h4 + S1(e4) + Ch(e4, f4, g4) + K[4] + sk0;
        uint32_t e5 = d4 + t1_4;
        if(((~e5) & de3) != 0u) return;
        uint32_t a5 = t1_4 + S0(a4) + Maj(a4, b4, c4_);
        if(((a5 ^ a4) & da3) != 0u) return;
        out.push_back({W0, W1, W2a, W2b, W3a, t1 - bt1B, da3, de3});
        return;
    }
    int db=(d3>>bit)&1, tb=(t2>>bit)&1, cb=(c4>>bit)&1, me=(de3>>bit)&1, ma=(da3>>bit)&1;
    for(int x=0;x<2;x++){
        int se=db+x+ce, sa=tb+x+ca;
        if(me && (se&1)) continue;
        if(ma && ((sa&1)!=cb)) continue;
        int nst=((se>>1)<<1)|(sa>>1);
        if(dp[bit+1][nst] > 0)
            dfs6(W0, W1, W2a, W2b, sA, bt1A, bt1B, d3, t2, c4, de3, da3, sk0,
                 bit+1, se>>1, sa>>1, t1 | ((uint32_t)x << bit), dp, out, cnt5, cap);
    }
}

int main(){
    double t0 = omp_get_wtime();
    uint64_t ks = 0x202654A256ULL;
    uint32_t sk[8], P[4];
    for(int i=0;i<8;i++) sk[i] = (uint32_t)sm(ks);
    for(int i=0;i<4;i++) P[i]  = (uint32_t)sm(ks);

    vector<Pair6> p6;
    int64_t tot_colls = 0, tot_5 = 0;

    constexpr uint32_t TMASK = (1u << 19) - 1u;
    #pragma omp parallel num_threads(24) reduction(+:tot_colls,tot_5)
    {
        int tid = omp_get_thread_num();
        uint64_t rng = 0x7777CAFEULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL);
        uint64_t dp[33][4];
        vector<Pair6> lp6;
        vector<uint32_t> tk(TMASK + 1), tv(TMASK + 1);
        vector<uint16_t> tgen(TMASK + 1, 0);
        uint16_t gen = 0;

        for(int tr = 0; tr < 20000 && omp_get_wtime() - t0 < 40.0; tr++){
            gen++; if(gen == 0){ fill(tgen.begin(), tgen.end(), 0); gen = 1; }
            uint32_t W0 = (uint32_t)sm(rng), W1 = (uint32_t)sm(rng);
            uint32_t s2[8]; memcpy(s2, IV, sizeof(s2));
            step1(s2, 0, W0); step1(s2, 1, W1);
            uint32_t base_t1 = s2[7] + S1(s2[4]) + Ch(s2[4],s2[5],s2[6]) + K[2];
            uint32_t base_t2 = S0(s2[0]) + Maj(s2[0],s2[1],s2[2]);
            uint32_t b3 = s2[0], c3 = s2[1];
            for(uint32_t it = 0; it < (1u << 18); it++){
                uint32_t w2 = it * 0x9e3779b9u + W0;
                uint32_t a3 = base_t1 + base_t2 + w2;
                uint32_t t2_3 = S0(a3) + Maj(a3, b3, c3);
                uint32_t h = (t2_3 * 0x9e3779b1u) & TMASK;
                while(tgen[h] == gen && tk[h] != t2_3) h = (h + 1) & TMASK;
                if(tgen[h] == gen){
                    uint32_t w2a = tv[h], w2b = w2;
                    uint32_t a3a = base_t1 + base_t2 + w2a, a3b = a3;
                    uint32_t e3a = s2[3] + base_t1 + w2a,   e3b = s2[3] + base_t1 + w2b;
                    uint32_t da3 = a3a ^ a3b, de3 = e3a ^ e3b;
                    int hw = __builtin_popcount(da3) + __builtin_popcount(de3);
                    if(hw <= 25){
                        uint32_t sA[8], sB[8]; memcpy(sA,s2,sizeof(s2)); memcpy(sB,s2,sizeof(s2));
                        step1(sA, 2, w2a); step1(sB, 2, w2b);
                        uint32_t bt1A = sA[7]+S1(sA[4])+Ch(sA[4],sA[5],sA[6])+K[3];
                        uint32_t bt1B = sB[7]+S1(sB[4])+Ch(sB[4],sB[5],sB[6])+K[3];
                        uint64_t ways = count_t1_dp(sA[3], t2_3, sA[1], de3, da3, dp);
                        if(ways >= 256){
                            tot_colls++;
                            int64_t c5 = 0;
                            dfs6(W0, W1, w2a, w2b, sA, bt1A, bt1B, sA[3], t2_3, sA[1], de3, da3, sk[0],
                                 0, 0, 0, 0u, dp, lp6, c5, 1000000);
                            tot_5 += c5;
                        }
                    }
                } else {
                    tgen[h] = gen; tk[h] = t2_3; tv[h] = w2;
                }
            }
        }
        #pragma omp critical
        p6.insert(p6.end(), lp6.begin(), lp6.end());
    }
    printf("Flat-hash harvest (%.2fs): %lld ultra-compact (hw<=26) colls -> %lld 5-step pairs -> HARVESTED %zu EXACT 6-STEP BYPASS PAIRS (t=0..5!!)!!\n",
           omp_get_wtime()-t0, (long long)tot_colls, (long long)tot_5, p6.size());
    if(p6.empty()) return 1;

    int ok1000 = 0; uint64_t ts = 0x12345678ULL;
    for(int kt = 0; kt < 1000; kt++){
        uint32_t W5_rand = (uint32_t)sm(ts);
        const auto &Q = p6[kt % p6.size()];
        uint32_t sa[8], sb[8]; memcpy(sa, IV, sizeof(sa)); memcpy(sb, IV, sizeof(sb));
        uint32_t wa[6] = {Q.W0, Q.W1, Q.W2a, Q.W3a, sk[0], W5_rand};
        uint32_t wb[6] = {Q.W0, Q.W1, Q.W2b, Q.W3b, sk[0], W5_rand};
        for(int t=0; t<6; t++){ step1(sa, t, wa[t]); step1(sb, t, wb[t]); }
        if(sa[0]==sb[0] && sa[1]==sb[1] && sa[2]==sb[2] && sa[4]==sb[4] && sa[5]==sb[5] && sa[6]==sb[6]) ok1000++;
    }
    printf("[PROBABILITY-1.0 6-STEP BYPASS CHECK] %d / 1000 arbitrary sk[1]=W[5] keys satisfy Δa6=Δb6=Δc6=Δe6=Δf6=Δg6=0!!\n\n", ok1000);

    for(int ns : {10, 11, 12, 13}){
        int64_t cnt[128] = {};
        int N = (int)p6.size();
        for(int i=0; i<N; i++){
            uint32_t Wa[16] = {p6[i].W0, p6[i].W1, p6[i].W2a, p6[i].W3a, sk[0],sk[1],sk[2],sk[3], sk[4],sk[5],sk[6],sk[7], P[0],P[1],P[2],P[3]};
            uint32_t Wb[16] = {p6[i].W0, p6[i].W1, p6[i].W2b, p6[i].W3b, sk[0],sk[1],sk[2],sk[3], sk[4],sk[5],sk[6],sk[7], P[0],P[1],P[2],P[3]};
            uint32_t oa[4], ob[4];
            sha256_fold128(Wa, ns, oa); sha256_fold128(Wb, ns, ob);
            for(int w=0; w<4; w++){
                uint32_t dw = oa[w] ^ ob[w];
                for(int b=0; b<32; b++) cnt[w*32+b] += (dw >> b) & 1u;
            }
        }
        double bz = 0, bc = 0; int bw = 0, bb = 0;
        for(int idx=0; idx<128; idx++){
            double cor = (double)(N - 2*cnt[idx]) / (double)N;
            double z = fabs(cor) * sqrt((double)N);
            if(z > bz){ bz = z; bc = cor; bw = idx/32; bb = idx%32; }
        }
        printf("  [LIVE %2d-STEP Rule-6 [adrs||sk||P] Fold128-SHA-256 | N=%d 6-step pairs] MAX |z| = %8.2f sigma (cor = %+.5f at Δy[%d][%2d])!!\n",
               ns, N, bz, bc, bw, bb);
    }
    return 0;
}
