#!/usr/bin/env python3
"""Audit ALL 718/718 trails of Fold128_Quad_HR3 in Z3 across 48 parallel workers!"""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/breakthroughs/bt1_arx_hulls")
sys.path.insert(0, "/home/devon/exp_v5")
import bt1_folded_hulls as bf
import bt1_hull_enum as base

def audit_chunk(args):
    mode, num_hr, fold_words, din, dy, dmsg, chunk = args
    return bf.z3_audit_folded(mode, num_hr, fold_words, din, dy, dmsg, chunk, max_check=len(chunk))

def main():
    d = json.load(open("/home/devon/breakthroughs/bt1_arx_hulls/bt1_folded_hulls.json"))
    q3 = [x for x in d if x["name"] == "Fold128_Quad_HR3"][0]
    din = [int(h, 16) for h in q3["din"]]
    dy  = [int(h, 16) for h in q3["dy"]]
    dmsg = [int(h, 16) for h in q3["dmsg"]]
    t0 = time.monotonic()
    cnf2, _, _, _, _, proj2, w2 = bf.build_folded_diff("quad_coll", 3, 4, fixed_in=din, fixed_dy=dy, fixed_msg=dmsg)
    shells, trails = base.run_allsat_shells(cnf2, proj2, w2, 32, 40, max_per_shell=25000, timeout_sec=120.0, dump_max=1000)
    print(f"Enumerated {len(trails)} trails in {time.monotonic()-t0:.1f}s (expected 718)", flush=True)
    # Partition across 48 workers
    n_workers = 48
    chunks = [trails[i::n_workers] for i in range(n_workers) if trails[i::n_workers]]
    t1 = time.monotonic()
    tot = {"checked": 0, "sat": 0, "ghost": 0, "unknown": 0}
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for r in ex.map(audit_chunk, [("quad_coll", 3, 4, din, dy, dmsg, ch) for ch in chunks]):
            for k in tot: tot[k] += r[k]
    dt = time.monotonic() - t1
    print(f"ALL-718 Z3 AUDIT DONE in {dt:.1f}s: {tot}", flush=True)
    json.dump({"n_trails": len(trails), "shells": shells, "z3_all718": tot, "z3_time_s": round(dt, 2)},
              open("/home/devon/paper_a_hulls/exp7_z3_all718.json", "w"), indent=2)

if __name__ == "__main__":
    main()