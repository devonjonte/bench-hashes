#!/usr/bin/env python3
"""
Wave 79D (TICK 10):
  1. Test 1-block FIPS 202 SHA3-256 100%-symmetric A_2 (multiple seeds, 45s) + 2-block SHA3-256!
  2. Test 1-block TurboSHAKE128 100%-symmetric A_2 + 100%-symmetric 4-round DIGEST (dig_asym(A_4) == 0,
     so the ENTIRE 256-bit 4-round digest is a 128-bit repeated half-lane pattern -> 2^{64} birthday!!)
     AND test 100%-symmetric A_3!
  3. Export our verified concrete 167-byte TurboSHAKE128 100%-symmetric A_2 witness + measure exact
     5-round & 6-round half-lane symmetry survival!
"""
import json, os, subprocess, tempfile, time

src = open("/home/devon/overnight_bt/wave79b_SHA3_HALFLANE_SYMMETRY_ASSAULT.py").read()
exec(src.split('print("=== 1.')[0], globals())

def solve_sym(name, rate_lanes, pad_byte, sym_at_r, also_dig_sym_at=None, tlim=45, seed=79, init_sym_cap=None):
    cnf = CNF()
    A = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    m_list = []
    for i in range(rate_lanes):
        x, y = i % 5, i // 5; nb = 56 if i == rate_lanes - 1 else 64
        for z in range(nb):
            v = cnf.new(); A[x][y][z] = v; m_list.append((x, y, z, v))
    px, py = (rate_lanes - 1) % 5, (rate_lanes - 1) // 5
    for b in range(8): A[px][py][56 + b] = cnf.T if ((pad_byte >> b) & 1) else cnf.F
    if init_sym_cap is not None:
        # 2nd block with a 100%-symmetric capacity (or arbitrary fixed 1st-block capacity)!
        for i in range(rate_lanes, 25):
            x, y = i % 5, i // 5; v64 = init_sym_cap[x][y]
            for z in range(64): A[x][y][z] = cnf.T if ((v64 >> z) & 1) else cnf.F

    max_r = max(sym_at_r, also_dig_sym_at or 0)
    for ir in range(max_r):
        C = [[cnf.xor_list([A[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                bx, by = y, (2*x + 3*y) % 5; r = RHO[x][y]
                for z in range(64): B[bx][by][(z + r) % 64] = cnf.xor2(A[x][y][z], D[x][z])
        An = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                for z in range(64):
                    v = cnf.xor2(B[x][y][z], cnf.and2(-B[(x+1)%5][y][z], B[(x+2)%5][y][z]))
                    if x == 0 and y == 0 and ((RC[ir] >> z) & 1): v = -v
                    An[x][y][z] = v
        A = An
        if ir + 1 == sym_at_r:
            for x in range(5):
                for y in range(5):
                    for z in range(32): cnf.eq_const(cnf.xor2(A[x][y][z], A[x][y][z+32]), 0)
        if also_dig_sym_at and ir + 1 == also_dig_sym_at:
            for x in range(4):
                for z in range(32): cnf.eq_const(cnf.xor2(A[x][0][z], A[x][0][z+32]), 0)

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    if res.returncode != 10:
        print(f"  [{name:48s}] {'UNSAT' if res.returncode==20 else 'T/O'} in {dt:.2f}s (vars={cnf.nv})", flush=True)
        return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    st = [[0]*5 for _ in range(5)]
    for x, y, z, v in m_list:
        if v in vals: st[x][y] |= 1 << z
    st[px][py] |= pad_byte << 56
    if init_sym_cap is not None:
        for i in range(rate_lanes, 25): st[i%5][i//5] = init_sym_cap[i%5][i//5]
    a_s = keccak_p(st, sym_at_r); assert sym_diff(a_s) == 0
    ds = [dig_sym_diff(keccak_p(st, r)) for r in range(1, 7)]
    print(f"  [{name:48s}] *** SAT in {dt:.2f}s!! *** dig_asym(R=1..6) = {ds}!", flush=True)
    return st, ds

print("=== 79D: 32-BIT HALF-LANE SYMMETRIC INTERNAL-DIFFERENTIAL ASSAULT ===", flush=True)
# 1. TurboSHAKE128 1-blk 100%-SYM A_2 (export witness!) & A_2 + 3r/4r symmetric digest!
ts2 = solve_sym("TurboSHAKE128 1-blk 100%-SYM A_2", 21, 0x9F, sym_at_r=2, tlim=30, seed=79)
if ts2:
    st, ds = ts2
    msg_b = b"".join(st[i%5][i//5].to_bytes(8,"little") for i in range(21))[:167]
    json.dump({"target": "TurboSHAKE128 1-block 167B 100%-symmetric A_2 (sym_diff(A_2)==0!)",
               "msg_hex": msg_b.hex(), "dig_asym_R1_to_R6": ds},
              open("/home/devon/overnight_bt/wave79d_turboshake_sym_a2_witness.json", "w"), indent=2)
solve_sym("TurboSHAKE128 1-blk SYM A_2 + DIG_SYM R=3", 21, 0x9F, sym_at_r=2, also_dig_sym_at=3, tlim=35, seed=79)
solve_sym("TurboSHAKE128 1-blk SYM A_2 + DIG_SYM R=4", 21, 0x9F, sym_at_r=2, also_dig_sym_at=4, tlim=35, seed=79)
# 2. SHA3-256 1-blk 100%-SYM A_2 (try 2 seeds, 45s) + SHA3-224 1-blk 100%-SYM A_2!
solve_sym("SHA3-224 1-blk 100%-SYM A_2", 18, 0x86, sym_at_r=2, tlim=35, seed=79)
solve_sym("SHA3-256 1-blk 100%-SYM A_2 (seed=101)", 17, 0x86, sym_at_r=2, tlim=45, seed=101)
