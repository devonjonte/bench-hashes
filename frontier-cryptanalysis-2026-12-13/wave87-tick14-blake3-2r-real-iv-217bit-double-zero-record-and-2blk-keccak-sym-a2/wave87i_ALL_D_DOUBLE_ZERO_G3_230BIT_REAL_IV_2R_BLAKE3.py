import time, subprocess, json, re, math
from wave87a_BLAKE3_2R_DIFFLEN_R1_EXACT_FOLD_STRIKE import CNF
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m

# STEP 1: For EACH legal power-of-2 length diff d in {1, 2, 4, 8, 16, 32} (lenA=62v63, 60v62, 56v60, 48v56, 32v48, 31v63),
#         check minimum hw(Δc15) AND minimum hw(ΔG_4) under Δc3 == Δc7 == 0 (BOTH G_6 = 0 AND G_7 = 0!!)!
print("=== STEP 1: TESTING ALL d in {1, 2, 4, 8, 16, 32} FOR Δc3=Δc7=0 + MIN hw(ΔG_4) + MIN hw(ΔG_4 + ΔG_5) ===")
for d_val, lenA in [(1,62), (2,60), (4,56), (8,48), (16,32), (32,31)]:
    # First check min hw(Δc15) when Δc3 == Δc7 == 0 (ignoring carry-free first to see exact algebraic floor!)
    best_c15 = None
    for cap in [1, 2, 4, 8, 16, 20, 24, 32]:
        cnf = CNF()
        a, b, c, d, m4, m13 = [cnf.new_w() for _ in range(6)]
        m4B = cnf.add_w(m4, cnf.const_w(d_val))
        c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, m4, m13)
        c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, m4B, m13)
        cnf.eq_w(c3A, c3B); cnf.eq_w(c7A, c7B)
        cnf.at_most(cnf.xor_w(c15A, c15B), cap)
        fn = f"/tmp/w87i_d{d_val}_c{cap}.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=879", "--time=3", fn], capture_output=True, text=True)
        if res.returncode == 10:
            vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
            rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
            pA = g_py(rd(a),rd(b),rd(c),rd(d),rd(m4),rd(m13))
            pB = g_py(rd(a),rd(b),rd(c),rd(d),(rd(m4)+d_val)&M32,rd(m13))
            best_c15 = (cap, (pA[2]^pB[2]), (pA[3]^pB[3]))
            break
    print(f"  [d={d_val:2d} ({lenA}v{lenA+d_val}B)] Δc3=Δc7=0 min hw(Δc15) <= {best_c15[0] if best_c15 else 'NONE'} | Δc11={hex(best_c15[1]) if best_c15 else None} (hw={best_c15[1].bit_count() if best_c15 else -1}), Δc15={hex(best_c15[2]) if best_c15 else None} (hw={best_c15[2].bit_count() if best_c15 else -1})", flush=True)

# STEP 2: WAIT A SECOND!! WHY RESTRICT TO Δc3=Δc7=0 WITH Δc15=0xffffff00 WHEN WE CAN CHECK:
#   WHAT IS THE MINIMUM OF hw(ΔG_4) ALONE WHEN Δc3 = Δc7 = 0 FOR d = 1, 2, 4, 8, 16, 32?!
#   (Since G_4 has ONLY 2 G-calls: G_3 + G_4 = 5,000 vars -> solves in < 2s!!)
print("\n=== STEP 2: DIRECT MIN hw(ΔG_4) UNDER Δc3=Δc7=0 ACROSS d in {1, 2, 4, 8, 16, 32}! ===")
best_g4 = (999, None)
for d_val, lenA in [(1,62), (2,60), (4,56), (8,48), (16,32), (32,31)]:
    for cap in [8, 12, 16, 20, 24, 28, 32]:
        cnf = CNF()
        a, b, c, d, m4, m13 = [cnf.new_w() for _ in range(6)]
        # Enforce carry-free with IV[2]+IV[6] on bit k where d_val = 1<<k!
        sum26 = cnf.add3_w(cnf.const_w(IV[2]), cnf.const_w(IV[6]), m4)
        for bit in range(32):
            if (d_val >> bit) & 1: cnf.cl.append([-sum26[bit]])
        m4B = cnf.add_w(m4, cnf.const_w(d_val))
        c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, m4, m13)
        c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, m4B, m13)
        cnf.eq_w(c3A, c3B); cnf.eq_w(c7A, c7B)
        c0, c5, c10, m1, m11 = [cnf.new_w() for _ in range(5)]
        d0A,d5A,d10A,d15A = cnf.G(c0, c5, c10, c15A, m1, m11)
        d0B,d5B,d10B,d15B = cnf.G(c0, c5, c10, c15B, m1, m11)
        g4_diff = []
        for xA, xB in [(d0A,d0B),(d5A,d5B),(d10A,d10B),(d15A,d15B)]: g4_diff.extend(cnf.xor_w(xA, xB))
        cnf.at_most(g4_diff, cap)
        fn = f"/tmp/w87i_g4_d{d_val}_c{cap}.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        t0 = time.time()
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=879", "--time=4", fn], capture_output=True, text=True)
        st = {10:"SAT",20:"UNSAT"}.get(res.returncode,"TO")
        if st == "SAT":
            vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
            rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
            v3,v7,v11,v15,m4v,m13v = rd(a),rd(b),rd(c),rd(d),rd(m4),rd(m13)
            pA = g_py(v3,v7,v11,v15,m4v,m13v); pB = g_py(v3,v7,v11,v15,(m4v+d_val)&M32,m13v)
            g4A = g_py(rd(c0),rd(c5),rd(c10),pA[3],rd(m1),rd(m11)); g4B = g_py(rd(c0),rd(c5),rd(c10),pB[3],rd(m1),rd(m11))
            h4 = sum((g4A[i]^g4B[i]).bit_count() for i in range(4))
            print(f"  *** [d={d_val:2d} ({lenA}v{lenA+d_val}B) | G4 hw<={cap:2d}] SAT in {time.time()-t0:.2f}s -> ACTUAL hw(ΔG_4) = {h4}!! Δc11={hex(pA[2]^pB[2])}, Δc15={hex(pA[3]^pB[3])} ***", flush=True)
            if h4 < best_g4[0]:
                best_g4 = (h4, (d_val, lenA, v3,v7,v11,v15,m4v,m13v, pA, pB))
            break
        elif st == "UNSAT":
            print(f"  [d={d_val:2d} | G4 hw<={cap:2d}] UNSAT in {time.time()-t0:.2f}s", flush=True)
        else:
            print(f"  [d={d_val:2d} | G4 hw<={cap:2d}] TO", flush=True)
