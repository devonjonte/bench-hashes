#!/usr/bin/env python3
"""
WAVE 26B-2: Exact 64-bit BLAKE2b feed-forward-invariant (v[i]^v[i+8]) Wallen xlp^+ SAT bounds!
Compare directly against 32-bit BLAKE3 (W_ff: 1b 0.5r/1.0r UNSAT<=13, anyIn Col=4, Dig=6, 1.0r>=7).
"""
import subprocess, tempfile, os, sys, time
sys.path.insert(0, "/home/devon/overnight_bt")
import wave24a_blake2b_3r_dl_and_fixediv_2p5r as W24A

def solve_ff_mask_64(rounds_seq, cap_w, restrict_single_in_bit=True):
    cnf = W24A.CNF64(); v = [cnf.v64() for _ in range(16)]
    all_in = [v[i][b] for i in range(16) for b in range(64)]
    cnf.cl.append(all_in)
    if restrict_single_in_bit:
        cnf.at_most_k(all_in, 1)
    wl = []; cur = list(v)
    for is_diag in rounds_seq:
        for ia, ib, ic, id_ in (W24A.G_DIG if is_diag else W24A.G_COL):
            cur[ia], cur[ib], cur[ic], cur[id_] = W24A.apply_B2B_G_lin(cnf, cur[ia], cur[ib], cur[ic], cur[id_], wl)
    for i in range(8):
        for b in range(64):
            a, bb = cur[i][b], cur[i+8][b]
            cnf.cl.append([-a, bb]); cnf.cl.append([a, -bb])
    cnf.at_most_k(wl, cap_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=12", fn], capture_output=True, text=True)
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

print("=== WAVE 26B-2: 64-BIT BLAKE2b FEED-FORWARD-INVARIANT (v[i]^v[i+8]) SAT BOUNDS ===", flush=True)
for name, rseq, single in [
    ("B2B_0.5r_Col_1b",    [False],       True),
    ("B2B_0.5r_Dig_1b",    [True],        True),
    ("B2B_0.5r_Col_anyIn", [False],       False),
    ("B2B_0.5r_Dig_anyIn", [True],        False),
    ("B2B_1.0r_ColDig_1b", [False, True], True),
    ("B2B_1.0r_DigCol_1b", [True, False], True),
]:
    print(f"\n--- {name} ---", flush=True)
    for cap in range(0, 12):
        st, dt, sol = solve_ff_mask_64(rseq, cap, single)
        print(f"  cap={cap:2d}: {st:5s} ({dt:.2f}s)", end="", flush=True)
        if sol:
            mi, mo, wr = sol
            in_nz = [(i, hex(mi[i])) for i in range(16) if mi[i]]
            out_nz = [(i, hex(mo[i])) for i in range(8) if mo[i]]
            print(f" -> EXACT MIN W_ff={wr}! in={in_nz[:6]}..., y_mask={out_nz}", flush=True)
            break
        print("", flush=True)
        if st == "TO": break
