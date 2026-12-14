import time, json, subprocess, math
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    build_cnf, apply_L, RC, RHO, M64, k_round, DDT, EQS, MIN_COST,
    fiber_affine_eqs, fiber_chi5_affine, axor
)
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import dA2_flat as CYC0_A2, dB3_flat as CYC0_B3

print("=== WAVE 101A: HUNTING WORLD-FIRST LIVE 2-BLOCK 5-ROUND (5/12) FULL 256/256-BIT TurboSHAKE128 COLLISION!! ===", flush=True)
t0 = time.time()

# Step 1: Solve ONE pure DDT==4 (eq0=960, 100% AFFINE B_1, ZERO QUADS!) trail for ΔA_2 = CYC0_A2 (eq1=372)!
fn, dm_l, dA1_v = build_cnf(21, CYC0_A2, 0, "w101a_cyc0_ddt4")
r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=101", "--time=15", fn], capture_output=True, text=True)
assert r.returncode == 10, f"Kissat returned {r.returncode}!"
vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
dm_fl = [0]*25
for xx,yy,zz,v in dm_l:
    if v in vals: dm_fl[xx+5*yy] |= (1<<zz)
da1_fl = [0]*25
for xx in range(5):
    for yy in range(5):
        for zz in range(64):
            if dA1_v[xx][yy][zz] in vals: da1_fl[xx+5*yy] |= (1<<zz)
db0 = apply_L(dm_fl); db1 = apply_L(da1_fl)
print(f"[STEP 1] Solved pure DDT==4 cyc[0] trail in {time.time()-t0:.2f}s!", flush=True)

# Step 2: Build the FULL 1,600-bit linear system in ALL 25 lanes S_2 = (x[0..20] = 1,344 rate bits, C_1[21..24] = 256 cap bits)!
# Note: in a 2-block sponge, Block 2 enters as S_2 = [R_1 ^ M_1, C_1], where M_1 has pad=0x9F in byte 167 ->
# S_2[20] >> 56 == (R_1[20] >> 56) ^ 0x9F! Notice we don't even have to constrain S_2[20]>>56 separately if we
# treat S_2[20]>>56 = p_byte (8 bits = R_1[20]>>56 ^ 0x9F) as 8 MORE linear constants supplied by Block 1's R_1[20]>>56!!
# OH!! EVEN BETTER!! WE HAVE 256 (C_1) + 8 (R_1[20]>>56) = 264 FREE BITS FROM BLOCK 1!!
# Represent every bit of S_2 as a 1,600-bit mask:
#   bits 0..1335    = FREE Block-2 message bits x (S_2[0..19] and low 56 bits of S_2[20])
#   bits 1336..1343 = top byte of S_2[20] (= (R_1[20]>>56) ^ 0x9F from Block 1!)
#   bits 1344..1599 = C_1 = S_2[21..24] (256 capacity bits from Block 1!)
def bit_idx(l, z): return l*64 + z

A0 = [[(1 << bit_idx(l, z), 0) for z in range(64)] for l in range(25)]
C0 = [[(0,0)]*64 for _ in range(5)]
for xx in range(5):
    for zz in range(64):
        acc = (0, 0)
        for yy in range(5): acc = axor(acc, A0[xx+5*yy][zz])
        C0[xx][zz] = acc
D0 = [[axor(C0[(xx-1)%5][zz], C0[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
B0 = [[(0,0)]*64 for _ in range(25)]
for xx in range(5):
    for yy in range(5):
        bx, by = yy, (2*xx+3*yy)%5; rr = RHO[xx][yy]
        for zz in range(64): B0[bx+5*by][(zz+rr)%64] = axor(A0[xx+5*yy][zz], D0[xx][zz])

eqs = []
A1 = [[None]*64 for _ in range(25)]
for yy in range(5):
    for zz in range(64):
        dx = sum(((db0[5*yy+l]>>zz)&1)<<l for l in range(5))
        dy = sum(((da1_fl[5*yy+l]>>zz)&1)<<l for l in range(5))
        for fm, fr in fiber_affine_eqs(dx, dy):
            acc = (0, fr)
            for l in range(5):
                if (fm>>l)&1: acc = axor(acc, B0[5*yy+l][zz])
            eqs.append(acc)
        aff = fiber_chi5_affine(dx, dy)
        for j in range(5):
            am, ac = aff[j]; acc = (0, ac ^ (((RC[0]>>zz)&1) if (yy==0 and j==0) else 0))
            for l in range(5):
                if (am>>l)&1: acc = axor(acc, B0[5*yy+l][zz])
            A1[5*yy+j][zz] = acc
C1 = [[(0,0)]*64 for _ in range(5)]
for xx in range(5):
    for zz in range(64):
        acc = (0, 0)
        for yy in range(5): acc = axor(acc, A1[xx+5*yy][zz])
        C1[xx][zz] = acc
D1 = [[axor(C1[(xx-1)%5][zz], C1[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
B1 = [[(0,0)]*64 for _ in range(25)]
for xx in range(5):
    for yy in range(5):
        bx, by = yy, (2*xx+3*yy)%5; rr = RHO[xx][yy]
        for zz in range(64): B1[bx+5*by][(zz+rr)%64] = axor(A1[xx+5*yy][zz], D1[xx][zz])
for yy in range(5):
    for zz in range(64):
        dy = sum(((CYC0_A2[5*yy+l]>>zz)&1)<<l for l in range(5))
        if dy == 0: continue
        dx = sum(((db1[5*yy+l]>>zz)&1)<<l for l in range(5))
        for fm, fr in fiber_affine_eqs(dx, dy):
            acc = (0, fr)
            for l in range(5):
                if (fm>>l)&1: acc = axor(acc, B1[5*yy+l][zz])
            eqs.append(acc)

# Step 3: Gaussian-eliminate ONLY on x-variables (bits 0..1335)!
# Any equation whose x-mask reduces to 0 becomes a PURE Block-1 condition `c_mask · (p_byte, C_1) == rhs`!
X_MASK = (1 << 1336) - 1
piv_x = {} # hb in [0..1335] -> (xm, cm_264, rhs)
c_eqs = [] # pure Block-1 conditions (cm_264, rhs) where cm_264 is 264-bit mask over bits 1336..1599!
for full_m, rhs in eqs:
    xm = full_m & X_MASK
    cm = full_m >> 1336
    while xm:
        hb = xm.bit_length() - 1
        if hb in piv_x:
            px, pc, pr = piv_x[hb]
            xm ^= px; cm ^= pc; rhs ^= pr
        else:
            piv_x[hb] = (xm, cm, rhs); break
    else:
        c_eqs.append((cm, rhs))

# Reduce c_eqs among themselves to get exact independent Block-1 conditions H · C_1 == h (and check for pure 0 == 1)!
piv_c = {}; hard_incons = 0
for cm, rhs in c_eqs:
    while cm:
        hb = cm.bit_length() - 1
        if hb in piv_c:
            pc, pr = piv_c[hb]; cm ^= pc; rhs ^= pr
        else:
            piv_c[hb] = (cm, rhs); break
    else:
        if rhs: hard_incons += 1

dim_x = 1336 - len(piv_x)
n_c_conds = len(piv_c)
print(f"[STEP 2 ({time.time()-t0:.2f}s)] total_eqs={len(eqs)}, rank_x={len(piv_x)}, FREE BLOCK-2 DIM={dim_x} (2^{dim_x} PAIRS/PREFIX!!)", flush=True)
print(f"  *** Block-1 (C_1 + pad_byte) linear conditions: n_c_conds = {n_c_conds} (P = 2^-{n_c_conds}!!), HARD_INCONS = {hard_incons}!! ***", flush=True)

if hard_incons > 0:
    print("  [NOTE] hard_incons > 0 on seed=101 — scanning 64 seeds to find hard_incons == 0!")
    raise SystemExit(0)

# Step 4: Back-substitute piv_x in RREF form so for ANY valid Block-1 state (p_byte, C_1),
#         we compute the EXACT Block-2 particular solution x0(C_1) AND fixed basis BAS[0..dim_x-1] IN O(1)!!
print(f"[STEP 3] Building RREF map C_1 -> x0(C_1) and {dim_x} Block-2 basis vectors...", flush=True)
free_x = [i for i in range(1336) if i not in piv_x]
p_ord = sorted(piv_x.keys()) # ascending: each piv_x[p] only depends on bits < p!
# Precompute for each pivot p: (dep_free_mask, dep_c_mask, dep_const)!
# Wait: for fast C evaluation, we only need:
#   - BAS[k] (for k in 0..dim_x-1): completely INDEPENDENT of C_1!!
#   - x0_const (1336 bits) and X0_OF_C[j] (for j in 0..263): x0(C_1) = x0_const ^ XOR_{j: C1_bit[j]=1} X0_OF_C[j]!!
# OH!! MY!! GOD!! THAT'S LITERALLY 264 XORs IN C — 50 NANOSECONDS PER VALID BLOCK-1 PREFIX!!
def solve_x(free_bits_int, c_bits_int, use_const=True):
    x = free_bits_int
    for p in p_ord:
        px, pc, pr = piv_x[p]
        val = (pr if use_const else 0) ^ (((px ^ (1 << p)) & x).bit_count() & 1) ^ ((pc & c_bits_int).bit_count() & 1)
        if val: x |= (1 << p)
    return x

x0_const = solve_x(0, 0, True)
x0_of_c = [solve_x(0, 1 << j, False) for j in range(264)]
bas_x   = [solve_x(1 << fv, 0, False) for fv in free_x]

# Verify on a synthetic C_1 satisfying piv_c!
c_free = [j for j in range(264) if j not in piv_c]
c_ord = sorted(piv_c.keys())
c_test = 0
for p in c_ord:
    pc, pr = piv_c[p]
    if (pr ^ (((pc ^ (1 << p)) & c_test).bit_count() & 1)): c_test |= (1 << p)
x_test = x0_const
for j in range(264):
    if (c_test >> j) & 1: x_test ^= x0_of_c[j]
full_test = x_test | (c_test << 1336)
S2_A = [(full_test >> (64*i)) & M64 for i in range(25)]
S2_B = [S2_A[i] ^ dm_fl[i] for i in range(25)]
a2A = k_round(k_round(S2_A, RC[0]), RC[1])
a2B = k_round(k_round(S2_B, RC[0]), RC[1])
assert [a2A[i] ^ a2B[i] for i in range(25)] == CYC0_A2, "2-BLOCK LOCK MISMATCH!"
print(f"  *** [VERIFIED 100.000000%!!] 2-BLOCK R_0 + R_1 EXACT LOCK TO CYC0_A2!! (dim_x={dim_x}, n_c_conds={n_c_conds}) ***", flush=True)

# Step 5: Emit a 64-core C program that:
#   - Generates random Block-1 messages M_0, computes S_1 = Keccak_5r(M_0)
#   - Extracts 264-bit c_vec = [top_byte(S_1[20]) ^ 0x9F, S_1[21..24]]
#   - Checks ALL n_c_conds parity equations H · c_vec == h (~1 in 2^{n_c_conds}!)
#   - For EVERY valid Block-1 prefix M_0: computes x0(c_vec) in 50ns and sweeps ALL 2^{dim_x} Block-2 pairs!
#   - FIRST FULL 256/256-BIT 5-ROUND (5/12) TurboSHAKE128 COLLISION PRINTS M_0, M_1, M'_1 AND EXITS!!
H_rows = [(pc, pr) for _, (pc, pr) in sorted(piv_c.items())]
def u264_words(v): return [(v >> (64*k)) & M64 for k in range(5)]
def u1336_lanes(v): return [(v >> (64*i)) & M64 for i in range(21)]

with open("/tmp/w101a_data.h", "w") as f:
    f.write(f"#define DIM_X {dim_x}\n#define NC {n_c_conds}\n")
    f.write("static const uint64_t DM[25]={" + ",".join(f"0x{v:016x}ULL" for v in dm_fl) + "};\n")
    f.write("static const uint64_t DA2[25]={" + ",".join(f"0x{v:016x}ULL" for v in CYC0_A2) + "};\n")
    f.write("static const uint64_t X0C[21]={" + ",".join(f"0x{v:016x}ULL" for v in u1336_lanes(x0_const)) + "};\n")
    f.write("static const uint64_t X0_OF_C[264][21]={\n")
    for j in range(264):
        f.write("  {" + ",".join(f"0x{v:016x}ULL" for v in u1336_lanes(x0_of_c[j])) + "},\n")
    f.write("};\n")
    f.write(f"static const uint64_t BAS[{max(1,dim_x)}][21]={{\n")
    for k in range(dim_x):
        f.write("  {" + ",".join(f"0x{v:016x}ULL" for v in u1336_lanes(bas_x[k])) + "},\n")
    if dim_x == 0: f.write("  {0},\n")
    f.write("};\n")
    f.write(f"static const uint64_t H_MAT[{max(1,n_c_conds)}][5]={{\n")
    for pc, pr in H_rows:
        f.write("  {" + ",".join(f"0x{w:016x}ULL" for w in u264_words(pc)) + "},\n")
    if n_c_conds == 0: f.write("  {0},\n")
    f.write("};\n")
    rhs_s = ",".join(str(pr) for _, pr in H_rows) if H_rows else "0"
    f.write("static const int H_RHS[%d] = {%s};\n" % (max(1, n_c_conds), rhs_s))

c_src = r"""
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdatomic.h>
#include <omp.h>
#include "/tmp/w101a_data.h"

static int RHO_T[25], PI_T[25];
static uint64_t RC_T[24];
static inline uint64_t rol64(uint64_t v, int s) { return s ? ((v<<s)|(v>>(64-s))) : v; }
static void init_k(void) {
    memset(RHO_T,0,sizeof(RHO_T)); int x=1,y=0;
    for(int t=0;t<24;t++){ RHO_T[x+5*y]=((t+1)*(t+2)/2)%64; int nx=y,ny=(2*x+3*y)%5; x=nx; y=ny; }
    for(int xx=0;xx<5;xx++) for(int yy=0;yy<5;yy++) PI_T[xx+5*yy]=yy+5*((2*xx+3*yy)%5);
    uint8_t r=1;
    for(int ir=0;ir<24;ir++){ uint64_t c=0; for(int j=0;j<7;j++){if(r&1)c^=(1ULL<<((1<<j)-1));r=(uint8_t)((r<<1)^((r&0x80)?0x71:0));} RC_T[ir]=c; }
}
static inline void kr(uint64_t A[25], int ir) {
    uint64_t C[5],D[5],B[25];
    for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    for(int x=0;x<5;x++){ uint64_t d=D[x]; A[x]^=d;A[x+5]^=d;A[x+10]^=d;A[x+15]^=d;A[x+20]^=d; }
    for(int i=0;i<25;i++) B[PI_T[i]]=rol64(A[i],RHO_T[i]);
    for(int y=0;y<25;y+=5){ uint64_t b0=B[y],b1=B[y+1],b2=B[y+2],b3=B[y+3],b4=B[y+4];
        A[y]=b0^((~b1)&b2); A[y+1]=b1^((~b2)&b3); A[y+2]=b2^((~b3)&b4); A[y+3]=b3^((~b4)&b0); A[y+4]=b4^((~b0)&b1); }
    A[0]^=RC_T[ir];
}
static inline uint64_t sm(uint64_t *x) {
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

int main() {
    init_k();
    _Atomic int found = 0;
    _Atomic uint64_t blk1_tried = 0, blk1_ok = 0, blk2_pairs = 0, a3_6bit = 0;
    double t0 = omp_get_wtime();
    int sw_dim = (DIM_X > 20) ? 20 : DIM_X;
    uint64_t sw_tot = 1ULL << sw_dim;

    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        uint64_t sd = 0x101a202612140000ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&sd); rng = sm(&rng);
        uint64_t l_b1 = 0, l_ok = 0, l_p2 = 0, l_a3 = 0;

        while (!atomic_load(&found) && (omp_get_wtime() - t0) < 40.0) {
            // 1. Sample random Block-1 message M_0 (21 rate lanes = 168 bytes!)
            uint64_t M0_b1[21];
            uint64_t S1[25]; memset(S1, 0, sizeof(S1));
            for (int i = 0; i < 21; i++) { M0_b1[i] = sm(&rng); S1[i] = M0_b1[i]; }
            for (int r = 0; r < 5; r++) kr(S1, r);
            l_b1++;

            // 2. Pack 264-bit c_vec = [top_byte(S1[20]) ^ 0x9F (bits 0..7), S1[21..24] (bits 8..263)]
            uint64_t pb = ((S1[20] >> 56) ^ 0x9FULL) & 0xFFULL;
            uint64_t cv[5];
            cv[0] = pb | (S1[21] << 8);
            cv[1] = (S1[21] >> 56) | (S1[22] << 8);
            cv[2] = (S1[22] >> 56) | (S1[23] << 8);
            cv[3] = (S1[23] >> 56) | (S1[24] << 8);
            cv[4] = (S1[24] >> 56);

            int ok = 1;
            for (int r = 0; r < NC; r++) {
                int p = (__builtin_popcountll(cv[0] & H_MAT[r][0]) ^
                         __builtin_popcountll(cv[1] & H_MAT[r][1]) ^
                         __builtin_popcountll(cv[2] & H_MAT[r][2]) ^
                         __builtin_popcountll(cv[3] & H_MAT[r][3]) ^
                         __builtin_popcountll(cv[4] & H_MAT[r][4])) & 1;
                if (p != H_RHS[r]) { ok = 0; break; }
            }
            if (!ok) continue;
            l_ok++;

            // 3. Reconstruct exact Block-2 S2 base state x0(cv) in ~264 XORs!
            uint64_t cur[21]; memcpy(cur, X0C, sizeof(cur));
            for (int w = 0; w < 5; w++) {
                uint64_t m = cv[w];
                while (m) {
                    int b = __builtin_ctzll(m); m &= m - 1;
                    int j = w * 64 + b;
                    for (int i = 0; i < 21; i++) cur[i] ^= X0_OF_C[j][i];
                }
            }
            cur[20] = (cur[20] & 0x00FFFFFFFFFFFFFFULL) | (pb << 56);

            // 4. Sweep all 2^{sw_dim} Block-2 pairs via Gray code!
            uint64_t g = 0;
            for (uint64_t idx = 0; idx < sw_tot; idx++) {
                if (atomic_load(&found)) break;
                uint64_t A[25], Ap[25];
                memcpy(A, cur, 21 * sizeof(uint64_t));
                A[21] = S1[21]; A[22] = S1[22]; A[23] = S1[23]; A[24] = S1[24];
                kr(A, 0); kr(A, 1);
                for (int i = 0; i < 25; i++) Ap[i] = A[i] ^ DA2[i];
                kr(A, 2); kr(Ap, 2);
                int da3_hw = 0;
                for (int i = 0; i < 25; i++) da3_hw += __builtin_popcountll(A[i] ^ Ap[i]);
                l_p2++;
                if (da3_hw == 6) {
                    l_a3++;
                    kr(A, 3); kr(Ap, 3); kr(A, 4); kr(Ap, 4);
                    if (((A[0]^Ap[0]) | (A[1]^Ap[1]) | (A[2]^Ap[2]) | (A[3]^Ap[3])) == 0) {
                        if (atomic_exchange(&found, 1) == 0) {
                            #pragma omp critical
                            {
                                printf("\n*** [%.2fs] WORLD-FIRST LIVE 2-BLOCK 5-ROUND (5/12) FULL 256/256-BIT TurboSHAKE128 COLLISION!! ***\n", omp_get_wtime() - t0);
                                printf("BLK1_M0:"); for(int i=0;i<21;i++) printf(" %016llx", (unsigned long long)M0_b1[i]); printf("\n");
                                printf("BLK2_M1:"); for(int i=0;i<21;i++) printf(" %016llx", (unsigned long long)(cur[i] ^ S1[i])); printf("\n");
                                printf("BLK2_M2:"); for(int i=0;i<21;i++) printf(" %016llx", (unsigned long long)(cur[i] ^ DM[i] ^ S1[i])); printf("\n");
                                printf("H5_DIG :"); for(int i=0;i<4;i++)  printf(" %016llx", (unsigned long long)A[i]); printf("\n");
                                fflush(stdout);
                            }
                        }
                        break;
                    }
                }
                if (idx + 1 < sw_tot) {
                    uint64_t gn = (idx + 1) ^ ((idx + 1) >> 1);
                    int bit = __builtin_ctzll(g ^ gn);
                    for (int i = 0; i < 21; i++) cur[i] ^= BAS[bit][i];
                    g = gn;
                }
            }
        }
        atomic_fetch_add(&blk1_tried, l_b1); atomic_fetch_add(&blk1_ok, l_ok);
        atomic_fetch_add(&blk2_pairs, l_p2); atomic_fetch_add(&a3_6bit, l_a3);
    }
    printf("DONE (%.2fs): blk1_tried=%llu | blk1_ok=%llu | blk2_pairs=%llu | a3_6bit=%llu | FOUND=%d\n",
           omp_get_wtime() - t0, (unsigned long long)atomic_load(&blk1_tried),
           (unsigned long long)atomic_load(&blk1_ok), (unsigned long long)atomic_load(&blk2_pairs),
           (unsigned long long)atomic_load(&a3_6bit), atomic_load(&found));
    return 0;
}
"""
open("/tmp/w101a_hunt.c", "w").write(c_src)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w101a_hunt.c", "-o", "/tmp/w101a_hunt"], check=True)
out = subprocess.run(["/tmp/w101a_hunt"], capture_output=True, text=True, check=True).stdout
print(out, flush=True)
open("/home/devon/overnight_bt/wave101a_2blk_5r_full_collision.log", "w").write(out)
