import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from wave153c_sha512_cross_width_phase_boundary import run_sha512_tail

if __name__ == "__main__":
    # Pin exact L=9 boundary (b=43..47) AND sweep ALL remaining L=10 sparse b=41..61 (since 42,55,62,63 already proved!)
    tasks = (
        [("L9", b, 60) for b in (43, 44, 45, 46, 47)]
        + [("L10_sparse", b, 60) for b in range(41, 62) if b not in (42, 55)]
    )
    with ProcessPoolExecutor(max_workers=25) as ex:
        out = list(ex.map(run_sha512_tail, tasks))
    json.dump(out, open("wave153c2_RESULTS.json", "w"), indent=2)
    for r in out: print(" ", r, flush=True)
    print("WAVE153C2_DONE", flush=True)
