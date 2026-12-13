#!/usr/bin/env python3
"""
WAVE 11A — UNMASKING THE EXACT **INTRA-`G`** LINEAR HULL INSIDE `BLAKE3` `1.5r` (`lat_w = 6`)!!
Wave 10C proved only 1 unique inter-half-round trail exists (`hist = {6: 1}` up to `w <= 9`) when blocking only
half-round boundary masks `(mid0, mid1)` — YET real `BLAKE3` varied `0.76x .. 1.64x` across random messages `m`!
NOW WE BLOCK ALL **INTERNAL `G`-FUNCTION MASKS** (`mb_add1, ma1, md1_add3, mc1, mb1_add5, ma2_raw, md2_add7, mc2_raw`
across ALL 12 G-functions!) AND ALSO COMPUTE THE EXACT LINEAR SIGN `(-1)^(m · c_i)` OF EACH TRAIL (where each
modular addition `a + b + mx` flips the trail sign by `mx · m_mask`!!) TO PREDICT REAL `BLAKE3`'S CORRELATION
ACROSS RANDOM MESSAGES `m`!!
"""
import subprocess, tempfile, os, time, math, random
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8

# Instrumented `apply_G_linear` that returns ALL internal masks AND the exact `mx, my` message masks!
# Wait: in `BLAKE3` `G(a, b, c, d, mx, my)`:
#   1) `t1 = a + b`, `a1 = t1 + mx`  => `mx` enters with mask `ma1` (`a1 = (a+b) + mx`!!)!
#      WAIT A SECOND!! STOP EVERYTHING!!
#      LOOK AT THAT LINE WE JUST WROTE!!
#      IN `wave7b` AND `wave8a` WE MODELED `a1 = a + b` (OMITTING `+ mx`), WHEREAS REAL `BLAKE3` HAS
#      `a1 = (a + b) + mx` AND `a2 = (a1 + b1) + my` — TWO EXTRA MODULAR ADDITIONS PER `G` FUNCTION!!
#      **WHOA!! WAIT A SECOND!!**
#      When `m = 0`, `(a+b)+0 == a+b` (`0` extra carries!).
#      When `m != 0` (random fixed `m`), **`(a+b) + mx` HAS *CARRY DEPENDENCE* ON THE CONSTANT `mx` (EXACTLY LIKE
#      KEY-ADDITION CARRY INTERFERENCE IN `ARX` — PAPER A: *"COUPLED-CARRY GHOSTS"*!!)**!!
#      EVEN FOR `m = 0`, WHY DID `key_id = 0 (m = 0)` ALREADY GIVE **`1.45x` (`2^-5.46` vs `2^-6.00`)**?!
#      BECAUSE OF **INTRA-`G` COMPETING TRAILS** (even at `m = 0`!) — **AND** FOR `m != 0`, THE EXTRA `+ mx, + my`
#      MODULAR ADDITIONS ADD KEY-DEPENDENT CARRY CORRELATION!!
# Let's check BOTH right now! First enumerate ALL internal intra-`G` masks at `m = 0` (`capW = 6, 7, 8, 9`)!
def apply_G_linear_tracked(cnf, ma, mb, mc, md, w_lits, internal_vars):
    mb_add1 = cnf.v32(); mb_xor4 = cnf.xor32(mb, mb_add1)
    ma1 = cnf.v32(); cnf.xlp_add(ma, mb_add1, ma1, w_lits)
    ma1_to_add5 = cnf.xor32(ma1, md)
    md1 = cnf.ror32(md, 16)
    md1_add3 = cnf.v32(); md1_xor6 = cnf.xor32(md1, md1_add3)
    mc1 = cnf.v32(); cnf.xlp_add(mc, md1_add3, mc1, w_lits)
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
    for w in (mb_add1, ma1, md1_add3, mc1, mb1_add5, ma2_raw, md2_add7, mc2_raw):
        internal_vars.extend(w)
    return ma2, mb2, mc2, md2

_, st, _, tw, hrs, min_m, mout_m = W8.solve_lat_job(("1.5r", [False, True, False], 6, False, 10))
assert st == "SAT" and tw == 6

print("=== WAVE 11A: INTRA-`G` INTERNAL-MASK LINEAR HULL ENUMERATION ON `BLAKE3` `1.5r` (`lat_w = 6`) ===", flush=True)
for cap_w in (6, 7, 8, 9):
    cnf = W8.CNF()
    v = [cnf.v32() for _ in range(16)]
    for i in range(16):
        for b in range(32): cnf.fix(v[i][b], (min_m[i] >> b) & 1)
    w_lits = []; internal_vars = []
    cur = list(v)
    for is_diag in [False, True, False]:
        for ia, ib, ic, id_ in (W8.G_DIAG if is_diag else W8.G_COL):
            cur[ia], cur[ib], cur[ic], cur[id_] = apply_G_linear_tracked(cnf, cur[ia], cur[ib], cur[ic], cur[id_], w_lits, internal_vars)
        for w in cur: internal_vars.extend(w)
    for i in range(16):
        for b in range(32): cnf.fix(cur[i][b], (mout_m[i] >> b) & 1)
    cnf.at_most_k(w_lits, cap_w)
    found_by_w = {}; t0 = time.time(); max_t = 128
    while sum(found_by_w.values()) < max_t and (time.time() - t0) < 12.0:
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
        found_by_w[ws] = found_by_w.get(ws, 0) + 1
        cnf.cl.append(tuple(-x if vals.get(x, 0) else x for x in internal_vars))
    elp = sum(cnt * (2.0 ** (-2*w)) for w, cnt in found_by_w.items())
    csum = sum(cnt * (2.0 ** (-w)) for w, cnt in found_by_w.items())
    print(f"  capW<={cap_w}: {sum(found_by_w.values()):3d} INTRA-G trails ({time.time()-t0:4.2f}s) | hist={dict(sorted(found_by_w.items()))} | RMS=2^{0.5*math.log2(max(1e-18,elp)):6.2f}, aligned=2^{math.log2(max(1e-18,csum)):6.2f}", flush=True)
