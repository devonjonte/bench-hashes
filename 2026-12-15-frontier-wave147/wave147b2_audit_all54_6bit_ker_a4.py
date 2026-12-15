import sys, os, re, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from sha3_w_inf_auditor import audit_a4_orbit, RHO, W_DX

specs = []
for ln in open("wave147b2_all54_raw.txt"):
    m = re.search(r"SURV3C #\s*(\d+): x=\((\d+),(\d+),(\d+)\) m=\((\d+),(\d+),(\d+)\) z=\(0,(\d+),(\d+)\)", ln)
    if m:
        idx = int(m.group(1))
        x1,x2,x3, a,b,c_, z1,z2 = map(int, m.groups()[1:])
        pts = [(x1,y,0) for y in range(5) if (a>>y)&1] + [(x2,y,z1) for y in range(5) if (b>>y)&1] + [(x3,y,z2) for y in range(5) if (c_>>y)&1]
        spec = ";".join(f"{x},{y},{z}" for x,y,z in pts)
        specs.append((idx, spec, pts))
assert len(specs) == 54, f"Expected 54, got {len(specs)}"

def test_one(item):
    idx, spec, pts = item
    drat = f"/tmp/w147b2_6k_{idx}.drat"
    st = audit_a4_orbit(spec, drat_out=drat, tlim=20)
    if os.path.exists(drat): os.remove(drat)
    # Check if pts is a RHO-cycle (all 6 bits lie in 3 rows after rho+pi!)
    b_rows = set()
    for x, y, z in pts: b_rows.add(((2*x+3*y)%5, (z + RHO[x][y]) % 64))
    return {"idx": idx, "spec": spec, "status": st, "n_active_rows_B4": len(b_rows)}

if __name__ == "__main__":
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=54) as ex:
        res = list(ex.map(test_one, specs))
    sats = [r for r in res if r["status"] == "SAT"]
    unsats = [r for r in res if r["status"] == "UNSAT"]
    print(f"\n=== ALL 54/54 6-BIT (2+2+2) 3-COL ker(theta_4) ΔA_4 SURVIVORS FROM 2.62 BILLION STATES ({time.time()-t0:.2f}s) ===", flush=True)
    print(f"  UNSAT [drat-trim s VERIFIED]: {len(unsats)} / 54", flush=True)
    print(f"  SAT                         : {len(sats)} / 54", flush=True)
    for r in sats: print("  >>> SAT 6-BIT ker(theta_4) ΔA_4:", r, flush=True)
    json.dump({"total_3col_6bit_ker_states": 40960000 * 64, "kv_killed": 40959946, "survivors": 54,
               "unsat_drat": len(unsats), "sat_cnt": len(sats), "sats": sats, "all": res},
              open("wave147b2_ALL54_6BIT_KER_RESULTS.json", "w"), indent=2)
    print("WAVE147B2_DONE", flush=True)
