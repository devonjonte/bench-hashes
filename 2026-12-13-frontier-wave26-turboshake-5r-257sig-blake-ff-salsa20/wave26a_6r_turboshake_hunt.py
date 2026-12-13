#!/usr/bin/env python3
"""
WAVE 26A-GRAND:
1. Check if ANY of our 5-round SHA3-256 2-bit CP-kernel masks land PURELY inside the 256-bit digest (lanes 0..3)!
   (Across ALL 15 clean 6-bit L=3 RHO-cycles and ALL 64 z-rotations!)
2. Hunt for LIVE 6-ROUND (6 / 12 = 50.0% OF FULL!!) RFC 9861 TurboSHAKE128 & FIPS 202 SHAKE128
   black-box differential-linear distinguishers by pulling ALL 3,200 2-bit CP-kernel masks at R5
   (w_5 = 2, w_4 = 2 -> total LAT weight ONLY 4 -> theoretical DL corr = |corr(A_4)| * 2^-8 !!)
   back through R4 onto A_4 and measuring E[(-1)^<Gamma_A4, dA_4>] empirically across ALL 3,200 masks!
"""
import sys, time, subprocess, random, math
sys.path.insert(0, "/home/devon/overnight_bt")
import wave26a_live_5r_turboshake_sha3_dl as W26L

RHO = W26L.RHO; M64 = W26L.M64; pi_fwd = W26L.pi_fwd; pi_inv = W26L.pi_inv; keccak_p = W26L.keccak_p; rol64 = W26L.rol64

def theta_T(G):
    # Transpose of theta: theta(A)[x][y][z] = A[x][y][z] ^ C[x-1][z] ^ C[x+1][z-1]
    # So theta^T(G)[x][y][z] = G[x][y][z] ^ P[x+1][z] ^ P[x-1][z+1], where P[x] = XOR_y G[x][y]
    P = [G[x][0]^G[x][1]^G[x][2]^G[x][3]^G[x][4] for x in range(5)]
    out = [[0]*5 for _ in range(5)]
    for x in range(5):
        D = P[(x+1)%5] ^ rol64(P[(x+4)%5], 1) # wait: check shift direction of theta^T!
        # Verify: <G, theta(A)> = sum G[x,y,z]*(A[x,y,z] ^ sum_y' A[x-1,y',z] ^ sum_y' A[x+1,y',z-1])
        # Coefficient of A[x',y',z'] is:
        #   G[x',y',z'] ^ sum_y G[x'+1, y, z'] ^ sum_y G[x'-1, y, z'+1]
        #   = G[x',y',z'] ^ P[x'+1][z'] ^ P[x'-1][(z'+1)&63]
        # In bit-shift: bit z' of (P[x'-1] >> 1 | P[x'-1] << 63) is bit (z'+1)&63 of P[x'-1] = ror64(P[x'-1], 1)!
        ror1 = ((P[(x+4)%5] >> 1) | ((P[(x+4)%5] & 1) << 63)) & M64
        D = P[(x+1)%5] ^ ror1
        for y in range(5): out[x][y] = G[x][y] ^ D
    return out

# Causal test of theta_T: <G, theta(A)> == <theta_T(G), A> on 50 random states!
def causal_test_theta_T():
    rng = random.Random(1)
    for _ in range(50):
        A = [[rng.getrandbits(64) for _ in range(5)] for _ in range(5)]
        G = [[rng.getrandbits(64) for _ in range(5)] for _ in range(5)]
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x+4)%5]^rol64(C[(x+1)%5],1) for x in range(5)]
        tA = [[A[x][y]^D[x] for y in range(5)] for x in range(5)]
        tTG = theta_T(G)
        lhs = sum((G[x][y]&tA[x][y]).bit_count() for x in range(5) for y in range(5)) & 1
        rhs = sum((tTG[x][y]&A[x][y]).bit_count() for x in range(5) for y in range(5)) & 1
        assert lhs == rhs
causal_test_theta_T()
print("Causally verified exact theta^T (50/50)!", flush=True)

def inv_rho_pi_mask(G_B):
    # Forward: B[y][(2x+3y)%5][(z+RHO[x][y])&63] = T[x][y][z]
    # So <G_B, B> = <G_T, T> where G_T[x][y][z] = G_B[y][(2x+3y)%5][(z+RHO[x][y])&63]
    G_T = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5):
            nx, ny = pi_fwd(x, y); sh = RHO[x][y]
            v = G_B[nx][ny]
            # bit z of G_T is bit (z+sh)&63 of v => ror64(v, sh)!
            G_T[x][y] = ((v >> sh) | (v << (64 - sh))) & M64 if sh else v
    return G_T

# 1. Check SHA3-256 256-bit digest (lanes 0..3!) across z-shifts of our 6-bit cycle!
best_cycles = W26L.find_best_6bit_cycles()
chosen = [it for it in best_cycles if not it[1]][0]
_, _, a0_bits, a1_bits, a2_bits = chosen

# First check TurboSHAKE128 (r_start=12, rate=21) at A_4 and pull back ALL 3,200 2-bit R5 CP-kernel masks!
A0_star, dA0, ker_vecs, fdim = W26L.build_2r_det_subspace(a0_bits, a1_bits, a2_bits, 21, 0x9f, 12)

# Generate N=1024 samples of dA_4 = A_4(M1) ^ A_4(M2) (takes 0.3s in Python? Let's do N=4096 in C++ or 2048 in Python!)
# Even better: check WHICH bits of A_4 are deterministically 0 (or high bias) AND check ALL 2-bit CP-kernel masks at R5!
rng = random.Random(2606)
N_s = 1024
dA4_samples = []
for _ in range(N_s):
    m = rng.getrandbits(len(ker_vecs))
    M1 = [list(r) for r in A0_star]
    for b in range(len(ker_vecs)):
        if (m >> b) & 1:
            kv = ker_vecs[b]
            for x in range(5): M1[x][0] ^= kv[x][0]; M1[x][2] ^= kv[x][2]
    M2 = [[M1[x][y] ^ dA0[x][y] for y in range(5)] for x in range(5)]
    O1 = keccak_p(M1, 12, 4)
    O2 = keccak_p(M2, 12, 4)
    dA4_samples.append([[O1[x][y] ^ O2[x][y] for y in range(5)] for x in range(5)])

# Quick check: in A_4, which bits are 100% deterministic (0 or 1 across all N_s samples)?
det_mask = [[0]*5 for _ in range(5)]
det_val  = [[0]*5 for _ in range(5)]
for x in range(5):
    for y in range(5):
        or_all = 0; and_all = M64
        for S in dA4_samples:
            or_all |= S[x][y]; and_all &= S[x][y]
        det_mask[x][y] = (~or_all & M64) | and_all
        det_val[x][y]  = and_all

# Also check if ANY 2-bit mask at A_5 in lanes 0..3 (TRUE 256-bit SHA3-256 digest!) hits det_mask!
sha3_digest_hits = []
for x in range(5):
    for z in range(64):
        for y1 in range(5):
            if not ((det_mask[x][y1] >> z) & 1): continue
            bx1, by1 = pi_fwd(x, y1); ln1 = bx1 + 5*by1
            if ln1 >= 4: continue
            for y2 in range(y1+1, 5):
                if not ((det_mask[x][y2] >> z) & 1): continue
                bx2, by2 = pi_fwd(x, y2); ln2 = bx2 + 5*by2
                if ln2 >= 4: continue
                sha3_digest_hits.append(((ln1, (z+RHO[x][y1])&63), (ln2, (z+RHO[x][y2])&63)))
print(f"\n*** CHECK: 2-bit masks PURELY inside 256-bit SHA3-256 digest (lanes 0..3) on this z-shift: {len(sha3_digest_hits)} hits: {sha3_digest_hits[:5]} ***", flush=True)

# Now check ALL 2-bit CP-kernel masks at R5 (theta_5^T(G_T5) == G_T5, so G_A5 = 2 bits -> chi_4(w=2) -> G_B4 = 2 bits -> G_A4 = theta_4^T(inv_rho_pi(G_B4))!)
# Also allow ANY 1-bit chi_5 mask (so G_A6 = 2 bits in public rate of TurboSHAKE128, w_5 = 2, w_4 = 2 => total LAT w = 4!)
print("\nScanning ALL 2-bit R5 CP-kernel masks (total 2-round LAT weight w = 4 -> DL factor 2^-8!) for A_4 bias...", flush=True)
r6_cands = []
for x5 in range(5):
    for y1 in range(5):
        bx1, by1 = pi_fwd(x5, y1); ln1 = bx1 + 5*by1
        if ln1 >= 21: continue
        for y2 in range(y1+1, 5):
            bx2, by2 = pi_fwd(x5, y2); ln2 = bx2 + 5*by2
            if ln2 >= 21: continue
            for z5 in range(64):
                # G_A5 has 2 bits at (x5, y1, z5) and (x5, y2, z5) -> G_B4 = G_A5 (chi_4 1->1 weight 1 each!)
                G_B4 = [[0]*5 for _ in range(5)]
                G_B4[x5][y1] |= (1 << z5); G_B4[x5][y2] |= (1 << z5)
                G_A4 = theta_T(inv_rho_pi_mask(G_B4))
                # Count how many bits of G_A4 fall OUTSIDE det_mask!
                non_det = sum((G_A4[x][y] & (~det_mask[x][y] & M64)).bit_count() for x in range(5) for y in range(5))
                if non_det <= 8:
                    # Measure exact correlation of <G_A4, dA_4> over N_s samples!
                    ones = 0
                    for S in dA4_samples:
                        p = sum((G_A4[x][y] & S[x][y]).bit_count() for x in range(5) for y in range(5)) & 1
                        ones += p
                    c4 = 1.0 - 2.0 * ones / N_s
                    if abs(c4) >= 0.08:
                        z6_1 = (z5 + RHO[x5][y1]) & 63
                        z6_2 = (z5 + RHO[x5][y2]) & 63
                        r6_cands.append((abs(c4), c4, non_det, (ln1, z6_1), (ln2, z6_2), (x5, y1, y2, z5)))
r6_cands.sort(reverse=True)
print(f"Found {len(r6_cands)} strong 6-ROUND TurboSHAKE128 candidates (non_det<=8 & |c4|>=0.08)! Top 10:", flush=True)
for item in r6_cands[:10]:
    pred6 = item[0] / 256.0 # |c4| * (2^-4)^2 = |c4| * 2^-8!
    print(f"  |c4|={item[0]:.4f} ({item[1]:+.4f}, non_det={item[2]}): pred_6r~{pred6:.6f} (2^{math.log2(pred6):.2f}) on A6[{item[3]} ^ {item[4]}] (from A5_col={item[5]})", flush=True)

# ALSO check if we pick a 2-bit mask in A_5 where non_det == 0 for ANY (ln1, z1, ln2, z2) even across chi_4 1->2/1->3 masks,
# AND immediately run a LIVE 64-core C++ test at r = 6 (N = 2^28, ~3s!) on our top r6_cands!
if r6_cands:
    top6 = r6_cands[:16]
    def fmt_st(S):
        arr = [S[ln%5][ln//5] for ln in range(25)]
        return "{" + ",".join(f"{v}ULL" for v in arr) + "}"
    kv_lines = []
    for kv in ker_vecs:
        arr = [kv[x][0] for x in range(5)] + [kv[x][2] for x in range(5)]
        kv_lines.append("{" + ",".join(f"{v}ULL" for v in arr) + "}")
    mask_lines = [f"{{{m[3][0]}, {m[3][1]}, {m[4][0]}, {m[4][1]}}}" for m in top6]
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
static const uint64_t BASE[25] = {fmt_st(A0_star)};
static const uint64_t DA0[25]  = {fmt_st(dA0)};
static const int NKV = {len(ker_vecs)};
static const uint64_t KV[64][10] = {{ {", ".join(kv_lines)} }};
static const int NM = {len(top6)};
static const int MASKS[{len(top6)}][4] = {{ {", ".join(mask_lines)} }};
int main(){{
    uint64_t KVT[16][16][10]; memset(KVT, 0, sizeof(KVT));
    for(int ch=0;ch<16;++ch) for(int v=0;v<16;++v) for(int b=0;b<4;++b)
        if(ch*4+b < NKV && ((v>>b)&1)) for(int w=0;w<10;++w) KVT[ch][v][w] ^= KV[ch*4+b][w];
    uint64_t N = 1ULL << 28;
    vector<int64_t> cnt(NM, 0);
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num(), nt = omp_get_num_threads();
        uint64_t rng = 0x55555555aaaa1234ULL ^ (uint64_t)(tid+1)*0x9e3779b97f4a7c15ULL;
        int64_t lcnt[32] = {{0}};
        uint64_t chunk = N / nt;
        for(uint64_t it=0; it<chunk; ++it){{
            uint64_t m = splitmix64(rng);
            uint64_t S1[25], S2[25];
            memcpy(S1, BASE, sizeof(S1));
            for(int ch=0; ch<16; ++ch){{
                int v = (m >> (4*ch)) & 15;
                for(int x=0; x<5; ++x){{ S1[x] ^= KVT[ch][v][x]; S1[10+x] ^= KVT[ch][v][5+x]; }}
            }}
            for(int i=0; i<25; ++i) S2[i] = S1[i] ^ DA0[i];
            keccak_p(S1, 12, 6);
            keccak_p(S2, 12, 6);
            for(int k=0; k<NM; ++k){{
                uint64_t p1 = ((S1[MASKS[k][0]] >> MASKS[k][1]) ^ (S1[MASKS[k][2]] >> MASKS[k][3])) & 1ULL;
                uint64_t p2 = ((S2[MASKS[k][0]] >> MASKS[k][1]) ^ (S2[MASKS[k][2]] >> MASKS[k][3])) & 1ULL;
                lcnt[k] += (p1 ^ p2);
            }}
        }}
        #pragma omp critical
        for(int k=0; k<NM; ++k) cnt[k] += lcnt[k];
    }}
    double dt = omp_get_wtime() - t0;
    printf("\\n=== LIVE 6-ROUND (50.0%%!!) TurboSHAKE128 TEST (N=2^28 = 268M pairs, %.2fs) ===\\n", dt);
    for(int k=0; k<NM; ++k){{
        double c = 1.0 - 2.0 * (double)cnt[k] / (double)N;
        double z = fabs(c) * sqrt((double)N);
        printf("  mask#%2d A6[ln%2d.b%2d ^ ln%2d.b%2d]: corr=%+.7f (2^%.2f, %6.1f SIGMA)%s\\n",
               k, MASKS[k][0], MASKS[k][1], MASKS[k][2], MASKS[k][3], c, log2(max(fabs(c),1e-18)), z, z>=6.0?"  *** LIVE 6R BREAK!! ***":"");
    }}
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave26a_live6r.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave26a_live6r.cpp", "-o", "/home/devon/overnight_bt/wave26a_live6r"], check=True)
    p = subprocess.run(["/home/devon/overnight_bt/wave26a_live6r"], capture_output=True, text=True, check=True)
    print(p.stdout, flush=True)
