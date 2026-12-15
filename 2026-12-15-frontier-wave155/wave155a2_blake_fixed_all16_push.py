import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from blake3_arx_sat import run_sat

def run_one(task):
    tag, cipher, words, wmax, tlim, want_drat = task
    drat = f"/tmp/w155a2_{tag}.drat" if want_drat else None
    t0 = time.time()
    st = run_sat(
        cipher=cipher, hr=6, iv_mode="fixed", target="folded",
        active_words=words, msb_only=False, free_r0=True, max_w=wmax,
        drat_out=drat, tlim=tlim,
    )
    dt = time.time() - t0
    if drat and os.path.exists(drat): os.remove(drat)
    return {"tag": tag, "cipher": cipher, "words": words, "wmax": wmax, "status": st, "sec": round(dt, 2), "drat": bool(want_drat and st == "UNSAT")}

if __name__ == "__main__":
    ALL16 = list(range(16))
    R0_COL = list(range(8))
    R0_DIAG = list(range(8, 16))
    tasks = [
        ("b3_ALL16_w11",   "blake3",  ALL16,     11, 210, True),
        ("b3_ALL16_w12",   "blake3",  ALL16,     12, 210, True),
        ("b3_ALL16_w13",   "blake3",  ALL16,     13, 120, False),
        ("b2s_ALL16_w11",  "blake2s", ALL16,     11, 210, True),
        ("b2s_ALL16_w12",  "blake2s", ALL16,     12, 210, True),
        ("b3_R0DIAG_w18",  "blake3",  R0_DIAG,   18, 210, True),
        ("b3_R0DIAG_w20",  "blake3",  R0_DIAG,   20, 210, True),
        ("b2s_R0DIAG_w18", "blake2s", R0_DIAG,   18, 210, True),
        ("b3_R0COL_w12",   "blake3",  R0_COL,    12, 210, True),
        ("b3_R0COL_w14",   "blake3",  R0_COL,    14, 210, True),
        ("b3_0246_w16",    "blake3",  [0,2,4,6], 16, 210, True),
        ("b3_1357_w12",    "blake3",  [1,3,5,7], 12, 210, True),
        ("b3_1357_w16",    "blake3",  [1,3,5,7], 16, 210, True),
    ]
    with ProcessPoolExecutor(max_workers=13) as ex:
        out = list(ex.map(run_one, tasks))
    json.dump(out, open("wave155a2_RESULTS.json", "w"), indent=2)
    for r in out: print(" ", r, flush=True)
    print("WAVE155A_DONE", flush=True)
