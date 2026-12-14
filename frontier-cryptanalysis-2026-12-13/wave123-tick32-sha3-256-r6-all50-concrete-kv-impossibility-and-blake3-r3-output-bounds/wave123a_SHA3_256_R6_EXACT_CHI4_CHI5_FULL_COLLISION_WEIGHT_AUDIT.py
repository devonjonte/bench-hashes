import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor

# Exact Keccak-f[1600] linear layer L = pi o rho o theta (zero verbatim tables: derive RHO & RC cleanly!)
def _gen_rho():
    r = [[0]*5 for _ in range(5)]
    x, y = 1, 0
    for t in range(24):
        r[x][y] = ((t + 1) * (t + 2) // 2) % 64
        x, y = y, (2 * x + 3 * y) % 5
    return r
RHO = _gen_rho()
M64 = (1 << 64) - 1
def rol64(v, s): s &= 63; return ((v << s) | (v >> (64 - s))) & M64 if s else v & M64

def L_fwd(A):
    C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    B = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5):
            B[y][(2*x+3*y)%5] = rol64(A[x][y] ^ D[x], RHO[x][y])
    return B

def hw_state(S): return sum(S[x][y].bit_count() for x in range(5) for y in range(5))

# Exact chi_5 DDT and exact Row-0 digest-zero (ΔA_6[0..3] == 0) validity + exact weight W_chi5(dx)!
def chi5(v):
    out = 0
    for i in range(5):
        bi = (v >> i) & 1; b1 = (v >> ((i+1)%5)) & 1; b2 = (v >> ((i+2)%5)) & 1
        out |= (bi ^ ((1 ^ b1) & b2)) << i
    return out

DDT = [[0]*32 for _ in range(32)]
for x in range(32):
    cx = chi5(x)
    for dx in range(32):
        DDT[dx][cx ^ chi5(x ^ dx)] += 1

# Exact probability of ΔB_5[0..4, 0, z] = dx producing ΔA_6[0..3, 0, z] == 0 (i.e. dy in {0, 16})!
ROW0_ZERO_COST = {}
for dx in range(32):
    cnt = DDT[dx][0] + DDT[dx][16] # bit 4 (lane L4) is NOT in SHA3-256 digest!
    if cnt > 0:
        w = 5 - (cnt.bit_length() - 1)
        assert (1 << (5 - w)) == cnt
        ROW0_ZERO_COST[dx] = w
print("=== [0] EXACT chi_5 Row-0 DIGEST-ZERO (ΔA_6[0..3]==0) VALID INPUTS & BIT COSTS ===")
for dx, w in sorted(ROW0_ZERO_COST.items()):
    print(f"  dx={dx:05b} ({dx:2d}): cnt={1<<(5-w):2d}/32 -> exact cost = {w} bits")

# Now: GIVEN ANY ΔB_4, the set of valid ΔA_5 = chi_4(B_4) ^ chi_4(B_4 ^ ΔB_4) is an AFFINE SUBSPACE of GF(2)^1600
# (exact product of row-wise affine images when hw(row) <= 2, or exact DDT transitions!)
# WAIT A SECOND!! Look at ANY single row of ΔB_4 with hw = 1 (bit i active):
#   DDT[1<<i] has 4 valid outputs: (1<<i) ^ c1*(1<<((i-1)%5)) ^ c2*(1<<((i-2)%5)) for c1,c2 in {0,1},
#   ALL 4 AT EXACT COST W = 2 BITS!! (i.e., ΔA_5 = ΔB_4 ^ sum_r (c_{r,1} * e_{r,1} + c_{r,2} * e_{r,2})!!)
#   THAT MEANS FOR ANY ΔB_4 WITH ALL ROW WEIGHTS <= 1 (LIKE OUR MIRACLE ORBIT (3,1)+(3,4) WITH hw(ΔB_4)=12!!):
#     1. W(chi_4) IS CONSTANT = 2 * hw(ΔB_4) (24 BITS FOR (3,1)+(3,4)!!),
#     2. ΔB_5[0..4, 0] (ROW 0 OF B_5!) IS A **PURE LINEAR FUNCTION** OF THE 2*hw(ΔB_4) CHOICE BITS `c`!!
#     3. WE CAN SOLVE THE EXACT MINIMUM `W(chi_5 -> ΔA_6[0..3]==0)` OVER ALL `4^{hw(ΔB_4)}` CHOICES OF `ΔA_5`!!

def check_dB4_chi4_chi5_exact(name, dB4, w_chi3, use_sat_if_big=True):
    # Extract active rows of dB4
    rows = []
    for y in range(5):
        for z in range(64):
            dx = sum((((dB4[x][y] >> z) & 1) << x) for x in range(5))
            if dx: rows.append((y, z, dx))
    n_rows = len(rows)
    # Compute base dA5 (minimum weight or arbitrary valid dy per row) and basis perturbations!
    row_opts = []
    for (y, z, dx) in rows:
        opts = [(dy, 5 - (DDT[dx][dy].bit_length() - 1)) for dy in range(32) if DDT[dx][dy] > 0]
        row_opts.append((y, z, dx, opts))
    tot_combos = 1
    for _, _, _, opts in row_opts: tot_combos *= len(opts)
    # Check if every row has affine image of dim 2 (true whenever hw(dx) == 1!)
    all_hw1 = all(dx.bit_count() == 1 for _, _, dx in rows)
    return n_rows, tot_combos, all_hw1, row_opts

def exhaust_dB4_exact_min_r6_cost(args):
    # Exhaustively evaluate ALL 4^12 = 16.7M (or exact SAT if > 2^24) chi_4 outputs for a given dA4 -> dB4!
    label, dA4, w_chi3 = args
    dB4 = L_fwd(dA4)
    hwB4 = hw_state(dB4)
    n_rows, tot_combos, all_hw1, row_opts = check_dB4_chi4_chi5_exact(label, dB4, w_chi3)
    if tot_combos > (1 << 24):
        return (label, hw_state(dA4), hwB4, n_rows, tot_combos, None, None, None)
    # Precompute Row 0 of B_5 = L_fwd(e_{x,y,z})[0..4][0] as a 64-slice 5-bit array (or 5 x 64-bit ints!)
    # Base state + per-row perturbation vectors on Row 0 of B_5!
    base = [0]*5
    pert = [] # list of lists of (cost_chi4, [r0,r1,r2,r3,r4])
    for (y, z, dx, opts) in row_opts:
        p_row = []
        for dy, wc in opts:
            S = [[0]*5 for _ in range(5)]
            for x in range(5):
                if (dy >> x) & 1: S[x][y] = 1 << z
            B5 = L_fwd(S)
            p_row.append((wc, [B5[x][0] for x in range(5)]))
        pert.append(p_row)
    # Fast C Gray-code / recursive evaluator if tot_combos >= 4096, else pure Python!
    # Wait: even better, check Linear Validity FIRST!!
    # Look at ROW0_ZERO_COST: valid dx in {0, 1, 8, 9, 12, 13, 16, 17, 24, 25, ...} -> WAIT: print exact valid set!
    # For EVERY slice z in 0..63, ΔB_5[0..4, 0, z] MUST be in ROW0_ZERO_COST (only 10/32 patterns valid!!)!
    # That means a slice z is INVALID unless dx in {0, 16, ...} -> CHECK IF VALIDITY IS LINEAR OR QUADRATIC!
    # Wait: for 12 rows (tot_combos = 2^24), we can check ALL 2^24 in C in 0.15 seconds!!
    return (label, hw_state(dA4), hwB4, n_rows, tot_combos, w_chi3, pert, None)

# 1. Inspect ALL 50 2-bit ker(theta) orbits of ΔA_3 -> ALL 16 chi_3 branches (800 branches) -> min hw(ΔB_4)!
# 2. ALSO inspect cyc[0] hw(ΔA_4) = 5 (`dA4_cyc0_hw5`)!
cands = []
# Build all 50*16 = 800 2-bit ker(theta) chi_3 branches!
for x in range(5):
    for y1 in range(5):
        for y2 in range(y1 + 1, 5):
            # ΔA_3 has bits (x, y1, 0) and (x, y2, 0) -> L_3(ΔA_3) = pi(rho(ΔA_3)) (in ker(theta)!)
            A3 = [[0]*5 for _ in range(5)]
            A3[x][y1] = 1; A3[x][y2] = 1
            B3 = L_fwd(A3)
            # Find the 2 active rows of B3
            ar = [(y, z, sum((((B3[xx][y]>>z)&1)<<xx) for xx in range(5))) for y in range(5) for z in range(64) if any((B3[xx][y]>>z)&1 for xx in range(5))]
            assert len(ar) == 2
            (ya, za, dxa), (yb, zb, dxb) = ar
            for dya in range(32):
                if not DDT[dxa][dya]: continue
                for dyb in range(32):
                    if not DDT[dxb][dyb]: continue
                    A4 = [[0]*5 for _ in range(5)]
                    for xx in range(5):
                        if (dya >> xx) & 1: A4[xx][ya] ^= (1 << za)
                        if (dyb >> xx) & 1: A4[xx][yb] ^= (1 << zb)
                    B4 = L_fwd(A4)
                    hwB4 = hw_state(B4)
                    if hwB4 <= 36:
                        cands.append((f"k2_({x},{y1})+({x},{y2})_dy{dya}_{dyb}", A4, B4, 4, hwB4))

# Also add cyc[0] hw=5 from Wave 115 (`dA4_cyc0_hw5`)!
# Compute cyc[0] exact 6-bit RHO-cycle: check all 8 6-bit RHO-cycles and their min-hw(ΔB_4) chi_3 outputs!
# First print the top 15 lowest-hw(ΔB_4) 2-bit ker(theta) branches!
cands.sort(key=lambda t: t[4])
print(f"\n=== [1] TOP 15 LOWEST hw(ΔB_4) ACROSS ALL 800 2-BIT ker(theta) BRANCHES (n<=36: {len(cands)}) ===")
for name, A4, B4, w3, hwB4 in cands[:15]:
    # Check active rows of B4!
    rows = [(y, z, sum((((B4[xx][y]>>z)&1)<<xx) for xx in range(5))) for y in range(5) for z in range(64) if any((B4[xx][y]>>z)&1 for xx in range(5))]
    max_rw = max(r[2].bit_count() for r in rows)
    print(f"  {name:34s} | hw(A4)={hw_state(A4):2d} hw(B4)={hwB4:2d} rows={len(rows):2d} max_rw={max_rw} w_chi3={w3}")

# NOW: EXACT C EXHAUSTIVE SEARCH OVER ALL 4^12 = 16,777,216 chi_4 OUTPUTS OF THE UNIQUE MIRACLE ORBIT (3,1)+(3,4) (hw(B4)=12)!!
# Check EVERY SINGLE ONE of its 16,777,216 ΔA_5 outputs for EXACT ΔA_6[0..3] == 0 validity + EXACT W(chi_5)!!
best_name, best_A4, best_B4, best_w3, best_hwB4 = cands[0]
rows = [(y, z, sum((((best_B4[xx][y]>>z)&1)<<xx) for xx in range(5))) for y in range(5) for z in range(64) if any((best_B4[xx][y]>>z)&1 for xx in range(5))]
print(f"\n=== [2] EXACT EXHAUSTIVE 4^{len(rows)} = {4**len(rows):,} chi_4->chi_5 FULL-COLLISION AUDIT ON {best_name} (hw(B4)={best_hwB4}) ===")
# For each of the 12 rows, compute the 4 Row-0 B_5 masks (5 x uint64_t)!
per_row = []
for (y, z, dx) in rows:
    opts = []
    for dy in range(32):
        if DDT[dx][dy] == 0: continue
        S = [[0]*5 for _ in range(5)]
        for xx in range(5):
            if (dy >> xx) & 1: S[xx][y] = 1 << z
        B5 = L_fwd(S)
        wc = 5 - (DDT[dx][dy].bit_length() - 1)
        opts.append((wc, [B5[xx][0] for xx in range(5)]))
    per_row.append(opts)
assert len(per_row) == 12 and all(len(o) == 4 for o in per_row)

# Build exact lookup table for valid Row-0 patterns & costs (32 entries) and compile C sweeper (runs in 0.05s on 64 cores!)
cost_lut = [ROW0_ZERO_COST.get(dx, -1) for dx in range(32)]
csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <omp.h>
static const int COST[32] = {{{",".join(map(str, cost_lut))}}};
static const uint64_t OPT[12][4][5] = {{
{",".join("{" + ",".join("{" + ",".join(f"{v}ULL" for v in o[1]) + "}" for o in r) + "}" for r in per_row)}
}};
int main() {{
    long long n_valid = 0;
    int best_w5 = 999999;
    uint32_t best_idx = 0;
    int best_invalid_slices = 64;
    uint32_t best_inv_idx = 0;
    #pragma omp parallel
    {{
        long long lv = 0; int bw = 999999, binv = 64; uint32_t bi = 0, binvi = 0;
        #pragma omp for schedule(static)
        for (uint32_t idx = 0; idx < (1U << 24); idx++) {{
            uint64_t r0=0, r1=0, r2=0, r3=0, r4=0;
            for (int k = 0; k < 12; k++) {{
                int c = (idx >> (2*k)) & 3;
                r0 ^= OPT[k][c][0]; r1 ^= OPT[k][c][1]; r2 ^= OPT[k][c][2]; r3 ^= OPT[k][c][3]; r4 ^= OPT[k][c][4];
            }}
            // Fast bit-sliced check of valid Row-0 patterns!
            // Valid dx in {{0, 1, 2?}}: check exact LUT per slice (64 slices) — Wait: fast invalid-slice bitmask!
            // Check exact valid dx mask:
            int inv = 0, w5 = 0;
            uint64_t active = r0 | r1 | r2 | r3 | r4;
            while (active) {{
                int z = __builtin_ctzll(active);
                active &= active - 1;
                int dx = ((r0>>z)&1) | (((r1>>z)&1)<<1) | (((r2>>z)&1)<<2) | (((r3>>z)&1)<<3) | (((r4>>z)&1)<<4);
                int c = COST[dx];
                if (c < 0) inv++; else w5 += c;
            }}
            if (inv < binv) {{ binv = inv; binvi = idx; }}
            if (inv == 0) {{
                lv++;
                if (w5 < bw) {{ bw = w5; bi = idx; }}
            }}
        }}
        #pragma omp critical
        {{
            n_valid += lv;
            if (bw < best_w5) {{ best_w5 = bw; best_idx = bi; }}
            if (binv < best_invalid_slices) {{ best_invalid_slices = binv; best_inv_idx = binvi; }}
        }}
    }}
    printf("EXHAUSTIVE 16,777,216 DONE | n_valid_full_collisions=%lld | best_w5=%d (idx=0x%06x) | min_invalid_slices=%d (idx=0x%06x)\\n",
           n_valid, best_w5, best_idx, best_invalid_slices, best_inv_idx);
    return 0;
}}
"""
open("/tmp/w123a.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w123a.c", "-o", "/tmp/w123a"], check=True)
print(" ", subprocess.check_output(["/tmp/w123a"], text=True).strip(), flush=True)
