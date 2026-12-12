#!/usr/bin/env python3
import json, os, sys, time, subprocess
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import exp3_sha3_keccak_hulls as e3
import signed_arx_core as core

best = json.load(open("/home/devon/overnight_bt/wave12_k1600_2r_multitrail.json"))
gin, gout = best["gin"], best["gout"]
cnf, _, _, _, _, proj, wv = e3.build_keccak_lin(2, lane_bits=64, bound=None, fixed_in=gin, fixed_out=gout)
sh, tr = core.run_allsat_dump_all(cnf, proj, wv, 10, 18, max_per_shell=100, timeout_sec=15.0)
print(f"Dumped {len(tr)} trails in w<=18 (shells={[s for s in sh if s['count']>0]})", flush=True)
assert len(tr) == 2
for wt, bits in tr:
    bl = [(-proj[i] if bits[i] == "1" else proj[i]) for i in range(len(proj))]
    cnf.clauses.append(bl)
c_cnf = "/home/devon/overnight_bt/drat_certs/keccak1600_2r_constructive_allw.cnf"
c_drat = "/home/devon/overnight_bt/drat_certs/keccak1600_2r_constructive_allw.drat"
cnf.write_dimacs(c_cnf)
t0 = time.time()
r1 = subprocess.run(["/home/devon/arx-sat-bin/cadical", "--plain", "--binary=false", c_cnf, c_drat], capture_output=True, text=True, timeout=60)
print(f"Unconstrained CaDiCaL rc={r1.returncode} in {time.time()-t0:.3f}s!!", flush=True)
if r1.returncode == 20:
    r2 = subprocess.run(["/home/devon/arx-sat-bin/drat-trim", c_cnf, c_drat], capture_output=True, text=True, timeout=60)
    ok = "s VERIFIED" in r2.stdout
    ver = "s VERIFIED!!" if ok else "FAILED"
    print(f"[HISTORIC ALL-WEIGHTS CERT!!] keccak1600_2r_constructive_allw.drat ({os.path.getsize(c_drat)/1024:.1f} KiB): {ver}", flush=True)
