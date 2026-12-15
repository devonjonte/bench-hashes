import subprocess, time, json
from concurrent.futures import ProcessPoolExecutor, as_completed

def run_word(w):
    t0 = time.time()
    drat = f"/home/devon/overnight_bt/wave136b_b3_hr6_nonmsb_m{w}_w64.drat"
    cmd = [
        "python3", "/home/devon/overnight_bt/tools_blake3_arx_sat.py",
        "--cipher", "blake3", "--half-rounds", "6", "--iv", "fixed",
        "--target", "folded", "--active-words", str(w),
        "--free-r0", "--max-w", "64", "--tlim", "180", "--drat-out", drat,
    ]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    return (w, p.returncode, round(time.time() - t0, 2), p.stdout.strip(), p.stderr.strip())

if __name__ == "__main__":
    print("=== WAVE 136B: BLAKE3-r3 HR=6 FOLDED UNRESTRICTED NON-MSB m[9,11,13,15] W<=64 + drat-trim ===", flush=True)
    res = []
    with ProcessPoolExecutor(max_workers=4) as ex:
        for fut in as_completed([ex.submit(run_word, w) for w in [9, 11, 13, 15]]):
            r = fut.result(); res.append(r)
            w, rc, dt, out, err = r
            print(f"  [NON-MSB m[{w:2d}] W<=64] rc={rc} dt={dt:6.2f}s :: {out}" + (f" | {err}" if err else ""), flush=True)
    res.sort()
    json.dump(res, open("/home/devon/overnight_bt/wave136b_RESULTS.json", "w"), indent=2)
