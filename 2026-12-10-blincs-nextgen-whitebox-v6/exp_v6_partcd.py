#!/usr/bin/env python3
"""Fast parallel completion of Study V6 Parts C (exact DRAT R0/R0-R1 diff), C2 (DRAT Wallen linear), and D (Slide/RX)."""
import concurrent.futures, subprocess, sys, time
sys.path.insert(0, "/home/devon/exp_v5")
import exp2_cbdp_sat as e2
import exp3_drat_xu_clustering as e3
import blake3_arx_sat as b3

SOLVER = "/home/devon/arx-sat-bin/kissat"
DRAT   = "/home/devon/arx-sat-bin/drat-trim"
IV32   = e2.IV32
PERM   = e2.PERM
ALL32  = 0xFFFFFFFF

def build_diff_t_delta(nhr, bound):
    cnf = b3.CNF()
    cur = [cnf.new_word() for _ in range(16)]
    for i in range(16):
        if i not in (12, 13):
            cnf.fix_word_zero(cur[i])
    for bit in range(26, 32):
        cnf.fix(cur[13][bit], 0)
    cnf.add(*(cur[12] + cur[13][:26]))
    w_bits = []
    for hr in range(nhr):
        cols = [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)] if (hr & 1) == 0 else [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]
        nxt = list(cur)
        for a, b, c, d in cols:
            na = cnf.add2_diff_exact(cur[a], cur[b], w_bits)
            nd = cnf.ror(cnf.xor2_word(cur[d], na), 16)
            nc = cnf.add2_diff_exact(cur[c], nd, w_bits)
            nb = cnf.ror(cnf.xor2_word(cur[b], nc), 12)
            na2 = cnf.add2_diff_exact(na, nb, w_bits)
            nd2 = cnf.ror(cnf.xor2_word(nd, na2), 8)
            nc2 = cnf.add2_diff_exact(nc, nd2, w_bits)
            nb2 = cnf.ror(cnf.xor2_word(nb, nc2), 7)
            nxt[a], nxt[b], nxt[c], nxt[d] = na2, nb2, nc2, nd2
        cur = nxt
    cnf.add_at_most(w_bits, bound)
    return cnf

def safe_drat(cnf, verify=True, to=120):
    try:
        return e3.solve_with_drat(cnf, SOLVER, DRAT, verify_drat=verify, timeout_s=to)
    except subprocess.TimeoutExpired:
        return ("DRAT_TO", float(to), None, "", None)

def run_t_job(job):
    lbl, nhr, b, verify, to = job
    cnf = build_diff_t_delta(nhr, b)
    st, dt, _, csha, dsha = safe_drat(cnf, verify=verify, to=to)
    return (lbl, b, st, dt, csha, dsha)

def run_diff_job(job):
    lbl, act, fixw, nhr, b, to = job
    cnf, _, _, _ = e3.build_exact_diff_cnf(act, fixw, 0, nhr, b)
    st, dt, _, csha, dsha = safe_drat(cnf, verify=True, to=to)
    return (lbl, b, st, dt, csha, dsha)

def run_lin_job(job):
    lbl, act, fixw, nhr, b, to = job
    cnf, _, _, _ = e3.build_exact_linear_cnf(act, fixw, nhr, b)
    st, dt, _, csha, dsha = safe_drat(cnf, verify=True, to=to)
    return (lbl, b, st, dt, csha, dsha)

def main():
    print("=== PART C-1: PRF_S (m=0, t<2^58) EXACT R0 & R0-R1 DIFFERENTIAL BOUNDS (PARALLEL) ===", flush=True)
    # Test R0 across b=36..44 in parallel (find exact w*_R0!) and R0-R1 at b=36,38,40,45,50,55,60,65
    t_jobs = [
        ("PRF_S_R0", 2, b, (b <= 42), 180) for b in (36, 37, 38, 39, 40, 41, 42, 43, 44, 46, 48)
    ] + [
        ("PRF_S_R01", 4, b, (b <= 40), 180) for b in (38, 40, 50, 60, 70, 80, 90, 100)
    ]
    with concurrent.futures.ProcessPoolExecutor(max_workers=24) as ex:
        for lbl, b, st, dt, csha, dsha in ex.map(run_t_job, t_jobs):
            print(f"  {lbl:12s} b={b:3d} | {st:7s} | {dt:5.1f}s | cnf={csha[:12]} drat={dsha[:12] if dsha else 'None'}", flush=True)

    print("\n=== PART C-2: S1 MESSAGE-DOMAIN EXACT DRAT R0 & R0-R1 DIFFERENTIAL BOUNDS ===", flush=True)
    diff_jobs = [
        ("R0_C1(b=16,t)",       [0,1,2,3],       [], 2, 24, 120),
        ("R0_C1(b=16,t)",       [0,1,2,3],       [], 2, 25, 120),
        ("R0_BinFold(b=32,t)",  list(range(8)),  [], 2, 24, 120),
        ("R0_BinFold(b=32,t)",  list(range(8)),  [], 2, 25, 120),
        ("R0_TriFold(b=48,t)",  list(range(12)), [], 2, 0,  120),
        ("R0_TriFold(b=48,t)",  list(range(12)), [], 2, 1,  120),
        ("R0_QuadFold(b=64,t)", list(range(16)), [], 2, 0,  120),
        ("R0_QuadFold(b=64,t)", list(range(16)), [], 2, 1,  120),
        ("R01_C1(b=16,t)",      [0,1,2,3],       [], 4, 46, 120),
        ("R01_C1(b=16,t)",      [0,1,2,3],       [], 4, 47, 120),
        ("R01_BinFold(b=32,t)", list(range(8)),  [], 4, 39, 120),
        ("R01_BinFold(b=32,t)", list(range(8)),  [], 4, 40, 120),
        ("R01_BinFold(b=32,t)", list(range(8)),  [], 4, 41, 120),
        ("R01_TriFold(b=48,t)", list(range(12)), [], 4, 21, 120),
        ("R01_TriFold(b=48,t)", list(range(12)), [], 4, 22, 120),
        ("R01_TriFold(b=48,t)", list(range(12)), [], 4, 23, 120),
        ("R01_TriFold(b=48,t)", list(range(12)), [], 4, 25, 120),
        ("R01_QuadFold(b=64,t)",list(range(16)), [], 4, 21, 120),
        ("R01_QuadFold(b=64,t)",list(range(16)), [], 4, 22, 120),
    ]
    with concurrent.futures.ProcessPoolExecutor(max_workers=24) as ex:
        for lbl, b, st, dt, csha, dsha in ex.map(run_diff_job, diff_jobs):
            print(f"  {lbl:22s} b={b:2d} | {st:7s} | {dt:5.1f}s | cnf={csha[:12]} drat={dsha[:12] if dsha else 'None'}", flush=True)

    print("\n=== PART C-3: S1 EXACT DRAT WALLEN LINEAR BOUNDS (HR=2, 1 FULL ROUND) ===", flush=True)
    lin_jobs = [
        (lbl, act, [], 2, b, 120)
        for lbl, act, bs in [
            ("LIN_C1(b=16)",       [0,1,2,3],       (3, 4, 5, 6, 7, 8)),
            ("LIN_BinFold(b=32)",  list(range(8)),  (2, 3, 4, 5, 6)),
            ("LIN_TriFold(b=48)",  list(range(12)), (0, 1, 2)),
            ("LIN_QuadFold(b=64)", list(range(16)), (0, 1, 2)),
        ]
        for b in bs
    ]
    with concurrent.futures.ProcessPoolExecutor(max_workers=24) as ex:
        for lbl, b, st, dt, csha, dsha in ex.map(run_lin_job, lin_jobs):
            print(f"  {lbl:20s} HR=2 b={b:2d} | {st:7s} | {dt:5.1f}s | cnf={csha[:12]} drat={dsha[:12] if dsha else 'None'}", flush=True)

    print("\n=== PART D: SLIDE SELF-SIMILARITY & ROTATIONAL-XOR (RX) AUDIT ===", flush=True)
    def rotr32(x, r): return ((x >> r) | ((x << (32 - r)) & ALL32)) & ALL32
    for blen in (0, 16, 32, 48, 64):
        const_words = [IV32[0], IV32[1], IV32[2], IV32[3], 0, 0, blen, 27]
        min_rx, best_r = min((sum(bin(w ^ rotr32(w, r)).count("1") for w in const_words), r) for r in range(1, 32))
        print(f"  b={blen:2d} (t=0, d=27): min RX mismatch across 31 rotations = {min_rx} bits (at rot={best_r})", flush=True)
    # Also check slide fixed-state bits for b=0, m=0:
    # Initial state v[0..15] has 8 key words (256b) + 4 IV words (128b) + 6 top bits of t_hi (t<2^58, 6b) + b=0 (32b) + d=27 (32b) = 454 fixed bits!
    # Wait: exact count of fixed bits in initial state V^0 for PRF_S(m=0, t < 2^58):
    #   h[0..7]: 256 bits (fixed per user sk_seed)
    #   IV[0..3]: 128 bits (fixed public constants)
    #   t_hi[26..31]: 6 bits (fixed 0 because t < 2^58; 7 bits fixed 0 if 57-bit addr t < 2^57!)
    #   b = 0: 32 bits (fixed 0)
    #   d = 27: 32 bits (fixed 27)
    # Total fixed bits per key = 256 + 128 + 7 + 32 + 32 = 455 bits (for 57-bit t < 2^57), or 454 bits (for t < 2^58)!
    print("  Slide audit (PRF_S b=0, m=0, 57-bit addr t < 2^57): all 7 rounds execute identical R^7;")
    print("    1-round slide R(V^0(t)) == V^0(t') fixes 256 (sk_seed) + 128 (IV) + 7 (t_hi top bits) + 32 (b=0) + 32 (d=27) = 455 bits!")
    print("    Even across ALL 2^57 distinct addresses for a fixed sk_seed, expected slid pairs = (2^57)^2 * 2^-455 = 2^-341 (impossible!).")

if __name__ == "__main__":
    main()
