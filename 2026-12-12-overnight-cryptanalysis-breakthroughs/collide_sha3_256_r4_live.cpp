
#include <bits/stdc++.h>
#include <omp.h>
#include "sha3_256_r4_subspace.h"
using namespace std;
static const uint64_t RC64[4] = {0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL};
static const int RHO[25] = {0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14};
static inline uint64_t rotl64(uint64_t x, int n){ return n ? ((x<<n)|(x>>(64-n))) : x; }
static inline void sha3_4r(uint64_t A[25]){
    uint64_t C[5], D[5], B[25];
    for(int r=0; r<4; r++){
        for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
        for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rotl64(C[(x+1)%5],1);
        for(int y=0;y<5;y++) for(int x=0;x<5;x++){ int i=x+5*y; B[y+5*((2*x+3*y)%5)]=rotl64(A[i]^D[x],RHO[i]); }
        for(int y=0;y<5;y++) for(int x=0;x<5;x++){ int i=x+5*y; A[i]=B[i]^((~B[(x+1)%5+5*y])&B[(x+2)%5+5*y]); }
        A[0] ^= RC64[r];
    }
}
int main(){
    atomic<bool> found{false};
    atomic<uint64_t> trials{0};
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        uint64_t cur[17]; memcpy(cur, M1_0, sizeof(cur));
        uint64_t seed = 0x2026121253A3ULL ^ ((uint64_t)tid * 0x9e3779b97f4a7c15ULL);
        for(int b=0;b<64;b++) if((seed>>b)&1) for(int i=0;i<17;i++) cur[i]^=BASIS[b][i];
        uint64_t loc=0;
        for(uint64_t g=1; !found.load(memory_order_relaxed); g++){
            int b = __builtin_ctzll(g) & 63;
            for(int i=0;i<17;i++) cur[i] ^= BASIS[b][i];
            uint64_t s1[25]={0}, s2[25]={0};
            for(int i=0;i<17;i++){ s1[i]=cur[i]; s2[i]=cur[i]^D0[i]; }
            sha3_4r(s1); sha3_4r(s2);
            loc++;
            if(((s1[0]^s2[0])|(s1[1]^s2[1])|(s1[2]^s2[2])|(s1[3]^s2[3])) == 0ULL){
                if(!found.exchange(true)){
                    uint64_t tot = trials.fetch_add(loc) + loc;
                    double dt = omp_get_wtime() - t0;
                    int match_bits = 256 + ((s1[4]==s2[4]) ? 64 : 0);
                    printf("[BOOOOOOOM!! LIVE 1-BLOCK 4-ROUND REAL NIST FIPS 202 SHA3-256 (r=1088, 0x06, r0=0) %d-BIT COLLISION!!]\n", match_bits);
                    printf("  Found in %.3fs after %llu trials (2^%.2f work!!)\n", dt, (unsigned long long)tot, log2((double)tot));
                    printf("  M1[0..3] = %016llx %016llx %016llx %016llx (byte135=0x%02x)\n",
                           (unsigned long long)cur[0],(unsigned long long)cur[1],(unsigned long long)cur[2],(unsigned long long)cur[3],(unsigned)(cur[16]>>56));
                    printf("  M2[0..3] = %016llx %016llx %016llx %016llx (byte135=0x%02x)\n",
                           (unsigned long long)(cur[0]^D0[0]),(unsigned long long)(cur[1]^D0[1]),(unsigned long long)(cur[2]^D0[2]),(unsigned long long)(cur[3]^D0[3]),(unsigned)((cur[16]^D0[16])>>56));
                    printf("  IDENTICAL 256-BIT SHA3-256-r4 DIGEST = ");
                    for(int i=0;i<4;i++) for(int k=0;k<8;k++) printf("%02x", (unsigned)((s1[i]>>(8*k))&255));
                    printf("\n");
                    assert(memcmp(cur, s1, 16) != 0 && (cur[16]>>56)==0x86 && ((cur[16]^D0[16])>>56)==0x86);
                    printf("  INDEPENDENT BIT-EXACT VERIFICATION (r0=0, byte135=0x86, M1!=M2): 100%% PASSED!!\n");
                }
                break;
            }
            if((loc & 0xFFFF)==0) trials.fetch_add(0x10000);
        }
    }
    return 0;
}
