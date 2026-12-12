#!/usr/bin/env python3
"""Push real FIPS 180-4 SHA-256 linear hulls from 9 steps -> 10 STEPS and 11 STEPS using gin = a[0] (and free single-bit gin)!"""
import json, math, os, subprocess, sys, time
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/overnight_bt"))
import signed_arx_core as core
import exp2_sha256_hulls as e2
import run_wta_9_10_11 as r9

FULL_K = [
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174
]
e2.SHA256_K = FULL_K
KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")

def find_from_gin(n_steps, gin, w_lo, w_hi, timeout_s=20):
    print(f"\n=== Searching {n_steps}-step SHA-256 with gin={[hex(x) for x in gin]} (w={w_lo}..{w_hi}) ===", flush=True)
    for w in range(w_lo, w_hi + 1):
        cnf, in_v, out_v, proj, wvars = e2.build_sha256_lin(n_steps, fixed_in=gin)
        cnf.add_at_most(wvars, w)
        path = f"/tmp/s256_g_{n_steps}s_w{w}.cnf"
        cnf.write_dimacs(path)
        t0 = time.monotonic()
        p = subprocess.run([KISSAT, f"--time={timeout_s}", path], capture_output=True, text=True)
        dt = time.monotonic() - t0
        print(f"  {n_steps}s w<={w:2d}: rc={p.returncode} ({dt:.2f}s)", flush=True)
        if p.returncode == 10:
            vals = {}
            for line in p.stdout.splitlines():
                if line.startswith("v "):
                    for tok in line.split()[1:]:
                        v = int(tok)
                        if v != 0: vals[abs(v)] = (v > 0)
            gout = [sum((1<<b) for b in range(32) if vals[out_v[i][b]]) for i in range(8)]
            print(f"  [FOUND {n_steps}-STEP TRAIL w_min={w}!!] gout={[hex(x) for x in gout]}", flush=True)
            return w, gin, gout
    return None

gin_a0 = [1, 0, 0, 0, 0, 0, 0, 0]
for n_steps, w_lo, w_hi in [(10, 15, 24), (11, 18, 28)]:
    res = find_from_gin(n_steps, gin_a0, w_lo, w_hi, timeout_s=20)
    if res:
        wm, gi, go = res
        r9.run_hull_and_silicon(n_steps, wm, wm + 6, gi, go, log2N=32)
