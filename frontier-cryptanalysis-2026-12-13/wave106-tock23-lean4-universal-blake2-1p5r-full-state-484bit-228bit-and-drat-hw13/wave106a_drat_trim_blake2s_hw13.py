import time, subprocess, hashlib, json
from wave105b_BLAKE2B_2R_FLOOR_AND_3R_3P5R_4R_DISTINGUISHER import CNFW

cnf = CNFW(32)
a, b, c, d, mx, my = [cnf.new_w() for _ in range(6)]
mxp = cnf.add_w(mx, cnf.const_w(1))
o1 = cnf.G_cnf(a, b, c, d, mx, my, (16, 12, 8, 7))
o2 = cnf.G_cnf(a, b, c, d, mxp, my, (16, 12, 8, 7))
diffs = sum((cnf.xor_w(o1[j], o2[j]) for j in range(4)), [])
cnf.at_most(diffs, 13)
fn_c = "/tmp/w106_b2s_hw13.cnf"; fn_d = "/tmp/w106_b2s_hw13.drat"
with open(fn_c, "w") as f:
    f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
    for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
t0 = time.time()
rk = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", fn_c, fn_d], capture_output=True, text=True)
assert rk.returncode == 20
t_sat = time.time() - t0
t1 = time.time()
rd = subprocess.run(["/home/devon/arx-sat-bin/drat-trim", fn_c, fn_d], capture_output=True, text=True)
assert rd.returncode == 0 and "s VERIFIED" in rd.stdout, rd.stdout
t_drat = time.time() - t1
rec = {"tag": "blake2s_G_d1_hw13", "vars": cnf.nv, "clauses": len(cnf.cl),
       "t_sat": round(t_sat, 3), "t_drat": round(t_drat, 3),
       "cnf_sha256": hashlib.sha256(open(fn_c, "rb").read()).hexdigest(),
       "drat_sha256": hashlib.sha256(open(fn_d, "rb").read()).hexdigest()}
print("[DRAT-TRIM PASS]", rec, flush=True)
json.dump(rec, open("/home/devon/overnight_bt/wave106a_drat_receipt.json", "w"), indent=2)
