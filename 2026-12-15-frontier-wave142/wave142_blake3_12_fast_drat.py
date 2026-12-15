import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from blake3_arx_sat import run_sat

def cert_one(task):
    w, max_w, tlim = task
    drat = f"/tmp/w142_fast_m{w}_w{max_w}.drat"
    t0 = time.time()
    st = run_sat("blake3", 6, "fixed", "folded", {w}, False, True, max_w, drat_out=drat, tlim=tlim)
    dt = time.time() - t0
    if os.path.exists(drat): os.remove(drat)
    print(f"  DONE m[{w:2d}] UNRESTRICTED W<={max_w:2d}: {st} in {dt:.2f}s (incl. drat-trim!)", flush=True)
    return {"word": w, "max_w": max_w, "status": st, "sec": round(dt, 2)}

if __name__ == "__main__":
    tasks = (
        [(w, 32, 60) for w in (8, 10, 12, 14)]
        + [(w, 32, 60) for w in (1, 3, 5, 7)]
        + [(w, 20, 60) for w in (0, 2, 4, 6)]
    )
    with ProcessPoolExecutor(max_workers=12) as ex:
        out = list(ex.map(cert_one, tasks))
    json.dump(out, open("wave142_blake3_drat_RESULTS.json", "w"), indent=2)
    print(f"ALL_12_COMPLETE: {sum(1 for r in out if r['status']=='UNSAT')}/12 s VERIFIED!", flush=True)
