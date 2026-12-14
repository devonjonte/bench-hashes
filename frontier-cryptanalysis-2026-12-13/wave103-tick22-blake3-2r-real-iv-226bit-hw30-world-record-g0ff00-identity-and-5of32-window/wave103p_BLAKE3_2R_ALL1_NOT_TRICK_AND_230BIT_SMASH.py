import time, json, subprocess
from wave97b_BLAKE3_2R_G4G6_EXACT_HW0_HUNT import CNF32, G, M32
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, PERM, ror32, g_py, b3_round_py, perm_m
from wave87d_2R_REAL_IV_BLAKE3_CLOSED_FORM_300M_SWEEP import connect_r0_real_iv

def rol32(x, r): return ((x << r) | (x >> (32 - r))) & M32

# 1. Get a concrete G_3 solution with dc3=0, dc11=0, dc7=0xffffffff, dc15=0xffffffff (d=1, 62v63B)!
cnf = CNF32()
a, b, c, d, mx, my = [cnf.new_w() for _ in range(6)]
mxp = cnf.add_w(mx, cnf.const_w(1))
a1, b1, c1, d1 = cnf.G_cnf(a, b, c, d, mx, my)
a2, b2, c2, d2 = cnf.G_cnf(a, b, c, d, mxp, my)
cnf.eq_w(a1, a2); cnf.eq_w(c1, c2)
# Force dc7 = 0xffffffff AND dc15 = 0xffffffff (EXACT BITWISE NOT ON BOTH c7 AND c15!!)
for i in range(32):
    cnf.cl.extend([[b1[i], b2[i]], [-b1[i], -b2[i]]])
    cnf.cl.extend([[d1[i], d2[i]], [-d1[i], -d2[i]]])
fn = "/tmp/w103p_all1.cnf"
with open(fn, "w") as f:
    f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
    for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", fn], capture_output=True, text=True)
assert r.returncode == 10, "all1 UNSAT?"
vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
def gw(ws): return sum((1<<i) for i in range(32) if ws[i] in vals)
v3, v7, v11, v15, m4, m13 = gw(a), gw(b), gw(c), gw(d), gw(mx), gw(my)
oA = G(v3, v7, v11, v15, m4, m13)
oB = G(v3, v7, v11, v15, (m4+1)&M32, m13)
assert oA[0]==oB[0] and oA[2]==oB[2] and (oA[1]^oB[1])==M32 and (oA[3]^oB[3])==M32
print(f"[PASS] Exact ALL-1 NOT G_3 (d=1): dc7=0x{oA[1]^oB[1]:08x}, dc15=0x{oA[3]^oB[3]:08x}!", flush=True)

# 2. CHECK OUR THEORY: When dc15 = 0xffffffff in G_4 AND a1 == c15 (d1 == 0), what is hw(G_4)?
#    AND when BOTH G_4 (dc15=0xffffffff, a1=c15) AND G_6 (dc7=0xffffffff, c7^b1 -> ...) run, what is min hw(G_4 ^ G_6)?!
import random
random.seed(103)
min_g4 = 128; min_g6 = 128; min_sum_rand = 128; min_sum_d1zero = 128
# First check random inputs to G_4 + G_6 with dc7=dc15=0xffffffff vs wave97b!
for _ in range(200000):
    c0,c5,c10,m1,m11 = [random.getrandbits(32) for _ in range(5)]
    g4A = G(c0,c5,c10,oA[3],m1,m11); g4B = G(c0,c5,c10,oB[3],m1,m11)
    hw4 = sum((g4A[k]^g4B[k]).bit_count() for k in range(4))
    if hw4 < min_g4: min_g4 = hw4
    # Now force a1 == c15 (i.e. m1 = oA[3] - c0 - c5) so d1 == 0!!
    m1_z = (oA[3] - c0 - c5) & M32
    g4zA = G(c0,c5,c10,oA[3],m1_z,m11); g4zB = G(c0,c5,c10,oB[3],m1_z,m11)
    hw4z = sum((g4zA[k]^g4zB[k]).bit_count() for k in range(4))
    if hw4z < min_sum_d1zero:
        min_sum_d1zero = hw4z
        best_g4z = [g4zA[k]^g4zB[k] for k in range(4)]
print(f"  200k random G_4 (dc15=0xffffffff): min hw(G_4) = {min_g4}", flush=True)
print(f"  200k d1==0  G_4 (dc15=0xffffffff): min hw(G_4) = {min_sum_d1zero} | diffs = {[hex(x) for x in best_g4z]}!", flush=True)

# NOW CHECK G_6 WITH dc7 = 0xffffffff (c7' = ~c7)!
# In G_6(c2, c7, c8, c13; m9, m14):
#   a1 = c2 + c7 + m9  -> a1' - a1 = (~c7) - c7 = -(2*c7 + 1)!!
#   IF c7 == 0 (or 0xffffffff or 0x7fffffff or 0x80000000!!): a1' - a1 == ±1!!
#   WAIT A SECOND!! STOP EVERYTHING!! READ THAT LINE AGAIN!!
#   IN G_6(c2, c7, c8, c13; m9, m14):
#   c7 IS THE OUTPUT OF G_3!! WE CAN ASK KISSAT TO CHOOSE G_3 SUCH THAT:
#     dc3 = 0, dc11 = 0, dc7 = 0xffffffff, dc15 = 0xffffffff, AND c7 == 0x00000000 (OR 0xffffffff OR 0x80000000)!!
#   IF c7 == 0 AND c7' == 0xffffffff, THEN IN G_6:
#     a1' = c2 + (0xffffffff) + m9 = a1 - 1 (Δa1 = -1 -> hw = 1 WHEN a1 IS ODD!!)
#     d1' = ror(c13 ^ a1', 8) -> Δd1 HAS hw = 1!!
#     c1' = c8 + d1' -> Δc1 HAS hw = 1!!
#     b1' = ror((~c7) ^ c1', 12) -> Δb1 = ~ror(Δc1, 12)!!
#   WAIT A SECOND!! TEST IF G_3 HAS A SOLUTION WITH c7 == 0 (OR 0xffffffff, 0x80000000, 0x7fffffff) RIGHT NOW!!
print("\n=== TESTING SPECIAL c7 VALUES IN ALL-1 NOT G_3 (FOR Δa1(G_6) == ±1!!) ===", flush=True)
for name, val in [("0x00000000", 0), ("0xffffffff", M32), ("0x80000000", 0x80000000), ("0x7fffffff", 0x7fffffff)]:
    cnf2 = CNF32()
    a, b, c, d, mx, my = [cnf2.new_w() for _ in range(6)]
    mxp = cnf2.add_w(mx, cnf2.const_w(1))
    a1, b1, c1, d1 = cnf2.G_cnf(a, b, c, d, mx, my)
    a2, b2, c2, d2 = cnf2.G_cnf(a, b, c, d, mxp, my)
    cnf2.eq_w(a1, a2); cnf2.eq_w(c1, c2)
    cnf2.eq_w(b1, cnf2.const_w(val))
    for i in range(32):
        cnf2.cl.extend([[b1[i], b2[i]], [-b1[i], -b2[i]]])
        cnf2.cl.extend([[d1[i], d2[i]], [-d1[i], -d2[i]]])
    fn2 = f"/tmp/w103p_c7_{name}.cnf"
    with open(fn2, "w") as f:
        f.write(f"p cnf {cnf2.nv} {len(cnf2.cl)}\n")
        for cl in cnf2.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    r2 = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=10", fn2], capture_output=True, text=True)
    st = {10:"SAT", 20:"UNSAT"}.get(r2.returncode, "TO")
    print(f"  c7 == {name}, dc7=dc15=0xffffffff: {st}", flush=True)
    if st == "SAT":
        vals2 = {int(t) for ln in r2.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        def gw2(ws): return sum((1<<i) for i in range(32) if ws[i] in vals2)
        va,vb,vc,vd,vmx,vmy = gw2(a),gw2(b),gw2(c),gw2(d),gw2(mx),gw2(my)
        oo1 = G(va,vb,vc,vd,vmx,vmy); oo2 = G(va,vb,vc,vd,(vmx+1)&M32,vmy)
        assert oo1[1] == val and (oo1[1]^oo2[1])==M32 and (oo1[3]^oo2[3])==M32
        print(f"    *** BOOM!! FOUND c7={name} ALL-1 NOT G_3: in={[hex(x) for x in (va,vb,vc,vd,vmx,vmy)]}, c15=0x{oo1[3]:08x}!! ***", flush=True)
        # Measure random hw(G_6) when c7 == val and dc7 == 0xffffffff!!
        mg6 = 128
        for _ in range(200000):
            c2,c8,c13,m9,m14 = [random.getrandbits(32) for _ in range(5)]
            g6A = G(c2,oo1[1],c8,c13,m9,m14); g6B = G(c2,oo2[1],c8,c13,m9,m14)
            h6 = sum((g6A[k]^g6B[k]).bit_count() for k in range(4))
            if h6 < mg6: mg6 = h6; bg6 = [g6A[k]^g6B[k] for k in range(4)]
        print(f"    200k random G_6 (c7={name}, dc7=0xffffffff): min hw(G_6) = {mg6} | diffs = {[hex(x) for x in bg6]}!!", flush=True)
        json.dump({"name":name, "val":val, "g3_in":[va,vb,vc,vd,vmx,vmy], "o1":list(oo1), "o2":list(oo2)},
                  open(f"/home/devon/overnight_bt/wave103p_c7_{name}.json", "w"), indent=2)
