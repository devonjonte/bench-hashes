import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from blake3_arx_sat import run_concrete_g_audit, run_sat

def run_job(task):
    kind = task[0]
    t0 = time.time()
    if kind == "g5g7":
        _, hw, tlim = task
        drat = f"/tmp/w143c_g5g7_hw{hw}.drat" if hw <= 2 else None
        st = run_concrete_g_audit("g5g7-2r-floor", 16, hw, -0x00100001, 0x00100001, drat_out=drat, tlim=tlim)
        if drat and os.path.exists(drat): os.remove(drat)
        return {"kind": "g5g7", "hw": hw, "status": st, "sec": round(time.time()-t0, 2)}
    else:
        _, ws, max_w, tlim = task
        st = run_sat("blake3", 6, "fixed", "folded", set(ws), False, True, max_w, tlim=tlim)
        return {"kind": "2word_nonmsb", "words": ws, "max_w": max_w, "status": st, "sec": round(time.time()-t0, 2)}

if __name__ == "__main__":
    tasks = [
        ("g5g7", 1, 80),
        ("g5g7", 2, 80),
        ("2w", [9, 11],  32, 60),
        ("2w", [9, 13],  32, 60),
        ("2w", [9, 15],  32, 60),
        ("2w", [11, 13], 32, 60),
        ("2w", [11, 15], 32, 60),
        ("2w", [13, 15], 32, 60),
        ("2w", [9, 11],  48, 60),
        ("2w", [13, 15], 48, 60),
    ]
    with ProcessPoolExecutor(max_workers=10) as ex:
        out = list(ex.map(run_job, tasks))
    json.dump(out, open("wave143c_RESULTS.json", "w"), indent=2)
    for r in out: print(" ", r, flush=True)
    print("WAVE143C_DONE", flush=True)
