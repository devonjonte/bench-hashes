import subprocess, time, json
from concurrent.futures import ProcessPoolExecutor, as_completed

def run_word(w):
    t0 = time.time()
    drat = f"/home/devon/overnight_bt/wave134b_b3_hr6_m{w}_w96.drat"
    cmd = [
        "python3", "/home/devon/overnight_bt/tools_blake3_arx_sat.py",
        "--cipher", "blake3", "--half-rounds", "6", "--iv", "fixed",
        "--target", "folded", "--active-words", str(w),
        "--msb-only", "--free-r0", "--max-w", "96",
        "--tlim", "200", "--drat-out", drat,
    ]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    return (w, p.returncode, round(time.time() - t0, 2), p.stdout.strip(), p.stderr.strip())

if __name__ == "__main__":
    print("=== WAVE 134B: m[1] & m[5] W<=96 + drat-trim (600s cap) ===", flush=True)
    res = []
    with ProcessPoolExecutor(max_workers=2) as ex:
        for fut in as_completed([ex.submit(run_word, 1), ex.submit(run_word, 5)]):
            r = fut.result(); res.append(r)
            w, rc, dt, out, err = r
            print(f"[m[{w}] W<=96] rc={rc} dt={dt}s :: {out}" + (f" | ERR: {err}" if err else ""), flush=True)
    json.dump(res, open("/home/devon/overnight_bt/wave134b_m1_m5_RESULTS.json", "w"), indent=2)
