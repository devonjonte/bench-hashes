import time, subprocess, json, re, math
from wave97b_BLAKE3_2R_G4G6_EXACT_HW0_HUNT import CNF32, G, M32
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, PERM, ror32, g_py, b3_round_py, perm_m

def rol32(x, r): return ((x << r) | (x >> (32 - r))) & M32

# Build a cleaner connect_r0_real_iv that picks random non-degenerate m[0,1,2,3,6,7] so ANY G_3 connects in 0.05s!
def connect_r0_flex(v3, v7, v11, v15, m4, m13, lenA=62, d_val=1):
    import random
    rng = random.Random(103)
    for attempt in range(30):
        m = [rng.getrandbits(32) for _ in range(16)]
        m[4] = m4; m[13] = m13; m[15] = rng.getrandbits(16)
        # Ensure R0_Col G_2(IV[2], IV[6], IV[2], lenA; m4, m5) has a1 even (so a1+1 == a1^1 cancels lenA^1)!
        a1_g2 = (IV[2] + IV[6] + m4) & M32
        if (a1_g2 & d_val) != 0:
            # No! a1_g2 only depends on m4! If m4 makes a1_g2 odd, m4 can't work for lenA=62!
            return None
        s0 = IV + IV[:4] + [0, 0, lenA, 11]
        C0 = list(s0)
        for (i0,i1,i2,i3,mx,my) in [(0,4,8,12,m[0],m[1]),(1,5,9,13,m[2],m[3]),(2,6,10,14,m[4],m[5]),(3,7,11,15,m[6],m[7])]:
            C0[i0],C0[i1],C0[i2],C0[i3] = g_py(C0[i0],C0[i1],C0[i2],C0[i3],mx,my)
        # Now invert R0_Diag G_4 (fix D0[15]=v15 via m9), G_5 (fix D0[11]=v11 via m11),
        # G_6 (fix D0[7]=v7 via m12, with m13 FIXED!), G_7 (fix D0[3]=v3 via m14, with m15 FIXED!)!
        # G_4: free m8 -> solve m9 for D0[15]==v15:
        a,b,c,d = C0[0],C0[5],C0[10],C0[15]
        a = (a+b+m[8])&M32; d = ror32(d^a,16); c=(c+d)&M32; b=ror32(b^c,12)
        a2 = d ^ rol32(v15, 8); m[9] = (a2 - a - b) & M32
        # G_5: free m10 -> solve m11 for D0[11]==v11:
        a,b,c,d = C0[1],C0[6],C0[11],C0[12]
        a = (a+b+m[10])&M32; d = ror32(d^a,16); c=(c+d)&M32; b=ror32(b^c,12)
        d2 = (v11 - c) & M32; a2 = d ^ rol32(d2, 8); m[11] = (a2 - a - b) & M32
        # G_7: fixed m15 (16-bit!), solve m14 for D0[3]==v3! Wait: m14 is FIRST message word (mx) of G_7!
        # Check G_7(C0[3], C0[4], C0[9], C0[14]; m14, m15): m14 enters a1 -> d1 -> c1 -> b1 -> a2 == v3!
        # Solve m14 by Kissat OR notice we can pick m[6], m[7] (which control C0[3], C0[7], C0[11], C0[15]) OR solve m12 & m14 with Kissat in 0.02s!
        cnf = CNF32()
        m12_w = cnf.new_w(); m14_w = cnf.new_w()
        _, b6, _, _ = cnf.G_cnf(cnf.const_w(C0[2]), cnf.const_w(C0[7]), cnf.const_w(C0[8]), cnf.const_w(C0[13]), m12_w, cnf.const_w(m13))
        cnf.eq_w(b6, cnf.const_w(v7))
        a7, _, _, _ = cnf.G_cnf(cnf.const_w(C0[3]), cnf.const_w(C0[4]), cnf.const_w(C0[9]), cnf.const_w(C0[14]), m14_w, cnf.const_w(m[15]))
        cnf.eq_w(a7, cnf.const_w(v3))
        fn = "/tmp/w103r_conn.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=3", fn], capture_output=True, text=True)
        if r.returncode == 10:
            vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
            m[12] = sum((1<<i) for i in range(32) if m12_w[i] in vals)
            m[14] = sum((1<<i) for i in range(32) if m14_w[i] in vals)
            return m
    return None

# Step 1: Find G_3 with dc3=0, dc11=0, c7=0xffffffff (c7'=0), c15=0x00000000 (c15'=0xffffffff), AND (IV[2]+IV[6]+m4) EVEN!!
cnf = CNF32()
a, b, c, d, mx, my = [cnf.new_w() for _ in range(6)]
mxp = cnf.add_w(mx, cnf.const_w(1))
a1, b1, c1, d1 = cnf.G_cnf(a, b, c, d, mx, my)
a2, b2, c2, d2 = cnf.G_cnf(a, b, c, d, mxp, my)
cnf.eq_w(a1, a2); cnf.eq_w(c1, c2)
cnf.eq_w(b1, cnf.const_w(M32)); cnf.eq_w(b2, cnf.const_w(0))
cnf.eq_w(d1, cnf.const_w(0));   cnf.eq_w(d2, cnf.const_w(M32))
# Force (IV[2] + IV[6] + mx) & 1 == 0!
need_m4_bit0 = ((IV[2] + IV[6]) & 1)
cnf.cl.append([mx[0] if need_m4_bit0 else -mx[0]])
fn = "/tmp/w103r_g3.cnf"
with open(fn, "w") as f:
    f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
    for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", fn], capture_output=True, text=True)
print(f"G_3 (c7=0xffffffff->0, c15=0->0xffffffff, a1_g2 even): { {10:'SAT',20:'UNSAT'}.get(r.returncode,'TO') }", flush=True)
if r.returncode != 10:
    # Flip direction: (m4, m4+1) vs (m4-1, m4) -> allow c7=0->0xffffffff, c15=0xffffffff->0 (swap A and B -> lenA=63, lenB=62!)
    print("  Testing swapped sign (m4' = m4 - 1, i.e., lenA=63 vs lenB=62 -> same 62v63B pair!)...", flush=True)
    cnf = CNF32()
    a, b, c, d, mx, my = [cnf.new_w() for _ in range(6)]
    mxp = cnf.add_w(mx, cnf.const_w(1))
    a1, b1, c1, d1 = cnf.G_cnf(a, b, c, d, mx, my)
    a2, b2, c2, d2 = cnf.G_cnf(a, b, c, d, mxp, my)
    cnf.eq_w(a1, a2); cnf.eq_w(c1, c2)
    cnf.eq_w(b1, cnf.const_w(M32)); cnf.eq_w(b2, cnf.const_w(0))
    cnf.eq_w(d1, cnf.const_w(0));   cnf.eq_w(d2, cnf.const_w(M32))
    # Just relax parity (let's see what mx bit 0 is forced to!)
    fn = "/tmp/w103r_g3b.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", fn], capture_output=True, text=True)
    assert r.returncode == 10
vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
def gw(ws): return sum((1<<i) for i in range(32) if ws[i] in vals)
v3, v7, v11, v15, m4, m13 = gw(a), gw(b), gw(c), gw(d), gw(mx), gw(my)
oA = g_py(v3, v7, v11, v15, m4, m13); oB = g_py(v3, v7, v11, v15, (m4+1)&M32, m13)
print(f"FOUND G_3: in={[hex(x) for x in (v3,v7,v11,v15,m4,m13)]}, (IV[2]+IV[6]+m4)&1={(IV[2]+IV[6]+m4)&1}, oA={[hex(x) for x in oA]}, oB={[hex(x) for x in oB]}", flush=True)

mA = connect_r0_flex(v3, v7, v11, v15, m4, m13, lenA=62, d_val=1)
assert mA is not None, "connect_r0_flex failed!"
s0 = IV + IV[:4] + [0, 0, 62, 11]
C0 = list(s0)
for (i0,i1,i2,i3,mx_,my_) in [(0,4,8,12,mA[0],mA[1]),(1,5,9,13,mA[2],mA[3]),(2,6,10,14,mA[4],mA[5]),(3,7,11,15,mA[6],mA[7])]:
    C0[i0],C0[i1],C0[i2],C0[i3] = g_py(C0[i0],C0[i1],C0[i2],C0[i3],mx_,my_)
D0_base = list(C0)
for (i0,i1,i2,i3,mx_,my_) in [(0,5,10,15,mA[8],mA[9]),(1,6,11,12,mA[10],mA[11]),(2,7,8,13,mA[12],mA[13]),(3,4,9,14,mA[14],mA[15])]:
    D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3] = g_py(D0_base[i0],D0_base[i1],D0_base[i2],D0_base[i3],mx_,my_)
assert (D0_base[3], D0_base[7], D0_base[11], D0_base[15]) == (v3, v7, v11, v15)
print("[R0 CONNECT PASS!!] Launching 68.72B-pair (2^36) 64-core C sweep on G_3(c7=0xffffffff->0, c15=0->0xffffffff)...", flush=True)

csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <omp.h>
static const uint32_t C0[16]  = {{{",".join(f"0x{x:08x}U" for x in C0)}}};
static const uint32_t D0B[16] = {{{",".join(f"0x{x:08x}U" for x in D0_base)}}};
static const uint32_t MA0[16] = {{{",".join(f"0x{x:08x}U" for x in mA)}}};
static const uint32_t T11 = 0x{v11:08x}U, T15 = 0x{v15:08x}U;
static const uint32_t C7A = 0x{oA[1]:08x}U, C11A = 0x{oA[2]:08x}U, C15A = 0x{oA[3]:08x}U;
static const uint32_t C7B = 0x{oB[1]:08x}U, C15B = 0x{oB[3]:08x}U;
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
    uint64_t total = 1ULL << 36;
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = total / (uint64_t)nth;
        uint64_t seed = 0x103c7ff002026ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&seed); rng = sm(&rng);
        int lbest = 256;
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
            uint32_t g5aA=v1, g5bA=v6, g5cA=C11A, g5dA=v12;
            uint32_t g5aB=v1, g5bB=v6, g5cB=C11A, g5dB=v12;
            G(&g5aA, &g5bA, &g5cA, &g5dA, MA0[12], MA0[5]);
            G(&g5aB, &g5bB, &g5cB, &g5dB, MA0[12], MA0[5] - 1U);
            int hw5 = __builtin_popcount(g5aA ^ g5aB) + __builtin_popcount(g5bA ^ g5bB)
                    + __builtin_popcount(g5cA ^ g5cB) + __builtin_popcount(g5dA ^ g5dB);
            if (hw5 >= lbest) continue;
            uint32_t g4aA=v0, g4bA=v5, g4cA=v10, g4dA=C15A;
            uint32_t g4aB=v0, g4bB=v5, g4cB=v10, g4dB=C15B;
            G(&g4aA, &g4bA, &g4cA, &g4dA, MA0[1], m11);
            G(&g4aB, &g4bB, &g4cB, &g4dB, MA0[1], m11);
            uint32_t g6aA=v2, g6bA=C7A, g6cA=v8, g6dA=v13;
            uint32_t g6aB=v2, g6bB=C7B, g6cB=v8, g6dB=v13;
            G(&g6aA, &g6bA, &g6cA, &g6dA, m9, MA0[14]);
            G(&g6aB, &g6bB, &g6cB, &g6dB, m9, MA0[14]);
            int hw46 = __builtin_popcount((g4aA ^ g6cA) ^ (g4aB ^ g6cB))
                     + __builtin_popcount((g6aA ^ g4cA) ^ (g6aB ^ g4cB))
                     + __builtin_popcount((g4bA ^ g6dA) ^ (g4bB ^ g6dB))
                     + __builtin_popcount((g6bA ^ g4dA) ^ (g6bB ^ g4dB));
            int hw = hw5 + hw46;
            if (hw < lbest) {{
                lbest = hw;
                #pragma omp critical
                {{
                    if (hw < best_hw) {{
                        best_hw = hw; best_m8 = m8; best_m9 = m9; best_m10 = m10; best_m11 = m11;
                        printf("  [%.2fs tid=%d] NEW BEST hw=%d (%d/256! hw5=%d, hw46=%d) m8=0x%08x m9=0x%08x m10=0x%08x m11=0x%08x\\n",
                               omp_get_wtime()-t0, tid, hw, 256-hw, hw5, hw46, m8, m9, m10, m11);
                        fflush(stdout);
                    }}
                }}
            }}
        }}
    }}
    double dt = omp_get_wtime() - t0;
    printf("DONE 68.72B pairs in %.2fs (%.2fB/s): BEST hw=%d (%d/256!) m8=0x%08x m9=0x%08x m10=0x%08x m11=0x%08x\\n",
           dt, (double)total / (dt * 1e9), best_hw, 256-best_hw, best_m8, best_m9, best_m10, best_m11);
    return 0;
}}
"""
open("/tmp/w103r_b3.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w103r_b3.c", "-o", "/tmp/w103r_b3"], check=True)
out = subprocess.check_output(["/tmp/w103r_b3"], text=True)
print(out, flush=True)

m = re.search(r"BEST hw=(\d+) \((\d+)/256!\) m8=0x([0-9a-f]+) m9=0x([0-9a-f]+) m10=0x([0-9a-f]+) m11=0x([0-9a-f]+)", out)
if m:
    hw, mb, m8, m9, m10, m11 = int(m.group(1)), int(m.group(2)), int(m.group(3),16), int(m.group(4),16), int(m.group(5),16), int(m.group(6),16)
    MA = list(mA); MA[8], MA[9], MA[10], MA[11] = m8, m9, m10, m11
    MB = list(MA); MB[4] = (MB[4] + 1) & M32; MB[5] = (MB[5] - 1) & M32
    def b3_2r(msg, blen):
        st = IV + IV[:4] + [0, 0, blen, 11]
        st = b3_round_py(st, msg)
        st = b3_round_py(st, perm_m(msg))
        return [st[i] ^ st[i+8] for i in range(8)]
    hA = b3_2r(MA, 62); hB = b3_2r(MB, 63)
    vhw = sum((hA[i]^hB[i]).bit_count() for i in range(8))
    whw = [(hA[i]^hB[i]).bit_count() for i in range(8)]
    assert vhw == hw and (MA[15] >> 16) == 0 and (MB[15] >> 16) == 0
    log2p = math.log2(sum(math.comb(256, k) for k in range(vhw+1))) - 256
    print(f"[INDEPENDENT FULL-2.0r REAL-IV VERIFIED!!] hw={vhw} ({256-vhw}/256!), word_hws={whw}, prob=2^{log2p:.2f}!", flush=True)
    json.dump({"hw":vhw, "matching_bits":256-vhw, "word_hws":whw, "log2p":round(log2p,2),
               "g3_in":[v3,v7,v11,v15,m4,m13], "oA":list(oA), "oB":list(oB),
               "MA":[hex(x) for x in MA], "MB":[hex(x) for x in MB],
               "hA":[hex(x) for x in hA], "hB":[hex(x) for x in hB]},
              open("/home/devon/overnight_bt/wave103r_BLAKE3_2R_C7FF_C15Z_RECORD.json", "w"), indent=2)
