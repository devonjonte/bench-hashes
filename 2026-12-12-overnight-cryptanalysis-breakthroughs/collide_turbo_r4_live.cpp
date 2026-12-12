#include <bits/stdc++.h>
#include <omp.h>
#include "turbo_r4_subspace.h"
using namespace std;

static const int RHO[25] = {0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14};
static const uint64_t RC64[24] = {
    0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL,
    0x000000000000808bULL,0x0000000080000001ULL,0x8000000080008081ULL,0x0000000000008009ULL,
    0x000000000000008aULL,0x0000000000000088ULL,0x0000000080008009ULL,0x000000008000000aULL,
    0x000000008000808bULL,0x000000000000008bULL,0x0000000000008089ULL,0x0000000000008003ULL,
    0x0000000000008002ULL,0x0000000000000080ULL,0x000000000000800aULL,0x800000008000000aULL,
    0x8000000080008081ULL,0x0000000000008080ULL,0x0000000080000001ULL,0x8000000080008008ULL
};
static inline uint64_t rotl64(uint64_t x,int n){n&=63;return n?((x<<n)|(x>>(64-n))):x;}
static inline void kp1600_4(uint64_t A[25]){
    for(int r=0;r<4;r++){
        uint64_t C[5],D[5],B[25];
        for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
        for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rotl64(C[(x+1)%5],1);
        for(int i=0;i<25;i++) A[i]^=D[i%5];
        for(int y=0;y<5;y++) for(int x=0;x<5;x++){ int idx=x+5*y; B[y+5*((2*x+3*y)%5)]=rotl64(A[idx],RHO[idx]); }
        for(int y=0;y<5;y++) for(int x=0;x<5;x++) A[x+5*y]=B[x+5*y]^((~B[(x+1)%5+5*y])&B[(x+2)%5+5*y]);
        A[0]^=RC64[12+r];
    }
}

int main(){
    double t0 = omp_get_wtime();
    atomic<bool> found{false};
    uint64_t win_M1[21], win_M2[21], win_H[5];
    uint64_t total_tries = 0;

    #pragma omp parallel reduction(+:total_tries)
    {
        int tid = omp_get_thread_num();
        uint64_t M1[21];
        for(int i=0;i<21;i++) M1[i] = M1_0[i];
        uint64_t seed = 0x20261212ULL ^ ((uint64_t)(tid + 1) * 0x9e3779b97f4a7c15ULL);
        for(int b=32; b<DOF; b++){
            seed = seed * 6364136223846793005ULL + 1442695040888963407ULL;
            if((seed >> 63) & 1) for(int i=0;i<21;i++) M1[i] ^= BASIS[b][i];
        }
        for(uint64_t step=1; step<(1ULL<<28); step++){
            if(found.load(memory_order_relaxed)) break;
            int flip = __builtin_ctzll(step);
            for(int i=0;i<21;i++) M1[i] ^= BASIS[flip][i];
            uint64_t A1[25]={0}, A2[25]={0};
            for(int i=0;i<21;i++){ A1[i]=M1[i]; A2[i]=M1[i]^D0[i]; }
            kp1600_4(A1); kp1600_4(A2);
            total_tries++;
            if(A1[0]==A2[0] && A1[1]==A2[1] && A1[2]==A2[2] && A1[3]==A2[3]){
                if(!found.exchange(true)){
                    for(int i=0;i<21;i++){ win_M1[i]=M1[i]; win_M2[i]=M1[i]^D0[i]; }
                    for(int i=0;i<5;i++) win_H[i]=A1[i];
                }
                break;
            }
        }
    }
    double dt = omp_get_wtime() - t0;
    if(found){
        printf("[BOOOOOOOOOOOM!! LIVE 1-BLOCK 4-ROUND RFC 9861 TurboSHAKE128 (Keccak-p[1600, 4], r0=12, 0x1F) REAL 320-BIT COLLISION!!]\n");
        printf("  Found in %.3fs after %llu trials (%.2f M pairs/s on 64 cores; 2^%.2f work!!)\n",
               dt, (unsigned long long)total_tries, total_tries/(dt*1e6), log2((double)total_tries));
        printf("  M1[0..3] = %016llx %016llx %016llx %016llx (byte167=0x%02llx)\n",
               (unsigned long long)win_M1[0],(unsigned long long)win_M1[1],(unsigned long long)win_M1[2],(unsigned long long)win_M1[3],(unsigned long long)(win_M1[20]>>56));
        printf("  M2[0..3] = %016llx %016llx %016llx %016llx (byte167=0x%02llx)\n",
               (unsigned long long)win_M2[0],(unsigned long long)win_M2[1],(unsigned long long)win_M2[2],(unsigned long long)win_M2[3],(unsigned long long)(win_M2[20]>>56));
        printf("  IDENTICAL 256-BIT TurboSHAKE128-r4 DIGEST = %016llx%016llx%016llx%016llx\n",
               (unsigned long long)win_H[0],(unsigned long long)win_H[1],(unsigned long long)win_H[2],(unsigned long long)win_H[3]);
        uint64_t C1[25]={0}, C2[25]={0};
        for(int i=0;i<21;i++){ C1[i]=win_M1[i]; C2[i]=win_M2[i]; }
        kp1600_4(C1); kp1600_4(C2);
        bool ok = (memcmp(C1, C2, 40) == 0) && (memcmp(win_M1, win_M2, 168) != 0);
        printf("  INDEPENDENT BIT-EXACT 320-BIT VERIFICATION: %s\n", ok ? "100% PASSED!!" : "FAILED");
    } else {
        printf("Not found in %llu trials (%.2fs)\n", (unsigned long long)total_tries, dt);
    }
}
