#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <omp.h>

static uint64_t K512[80];
static inline uint64_t ror64(uint64_t x, int n) { return (x >> n) | (x << (64 - n)); }
static inline uint64_t S0_64(uint64_t x) { return ror64(x, 28) ^ ror64(x, 34) ^ ror64(x, 39); }
static inline uint64_t S1_64(uint64_t x) { return ror64(x, 14) ^ ror64(x, 18) ^ ror64(x, 41); }
static inline uint64_t s0_64(uint64_t x) { return ror64(x, 1) ^ ror64(x, 8) ^ (x >> 7); }
static inline uint64_t s1_64(uint64_t x) { return ror64(x, 19) ^ ror64(x, 61) ^ (x >> 6); }
static inline uint64_t Ch64(uint64_t x, uint64_t y, uint64_t z) { return (x & y) ^ (~x & z); }
static inline uint64_t Maj64(uint64_t x, uint64_t y, uint64_t z) { return (x & y) ^ (x & z) ^ (y & z); }
struct U256 { uint64_t w[4]; };
static U256 mul256(U256 a, U256 b) {
    U256 r={{0,0,0,0}};
    for(int i=0;i<4;i++){__uint128_t c=0;for(int j=0;i+j<4;j++){__uint128_t cur=(__uint128_t)a.w[i]*b.w[j]+r.w[i+j]+c;r.w[i+j]=(uint64_t)cur;c=cur>>64;}}
    return r;
}
static bool le256(U256 a, U256 b){for(int i=3;i>=0;i--)if(a.w[i]!=b.w[i])return a.w[i]<b.w[i];return true;}
static uint64_t frac_root_64(uint64_t p, int k) {
    __uint128_t lo=0, hi=((__uint128_t)16)<<64; U256 tgt={{0,0,0,0}}; tgt.w[k]=p;
    while(lo+1<hi){__uint128_t m=(lo+hi)>>1;U256 mv={{(uint64_t)m,(uint64_t)(m>>64),0,0}};U256 pw=mul256(mv,mv);if(k==3)pw=mul256(pw,mv);if(le256(pw,tgt))lo=m;else hi=m;}
    return (uint64_t)lo;
}
static inline uint64_t sm(uint64_t &x){uint64_t z=(x+=0x9e3779b97f4a7c15ULL);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
static void fold128_sha512(const uint64_t iv[8], uint64_t w0, uint64_t w1, int nr, uint64_t out[2]) {
    uint64_t W[16] = {w0, w1, 0,0,0,0,0,0, 0,0,0,0,0,0,0,0};
    uint64_t a=iv[0],b=iv[1],c=iv[2],d=iv[3],e=iv[4],f=iv[5],g=iv[6],h=iv[7];
    for (int t = 0; t < nr; t++) {
        uint64_t wt = W[t];
        uint64_t t1 = h + S1_64(e) + Ch64(e,f,g) + K512[t] + wt;
        uint64_t t2 = S0_64(a) + Maj64(a,b,c);
        h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
    }
    uint64_t st[8] = {iv[0]+a, iv[1]+b, iv[2]+c, iv[3]+d, iv[4]+e, iv[5]+f, iv[6]+g, iv[7]+h};
    out[0] = st[0] ^ st[2] ^ st[4] ^ st[6];
    out[1] = st[1] ^ st[3] ^ st[5] ^ st[7];
}
int main() {
    std::vector<int> primes;
    for(int x=2;(int)primes.size()<80;x++){bool ok=true;for(int p:primes){if(p*p>x)break;if(x%p==0){ok=false;break;}}if(ok)primes.push_back(x);}
    for(int i=0;i<80;i++) K512[i] = frac_root_64(primes[i], 3);
    printf("=== WAVE 76B: DEFENSIVE W2 AUDIT ON KEYED-IV Fold128-SHA-512 (58-bit tweak in W[0], 1M pairs x 8 keys) ===\n");
    const uint64_t N = 1ULL << 20;
    for (int nr = 7; nr <= 11; nr++) {
        double worst_z = 0.0;
        for (int k = 0; k < 8; k++) {
            uint64_t kr = 0x76000000ULL + (uint64_t)k * 0x123456789ULL;
            uint64_t iv[8]; for (int i=0;i<8;i++) iv[i] = sm(kr);
            uint64_t cnt[128] = {0};
            #pragma omp parallel
            {
                int tid = omp_get_thread_num();
                uint64_t r = 0x76760000ULL ^ ((uint64_t)(k*100+tid+1)*0x9e3779b97f4a7c15ULL);
                uint64_t loc[128] = {0};
                #pragma omp for schedule(static)
                for (uint64_t i = 0; i < N; i++) {
                    uint64_t w0 = sm(r) & ((1ULL << 58) - 1);
                    uint64_t o1[2], o2[2];
                    fold128_sha512(iv, w0, 0, nr, o1);
                    fold128_sha512(iv, w0 ^ (1ULL << 57), 0, nr, o2);
                    uint64_t d0 = o1[0] ^ o2[0], d1 = o1[1] ^ o2[1];
                    for (int b = 0; b < 64; b++) { loc[b] += (d0 >> b) & 1; loc[64+b] += (d1 >> b) & 1; }
                }
                #pragma omp critical
                for (int b = 0; b < 128; b++) cnt[b] += loc[b];
            }
            for (int b = 0; b < 128; b++) {
                double z = std::fabs((double)cnt[b] - 0.5 * (double)N) / (0.5 * std::sqrt((double)N));
                if (z > worst_z) worst_z = z;
            }
        }
        printf("  Fold128-SHA-512 W2 (Keyed-IV, W[0].b57) r=%2d/80: max |Z| over 8 keys x 128 bits = %6.2f sigma (%s)\n",
               nr, worst_z, worst_z < 5.0 ? "SEALED!" : "BROKEN");
    }
    return 0;
}
