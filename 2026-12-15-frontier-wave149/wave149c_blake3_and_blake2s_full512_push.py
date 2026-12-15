import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from blake3_arx_sat import run_sat

def run_job(task):
    tag, cipher, ws, mw, tlim, want_drat = task
    drat = f"/tmp/w149c_{tag}.drat" if want_drat else None
    t0 = time.time()
    st = run_sat(cipher, 6, "fixed", "folded", set(ws) if ws is not None else None, False, True, mw, drat_out=drat, tlim=tlim)
    dt = time.time() - t0
    if drat and os.path.exists(drat): os.remove(drat)
    print(f"  [{tag:28s}] {st:5s} in {dt:6.2f}s" + (" [drat-trim!]" if (want_drat and st=="UNSAT") else ""), flush=True)
    return {"tag": tag, "cipher": cipher, "words": ws, "max_w": mw, "status": st, "sec": round(dt, 2), "drat": want_drat and st == "UNSAT"}

if __name__ == "__main__":
    tasks = [
        # Push BLAKE3-r3 ALL-16-WORD (2^512-1 diffs!) to W<=10 & W<=11 & W<=12!
        ("b3_all16_W9",   "blake3", None, 9,  75, True),
        ("b3_all16_W10",  "blake3", None, 10, 75, True),
        ("b3_all16_W11",  "blake3", None, 11, 75, False),
        # R0_Col {0..7} (2^256-1 diffs!) & R0_Col mx {0,2,4,6} (2^128-1 diffs!) with drat-trim!
        ("b3_r0col8_W8",  "blake3", [0,1,2,3,4,5,6,7], 8,  75, True),
        ("b3_r0col8_W10", "blake3", [0,1,2,3,4,5,6,7], 10, 75, True),
        ("b3_r0col8_W12", "blake3", [0,1,2,3,4,5,6,7], 12, 75, False),
        ("b3_r0col_mx4_W12", "blake3", [0,2,4,6], 12, 75, True),
        ("b3_r0col_mx4_W16", "blake3", [0,2,4,6], 16, 75, False),
        # BLAKE2s-r3 ALL-16-WORD (2^512-1 arbitrary diffs!!) HR=6 real 256-bit folded output hash!
        ("b2s_all16_W8",  "blake2s", None, 8,  75, True),
        ("b2s_all16_W10", "blake2s", None, 10, 75, True),
        ("b2s_r0diag8_W16","blake2s",[8,9,10,11,12,13,14,15], 16, 75, True),
        ("b2s_m9_11_13_15_W24","blake2s",[9,11,13,15], 24, 75, True),
    ]
    with ProcessPoolExecutor(max_workers=12) as ex:
        out = list(ex.map(run_job, tasks))
    json.dump(out, open("wave149c_RESULTS.json", "w"), indent=2)
    print(f"WAVE149C_DONE: UNSAT={sum(1 for r in out if r['status']=='UNSAT')}/{len(out)}, DRAT={sum(1 for r in out if r['drat'])}", flush=True)
