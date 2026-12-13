#!/usr/bin/env python3
"""
WAVE 26B — EXACT FEED-FORWARD-INVARIANT (v[i] ^ v[i+8]) SAT LINEAR-MASK FRONTIER ON
REAL BLACK-BOX DIGESTS OF BLAKE3, BLAKE2s, AND BLAKE2b!

In Wave 25A, unconstrained 20-bit LAT_w=1 masks hit 773.5 sigma on 2.5r BLAKE3 and 493.9 sigma
on 3.0r BLAKE2b on internal state v[0..15] BEFORE feed-forward y[i] = v[i] ^ v[i+8] (^ IV[i]).
Now enforce EXACT BLACK-BOX OUTPUT INVARIANCE directly in Wallen xlp^+ SAT:
    Gamma_out[i] == Gamma_out[i+8]  for ALL i = 0..7!
1. Find the EXACT minimum feed-forward-invariant linear weight W_ff across:
   - 0.5r (1 HR: Col or Diag) from any single bit of v_mid -> folded digest y[0..7]
   - 1.0r (2 HR: Col+Diag or Diag+Col) from any single bit of v_mid -> folded digest y[0..7]
   for BOTH 32-bit BLAKE3/BLAKE2s AND 64-bit BLAKE2b!
2. Test every discovered minimum-weight feed-forward-invariant mask LIVE on REAL BLACK-BOX
   FIXED-IV DIGESTS (y[i] = v[i] ^ v[i+8] ^ IV[i]) of 2.0r, 2.5r, and 3.0r BLAKE3, BLAKE2s, & BLAKE2b!
"""
import subprocess, tempfile, os, sys, time
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8
import wave24a_blake2b_3r_dl_and_fixediv_2p5r as W24A

def solve_ff_mask_32(rounds_seq, cap_w, restrict_single_in_bit=True, fixed_word=None):
    cnf = W8.CNF(); v = [cnf.v32() for _ in range(16)]
    all_in = [v[i][b] for i in range(16) for b in range(32)]
    cnf.add(*all_in) # nonzero input mask
    if fixed_word is not None:
        for i in range(16):
            if i != fixed_word:
                for b in range(32): cnf.fix(v[i][b], 0)
    if restrict_single_in_bit:
        cnf.at_most_k(all_in, 1)
    wl = []; cur = list(v)
    for is_diag in rounds_seq:
        for ia, ib, ic, id_ in (W8.G_DIAG if is_diag else W8.G_COL):
            cur[ia], cur[ib], cur[ic], cur[id_] = W8.apply_G_linear(cnf, cur[ia], cur[ib], cur[ic], cur[id_], wl)
    # EXACT FEED-FORWARD INVARIANCE: cur[i][b] == cur[i+8][b] for i=0..7!
    for i in range(8):
        for b in range(32):
            a, bb = cur[i][b], cur[i+8][b]
            cnf.add(-a, bb); cnf.add(a, -bb)
    cnf.at_most_k(wl, cap_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=12", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    if p.returncode != 10:
        return ("UNSAT" if p.returncode == 20 else "TO"), dt, None, None
    vals = {}
    for ln in p.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                vv = int(tok)
                if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
    m_in  = [sum((vals.get(v[i][b], 0) << b) for b in range(32)) for i in range(16)]
    m_out = [sum((vals.get(cur[i][b], 0) << b) for b in range(32)) for i in range(8)] # y[0..7] mask!
    w_real = sum(vals.get(x, 0) for x in wl)
    return "SAT", dt, (m_in, m_out, w_real), None

def solve_ff_mask_64(rounds_seq, cap_w, restrict_single_in_bit=True):
    cnf = W24A.CNF64(); v = [cnf.v64() for _ in range(16)]
    all_in = [v[i][b] for i in range(16) for b in range(64)]
    cnf.add(*all_in)
    if restrict_single_in_bit:
        cnf.at_most_k(all_in, 1)
    wl = []; cur = list(v)
    for is_diag in rounds_seq:
        for ia, ib, ic, id_ in (W24A.G_DIG if is_diag else W24A.G_COL):
            cur[ia], cur[ib], cur[ic], cur[id_] = W24A.apply_B2B_G_lin(cnf, cur[ia], cur[ib], cur[ic], cur[id_], wl)
    for i in range(8):
        for b in range(64):
            a, bb = cur[i][b], cur[i+8][b]
            cnf.add(-a, bb); cnf.add(a, -bb)
    cnf.at_most_k(wl, cap_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=15", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    if p.returncode != 10:
        return ("UNSAT" if p.returncode == 20 else "TO"), dt, None
    vals = {}
    for ln in p.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                vv = int(tok)
                if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
    m_in  = [sum((vals.get(v[i][b], 0) << b) for b in range(64)) for i in range(16)]
    m_out = [sum((vals.get(cur[i][b], 0) << b) for b in range(64)) for i in range(8)]
    w_real = sum(vals.get(x, 0) for x in wl)
    return "SAT", dt, (m_in, m_out, w_real)

print("=== WAVE 26B: EXACT FEED-FORWARD-INVARIANT (v[i]^v[i+8]) LINEAR MASK BOUNDS & SEARCH ===", flush=True)

found_32 = {}
for name, rseq, single in [
    ("B3_0.5r_Col_1b",       [False],       True),
    ("B3_0.5r_Dig_1b",       [True],        True),
    ("B3_0.5r_Dig_anyIn",    [True],        False),
    ("B3_0.5r_Col_anyIn",    [False],       False),
    ("B3_1.0r_ColDig_1b",    [False, True], True),
    ("B3_1.0r_DigCol_1b",    [True, False], True),
    ("B3_1.0r_ColDig_anyIn", [False, True], False),
    ("B3_1.0r_DigCol_anyIn", [True, False], False),
]:
    print(f"\n--- {name} ---", flush=True)
    for cap in range(0, 14):
        st, dt, sol, _ = solve_ff_mask_32(rseq, cap, single)
        print(f"  cap={cap:2d}: {st:5s} ({dt:.2f}s)", end="", flush=True)
        if sol:
            mi, mo, wr = sol
            in_nz = [(i, hex(mi[i])) for i in range(16) if mi[i]]
            out_nz = [(i, hex(mo[i])) for i in range(8) if mo[i]]
            print(f" -> EXACT MIN W_ff={wr}! in={in_nz}, y_mask={out_nz}", flush=True)
            found_32[name] = sol
            break
        print("", flush=True)
        if st == "TO": break

found_64 = {}
for name, rseq, single in [
    ("B2B_0.5r_Col_1b",      [False],       True),
    ("B2B_0.5r_Dig_1b",      [True],        True),
    ("B2B_0.5r_Dig_anyIn",   [True],        False),
    ("B2B_1.0r_ColDig_1b",   [False, True], True),
    ("B2B_1.0r_DigCol_1b",   [True, False], True),
]:
    print(f"\n--- {name} ---", flush=True)
    for cap in range(0, 12):
        st, dt, sol = solve_ff_mask_64(rseq, cap, single)
        print(f"  cap={cap:2d}: {st:5s} ({dt:.2f}s)", end="", flush=True)
        if sol:
            mi, mo, wr = sol
            in_nz = [(i, hex(mi[i])) for i in range(16) if mi[i]]
            out_nz = [(i, hex(mo[i])) for i in range(8) if mo[i]]
            print(f" -> EXACT MIN W_ff={wr}! in={in_nz}, y_mask={out_nz}", flush=True)
            found_64[name] = sol
            break
        print("", flush=True)
        if st == "TO": break
