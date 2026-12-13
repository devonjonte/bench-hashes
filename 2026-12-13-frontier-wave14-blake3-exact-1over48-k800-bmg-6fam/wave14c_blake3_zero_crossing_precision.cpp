/*
 * WAVE 14C — `H1` (`BLAKE3`): ULTRA-HIGH-PRECISION (`N = 2^25`/pt on 17-pt grid + `N = 2^29` at `0x08000000`!!)
 * Testing EXACT analytic formula `corr(m[0]) / corr(0)` vs `1 - 4α^2` vs `1 - 2α` vs `cos(πα)`
 * AND testing whether `corr(0x08000000)` is STRICT MATHEMATICAL ZERO (`< 3σ` at `536M` samples, `1σ = 0.0028x`!)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline void G(uint32_t s[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){
    s[a] = s[a] + s[b] + mx; s[d] = ror32(s[d] ^ s[a], 16);
    s[c] = s[c] + s[d];      s[b] = ror32(s[b] ^ s[c], 12);
    s[a] = s[a] + s[b] + my; s[d] = ror32(s[d] ^ s[a], 8);
    s[c] = s[c] + s[d];      s[b] = ror32(s[b] ^ s[c], 7);
}
static inline void blake3_1p5r(uint32_t s[16], uint32_t m0){
    G(s,0,4,8,12,m0,0); G(s,1,5,9,13,0,0); G(s,2,6,10,14,0,0); G(s,3,7,11,15,0,0);
    G(s,0,5,10,15,0,0); G(s,1,6,11,12,0,0); G(s,2,7,8,13,0,0); G(s,3,4,9,14,0,0);
    G(s,0,4,8,12,0,0);  G(s,1,5,9,13,0,0); G(s,2,6,10,14,0,m0); G(s,3,7,11,15,0,0);
}
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(int argc, char **argv){
    uint32_t min_m[16]={0}, mout_m[16]={0};
    for(int i=0;i<16;i++) min_m[i] = strtoul(argv[1+i], nullptr, 16);
    for(int i=0;i<16;i++) mout_m[i] = strtoul(argv[17+i], nullptr, 16);
    auto eval_m0 = [&](uint32_t m0, uint64_t N){
        int64_t bias = 0;
        #pragma omp parallel reduction(+:bias)
        {
            uint64_t seed = 0x14c02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + m0);
            uint64_t per_t = N / omp_get_num_threads();
            int64_t lb = 0;
            for(uint64_t k=0; k<per_t; k++){
                uint32_t s[16];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); s[i]=(uint32_t)r; s[i+1]=(uint32_t)(r>>32); }
                int p = 0;
                for(int i=0;i<16;i++) if(min_m[i]) p ^= __builtin_popcount(s[i] & min_m[i]);
                blake3_1p5r(s, m0);
                for(int i=0;i<16;i++) if(mout_m[i]) p ^= __builtin_popcount(s[i] & mout_m[i]);
                lb += (p & 1) ? -1 : 1;
            }
            bias += lb;
        }
        return (double)bias / (double)N;
    };
    uint64_t N = 1ULL << 25;
    double c0 = eval_m0(0, 1ULL << 27); // ultra-precise anchor at m[0] = 0!
    printf("=== WAVE 14C-1: 17-POINT PRECISION CURVE `corr(m[0]) / corr(0)` (anchor corr(0)=%+.6f = %.4fx, N=2^25/pt) ===\n", c0, fabs(c0)*64.0);
    printf("  k/16 |    m[0]    |   emp_ratio |  1-4a^2(sym)| err(quad) |  cos(pi*a) | err(cos)\n");
    double sq_quad=0, sq_cos=0;
    for(int k=0; k<=15; k++){
        uint32_t m0 = (uint32_t)(k << 24);
        double a = k / 16.0;
        double emp = eval_m0(m0, N) / c0;
        double f_quad = (a <= 0.5) ? (1.0 - 4.0*a*a) : -(1.0 - 4.0*(1.0-a)*(1.0-a));
        double f_cos = cos(M_PI * a);
        sq_quad += (emp - f_quad)*(emp - f_quad);
        sq_cos  += (emp - f_cos)*(emp - f_cos);
        printf("  %2d/16| 0x%08x | %+11.5f | %+11.5f | %+9.5f | %+10.5f | %+8.5f\n",
               k, m0, emp, f_quad, emp - f_quad, f_cos, emp - f_cos);
    }
    printf("  RMSE vs EXACT piecewise-parabolic `(1-4a^2)` = %.5f | RMSE vs `cos(pi*a)` = %.5f\n",
           sqrt(sq_quad/16.0), sqrt(sq_cos/16.0));

    // Ultra-high-precision N = 2^29 (536M states!) RIGHT AT `m[0] = 0x08000000`!
    uint64_t N_BIG = 1ULL << 29; double t0 = omp_get_wtime();
    double cz = eval_m0(0x08000000u, N_BIG);
    printf("\n=== WAVE 14C-2: ULTRA-HIGH-PRECISION `m[0] = 0x08000000` (N=2^29 = 536M states, %.2fs) ===\n", omp_get_wtime()-t0);
    printf("  corr(0x08000000) = %+.7f (|corr|/2^-6 = %.5fx, z = %.2fσ, 1σ = %.5fx)\n",
           cz, fabs(cz)*64.0, fabs(cz)*sqrt((double)N_BIG), 64.0/sqrt((double)N_BIG));
    return 0;
}
