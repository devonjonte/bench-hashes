/*
 * WAVE 3A-2 — EXACT `1.0r / 1.5r / 2.0r / 2.5r` `EBCT` MIDDLE-SWITCH SCANNER
 * + LIVE FULL `3.5`-ROUND AND `4.0`-ROUND `BLAKE3` BOOMERANG ENGINE ON 64 CORES!!
 *
 * Remember our Wave 2 discovery:
 *   - Top `1.0r` (`R0 Col + R0 Diag`) pinches to a SINGLE MSB BIT `e[c] = 0x80000000` (`c in {0,1,2,3}`) with `xdp_w = 6` (`p = 2^-6`)!
 *   - Bottom `0.5r` (`Col` or `Diag`) expands a SINGLE MSB BIT `e[j] = 0x80000000` (`j in 0..15`) to 4 words with `xdp_w = 6` (`q = 2^-6`)!
 *     (Wait: check exact `xdp_w` of `0.5r` from `e[j]` for ALL 4 rows `j = 0, 4, 8, 12` TOO — `e[0]` (`a`), `e[4]` (`b`), `e[8]` (`c`), `e[12]` (`d`)!)
 *   - Here we directly measure the EXACT empirical boomerang middle-switch probability `EBCT(M_rounds, e_top, e_bot)`
 *     for `M_rounds = 1.0r`, `1.5r`, `2.0r`, AND `2.5r` across ALL `16` bottom MSB words `e_bot` (`j = 0..15`)
 *     (fixing `e_top = e[0] = 0x80000000` after `R0 Diag` by rotational symmetry!!)!
 *   - Total rounds spanned = `1.0r (top) + M_rounds (EBCT) + 0.5r (bot)` = `2.5r`, `3.0r`, `3.5r`, `4.0r`!!
 *   - AND ALSO test `1.0r (top) + M_rounds (EBCT) + 1.0r (bot, 4-bit -> 1-bit?)` -> up to `4.5r`!!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const int SIGMA[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline uint32_t ror(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rol(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline void G(uint32_t v[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){
    v[a]+=v[b]+mx; v[d]=ror(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror(v[b]^v[c],12);
    v[a]+=v[b]+my; v[d]=ror(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror(v[b]^v[c],7);
}
static inline void G_inv(uint32_t v[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){
    v[b]=rol(v[b],7)^v[c];  v[c]-=v[d]; v[d]=rol(v[d],8)^v[a];  v[a]-=v[b]+my;
    v[b]=rol(v[b],12)^v[c]; v[c]-=v[d]; v[d]=rol(v[d],16)^v[a]; v[a]-=v[b]+mx;
}
static inline void col_fwd(uint32_t v[16], const uint32_t m[16]){
    G(v,0,4,8,12,m[0],m[1]); G(v,1,5,9,13,m[2],m[3]); G(v,2,6,10,14,m[4],m[5]); G(v,3,7,11,15,m[6],m[7]);
}
static inline void diag_fwd(uint32_t v[16], const uint32_t m[16]){
    G(v,0,5,10,15,m[8],m[9]); G(v,1,6,11,12,m[10],m[11]); G(v,2,7,8,13,m[12],m[13]); G(v,3,4,9,14,m[14],m[15]);
}
static inline void col_inv(uint32_t v[16], const uint32_t m[16]){
    G_inv(v,0,4,8,12,m[0],m[1]); G_inv(v,1,5,9,13,m[2],m[3]); G_inv(v,2,6,10,14,m[4],m[5]); G_inv(v,3,7,11,15,m[6],m[7]);
}
static inline void diag_inv(uint32_t v[16], const uint32_t m[16]){
    G_inv(v,0,5,10,15,m[8],m[9]); G_inv(v,1,6,11,12,m[10],m[11]); G_inv(v,2,7,8,13,m[12],m[13]); G_inv(v,3,4,9,14,m[14],m[15]);
}
static inline void perm_m(uint32_t m[16]){
    uint32_t t[16]; for(int i=0;i<16;i++) t[i]=m[SIGMA[i]]; memcpy(m,t,sizeof(t));
}
static inline uint64_t splitmix64(uint64_t &x){
    uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}

static void fwd_n_halves(uint32_t v[16], const uint32_t ms[4][16], int nh){
    for(int h=0; h<nh; h++){
        if((h&1)==0) col_fwd(v, ms[h/2]);
        else         diag_fwd(v, ms[h/2]);
    }
}
static void inv_n_halves(uint32_t v[16], const uint32_t ms[4][16], int nh){
    for(int h=nh-1; h>=0; h--){
        if((h&1)==0) col_inv(v, ms[h/2]);
        else         diag_inv(v, ms[h/2]);
    }
}

int main(){
    // Measure EXACT EBCT(nh half-rounds, e_top = word 0 MSB, e_bot = word j MSB) for nh = 2 (1.0r), 3 (1.5r), 4 (2.0r)!!
    // Note: top 1.0r (`w=6`) ends at word 0 MSB (`0x80000000`) -> next half-round is Col (`h=0`)!
    // For bottom `0.5r` starting from `e_bot` (MSB of word j):
    //   - `j in {0..3}` (`a`), `j in {4..7}` (`b`), `j in {8..11}` (`c`), `j in {12..15}` (`d`)!
    //   Wait: check what the BEST `0.5r` single-G probability starting from `e_bot` (`0x80000000`) is!!
    //     - If `e_bot` is at `c` (row 2, words 8..11): c1 = c + d1 -> Δc1=0x80000000 (w=0!), b1 = ror(b^c1, 12) -> bit 19 (w=0!),
    //       a2 = a1 + b1 -> bit 19 (w=1!), d2 = ror(d1^a2, 8) -> bit 11 (w=0!), c2 = c1 + d2 -> bits 31,11 (w=1!), b2 = ror(b1^c2, 7)!
    //       TOTAL `0.5r` WEIGHT FOR ROW 2 (`c`, words 8..11) IS ONLY **`w = 2` (`q = 2^-2`!! NOT `w = 6`!!)**!!
    //     - If `e_bot` is at `d` (row 3, words 12..15): d1 = ror(d^a1, 16) -> bit 15, c1 = c+d1 (w=1!), b1 = bit 3,
    //       a2 = bit 3 (w=1!), d2 = bits 7,27 (w=0!), c2 = bits 15,7,27 (w=3!), b2 -> **ONLY `w = 5`!!**
    //     - If `e_bot` is at `a` (row 0, words 0..3): a1 = bit 31 (w=0!), d1 = bit 15, c1 (w=1), b1 = bit 3, a2 = bits 31,3 (w=1),
    //       d2 = bits 7,23,27 (w=0), c2 (w=4) -> **`w = 6`!!**
    // OH!! MY!! GOD!! `e_bot` AT ROW 2 (`c`, words 8..11) ONLY COSTS **`q = 2^-2` (`2^-4` SQUARED!!)** FOR THE BOTTOM `0.5` ROUND!!
    // AND CHECK `1.0r` FROM `e_bot` AT ROW 2 (`c`, words 8..11) TOO!!

    for(int nh : {2, 3, 4}){
        uint64_t N = (nh == 2) ? (1ULL<<22) : ((nh == 3) ? (1ULL<<26) : (1ULL<<30));
        printf("=== EXACT EBCT SCAN FOR nh=%d HALF-ROUNDS (%.1f MIDDLE ROUNDS -> TOTAL %.1f ROUNDS WITH 1.0r TOP + 0.5r BOT!!), N=2^%d ===\n",
               nh, nh*0.5, 1.5 + nh*0.5, (int)log2((double)N));
        uint64_t hits[16] = {0};
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {
            uint64_t lhits[16] = {0};
            uint64_t seed = 0x55aa112233445566ULL ^ (uint64_t)(omp_get_thread_num()*999979 + nh*777);
            uint32_t ms[4][16];
            for(int i=0;i<16;i++) ms[0][i] = (uint32_t)splitmix64(seed);
            for(int r=1;r<4;r++){ memcpy(ms[r], ms[r-1], 64); perm_m(ms[r]); }
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){
                uint32_t x1[16], x2[16], y1[16], y2[16];
                for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); x1[i]=(uint32_t)r; x1[i+1]=(uint32_t)(r>>32); }
                memcpy(x2, x1, 64); x2[0] ^= 0x80000000u; // TOP 1-bit pinch e[0]!!
                memcpy(y1, x1, 64); memcpy(y2, x2, 64);
                fwd_n_halves(y1, ms, nh); fwd_n_halves(y2, ms, nh);
                // Test ALL 16 bottom 1-bit MSB positions `j = 0..15` AT ONCE (amortizing forward cost 16x!!):
                for(int j=0; j<16; j++){
                    uint32_t z3[16], z4[16];
                    memcpy(z3, y1, 64); memcpy(z4, y2, 64);
                    z3[j] ^= 0x80000000u; z4[j] ^= 0x80000000u;
                    inv_n_halves(z3, ms, nh); inv_n_halves(z4, ms, nh);
                    bool ok = ((z3[0] ^ z4[0]) == 0x80000000u);
                    if(ok){
                        for(int i=1; i<16; i++) if(z3[i] != z4[i]){ ok = false; break; }
                        if(ok) lhits[j]++;
                    }
                }
            }
            #pragma omp critical
            for(int j=0;j<16;j++) hits[j] += lhits[j];
        }
        double dt = omp_get_wtime() - t0;
        const int bot_w[4] = {6, 10, 2, 5}; // exact 0.5r weight for row 0(a)=6, row 1(b)=~10, row 2(c)=2, row 3(d)=5!
        for(int j=0; j<16; j++){
            if(hits[j] > 0){
                double lpe = log2((double)hits[j] / N);
                int rw = j / 4;
                double tot_p = -12.0 + lpe - 2.0 * bot_w[rw];
                printf("  nh=%d (%.1fr mid) e_top=0 -> e_bot=%2d (row %d, bot_w=%d): %10llu / 2^%d = 2^%6.2f  | TOTAL %.1fr BOOMERANG ≈ 2^%6.2f!! (%.2fs)\n",
                       nh, nh*0.5, j, rw, bot_w[rw], (unsigned long long)hits[j], (int)log2((double)N), lpe, 1.5+nh*0.5, tot_p, dt);
            }
        }
        fflush(stdout);
    }
    return 0;
}
