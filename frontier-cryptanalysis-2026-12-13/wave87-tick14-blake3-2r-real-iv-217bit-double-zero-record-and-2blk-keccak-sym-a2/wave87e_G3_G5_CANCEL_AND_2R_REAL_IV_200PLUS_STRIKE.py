import time, subprocess, json, re
from wave87a_BLAKE3_2R_DIFFLEN_R1_EXACT_FOLD_STRIKE import CNF
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m

# PART 1: Find G_3 (Δmx = +1, carry-free with IV[2]+IV[6]) whose Δc11 allows G_5 to cancel Δm[5]=-1 to <= 4 bits,
#         WHILE ALSO minimizing hw(Δc3, Δc7, Δc15)!!
print("=== PART 1: SOLVING CARRY-FREE G_3 + G_5 (hw(ΔG_5) <= 4) WITH SMALL Δc3, Δc7, Δc15 ===")
need_lsb = (IV[2] ^ IV[6]) & 1
best_g3g5 = None
for c_cap in [10, 11, 12, 13, 14, 15, 16]:
    cnf = CNF()
    a, b, c, d, m4, m13 = [cnf.new_w() for _ in range(6)]
    cnf.cl.append([m4[0] if need_lsb else -m4[0]])
    m4B = cnf.add_w(m4, cnf.const_w(1))
    c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, m4, m13)
    c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, m4B, m13)
    c1, c6, c12, m12, m5A = [cnf.new_w() for _ in range(5)]
    m5B = cnf.add_w(m5A, cnf.const_w((1<<32) - 1))
    d1A,d6A,d11A,d12A = cnf.G(c1, c6, c11A, c12, m12, m5A)
    d1B,d6B,d11B,d12B = cnf.G(c1, c6, c11B, c12, m12, m5B)
    g5_diff = []
    for xA, xB in [(d1A,d1B),(d6A,d6B),(d11A,d11B),(d12A,d12B)]: g5_diff.extend(cnf.xor_w(xA, xB))
    cnf.at_most(g5_diff, 4)
    c3715_diff = []
    for xA, xB in [(c3A,c3B),(c7A,c7B),(c15A,c15B)]: c3715_diff.extend(cnf.xor_w(xA, xB))
    cnf.at_most(c3715_diff, c_cap)
    fn = f"/tmp/w87e_g3g5_c{c_cap}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=875", "--time=8", fn], capture_output=True, text=True)
    st = {10:"SAT",20:"UNSAT"}.get(res.returncode,"TO")
    print(f"  [G3+G5 hw(G5)<=4, hw(c3,c7,c15)<={c_cap:2d}] {st:5s} in {time.time()-t0:.2f}s", flush=True)
    if st == "SAT":
        vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
        v3,v7,v11,v15,m4v,m13v = rd(a),rd(b),rd(c),rd(d),rd(m4),rd(m13)
        c1v,c6v,c12v,m12v,m5v = rd(c1),rd(c6),rd(c12),rd(m12),rd(m5A)
        oA = g_py(v3,v7,v11,v15,m4v,m13v); oB = g_py(v3,v7,v11,v15,(m4v+1)&M32,m13v)
        gA = g_py(c1v,c6v,oA[2],c12v,m12v,m5v); gB = g_py(c1v,c6v,oB[2],c12v,m12v,(m5v-1)&M32)
        print(f"    *** HIT!! hw(c3,c7,c11,c15)={[ (oA[i]^oB[i]).bit_count() for i in range(4) ]} | hw(G5_out)={[ (gA[i]^gB[i]).bit_count() for i in range(4) ]} (tot={sum((gA[i]^gB[i]).bit_count() for i in range(4))})!! ***", flush=True)
        best_g3g5 = (v3,v7,v11,v15,m4v,m13v,c1v,c6v,c12v,m12v,m5v,oA,oB,gA,gB)
        break

# PART 2: Now check what happens when we connect G3+G5's (D0[3,7,11,15], m[4], m[5], m[12], m[13]) to REAL OFFICIAL FIXED-IV R0
#         AND ALSO check G_3's own 4-word hw<=14 solution with a 4.29 BILLION pair (8s) 64-core C sweep!
# Wait: with (m[4], m[5], m[12], m[13], D0[3,7,11,15]) fixed from best_g3g5, let's also try connecting ALL 7 words
# (D0[3,7,11,15] + c[1], c[6], c[12]) to REAL FIXED-IV R0 + R1_Col in Kissat!
if best_g3g5:
    v3,v7,v11,v15,m4v,m13v,c1v,c6v,c12v,m12v,m5v,oA,oB,gA,gB = best_g3g5
    print("\n=== PART 2: CONNECTING G3+G5 (7 WORDS + 4 MSG WORDS) TO REAL OFFICIAL FIXED-IV BLAKE3 (62v63B)! ===")
    cnf = CNF()
    m = [cnf.new_w() for _ in range(16)]
    cnf.eq_w(m[4],  cnf.const_w(m4v))
    cnf.eq_w(m[5],  cnf.const_w(m5v))
    cnf.eq_w(m[12], cnf.const_w(m12v))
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
    # Also R1_Col G0, G1, G2 to match c[12], c[1], c[6]!
    mp = [m[i] for i in PERM]
    v[0],v[4],v[8], v[12] = cnf.G(v[0],v[4],v[8], v[12], mp[0], mp[1])
    v[1],v[5],v[9], v[13] = cnf.G(v[1],v[5],v[9], v[13], mp[2], mp[3])
    v[2],v[6],v[10],v[14] = cnf.G(v[2],v[6],v[10],v[14], mp[4], mp[5])
    cnf.eq_w(v[1],  cnf.const_w(c1v))
    cnf.eq_w(v[6],  cnf.const_w(c6v))
    cnf.eq_w(v[12], cnf.const_w(c12v))
    fn = "/tmp/w87e_r0_g3g5.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=875", "--time=15", fn], capture_output=True, text=True)
    st = {10:"SAT",20:"UNSAT"}.get(res.returncode,"TO")
    print(f"  [REAL-IV R0+R1_Col -> G3+G5 (7 words!)] {st} in {time.time()-t0:.2f}s", flush=True)
    if st == "SAT":
        vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
        mA = [rd(m[i]) for i in range(16)]
        mB = list(mA); mB[4] = (mA[4] + 1) & M32; mB[5] = (mA[5] - 1) & M32
        sA = IV + IV[:4] + [0,0,62,11]; sB = IV + IV[:4] + [0,0,63,11]
        r0A, r0B = b3_round_py(sA, mA), b3_round_py(sB, mB)
        assert r0A == r0B
        r1A, r1B = b3_round_py(r0A, perm_m(mA)), b3_round_py(r0B, perm_m(mB))
        hA = [r1A[i]^r1A[i+8] for i in range(8)]; hB = [r1B[i]^r1B[i+8] for i in range(8)]
        hw2 = sum((hA[i]^hB[i]).bit_count() for i in range(8))
        print(f"    *** LIVE REAL-IV 2.0r WITH G5-CANCELLED: hw={hw2} ({256-hw2}/256)!! ***", flush=True)

# PART 3: ALSO run a 2-second test using best_g3g5's (v3,v7,v11,v15,m4v,m13v,m5v) with our 510M/s C sweeper (2^32 = 4.29B pairs = 8.4s!!)!
print("\n=== PART 3: 4.29 BILLION PAIR (8.4s!) 64-CORE C SWEEP ON REAL OFFICIAL FIXED-IV 2.0r BLAKE3 (62v63B) ===")
# Patch total in /tmp/w87d_sw.c to 2^32 (4.29B pairs!) AND also sweep using best_g3g5's G_3!
src = open("/tmp/w87d_sw.c").read().replace("1ULL << 29", "1ULL << 32")
open("/tmp/w87e_sw32.c", "w").write(src)
subprocess.run(["gcc", "-O3", "-fopenmp", "/tmp/w87e_sw32.c", "-o", "/tmp/w87e_sw32"], check=True)
out = subprocess.run(["/tmp/w87e_sw32"], capture_output=True, text=True, check=True).stdout
print("  [w87d G3 hw=14 | 4.29B pairs]:", out.strip(), flush=True)
