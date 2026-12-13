// LIVE VERIFICATION of unique zero-diagonal 6-bit RHO-cycle cyc#7 (ΔB_4 = ΔA_4, hw=6!)
// Predicted EXACT 3-round SHA3-256 (chi_3 + R4 + R5) hull probability = 2^-19.68!!
// ALSO verify 2-round SHA3-256 (chi_4 + R5) exact hull = 2^-7.68 (~205 pairs!)!!
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <atomic>
#include <chrono>
#include <omp.h>

static const int RHO[25] = {0,1,62,28,27,36,44,6,55,20,3,10,43,25,39,41,45,15,21,8,18,2,61,56,14};
static const uint64_t RC[24] = {
  0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL,
  0x000000000000808bULL,0x0000000080000001ULL,0x8000000080008081ULL,0x8000000000008009ULL,
  0x000000000000008aULL,0x0000000000000088ULL,0x0000000080008009ULL,0x000000008000000aULL,
  0x000000008000808bULL,0x000000000000008bULL,0x0000000000008089ULL,0x0000000000008003ULL,
  0x0000000000008002ULL,0x0000000000000080ULL,0x000000000000800aULL,0x800000008000000aULL,
  0x8000000080008081ULL,0x8000000000008080ULL,0x0000000080000001ULL,0x8000000080008008ULL
};
static inline uint64_t rol64(uint64_t x, int r) { return r ? ((x << r) | (x >> (64 - r))) : x; }
static inline uint64_t splitmix64(uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL; x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL; return x ^ (x >> 31);
}
static inline void chi_iota(uint64_t A[25], int r) {
    uint64_t T[5];
    for (int y=0;y<5;y++){for(int x=0;x<5;x++)T[x]=A[x+5*y];for(int x=0;x<5;x++)A[x+5*y]=T[x]^((~T[(x+1)%5])&T[(x+2)%5]);}
    A[0] ^= RC[r];
}
static inline void theta_rhopi(uint64_t A[25]) {
    uint64_t C[5], D[5], B[25];
    for (int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for (int x=0;x<5;x++) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    for (int x=0;x<5;x++) for(int y=0;y<5;y++) B[y+5*((2*x+3*y)%5)]=rol64(A[x+5*y]^D[x], RHO[x+5*y]);
    memcpy(A, B, sizeof(B));
}

int main() {
    // Unique zero-diagonal 6-bit RHO-cycle cyc#7:
    // ΔA_4 = [(2,0,17), (2,4,17), (3,0,51), (3,3,51), (4,3,0), (4,4,0)]
    uint64_t dC7[25] = {0};
    dC7[2+5*0] |= 1ULL<<17; dC7[2+5*4] |= 1ULL<<17;
    dC7[3+5*0] |= 1ULL<<51; dC7[3+5*3] |= 1ULL<<51;
    dC7[4+5*3] |= 1ULL<<0;  dC7[4+5*4] |= 1ULL<<0;

    // 1. LIVE 2-round SHA3-256 (R4 + R5 from ΔA_4 = cyc#7): predicted exact hull = 2^-7.68!
    const uint64_t N2 = 1ULL << 20;
    uint64_t h2 = 0;
    uint64_t rng0 = 0x777720261213ULL;
    for (uint64_t i = 0; i < N2; i++) {
        uint64_t s1[25], s2[25];
        for (int l=0;l<25;l++){rng0=splitmix64(rng0); s1[l]=rng0; s2[l]=rng0^dC7[l];}
        theta_rhopi(s1); chi_iota(s1, 4); theta_rhopi(s1); chi_iota(s1, 5);
        theta_rhopi(s2); chi_iota(s2, 4); theta_rhopi(s2); chi_iota(s2, 5);
        if (((s1[0]^s2[0])|(s1[1]^s2[1])|(s1[2]^s2[2])|(s1[3]^s2[3]))==0) h2++;
    }
    printf("LIVE 2-ROUND SHA3-256 (R4+R5, cyc#7): %llu / 2^20 -> emp = 2^%.3f (exact hull theory = 2^-7.681)!\n",
           (unsigned long long)h2, log2((double)h2/(double)N2));

    // 2. LIVE 3-round SHA3-256 (chi_3 + R4 + R5 from ΔB_4 = cyc#7): predicted exact hull = 2^-19.68!
    const uint64_t N3 = 1ULL << 28;
    std::atomic<uint64_t> h3{0};
    auto t0 = std::chrono::steady_clock::now();
    #pragma omp parallel
    {
        int tid = omp_get_thread_num(), nt = omp_get_num_threads();
        uint64_t rng = 0x61a20261213ULL ^ ((uint64_t)(tid+1) * 0xd1b54a32d192ed03ULL);
        rng = splitmix64(rng);
        uint64_t loc = 0, per = N3 / nt;
        uint64_t s1[25], s2[25];
        for (uint64_t i = 0; i < per; i++) {
            for (int l=0;l<25;l++){rng=splitmix64(rng); s1[l]=rng; s2[l]=rng^dC7[l];}
            chi_iota(s1, 3); theta_rhopi(s1); chi_iota(s1, 4); theta_rhopi(s1); chi_iota(s1, 5);
            chi_iota(s2, 3); theta_rhopi(s2); chi_iota(s2, 4); theta_rhopi(s2); chi_iota(s2, 5);
            if (((s1[0]^s2[0])|(s1[1]^s2[1])|(s1[2]^s2[2])|(s1[3]^s2[3]))==0) loc++;
        }
        h3.fetch_add(loc, std::memory_order_relaxed);
    }
    double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    printf("LIVE 3-ROUND SHA3-256 (chi_3+R4+R5, ΔB_4=cyc#7): %llu / 2^28 in %.2f s -> emp = 2^%.3f (exact hull theory = 2^-19.681)!\n",
           (unsigned long long)h3.load(), dt, log2((double)h3.load()/(double)N3));
    return 0;
}
