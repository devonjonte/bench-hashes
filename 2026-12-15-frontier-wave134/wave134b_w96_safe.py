import subprocess, time, json
from concurrent.futures import ProcessPoolExecutor, as_completed

def run_word(args):
    w, max_w, tlim = args
    t0 = time.time()
    drat = f"/home/devon/overnight_bt/wave134b_b3_hr6_m{w}_w{max_w}.drat"
    cmd = [
        "python3", "/home/devon/overnight_bt/tools_blake3_arx_sat.py",
        "--cipher", "blake3", "--half-rounds", "6", "--iv", "fixed",
        "--target", "folded", "--active-words", str(w),
        "--msb-only", "--free-r0", "--max-w", str(max_w),
        "--tlim", str(tlim), "--drat-out", drat,
    ]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=tlim + 240)
        return (w, max_w, p.returncode, round(time.time() - t0, 2), p.stdout.strip(), p.stderr.strip())
    except subprocess.TimeoutExpired:
        return (w, max_w, -1, round(time.time() - t0, 2), "PY_TIMEOUT", "")

if __name__ == "__main__":
    print("=== WAVE 134B: BLAKE3-r3 HR=6 FOLDED --free-r0 --msb-only W<=96 + drat-trim (m[1,3,5,7,8,10,12,14]) ===", flush=True)
    jobs = [(w, 96, 150) for w in [1, 3, 5, 7, 8, 10, 12, 14]]
    res = []
    with ProcessPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(run_word, j) for j in jobs]
        for fut in as_completed(futs):
            r = fut.result()
            res.append(r)
            w, max_w, rc, dt, out, err = r
            print(f"[m[{w}] W<={max_w}] rc={rc} dt={dt}s :: {out}" + (f" | ERR: {err}" if err else ""), flush=True)
    res.sort()
    json.dump(res, open("/home/devon/overnight_bt/wave134b_w96_RESULTS.json", "w"), indent=2)
