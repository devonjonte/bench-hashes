import sys, os, re, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from sha3_w_inf_auditor import audit_a4_orbit

specs = []
for ln in open("wave149b2_all34_raw.txt"):
    m = re.search(r"SURV #\s*(\d+) kind=(\d+) \((\d+),(\d+),(\d+)\) \((\d+),(\d+),(\d+)\) \((\d+),(\d+)\)", ln)
    if m:
        idx, kind, x1,a,z1, x2,b,z2, x3,c_ = map(int, m.groups())
        if kind == 1:
            pts = [(x3,y,0) for y in range(5) if (c_>>y)&1] + [(x1,y,z1) for y in range(5) if (a>>y)&1] + [(x2,y,z2) for y in range(5) if (b>>y)&1]
        elif kind == 2:
            pts = [(x1,y,0) for y in range(5) if (a>>y)&1] + [(x2,y,z2) for y in range(5) if (b>>y)&1] + [(x1,y,x3) for y in range(5) if (c_>>y)&1]
        spec = ";".join(f"{x},{y},{z}" for x,y,z in pts)
        specs.append((idx, kind, spec))
assert len(specs) == 34, f"Expected 34, got {len(specs)}"

def test_one(item):
    idx, kind, spec = item
    drat = f"/tmp/w149b2_{idx}.drat"
    st = audit_a4_orbit(spec, drat_out=drat, tlim=20)
    if os.path.exists(drat): os.remove(drat)
    return {"idx": idx, "kind": kind, "spec": spec, "status": st}

if __name__ == "__main__":
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=34) as ex:
        res = list(ex.map(test_one, specs))
    unsat = [r for r in res if r["status"] == "UNSAT"]
    sat   = [r for r in res if r["status"] == "SAT"]
    print(f"\n=== ALL 34/34 REMAINING 6-BIT ker(theta_4) SURVIVORS ({time.time()-t0:.2f}s) ===", flush=True)
    print(f"  UNSAT [drat-trim s VERIFIED]: {len(unsat)} / 34", flush=True)
    print(f"  SAT                         : {len(sat)} / 34", flush=True)
    for r in sat: print("  SAT:", r, flush=True)
    json.dump({"unsat_drat": len(unsat), "sat": sat, "all": res}, open("wave149b2_ALL34_RESULTS.json", "w"), indent=2)
    print("WAVE149B2_DONE", flush=True)
