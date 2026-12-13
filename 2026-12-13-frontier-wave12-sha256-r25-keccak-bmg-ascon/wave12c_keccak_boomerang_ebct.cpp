/*
 * WAVE 12C — `H2`/`H4` (`Keccak-f[1600]` & `Keccak-f[800]`):
 * FIRST LIVE `Keccak` BOOMERANG (`EBCT`) FRONTIER (`r = 2, 3, 4`)!!
 *
 * Construction:
 *   - Forward `R` rounds of `Keccak-f[b]` (`b = 1600` and `b = 800`), plus EXACT inverse `Keccak-f^{-1}`!
 *   - Top difference `Δ`: 2-bit CP-kernel `A_0[0,0][0] ^ A_0[0,1][0]` (weight 0 in θ_0, weight 4 in χ_0!).
 *   - Bottom difference `∇`: placed at OUTPUT of `r` rounds (`Y' = Y ^ ∇`) — test BOTH:
 *       (a) `∇` = single-bit `A_r[0,0][0]` (`χ^{-1}` minimal = 1..3 bits -> `θ^{-1}` dense!)
 *       (b) `∇` = `χ(π(ρ(Δ_col)))` — **2-bit CP-kernel BEFORE final `θ`? NO: `χ` is at the END of the round!**
 *           If we peel the final linear/nonlinear? No, use a **true full-round Boomerang** (`∇` = `χ(B)` where `B` has
 *           `2` active bits in ONE column of `A_{r-1}` -> Wait: `B = π(ρ(A))`, so `χ(B)` on a `1`-bit `B` has weight 1..3;
 *           we test `∇ = 1`-bit output diff `A_r[0,0][0]` AND `∇` = exact `2`-bit CP-kernel `A_r[0,0][0]^A_r[0,1][0]`
 *           AND `∇ = π(ρ(2-bit CP-kernel))` so `χ^{-1}(∇)` is in `ker(θ^{-1})` -> ZERO backward `θ^{-1}` diffusion!!)!
 *   - Measure exact live Boomerang quartet return probability `P[P3 ^ P4 == Δ]` at `r = 2, 3, 4` (`N = 2^23` quartets)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint64_t RC[6] = {0x1ULL,0x8082ULL,0x800000000000808aULL,0x8000000080008000ULL,0x808bULL,0x80000001ULL};
static const int RHO[25] = {0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14};
static inline uint64_t rol64(uint64_t x, int n){ n&=63; return n ? ((x<<n)|(x>>(64-n))) : x; }
static inline uint64_t ror64(uint64_t x, int n){ n&=63; return n ? ((x>>n)|(x<<(64-n))) : x; }

// Exact `theta^{-1}` on 5x64 column parity `C` via precomputed `5*64 = 320`-bit linear inverse matrix!
// Since `theta` is cyclic in `z`, `theta^{-1}` is completely defined by 5 constants `TINV[dx]` (each 64-bit)!
static uint64_t TINV[5];
static void init_theta_inv(){
    // Solve `M * x = e_0` where `(M x)[i] = x[i] ^ x[(i+4)%5] ^ rol(x[(i+1)%5], 1)` on 5x64 bits!
    // Wait: `C[x]` is column parity; `theta` maps `C[x] -> C'[x] = C[x] ^ D[x]` = `C[x] ^ C[x-1] ^ rol(C[x+1],1)`
    // because each column has ODD height 5 (`5 * D[x] = D[x]` mod 2)!!
    // So `D[x] = (theta^{-1} - I)` applied to `C'` gives the exact `D` to XOR back into every lane of column `x`!
    // Solve `(I + L) * C = e_{(0,0)}` over GF(2)^320 by Gaussian elimination!
    array<bitset<321>, 320> mat;
    for(int x=0;x<5;x++) for(int z=0;z<64;z++){
        int r = x*64 + z;
        mat[r].reset();
        mat[r][r] = 1;
        mat[r][((x+4)%5)*64 + z] = 1;
        mat[r][((x+1)%5)*64 + ((z+63)&63)] = 1; // rol(C[x+1], 1) bit z = C[x+1][z-1]
        if(r == 0) mat[r][320] = 1;
    }
    for(int c=0;c<320;c++){
        int p=c; while(p<320 && !mat[p][c]) p++;
        assert(p<320); swap(mat[c], mat[p]);
        for(int r=0;r<320;r++) if(r!=c && mat[r][c]) mat[r]^=mat[c];
    }
    for(int x=0;x<5;x++){ TINV[x]=0; for(int z=0;z<64;z++) if(mat[x*64+z][320]) TINV[x] |= (1ULL<<z); }
}

static inline void k1600_fwd_1r(uint64_t A[25], int r){
    uint64_t C[5], D[5], B[25];
    for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    for(int x=0;x<5;x++) for(int y=0;y<5;y++) B[y + 5*((2*x+3*y)%5)] = rol64(A[x+5*y]^D[x], RHO[x+5*y]);
    for(int y=0;y<5;y++) for(int x=0;x<5;x++) A[x+5*y] = B[x+5*y] ^ ((~B[(x+1)%5+5*y]) & B[(x+2)%5+5*y]);
    A[0] ^= RC[r];
}

static inline void k1600_inv_1r(uint64_t A[25], int r){
    A[0] ^= RC[r];
    // chi^{-1} row-wise (5-bit S-box inverse: exact algebraic formula on 64 bits in parallel!):
    uint64_t B[25];
    for(int y=0;y<5;y++){
        uint64_t a0=A[0+5*y], a1=A[1+5*y], a2=A[2+5*y], a3=A[3+5*y], a4=A[4+5*y];
        uint64_t b[5] = {a0,a1,a2,a3,a4};
        // Iterate twice: exact `chi^{-1}` on 5-bit lane rows!
        uint64_t c0=a0^((~a1)&(a2^((~a3)&a4))), c1=a1^((~a2)&(a3^((~a4)&a0))), c2=a2^((~a3)&(a4^((~a0)&a1))), c3=a3^((~a4)&(a0^((~a1)&a2))), c4=a4^((~a0)&(a1^((~a2)&a3)));
        B[0+5*y]=a0^((~c1)&c2); B[1+5*y]=a1^((~c2)&c3); B[2+5*y]=a2^((~c3)&c4); B[3+5*y]=a3^((~c4)&c0); B[4+5*y]=a4^((~c0)&c1);
    }
    // pi^{-1} + rho^{-1}:
    uint64_t T[25];
    for(int x=0;x<5;x++) for(int y=0;y<5;y++) T[x+5*y] = ror64(B[y + 5*((2*x+3*y)%5)], RHO[x+5*y]);
    // theta^{-1}: compute column parities Cp[x], recover C[x] via circular convolution with TINV, then D[x] = C[x]^Cp[x]!
    uint64_t Cp[5], C[5]={0};
    for(int x=0;x<5;x++) Cp[x]=T[x]^T[x+5]^T[x+10]^T[x+15]^T[x+20];
    for(int x=0;x<5;x++){
        uint64_t s = 0;
        for(int dx=0;dx<5;dx++){
            uint64_t m = TINV[dx], src = Cp[(x + 5 - dx) % 5];
            // circular bit convolution: if bit k of m is 1, XOR rol(src, k)!
            while(m){ int k=__builtin_ctzll(m); s ^= rol64(src, k); m &= m-1; }
        }
        C[x] = s;
    }
    for(int x=0;x<5;x++){
        uint64_t D = C[x] ^ Cp[x];
        for(int y=0;y<5;y++) A[x+5*y] = T[x+5*y] ^ D;
    }
}

static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    init_theta_inv();
    // 1. CAUSAL VERIFICATION: `inv(fwd(A)) == A` on 1000/1000 random 4-round Keccak-f[1600] states!
    {
        uint64_t seed=7; int ok=0;
        for(int t=0;t<1000;t++){
            uint64_t A[25], orig[25];
            for(int i=0;i<25;i++) A[i]=orig[i]=splitmix64(seed);
            for(int r=0;r<4;r++) k1600_fwd_1r(A, r);
            for(int r=3;r>=0;r--) k1600_inv_1r(A, r);
            if(memcmp(A, orig, sizeof(A))==0) ok++;
        }
        printf("=== CAUSAL CHECK: exact Keccak-f[1600]^{-1} roundtrip %d/1000!! ===\n", ok);
        assert(ok == 1000);
    }

    // 2. LIVE KECCAK-f[1600] BOOMERANG (`EBCT`) AT r = 2, 3, 4!!
    //    Top Δ: 2-bit CP-kernel `A[0]^=1, A[5]^=1` (weight 0 in θ_0, weight 4 in χ_0!).
    //    Bottom ∇_opt: `π(ρ(2-bit CP-kernel))` = `B[0]^=1 (from (0,0)[0]), B[16]^=(1ULL<<36) (from (0,1)[0])`!
    //      Wait: going backward from `∇_opt`, `χ^{-1}(∇_opt)` has probability `2^-4` of staying `∇_opt` (ONLY 2 bits!),
    //      then `ρ^{-1}` + `π^{-1}` maps it to `(0,0)[0] ^ (0,1)[0]` -> `θ^{-1}` has **WEIGHT `0` (ONLY 2 BITS!!)**!!
    //      Wait: compare BOTH `∇_1bit` (`A[0]^=1`) AND `∇_opt` (`A[0]^=1, A[16]^=(1ULL<<36)`, backward CP-kernel!!)!
    uint64_t nabla_cases[3][25]; memset(nabla_cases, 0, sizeof(nabla_cases));
    // Case 0: backward CP-kernel in SAME column 0: `B[0][0]` & `B[16][36]` (maps via pi^-1 o rho^-1 to (0,0)[0] & (0,1)[0]!)
    nabla_cases[0][0] = 1ULL; nabla_cases[0][16] = (1ULL << 36);
    // Case 1: backward CP-kernel in DISJOINT column 2 (`(2,0)[0] ^ (2,1)[0]` -> `B[0+5*4][62]=B[20][62]` & `B[1+5*2][6]=B[11][6]`)!
    nabla_cases[1][20] = (1ULL << 62); nabla_cases[1][11] = (1ULL << 6);
    // Case 2: single-bit `A[0][0]` (control — blows up in θ^{-1}!)
    nabla_cases[2][0] = 1ULL;
    const char *names[3] = {"∇_col0 (same-col back-CP)", "∇_col2 (disjoint-col back-CP)", "∇_1bit (control: blows up θ^-1)"};

    printf("=== WAVE 12C: LIVE `Keccak-f[1600]` FULL-STATE BOOMERANG QUARTET PROBABILITIES (`r = 2, 3, 4`) ===\n");
    for(int nr = 2; nr <= 4; nr++){
        uint64_t N = (nr == 2) ? (1ULL << 18) : (nr == 3) ? (1ULL << 22) : (1ULL << 23);
        for(int ci = 0; ci < 3; ci++){
            uint64_t hits = 0, part_hits = 0; // part_hits: P3^P4 in ker(θ_0) with hw<=6!
            double t0 = omp_get_wtime();
            #pragma omp parallel reduction(+:hits,part_hits)
            {
                uint64_t seed = 0x12c02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nr*97 + ci*13);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0; k<per_t; k++){
                    uint64_t P1[25], P2[25], C1[25], C2[25], P3[25], P4[25];
                    for(int i=0;i<25;i++) P1[i]=P2[i]=splitmix64(seed);
                    P2[0]^=1ULL; P2[5]^=1ULL; // Δ = 2-bit CP-kernel
                    memcpy(C1, P1, sizeof(P1)); memcpy(C2, P2, sizeof(P2));
                    for(int r=0;r<nr;r++){ k1600_fwd_1r(C1, r); k1600_fwd_1r(C2, r); }
                    for(int i=0;i<25;i++){ P3[i]=C1[i]^nabla_cases[ci][i]; P4[i]=C2[i]^nabla_cases[ci][i]; }
                    for(int r=nr-1;r>=0;r--){ k1600_inv_1r(P3, r); k1600_inv_1r(P4, r); }
                    uint64_t d0 = (P3[0]^P4[0]) ^ 1ULL, d5 = (P3[5]^P4[5]) ^ 1ULL;
                    uint64_t acc = d0 | d5;
                    for(int i=1;i<25;i++) if(i!=5) acc |= (P3[i]^P4[i]);
                    if(acc == 0) hits++;
                    else {
                        // Also check if P3^P4 == Δ on column parity (`P_0 == 0` -> relaxed boomerang!)
                        uint64_t p0=0;
                        for(int x=0;x<5;x++) p0 |= (P3[x]^P4[x]^P3[x+5]^P4[x+5]^P3[x+10]^P4[x+10]^P3[x+15]^P4[x+15]^P3[x+20]^P4[x+20]);
                        if(p0 == 0) part_hits++;
                    }
                }
            }
            printf("  r=%d | %-32s | N=2^%2d (%4.2fs) | exact_hits=%7llu (2^%6.2f) | ker(θ0)_only=%7llu\n",
                   nr, names[ci], (int)round(log2((double)N)), omp_get_wtime()-t0,
                   (unsigned long long)hits, hits ? log2((double)hits/N) : -99.9,
                   (unsigned long long)part_hits);
        }
    }
    return 0;
}
