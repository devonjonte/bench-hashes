import subprocess, time, json
from concurrent.futures import ProcessPoolExecutor, as_completed

def run_job(args):
    w, max_w, tlim = args
    t0 = time.time()
    cmd = [
        "python3", "/home/devon/overnight_bt/tools_blake3_arx_sat.py",
        "--cipher", "blake3", "--half-rounds", "6", "--iv", "fixed",
        "--target", "folded", "--active-words", str(w),
        "--free-r0", "--max-w", str(max_w), "--tlim", str(tlim),
    ]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=tlim + 60)
    return (w, max_w, p.returncode, round(time.time() - t0, 2), p.stdout.strip(), p.stderr.strip())

if __name__ == "__main__":
    print("=== WAVE 135C-NONMSB: BLAKE3-r3 HR=6 FOLDED UNRESTRICTED 32-BIT (NO --msb-only!) --free-r0 ===", flush=True)
    jobs = (
        [(w, 64, 150) for w in [9, 11, 13, 15]] +
        [(w, 80, 150) for w in [9, 11, 13, 15]] +
        [(w, 48, 120) for w in [8, 10, 12, 14]] +
        [(w, 64, 120) for w in [8, 10, 12, 14]]
    )
    res = []
    with ProcessPoolExecutor(max_workers=16) as ex:
        for fut in as_completed([ex.submit(run_job, j) for j in jobs]):
            r = fut.result(); res.append(r)
            w, mw, rc, dt, out, err = r
            print(f"  [NON-MSB m[{w:2d}] W<={mw:2d}] rc={rc} dt={dt:6.2f}s :: {out}" + (f" | {err}" if err else ""), flush=True)
    res.sort()
    json.dump(res, open("/home/devon/overnight_bt/wave135c_nonmsb_RESULTS.json", "w"), indent=2)
