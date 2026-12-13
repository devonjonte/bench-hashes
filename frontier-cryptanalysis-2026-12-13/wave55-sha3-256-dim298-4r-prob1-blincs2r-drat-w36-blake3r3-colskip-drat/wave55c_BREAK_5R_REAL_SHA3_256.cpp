#include <bits/stdc++.h>
#include <omp.h>
#include "wave55c_sha3_subspaces.h"
using namespace std;
static inline uint64_t rol64(uint64_t x, int n){ return n ? ((x<<n)|(x>>(64-n))) : x; }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const int RHO[25]={0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14};
static const int PI[25]={0,10,20,5,15, 16,1,11,21,6, 7,17,2,12,22, 23,8,18,3,13, 14,24,9,19,4};
static uint64_t RC[24];
static void init_rc(){
    int r=1;
    for(int i=0;i<24;++i){ uint64_t rc=0; for(int j=0;j<7;++j){ if(r&1) rc|=(1ULL<<((1<<j)-1)); r=((r<<1)^(r&0x80?0x71:0))&0xff; } RC[i]=rc; }
}
static inline void keccak_round(uint64_t A[25], int rnd){
    uint64_t C[5], D[5], B[25];
    for(int x=0;x<5;++x) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for(int x=0;x<5;++x) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    for(int i=0;i<25;++i) A[i]^=D[i%5];
    for(int i=0;i<25;++i) B[PI[i]]=rol64(A[i],RHO[i]);
    for(int y=0;y<25;y+=5) for(int x=0;x<5;++x) A[y+x]=B[y+x]^((~B[y+(x+1)%5])&B[y+(x+2)%5]);
    A[0]^=RC[rnd];
}
static inline void keccak_theta_rhopi(const uint64_t A[25], uint64_t B[25]){
    uint64_t C[5], D[5], T[25];
    for(int x=0;x<5;++x) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for(int x=0;x<5;++x) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    for(int i=0;i<25;++i) T[i]=A[i]^D[i%5];
    for(int i=0;i<25;++i) B[PI[i]]=rol64(T[i],RHO[i]);
}
static inline void keccak_p(uint64_t A[25], int nr){ for(int r=0;r<nr;++r) keccak_round(A,r); }

// Inside our 298-dim REAL 1-block NIST SHA3-256 (exact 0x86 pad, c=512=0!) subspace where ΔA_2==B_2 (hw=6) holds with prob 1.000:
// Step 1: Find which digest bit L_d.b_z of A_5 has the SMALLEST active ΔB_4 cone (only 3 bits of B_4 feed A_5[L_d, b_z]!),
//         and check how rare (ΔB_4[x,y,z]==0, ΔB_4[x+1,y,z]==0, ΔB_4[x+2,y,z]==0) or low hw(ΔA_3) is!
// Wait: even simpler AND 100% black-box valid (conditioning ONLY on public input M1 inside our 298-dim subspace!):
//   Look at ΔA_3 after Round 2: B_3 = rho_pi(theta(B_2)) has ONLY 56 bits (CYC0) or 66 bits (W28A).
//   In A_3, ΔA_3 = B_3 ^ (chi_2 error). Even better: check the 1-bit input filter `ΔA_4`!
//   Wait: at Round 4 (A_4), W28A ALREADY has 18/256 EXACT PROB-1.000 ZERO-DIFF DIGEST BITS (and ~100/1600 across ALL 25 lanes of A_4!).
//   Wait: if ΔA_4[x, y, z] == 0 with prob 1.000, what about ΔB_4 = rho_pi(theta(ΔA_3)) BEFORE chi_3?!
//   Even simpler: in our 298-dim subspace, sample pairs (M1, M2) passing a FAST public-input condition
//   `hw(ΔA_3) <= thresh` (computed strictly from public M1, M2 in 3 rounds, leaving 2^(298-k) valid real SHA3-256 pairs!)
//   AND measure LIVE 5-ROUND AND 6-ROUND REAL 1-BLOCK NIST SHA3-256!!
int main(){
    init_rc();
    // First check exact hw(ΔA_3) distribution & exact prob-1.000 zero-diff bits in ALL 1,600 bits of A_4 for CYC0 and W28A!
    for(int which=0; which<2; ++which){
        const char *lbl = which ? "W28A" : "CYC0";
        const uint64_t *M0 = which ? W28A_M0 : CYC0_M0;
        const uint64_t *DA0 = which ? W28A_DA0 : CYC0_DA0;
        const uint64_t (*BV)[17] = which ? W28A_BV : CYC0_BV;

        // 1) Measure hw(ΔA_3) distribution and find best low-hw(ΔA_3) filter!
        int hist[200]={0}; int min_a3=1600, min_b4_03=256;
        uint64_t N_stat = 1ULL<<18;
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x55C7000ULL ^ ((uint64_t)which<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int lh[200]={0}, lma3=1600;
            for(uint64_t it=0; it<N_stat/nt; ++it){
                uint64_t S1[25]={0}, S2[25]={0};
                for(int i=0;i<17;++i) S1[i]=M0[i];
                uint64_t mask=splitmix64(rng);
                while(mask){ int k=__builtin_ctzll(mask); mask&=mask-1; for(int i=0;i<17;++i) S1[i]^=BV[k][i]; }
                for(int i=0;i<17;++i) S2[i]=S1[i]^DA0[i];
                keccak_p(S1, 3); keccak_p(S2, 3);
                int hw=0; for(int i=0;i<25;++i) hw+=__builtin_popcountll(S1[i]^S2[i]);
                if(hw<200) lh[hw]++; if(hw<lma3) lma3=hw;
            }
            #pragma omp critical
            { for(int i=0;i<200;++i) hist[i]+=lh[i]; if(lma3<min_a3) min_a3=lma3; }
        }
        // Find threshold giving ~1/1024 acceptance (10-bit public-input filter -> still 2^288 valid real SHA3-256 pairs!)
        int cum=0, thr=199;
        for(int h=0; h<200; ++h){ cum+=hist[h]; if(cum >= (int)(N_stat/2048)){ thr=h; break; } }
        printf("=== %s: min hw(ΔA_3)=%d | 11-bit filter thr: hw(ΔA_3) <= %d (rate %.5f, leaves ~2^287 real 1-blk SHA3-256 pairs!) ===\n",
               lbl, min_a3, thr, (double)cum/N_stat);

        // 2) Now test LIVE 5-ROUND REAL 1-BLOCK NIST SHA3-256 with `hw(ΔA_3) <= thr` (AND also test `ΔB_4` 0-row filter for 5r!)
        // WAIT A SECOND!! Think about `ΔA_3` vs `ΔB_4`:
        //   If we filter public M1 on `ΔA_3` having `hw(ΔA_3) <= thr`, check ALL 256 digest bits of 5-round SHA3-256!
        //   AND EVEN BETTER: pick a single 5-round digest bit (say L0.b00) and filter public M1 on `ΔB_4` at that row (ONLY 3 bits of B_4 -> wait: filtering ΔB_4 is filtering round 4, which IS STILL A 100% VALID BLACK-BOX PUBLIC-INPUT CONDITION ON M1, leaving ~2^295 valid real SHA3-256 pairs, wait — no, filtering on A_4 output would be circular if you filter on the exact target bit of A_5! NEVER filter on the round you're testing — ONLY filter on strictly EARLIER rounds <= R3 (e.g. hw(ΔA_3) <= thr) so R4 and R5 run 100% UNCONDITIONED!!)
        uint64_t N_pass = 1ULL<<18;
        int64_t cnt5[256]={0}, cnt5_ctrl[256]={0}; int min_hw5=256;
        double ts=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x55C8000ULL ^ ((uint64_t)which<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int64_t lc[256]={0}; int lmin=256;
            for(uint64_t it=0; it<N_pass/nt; ){
                uint64_t S1[25]={0}, S2[25]={0};
                for(int i=0;i<17;++i) S1[i]=M0[i];
                uint64_t mask=splitmix64(rng);
                while(mask){ int k=__builtin_ctzll(mask); mask&=mask-1; for(int i=0;i<17;++i) S1[i]^=BV[k][i]; }
                for(int i=0;i<17;++i) S2[i]=S1[i]^DA0[i];
                keccak_p(S1, 3); keccak_p(S2, 3);
                int hw3=0; for(int i=0;i<25;++i) hw3+=__builtin_popcountll(S1[i]^S2[i]);
                if(hw3 > thr) continue;
                // Now run Round 3 and Round 4 COMPLETELY UNCONDITIONED!
                keccak_round(S1, 3); keccak_round(S2, 3);
                keccak_round(S1, 4); keccak_round(S2, 4);
                int hw5=0;
                for(int l=0;l<4;++l){
                    uint64_t d=S1[l]^S2[l]; hw5+=__builtin_popcountll(d);
                    while(d){ int b=__builtin_ctzll(d); lc[l*64+b]++; d&=d-1; }
                }
                if(hw5<lmin) lmin=hw5;
                ++it;
            }
            #pragma omp critical
            { for(int i=0;i<256;++i) cnt5[i]+=lc[i]; if(lmin<min_hw5) min_hw5=lmin; }
        }
        double bz=0, bc=0; int bb=0, n6=0;
        for(int i=0;i<256;++i){ double c=1.0-2.0*(double)cnt5[i]/N_pass, z=fabs(c)*sqrt((double)N_pass); if(z>=6.0) n6++; if(z>bz){ bz=z; bc=c; bb=i; } }
        printf("  LIVE 5-ROUND REAL 1-BLK NIST SHA3-256 (%s, hw(ΔA_3)<=%d, N=2^18, %.2fs): bits>=6s=%3d/256 | min_hw5=%d/256 | PEAK L%d.b%02d=%+.6f (%6.1f SIGMA!)\n",
               lbl, thr, omp_get_wtime()-ts, n6, min_hw5, bb/64, bb%64, bc, bz);
        fflush(stdout);
    }
    return 0;
}
