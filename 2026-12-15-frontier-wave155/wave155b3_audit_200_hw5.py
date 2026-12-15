import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from sha3_w_inf_auditor import audit_a4_orbit

def check_one(item):
    idx, spec = item
    st = audit_a4_orbit(spec, tlim=15)
    return {"idx": idx, "spec": spec, "status": st}

if __name__ == "__main__":
    items = []
    for line in open("wave155b3_hw5_200_surv.txt"):
        if not line.startswith("SURV "): continue
        spec = ";".join(line.split(":")[1].strip().split())
        items.append((len(items)+1, spec))
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=32) as ex:
        out = list(ex.map(check_one, items))
    dt = time.time() - t0
    sats = [r for r in out if r["status"] == "SAT"]
    unsats = [r for r in out if r["status"] == "UNSAT"]
    tos = [r for r in out if r["status"] not in ("SAT", "UNSAT")]
    print(f"AUDITED {len(out)} hw(ΔA_4)=5 (K,V) survivors in {dt:.2f}s | SAT={len(sats)} | UNSAT={len(unsats)} | TO={len(tos)}", flush=True)
    for r in sats[:10]:
        print("  *** HW=5 SAT WITNESS:", r, flush=True)
    json.dump({"total": len(out), "sat": sats, "n_unsat": len(unsats), "n_to": len(tos)}, open("wave155b3_RESULTS.json", "w"), indent=2)
