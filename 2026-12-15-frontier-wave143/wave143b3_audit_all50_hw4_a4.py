import sys, os, re, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from sha3_w_inf_auditor import audit_a4_orbit, RHO, W_DX

specs = []
for ln in open("wave143b3_all50_raw.txt"):
    m = re.search(r"SURV #\s*(\d+):\s*(.+)", ln)
    if m:
        pts_str = m.group(2).strip().replace("(", "").replace(")", "")
        specs.append((int(m.group(1)), pts_str))
assert len(specs) == 50, f"Expected 50 survivors, got {len(specs)}"

def test_one(item):
    idx, spec = item
    drat = f"/tmp/w143b3_hw4_{idx}.drat"
    t0 = time.time()
    st = audit_a4_orbit(spec, drat_out=drat, tlim=30)
    dt = time.time() - t0
    if os.path.exists(drat): os.remove(drat)
    # Also compute hw(B4) and W_4 for context
    pts = [tuple(map(int, p.split(","))) for p in spec.split(";")]
    A4 = [[0]*5 for _ in range(5)]
    for x,y,z in pts: A4[x][y] ^= (1<<z)
    C4 = [A4[x][0]^A4[x][1]^A4[x][2]^A4[x][3]^A4[x][4] for x in range(5)]
    rol64 = lambda v, r: ((v<<r)|(v>>(64-r))) & ((1<<64)-1) if r else v
    D4 = [C4[(x-1)%5] ^ rol64(C4[(x+1)%5], 1) for x in range(5)]
    B4 = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): B4[y][(2*x+3*y)%5] = rol64(A4[x][y] ^ D4[x], RHO[x][y])
    hb4 = sum(B4[x][y].bit_count() for x in range(5) for y in range(5))
    w4 = sum(W_DX[sum((((B4[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
    return {"idx": idx, "spec": spec, "status": st, "sec": round(dt, 4), "hw_B4": hb4, "W_4": w4}

if __name__ == "__main__":
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=50) as ex:
        res = list(ex.map(test_one, specs))
    unsat = [r for r in res if r["status"] == "UNSAT"]
    sat   = [r for r in res if r["status"] == "SAT"]
    other = [r for r in res if r["status"] not in ("UNSAT", "SAT")]
    print(f"\n=== EXACT W=inf AUDIT OF ALL 50/50 hw(ΔA_4)=4 SURVIVORS FROM 272.04 BILLION STATES ({time.time()-t0:.2f}s) ===", flush=True)
    print(f"  UNSAT [drat-trim s VERIFIED]: {len(unsat)} / 50", flush=True)
    print(f"  SAT                         : {len(sat)} / 50", flush=True)
    print(f"  OTHER/TO                    : {len(other)} / 50", flush=True)
    if sat:
        sat.sort(key=lambda r: r["W_4"])
        for r in sat[:15]: print("  SAT SURVIVOR:", r, flush=True)
    json.dump({"total_hw4_states": 272043839600, "kv_killed_orbits": 4250689950, "survivors": 50,
               "unsat_drat_cnt": len(unsat), "sat_cnt": len(sat), "results": res},
              open("wave143b3_ALL50_HW4_RESULTS.json", "w"), indent=2)
    print("WAVE143B3_DONE", flush=True)
