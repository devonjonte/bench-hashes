/*
 * WAVE 13C — `H1` (`BLAKE3`): CAUSAL ISOLATION OF `m[0]` COUPLED-CARRY INTERFERENCE ON REAL `BLAKE3-r1.5`!!
 * Wave 12B predicted:
 *   - On our exact `1.5r` `lat_w = 6` linear trail, ONLY `m[0]` has a non-LSB mask (`0x10000001`, bit 28 + bit 0 in `HR0 G0`),
 *     while ALL other message words `m[1..15]` enter ONLY at carry-free LSB (`0x00000001`)!
 *   - CAUSAL TEST ON REAL `BLAKE3` (`N = 2^23` states per key):
 *     * Control A (`m[0] = 0`, 10 random `m[1..15]`): `|corr|` MUST BE **100% CONSTANT** (std ~ 0, purely sampling noise)!
 *     * Treatment B (`m[1..15] = 0`, sweep `m[0]` across `0x00000000 .. 0x0fffffff` + 10 random `m[0]`):
 *       `|corr|` MUST SWING ACROSS THE ENTIRE `0.75× .. 1.45×` RANGE, EXPLAINING 100% OF THE KEY-DEPENDENT VARIANCE!!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const int SIGMA[2][16] = {
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},
    {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8}
};
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline void G(uint32_t s[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){
    s[a] = s[a] + s[b] + mx; s[d] = ror32(s[d] ^ s[a], 16);
    s[c] = s[c] + s[d];      s[b] = ror32(s[b] ^ s[c], 12);
    s[a] = s[a] + s[b] + my; s[d] = ror32(s[d] ^ s[a], 8);
    s[c] = s[c] + s[d];      s[b] = ror32(s[b] ^ s[c], 7);
}
static inline void blake3_1p5r(uint32_t s[16], const uint32_t m[16]){
    G(s,0,4,8,12,m[0],m[1]);   G(s,1,5,9,13,m[2],m[3]);   G(s,2,6,10,14,m[4],m[5]);   G(s,3,7,11,15,m[6],m[7]);
    G(s,0,5,10,15,m[8],m[9]);  G(s,1,6,11,12,m[10],m[11]); G(s,2,7,8,13,m[12],m[13]);  G(s,3,4,9,14,m[14],m[15]);
    G(s,0,4,8,12,m[2],m[6]);   G(s,1,5,9,13,m[3],m[10]);  G(s,2,6,10,14,m[7],m[0]);   G(s,3,7,11,15,m[4],m[13]);
}
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

// Exact `1.5r` `lat_w = 6` input/output masks extracted from Wave 8A/12B (passed via CLI or embedded dynamically)!
// We run Python wrapper to grab exact `(min_m, mout_m)` from `wave8a` and pass on argv!
int main(int argc, char **argv){
    uint32_t min_m[16]={0}, mout_m[16]={0};
    for(int i=0;i<16;i++) min_m[i] = strtoul(argv[1+i], nullptr, 16);
    for(int i=0;i<16;i++) mout_m[i] = strtoul(argv[17+i], nullptr, 16);
    auto eval_key = [&](const uint32_t m[16], uint64_t N){
        int64_t bias = 0;
        #pragma omp parallel reduction(+:bias)
        {
            uint64_t seed = 0x13c02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
            uint64_t per_t = N / omp_get_num_threads();
            int64_t lb = 0;
            for(uint64_t k=0; k<per_t; k++){
                uint32_t s[16];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); s[i]=(uint32_t)r; s[i+1]=(uint32_t)(r>>32); }
                int p = 0;
                for(int i=0;i<16;i++) if(min_m[i]) p ^= __builtin_popcount(s[i] & min_m[i]);
                blake3_1p5r(s, m);
                for(int i=0;i<16;i++) if(mout_m[i]) p ^= __builtin_popcount(s[i] & mout_m[i]);
                lb += (p & 1) ? -1 : 1;
            }
            bias += lb;
        }
        return (double)bias / (double)N;
    };
    uint64_t N = 1ULL << 23;
    uint64_t seed = 99991;
    printf("=== WAVE 13C-1 [CONTROL A]: `m[0] = 0`, 8 RANDOM `m[1..15]` (N=2^23/key) ===\n");
    double c_min=1e9, c_max=-1e9;
    for(int t=0; t<8; t++){
        uint32_t m[16]={0};
        for(int i=1;i<16;i++) m[i]=(uint32_t)splitmix64(seed);
        double c = eval_key(m, N), r = fabs(c) * 64.0;
        c_min = min(c_min, r); c_max = max(c_max, r);
        printf("  ctrl %d (m[0]=0, rand m[1..15]): corr=%+.6f (|corr|/2^-6 = %.3fx)\n", t, c, r);
    }
    printf("  CONTROL A RANGE: [%.3fx, %.3fx] (spread = %.3fx)\n\n", c_min, c_max, c_max - c_min);

    printf("=== WAVE 13C-2 [TREATMENT B]: `m[1..15] = 0`, VARY ONLY `m[0]` (BIT 0..27 CARRY INTO BIT 28!) ===\n");
    uint32_t m0_vals[] = {0x00000000u, 0x02000000u, 0x04000000u, 0x06000000u, 0x08000000u, 0x0a000000u, 0x0c000000u, 0x0e000000u, 0x0fffffffu, 0x10000000u, 0x80000000u};
    double t_min=1e9, t_max=-1e9;
    for(uint32_t v : m0_vals){
        uint32_t m[16]={0}; m[0]=v;
        double c = eval_key(m, N), r = fabs(c) * 64.0;
        t_min = min(t_min, r); t_max = max(t_max, r);
        // Fractional part `alpha = (v & 0x0fffffff) / 2^28`!
        double alpha = (double)(v & 0x0fffffffu) / (double)(1u << 28);
        printf("  m[0]=0x%08x (frac=%.4f): corr=%+.6f (|corr|/2^-6 = %.3fx)\n", v, alpha, c, r);
    }
    printf("  TREATMENT B RANGE: [%.3fx, %.3fx] (spread = %.3fx)\n", t_min, t_max, t_max - t_min);
    return 0;
}
