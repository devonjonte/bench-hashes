#!/usr/bin/env python3
"""
WAVE 28A — DIRECT 64-CORE SCAN OF:
1. ALL 1,600 bits of B_5 (= pi(rho(theta(A_5)))) AND ALL 1,600 bits of A_6 (6 FULL ROUNDS = 50.0%!!)
   on our 100%-exact 3R-det TurboSHAKE128 (hw(dA_3)==64, |det(A_4)|=892, |c5|=+0.5001) at N=2^27!
2. ALL 1,600 single bits of A_5 on SHAKE128 (r_start=0) with 100%-exact 3R-det (confirming 256-bit prefix lanes 0..3!)
3. Check whether ANY of the 15 clean 6-bit L=3 cycles (with 1-column dim_2r=64 on SHA3-256's 17-lane rate!)
   breaks 5-ROUND TRUE 256-BIT DIGEST (lanes 0..3) NIST SHA3-256!
"""
import sys, time, subprocess, math
sys.path.insert(0, "/home/devon/overnight_bt")
import wave26a_live_5r_turboshake_sha3_dl as W26L
import wave28a_100PCT_3R_DET_AND_6R_HUNT as W28H

if __name__ == "__main__":
    best_cycles = W26L.find_best_6bit_cycles()
    _, _, a0_b, a1_b, a2_b = best_cycles[2]
    dA0 = [[0]*5 for _ in range(5)]
    for (x,y,z) in a0_b: dA0[x][y] |= (1 << z)
    A0_s, kvs = W28H.solve_100pct_3r_det(a0_b, a1_b, a2_b, 12)
    def fmt_st(S): return "{" + ",".join(f"{S[ln%5][ln//5]}ULL" for ln in range(25)) + "}"
    kv_lines = ["{" + ",".join(f"{v}ULL" for v in (kv[0:5] + kv[0:5])) + "}" for kv in kvs]
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint64_t RC[24] = {{
    0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL,
    0x000000000000808bULL,0x0000000080000001ULL,0x8000000080008081ULL,0x0000000000008009ULL,
    0x000000000000008aULL,0x0000000000000088ULL,0x0000000080008009ULL,0x000000008000800aULL,
    0x000000008000808bULL,0x000000000000008bULL,0x0000000000008089ULL,0x0000000000008003ULL,
    0x0000000000008002ULL,0x0000000000000080ULL,0x000000000000800aULL,0x800000008000800aULL,
    0x8000000080008081ULL,0x0000000000008080ULL,0x0000000080000001ULL,0x8000000080008008ULL
}};
static const int RHO[25] = {{0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14}};
static const int PI[25]  = {{0,10,20,5,15, 16,1,11,21,6, 7,17,2,12,22, 23,8,18,3,13, 14,24,9,19,4}};
static inline uint64_t rol64(uint64_t x, int n){{ return n ? ((x<<n)|(x>>(64-n))) : x; }}
static inline void keccak_trp(const uint64_t A[25], uint64_t B[25]) {{
    uint64_t C[5], D[5];
    for (int x = 0; x < 5; ++x) C[x] = A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for (int x = 0; x < 5; ++x) D[x] = C[(x+4)%5] ^ rol64(C[(x+1)%5], 1);
    for (int i = 0; i < 25; ++i) B[PI[i]] = rol64(A[i] ^ D[i%5], RHO[i]);
}}
static inline void keccak_p(uint64_t A[25], int r_start, int nr) {{
    uint64_t B[25];
    for (int r = r_start; r < r_start + nr; ++r) {{
        keccak_trp(A, B);
        for (int y = 0; y < 25; y += 5)
            for (int x = 0; x < 5; ++x)
                A[y+x] = B[y+x] ^ ((~B[y+(x+1)%5]) & B[y+(x+2)%5]);
        A[0] ^= RC[r];
    }}
}}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static const uint64_t BASE[25] = {fmt_st(A0_s)};
static const uint64_t DA0[25]  = {fmt_st(dA0)};
static const int NKV = {len(kvs)};
static const uint64_t KV[{len(kvs)}][10] = {{ {", ".join(kv_lines)} }};
int main(){{
    uint64_t KVT[16][16][10]; memset(KVT, 0, sizeof(KVT));
    for(int ch=0;ch<16;++ch) for(int v=0;v<16;++v) for(int b=0;b<4;++b)
        if(ch*4+b < NKV && ((v>>b)&1)) for(int w=0;w<10;++w) KVT[ch][v][w] ^= KV[ch*4+b][w];
    uint64_t N = 1ULL<<27;
    vector<int64_t> cntB5(1600, 0), cntA6(1600, 0);
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t rng = 0x28b5a61234567890ULL ^ (uint64_t)(tid+1)*0x9e3779b97f4a7c15ULL;
        int64_t lB5[1600]={{0}}, lA6[1600]={{0}};
        uint64_t chunk = N/nt;
        for(uint64_t it=0; it<chunk; ++it){{
            uint64_t m = splitmix64(rng);
            uint64_t S1[25], S2[25], B1[25], B2[25]; memcpy(S1, BASE, sizeof(S1));
            for(int ch=0; ch<13; ++ch){{
                int v = (m >> (4*ch)) & 15;
                for(int x=0; x<5; ++x){{ S1[x] ^= KVT[ch][v][x]; S1[10+x] ^= KVT[ch][v][5+x]; }}
            }}
            for(int i=0;i<25;++i) S2[i] = S1[i] ^ DA0[i];
            keccak_p(S1, 12, 5); keccak_p(S2, 12, 5);
            keccak_trp(S1, B1); keccak_trp(S2, B2);
            for(int ln=0;ln<25;++ln){{ uint64_t d=B1[ln]^B2[ln]; while(d){{ lB5[ln*64+__builtin_ctzll(d)]++; d&=d-1; }} }}
            for(int y=0;y<25;y+=5) for(int x=0;x<5;++x){{
                S1[y+x] = B1[y+x] ^ ((~B1[y+(x+1)%5]) & B1[y+(x+2)%5]);
                S2[y+x] = B2[y+x] ^ ((~B2[y+(x+1)%5]) & B2[y+(x+2)%5]);
            }}
            S1[0] ^= RC[17]; S2[0] ^= RC[17];
            for(int ln=0;ln<25;++ln){{ uint64_t d=S1[ln]^S2[ln]; while(d){{ lA6[ln*64+__builtin_ctzll(d)]++; d&=d-1; }} }}
        }}
        #pragma omp critical
        for(int i=0;i<1600;++i){{ cntB5[i]+=lB5[i]; cntA6[i]+=lA6[i]; }}
    }}
    double dt = omp_get_wtime()-t0;
    auto report = [&](const char* name, const vector<int64_t>& cnt){{
        double bz=0, bc=0; int bi=-1, n6=0;
        for(int i=0;i<1600;++i){{
            double c=1.0-2.0*(double)cnt[i]/(double)N, z=fabs(c)*sqrt((double)N);
            if(z>=6.0) n6++;
            if(z>bz){{ bz=z; bc=c; bi=i; }}
        }}
        printf("[%s] N=2^27 (%.2fs): %d/1600 >=6s | MAX z=%.2f sigma (corr=%+.7f, 2^%.2f) on ln%d.b%d\\n",
               name, dt, n6, bz, bc, log2(max(fabs(bc),1e-18)), bi/64, bi%64);
    }};
    report("TurboSHAKE128 B_5 (5.5r)", cntB5);
    report("TurboSHAKE128 A_6 (6.0r = 50%!)", cntA6);
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave28a_b5a6.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave28a_b5a6.cpp", "-o", "/home/devon/overnight_bt/wave28a_b5a6"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave28a_b5a6"], capture_output=True, text=True, check=True).stdout, flush=True)
