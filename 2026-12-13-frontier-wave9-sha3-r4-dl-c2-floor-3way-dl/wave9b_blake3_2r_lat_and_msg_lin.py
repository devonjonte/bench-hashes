#!/usr/bin/env python3
"""
WAVE 9B — `H1` (`BLAKE3`):
1) Inspect the EXACT `(Γ_in, Γ_out)` masks of our live-verified `1.0r` (`|corr|=2^-1.00`) and `1.5r` (`|corr|=2^-5.29`,
   `1.64×` hull amplification!) `BLAKE3` pure-linear trails — and test whether `1.5r` hull amplification holds
   for RANDOM fixed messages `m` (not just `m = 0`!)!
2) Find sparse-input (`in_hw <= 4` or `in_hw <= 6`) `2.0r` `BLAKE3` `xlp^+` pure-linear trails (`capW = 16, 20, 24, 28`)!
3) Check real fixed-IV `BLAKE3-r1.5` & `r2.0` message-to-digest pure-linear correlation!
"""
import subprocess, tempfile, os, time, random, math
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8

def solve_2r_sparse(args):
    label, half_rounds, max_in_hw, cap_w, tmax = args
    t0 = time.time()
    cnf = W8.CNF()
    v = [cnf.v32() for _ in range(16)]
    all_in = [b for w in v for b in w]
    cnf.cl.append(tuple(all_in))
    if max_in_hw is not None: cnf.at_most_k(all_in, max_in_hw)
    w_lits = []
    cur = list(v)
    for is_diag in half_rounds:
        for ia, ib, ic, id_ in (W8.G_DIAG if is_diag else W8.G_COL):
            cur[ia], cur[ib], cur[ic], cur[id_] = W8.apply_G_linear(cnf, cur[ia], cur[ib], cur[ic], cur[id_], w_lits)
    cnf.at_most_k(w_lits, cap_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    os.unlink(fn)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        def r32(xs): return sum((vals.get(xs[i], 0) << i) for i in range(32))
        tw = sum(vals.get(x, 0) for x in w_lits)
        return (label, "SAT", dt, tw, half_rounds, [r32(v[i]) for i in range(16)], [r32(cur[i]) for i in range(16)])
    return (label, "UNSAT" if p.returncode==20 else "TO", dt, cap_w, half_rounds, None, None)

if __name__ == "__main__":
    print("=== WAVE 9B: `BLAKE3` 1.5r RANDOM-KEY HULL CHECK + 2.0r SPARSE `xlp^+` PURE-LINEAR SEARCH ===", flush=True)
    # 1) Re-extract 1.5r w=6 trail and test empirical |corr| across 5 DIFFERENT random fixed messages `m`!
    r15 = W8.solve_lat_job(("1.5r", [False, True, False], 6, False, 10))
    _, st, _, tw, hrs, min_m, mout_m = r15
    assert st == "SAT"
    print(f"  1.5r lat_w={tw} masks: in={[(i,hex(x)) for i,x in enumerate(min_m) if x]} -> out={[(i,hex(x)) for i,x in enumerate(mout_m) if x]}", flush=True)
    rng = random.Random(2026)
    corrs = []
    for key_id in range(5):
        m = [0]*16 if key_id == 0 else [rng.getrandbits(32) for _ in range(16)]
        sm = 0; N = 100000
        for _ in range(N):
            v = [rng.getrandbits(32) for _ in range(16)]
            pin = sum((v[i] & min_m[i]).bit_count() for i in range(16)) & 1
            m_cur = list(m)
            for idx, isd in enumerate(hrs):
                W8.apply_real_half(v, m_cur, isd)
                if idx == 1: m_cur = [m_cur[j] for j in W8.SIGMA]
            pout = sum((v[i] & mout_m[i]).bit_count() for i in range(16)) & 1
            sm += -1 if (pin ^ pout) else 1
        c = abs(sm) / N; corrs.append(c)
        print(f"    key_id={key_id} ({'m=0' if key_id==0 else 'rand m'}): empirical |corr| = 2^{math.log2(max(1e-9,c)):6.2f} (ratio={c*(1<<tw):.2f}x)", flush=True)

    # 2) Search sparse-input (`in_hw <= 2, 4, 6`) 2.0r `BLAKE3` `xlp^+` linear trails!
    jobs = (
        [("2.0r in_hw<=2", [False,True,False,True], 2, c, 20) for c in (12, 16, 20, 24)] +
        [("2.0r in_hw<=4", [False,True,False,True], 4, c, 20) for c in (12, 16, 20, 24)] +
        [("2.0r in_hw<=6", [False,True,False,True], 6, c, 20) for c in (12, 16, 20, 24)]
    )
    with ProcessPoolExecutor(max_workers=12) as ex:
        for r in ex.map(solve_2r_sparse, jobs):
            lab, st, dt, tw, hrs, min_m, mout_m = r
            if st == "SAT":
                ihw = sum(x.bit_count() for x in min_m); ohw = sum(x.bit_count() for x in mout_m)
                print(f"  [SAT   {dt:5.2f}s] {lab:16s} lat_w={tw:2d} (|corr|=2^-{tw}, corr^2=2^-{2*tw}) | in_hw={ihw}, out_hw={ohw}", flush=True)
            else:
                print(f"  [{st:5s} {dt:5.2f}s] {lab:16s} capW={tw:2d}", flush=True)
