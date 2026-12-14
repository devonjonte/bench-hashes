import time, subprocess, json, re
from wave87a_BLAKE3_2R_DIFFLEN_R1_EXACT_FOLD_STRIKE import CNF
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m
from wave87d_2R_REAL_IV_BLAKE3_CLOSED_FORM_300M_SWEEP import connect_r0_real_iv

need_lsb = (IV[2] ^ IV[6]) & 1

def run_sweep(tag, v3, v7, v11, v15, m4, m13, oA, oB, pow2=31):
    mA = connect_r0_real_iv(v3, v7, v11, v15, m4, m13, lenA=62, d_val=1)
    s0 = IV + IV[:4] + [0, 0, 62, 11]
    C0 = list(s0)
    for (i0,i1,i2,i3,mx,my) in [(0,4,8,12,mA[0],mA[1]),(1,5,9,13,mA[2],mA[3]),(2,6,10,14,mA[4],mA[5]),(3,7,11,15,mA[6],mA[7])]:
        C0[i0],C0[i1],C0[i2],C0[i3] = g_py(C0[i0],C0[i1],C0[i2],C0[i3],mx,my)
    D0_base = list(C0)
    for (i0,i1,i2,i3,mx,my) in [(0,5,10,15,mA[8],mA[9]),(1,6,11,12,mA[10],mA[11]),(2,7,8,13,mA[12],mA[13]),(3,4,9,14,mA[14],mA[15])]:
        D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3] = g_py(D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3],mx,my)
    assert (D0_base[3], D0_base[7], D0_base[11], D0_base[15]) == (v3, v7, v11, v15)
    csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <omp.h>
static const uint32_t C0[16] = {{{",".join(f"0x{x:08x}U" for x in C0)}}};
static const uint32_t D0B[16] = {{{",".join(f"0x{x:08x}U" for x in D0_base)}}};
static const uint32_t MA0[16] = {{{",".join(f"0x{x:08x}U" for x in mA)}}};
static const uint32_t T11 = 0x{v11:08x}U, T15 = 0x{v15:08x}U;
static const uint32_t C3A=0x{oA[0]:08x}U, C7A=0x{oA[1]:08x}U, C11A=0x{oA[2]:08x}U, C15A=0x{oA[3]:08x}U;
static const uint32_t C3B=0x{oB[0]:08x}U, C7B=0x{oB[1]:08x}U, C11B=0x{oB[2]:08x}U, C15B=0x{oB[3]:08x}U;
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
    uint64_t total = 1ULL << {pow2};
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = total / (uint64_t)nth;
        uint64_t seed = 0x8780202612140000ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&seed); rng = sm(&rng);
        int lbest = 256; uint32_t lm8=0, lm9=0, lm10=0, lm11=0;
        for (uint64_t it = 0; it < per; it++) {{
            uint64_t rv = sm(&rng);
            uint32_t m8 = (uint32_t)rv, m10 = (uint32_t)(rv >> 32);
            uint32_t a=C0[0], b=C0[5], c=C0[10], d=C0[15];
            a += b + m8; d = ror32(d ^ a, 16); c += d; b = ror32(b ^ c, 12);
            uint32_t a2 = d ^ rol32(T15, 8);
            uint32_t m9 = a2 - a - b;
            a = a2; d = T15; c += d; b = ror32(b ^ c, 7);
            uint32_t D0_0=a, D0_5=b, D0_10=c;
            uint32_t pa=C0[1], pb=C0[6], pc=C0[11], pd=C0[12];
            pa += pb + m10; pd = ror32(pd ^ pa, 16); pc += pd; pb = ror32(pb ^ pc, 12);
            uint32_t pd2 = T11 - pc;
            uint32_t pa2 = pd ^ rol32(pd2, 8);
            uint32_t m11 = pa2 - pa - pb;
            pa = pa2; pd = pd2; pc = T11; pb = ror32(pb ^ pc, 7);
            uint32_t D0_1=pa, D0_6=pb, D0_12=pd;
            uint32_t v0=D0_0, v4=D0B[4], v8=D0B[8], v12=D0_12;
            G(&v0, &v4, &v8, &v12, MA0[2], MA0[6]);
            uint32_t v1=D0_1, v5=D0_5, v9=D0B[9], v13=D0B[13];
            G(&v1, &v5, &v9, &v13, MA0[3], m10);
            uint32_t v2=D0B[2], v6=D0_6, v10=D0_10, v14=D0B[14];
            G(&v2, &v6, &v10, &v14, MA0[7], MA0[0]);
            uint32_t a0=v0,a5=v5,a10=v10,a15=C15A, b0=v0,b5=v5,b10=v10,b15=C15B;
            G(&a0,&a5,&a10,&a15, MA0[1], m11); G(&b0,&b5,&b10,&b15, MA0[1], m11);
            uint32_t a1=v1,a6=v6,a11=C11A,a12=v12, b1=v1,b6=v6,b11=C11B,b12=v12;
            G(&a1,&a6,&a11,&a12, MA0[12], MA0[5]); G(&b1,&b6,&b11,&b12, MA0[12], MA0[5]-1U);
            uint32_t a2_=v2,a7=C7A,a8=v8,a13=v13, b2=v2,b7=C7B,b8=v8,b13=v13;
            G(&a2_,&a7,&a8,&a13, m9, MA0[14]); G(&b2,&b7,&b8,&b13, m9, MA0[14]);
            uint32_t a3=C3A,a4=v4,a9=v9,a14=v14, b3=C3B,b4=v4,b9=v9,b14=v14;
            G(&a3,&a4,&a9,&a14, MA0[15], m8); G(&b3,&b4,&b9,&b14, MA0[15], m8);
            int hw = __builtin_popcount((a0^a8)^(b0^b8)) + __builtin_popcount((a1^a9)^(b1^b9))
                   + __builtin_popcount((a2_^a10)^(b2^b10)) + __builtin_popcount((a3^a11)^(b3^b11))
                   + __builtin_popcount((a4^a12)^(b4^b12)) + __builtin_popcount((a5^a13)^(b5^b13))
                   + __builtin_popcount((a6^a14)^(b6^b14)) + __builtin_popcount((a7^a15)^(b7^b15));
            if (hw < lbest) {{ lbest = hw; lm8 = m8; lm9 = m9; lm10 = m10; lm11 = m11; }}
        }}
        #pragma omp critical
        {{ if (lbest < best_hw) {{ best_hw = lbest; best_m8=lm8; best_m9=lm9; best_m10=lm10; best_m11=lm11; }} }}
    }}
    printf("[%s] DONE %.2fs (%.0fM/s): best_hw2r = %d (%d/256!!) | m8=%08x m9=%08x m10=%08x m11=%08x\\n",
           "{tag}", omp_get_wtime()-t0, (double)total/(omp_get_wtime()-t0)/1e6, best_hw, 256-best_hw, best_m8, best_m9, best_m10, best_m11);
    return 0;
}}
"""
    open("/tmp/w87h_sw.c", "w").write(csrc)
    subprocess.run(["gcc", "-O3", "-fopenmp", "/tmp/w87h_sw.c", "-o", "/tmp/w87h_sw"], check=True)
    out = subprocess.run(["/tmp/w87h_sw"], capture_output=True, text=True, check=True).stdout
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
    zw = sum(1 for i in range(8) if hA[i] == hB[i])
    print(f"    *** VERIFIED [{tag}] REAL FIXED-IV 2.0r BLAKE3: hw={hw2} ({256-hw2}/256!!, {zw}/8 zero words) | word_hws={[(hA[i]^hB[i]).bit_count() for i in range(8)]} ***", flush=True)
    return {"tag": tag, "lenA": 62, "lenB": 63, "hw2": hw2, "matching": 256-hw2, "zero_words": zw, "mA": win_mA, "mB": win_mB, "hA": hA, "hB": hB}

best_all = None

# 1. Sweep our DOUBLE-ZERO Δc3 == Δc7 == 0 (BOTH G_6 == 0 AND G_7 == 0!!) from wave87g (hw_r1 = 40!)!
print("=== 1. SWEEPING Δc3 == 0 AND Δc7 == 0 (G_6 = 0, G_7 = 0!!) ON REAL FIXED-IV 2.0r BLAKE3 (62v63B) ===")
w87g = json.load(open("/home/devon/overnight_bt/wave87g_DOUBLE_ZERO_2R_SOL.json"))
v3,v7,v11,v15 = w87g["D0_col3"]
r1 = run_sweep("z01_c3_c7_zero", v3, v7, v11, v15, w87g["m4"], w87g["m13"], w87g["oA"], w87g["oB"], pow2=32)
best_all = r1

# 2. ALSO solve & sweep Δc3 == 0 AND Δc11 == 0 (G_7 = 0 AND G_5 gets ONLY Δmy = -1 -> hw(G_5) == 4 at prob 1/8!!)
#    Minimizing hw(Δc7) + hw(Δc15) simultaneously!!
print("\n=== 2. SOLVING & SWEEPING Δc3 == 0 AND Δc11 == 0 (G_7 = 0, G_5 = 4 bits at prob 1/8!!) ===")
for cap in [8, 12, 16, 20, 24, 32]:
    cnf = CNF()
    a, b, c, d, m4, m13 = [cnf.new_w() for _ in range(6)]
    cnf.cl.append([m4[0] if need_lsb else -m4[0]])
    m4B = cnf.add_w(m4, cnf.const_w(1))
    c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, m4, m13)
    c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, m4B, m13)
    cnf.eq_w(c3A, c3B); cnf.eq_w(c11A, c11B)
    cnf.at_most(cnf.xor_w(c7A, c7B) + cnf.xor_w(c15A, c15B), cap)
    fn = f"/tmp/w87h_z02_{cap}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=878", "--time=5", fn], capture_output=True, text=True)
    if res.returncode == 10:
        vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
        v3,v7,v11,v15,m4v,m13v = rd(a),rd(b),rd(c),rd(d),rd(m4),rd(m13)
        oA = g_py(v3,v7,v11,v15,m4v,m13v); oB = g_py(v3,v7,v11,v15,(m4v+1)&M32,m13v)
        print(f"  [Δc3=Δc11=0 | hw(c7,c15)<={cap}] SAT -> hws={[(oA[i]^oB[i]).bit_count() for i in range(4)]} Δ={[hex(oA[i]^oB[i]) for i in range(4)]}", flush=True)
        r2 = run_sweep("z02_c3_c11_zero", v3, v7, v11, v15, m4v, m13v, oA, oB, pow2=32)
        if r2["hw2"] < best_all["hw2"]: best_all = r2
        break

json.dump(best_all, open("/home/devon/overnight_bt/wave87h_REAL_IV_2R_BLAKE3_WORLD_RECORD.json", "w"), indent=2)
print(f"\n*** FINAL BEST REAL OFFICIAL FIXED-IV 2.0r BLAKE3 (62v63B): hw = {best_all['hw2']} ({best_all['matching']}/256 matching bits!!) ***")
