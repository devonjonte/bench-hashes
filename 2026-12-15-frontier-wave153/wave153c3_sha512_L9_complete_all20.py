import sys, os, json
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from wave153c_sha512_cross_width_phase_boundary import run_sha512_tail

if __name__ == "__main__":
    tasks = [("L9", b, 60) for b in (49, 50, 51, 52, 53, 54, 56, 57, 58, 59)]
    with ProcessPoolExecutor(max_workers=10) as ex:
        out = list(ex.map(run_sha512_tail, tasks))
    json.dump(out, open("wave153c3_RESULTS.json", "w"), indent=2)
    for r in out: print(" ", r, flush=True)
    print("WAVE153C3_DONE", flush=True)
