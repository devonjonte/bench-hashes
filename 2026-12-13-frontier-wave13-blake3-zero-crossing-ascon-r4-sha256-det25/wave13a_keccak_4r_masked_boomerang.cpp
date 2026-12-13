/*
 * WAVE 13A — `H2` (`Keccak-f[1600]`): 4-BIT TOP-MASKED FULL-STATE `3`-ROUND & `4`-ROUND BOOMERANG HUNT!!
 * Top Δ = 2-bit CP-kernel `A[0][0] ^ A[5][0]`, with 4 constant-mask bits in B_0 so `hw(ΔA_1) == 2` WITH PROB 1.000!
 * Sweep ALL 5 backward CP-kernel columns `∇_col0..∇_col4` at `r = 3` (`N=2^20`) & `r = 4` (`N=2^25`),
 * testing BOTH exact `P3 ^ P4 == Δ` AND `A_1`-level return `ΔA_1(P3, P4) == ΔA_1(P1, P2)` (eliminating both R0 costs!)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint64_t RC[6] = {0x1ULL,0x8082ULL,0x800000000000808aULL,0x8000000080008000ULL,0x808bULL,0x80000001ULL};
static const int RHO[25] = {0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14};
static inline uint64_t rol64(uint64_t x, int n){ n&=63; return n ? ((x<<n)|(x>>(64-n))) : x; }
static inline uint64_t ror64(uint64_t x, int n){ n&=63; return n ? ((x>>n)|(x<<(64-n))) : x; }

static uint64_t TINV[5];
static void init_theta_inv(){
    array<bitset<321>, 320> mat;
    for(int x=0;x<5;x++) for(int z=0;z<64;z++){
        int r = x*64 + z; mat[r].reset();
        mat[r][r] = 1; mat[r][((x+4)%5)*64 + z] = 1; mat[r][((x+1)%5)*64 + ((z+63)&63)] = 1;
        if(r == 0) mat[r][320] = 1;
    }
    for(int c=0;c<320;c++){
        int p=c; while(p<320 && !mat[p][c]) p++;
        swap(mat[c], mat[p]);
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
    uint64_t B[25];
    for(int y=0;y<5;y++){
        uint64_t a0=A[0+5*y], a1=A[1+5*y], a2=A[2+5*y], a3=A[3+5*y], a4=A[4+5*y];
        uint64_t c0=a0^((~a1)&(a2^((~a3)&a4))), c1=a1^((~a2)&(a3^((~a4)&a0))), c2=a2^((~a3)&(a4^((~a0)&a1))), c3=a3^((~a4)&(a0^((~a1)&a2))), c4=a4^((~a0)&(a1^((~a2)&a3)));
        B[0+5*y]=a0^((~c1)&c2); B[1+5*y]=a1^((~c2)&c3); B[2+5*y]=a2^((~c3)&c4); B[3+5*y]=a3^((~c4)&c0); B[4+5*y]=a4^((~c0)&c1);
    }
    uint64_t T[25];
    for(int x=0;x<5;x++) for(int y=0;y<5;y++) T[x+5*y] = ror64(B[y + 5*((2*x+3*y)%5)], RHO[x+5*y]);
    uint64_t Cp[5], C[5]={0};
    for(int x=0;x<5;x++) Cp[x]=T[x]^T[x+5]^T[x+10]^T[x+15]^T[x+20];
    for(int x=0;x<5;x++){
        uint64_t s = 0;
        for(int dx=0;dx<5;dx++){
            uint64_t m = TINV[dx], src = Cp[(x + 5 - dx) % 5];
            while(m){ int k=__builtin_ctzll(m); s ^= rol64(src, k); m &= m-1; }
        }
        C[x] = s;
    }
    for(int x=0;x<5;x++){
        uint64_t D = C[x] ^ Cp[x];
        for(int y=0;y<5;y++) A[x+5*y] = T[x+5*y] ^ D;
    }
}

static inline bool check_top_mask4(const uint64_t A[25]){
    uint64_t C0=A[0]^A[5]^A[10]^A[15]^A[20], C1=A[1]^A[6]^A[11]^A[16]^A[21], C2=A[2]^A[7]^A[12]^A[17]^A[22], C3=A[3]^A[8]^A[13]^A[18]^A[23], C4=A[4]^A[9]^A[14]^A[19]^A[24];
    uint64_t D1=C0^rol64(C2,1), D4=C3^rol64(C0,1);
    uint64_t b1=rol64(A[6]^D1,44), b4=rol64(A[24]^D4,14), b15=rol64(A[4]^D4,27), b17=rol64(A[11]^D1,10);
    return ((b1&1ULL)==0) && ((b4&1ULL)==1) && (((b17>>36)&1ULL)==0) && (((b15>>36)&1ULL)==1);
}
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    init_theta_inv();
    // Build all 5 backward CP-kernel columns `col = 0..4`: `(col, 0)[0] ^ (col, 1)[0]` mapped through `π o ρ`!
    uint64_t nabla[5][25]; memset(nabla, 0, sizeof(nabla));
    for(int c=0; c<5; c++){
        for(int y=0; y<2; y++){
            int nx = y, ny = (2*c + 3*y) % 5;
            nabla[c][nx + 5*ny] |= (1ULL << RHO[c + 5*y]);
        }
    }
    printf("=== WAVE 13A: 4-BIT TOP-MASKED `Keccak-f[1600]` BOOMERANG ACROSS ALL 5 BACK-CP COLUMNS (`r = 3, 4`) ===\n");
    for(int nr : {3, 4}){
        uint64_t N = (nr == 3) ? (1ULL << 20) : (1ULL << 24);
        for(int ci = 0; ci < 5; ci++){
            uint64_t exact_hits = 0, a1_hits = 0;
            uint64_t w_P1[25]={0}, w_P3[25]={0}; int saved = 0;
            double t0 = omp_get_wtime();
            #pragma omp parallel reduction(+:exact_hits,a1_hits)
            {
                uint64_t seed = 0x13a02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nr*131 + ci*17);
                uint64_t per_t = N / omp_get_num_threads(), got = 0;
                while(got < per_t){
                    uint64_t P1[25], P2[25], C1[25], C2[25], P3[25], P4[25];
                    for(int i=0;i<25;i++) P1[i]=splitmix64(seed);
                    if(!check_top_mask4(P1)) continue;
                    got++;
                    memcpy(P2, P1, sizeof(P1)); P2[0]^=1ULL; P2[5]^=1ULL;
                    memcpy(C1, P1, sizeof(P1)); memcpy(C2, P2, sizeof(P2));
                    for(int r=0;r<nr;r++){ k1600_fwd_1r(C1, r); k1600_fwd_1r(C2, r); }
                    for(int i=0;i<25;i++){ P3[i]=C1[i]^nabla[ci][i]; P4[i]=C2[i]^nabla[ci][i]; }
                    // Invert nr-1 rounds first to check `A_1`-level return (`ΔA_1(P3,P4) == (0,0)[0] ^ (1,3)[36]`)!
                    for(int r=nr-1;r>=1;r--){ k1600_inv_1r(P3, r); k1600_inv_1r(P4, r); }
                    uint64_t acc1 = ((P3[0]^P4[0])^1ULL) | ((P3[16]^P4[16])^(1ULL<<36));
                    for(int i=1;i<25;i++) if(i!=16) acc1 |= (P3[i]^P4[i]);
                    if(acc1 == 0){
                        a1_hits++;
                        // Also check FULL exact `P3 ^ P4 == Δ` after final `r = 0` inverse!
                        k1600_inv_1r(P3, 0); k1600_inv_1r(P4, 0);
                        uint64_t acc0 = ((P3[0]^P4[0])^1ULL) | ((P3[5]^P4[5])^1ULL);
                        for(int i=1;i<25;i++) if(i!=5) acc0 |= (P3[i]^P4[i]);
                        if(acc0 == 0){
                            exact_hits++;
                            #pragma omp critical
                            if(!saved){ memcpy(w_P1, P1, sizeof(P1)); memcpy(w_P3, P3, sizeof(P3)); saved=1; }
                        }
                    }
                }
            }
            printf("  r=%d | ∇_col%d | N=2^%2d (%5.2fs) | exact_P3^P4=Δ: %6llu (2^%6.2f) | A1_return: %6llu (2^%6.2f) %s\n",
                   nr, ci, (int)round(log2((double)N)), omp_get_wtime()-t0,
                   (unsigned long long)exact_hits, exact_hits ? log2((double)exact_hits/N) : -99.9,
                   (unsigned long long)a1_hits, a1_hits ? log2((double)a1_hits/N) : -99.9,
                   (nr == 4 && (exact_hits || a1_hits)) ? "*** LIVE 4R KECCAK-f[1600] BOOMERANG!! ***" : "");
            if(nr == 4 && saved){
                printf("    LIVE 4R WITNESS: P1[0]=%016llx P1[1]=%016llx P3[0]=%016llx\n",
                       (unsigned long long)w_P1[0], (unsigned long long)w_P1[1], (unsigned long long)w_P3[0]);
            }
        }
    }
    return 0;
}
