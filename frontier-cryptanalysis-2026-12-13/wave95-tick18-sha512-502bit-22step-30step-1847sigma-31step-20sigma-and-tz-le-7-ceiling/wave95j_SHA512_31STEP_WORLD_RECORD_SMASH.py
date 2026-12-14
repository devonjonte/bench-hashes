import subprocess, time, json
from wave95h_SHA512_MIN_NAF_DW21_DW22_AND_30STEP import CNF64, M64, H0, K512, ror64, s0_64, s1_64, sha512_compress

# Load wave95b_km2 winner (naf(dW21)=5, naf(dW22)=4)!
winners = json.load(open("/home/devon/overnight_bt/wave95h_sha512_min_naf_winners.json"))
w0 = winners[0]
m1 = [int(x, 16) for x in w0["m1"]]
m2 = [int(x, 16) for x in w0["m2"]]
assert sha512_compress(m1, 21) == sha512_compress(m2, 21)

# Compute fixed part of dW[23] = (s1(W21 + dW21) - s1(W21)) + (s0(m1[8] + dW8) - s0(m1[8])) + dW7
# Notice W[21] = s1(W[19]) + W[14] + s0(W[6]) + W[5], where W[14] is 100% FREE (same in m1 and m2 -> dW[14]=0)!
dW21 = int(w0["dw21"], 16)
dW7  = (m2[7] - m1[7]) & M64
dW8  = (m2[8] - m1[8]) & M64
fixed23 = ((s0_64((m1[8]+dW8)&M64) - s0_64(m1[8])) + dW7) & M64
print(f"wave95b_km2: dW21=0x{dW21:016x} (naf=5), dW22={w0['dw22']} (naf=4), fixed23=0x{fixed23:016x}")

# Ask Kissat for W21 (i.e., W[14]!) minimizing signed-digit weight of dW[23] = (s1(W21+dW21) - s1(W21)) + fixed23!
def cs1(cnf, X): return cnf.xor_w(cnf.xor_w(cnf.ror_w(X, 19), cnf.ror_w(X, 61)), X[6:] + [cnf.F]*6)
best_w21 = None; best_dw23 = None; best_k23 = 99
for k in range(0, 14):
    cnf = CNF64()
    W = cnf.new_w(); P = cnf.new_w(); N = cnf.new_w()
    D21 = [cnf.T if ((dW21>>i)&1) else cnf.F for i in range(64)]
    F23 = [cnf.T if ((fixed23>>i)&1) else cnf.F for i in range(64)]
    cnf.eq_w(cnf.add_w(cnf.add_w(cs1(cnf, cnf.add_w(W, D21)), F23), N), cnf.add_w(cs1(cnf, W), P))
    cnf.at_most(P + N, k)
    fn = f"/tmp/w95j_dw23_{k}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=3", fn], capture_output=True, text=True)
    st = {10:"SAT",20:"UNSAT"}.get(r.returncode,"TO")
    if st == "SAT":
        vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda X: sum(((1 if l in vals else 0) << i) for i, l in enumerate(X))
        best_w21, pv, nv = rd(W), rd(P), rd(N)
        best_dw23 = ((s1_64((best_w21+dW21)&M64) - s1_64(best_w21)) + fixed23) & M64
        assert best_dw23 == ((pv - nv) & M64)
        best_k23 = k
        print(f"  *** [W21 -> min naf(dW[23])] SAT at k={k} ({time.time()-t0:.2f}s)! W21=0x{best_w21:016x} -> dW[23]=0x{best_dw23:016x} (+0x{pv:016x} -0x{nv:016x}) ***", flush=True)
        break
    else:
        print(f"  [dW23 k<={k:2d}] {st} ({time.time()-t0:.2f}s)", flush=True)

# ALSO check if minimizing W[8] (with 58 free bits! Wait: e_9 doesn't affect 21-step closure as long as w9 = M8 - (d_9 + b1_9)!)
# Wait: changing w8 changes dW[8] = b1_8 - b2_8? NO! dW[8] depends on s1_8, s2_8 (BEFORE w8!), NOT w8!!
# OH!! MY!! GOD!! w8 DOES NOT CHANGE dW8 AT ALL — w8 IS 100% FREE IN s0(w8 + dW8) - s0(w8) + dW7!!
print("\n=== BONUS: w8 IS 100% FREE IN dW[23]!! JOINTLY SOLVING (w8, W21) -> dW[23] == 0!! ===")
for k in range(0, 6):
    cnf = CNF64()
    W8 = cnf.new_w(); W21 = cnf.new_w(); P = cnf.new_w(); N = cnf.new_w()
    D8  = [cnf.T if ((dW8>>i)&1) else cnf.F for i in range(64)]
    D7  = [cnf.T if ((dW7>>i)&1) else cnf.F for i in range(64)]
    D21 = [cnf.T if ((dW21>>i)&1) else cnf.F for i in range(64)]
    def cs0(X): return cnf.xor_w(cnf.xor_w(cnf.ror_w(X, 1), cnf.ror_w(X, 8)), X[7:] + [cnf.F]*7)
    # s1(W21+D21) + s0(W8+D8) + D7 + N == s1(W21) + s0(W8) + P
    lhs = cnf.add_w(cnf.add_w(cnf.add_w(cs1(cnf, cnf.add_w(W21, D21)), cs0(cnf.add_w(W8, D8))), D7), N)
    rhs = cnf.add_w(cnf.add_w(cs1(cnf, W21), cs0(W8)), P)
    cnf.eq_w(lhs, rhs)
    cnf.at_most(P + N, k)
    fn = f"/tmp/w95j_joint_dw23_{k}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=10", fn], capture_output=True, text=True)
    st = {10:"SAT",20:"UNSAT"}.get(r.returncode,"TO")
    if st == "SAT":
        vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda X: sum(((1 if l in vals else 0) << i) for i, l in enumerate(X))
        w8v, w21v, pv, nv = rd(W8), rd(W21), rd(P), rd(N)
        dw23 = (((s1_64((w21v+dW21)&M64) - s1_64(w21v)) + (s0_64((w8v+dW8)&M64) - s0_64(w8v)) + dW7) & M64)
        assert dw23 == ((pv - nv) & M64)
        print(f"  *** [JOINT (w8, W21) -> dW[23]] SAT at k={k} ({time.time()-t0:.2f}s)!! w8=0x{w8v:016x}, W21=0x{w21v:016x} -> dW[23]=0x{dw23:016x}!! ***", flush=True)
        json.dump({"w8": f"0x{w8v:016x}", "W21": f"0x{w21v:016x}", "dw23": f"0x{dw23:016x}", "k23": k,
                   "m1": w0["m1"], "m2": w0["m2"], "dw21": w0["dw21"], "dw22": w0["dw22"]},
                  open("/home/devon/overnight_bt/wave95j_joint_dw23_zero.json", "w"), indent=2)
        break
    else:
        print(f"  [JOINT dW23 k<={k}] {st} ({time.time()-t0:.2f}s)", flush=True)
