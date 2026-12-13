#!/usr/bin/env python3
"""
WAVE 12B — `H1` (`BLAKE3`):
  1) Exact anatomy of BOTH `1.5r` intra-`G` linear-hull trails (`w = 6` and `w = 8` from Wave 11A) + causal test of
     WHICH message word `m[i]` flips the real-`BLAKE3` correlation between constructive (`~1.45x`) and destructive (`~0.76x`)!
  2) Defensive SAT lower bound on full `2.0r` (`Col+Diag+Col+Diag`) pure-linear `xlp^+` trails (`capW = 8, 10, 12`)!
"""
import subprocess, tempfile, os, time, math, random, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8
import wave11a_blake3_intraG_hull_enum as W11A

def extract_both_intraG_trails():
    _, st, _, tw, hrs, min_m, mout_m = W8.solve_lat_job(("1.5r", [False, True, False], 6, False, 10))
    cnf = W8.CNF()
    v = [cnf.v32() for _ in range(16)]
    for i in range(16):
        for b in range(32): cnf.fix(v[i][b], (min_m[i] >> b) & 1)
    w_lits = []; internal_vars = []; g_rec = []
    cur = list(v)
    for hr_i, is_diag in enumerate([False, True, False]):
        for gi, (ia, ib, ic, id_) in enumerate(W8.G_DIAG if is_diag else W8.G_COL):
            # Track exact `ma1` and `ma2_raw` (where `mx` and `my` enter in real BLAKE3!)
            mb_add1 = cnf.v32(); mb_xor4 = cnf.xor32(cur[ib], mb_add1)
            ma1 = cnf.v32(); cnf.xlp_add(cur[ia], mb_add1, ma1, w_lits)
            ma1_to_add5 = cnf.xor32(ma1, cur[id_])
            md1 = cnf.ror32(cur[id_], 16)
            md1_add3 = cnf.v32(); md1_xor6 = cnf.xor32(md1, md1_add3)
            mc1 = cnf.v32(); cnf.xlp_add(cur[ic], md1_add3, mc1, w_lits)
            mc1_to_add7 = cnf.xor32(mc1, mb_xor4)
            mb1 = cnf.ror32(mb_xor4, 12)
            mb1_add5 = cnf.v32(); mb1_xor8 = cnf.xor32(mb1, mb1_add5)
            ma2_raw = cnf.v32(); cnf.xlp_add(ma1_to_add5, mb1_add5, ma2_raw, w_lits)
            ma2 = cnf.xor32(ma2_raw, md1_xor6)
            md2_raw = cnf.ror32(md1_xor6, 8)
            md2_add7 = cnf.v32(); md2 = cnf.xor32(md2_raw, md2_add7)
            mc2_raw = cnf.v32(); cnf.xlp_add(mc1_to_add7, md2_add7, mc2_raw, w_lits)
            mc2 = cnf.xor32(mc2_raw, mb1_xor8)
            mb2 = cnf.ror32(mb1_xor8, 7)
            for w in (mb_add1, ma1, md1_add3, mc1, mb1_add5, ma2_raw, md2_add7, mc2_raw): internal_vars.extend(w)
            g_rec.append((hr_i, gi, (ia,ib,ic,id_), ma1, ma2_raw, mb_add1, md1_add3, mc1, mb1_add5, md2_add7, mc2_raw))
            cur[ia], cur[ib], cur[ic], cur[id_] = ma2, mb2, mc2, md2
    for i in range(16):
        for b in range(32): cnf.fix(cur[i][b], (mout_m[i] >> b) & 1)
    cnf.at_most_k(w_lits, 8)
    trails = []
    for _ in range(4):
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
            fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=3", fn], capture_output=True, text=True)
        os.unlink(fn)
        if p.returncode != 10: break
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        ws = sum(vals.get(x, 0) for x in w_lits)
        def wval(arr): return sum((vals.get(arr[b], 0) << b) for b in range(32))
        rec = [(hr_i, gi, idxs, tuple(wval(arr) for arr in rest)) for hr_i, gi, idxs, *rest in g_rec]
        trails.append((ws, rec))
        cnf.cl.append(tuple(-x if vals.get(x, 0) else x for x in internal_vars))
    print(f"=== WAVE 12B-1: EXACT DIFF BETWEEN `w=6` AND `w=8` INTRA-G TRAILS IN `BLAKE3-r1.5` ===")
    for (hr0, gi0, id0, r0), (hr1, gi1, id1, r1) in zip(trails[0][1], trails[1][1]):
        if r0 != r1:
            names = ["ma1(mx)", "ma2(my)", "mb_add1", "md1_add3", "mc1", "mb1_add5", "md2_add7", "mc2_raw"]
            print(f"  DIVERGENCE AT HR{hr0} G{gi0} {id0}:")
            for nm, v0, v1 in zip(names, r0, r1):
                if v0 != v1:
                    print(f"    {nm:10s}: w=6 -> 0x{v0:08x} | w=8 -> 0x{v1:08x} | XOR=0x{v0^v1:08x}")
    # Also print ALL active `ma1(mx)` and `ma2(my)` masks across HR0..2 for `w=6` trail!
    SIGMA = [
        [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15],
        [2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8],
    ]
    print("  Active message-addition masks `(mx, my)` on `w=6` trail:")
    for hr_i, gi, idxs, vals_t in trails[0][1]:
        mx_i = SIGMA[hr_i//2][2*gi + (8 if hr_i%2 else 0)]
        my_i = SIGMA[hr_i//2][2*gi + 1 + (8 if hr_i%2 else 0)]
        if vals_t[0] or vals_t[1]:
            print(f"    HR{hr_i} G{gi}: m[{mx_i:2d}] mask=0x{vals_t[0]:08x}, m[{my_i:2d}] mask=0x{vals_t[1]:08x}")
    return min_m, mout_m

# Part 2: Exact `2.0r` (`Col+Diag+Col+Diag`) pure-linear `xlp^+` SAT floor!
def run_2r_floor(cap):
    return W8.solve_lat_job((f"2.0r_cap{cap}", [False, True, False, True], cap, False, 25))

if __name__ == "__main__":
    extract_both_intraG_trails()
    print("\n=== WAVE 12B-2: FULL `2.0r` (`Col+Diag+Col+Diag`) `BLAKE3` PURE-LINEAR `xlp^+` SAT FLOOR ===", flush=True)
    with ProcessPoolExecutor(max_workers=4) as ex:
        for lbl, st, dt, tw, *_ in ex.map(run_2r_floor, [8, 10, 12, 14]):
            print(f"  {lbl:10s}: {st:7s} ({dt:5.2f}s) tw={tw}", flush=True)
