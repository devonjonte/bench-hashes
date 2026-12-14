import time, subprocess, hashlib, json
from wave97b_BLAKE3_2R_G4G6_EXACT_HW0_HUNT import CNF32

def gen_and_verify_drat(tag, d_val, k_bound):
    cnf = CNF32()
    a, bb, c, d, mx, my = [cnf.new_w() for _ in range(6)]
    mxp = cnf.add_w(mx, cnf.const_w(d_val))
    a1, b1, c1, d1 = cnf.G_cnf(a, bb, c, d, mx, my)
    a2, b2, c2, d2 = cnf.G_cnf(a, bb, c, d, mxp, my)
    cnf.eq_w(a1, a2); cnf.eq_w(c1, c2)
    if k_bound < 64:
        db = cnf.xor_w(b1, b2); dd = cnf.xor_w(d1, d2)
        cnf.at_most(db + dd, k_bound)
    fn_cnf = f"/tmp/w104_{tag}.cnf"
    fn_drat = f"/tmp/w104_{tag}.drat"
    with open(fn_cnf, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    rk = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", fn_cnf, fn_drat], capture_output=True, text=True)
    assert rk.returncode == 20, f"{tag} not UNSAT ({rk.returncode})"
    t_sat = time.time() - t0
    t1 = time.time()
    rd = subprocess.run(["/home/devon/arx-sat-bin/drat-trim", fn_cnf, fn_drat], capture_output=True, text=True)
    assert rd.returncode == 0 and "s VERIFIED" in rd.stdout, f"{tag} drat-trim FAIL: {rd.stdout}"
    t_drat = time.time() - t1
    h_cnf = hashlib.sha256(open(fn_cnf, "rb").read()).hexdigest()
    h_drat = hashlib.sha256(open(fn_drat, "rb").read()).hexdigest()
    return {"tag": tag, "vars": cnf.nv, "clauses": len(cnf.cl), "t_sat": round(t_sat, 3),
            "t_drat": round(t_drat, 3), "cnf_sha256": h_cnf, "drat_sha256": h_drat}

# Verify ALL 27/32 b in [5..31] via drat-trim!
all27 = []
for b in range(5, 32):
    r = gen_and_verify_drat(f"c3c11_b{b}", 1 << b, 64)
    all27.append(r)
print(f"[DRAT-TRIM PASS] ALL 27/27 b in [5..31] (d = 2^5 .. 2^31) VERIFIED UNSAT by drat-trim! (b=5: {all27[0]})", flush=True)
r52 = gen_and_verify_drat("c3c11_d1_hw52", 1, 52)
print(f"[DRAT-TRIM PASS] d=1 hw(dc7)+hw(dc15)<=52 VERIFIED UNSAT by drat-trim! ({r52})", flush=True)
json.dump({"b5_to_31_all27": all27, "d1_hw52": r52},
          open("/home/devon/overnight_bt/wave104a_drat_receipts.json", "w"), indent=2)
