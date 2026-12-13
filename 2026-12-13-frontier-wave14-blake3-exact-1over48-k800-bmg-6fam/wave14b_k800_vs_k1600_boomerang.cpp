/*
 * WAVE 14B — `H2`/`H4`:
 *   1) Exact `Keccak-f[800]` (`w = 32`) Boomerang (`r = 2, 3, 4`) — testing whether Wave 11D's counterintuitive
 *      `w = 32` vs `w = 64` density separation ALSO holds for Boomerangs!
 *   2) Exact `3.5`-round (`χ_3`-free: `θ_3, ρ_3, π_3` only in last round) `Keccak-f[1600]` Boomerang across all 5 columns!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

// --- Keccak-f[800] (w = 32) ---
static const uint32_t RC32[6] = {0x1u,0x8082u,0x808au,0x80008000u,0x808bu,0x80000001u};
static const int RHO32[25] = {0,1,30,28,27, 4,12,6,23,20, 3,10,11,25,7, 9,13,15,21,8, 18,2,29,24,14};
static inline uint32_t rol32(uint32_t x, int n){ n&=31; return n ? ((x<<n)|(x>>(32-n))) : x; }
static inline uint32_t ror32(uint32_t x, int n){ n&=31; return n ? ((x>>n)|(x<<(32-n))) : x; }
static uint32_t TINV32[5];
static void init_tinv32(){
    array<bitset<161>, 160> mat;
    for(int x=0;x<5;x++) for(int z=0;z<32;z++){
        int r = x*32 + z; mat[r].reset();
        mat[r][r] = 1; mat[r][((x+4)%5)*32 + z] = 1; mat[r][((x+1)%5)*32 + ((z+31)&31)] = 1;
        if(r==0) mat[r][160]=1;
    }
    for(int c=0;c<160;c++){
        int p=c; while(p<160 && !mat[p][c]) p++;
        assert(p<160); swap(mat[c], mat[p]);
        for(int r=0;r<160;r++) if(r!=c && mat[r][c]) mat[r]^=mat[c];
    }
    for(int x=0;x<5;x++){ TINV32[x]=0; for(int z=0;z<32;z++) if(mat[x*32+z][160]) TINV32[x]|=(1u<<z); }
}
static inline void k800_fwd_1r(uint32_t A[25], int r){
    uint32_t C[5], D[5], B[25];
    for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rol32(C[(x+1)%5],1);
    for(int x=0;x<5;x++) for(int y=0;y<5;y++) B[y+5*((2*x+3*y)%5)] = rol32(A[x+5*y]^D[x], RHO32[x+5*y]);
    for(int y=0;y<5;y++) for(int x=0;x<5;x++) A[x+5*y] = B[x+5*y] ^ ((~B[(x+1)%5+5*y]) & B[(x+2)%5+5*y]);
    A[0]^=RC32[r];
}
static inline void k800_inv_1r(uint32_t A[25], int r){
    A[0]^=RC32[r];
    uint32_t B[25];
    for(int y=0;y<5;y++){
        uint32_t a0=A[0+5*y],a1=A[1+5*y],a2=A[2+5*y],a3=A[3+5*y],a4=A[4+5*y];
        uint32_t c0=a0^((~a1)&(a2^((~a3)&a4))), c1=a1^((~a2)&(a3^((~a4)&a0))), c2=a2^((~a3)&(a4^((~a0)&a1))), c3=a3^((~a4)&(a0^((~a1)&a2))), c4=a4^((~a0)&(a1^((~a2)&a3)));
        B[0+5*y]=a0^((~c1)&c2); B[1+5*y]=a1^((~c2)&c3); B[2+5*y]=a2^((~c3)&c4); B[3+5*y]=a3^((~c4)&c0); B[4+5*y]=a4^((~c0)&c1);
    }
    uint32_t T[25];
    for(int x=0;x<5;x++) for(int y=0;y<5;y++) T[x+5*y] = ror32(B[y+5*((2*x+3*y)%5)], RHO32[x+5*y]);
    uint32_t Cp[5], C[5]={0};
    for(int x=0;x<5;x++) Cp[x]=T[x]^T[x+5]^T[x+10]^T[x+15]^T[x+20];
    for(int x=0;x<5;x++){
        uint32_t s=0;
        for(int dx=0;dx<5;dx++){ uint32_t m=TINV32[dx], src=Cp[(x+5-dx)%5]; while(m){ int k=__builtin_ctz(m); s^=rol32(src,k); m&=m-1; } }
        C[x]=s;
    }
    for(int x=0;x<5;x++){ uint32_t D=C[x]^Cp[x]; for(int y=0;y<5;y++) A[x+5*y]=T[x+5*y]^D; }
}

// --- Keccak-f[1600] (w = 64) for 3.5r Boomerang ---
static const uint64_t RC64[6] = {0x1ULL,0x8082ULL,0x800000000000808aULL,0x8000000080008000ULL,0x808bULL,0x80000001ULL};
static const int RHO64[25] = {0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14};
static inline uint64_t rol64(uint64_t x, int n){ n&=63; return n ? ((x<<n)|(x>>(64-n))) : x; }
static inline uint64_t ror64(uint64_t x, int n){ n&=63; return n ? ((x>>n)|(x<<(64-n))) : x; }
static uint64_t TINV64[5];
static void init_tinv64(){
    array<bitset<321>, 320> mat;
    for(int x=0;x<5;x++) for(int z=0;z<64;z++){
        int r=x*64+z; mat[r].reset();
        mat[r][r]=1; mat[r][((x+4)%5)*64+z]=1; mat[r][((x+1)%5)*64+((z+63)&63)]=1;
        if(r==0) mat[r][320]=1;
    }
    for(int c=0;c<320;c++){
        int p=c; while(p<320 && !mat[p][c]) p++;
        swap(mat[c], mat[p]);
        for(int r=0;r<320;r++) if(r!=c && mat[r][c]) mat[r]^=mat[c];
    }
    for(int x=0;x<5;x++){ TINV64[x]=0; for(int z=0;z<64;z++) if(mat[x*64+z][320]) TINV64[x]|=(1ULL<<z); }
}
static inline void k1600_lin(uint64_t A[25]){
    uint64_t C[5], D[5], B[25];
    for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    for(int x=0;x<5;x++) for(int y=0;y<5;y++) B[y+5*((2*x+3*y)%5)] = rol64(A[x+5*y]^D[x], RHO64[x+5*y]);
    memcpy(A, B, 200);
}
static inline void k1600_lin_inv(uint64_t B[25]){
    uint64_t T[25];
    for(int x=0;x<5;x++) for(int y=0;y<5;y++) T[x+5*y] = ror64(B[y+5*((2*x+3*y)%5)], RHO64[x+5*y]);
    uint64_t Cp[5], C[5]={0};
    for(int x=0;x<5;x++) Cp[x]=T[x]^T[x+5]^T[x+10]^T[x+15]^T[x+20];
    for(int x=0;x<5;x++){
        uint64_t s=0;
        for(int dx=0;dx<5;dx++){ uint64_t m=TINV64[dx], src=Cp[(x+5-dx)%5]; while(m){ int k=__builtin_ctzll(m); s^=rol64(src,k); m&=m-1; } }
        C[x]=s;
    }
    for(int x=0;x<5;x++){ uint64_t D=C[x]^Cp[x]; for(int y=0;y<5;y++) B[x+5*y]=T[x+5*y]^D; }
}
static inline void k1600_fwd_1r(uint64_t A[25], int r){
    k1600_lin(A);
    uint64_t B[25]; memcpy(B, A, 200);
    for(int y=0;y<5;y++) for(int x=0;x<5;x++) A[x+5*y] = B[x+5*y]^((~B[(x+1)%5+5*y])&B[(x+2)%5+5*y]);
    A[0]^=RC64[r];
}
static inline void k1600_inv_1r(uint64_t A[25], int r){
    A[0]^=RC64[r];
    uint64_t B[25];
    for(int y=0;y<5;y++){
        uint64_t a0=A[0+5*y],a1=A[1+5*y],a2=A[2+5*y],a3=A[3+5*y],a4=A[4+5*y];
        uint64_t c0=a0^((~a1)&(a2^((~a3)&a4))), c1=a1^((~a2)&(a3^((~a4)&a0))), c2=a2^((~a3)&(a4^((~a0)&a1))), c3=a3^((~a4)&(a0^((~a1)&a2))), c4=a4^((~a0)&(a1^((~a2)&a3)));
        B[0+5*y]=a0^((~c1)&c2); B[1+5*y]=a1^((~c2)&c3); B[2+5*y]=a2^((~c3)&c4); B[3+5*y]=a3^((~c4)&c0); B[4+5*y]=a4^((~c0)&c1);
    }
    memcpy(A, B, 200); k1600_lin_inv(A);
}
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    init_tinv32(); init_tinv64();
    // 0. Causal roundtrip check on Keccak-f[800]^{-1}!
    {
        uint64_t seed=14; int ok=0;
        for(int t=0;t<1000;t++){
            uint32_t A[25], O[25]; for(int i=0;i<25;i++) A[i]=O[i]=(uint32_t)splitmix64(seed);
            for(int r=0;r<4;r++) k800_fwd_1r(A, r);
            for(int r=3;r>=0;r--) k800_inv_1r(A, r);
            if(memcmp(A, O, sizeof(A))==0) ok++;
        }
        printf("=== CAUSAL CHECK: exact Keccak-f[800]^{-1} roundtrip %d/1000!! ===\n", ok);
        assert(ok == 1000);
    }
    // 1. Keccak-f[800] Boomerang (`r = 2, 3, 4`) across all 5 backward CP-kernel columns!
    uint32_t nb32[5][25]; memset(nb32, 0, sizeof(nb32));
    for(int c=0;c<5;c++) for(int y=0;y<2;y++){ int nx=y, ny=(2*c+3*y)%5; nb32[c][nx+5*ny] |= (1u<<RHO32[c+5*y]); }
    printf("\n=== WAVE 14B-1: `Keccak-f[800]` (w=32) FULL-800-BIT BOOMERANG (`r = 2, 3, 4`) ===\n");
    for(int nr : {2, 3, 4}){
        uint64_t N = (nr==2)?(1ULL<<18):(nr==3)?(1ULL<<22):(1ULL<<23);
        for(int ci=0; ci<5; ci++){
            uint64_t hits=0; double t0=omp_get_wtime();
            #pragma omp parallel reduction(+:hits)
            {
                uint64_t seed = 0x14b12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nr*97 + ci*13);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint32_t P1[25], P2[25], C1[25], C2[25], P3[25], P4[25];
                    for(int i=0;i<25;i++) P1[i]=P2[i]=(uint32_t)splitmix64(seed);
                    P2[0]^=1u; P2[5]^=1u;
                    memcpy(C1,P1,100); memcpy(C2,P2,100);
                    for(int r=0;r<nr;r++){ k800_fwd_1r(C1,r); k800_fwd_1r(C2,r); }
                    for(int i=0;i<25;i++){ P3[i]=C1[i]^nb32[ci][i]; P4[i]=C2[i]^nb32[ci][i]; }
                    for(int r=nr-1;r>=0;r--){ k800_inv_1r(P3,r); k800_inv_1r(P4,r); }
                    uint32_t acc = ((P3[0]^P4[0])^1u) | ((P3[5]^P4[5])^1u);
                    for(int i=1;i<25;i++) if(i!=5) acc |= (P3[i]^P4[i]);
                    if(acc==0) hits++;
                }
            }
            printf("  K800 r=%d | ∇_col%d | N=2^%2d (%4.2fs) | exact_hits=%7llu (p=2^%6.2f)\n",
                   nr, ci, (int)round(log2((double)N)), omp_get_wtime()-t0, (unsigned long long)hits, hits?log2((double)hits/N):-99.9);
        }
    }
    // 2. `3.5`-round `Keccak-f[1600]` Boomerang (3 full rounds + linear `θ_3, ρ_3, π_3`, ∇ placed in `B_3` = back-CP-kernel)!
    //    Wait: `3.5`-round (`R0 -> R1 -> R2 -> lin_3`): `∇ = lin(2-bit CP-kernel)` so `lin_3^{-1}(∇)` is `2-bit CP-kernel` at `A_3`!
    //    That means `χ_2^{-1}` sees ONLY 2 bits in ONE column of `A_3` — wait, `3.5r` with `∇` before `χ_3` IS equivalent to `3.0r` with `∇` in `A_3` (i.e. `∇` = 2-bit CP-kernel in `A_3`)!
    //    Let's test `3.5r` = `χ_0 + R1 + R2 + R3` (starting AFTER `lin_0`, i.e., `Δ = 2-bit` at `B_0`, ending AFTER full `R3`) — i.e., 4 FULL `χ` layers minus ONLY `lin_0`! Wait: `lin_0` is FREE on CP-kernel anyway!
    //    Instead test **exact `3.5`-round = `R0 + R1 + R2 + χ_3`? No, `R0 + R1 + R2 + lin_3` with `∇ = 2-bit` in `B_3`!**
    //    Even more informative: test **`4.0`-round `Keccak-f[1600]` `BCT` where `Δ` is 1-bit in `B_0` (2-bit CP-kernel) and `∇` is 2-bit CP-kernel at `A_3` (`3.5` rounds = `R0, R1, R2` + `θ_3,ρ_3,π_3` with `∇` = `π(ρ(col))` -> `A_3` has 2 bits!)**!
    uint64_t nb64[5][25]; memset(nb64, 0, sizeof(nb64));
    for(int c=0;c<5;c++) for(int y=0;y<2;y++){ int nx=y, ny=(2*c+3*y)%5; nb64[c][nx+5*ny] |= (1ULL<<RHO64[c+5*y]); }
    printf("\n=== WAVE 14B-2: `Keccak-f[1600]` `3.5`-ROUND (`R0..R2 + lin_3`, 3 `χ` layers + 4 `θ` layers!) BOOMERANG (`N=2^22`) ===\n");
    for(int ci=0; ci<5; ci++){
        uint64_t N = 1ULL << 22, hits=0; double t0=omp_get_wtime();
        #pragma omp parallel reduction(+:hits)
        {
            uint64_t seed = 0x14b22026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + ci*17);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint64_t P1[25], P2[25], C1[25], C2[25], P3[25], P4[25];
                for(int i=0;i<25;i++) P1[i]=P2[i]=splitmix64(seed);
                P2[0]^=1ULL; P2[5]^=1ULL;
                memcpy(C1,P1,200); memcpy(C2,P2,200);
                for(int r=0;r<3;r++){ k1600_fwd_1r(C1,r); k1600_fwd_1r(C2,r); }
                k1600_lin(C1); k1600_lin(C2);
                for(int i=0;i<25;i++){ P3[i]=C1[i]^nb64[ci][i]; P4[i]=C2[i]^nb64[ci][i]; }
                k1600_lin_inv(P3); k1600_lin_inv(P4);
                for(int r=2;r>=0;r--){ k1600_inv_1r(P3,r); k1600_inv_1r(P4,r); }
                uint64_t acc = ((P3[0]^P4[0])^1ULL) | ((P3[5]^P4[5])^1ULL);
                for(int i=1;i<25;i++) if(i!=5) acc |= (P3[i]^P4[i]);
                if(acc==0) hits++;
            }
        }
        printf("  K1600 3.5r | ∇_col%d | N=2^22 (%4.2fs) | exact_hits=%7llu (p=2^%6.2f)\n",
               ci, omp_get_wtime()-t0, (unsigned long long)hits, hits?log2((double)hits/N):-99.9);
    }
    return 0;
}
