import time, subprocess, json, re
from wave87a_BLAKE3_2R_DIFFLEN_R1_EXACT_FOLD_STRIKE import CNF
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m

need_lsb = (IV[2] ^ IV[6]) & 1
print("=== STEP 1: WITH Δc3 == 0 AND Δc7 == 0 (BOTH G_6 & G_7 100% ZERO!!), MINIMIZE hw(Δc11, Δc15) & hw(ΔG_4) + hw(ΔG_5)!! ===")

# First check what Δc11, Δc15 look like under Δc3 == 0 AND Δc7 == 0!
for hw_c15 in [1, 2, 3, 4, 8, 16]:
    cnf = CNF()
    a, b, c, d, m4, m13 = [cnf.new_w() for _ in range(6)]
    cnf.cl.append([m4[0] if need_lsb else -m4[0]])
    m4B = cnf.add_w(m4, cnf.const_w(1))
    c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, m4, m13)
    c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, m4B, m13)
    cnf.eq_w(c3A, c3B); cnf.eq_w(c7A, c7B)
    cnf.at_most(cnf.xor_w(c15A, c15B), hw_c15)
    fn = f"/tmp/w87g_z01_c15_{hw_c15}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=877", "--time=5", fn], capture_output=True, text=True)
    st = {10:"SAT",20:"UNSAT"}.get(res.returncode,"TO")
    print(f"  [Δc3=Δc7=0 | hw(Δc15)<={hw_c15:2d}] {st:5s} in {time.time()-t0:.2f}s", end="", flush=True)
    if st == "SAT":
        vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
        pA = g_py(rd(a),rd(b),rd(c),rd(d),rd(m4),rd(m13))
        pB = g_py(rd(a),rd(b),rd(c),rd(d),(rd(m4)+1)&M32,rd(m13))
        print(f" -> Δc11={hex(pA[2]^pB[2])} (hw={(pA[2]^pB[2]).bit_count()}), Δc15={hex(pA[3]^pB[3])} (hw={(pA[3]^pB[3]).bit_count()})", flush=True)
        break
    else: print(flush=True)

# NOW DIRECTLY SOLVE: Δc3 == 0 AND Δc7 == 0 (SO G_6 == 0 AND G_7 == 0!!) AND MINIMIZE TOTAL 256-BIT 2.0r FOLDED WEIGHT
#   hw(ΔH_2r) = hw(ΔG_4) + hw(ΔG_5)!! (ONLY 3 G-CALLS TOTAL: G_3, G_4, G_5 = TINY 7,500-VAR CNF!!)
print("\n=== STEP 2: DIRECT 3-G-CALL (G_3 + G_4 + G_5) EXACT 256-BIT 2.0r WEIGHT WITH Δc3=Δc7=0!! ===")
best_r1 = None
for tot_hw in [0, 4, 8, 12, 16, 20, 24, 28, 32, 40]:
    cnf = CNF()
    a, b, c, d, m4, m13 = [cnf.new_w() for _ in range(6)]
    cnf.cl.append([m4[0] if need_lsb else -m4[0]])
    m4B = cnf.add_w(m4, cnf.const_w(1))
    c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, m4, m13)
    c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, m4B, m13)
    cnf.eq_w(c3A, c3B); cnf.eq_w(c7A, c7B)
    # G_4(c0, c5, c10, c15; m1, m11)
    c0, c5, c10, m1, m11 = [cnf.new_w() for _ in range(5)]
    d0A,d5A,d10A,d15A = cnf.G(c0, c5, c10, c15A, m1, m11)
    d0B,d5B,d10B,d15B = cnf.G(c0, c5, c10, c15B, m1, m11)
    # G_5(c1, c6, c11, c12; m12, m5)
    c1, c6, c12, m12, m5A = [cnf.new_w() for _ in range(5)]
    m5B = cnf.add_w(m5A, cnf.const_w((1<<32) - 1))
    d1A,d6A,d11A,d12A = cnf.G(c1, c6, c11A, c12, m12, m5A)
    d1B,d6B,d11B,d12B = cnf.G(c1, c6, c11B, c12, m12, m5B)
    # Since G_6 == 0 and G_7 == 0 identically, the EXACT 256-bit 2.0r folded difference is LITERALLY
    #   (Δd0, Δd1, Δd10, Δd11, Δd12, Δd5, Δd6, Δd15) = ALL 8 OUTPUT WORDS OF G_4 AND G_5!!
    diff = []
    for xA, xB in [(d0A,d0B),(d5A,d5B),(d10A,d10B),(d15A,d15B),(d1A,d1B),(d6A,d6B),(d11A,d11B),(d12A,d12B)]:
        diff.extend(cnf.xor_w(xA, xB))
    cnf.at_most(diff, tot_hw)
    fn = f"/tmp/w87g_tot_{tot_hw}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=877", "--time=10", fn], capture_output=True, text=True)
    st = {10:"SAT",20:"UNSAT"}.get(res.returncode,"TO")
    print(f"  [Δc3=Δc7=0 | TOTAL 256-BIT 2.0r hw<={tot_hw:2d}] {st:5s} in {time.time()-t0:.2f}s", flush=True)
    if st == "SAT":
        vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
        pA = g_py(rd(a),rd(b),rd(c),rd(d),rd(m4),rd(m13))
        pB = g_py(rd(a),rd(b),rd(c),rd(d),(rd(m4)+1)&M32,rd(m13))
        g4A = g_py(rd(c0),rd(c5),rd(c10),pA[3],rd(m1),rd(m11)); g4B = g_py(rd(c0),rd(c5),rd(c10),pB[3],rd(m1),rd(m11))
        g5A = g_py(rd(c1),rd(c6),pA[2],rd(c12),rd(m12),rd(m5A)); g5B = g_py(rd(c1),rd(c6),pB[2],rd(c12),rd(m12),(rd(m5A)-1)&M32)
        h4 = sum((g4A[i]^g4B[i]).bit_count() for i in range(4))
        h5 = sum((g5A[i]^g5B[i]).bit_count() for i in range(4))
        print(f"    *** JACKPOT!! EXACT 2.0r TOTAL hw = {h4+h5} ({256-h4-h5}/256!!) [G4={h4}, G5={h5}, G6=0, G7=0] | Δc11={hex(pA[2]^pB[2])}, Δc15={hex(pA[3]^pB[3])} ***", flush=True)
        best_r1 = {"D0_col3": [rd(a),rd(b),rd(c),rd(d)], "m4": rd(m4), "m13": rd(m13),
                   "c0": rd(c0), "c5": rd(c5), "c10": rd(c10), "m1": rd(m1), "m11": rd(m11),
                   "c1": rd(c1), "c6": rd(c6), "c12": rd(c12), "m12": rd(m12), "m5": rd(m5A),
                   "oA": list(pA), "oB": list(pB), "h4": h4, "h5": h5}
        json.dump(best_r1, open("/home/devon/overnight_bt/wave87g_DOUBLE_ZERO_2R_SOL.json", "w"), indent=2)
        break
