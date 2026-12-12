#!/usr/bin/env python3
"""WAVE-21 BREAKTHROUGH 57 (CLEAN 100% EXACT JSON ARCHIVE FOR 15, 16, 17, & 18/20-STEP SHA-1 ROUND 2!!):
Saves exact non-timeout shells for 15s (840 trails), 16s (2,976 trails), 17s (640 trails: EXACT 0 FIPS vs +12.34b K1=0!),
and 18s (90% of full SHA-1 Round 2! 256 trails: +128/-128 = EXACT 0 vs Parseval +8.00b)!"""
import json, os, sys, time, subprocess
sys.path.insert(0, os.path.expanduser("~/overnight_bt"))
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import wta_sha1_r2_full20_fast as f20
import signed_arx_core as core

KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")
gin15  = [0x01000006, 0x20000018, 0x20000006, 0x20000006, 0x20000000]
gout15 = [0x00060000, 0x60002001, 0x44410000, 0x52320000, 0x44440001]

def extend_bwd(k):
    for wc in range(0, 24):
        cnf, s_in, _, _, wv = f20.build_sha1_r2_lin(k, bound=wc, fixed_out=gin15, with_K1=False)
        p = f"/tmp/w21s_b_{k}_{wc}.cnf"; cnf.write_dimacs(p)
        r = subprocess.run([KISSAT, "--time=10", p], capture_output=True, text=True)
        if r.returncode == 10:
            vals = {abs(int(t)): (int(t)>0) for l in r.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
            return [sum((1<<b) for b in range(32) if vals.get(s_in[i][b], False)) for i in range(5)]

specs = [
    (15, gin15,         gout15, 25, 27),
    (16, extend_bwd(1), gout15, 31, 33),
    (17, extend_bwd(2), gout15, 37, 38),
    (18, extend_bwd(3), gout15, 47, 47),
]
out = {}
for ns, gin, gout, wlo, whi in specs:
    cnf, _, _, proj, wv = f20.build_sha1_r2_lin(ns, fixed_in=gin, fixed_out=gout, with_K1=True)
    t0 = time.time()
    sh, tr = core.run_allsat_dump_all(cnf, proj, wv, wlo, whi, max_per_shell=10000, timeout_sec=35.0)
    nz = [(s["w"], s["count"], s["status"]) for s in sh if s["count"] > 0]
    assert all(s["status"] == "EXACT" for s in sh), f"Non-exact shell at {ns}s: {nz}"
    ev_f = f20.eval_trails(tr, ns, f20.K1_FIPS)
    ev_z = f20.eval_trails(tr, ns, 0)
    print(f"[{ns:2d}/20s EXACT ({len(tr):4d} trails, {time.time()-t0:.2f}s)] shells={nz} | Parseval=2^-{ev_f['pars_bits']:.2f} | "
          f"FIPS={ev_f['signed_cor']:+.3e} (2^-{ev_f['signed_bits']:.2f}, +{ev_f['pos']}/-{ev_f['neg']}) | "
          f"K=0={ev_z['signed_cor']:+.3e} (2^-{ev_z['signed_bits']:.2f}, +{ev_z['pos']}/-{ev_z['neg']})", flush=True)
    out[f"sha1_r2_{ns}s"] = {"nsteps": ns, "w_min": wlo, "w_max": whi, "gin": gin, "gout": gout,
                             "shells": nz, "n_exact": len(tr), "parseval_bits": ev_f["pars_bits"],
                             "fips": ev_f, "zero": ev_z}
open("/home/devon/overnight_bt/wave21_sha1_r2_15_to_18_exact.json", "w").write(json.dumps(out, indent=2))
print("SAVED wave21_sha1_r2_15_to_18_exact.json CLEANLY!!")
