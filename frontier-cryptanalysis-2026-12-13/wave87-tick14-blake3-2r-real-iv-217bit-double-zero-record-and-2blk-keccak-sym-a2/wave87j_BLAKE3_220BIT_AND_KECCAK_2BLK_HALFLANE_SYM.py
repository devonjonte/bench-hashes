import time, subprocess, json, re, math
from wave87a_BLAKE3_2R_DIFFLEN_R1_EXACT_FOLD_STRIKE import CNF
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m
from wave87d_2R_REAL_IV_BLAKE3_CLOSED_FORM_300M_SWEEP import connect_r0_real_iv
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import RC, RHO, M64, rol64, k_round, apply_L, apply_L_inv

# ==============================================================================
# PART A: PUSH REAL OFFICIAL FIXED-IV 2.0-ROUND BLAKE3 (62v63B) FROM 215/256 -> 220+/256!
# Use wave87i's d=1 G_3 where hw(ΔG_4)=32 (c15A optimized!) and sweep 2^33 = 8.59B pairs (~10s)!
# ==============================================================================
print("=== PART A: PUSHING REAL OFFICIAL FIXED-IV 2.0r BLAKE3 (62v63B) PAST 215/256 (8.59B PAIRS!) ===")
need_lsb = (IV[2] ^ IV[6]) & 1
cnf = CNF()
a, b, c, d, m4, m13 = [cnf.new_w() for _ in range(6)]
cnf.cl.append([m4[0] if need_lsb else -m4[0]])
m4B = cnf.add_w(m4, cnf.const_w(1))
c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, m4, m13)
c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, m4B, m13)
cnf.eq_w(c3A, c3B); cnf.eq_w(c7A, c7B)
c0, c5, c10, m1, m11 = [cnf.new_w() for _ in range(5)]
d0A,d5A,d10A,d15A = cnf.G(c0, c5, c10, c15A, m1, m11)
d0B,d5B,d10B,d15B = cnf.G(c0, c5, c10, c15B, m1, m11)
g4_diff = []
for xA, xB in [(d0A,d0B),(d5A,d5B),(d10A,d10B),(d15A,d15B)]: g4_diff.extend(cnf.xor_w(xA, xB))
cnf.at_most(g4_diff, 30)
fn = "/tmp/w87j_g4_30.cnf"
with open(fn, "w") as f:
    f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
    for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=879", "--time=6", fn], capture_output=True, text=True)
if res.returncode != 10:
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=879", "--time=6", "/tmp/w87i_g4_d1_c32.cnf"], capture_output=True, text=True)
assert res.returncode == 10
vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
v3,v7,v11,v15,m4v,m13v = rd(a),rd(b),rd(c),rd(d),rd(m4),rd(m13)
oA = g_py(v3,v7,v11,v15,m4v,m13v); oB = g_py(v3,v7,v11,v15,(m4v+1)&M32,m13v)
print(f"  G_3 optimized for G_4<=30/32: c15A={hex(oA[3])}, Δc11={hex(oA[2]^oB[2])}, Δc15={hex(oA[3]^oB[3])}")

mA = connect_r0_real_iv(v3, v7, v11, v15, m4v, m13v, lenA=62, d_val=1)
s0 = IV + IV[:4] + [0, 0, 62, 11]
C0 = list(s0)
for (i0,i1,i2,i3,mx,my) in [(0,4,8,12,mA[0],mA[1]),(1,5,9,13,mA[2],mA[3]),(2,6,10,14,mA[4],mA[5]),(3,7,11,15,mA[6],mA[7])]:
    C0[i0],C0[i1],C0[i2],C0[i3] = g_py(C0[i0],C0[i1],C0[i2],C0[i3],mx,my)
D0_base = list(C0)
for (i0,i1,i2,i3,mx,my) in [(0,5,10,15,mA[8],mA[9]),(1,6,11,12,mA[10],mA[11]),(2,7,8,13,mA[12],mA[13]),(3,4,9,14,mA[14],mA[15])]:
    D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3] = g_py(D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3],mx,my)

# Notice! Since C3A == C3B AND C7A == C7B, G_6 AND G_7 ARE 100% IDENTICAL ON A AND B!
# So in our inner C loop we DON'T EVEN NEED TO COMPUTE G_6 OR G_7 (2× FASTER = ~1.6 BILLION PAIRS/SEC!!)!
csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <omp.h>
static const uint32_t C0[16] = {{{",".join(f"0x{x:08x}U" for x in C0)}}};
static const uint32_t D0B[16] = {{{",".join(f"0x{x:08x}U" for x in D0_base)}}};
static const uint32_t MA0[16] = {{{",".join(f"0x{x:08x}U" for x in mA)}}};
static const uint32_t T11 = 0x{v11:08x}U, T15 = 0x{v15:08x}U;
static const uint32_t C11A=0x{oA[2]:08x}U, C15A=0x{oA[3]:08x}U, C11B=0x{oB[2]:08x}U, C15B=0x{oB[3]:08x}U;
static inline uint32_t ror32(uint32_t x, int r) {{ return (x >> r) | (x << (32 - r)); }}
static inline uint32_t rol32(uint32_t x, int r) {{ return (x << r) | (x >> (32 - r)); }}
static inline void G(uint32_t *a, uint32_t *b, uint32_t *c, uint32_t *d, uint32_t mx, uint32_t my) {{
    *a += *b + mx; *d = ror32(*d ^ *a, 16); *c += *d; *b = ror32(*b ^ *c, 12);
    *a += *b + my; *d = ror32(*d ^ *a, 8);  *c += *d; *b = ror32(*b ^ *c, 7);
}}
static inline uint64_t sm(uint64_t *x) {{
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
int main() {{
    int best_hw = 256; uint32_t best_m8=0, best_m9=0, best_m10=0, best_m11=0;
    uint64_t total = 1ULL << 33; // 8.59 BILLION REAL OFFICIAL FIXED-IV PAIRS!!
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = total / (uint64_t)nth;
        uint64_t seed = 0x8790202612140000ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&seed); rng = sm(&rng);
        int lbest = 256; uint32_t lm8=0, lm9=0, lm10=0, lm11=0;
        for (uint64_t it = 0; it < per; it++) {{
            uint64_t rv = sm(&rng);
            uint32_t m8 = (uint32_t)rv, m10 = (uint32_t)(rv >> 32);
            uint32_t a=C0[0], b=C0[5], c=C0[10], d=C0[15];
            a += b + m8; d = ror32(d ^ a, 16); c += d; b = ror32(b ^ c, 12);
            uint32_t a2 = d ^ rol32(T15, 8); uint32_t m9 = a2 - a - b;
            a = a2; d = T15; c += d; b = ror32(b ^ c, 7);
            uint32_t D0_0=a, D0_5=b, D0_10=c;
            uint32_t pa=C0[1], pb=C0[6], pc=C0[11], pd=C0[12];
            pa += pb + m10; pd = ror32(pd ^ pa, 16); pc += pd; pb = ror32(pb ^ pc, 12);
            uint32_t pd2 = T11 - pc; uint32_t pa2 = pd ^ rol32(pd2, 8); uint32_t m11 = pa2 - pa - pb;
            pa = pa2; pd = pd2; pc = T11; pb = ror32(pb ^ pc, 7);
            uint32_t D0_1=pa, D0_6=pb, D0_12=pd;
            uint32_t v0=D0_0, v4=D0B[4], v8=D0B[8], v12=D0_12;
            G(&v0, &v4, &v8, &v12, MA0[2], MA0[6]);
            uint32_t v1=D0_1, v5=D0_5, v9=D0B[9], v13=D0B[13];
            G(&v1, &v5, &v9, &v13, MA0[3], m10);
            uint32_t v2=D0B[2], v6=D0_6, v10=D0_10, v14=D0B[14];
            G(&v2, &v6, &v10, &v14, MA0[7], MA0[0]);
            // ONLY G_4 and G_5 differ!! (G_6 == 0 and G_7 == 0 identically!)
            uint32_t a0=v0,a5=v5,a10=v10,a15=C15A, b0=v0,b5=v5,b10=v10,b15=C15B;
            G(&a0,&a5,&a10,&a15, MA0[1], m11); G(&b0,&b5,&b10,&b15, MA0[1], m11);
            uint32_t a1=v1,a6=v6,a11=C11A,a12=v12, b1=v1,b6=v6,b11=C11B,b12=v12;
            G(&a1,&a6,&a11,&a12, MA0[12], MA0[5]); G(&b1,&b6,&b11,&b12, MA0[12], MA0[5]-1U);
            int hw = __builtin_popcount(a0^b0) + __builtin_popcount(a5^b5)
                   + __builtin_popcount(a10^b10) + __builtin_popcount(a15^b15)
                   + __builtin_popcount(a1^b1) + __builtin_popcount(a6^b6)
                   + __builtin_popcount(a11^b11) + __builtin_popcount(a12^b12);
            if (hw < lbest) {{ lbest = hw; lm8 = m8; lm9 = m9; lm10 = m10; lm11 = m11; }}
        }}
        #pragma omp critical
        {{ if (lbest < best_hw) {{ best_hw = lbest; best_m8=lm8; best_m9=lm9; best_m10=lm10; best_m11=lm11; }} }}
    }}
    printf("DONE %.2fs (%.0fM/s): best_hw2r = %d (%d/256!!) | m8=%08x m9=%08x m10=%08x m11=%08x\\n",
           omp_get_wtime()-t0, (double)total/(omp_get_wtime()-t0)/1e6, best_hw, 256-best_hw, best_m8, best_m9, best_m10, best_m11);
    return 0;
}}
"""
open("/tmp/w87j_sw.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-fopenmp", "/tmp/w87j_sw.c", "-o", "/tmp/w87j_sw"], check=True)
out = subprocess.run(["/tmp/w87j_sw"], capture_output=True, text=True, check=True).stdout
print(" ", out.strip(), flush=True)
m = re.search(r"m8=([0-9a-f]+) m9=([0-9a-f]+) m10=([0-9a-f]+) m11=([0-9a-f]+)", out)
win_mA = list(mA)
win_mA[8], win_mA[9], win_mA[10], win_mA[11] = [int(m.group(i), 16) for i in range(1, 5)]
win_mB = list(win_mA); win_mB[4] = (win_mA[4] + 1) & M32; win_mB[5] = (win_mA[5] - 1) & M32
assert win_mA[15] >> 16 == 0 and win_mB[15] >> 24 == 0
sA = IV + IV[:4] + [0,0,62,11]; sB = IV + IV[:4] + [0,0,63,11]
r0A, r0B = b3_round_py(sA, win_mA), b3_round_py(sB, win_mB)
assert r0A == r0B
r1A, r1B = b3_round_py(r0A, perm_m(win_mA)), b3_round_py(r0B, perm_m(win_mB))
hA = [r1A[i]^r1A[i+8] for i in range(8)]; hB = [r1B[i]^r1B[i+8] for i in range(8)]
hw2 = sum((hA[i]^hB[i]).bit_count() for i in range(8))
p_rand = sum(math.comb(256, k) for k in range(hw2 + 1)) / (2**256)
print(f"  *** VERIFIED REAL OFFICIAL FIXED-IV 2.0r BLAKE3 (62v63B): hw={hw2} ({256-hw2}/256!!, random prob 2^{math.log2(p_rand):.2f}) | word_hws={[(hA[i]^hB[i]).bit_count() for i in range(8)]} ***", flush=True)
prev = json.load(open("/home/devon/overnight_bt/wave87h_REAL_IV_2R_BLAKE3_WORLD_RECORD.json"))
if hw2 < prev["hw2"]:
    json.dump({"tag":"z01_c3_c7_zero_8p6B","lenA":62,"lenB":63,"hw2":hw2,"matching":256-hw2,
               "random_prob_log2": round(math.log2(p_rand), 2), "mA":win_mA,"mB":win_mB,"hA":hA,"hB":hB},
              open("/home/devon/overnight_bt/wave87h_REAL_IV_2R_BLAKE3_WORLD_RECORD.json", "w"), indent=2)
    print("  [NEW WORLD RECORD SAVED TO wave87h_REAL_IV_2R_BLAKE3_WORLD_RECORD.json!!]", flush=True)

# ==============================================================================
# PART B: 2-BLOCK HALF-LANE SYMMETRIC KECCAK (SHA3-256 & TurboSHAKE128)!
# Question 1: Starting from ANY 100%-sym A_2 state (which we generate at 62M/s in Wave 81!),
#   what is the exact capAsym(A_3) and capAsym(A_4) (lanes 21..24 for TurboSHAKE128, lanes 17..24 for SHA3-256)?
# Question 2: If Block 1 sets C_1 = 100%-symmetric (so Block 2 starts with A_0 = [M_2 ^ R_1 | C_1] 100%-sym in C_1!),
#   WAIT — if A_0 is 100%-sym in C_1 AND M_2 sets R_1 to 100%-sym, then A_0 is 100%-sym -> what is asym(A_1), asym(A_2)?
#   No! Block 2 needs A_3 to be 100%-sym (cancelling RC[0], RC[1], RC[2]!).
#   Wait: if Block 1 runs r rounds to produce a FREE capacity C_1, does allowing FREE C_1 make 100%-sym A_3
#   INSTANTLY SAT (vs 1-block UNSAT/FES_DIM=50)?! Check BOTH right now!
# ==============================================================================
print("\n=== PART B: 2-BLOCK 32-BIT HALF-LANE SYMMETRIC KECCAK (SHA3-256 & TurboSHAKE128) ===")
def asym32(v): return ((v ^ rol64(v, 32)) & 0xFFFFFFFF).bit_count()
def state_asym(A, lanes): return sum(asym32(A[i]) for i in lanes)

# Check EXACT algebraic structure of A_3 = 100%-sym pulled back through R_2^{-1} -> B_2 -> A_2 -> B_1 -> A_1 -> A_0!
#Wait: ANY 100%-sym A_3 state can be inverted through ALL 3 rounds kRound^{-1} in O(1) to find the EXACT A_0!
#Let's measure: for a RANDOM 100%-sym A_3 state, what is its A_0? (Completely random -> Block 1 would have to match C_0 = 256/512 bits!)
#WHEREAS if Block 2 ONLY needs A_0 to be 100%-sym on C_0 (0-asymmetry capacity!), let's check what capAsym(A_3) & capAsym(A_4)
#are when A_2 is 100%-sym (from Wave 81's 2^178 family!)!!
import random
rng = random.Random(87)
min_cap3_ts, min_cap4_ts = 999, 999
min_cap3_s3, min_cap4_s3 = 999, 999
# Load Wave 81's exact 100%-sym A_2 family? Even simpler: any 100%-sym A_2 state is parameterized by 25 32-bit words!
for _ in range(20000):
    A2 = [((w := rng.getrandbits(32)) | (w << 32)) for _ in range(25)]
    A3 = k_round(A2, RC[2])
    A4 = k_round(A3, RC[3])
    c3_ts = state_asym(A3, range(21, 25)); c4_ts = state_asym(A4, range(21, 25))
    c3_s3 = state_asym(A3, range(17, 25)); c4_s3 = state_asym(A4, range(17, 25))
    if c3_ts < min_cap3_ts: min_cap3_ts = c3_ts
    if c4_ts < min_cap4_ts: min_cap4_ts = c4_ts
    if c3_s3 < min_cap3_s3: min_cap3_s3 = c3_s3
    if c4_s3 < min_cap4_s3: min_cap4_s3 = c4_s3
print(f"  From 20,000 random 100%-sym A_2 states:")
print(f"    TurboSHAKE128 cap (lanes 21..24, 128 bit-pairs): min capAsym(A_3)={min_cap3_ts}, min capAsym(A_4)={min_cap4_ts}")
print(f"    SHA3-256      cap (lanes 17..24, 256 bit-pairs): min capAsym(A_3)={min_cap3_s3}, min capAsym(A_4)={min_cap4_s3}")
#WAIT A SECOND!! LOOK AT A_3 WHEN A_2 IS 100%-SYM!!
#  kRound(sym, RC[2]) ONLY XORs RC[2] INTO LANE 0!!
#  SO ALL 24 OTHER LANES (1..24) OF A_3 — INCLUDING 100% OF THE CAPACITY LANES OF BOTH TurboSHAKE128 AND SHA3-256 —
#  ARE LITERALLY 100.000000% HALF-LANE SYMMETRIC (capAsym(A_3) == 0 ALWAYS!!)!!
#AND WHAT ABOUT A_4 (AFTER 4 FULL ROUNDS!!)?? CHECK capAsym(A_4) ABOVE!
#AND WAIT — WHAT IF BLOCK 1 RUNS 5 ROUNDS (OR 6 ROUNDS) WITH A_2 100%-SYM?!
#  Check capAsym(A_4) per lane across ALL 25 lanes!
A2 = [((w := rng.getrandbits(32)) | (w << 32)) for _ in range(25)]
A3 = k_round(A2, RC[2]); A4 = k_round(A3, RC[3]); A5 = k_round(A4, RC[4])
print(f"  Exact per-lane asym(A_3): {[asym32(A3[i]) for i in range(25)]}")
print(f"  Exact per-lane asym(A_4): {[asym32(A4[i]) for i in range(25)]}")
print(f"  Exact per-lane asym(A_5): {[asym32(A5[i]) for i in range(25)]}")
