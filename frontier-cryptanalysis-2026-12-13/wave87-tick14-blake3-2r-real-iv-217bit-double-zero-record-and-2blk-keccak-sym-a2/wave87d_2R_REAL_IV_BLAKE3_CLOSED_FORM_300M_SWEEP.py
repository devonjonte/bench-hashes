import time, subprocess, json, math, os
from wave87a_BLAKE3_2R_DIFFLEN_R1_EXACT_FOLD_STRIKE import CNF
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m

def rol32(x, r): return ((x << r) | (x >> (32 - r))) & M32

# STEP 1: Find the exact global minimum unfolded hw(Δc3, Δc7, Δc11, Δc15) of G_3 for Δmx = +1 (d=1)!
# Remember hw<=10 was UNSAT in 3.05s; test hw=12..18 with Kissat!
def find_min_g3(d_val=1):
    for hw in [12, 13, 14, 15, 16, 17, 18]:
        cnf = CNF()
        a, b, c, d, mx, my = [cnf.new_w() for _ in range(6)]
        mxB = cnf.add_w(mx, cnf.const_w(d_val))
        c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, mx, my)
        c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, mxB, my)
        diff = []
        for xA, xB in [(c3A,c3B),(c7A,c7B),(c11A,c11B),(c15A,c15B)]: diff.extend(cnf.xor_w(xA, xB))
        cnf.at_most(diff, hw)
        fn = f"/tmp/w87d_g3_d{d_val}_hw{hw}.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        t0 = time.time()
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=874", "--time=10", fn],
                             capture_output=True, text=True)
        st = {10: "SAT", 20: "UNSAT"}.get(res.returncode, "TO")
        print(f"  [G_3 unfolded d={d_val} hw<={hw}] {st} in {time.time()-t0:.2f}s", flush=True)
        if st == "SAT":
            vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
            rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
            v3,v7,v11,v15,m4,m13 = rd(a),rd(b),rd(c),rd(d),rd(mx),rd(my)
            oA = g_py(v3,v7,v11,v15,m4,m13); oB = g_py(v3,v7,v11,v15,(m4+d_val)&M32,m13)
            hws = [(oA[i]^oB[i]).bit_count() for i in range(4)]
            print(f"    *** FOUND G_3 MIN UNFOLDED hw={sum(hws)}: hws={hws} | Δ={[hex(oA[i]^oB[i]) for i in range(4)]} ***", flush=True)
            return v3, v7, v11, v15, m4, m13, oA, oB
    raise RuntimeError("No G_3 found")

# STEP 2: Connect D0[3,7,11,15] + m[4], m[13] to REAL OFFICIAL FIXED-IV BLAKE3 (62 B vs 63 B) in 0.05s via SAT!
def connect_r0_real_iv(t3, t7, t11, t15, m4_val, m13_val, lenA=62, d_val=1):
    cnf = CNF()
    m = [cnf.new_w() for _ in range(16)]
    cnf.eq_w(m[4], cnf.const_w(m4_val))
    cnf.eq_w(m[13], cnf.const_w(m13_val))
    # Strict 62v63B zero-padding: upper 16 bits of m[15] == 0!
    for b in range(16, 32): cnf.cl.append([-m[15][b]])
    v = [cnf.const_w(IV[i]) for i in range(8)] + [cnf.const_w(IV[i]) for i in range(4)] + [
        cnf.const_w(0), cnf.const_w(0), cnf.const_w(lenA), cnf.const_w(11)]
    # Exact R0_Col G_2 carry-free rule!
    sum26 = cnf.add3_w(v[2], v[6], m[4])
    for b in range(32):
        if (d_val >> b) & 1: cnf.cl.append([-sum26[b]])
    v[0],v[4],v[8], v[12] = cnf.G(v[0],v[4],v[8], v[12], m[0], m[1])
    v[1],v[5],v[9], v[13] = cnf.G(v[1],v[5],v[9], v[13], m[2], m[3])
    v[2],v[6],v[10],v[14] = cnf.G(v[2],v[6],v[10],v[14], m[4], m[5])
    v[3],v[7],v[11],v[15] = cnf.G(v[3],v[7],v[11],v[15], m[6], m[7])
    v[0],v[5],v[10],v[15] = cnf.G(v[0],v[5],v[10],v[15], m[8], m[9])
    v[1],v[6],v[11],v[12] = cnf.G(v[1],v[6],v[11],v[12], m[10],m[11])
    v[2],v[7],v[8], v[13] = cnf.G(v[2],v[7],v[8], v[13], m[12],m[13])
    v[3],v[4],v[9], v[14] = cnf.G(v[3],v[4],v[9], v[14], m[14],m[15])
    cnf.eq_w(v[3],  cnf.const_w(t3))
    cnf.eq_w(v[7],  cnf.const_w(t7))
    cnf.eq_w(v[11], cnf.const_w(t11))
    cnf.eq_w(v[15], cnf.const_w(t15))
    fn = "/tmp/w87d_r0.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=874", "--time=10", fn],
                         capture_output=True, text=True)
    assert res.returncode == 10, f"R0 connect failed ({res.returncode})"
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
    mA = [rd(m[i]) for i in range(16)]
    print(f"  [R0 REAL-IV CONNECT OK in {time.time()-t0:.3f}s!] mA[15]=0x{mA[15]:08x}", flush=True)
    return mA

if __name__ == "__main__":
    v3, v7, v11, v15, m4, m13, oA, oB = find_min_g3(1)
    # Check carry-free compatibility of m4 with IV[2], IV[6]! (Note: if ((IV[2]+IV[6]+m4)&1)!=0, flip LSB of m4? Wait: add constraint to G_3 directly!)
    if ((IV[2] + IV[6] + m4) & 1) != 0:
        print("  Note: ((IV[2]+IV[6]+m4)&1)==1, re-solving G_3 with exact carry-free LSB parity constraint!")
        cnf = CNF()
        a, b, c, d, mx, my = [cnf.new_w() for _ in range(6)]
        # Require (IV[2]+IV[6]+mx)&1 == 0 => mx[0] == (IV[2]^IV[6])&1!
        need_lsb = (IV[2] ^ IV[6]) & 1
        cnf.cl.append([mx[0] if need_lsb else -mx[0]])
        mxB = cnf.add_w(mx, cnf.const_w(1))
        c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, mx, my)
        c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, mxB, my)
        diff = []
        for xA, xB in [(c3A,c3B),(c7A,c7B),(c11A,c11B),(c15A,c15B)]: diff.extend(cnf.xor_w(xA, xB))
        cnf.at_most(diff, sum((oA[i]^oB[i]).bit_count() for i in range(4)) + 1)
        fn = "/tmp/w87d_g3_lsb.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=874", "--time=10", fn], capture_output=True, text=True)
        assert res.returncode == 10
        vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
        v3,v7,v11,v15,m4,m13 = rd(a),rd(b),rd(c),rd(d),rd(mx),rd(my)
        oA = g_py(v3,v7,v11,v15,m4,m13); oB = g_py(v3,v7,v11,v15,(m4+1)&M32,m13)
        print(f"    *** CARRY-FREE G_3 hw={sum((oA[i]^oB[i]).bit_count() for i in range(4))}: {[(oA[i]^oB[i]).bit_count() for i in range(4)]} ***")

    mA = connect_r0_real_iv(v3, v7, v11, v15, m4, m13, lenA=62, d_val=1)
    # STEP 3: Unleash 64-core C sweeper over FREE (m[0], m[1], m[8], m[10], m[5])!
    # Wait: look at R0_Col:
    #   Col 0 (v0,v4,v8,v12) uses ONLY (m[0], m[1])!
    #   Col 1 (v1,v5,v9,v13) uses ONLY (m[2], m[3]) -> feeds G_4(v5), G_5(v1), G_6(v13), G_7(v9)!
    #   Col 2 (v2,v6,v10,v14) uses ONLY (m[4], m[5]) -> feeds G_4(v10), G_5(v6), G_6(v2), G_7(v14)!
    #   Col 3 (v3,v7,v11,v15) uses ONLY (m[6], m[7]) -> feeds G_4(v15), G_5(v11), G_6(v7), G_7(v3)!
    # Notice: if we keep Col 1, Col 2, Col 3 FIXED (Wait: EVEN Col 0 ONLY feeds G_4(v0), G_5(v12), G_6(v8), G_7(v4) —
    #   NO! Col 0 DOES touch G_6(v8) and G_7(v4), which would move D0[7] and D0[3]!)
    # WHEREAS m[8] ONLY touches G_4(0,5,10,15) (and m[9] closes D0[15] in 1 subtraction!),
    # AND m[10] ONLY touches G_5(1,6,11,12) (and m[11] closes D0[11] in 2 subtractions!)!
    # WAIT A SECOND!! EVEN BETTER: vary m[8] (32b), m[10] (32b), AND m[0],m[1] (64b) ONLY? No, m[8] + m[10] ALREADY give 2^64 = 1.8e19
    # COMPLETELY FREE REAL OFFICIAL FIXED-IV PAIRS THAT KEEP D0[3,7,11,15] 100% FIXED!!
    # Wait: varying m[8] changes (D0[0], D0[5], D0[10], m[9]) -> randomizes BOTH G_4 AND G_6 AND G_7 of R1_Diag!
    # AND varying m[10] changes (D0[1], D0[6], D0[12], m[11]) -> randomizes G_5 AND G_4 of R1_Diag!
    # Wait: does varying (m[8], m[10]) randomize ALL FOUR diagonals of R1_Diag?!
    #   - G_4(0,5,10,15; m1, m11): uses D0[0,5,10] AND m[11] -> 100% RANDOMIZED!
    #   - G_5(1,6,11,12; m12, m5): uses D0[1,6,12] -> 100% RANDOMIZED!
    #   - G_6(2,7,8,13; m9, m14): uses m[9] -> 100% RANDOMIZED!
    #   - G_7(3,4,9,14; m15, m8): uses m[8] -> 100% RANDOMIZED!
    # OH!! MY!! GOD!! ALL FOUR DIAGONALS OF R1_Diag ARE 100% RANDOMIZED BY JUST (m[8], m[10]) -> CLOSED-FORM (m[9], m[11])!!
    # Let's precompute post-R0_Col state C0[0..15] and fixed G_6, G_7 of R0_Diag, then sweep 500 MILLION pairs in 5s of 64-core C!!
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
    uint64_t total = 1ULL << 29; // 536.8M REAL OFFICIAL FIXED-IV 2.0r BLAKE3 pairs!!
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = total / (uint64_t)nth;
        uint64_t seed = 0x87d0202612140000ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&seed); rng = sm(&rng);
        int lbest = 256; uint32_t lm8=0, lm9=0, lm10=0, lm11=0;
        for (uint64_t it = 0; it < per; it++) {{
            uint64_t rv = sm(&rng);
            uint32_t m8 = (uint32_t)rv, m10 = (uint32_t)(rv >> 32);
            // Closed-form G_4(0,5,10,15; m8, m9) -> D0[15] == T15:
            uint32_t a=C0[0], b=C0[5], c=C0[10], d=C0[15];
            a += b + m8; d = ror32(d ^ a, 16); c += d; b = ror32(b ^ c, 12);
            uint32_t a2 = d ^ rol32(T15, 8);
            uint32_t m9 = a2 - a - b;
            a = a2; d = T15; c += d; b = ror32(b ^ c, 7);
            uint32_t D0_0=a, D0_5=b, D0_10=c;
            // Closed-form G_5(1,6,11,12; m10, m11) -> D0[11] == T11:
            uint32_t pa=C0[1], pb=C0[6], pc=C0[11], pd=C0[12];
            pa += pb + m10; pd = ror32(pd ^ pa, 16); pc += pd; pb = ror32(pb ^ pc, 12);
            uint32_t pd2 = T11 - pc;
            uint32_t pa2 = pd ^ rol32(pd2, 8);
            uint32_t m11 = pa2 - pa - pb;
            pa = pa2; pd = pd2; pc = T11; pb = ror32(pb ^ pc, 7);
            uint32_t D0_1=pa, D0_6=pb, D0_12=pd;
            // R1_Col G0, G1, G2 (identical on A and B!):
            uint32_t v0=D0_0, v4=D0B[4], v8=D0B[8], v12=D0_12;
            G(&v0, &v4, &v8, &v12, MA0[2], MA0[6]);
            uint32_t v1=D0_1, v5=D0_5, v9=D0B[9], v13=D0B[13];
            G(&v1, &v5, &v9, &v13, MA0[3], m10);
            uint32_t v2=D0B[2], v6=D0_6, v10=D0_10, v14=D0B[14];
            G(&v2, &v6, &v10, &v14, MA0[7], MA0[0]);
            // R1_Diag (A and B!):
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
    printf("SWEEP DONE in %.2fs (%.1fM pairs/s): best_hw2r = %d (%d/256 matching bits!!) | m8=%08x m9=%08x m10=%08x m11=%08x\\n",
           omp_get_wtime()-t0, (double)total/(omp_get_wtime()-t0)/1e6, best_hw, 256-best_hw, best_m8, best_m9, best_m10, best_m11);
    return 0;
}}
"""
    open("/tmp/w87d_sw.c", "w").write(csrc)
    subprocess.run(["gcc", "-O3", "-fopenmp", "/tmp/w87d_sw.c", "-o", "/tmp/w87d_sw"], check=True)
    out = subprocess.run(["/tmp/w87d_sw"], capture_output=True, text=True, check=True).stdout
    print(out.strip(), flush=True)
    # Verify winner bit-exact in pure Python official BLAKE3!
    import re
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
    print(f"  *** INDEPENDENT PURE-PYTHON VERIFIED REAL OFFICIAL FIXED-IV 2.0r BLAKE3 (62v63B): hw={hw2} ({256-hw2}/256 matching bits!!) ***")
    json.dump({"lenA":62,"lenB":63,"hw2":hw2,"matching":256-hw2,"mA":win_mA,"mB":win_mB,"hA":hA,"hB":hB},
              open("/home/devon/overnight_bt/wave87d_2R_REAL_IV_BLAKE3_WINNER.json", "w"), indent=2)
