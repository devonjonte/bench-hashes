#!/usr/bin/env python3
"""
Breakthrough 1.2B: Pushing Direct-Wire 0xA WOTS_QUAD (b=64, Δh=0, Δt=0, Δm!=0, Δy[0..3]=0)
128-Bit Folded Collision Differential Bounds to HR=4, HR=5, HR=6 (3 Full Rounds!)
with Machine-Checked drat-trim UNSAT Proofs & Dual SHA-256 + BLAKE3 Pinning!
"""
import concurrent.futures, hashlib, os, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import exp3_drat_xu_clustering as e3

KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")
DRAT = os.path.expanduser("~/arx-sat-bin/drat-trim")
B3SUM = os.path.expanduser("~/arx-sat-bin/b3sum")


def dual_hashes(path: str):
    h = hashlib.sha256()
    sz = 0
    with open(path, "rb") as f:
        while True:
            c = f.read(1 << 20)
            if not c:
                break
            h.update(c)
            sz += len(c)
    b3h = subprocess.check_output([B3SUM, "--no-names", path], text=True).strip()
    return h.hexdigest(), b3h, sz


def build_quad_coll_128(num_hr: int, bound: int):
    cnf, state, msg, weights = e3.build_exact_diff_cnf(
        active_words=list(range(16)), fixed_words=[], start_hr=0, num_hr=num_hr, bound=bound)
    # 128-bit folded output collision Δy[0..3] = 0
    for i in range(4):
        for bit in range(32):
            cnf.eq(state[i][bit], state[i + 8][bit])
    return cnf


def run_one(job):
    num_hr, b, solve_to, drat_to = job
    lbl = f"QuadColl128_HR{num_hr}"
    cnf = build_quad_coll_128(num_hr, b)
    with tempfile.TemporaryDirectory(prefix=f"bt1q_hr{num_hr}_b{b}_") as td:
        cp = os.path.join(td, f"{lbl}_b{b}.cnf")
        dp = os.path.join(td, f"{lbl}_b{b}.drat")
        cnf.write_dimacs(cp)
        cs, cb, csz = dual_hashes(cp)
        t0 = time.monotonic()
        try:
            p = subprocess.run([KISSAT, "-q", cp, dp],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=solve_to)
            ts = time.monotonic() - t0
        except subprocess.TimeoutExpired:
            return (lbl, b, "TIMEOUT", float(solve_to), 0.0, cs, cb, "", "", csz, 0)
        if p.returncode == 10:
            return (lbl, b, "SAT", ts, 0.0, cs, cb, "", "", csz, 0)
        if p.returncode != 20:
            return (lbl, b, f"ERR({p.returncode})", ts, 0.0, cs, cb, "", "", csz, 0)
        t1 = time.monotonic()
        try:
            dv = subprocess.run([DRAT, cp, dp, "-t", str(int(drat_to))],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=drat_to + 30)
            tdr = time.monotonic() - t1
            st = "UNSAT_VERIFIED" if ("s VERIFIED" in dv.stdout) else "DRAT_FAIL"
        except subprocess.TimeoutExpired:
            tdr = float(drat_to)
            st = "UNSAT_DRAT_TO"
        ds, db, dsz = dual_hashes(dp) if st == "UNSAT_VERIFIED" else ("", "", 0)
        return (lbl, b, st, ts, tdr, cs, cb, ds, db, csz, dsz)


def main():
    jobs = [
        # Push HR=4 exact threshold (already >=21 from V9C)
        (4, 24, 300, 300),
        (4, 28, 300, 300),
        (4, 32, 300, 300),
        # Push HR=5 (2.5 rounds — Round 2 column step hits sigma-permuted Δm!)
        (5, 24, 300, 300),
        (5, 30, 360, 360),
        (5, 36, 420, 420),
        (5, 42, 420, 420),
        # Push HR=6 (3.0 full rounds!)
        (6, 30, 420, 420),
        (6, 36, 480, 480),
        (6, 42, 480, 480),
    ]
    print(f"=== BREAKTHROUGH 1.2B: DIRECT-WIRE 0xA QuadColl128 DRAT SWEEP ({len(jobs)} jobs) ===", flush=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(run_one, j) for j in jobs]
        for fut in concurrent.futures.as_completed(futs):
            lbl, b, st, ts, tdr, cs, cb, ds, db, csz, dsz = fut.result()
            print(f"  {lbl:18s} b={b:2d} | {st:14s} | solve={ts:6.1f}s drat={tdr:6.1f}s | cnf_sha={cs[:12]} cnf_b3={cb[:12]} | drat_sha={ds[:12] or '-':12s} drat_b3={db[:12] or '-':12s}", flush=True)


if __name__ == "__main__":
    main()
