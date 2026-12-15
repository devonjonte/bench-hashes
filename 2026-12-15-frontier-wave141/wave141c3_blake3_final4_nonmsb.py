import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from blake3_arx_sat import run_sat

def run_job(task):
    word, max_w, tlim = task
    t0 = time.time()
    st = run_sat("blake3", 6, "fixed", "folded", {word}, False, True, max_w, tlim=tlim)
    return {"word": word, "max_w": max_w, "status": st, "sec": round(time.time() - t0, 3)}

if __name__ == "__main__":
    tasks = (
        [(w, 16, 45) for w in [0,2,4,6]]
        + [(w, 20, 45) for w in [0,2,4,6]]
        + [(w, 24, 45) for w in [0,2,4,6]]
        + [(w, 40, 45) for w in [1,3,5,7]]
    )
    with ProcessPoolExecutor(max_workers=16) as ex:
        out = list(ex.map(run_job, tasks))
    json.dump(out, open("wave141c3_RESULTS.json", "w"), indent=2)
    for r in out:
        print(f"  m[{r['word']:2d}] UNRESTRICTED W<={r['max_w']:2d}: {r['status']:5s} ({r['sec']:5.2f}s)", flush=True)
    print("WAVE141C3_DONE", flush=True)
