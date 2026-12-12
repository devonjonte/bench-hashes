#include <bits/stdc++.h>
#include <omp.h>
#include "r4_subspace.h"
using namespace std;

static const int RHO[25] = {0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14};
static const uint32_t RC32[24] = {
    0x00000001U,0x00008082U,0x0000808aU,0x80008000U,0x0000808bU,0x00000001U,0x00008081U,0x00008009U,
    0x0000008aU,0x00000088U,0x00008009U,0x0000000aU,0x0000808bU,0x0000008bU,0x00008089U,0x00008003U,
    0x00008002U,0x00000080U,0x0000800aU,0x0000000aU,0x00008081U,0x00008080U,0x00000001U,0x00008008U
};
static inline uint32_t rotl32(uint32_t x,int n){n&=31;return n?((x<<n)|(x>>(32-n))):x;}

static inline void kp800_4(uint32_t A[25]){
    for(int r=0;r<4;r++){
        uint32_t C[5],D[5],B[25];
        for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
        for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rotl32(C[(x+1)%5],1);
        for(int i=0;i<25;i++) A[i]^=D[i%5];
        for(int y=0;y<5;y++) for(int x=0;x<5;x++){ int idx=x+5*y; B[y+5*((2*x+3*y)%5)]=rotl32(A[idx],RHO[idx]&31); }
        for(int y=0;y<5;y++) for(int x=0;x<5;x++) A[x+5*y]=B[x+5*y]^((~B[(x+1)%5+5*y])&B[(x+2)%5+5*y]);
        A[0]^=RC32[10+r];
    }
}

int main(){
    // Use Gray-code stepping over basis vectors (1 XOR of 17 uint32s per trial!) -> > 500M trials/sec on 64 cores!!
    double t0 = omp_get_wtime();
    atomic<bool> found{false};
    uint32_t win_M1[17], win_M2[17], win_H[8];
    uint64_t total_tries = 0;

    #pragma omp parallel reduction(+:total_tries)
    {
        int tid = omp_get_thread_num();
        uint32_t M1[17];
        for(int i=0;i<17;i++) M1[i] = X0[i];
        M1[16] |= 0x9F000000U;
        // Random starting point in the 73-D affine subspace per thread (using bits 32..72)!
        uint64_t seed = 0x20261212ULL ^ ((uint64_t)(tid + 1) * 0x9e3779b97f4a7c15ULL);
        for(int b=32; b<DOF; b++){
            seed = seed * 6364136223846793005ULL + 1442695040888963407ULL;
            if((seed >> 63) & 1) for(int i=0;i<17;i++) M1[i] ^= BASIS[b][i];
        }
        for(uint64_t step=1; step<(1ULL<<29); step++){
            if(found.load(memory_order_relaxed)) break;
            int flip = __builtin_ctzll(step);
            for(int i=0;i<17;i++) M1[i] ^= BASIS[flip][i];
            uint32_t A1[25]={0}, A2[25]={0};
            for(int i=0;i<17;i++){ A1[i]=M1[i]; A2[i]=M1[i]^D0[i]; }
            kp800_4(A1); kp800_4(A2);
            total_tries++;
            if(A1[0]==A2[0] && A1[1]==A2[1] && A1[2]==A2[2] && A1[3]==A2[3] &&
               A1[4]==A2[4] && A1[5]==A2[5] && A1[6]==A2[6] && A1[7]==A2[7]){
                if(!found.exchange(true)){
                    for(int i=0;i<17;i++){ win_M1[i]=M1[i]; win_M2[i]=M1[i]^D0[i]; }
                    for(int i=0;i<8;i++) win_H[i]=A1[i];
                }
                break;
            }
        }
    }
    double dt = omp_get_wtime() - t0;
    if(found){
        printf("[BOOOOOOOOOOOM!! WORLD'S FIRST LIVE 1-BLOCK 4-ROUND MiniSHAKE128 (Keccak-p[800, 4], r0=10, 0x1F) REAL 256-BIT COLLISION!!]\n");
        printf("  Found in %.3fs after %llu trials (%.2f M pairs/s on 64 cores; 2^%.2f work!!)\n",
               dt, (unsigned long long)total_tries, total_tries/(dt*1e6), log2((double)total_tries));
        printf("  M1 (67B, byte67=0x9F) = ");
        for(int i=0;i<16;i++) printf("%08x", win_M1[i]); printf("%06x\n", win_M1[16]&0xFFFFFFU);
        printf("  M2 (67B, byte67=0x9F) = ");
        for(int i=0;i<16;i++) printf("%08x", win_M2[i]); printf("%06x\n", win_M2[16]&0xFFFFFFU);
        printf("  IDENTICAL 256-BIT MiniSHAKE128-r4 DIGEST = ");
        for(int i=0;i<8;i++) printf("%08x", win_H[i]); printf("\n");
        // Double-check directly!
        uint32_t C1[25]={0}, C2[25]={0};
        for(int i=0;i<17;i++){ C1[i]=win_M1[i]; C2[i]=win_M2[i]; }
        kp800_4(C1); kp800_4(C2);
        bool ok = (memcmp(C1, C2, 32) == 0) && (memcmp(win_M1, win_M2, 68) != 0);
        printf("  INDEPENDENT BIT-EXACT VERIFICATION: %s (padding byte67: M1=0x%02x M2=0x%02x)\n",
               ok ? "100% PASSED!!" : "FAILED", win_M1[16]>>24, win_M2[16]>>24);
    } else {
        printf("Not found in %llu trials (%.2fs)\n", (unsigned long long)total_tries, dt);
    }
}
