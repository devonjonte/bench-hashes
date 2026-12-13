#!/usr/bin/env python3
"""
WAVE 27A-2:
Instead of restricting G_A4 strictly to the 88 |corr|==1.000 bits, compute exact empirical |corr(A_4)|
for ALL 1,600 bits (N=4096) and allow G_A4 to use ALL bits with |corr| >= thr (e.g. 0.50, 0.25, 0.125)!
  1. Test 1-round LAT (A_4 -> A_5) PURELY inside TRUE 256-bit SHA3-256 digest (lanes 0..3)!
  2. Test 2-round LAT (A_4 -> A_6) inside public TurboSHAKE128 rate (lanes 0..20) -> LIVE 6-ROUND (50%!!) HUNT!
  3. Immediately verify any SAT mask LIVE on 64-core C++!
"""
import sys, time, subprocess, random, math
sys.path.insert(0, "/home/devon/overnight_bt")
import wave26a_live_5r_turboshake_sha3_dl as W26L
from wave27a_keccak_6r_and_sha3_5r_digest import solve_lat_from_det

RHO = W26L.RHO; M64 = W26L.M64; keccak_p = W26L.keccak_p

best_cycles = W26L.find_best_6bit_cycles()
chosen = [it for it in best_cycles if not it[1]][0] # sha3_ok=True!
_, _, a0_b, a1_b, a2_b = chosen

A0_ts, dA0, kvs_ts, _ = W26L.build_2r_det_subspace(a0_b, a1_b, a2_b, 21, 0x9f, 12)
A0_s3, _,   kvs_s3, _ = W26L.build_2r_det_subspace(a0_b, a1_b, a2_b, 17, 0x86, 0)

rng = random.Random(2702)
N0 = 2048
cnt = [[[0]*64 for _ in range(5)] for _ in range(5)]
for _ in range(N0):
    m = rng.getrandbits(len(kvs_ts))
    M1 = [list(r) for r in A0_ts]
    for b in range(len(kvs_ts)):
        if (m >> b) & 1:
            for x in range(5): M1[x][0] ^= kvs_ts[b][x][0]; M1[x][2] ^= kvs_ts[b][x][2]
    M2 = [[M1[x][y]^dA0[x][y] for y in range(5)] for x in range(5)]
    O1 = keccak_p(M1, 12, 4); O2 = keccak_p(M2, 12, 4)
    for x in range(5):
        for y in range(5):
            d = O1[x][y] ^ O2[x][y]
            while d:
                lsb = d & -d; z = lsb.bit_length()-1; d ^= lsb
                cnt[x][y][z] += 1

corr4 = [[[1.0 - 2.0*cnt[x][y][z]/N0 for z in range(64)] for y in range(5)] for x in range(5)]
for thr in (0.99, 0.50, 0.25, 0.125):
    nb = sum(1 for x in range(5) for y in range(5) for z in range(64) if abs(corr4[x][y][z]) >= thr)
    print(f"  |corr(A_4)| >= {thr:.3f}: {nb:4d} / 1600 bits", flush=True)

def mask_from_thr(thr):
    return [[sum((1<<z) for z in range(64) if abs(corr4[x][y][z]) >= thr) for y in range(5)] for x in range(5)]

def eval_G_in_on_A4(G_in, A0_use, kvs_use, rs):
    ones = 0; N_e = 4096
    rr = random.Random(999)
    for _ in range(N_e):
        m = rr.getrandbits(len(kvs_use))
        M1 = [list(r) for r in A0_use]
        for b in range(len(kvs_use)):
            if (m >> b) & 1:
                for x in range(5): M1[x][0] ^= kvs_use[b][x][0]; M1[x][2] ^= kvs_use[b][x][2]
        M2 = [[M1[x][y]^dA0[x][y] for y in range(5)] for x in range(5)]
        O1 = keccak_p(M1, rs, 4); O2 = keccak_p(M2, rs, 4)
        p = sum((G_in[x][y] & (O1[x][y]^O2[x][y])).bit_count() for x in range(5) for y in range(5)) & 1
        ones += p
    return 1.0 - 2.0*ones/N_e

def run_live(tag, rs, nr, A0_use, kvs_use, go_sol, N_exp):
    def fmt_st(S):
        return "{" + ",".join(f"{S[ln%5][ln//5]}ULL" for ln in range(25)) + "}"
    kv_lines = ["{" + ",".join(f"{v}ULL" for v in ([kv[x][0] for x in range(5)] + [kv[x][2] for x in range(5)])) + "}" for kv in kvs_use]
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
    0x8000000080008081ULL,0x0000000000008080ULL,0x8000000080000001ULL,0x8000000080008008ULL
}};
static const int RHO[25] = {{0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14}};
static const int PI[25]  = {{0,10,20,5,15, 16,1,11,21,6, 7,17,2,12,22, 23,8,18,3,13, 14,24,9,19,4}};
static inline uint64_t rol64(uint64_t x, int n){{ return n ? ((x<<n)|(x>>(64-n))) : x; }}
static inline void keccak_p(uint64_t A[25], int r_start, int nr) {{
    uint64_t C[5], D[5], B[25];
    for (int r = r_start; r < r_start + nr; ++r) {{
        for (int x = 0; x < 5; ++x) C[x] = A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
        for (int x = 0; x < 5; ++x) D[x] = C[(x+4)%5] ^ rol64(C[(x+1)%5], 1);
        for (int i = 0; i < 25; ++i) B[PI[i]] = rol64(A[i] ^ D[i%5], RHO[i]);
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
static const uint64_t BASE[25] = {fmt_st(A0_use)};
static const uint64_t DA0[25]  = {fmt_st(dA0)};
static const uint64_t GM[25]   = {fmt_st(go_sol)};
static const int NKV = {len(kvs_use)};
static const uint64_t KV[64][10] = {{ {", ".join(kv_lines)} }};
int main(){{
    uint64_t KVT[16][16][10]; memset(KVT, 0, sizeof(KVT));
    for(int ch=0;ch<16;++ch) for(int v=0;v<16;++v) for(int b=0;b<4;++b)
        if(ch*4+b < NKV && ((v>>b)&1)) for(int w=0;w<10;++w) KVT[ch][v][w] ^= KV[ch*4+b][w];
    uint64_t N = 1ULL << {N_exp};
    int64_t ones = 0; double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:ones)
    {{
        int tid = omp_get_thread_num(), nt = omp_get_num_threads();
        uint64_t rng = 0x2727112233445566ULL ^ (uint64_t)(tid+1)*0x9e3779b97f4a7c15ULL;
        uint64_t chunk = N / nt;
        for(uint64_t it=0; it<chunk; ++it){{
            uint64_t m = splitmix64(rng);
            uint64_t S1[25], S2[25]; memcpy(S1, BASE, sizeof(S1));
            for(int ch=0; ch<16; ++ch){{
                int v = (m >> (4*ch)) & 15;
                for(int x=0; x<5; ++x){{ S1[x] ^= KVT[ch][v][x]; S1[10+x] ^= KVT[ch][v][5+x]; }}
            }}
            for(int i=0; i<25; ++i) S2[i] = S1[i] ^ DA0[i];
            keccak_p(S1, {rs}, {nr}); keccak_p(S2, {rs}, {nr});
            int par = 0;
            for(int i=0; i<25; ++i) if(GM[i]) par ^= __builtin_parityll((S1[i]^S2[i]) & GM[i]);
            ones += par;
        }}
    }}
    double dt = omp_get_wtime() - t0;
    double c = 1.0 - 2.0*(double)ones/(double)N;
    double z = fabs(c)*sqrt((double)N);
    printf("  *** LIVE {tag} (r={nr}, N=2^{N_exp}, %.2fs): emp=%+.7f (2^%.2f, %.1f SIGMA!!) ***\\n",
           dt, c, log2(max(fabs(c),1e-18)), z);
    return 0;
}}
'''
    fn = f"/home/devon/overnight_bt/wave27a_{tag}.cpp"; exe = f"/home/devon/overnight_bt/wave27a_{tag}"
    open(fn, "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", fn, "-o", exe], check=True)
    print(subprocess.run([exe], capture_output=True, text=True, check=True).stdout, flush=True)

# 1. TRUE 256-BIT SHA3-256 DIGEST (lanes 0..3 ONLY!) at r = 5
print("\n=== TEST 1: TRUE 256-BIT SHA3-256 DIGEST (lanes 0..3) AT r=5 ===", flush=True)
for thr in (0.50, 0.25, 0.125):
    dm = mask_from_thr(thr)
    for w in range(1, 6):
        st, dt, sol = solve_lat_from_det(dm, 1, {0,1,2,3}, w, tmax=8)
        if sol:
            gi, go, ws = sol
            c4 = eval_G_in_on_A4(gi, A0_s3, kvs_s3, 0)
            ob = [(x+5*y, z) for y in range(5) for x in range(5) for z in range(64) if (go[x][y]>>z)&1]
            print(f"  thr={thr} w={ws} SAT ({dt:.2f}s): G_out(lanes 0..3)={ob}, c4={c4:+.4f}, pred_5r={c4/(2**(2*ws)):+.6f}", flush=True)
            if abs(c4) >= 0.01:
                run_live(f"sha3_5r_dig_t{int(thr*100)}", 0, 5, A0_s3, kvs_s3, go, 26)
            break
        elif st == "TO": break
    else:
        print(f"  thr={thr}: UNSAT <= 5", flush=True)

# 2. REAL FIXED-IV 6-ROUND (50.0%!!) TurboSHAKE128 (lanes 0..20)
print("\n=== TEST 2: REAL 6-ROUND (50.0%!!) TurboSHAKE128 (lanes 0..20) ===", flush=True)
for thr in (0.50, 0.25, 0.125):
    dm = mask_from_thr(thr)
    for w in range(2, 9):
        st, dt, sol = solve_lat_from_det(dm, 2, set(range(21)), w, tmax=12)
        if sol:
            gi, go, ws = sol
            c4 = eval_G_in_on_A4(gi, A0_ts, kvs_ts, 12)
            ob = [(x+5*y, z) for y in range(5) for x in range(5) for z in range(64) if (go[x][y]>>z)&1]
            print(f"  thr={thr} w={ws} SAT ({dt:.2f}s): |G_out|={len(ob)} bits={ob}, c4={c4:+.4f}, pred_6r={c4/(2**(2*ws)):+.7f}", flush=True)
            if abs(c4) >= 0.01 and ws <= 6:
                run_live(f"ts_6r_t{int(thr*100)}_w{ws}", 12, 6, A0_ts, kvs_ts, go, 28)
            break
        elif st == "TO":
            print(f"  thr={thr} w={w}: TO", flush=True); break
    else:
        print(f"  thr={thr}: UNSAT <= 8", flush=True)
