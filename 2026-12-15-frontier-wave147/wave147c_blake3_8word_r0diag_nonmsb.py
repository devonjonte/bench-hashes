import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from blake3_arx_sat import run_sat

def run_job(task):
    ws, max_w, tlim = task
    t0 = time.time()
    st = run_sat("blake3", 6, "fixed", "folded", set(ws), False, True, max_w, tlim=tlim)
    return {"words": ws, "max_w": max_w, "status": st, "sec": round(time.time()-t0, 2)}

if __name__ == "__main__":
    tasks = [
        # All 6 2-word pairs of R0_Diag mx {8,10,12,14} at W<=24 & W<=32:
        ([8,10], 24, 60), ([8,12], 24, 60), ([8,14], 24, 60),
        ([10,12],24, 60), ([10,14],24, 60), ([12,14],24, 60),
        # Full 4-word R0_Diag mx {8,10,12,14} (2^128-1 diffs!) at W<=16, 20, 24:
        ([8,10,12,14], 16, 60), ([8,10,12,14], 20, 60), ([8,10,12,14], 24, 60),
        # Full 4-word R0_Col my {1,3,5,7} (2^128-1 diffs!) at W<=16, 20:
        ([1,3,5,7], 16, 60), ([1,3,5,7], 20, 60),
        # FULL 8-WORD R0_Diag {8,9,10,11,12,13,14,15} (2^256 - 1 = 1.15e77 arbitrary diffs!!) at W<=12, 16, 20:
        ([8,9,10,11,12,13,14,15], 12, 60),
        ([8,9,10,11,12,13,14,15], 16, 60),
        ([8,9,10,11,12,13,14,15], 20, 60),
        # FULL ALL-16-WORD COMPLETELY UNRESTRICTED (2^512 - 1 diffs!!) HR=6 folded --free-r0 at W<=8, 12, 16!
        (list(range(16)), 8, 60),
        (list(range(16)), 12, 60),
        (list(range(16)), 16, 60),
    ]
    with ProcessPoolExecutor(max_workers=17) as ex:
        out = list(ex.map(run_job, tasks))
    json.dump(out, open("wave147c_RESULTS.json", "w"), indent=2)
    for r in out:
        print(f"  m{r['words']} ({len(r['words'])}w) UNRESTRICTED W<={r['max_w']:2d}: {r['status']:5s} ({r['sec']:5.2f}s)", flush=True)
    print("WAVE147C_DONE", flush=True)
