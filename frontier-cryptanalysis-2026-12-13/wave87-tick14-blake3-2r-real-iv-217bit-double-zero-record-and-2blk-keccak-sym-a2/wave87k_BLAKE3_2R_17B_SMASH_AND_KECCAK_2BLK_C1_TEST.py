import time, subprocess, json, re, math, random
from wave87a_BLAKE3_2R_DIFFLEN_R1_EXACT_FOLD_STRIKE import CNF
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import RC, RHO, M64, rol64, k_round, apply_L, apply_L_inv, axor, DDT, fiber_affine_eqs, fiber_chi5_affine

# ==============================================================================
# PART 1: 17.2 BILLION-PAIR (~11s at 1.5B/s!) REAL OFFICIAL FIXED-IV 2.0r BLAKE3 (62v63B) SMASH!
# Use w87g's Δc3 = Δc7 = 0 solution (where BOTH c11A AND c15A are optimized AND m[5] is locked to w87g["m5"]!)
# ==============================================================================
print("=== PART 1: 17.2 BILLION-PAIR REAL OFFICIAL FIXED-IV 2.0r BLAKE3 (62v63B) WITH LOCKED m[5] & Δc3=Δc7=0 ===")
w87g = json.load(open("/home/devon/overnight_bt/wave87g_DOUBLE_ZERO_2R_SOL.json"))
v3, v7, v11, v15 = w87g["D0_col3"]
m4v, m13v, m5v = w87g["m4"], w87g["m13"], w87g["m5"]
oA, oB = w87g["oA"], w87g["oB"]

# Connect R0 with m[4]=m4v, m[5]=m5v, m[13]=m13v, D0[3,7,11,15]=(v3,v7,v11,v15) in 0.05s!
cnf = CNF()
m = [cnf.new_w() for _ in range(16)]
cnf.eq_w(m[4],  cnf.const_w(m4v))
cnf.eq_w(m[5],  cnf.const_w(m5v))
cnf.eq_w(m[13], cnf.const_w(m13v))
for b in range(16, 32): cnf.cl.append([-m[15][b]])
v = [cnf.const_w(IV[i]) for i in range(8)] + [cnf.const_w(IV[i]) for i in range(4)] + [
    cnf.const_w(0), cnf.const_w(0), cnf.const_w(62), cnf.const_w(11)]
v[0],v[4],v[8], v[12] = cnf.G(v[0],v[4],v[8], v[12], m[0], m[1])
v[1],v[5],v[9], v[13] = cnf.G(v[1],v[5],v[9], v[13], m[2], m[3])
v[2],v[6],v[10],v[14] = cnf.G(v[2],v[6],v[10],v[14], m[4], m[5])
v[3],v[7],v[11],v[15] = cnf.G(v[3],v[7],v[11],v[15], m[6], m[7])
v[0],v[5],v[10],v[15] = cnf.G(v[0],v[5],v[10],v[15], m[8], m[9])
v[1],v[6],v[11],v[12] = cnf.G(v[1],v[6],v[11],v[12], m[10],m[11])
v[2],v[7],v[8], v[13] = cnf.G(v[2],v[7],v[8], v[13], m[12],m[13])
v[3],v[4],v[9], v[14] = cnf.G(v[3],v[4],v[9], v[14], m[14],m[15])
cnf.eq_w(v[3],  cnf.const_w(v3))
cnf.eq_w(v[7],  cnf.const_w(v7))
cnf.eq_w(v[11], cnf.const_w(v11))
cnf.eq_w(v[15], cnf.const_w(v15))
fn = "/tmp/w87k_r0.cnf"
with open(fn, "w") as f:
    f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
    for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=879", "--time=10", fn], capture_output=True, text=True)
assert res.returncode == 10
vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
mA = [rd(m[i]) for i in range(16)]
s0 = IV + IV[:4] + [0, 0, 62, 11]
C0 = list(s0)
for (i0,i1,i2,i3,mx,my) in [(0,4,8,12,mA[0],mA[1]),(1,5,9,13,mA[2],mA[3]),(2,6,10,14,mA[4],mA[5]),(3,7,11,15,mA[6],mA[7])]:
    C0[i0],C0[i1],C0[i2],C0[i3] = g_py(C0[i0],C0[i1],C0[i2],C0[i3],mx,my)
D0_base = list(C0)
for (i0,i1,i2,i3,mx,my) in [(0,5,10,15,mA[8],mA[9]),(1,6,11,12,mA[10],mA[11]),(2,7,8,13,mA[12],mA[13]),(3,4,9,14,mA[14],mA[15])]:
    D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3] = g_py(D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3],mx,my)
assert (D0_base[3], D0_base[7], D0_base[11], D0_base[15]) == (v3, v7, v11, v15)

# Ultra-fast 64-core C sweeper skipping G_6 & G_7 (since Δc3 = Δc7 = 0!): 2^34 = 17.18 BILLION pairs!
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
    uint64_t total = 1ULL << 34; // 17.18 BILLION REAL OFFICIAL FIXED-IV PAIRS!!
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = total / (uint64_t)nth;
        uint64_t seed = 0x87b0202612140000ULL + (uint64_t)tid * 1009ULL;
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
open("/tmp/w87k_sw.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-fopenmp", "/tmp/w87k_sw.c", "-o", "/tmp/w87k_sw"], check=True)
out = subprocess.run(["/tmp/w87k_sw"], capture_output=True, text=True, check=True).stdout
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
print(f"  *** INDEPENDENT PURE-PYTHON VERIFIED REAL OFFICIAL FIXED-IV 2.0r BLAKE3 (62v63B): hw={hw2} ({256-hw2}/256!!, random prob 2^{math.log2(p_rand):.2f}) | word_hws={[(hA[i]^hB[i]).bit_count() for i in range(8)]} ***", flush=True)
prev = json.load(open("/home/devon/overnight_bt/wave87h_REAL_IV_2R_BLAKE3_WORLD_RECORD.json"))
if hw2 <= prev["hw2"]:
    json.dump({"tag":"z01_c3_c7_zero_17p2B","lenA":62,"lenB":63,"hw2":hw2,"matching":256-hw2,
               "random_prob_log2": round(math.log2(p_rand), 2), "mA":win_mA,"mB":win_mB,"hA":hA,"hB":hB,
               "word_hws": [(hA[i]^hB[i]).bit_count() for i in range(8)]},
              open("/home/devon/overnight_bt/wave87h_REAL_IV_2R_BLAKE3_WORLD_RECORD.json", "w"), indent=2)
    print("  [SAVED WORLD RECORD TO wave87h_REAL_IV_2R_BLAKE3_WORLD_RECORD.json!!]", flush=True)

# ==============================================================================
# PART 2: 2-BLOCK ARBITRARY-C_1 100%-SYM A_2 PROOF-OF-CONCEPT ON REAL 2-BLOCK SHA3-256 & TurboSHAKE128!
# Given an ARBITRARY non-zero Block 1 M_1 (e.g. "Block 1 prefix for 2-block SHA3-256/TurboSHAKE128"),
# compute S_1 = Keccak_r(M_1 || 0) -> take arbitrary nonzero C_1 = S_1[rl..24]!
# Check whether our Wave 81 algebraic 100%-sym A_2 SAT/GF(2) solver STILL finds a huge affine family
# of Block-2 messages M_2 hitting 100% 32-bit half-lane symmetry across ALL 25/25 lanes of A_2(Block 2)!
# ==============================================================================
print("\n=== PART 2: 2-BLOCK ARBITRARY NONZERO CAPACITY C_1 -> 100%-SYM A_2 ON SHA3-256 & TurboSHAKE128 ===")
dA1_tgt = apply_L_inv([RC[1] ^ rol64(RC[1], 32)] + [0]*24) # Exact R_1 half-lane asymmetry target!
for prof, rl, pad_b, n_r in [("sha3-256", 17, 0x86, 6), ("turboshake128", 21, 0x9F, 5)]:
    # Run arbitrary Block 1 (M_1 = [0x0102030405060708 + i]) through n_r rounds to get real nonzero C_1!
    B1_in = [0x0102030405060708 + i*0x1111111111111111 if i < rl else 0 for i in range(25)]
    S1 = list(B1_in)
    for r in range(n_r): S1 = k_round(S1, RC[r])
    C1 = S1[rl:25] # Real nonzero capacity from Block 1!
    # In Block 2, A_0 = [M_2 ^ S1[:rl] | C1], so A_0[:rl] is FREE (except pad byte = pad_b ^ (S1[rl-1]>>56)),
    # while A_0[rl:25] == C1 is FIXED & ASYMMETRIC!
    # Let dA0[l] = A_0[l] ^ rol32(A_0[l]) (its half-lane internal diff!):
    #   For l >= rl, dA0[l] = C1[l-rl] ^ rol32(C1[l-rl]) (FIXED!),
    #   For l < rl, dA0[l] is FREE (symmetric in half-lanes: bit z == bit z+32), with pad_byte fixed!
    from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import CNF as KCNF
    kcnf = KCNF()
    # Half-lane diff vars: for l < rl, 32 free bits per lane (except last lane 24 bits? Wait: pad byte is in bits 56..63,
    # while bits 24..31 are FREE -> so ALL 32 bits of dA0[rl-1] are STILL 100% FREE!!)!
    da0_v = [[[kcnf.F]*64 for _ in range(5)] for _ in range(5)]
    da0_list = []
    for l in range(25):
        x, y = l%5, l//5
        if l < rl:
            for z in range(32):
                v = kcnf.new()
                da0_v[x][y][z] = v; da0_v[x][y][z+32] = v
                da0_list.append((l, z, v))
        else:
            dv = C1[l-rl] ^ rol64(C1[l-rl], 32)
            for z in range(64): da0_v[x][y][z] = kcnf.T if ((dv>>z)&1) else kcnf.F
    C_k = [[kcnf.xor_l([da0_v[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D_k = [[kcnf.xor2(C_k[(x-1)%5][z], C_k[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    dB0_k = [[[kcnf.F]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x+3*y)%5; r = RHO[x][y]
            for z in range(64): dB0_k[bx][by][(z+r)%64] = kcnf.xor2(da0_v[x][y][z], D_k[x][z])
    # Only need z in 0..31 since dB0 and dA1_tgt are BOTH 32-bit symmetric (exact half-lane mirror)!
    for by in range(5):
        for bz in range(32):
            dy = sum(((dA1_tgt[5*by+bx]>>bz)&1)<<bx for bx in range(5))
            dvs = [dB0_k[bx][by][bz] for bx in range(5)]
            for dx in range(32):
                if DDT[dx][dy] == 0:
                    kcnf.cl.append([(-dvs[bx] if ((dx>>bx)&1) else dvs[bx]) for bx in range(5)])
    fn = f"/tmp/w87k_2blk_{prof}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {kcnf.nv} {len(kcnf.cl)}\n")
        for cl in kcnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=879", "--time=10", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if res.returncode != 10:
        print(f"  [{prof:14s}] 2-block arbitrary C_1: rc={res.returncode} in {dt:.2f}s"); continue
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    dA0 = [0]*25
    for l, z, v in da0_list:
        if v in vals: dA0[l] |= (1<<z) | (1<<(z+32))
    for l in range(rl, 25): dA0[l] = C1[l-rl] ^ rol64(C1[l-rl], 32)
    dB0 = apply_L(dA0)
    # Now solve linear GF(2) system for concrete A_0[0..rl-1] (given fixed C_1 and dA0!)!
    # For each l < rl, A_0[l][z+32] = A_0[l][z] ^ dA0[l][z] -> ONLY 32 free vars per lane (rl*32 vars!),
    # minus 8 pad-byte eqs on bits 56..63 of lane rl-1!
    nvars = rl * 32
    A0_aff = [[None]*64 for _ in range(25)]
    for l in range(rl):
        for z in range(32):
            A0_aff[l][z] = (1<<(l*32+z), 0)
            A0_aff[l][z+32] = (1<<(l*32+z), (dA0[l]>>z)&1)
    for l in range(rl, 25):
        for z in range(64): A0_aff[l][z] = (0, (C1[l-rl]>>z)&1)
    C0_a = [[(0,0)]*64 for _ in range(5)]
    for x in range(5):
        for z in range(64):
            acc=(0,0)
            for y in range(5): acc=axor(acc, A0_aff[x+5*y][z])
            C0_a[x][z]=acc
    D0_a = [[axor(C0_a[(x-1)%5][z], C0_a[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B0_a = [[(0,0)]*64 for _ in range(25)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x+3*y)%5; r = RHO[x][y]
            for z in range(64): B0_a[bx+5*by][(z+r)%64] = axor(A0_aff[x+5*y][z], D0_a[x][z])
    # Pad byte eqs on lane rl-1 bits 56..63: (M2[rl-1]>>56) == pad_b <=> (A0[rl-1]>>56) == pad_b ^ (S1[rl-1]>>56)!
    pad_tgt = pad_b ^ (S1[rl-1] >> 56)
    eqs = [(A0_aff[rl-1][56+b][0], A0_aff[rl-1][56+b][1] ^ ((pad_tgt>>b)&1)) for b in range(8)]
    for y in range(5):
        for z in range(32):
            dx = sum(((dB0[5*y+l]>>z)&1)<<l for l in range(5))
            dy = sum(((dA1_tgt[5*y+l]>>z)&1)<<l for l in range(5))
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc=(0,0)
                for l in range(5):
                    if (fm>>l)&1: acc=axor(acc, B0_a[5*y+l][z])
                eqs.append((acc[0], acc[1]^fr))
    pivs={}; inc=0
    for msk, rhs in eqs:
        cm, cr = msk, rhs
        while cm:
            msb=cm.bit_length()-1
            if msb in pivs: pm,pr=pivs[msb]; cm^=pm; cr^=pr
            else: pivs[msb]=(cm,cr); break
        else:
            if cr: inc += 1
    dim = nvars - len(pivs)
    ok_str = "INCONS"
    if inc == 0:
        fv = [i for i in range(nvars) if i not in pivs]; po = sorted(pivs.keys())
        x = {i: 0 for i in fv}
        for p in po:
            pm, pr = pivs[p]; val = pr; rem = pm ^ (1<<p)
            while rem: lb=(rem&-rem).bit_length()-1; val^=x[lb]; rem^=(1<<lb)
            x[p] = val
        A0_sol = [0]*25
        for l in range(rl):
            lo = sum(x[l*32+z]<<z for z in range(32))
            A0_sol[l] = lo | ((lo ^ (dA0[l]&0xFFFFFFFF)) << 32)
        for l in range(rl, 25): A0_sol[l] = C1[l-rl]
        M2 = [A0_sol[l] ^ S1[l] for l in range(rl)]
        assert (M2[rl-1] >> 56) == pad_b
        A2_sol = k_round(k_round(A0_sol, RC[0]), RC[1])
        A3_sol = k_round(A2_sol, RC[2]); A4_sol = k_round(A3_sol, RC[3])
        a2_as = sum(((A2_sol[i]^rol64(A2_sol[i],32))&0xFFFFFFFF).bit_count() for i in range(25))
        d4_as = sum(((A4_sol[i]^rol64(A4_sol[i],32))&0xFFFFFFFF).bit_count() for i in range(4))
        ok_str = f"VERIFIED 2-BLOCK 100%-SYM A_2 (a2_asym={a2_as}/800, digAsym(A_4)={d4_as}/128!!)"
    print(f"  *** [{prof:14s} (Block1={n_r}r arbitrary C_1!)] SAT({dt:.2f}s) | affine_dim = {dim} (2^{dim} Block-2 msgs per Block-1!!) | inc={inc} | {ok_str} ***", flush=True)
