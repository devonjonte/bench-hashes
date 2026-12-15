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
    # Test ALL 12 remaining single words (m[0..8, 10, 12, 14]) at unrestricted W<=32 + m[8,10,12,14] at W<=40 + m[9,11,13,15] at W<=72!
    tasks = (
        [(w, 32, 60) for w in [0,1,2,3,4,5,6,7,8,10,12,14]]
        + [(w, 40, 60) for w in [8,10,12,14]]
        + [(w, 72, 60) for w in [9,11,13,15]]
    )
    with ProcessPoolExecutor(max_workers=20) as ex:
        out = list(ex.map(run_job, tasks))
    json.dump(out, open("wave141c2_RESULTS.json", "w"), indent=2)
    for r in out:
        print(f"  m[{r['word']:2d}] UNRESTRICTED W<={r['max_w']:2d}: {r['status']:5s} ({r['sec']:5.2f}s)", flush=True)
    print("WAVE141C2_DONE", flush=True)
