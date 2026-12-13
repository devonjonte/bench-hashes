#!/usr/bin/env python3
"""
WAVE 3A — SYSTEMATIC `1`-BIT PINCH + EXTENDED BOOMERANG CONNECTIVITY (`EBCT`) ENGINE FOR `BLAKE3` (`3.0r`, `3.5r`, `4.0r`)!!
1) Find the EXACT minimum `xdp^+` weight of:
     - `1.0r` forward ending in a 1-bit MSB word `w_i = 0x80000000` (for each of the 4 equivalence classes of words: row 0, 1, 2, 3!)
     - `1.0r` backward starting from a 1-bit MSB word `w_j = 0x80000000` (for each of the 4 rows 0, 1, 2, 3!)
     - `1.5r` forward ending in a 1-bit MSB word `w_i = 0x80000000` (and `1.5r` backward from `w_j = 0x80000000`!)
   Note: `BLAKE3` half-rounds are rotationally symmetric across columns `c -> (c+1)%4`, so we only need 4 word rows (0, 4, 8, 12)!
2) Also test **FIXED-IV 1-block** (`Δv = 0, Δm != 0`) `1.0r` and `1.5r` 1-bit-pinch feasibility (testing whether `SIGMA`
   blocks 1-bit pinch points in the hash/compression-function setting!).
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave2c_blake3_boomerang_1p5r_sat as W

def solve_pinch(args):
    label, half_rounds, fix_pos, fix_at_end, cap_w, tmax = args
    t0 = time.time()
    cnf = W.CNF()
    v = [cnf.v32() for _ in range(16)]
    m = [cnf.v32() for _ in range(16)]
    w_lits = []
    cur = [list(x) for x in v]
    if not fix_at_end:
        for i in range(16): cnf.fix32(v[i], 0x80000000 if i == fix_pos else 0)
    for is_diag in half_rounds:
        W.apply_half_round(cnf, cur, m, W.msg_sched(0), is_diag, w_lits, has_msg=False)
    if fix_at_end:
        for i in range(16): cnf.fix32(cur[i], 0x80000000 if i == fix_pos else 0)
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
        din = [(i, hex(r32(v[i]))) for i in range(16) if r32(v[i])]
        dout = [(i, hex(r32(cur[i]))) for i in range(16) if r32(cur[i])]
        return f"  [SAT   {dt:5.2f}s] {label:28s} capW={cap_w:2d} => xdp_w={tw:2d} | in={din[:4]}({len(din)}w) -> out={dout[:4]}({len(dout)}w)"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] {label:28s} capW={cap_w:2d}"

if __name__ == "__main__":
    print("=== WAVE 3A-1: EXACT 1-BIT MSB PINCH WEIGHTS FOR BLAKE3 1.0r & 1.5r (TOP & BOTTOM TRAILS) ===", flush=True)
    jobs = []
    # Top 1.0r (Col+Diag) ending in single-bit MSB at row 0, 1, 2, 3 (words 0, 4, 8, 12):
    for row, wp in [(0,0), (1,4), (2,8), (3,12)]:
        for c in (0, 2, 4, 6): jobs.append((f"TOP 1.0r -> e[{wp:2d}]", [False, True], wp, True, c, 10))
    # Bottom 1.0r (Col+Diag) starting from single-bit MSB at word 0, 4, 8, 12 (so backward from ∇out hits 1 bit!):
    for row, wp in [(0,0), (1,4), (2,8), (3,12)]:
        for c in (4, 8, 12, 16): jobs.append((f"BOT 1.0r e[{wp:2d}] ->", [False, True], wp, False, c, 10))
    with ProcessPoolExecutor(max_workers=24) as ex:
        for r in ex.map(solve_pinch, jobs):
            if "[SAT" in r or "capW= 6" in r or "capW=16" in r or "capW= 0" in r:
                print(r, flush=True)
