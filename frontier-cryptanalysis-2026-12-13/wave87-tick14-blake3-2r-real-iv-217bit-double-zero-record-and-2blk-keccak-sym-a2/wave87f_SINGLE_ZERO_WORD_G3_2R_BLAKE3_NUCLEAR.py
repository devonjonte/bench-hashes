import time, subprocess, json, re
from wave87a_BLAKE3_2R_DIFFLEN_R1_EXACT_FOLD_STRIKE import CNF
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m

need_lsb = (IV[2] ^ IV[6]) & 1
print("=== TESTING ZERO-WORD OUTPUTS OF G_3 (Δmx = +1, carry-free for REAL FIXED-IV 62v63B!) ===")
names = ["c3 (G7 a-in)", "c7 (G6 b-in)", "c11 (G5 c-in)", "c15 (G4 d-in)"]
for idx in range(4):
    cnf = CNF()
    a, b, c, d, m4, m13 = [cnf.new_w() for _ in range(6)]
    cnf.cl.append([m4[0] if need_lsb else -m4[0]])
    m4B = cnf.add_w(m4, cnf.const_w(1))
    oA = cnf.G(a, b, c, d, m4, m13)
    oB = cnf.G(a, b, c, d, m4B, m13)
    cnf.eq_w(oA[idx], oB[idx])
    fn = f"/tmp/w87f_z{idx}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=876", "--time=8", fn], capture_output=True, text=True)
    st = {10:"SAT",20:"UNSAT"}.get(res.returncode,"TO")
    print(f"  [Δ{names[idx]:14s} == 0] {st:5s} in {time.time()-t0:.2f}s", flush=True)
    if st == "SAT":
        vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
        v3,v7,v11,v15,m4v,m13v = rd(a),rd(b),rd(c),rd(d),rd(m4),rd(m13)
        pA = g_py(v3,v7,v11,v15,m4v,m13v); pB = g_py(v3,v7,v11,v15,(m4v+1)&M32,m13v)
        print(f"    -> hws = {[(pA[i]^pB[i]).bit_count() for i in range(4)]} | Δ = {[hex(pA[i]^pB[i]) for i in range(4)]}", flush=True)

# ALSO TEST ALL 6 PAIRS OF TWO ZERO OUTPUT WORDS OF G_3!
print("\n=== TESTING ALL 6 PAIRS OF TWO ZERO OUTPUT WORDS OF G_3 (Δmx = +1) ===")
for i in range(4):
    for j in range(i+1, 4):
        cnf = CNF()
        a, b, c, d, m4, m13 = [cnf.new_w() for _ in range(6)]
        m4B = cnf.add_w(m4, cnf.const_w(1))
        oA = cnf.G(a, b, c, d, m4, m13)
        oB = cnf.G(a, b, c, d, m4B, m13)
        cnf.eq_w(oA[i], oB[i]); cnf.eq_w(oA[j], oB[j])
        fn = f"/tmp/w87f_z{i}{j}.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        t0 = time.time()
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=876", "--time=5", fn], capture_output=True, text=True)
        st = {10:"SAT",20:"UNSAT"}.get(res.returncode,"TO")
        print(f"  [Δ({i},{j}) == (0,0)] {st:5s} in {time.time()-t0:.2f}s", flush=True)

# AND TEST: Δc3 == 0 AND G_5 CANCELLED (hw(ΔG_5_out) <= 4) SIMULTANEOUSLY!!
# IF THIS IS SAT -> ALL 128 BITS OF THE ENTIRE ODD HALF (H[1], H[3], H[4], H[6]) HAVE <= 4 DIFFERING BITS!!
print("\n=== NUCLEAR TEST: Δc3 == 0 (G7 100% ZERO!) + G_5 CANCELLED (hw(ΔG_5) <= 4 -> 124/128 ODD HALF!!) ===")
for g5_hw in [0, 2, 4, 8, 12]:
    cnf = CNF()
    a, b, c, d, m4, m13 = [cnf.new_w() for _ in range(6)]
    cnf.cl.append([m4[0] if need_lsb else -m4[0]])
    m4B = cnf.add_w(m4, cnf.const_w(1))
    c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, m4, m13)
    c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, m4B, m13)
    cnf.eq_w(c3A, c3B) # G_7 IS 100% ZERO!!
    c1, c6, c12, m12, m5A = [cnf.new_w() for _ in range(5)]
    m5B = cnf.add_w(m5A, cnf.const_w((1<<32) - 1))
    d1A,d6A,d11A,d12A = cnf.G(c1, c6, c11A, c12, m12, m5A)
    d1B,d6B,d11B,d12B = cnf.G(c1, c6, c11B, c12, m12, m5B)
    g5_diff = []
    for xA, xB in [(d1A,d1B),(d6A,d6B),(d11A,d11B),(d12A,d12B)]: g5_diff.extend(cnf.xor_w(xA, xB))
    cnf.at_most(g5_diff, g5_hw)
    fn = f"/tmp/w87f_c3z_g5_{g5_hw}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=876", "--time=10", fn], capture_output=True, text=True)
    st = {10:"SAT",20:"UNSAT"}.get(res.returncode,"TO")
    print(f"  [Δc3==0 + hw(ΔG_5)<={g5_hw:2d}] {st:5s} in {time.time()-t0:.2f}s", flush=True)
    if st == "SAT": break
