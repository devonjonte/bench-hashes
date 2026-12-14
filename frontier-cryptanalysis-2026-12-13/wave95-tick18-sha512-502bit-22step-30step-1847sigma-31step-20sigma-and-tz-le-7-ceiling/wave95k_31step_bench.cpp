
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <vector>
#include <omp.h>
static inline uint64_t ror64(uint64_t x, int r) { return (x >> r) | (x << (64 - r)); }
static inline uint64_t S0_64(uint64_t x) { return ror64(x,28)^ror64(x,34)^ror64(x,39); }
static inline uint64_t S1_64(uint64_t x) { return ror64(x,14)^ror64(x,18)^ror64(x,41); }
static inline uint64_t s0_64(uint64_t x) { return ror64(x,1)^ror64(x,8)^(x>>7); }
static inline uint64_t s1_64(uint64_t x) { return ror64(x,19)^ror64(x,61)^(x>>6); }
static inline uint64_t Ch64(uint64_t x,uint64_t y,uint64_t z) { return (x&y)^(~x&z); }
static inline uint64_t Maj64(uint64_t x,uint64_t y,uint64_t z) { return (x&y)^(x&z)^(y&z); }
static uint64_t H0_512[8], K512[80];
struct U256 { uint64_t w[4]; };
static U256 mul128(unsigned __int128 a, unsigned __int128 b) {
    uint64_t a0=a, a1=a>>64, b0=b, b1=b>>64;
    unsigned __int128 p00=(unsigned __int128)a0*b0, p01=(unsigned __int128)a0*b1, p10=(unsigned __int128)a1*b0, p11=(unsigned __int128)a1*b1;
    unsigned __int128 mid=(p00>>64)+(uint64_t)p01+(uint64_t)p10, hi=p11+(p01>>64)+(p10>>64)+(mid>>64);
    return {{(uint64_t)p00,(uint64_t)mid,(uint64_t)hi,(uint64_t)(hi>>64)}};
}
static uint64_t frac_root_64(uint64_t p, int k) {
    unsigned __int128 lo=0, hi=(unsigned __int128)1<<70;
    while (lo+1<hi) {
        unsigned __int128 m=lo+((hi-lo)>>1); U256 m2=mul128(m,m); bool le;
        if (k==2) le=(m2.w[3]==0 && m2.w[2]<p)||(m2.w[3]==0 && m2.w[2]==p && m2.w[1]==0 && m2.w[0]==0);
        else {
            U256 t1=mul128(((unsigned __int128)m2.w[1]<<64)|m2.w[0], m);
            unsigned __int128 t2=(unsigned __int128)m2.w[2]*m, c2=(unsigned __int128)t1.w[2]+(uint64_t)t2;
            unsigned __int128 w3=(unsigned __int128)t1.w[3]+(t2>>64)+(c2>>64);
            le=(w3<p)||(w3==p && (uint64_t)c2==0 && t1.w[1]==0 && t1.w[0]==0);
        }
        if (le) lo=m; else hi=m;
    }
    return (uint64_t)lo;
}
struct State64 { uint64_t v[8]; };
static inline State64 step64(const State64 &s, uint64_t k, uint64_t w) {
    uint64_t t1=s.v[7]+S1_64(s.v[4])+Ch64(s.v[4],s.v[5],s.v[6])+k+w, t2=S0_64(s.v[0])+Maj64(s.v[0],s.v[1],s.v[2]);
    return {{t1+t2,s.v[0],s.v[1],s.v[2],s.v[3]+t1,s.v[4],s.v[5],s.v[6]}};
}
static State64 sha512_c(const State64 &iv, const uint64_t msg[16], int nr) {
    uint64_t W[80]; for(int i=0;i<16;i++) W[i]=msg[i];
    for(int i=16;i<nr;i++) W[i]=s1_64(W[i-2])+W[i-7]+s0_64(W[i-15])+W[i-16];
    State64 s=iv; for(int i=0;i<nr;i++) s=step64(s,K512[i],W[i]);
    for(int i=0;i<8;i++) s.v[i]+=iv.v[i];
    return s;
}
static inline uint64_t peel_a_m7_64(const State64 &H, const State64 &iv) {
    uint64_t a[8]; for(int i=0;i<4;i++) a[i]=H.v[i]-iv.v[i];
    for(int k=0;k<4;k++) { uint64_t ek=H.v[4+k]-iv.v[4+k]; a[k+4]=S0_64(a[k+1])+Maj64(a[k+1],a[k+2],a[k+3])-(a[k]-ek); }
    return a[7];
}
static inline uint64_t sm(uint64_t &x) { uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

static const uint64_t BM1[16] = {0x682a0f12357aaba9ULL,0x6044fb002cfbd60aULL,0xa0579755121be3edULL,0x1fc0fe07f01f9bcfULL,0x5df3297a97264567ULL,0x6fd005a2cca88f8cULL,0x704527bd4d81737dULL,0x4a2b9123cda72880ULL,0xca407e57945e9a03ULL,0xa117e87b4678e561ULL,0x0000000000000001ULL,0x5555666677778888ULL,0x0000000000000000ULL,0x0000000000000000ULL,0xc1f8c3453b0555b1ULL,0x0000000000000000ULL};
static const uint64_t BM2[16] = {0x682a0f12357aaba9ULL,0x6044fb002cfbd60aULL,0xa0579755121be3edULL,0x2041020810201cd1ULL,0x721294f77b483e71ULL,0xf053e69254461edeULL,0x8fbd789d4d5ef383ULL,0x61e34d2629a5a7b6ULL,0x38300ddcee3f0f0eULL,0xa117e87b4678e561ULL,0x0000000000000001ULL,0x54d5626657770786ULL,0x0000000000000000ULL,0x0000000000000000ULL,0xc1f8c3453b0555b1ULL,0x0000000000000000ULL};
static const uint64_t TARGET_W21 = 0x7ffacbaeea630f6dULL;

static void run_eval(const State64 &iv0, const char *tag, int nr, int N, uint64_t sb, bool ctrl) {
    int64_t cnt[64] = {0};
    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        uint64_t sd = sb + (uint64_t)tid * 1009ULL, r = sm(sd); r = sm(r);
        int64_t loc[64] = {0};
        int per = N / omp_get_num_threads();
        for (int it = 0; it < per; it++) {
            uint64_t m1[16], m2[16]; std::memcpy(m1, BM1, sizeof(m1)); std::memcpy(m2, BM2, sizeof(m2));
            for (int j : {10, 11, 12, 13, 15}) { uint64_t x = sm(r); m1[j] += x; m2[j] += x; }
            // Dynamically set W[14] so W[21] == TARGET_W21 -> EXACT dW[23] == 0!!
            uint64_t W16 = s1_64(m1[14]) + m1[9] + s0_64(m1[1]) + m1[0]; // wait: W16 uses W14!!
            // Compute W16..W19? Wait: W[19] = s1(W[17]) + W[12] + s0(W[4]) + W[3], DOES NOT USE W[14]!!
            (void)W16;
            uint64_t W17 = s1_64(m1[15]) + m1[10] + s0_64(m1[2]) + m1[1];
            uint64_t W19 = s1_64(W17) + m1[12] + s0_64(m1[4]) + m1[3];
            uint64_t w14 = TARGET_W21 - s1_64(W19) - s0_64(m1[6]) - m1[5];
            m1[14] = w14; m2[14] = w14;
            if (ctrl) m2[15] ^= 1ULL;
            State64 h1 = sha512_c(iv0, m1, nr), h2 = sha512_c(iv0, m2, nr);
            uint64_t d = peel_a_m7_64(h1, iv0) ^ peel_a_m7_64(h2, iv0);
            for (int b = 0; b < 64; b++) loc[b] += ((d >> b) & 1) ? -1 : 1;
        }
        #pragma omp critical
        for (int b = 0; b < 64; b++) cnt[b] += loc[b];
    }
    int totN = (N / omp_get_max_threads()) * omp_get_max_threads();
    double bz = 0, bc = 0; int bb = -1, nsig = 0;
    for (int b = 0; b < 64; b++) {
        double c = (double)cnt[b] / totN, z = std::fabs(c) * std::sqrt((double)totN);
        if (z >= 5.0) nsig++;
        if (z > bz) { bz = z; bc = c; bb = b; }
    }
    std::printf("  [%s r=%2d/80 %s N=%d] best a_%d.b%02d: corr=%+.6f (|Z|=%.2f sigma, ~%.0f pairs) | sig(>=5s)=%d/64\n",
                tag, nr, ctrl?"CTRL":"LIVE", totN, nr-7, bb, bc, bz, (bc!=0?1.0/(bc*bc):1e18), nsig);
    std::fflush(stdout);
}
int main() {
    std::vector<int> pr;
    for (int x=2;(int)pr.size()<80;x++) { bool ok=true; for(int p:pr){if(p*p>x)break;if(x%p==0){ok=false;break;}} if(ok) pr.push_back(x); }
    for (int i=0;i<8;i++) H0_512[i]=frac_root_64(pr[i],2);
    for (int i=0;i<80;i++) K512[i]=frac_root_64(pr[i],3);
    State64 iv0; std::memcpy(iv0.v, H0_512, sizeof(H0_512));
    run_eval(iv0, "dW23=0", 30, 1<<20, 0x953000ULL, false);
    run_eval(iv0, "dW23=0", 31, 1<<24, 0x953100ULL, false);
    run_eval(iv0, "dW23=0", 31, 1<<24, 0x953199ULL, true);
    run_eval(iv0, "FRESH ", 31, 1<<26, 0x9531ffULL, false);
    run_eval(iv0, "dW23=0", 32, 1<<25, 0x953200ULL, false);
    return 0;
}
