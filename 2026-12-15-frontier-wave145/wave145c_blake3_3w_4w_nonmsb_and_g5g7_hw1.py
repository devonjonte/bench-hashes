import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify
from blake3_arx_sat import run_sat, _g_cnf

def run_job(task):
    kind = task[0]
    t0 = time.time()
    if kind == "w":
        _, ws, max_w, tlim = task
        st = run_sat("blake3", 6, "fixed", "folded", set(ws), False, True, max_w, tlim=tlim)
        return {"kind": "multi_nonmsb", "words": ws, "max_w": max_w, "status": st, "sec": round(time.time()-t0, 2)}
    else:
        _, hw, seed, tlim = task
        cnf = CNF()
        c1,c6,c11,c12,m12,m5 = [cnf.vec(32) for _ in range(6)]
        c3,c4,c9,c14,m15,m8  = [cnf.vec(32) for _ in range(6)]
        g5_a = _g_cnf(cnf, c1, c6, c11, c12, m12, m5)
        g5_b = _g_cnf(cnf, c1, c6, cnf.add_const(c11, 0x00100001), c12, m12, cnf.add_const(m5, (-16) & 0xFFFFFFFF))
        g7_a = _g_cnf(cnf, c3, c4, c9, c14, m15, m8)
        g7_b = _g_cnf(cnf, cnf.add_const(c3, (-0x00100001) & 0xFFFFFFFF), c4, c9, c14, m15, m8)
        folds = []
        for x1, x2, y1, y2 in [
            (g5_a[0], g7_a[2], g5_b[0], g7_b[2]), (g7_a[0], g5_a[2], g7_b[0], g5_b[2]),
            (g7_a[1], g5_a[3], g7_b[1], g5_b[3]), (g5_a[1], g7_a[3], g5_b[1], g7_b[3]),
        ]:
            folds.extend(cnf.xor_vec(cnf.xor_vec(x1, x2), cnf.xor_vec(y1, y2)))
        cnf.at_most_k(folds, hw)
        st = solve_and_certify(cnf, f"G5xG7 hw<={hw} s={seed}", tlim=tlim, seed=seed)
        return {"kind": "g5g7", "hw": hw, "seed": seed, "status": st, "sec": round(time.time()-t0, 2)}

if __name__ == "__main__":
    tasks = [
        # All 4/4 3-word subsets of {9,11,13,15} (2^96-1 arbitrary diffs!) at W<=24 & W<=32:
        ("w", [9, 11, 13], 24, 60), ("w", [9, 11, 15], 24, 60),
        ("w", [9, 13, 15], 24, 60), ("w", [11, 13, 15], 24, 60),
        ("w", [9, 11, 13], 32, 60), ("w", [9, 11, 15], 32, 60),
        ("w", [9, 13, 15], 32, 60), ("w", [11, 13, 15], 32, 60),
        # Full 4-word {9,11,13,15} (2^128-1 = 3.4e38 arbitrary diffs!!) at W<=16, 20, 24, 32:
        ("w", [9, 11, 13, 15], 16, 60), ("w", [9, 11, 13, 15], 20, 60),
        ("w", [9, 11, 13, 15], 24, 60), ("w", [9, 11, 13, 15], 32, 60),
        # Multi-seed G5xG7 hw=1 exact floor test (110s):
        ("g", 1, 1, 110), ("g", 1, 2, 110), ("g", 1, 3, 110), ("g", 1, 4, 110),
    ]
    with ProcessPoolExecutor(max_workers=16) as ex:
        out = list(ex.map(run_job, tasks))
    json.dump(out, open("wave145c_RESULTS.json", "w"), indent=2)
    for r in out: print(" ", r, flush=True)
    print("WAVE145C_DONE", flush=True)
