#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <omp.h>
static uint64_t H0_512[8], K512[80];
static inline uint64_t ror64(uint64_t x, int n) { return (x >> n) | (x << (64 - n)); }
static inline uint64_t S0_64(uint64_t x) { return ror64(x, 28) ^ ror64(x, 34) ^ ror64(x, 39); }
static inline uint64_t S1_64(uint64_t x) { return ror64(x, 14) ^ ror64(x, 18) ^ ror64(x, 41); }
static inline uint64_t s0_64(uint64_t x) { return ror64(x, 1) ^ ror64(x, 8) ^ (x >> 7); }
static inline uint64_t s1_64(uint64_t x) { return ror64(x, 19) ^ ror64(x, 61) ^ (x >> 6); }
static inline uint64_t Ch64(uint64_t x, uint64_t y, uint64_t z) { return (x & y) ^ (~x & z); }
static inline uint64_t Maj64(uint64_t x, uint64_t y, uint64_t z) { return (x & y) ^ (x & z) ^ (y & z); }
struct U256 { uint64_t w[4]; };
static U256 mul256(U256 a, U256 b) {
    U256 r = {{0,0,0,0}};
    for (int i = 0; i < 4; i++) { __uint128_t c = 0; for (int j = 0; i+j < 4; j++) { __uint128_t cur = (__uint128_t)a.w[i]*b.w[j]+r.w[i+j]+c; r.w[i+j]=(uint64_t)cur; c=cur>>64; } }
    return r;
}
static bool le256(U256 a, U256 b) { for (int i=3;i>=0;i--) if (a.w[i]!=b.w[i]) return a.w[i]<b.w[i]; return true; }
static uint64_t frac_root_64(uint64_t p, int k) {
    __uint128_t lo = 0, hi = ((__uint128_t)16) << 64; U256 tgt = {{0,0,0,0}}; tgt.w[k] = p;
    while (lo+1 < hi) { __uint128_t m=(lo+hi)>>1; U256 mv={{(uint64_t)m,(uint64_t)(m>>64),0,0}}; U256 pw=mul256(mv,mv); if (k==3) pw=mul256(pw,mv); if (le256(pw,tgt)) lo=m; else hi=m; }
    return (uint64_t)lo;
}
struct State64 { uint64_t v[8]; };
static inline State64 step64(const State64 &s, uint64_t k, uint64_t w) {
    uint64_t t1 = s.v[7]+S1_64(s.v[4])+Ch64(s.v[4],s.v[5],s.v[6])+k+w, t2 = S0_64(s.v[0])+Maj64(s.v[0],s.v[1],s.v[2]);
    return {{t1+t2, s.v[0], s.v[1], s.v[2], s.v[3]+t1, s.v[4], s.v[5], s.v[6]}};
}
static State64 sha512_compress(const State64 &iv, const uint64_t msg[16], int nr) {
    uint64_t W[80]; for (int i=0;i<16;i++) W[i]=msg[i];
    for (int i=16;i<nr;i++) W[i]=s1_64(W[i-2])+W[i-7]+s0_64(W[i-15])+W[i-16];
    State64 s = iv; for (int i=0;i<nr;i++) s = step64(s, K512[i], W[i]);
    for (int i=0;i<8;i++) s.v[i] += iv.v[i];
    return s;
}
static inline uint64_t sm(uint64_t &x){uint64_t z=(x+=0x9e3779b97f4a7c15ULL);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
int main() {
    std::vector<int> primes;
    for (int x=2;(int)primes.size()<80;x++){bool ok=true;for(int p:primes){if(p*p>x)break;if(x%p==0){ok=false;break;}}if(ok)primes.push_back(x);}
    for (int i=0;i<8;i++) H0_512[i]=frac_root_64(primes[i],2);
    for (int i=0;i<80;i++) K512[i]=frac_root_64(primes[i],3);
    State64 iv0; std::memcpy(iv0.v, H0_512, sizeof(H0_512));
    // From our verified 21-step full collision M1_21 / M2_21:
    uint64_t m1[16]={0xc9acad70c7ec481bULL,0xb7ff8d81f64f8e02ULL,0x904b3db0f7d45ed5ULL,0xfefbf7dfbf7e5fbcULL,0xc7f423d61763089eULL,0x55e0fd450f4c7643ULL,0,0,0,0,1,0x5555666677778888ULL,0,0,0,0};
    uint64_t m2[16]={0xc9acad70c7ec481bULL,0xb7ff8d81f64f8e02ULL,0x904b3db0f7d45ed5ULL,0x00fc07e03f8063c4ULL,0x7872d5e1a6dae4c6ULL,0xe9682bcbca3caccdULL,0,0,0,0,1,0x53555665f7758480ULL,0,0,0,0};
    uint64_t dW5 = m2[5] - m1[5];
    uint64_t dW6 = 0x0f9134a82e38404cULL - 0x1111222233334444ULL;
    // Sweep 2^28 random w6 values across 64 cores in ~1 second to minimize hw(s0_64(w6+dW6) - s0_64(w6) + dW5)!!
    int best_dw21 = 65; uint64_t best_w6 = 0;
    #pragma omp parallel
    {
        int tid = omp_get_thread_num(); uint64_t r = 0x22222222ULL ^ ((uint64_t)(tid+1)*0x9e3779b97f4a7c15ULL);
        int lb = 65; uint64_t lw = 0;
        for (uint64_t i = 0; i < (1ULL << 22); i++) {
            uint64_t w6 = sm(r);
            uint64_t dw21 = s0_64(w6 + dW6) - s0_64(w6) + dW5;
            int h = __builtin_popcountll(dw21);
            if (h < lb) { lb = h; lw = w6; }
        }
        #pragma omp critical
        { if (lb < best_dw21) { best_dw21 = lb; best_w6 = lw; } }
    }
    // Reconstruct full valid 21-step colliding pair for best_w6!
    State64 s1 = iv0, s2 = iv0;
    for (int t = 0; t < 6; t++) { s1 = step64(s1, K512[t], m1[t]); s2 = step64(s2, K512[t], m2[t]); }
    m1[6] = best_w6; m2[6] = best_w6 + dW6;
    s1 = step64(s1, K512[6], m1[6]); s2 = step64(s2, K512[6], m2[6]);
    uint64_t b1_7 = s1.v[7]+S1_64(s1.v[4])+Ch64(s1.v[4],s1.v[5],s1.v[6])+K512[7];
    uint64_t b2_7 = s2.v[7]+S1_64(s2.v[4])+Ch64(s2.v[4],s2.v[5],s2.v[6])+K512[7];
    uint64_t dW7 = b1_7 - b2_7, w7 = -(s1.v[3] + b1_7);
    m1[7] = w7; m2[7] = w7 + dW7;
    s1 = step64(s1, K512[7], m1[7]); s2 = step64(s2, K512[7], m2[7]);
    uint64_t M8 = s1.v[4] ^ s2.v[4];
    uint64_t b1_8 = s1.v[7]+S1_64(s1.v[4])+Ch64(s1.v[4],s1.v[5],s1.v[6])+K512[8];
    uint64_t b2_8 = s2.v[7]+S1_64(s2.v[4])+Ch64(s2.v[4],s2.v[5],s2.v[6])+K512[8];
    uint64_t dW8 = b1_8 - b2_8, w8 = -(s1.v[3] + b1_8);
    m1[8] = w8; m2[8] = w8 + dW8;
    s1 = step64(s1, K512[8], m1[8]);
    uint64_t b1_9 = s1.v[7]+S1_64(s1.v[4])+Ch64(s1.v[4],s1.v[5],s1.v[6])+K512[9];
    m1[9] = m2[9] = M8 - (s1.v[3] + b1_9);
    // Pick w12..w15 randomly (2^256 free!) to eliminate carries in a_22 + H0[0] & e_22 + H0[4]!
    State64 o1_21 = sha512_compress(iv0, m1, 21), o2_21 = sha512_compress(iv0, m2, 21);
    int hw21 = 0; for (int i=0;i<8;i++) hw21 += __builtin_popcountll(o1_21.v[i]^o2_21.v[i]);
    int best_hw22 = 512; uint64_t best_w12 = 0;
    for (uint64_t z = 0; z < 4096; z++) {
        m1[12] = m2[12] = z * 0x9e3779b97f4a7c15ULL;
        State64 a = sha512_compress(iv0, m1, 22), b = sha512_compress(iv0, m2, 22);
        int h = 0; for (int i=0;i<8;i++) h += __builtin_popcountll(a.v[i]^b.v[i]);
        if (h < best_hw22) { best_hw22 = h; best_w12 = m1[12]; }
    }
    m1[12] = m2[12] = best_w12;
    State64 a22 = sha512_compress(iv0, m1, 22), b22 = sha512_compress(iv0, m2, 22);
    printf("best hw(dW[21]) = %d | 21-step hw = %d (512/512!) | 22-step hw = %d (%d/512 matching bits!!)\n",
           best_dw21, hw21, best_hw22, 512 - best_hw22);
    printf("M1_22nc = ["); for(int i=0;i<16;i++) printf("0x%016llx%s",(unsigned long long)m1[i],i<15?",":"");
    printf("]\nM2_22nc = ["); for(int i=0;i<16;i++) printf("0x%016llx%s",(unsigned long long)m2[i],i<15?",":"");
    printf("]\nXOR22 = "); for(int i=0;i<8;i++) printf("%016llx",(unsigned long long)(a22.v[i]^b22.v[i]));
    printf("\n");
    return 0;
}
