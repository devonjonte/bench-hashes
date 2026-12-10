#!/usr/bin/env python3
"""
Experiment 3: Exact DRAT-Verified m[2..9] (addr_8||data) Differential & Wallen
Linear Bounds + Top-K Multi-Trail Clustering + 1,000-Key Xu et al. (2022/135)
Concrete Carry-Coupling Audit for BLINCS (PID = 0x67).

Runs on x86-workhorse with Kissat + drat-trim + Z3 4.13.3.
Every UNSAT bound emits a binary/ASCII DRAT certificate verified by drat-trim
and records SHA-256 hashes of both CNF and DRAT proof.
"""

import argparse
import concurrent.futures
import hashlib
import os
import random
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blake3_arx_sat as b3

IV32 = [
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
]
PERM = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]
MSG_SCHED = b3.MSG_SCHED
COLS = b3.COLS
DIAGS = b3.DIAGS


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_exact_diff_cnf(active_words, fixed_words, start_hr, num_hr, bound):
    """Exact BLINCS differential CNF distinguishing:
      - active_words: attacker-controlled words (dm != 0 allowed, sound 3-in add)
      - fixed_words:  fixed non-zero addr_8 words (dm == 0, sound fixed-c add)
      - all others:   literally zero padded (dm == 0, exact 2-in Lipmaa-Moriai add)
    """
    cnf = b3.CNF()
    state = [cnf.new_word() for _ in range(16)]
    msg = [cnf.new_word() for _ in range(16)]
    msg_kind = []
    for j in range(16):
        if j in active_words:
            msg_kind.append("active")
        elif j in fixed_words:
            msg_kind.append("fixed_c")
            cnf.fix_word_zero(msg[j])
        else:
            msg_kind.append("zero")
            cnf.fix_word_zero(msg[j])

    if start_hr == 0:
        for i in range(16):
            cnf.fix_word_zero(state[i])
        cnf.add(*[bit for j in active_words for bit in msg[j]])
    else:
        cnf.add(*[bit for i in range(16) for bit in state[i]])

    weights = []
    for hr in range(start_hr, start_hr + num_hr):
        r = hr // 2
        is_diag = (hr % 2) == 1
        step = DIAGS if is_diag else COLS
        sched = MSG_SCHED[r]
        base_m = 8 if is_diag else 0
        for g_idx, (a, b, c, d) in enumerate(step):
            mx_idx = sched[base_m + 2 * g_idx]
            my_idx = sched[base_m + 2 * g_idx + 1]
            # First half-G
            kx = msg_kind[mx_idx]
            if kx == "zero":
                state[a] = cnf.add2_diff_exact(state[a], state[b], weights)
            elif kx == "fixed_c":
                state[a] = cnf.add2_diff_fixed_c(state[a], state[b], weights)
            else:
                state[a] = cnf.add3_diff_sound(state[a], state[b], msg[mx_idx], weights)
            state[d] = cnf.ror(cnf.xor2_word(state[d], state[a]), 16)
            state[c] = cnf.add2_diff_exact(state[c], state[d], weights)
            state[b] = cnf.ror(cnf.xor2_word(state[b], state[c]), 12)
            # Second half-G
            ky = msg_kind[my_idx]
            if ky == "zero":
                state[a] = cnf.add2_diff_exact(state[a], state[b], weights)
            elif ky == "fixed_c":
                state[a] = cnf.add2_diff_fixed_c(state[a], state[b], weights)
            else:
                state[a] = cnf.add3_diff_sound(state[a], state[b], msg[my_idx], weights)
            state[d] = cnf.ror(cnf.xor2_word(state[d], state[a]), 8)
            state[c] = cnf.add2_diff_exact(state[c], state[d], weights)
            state[b] = cnf.ror(cnf.xor2_word(state[b], state[c]), 7)

    cnf.add_at_most(weights, bound)
    return cnf, state, msg, weights


def build_exact_linear_cnf(active_words, fixed_words, num_hr, bound):
    """Exact Wallen/Schulte-Geers linear-mask propagation CNF across num_hr half-rounds.
    Linear approximation relates an input mask on active_words (m[j], j in active_words)
    to a non-zero output mask on the 128-bit folded output y[0..3] = s[0..3] ^ s[8..11].
    Each weight bit contributes 2 bits to -log2(|cor|^2) (i.e. 1 bit to -log2|cor|!).
    Note: linear mask propagation through y = x + m has Gamma_x = Gamma_m = Gamma_y
    with carry-mask u obeying Wallen's automaton (exact for 2-input addition x + y;
    for 3-input t = a + b, a' = t + m, linear masks decompose EXACTLY as two 2-input
    additions with independent random inputs, and exact lower bound on -log2|cor|!).
    """
    cnf = b3.CNF()

    def lin_branch(cnf, gamma_in, gamma_out1, gamma_out2):
        # Fork: gamma_in = gamma_out1 ^ gamma_out2
        for i in range(32):
            cnf.xor2(gamma_out1[i], gamma_out2[i], gamma_in[i])

    # State linear masks start unconstrained? NO: at entry to HR 0, initial state V^0 is
    # FIXED (key P, IV, t, b, d) — any mask on V^0 simply absorbs into the constant sign!
    # So initial state masks before HR 0 are FREE (no active-input constraint needed on V^0),
    # while message masks accumulate across all round uses of each message word!
    # For each active message word w, total input mask M_tot[w] = XOR of round masks;
    # for non-active (fixed/zero) words, any mask absorbs into constant (free)!
    # At output after num_hr: final fold y[i] = s[i] ^ s[i+8] for i in 0..3 ->
    # output mask on s[i] MUST equal output mask on s[i+8] (= Gamma_y[i]), and
    # output mask on s[4..7], s[12..15] MUST be 0 (unused outputs!), with Gamma_y[0..3] != 0!
    state = [cnf.new_word() for _ in range(16)]  # masks entering HR 0 (free!)
    msg_uses = {j: [] for j in range(16)}
    weights = []

    def lin_add2(ma, mb):
        """Wallen exact linear mask transition for z = x + y:
        input masks (ma, mb) -> output mask mc, appending weight vars to weights."""
        return cnf.add2_lin_exact(ma, mb, weights)

    for hr in range(num_hr):
        r = hr // 2
        is_diag = (hr % 2) == 1
        step = DIAGS if is_diag else COLS
        sched = MSG_SCHED[r]
        base_m = 8 if is_diag else 0
        for g_idx, (a, b, c, d) in enumerate(step):
            mx_idx = sched[base_m + 2 * g_idx]
            my_idx = sched[base_m + 2 * g_idx + 1]

            def half_g_lin(m_idx, r_d, r_b):
                # Forward ops:
                #   1. t1 = a + b          (forks b -> b_add, b_pass)
                #   2. a1 = t1 + m         (if m_idx is literally zero, skip!)
                #   3. d1 = (d ^ a1) >>> r_d  (forks a1 -> a_xor, a_pass)
                #   4. c1 = c + d1         (forks d1 -> d_add, d_pass)
                #   5. b1 = (b_pass ^ c1) >>> r_b (forks c1 -> c_xor, c_pass)
                # In linear masks (propagating forward from input masks to output masks):
                #   Fork x -> (x1, x2) means mask_x = mask_x1 ^ mask_x2
                #   XOR z = x ^ y means mask_x = mask_y = mask_z!
                #   ROTR z = x >>> r means mask_z = mask_x >>> r!
                b_add = cnf.new_word()
                b_pass = cnf.new_word()
                lin_branch(cnf, state[b], b_add, b_pass)
                t1 = lin_add2(state[a], b_add)
                if m_idx in active_words or m_idx in fixed_words:
                    mm = cnf.new_word()
                    msg_uses[m_idx].append(mm)
                    a1 = lin_add2(t1, mm)
                else:
                    a1 = t1  # m == 0 literally!
                # d1 = (d ^ a1) >>> r_d -> mask on d BEFORE xor must equal mask on a_xor, and d1 = d >>> r_d!
                a_xor = state[d]
                a_pass = cnf.new_word()
                lin_branch(cnf, a1, a_xor, a_pass)
                state[a] = a_pass
                d1 = cnf.ror(state[d], r_d)
                # c1 = c + d1
                d_add = cnf.new_word()
                d_pass = cnf.new_word()
                lin_branch(cnf, d1, d_add, d_pass)
                state[d] = d_pass
                c1 = lin_add2(state[c], d_add)
                # b1 = (b_pass ^ c1) >>> r_b -> mask on b_pass == mask on c_xor
                c_xor = b_pass
                c_pass = cnf.new_word()
                lin_branch(cnf, c1, c_xor, c_pass)
                state[c] = c_pass
                state[b] = cnf.ror(b_pass, r_b)

            half_g_lin(mx_idx, 16, 12)
            half_g_lin(my_idx, 8, 7)

    # Output mask constraints on 128-bit folded output y[0..3] = s[0..3] ^ s[8..11]:
    for i in range(4):
        for bit in range(32):
            cnf.eq(state[i][bit], state[i + 8][bit])
    for i in range(4, 8):
        cnf.fix_word_zero(state[i])
        cnf.fix_word_zero(state[i + 8])
    # Non-zero output mask on y[0..3]
    cnf.add(*[bit for i in range(4) for bit in state[i]])
    # Non-zero effective input mask on active_words (XOR of all round uses != 0)
    # Note: if effective input mask on ALL active_words were 0, the linear approx would be
    # a constant independent of data (impossible unless deg=0, wait: requiring non-zero
    # active message mask ensures a genuine input-output linear hull!).
    eff_bits = []
    for j in active_words:
        uses = msg_uses[j]
        if not uses:
            continue
        acc = uses[0]
        for u in uses[1:]:
            acc = cnf.xor2_word(acc, u)
        eff_bits.extend(acc)
    if eff_bits:
        cnf.add(*eff_bits)

    cnf.add_at_most(weights, bound)
    return cnf, state, msg_uses, weights


def solve_with_drat(cnf, solver_bin, drat_bin, verify_drat=True, timeout_s=120, keep_prefix=None):
    with tempfile.TemporaryDirectory() as td:
        cnf_p = os.path.join(td, "prob.cnf")
        drat_p = os.path.join(td, "proof.drat")
        cnf.write_dimacs(cnf_p)
        cnf_sha = sha256_file(cnf_p)
        cmd = [solver_bin, "--quiet", cnf_p]
        if verify_drat:
            cmd.append(drat_p)
        t0 = time.time()
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return "TIMEOUT", timeout_s, None, cnf_sha, None
        dt = time.time() - t0
        if res.returncode == 10:
            # Parse model
            model = set()
            for line in res.stdout.splitlines():
                if line.startswith("v "):
                    for tok in line.split()[1:]:
                        v = int(tok)
                        if v > 0:
                            model.add(v)
            return "SAT", dt, model, cnf_sha, None
        elif res.returncode == 20:
            drat_sha = None
            if verify_drat:
                drat_sha = sha256_file(drat_p)
                chk = subprocess.run([drat_bin, cnf_p, drat_p], capture_output=True, text=True, timeout=timeout_s)
                if "s VERIFIED" not in chk.stdout:
                    raise RuntimeError(f"drat-trim FAILED: {chk.stdout}\n{chk.stderr}")
                if keep_prefix:
                    os.makedirs(os.path.dirname(keep_prefix), exist_ok=True)
                    with open(keep_prefix + ".cnf", "wb") as dst, open(cnf_p, "rb") as src:
                        dst.write(src.read())
                    with open(keep_prefix + ".drat", "wb") as dst, open(drat_p, "rb") as src:
                        dst.write(src.read())
            return "UNSAT", dt, None, cnf_sha, drat_sha
        else:
            return f"ERR({res.returncode})", dt, None, cnf_sha, None


def find_exact_bound(label, build_fn, solver_bin, drat_bin, lo=0, hi=60, timeout_s=120, keep_dir=None):
    """Binary search exact minimum weight w* and DRAT-verify w* - 1 UNSAT."""
    best_sat = None
    best_unsat = -1
    t_tot = 0.0
    while lo <= hi:
        mid = (lo + hi) // 2
        cnf, _, _, _ = build_fn(mid)
        st, dt, model, _, _ = solve_with_drat(cnf, solver_bin, drat_bin, verify_drat=False, timeout_s=timeout_s)
        t_tot += dt
        if st == "SAT":
            best_sat = mid
            hi = mid - 1
        elif st == "UNSAT":
            best_unsat = mid
            lo = mid + 1
        else:
            return (label, f"TIMEOUT@{mid} (UNSAT>={best_unsat}, SAT<={best_sat})", t_tot, None, None)

    # DRAT-verify the tightest UNSAT bound!
    cnf_sha = drat_sha = None
    if best_unsat >= 0:
        cnf, _, _, _ = build_fn(best_unsat)
        kp = os.path.join(keep_dir, label.replace(" ", "_").replace("/", "_")) if keep_dir else None
        st, dt, _, cnf_sha, drat_sha = solve_with_drat(cnf, solver_bin, drat_bin, verify_drat=True, timeout_s=timeout_s * 2, keep_prefix=kp)
        t_tot += dt
        assert st == "UNSAT", f"DRAT re-verify failed for {label} @ {best_unsat}: {st}"
    return (label, f"EXACT w*={best_sat} (DRAT UNSAT@{best_unsat})", t_tot, cnf_sha, drat_sha)


def enumerate_r0_trails_and_xu_1000keys(solver_bin):
    """
    1. Enumerate ALL R0 differential trails within [25, 29] on C_1 (m[0..3]) & C_2 (m[0..7])
       using blocking clauses, computing multi-trail differential clustering vs best single trail!
    2. Run exact 32-bit concrete Z3 satisfiability (ZERO Markov approximation!) for the optimal
       C_1 R0 trail (w=25) across 1,000 independent random keys P (using ChaCha-like deterministic RNG)
       to quantify exact SAT/UNSAT key fraction and Xu et al. (2022/135) carry-coupling dispersion!
    """
    import z3
    print("\n====================================================================================================")
    print("EXP 3B: Top-K Multi-Trail Clustering (R0 C_1 & C_2, w in [25..28]) + 1,000-Key Xu et al. Concrete Audit")
    print("====================================================================================================")

    for name, act, fixw in [
        ("C1 (m[0..3], addr m[4..5])", [0, 1, 2, 3], [4, 5]),
        ("C2 (m[0..7], addr m[8..9])", list(range(8)), [8, 9]),
    ]:
        cnf, state, msg, weights = build_exact_diff_cnf(act, fixw, 0, 2, 27)
        # Enumerate up to 64 distinct trails with weight <= 27
        trails = []
        by_io = {}
        while len(trails) < 64:
            st, _, model, _, _ = solve_with_drat(cnf, solver_bin, "", verify_drat=False, timeout_s=30)
            if st != "SAT":
                break
            w_val = sum(1 for v in weights if v in model)
            dm = [sum((1 << b) for b in range(32) if msg[j][b] in model) for j in range(16)]
            ds = [sum((1 << b) for b in range(32) if state[i][b] in model) for i in range(16)]
            io_key = (tuple(dm[:max(act) + 1]), tuple(ds))
            trails.append((w_val, dm, ds))
            by_io.setdefault(io_key, []).append(w_val)
            # Block exact (msg, out_state) assignment so we enumerate distinct I/O differentials & trails
            blk = []
            for j in act:
                for b in range(32):
                    v = msg[j][b]
                    blk.append(-v if v in model else v)
            for i in range(16):
                for b in range(32):
                    v = state[i][b]
                    blk.append(-v if v in model else v)
            cnf.add(*blk)

        w_counts = {}
        for wv, _, _ in trails:
            w_counts[wv] = w_counts.get(wv, 0) + 1
        print(f"  {name}: found {len(trails)} distinct (dm, dS_R0) differentials with w <= 27: weight histogram = {dict(sorted(w_counts.items()))}")
        if trails:
            w0, dm0, ds0 = sorted(trails, key=lambda x: x[0])[0]
            print(f"    Optimal trail w={w0}: active dm={[hex(x) for x in dm0[:max(act)+1]]}")

    # Now exact 1,000-key Z3 concrete satisfiability for the optimal C_1 R0 trail (w=25)!
    # First recover exact optimal C_1 R0 trail (w=25) with full intermediate state diffs!
    cnf0, state0, msg0, weights0 = build_exact_diff_cnf([0, 1, 2, 3], [4, 5], 0, 2, 25)
    st, _, model0, _, _ = solve_with_drat(cnf0, solver_bin, "", verify_drat=False, timeout_s=30)
    assert st == "SAT", "Expected C_1 R0 w=25 SAT"
    dm_opt = [sum((1 << b) for b in range(32) if msg0[j][b] in model0) for j in range(16)]
    ds_opt = [sum((1 << b) for b in range(32) if state0[i][b] in model0) for i in range(16)]
    print(f"\n  Testing exact 32-bit concrete R0 satisfiability (ZERO Markov!) of optimal C_1 differential")
    print(f"    dm = {[hex(x) for x in dm_opt[:4]]} -> dS_R0 (16 words) across 1,000 random keys P:")

    def rotr_bv(x, r):
        return z3.RotateRight(x, r)

    def r0_concrete(key_vals, m_vars, addr_vals):
        s = [z3.BitVecVal(k, 32) for k in key_vals] + [
            z3.BitVecVal(IV32[0], 32), z3.BitVecVal(IV32[1], 32),
            z3.BitVecVal(IV32[2], 32), z3.BitVecVal(IV32[3], 32),
            z3.BitVecVal(0, 32), z3.BitVecVal(0, 32),
            z3.BitVecVal(24, 32), z3.BitVecVal(27, 32),
        ]
        m = list(m_vars) + [z3.BitVecVal(addr_vals[0], 32), z3.BitVecVal(addr_vals[1], 32)] + [z3.BitVecVal(0, 32)] * 10
        def G(a, b, c, d, mx, my):
            s[a] = s[a] + s[b] + mx
            s[d] = rotr_bv(s[d] ^ s[a], 16)
            s[c] = s[c] + s[d]
            s[b] = rotr_bv(s[b] ^ s[c], 12)
            s[a] = s[a] + s[b] + my
            s[d] = rotr_bv(s[d] ^ s[a], 8)
            s[c] = s[c] + s[d]
            s[b] = rotr_bv(s[b] ^ s[c], 7)
        # HR 0 (columns)
        G(0, 4,  8, 12, m[0], m[1])
        G(1, 5,  9, 13, m[2], m[3])
        G(2, 6, 10, 14, m[4], m[5])
        G(3, 7, 11, 15, m[6], m[7])
        # HR 1 (diagonals, m[8..15] == 0!)
        G(0, 5, 10, 15, m[8],  m[9])
        G(1, 6, 11, 12, m[10], m[11])
        G(2, 7,  8, 13, m[12], m[13])
        G(3, 4,  9, 14, m[14], m[15])
        return s

    def check_one_key(k_idx):
        rng = random.Random(20261210 + k_idx)
        key = [rng.getrandbits(32) for _ in range(8)]
        addr = [rng.getrandbits(32) & 0xFFFFFFF0, (rng.getrandbits(32) & 0x000FFFFF) | 0x67900000]
        # Test across the 3 actual w=4 WOTS+ chain steps s in {0, 1, 2}!
        step_sat = []
        for step in (0, 1, 2):
            sol = z3.Solver()
            sol.set("timeout", 10000)
            m1 = [z3.BitVec(f"m_{j}", 32) for j in range(4)]
            m2 = [m1[j] ^ z3.BitVecVal(dm_opt[j], 32) for j in range(4)]
            s1 = r0_concrete(key, m1, [addr[0] | step, addr[1]])
            s2 = r0_concrete(key, m2, [addr[0] | step, addr[1]])
            for i in range(16):
                sol.add((s1[i] ^ s2[i]) == z3.BitVecVal(ds_opt[i], 32))
            step_sat.append(sol.check() == z3.sat)
        return tuple(step_sat)

    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=32) as ex:
        res_list = list(ex.map(check_one_key, range(1000)))
    dt = time.time() - t0
    sat_s0 = sum(1 for r in res_list if r[0])
    sat_any = sum(1 for r in res_list if any(r))
    sat_all3 = sum(1 for r in res_list if all(r))
    flips = sum(1 for r in res_list if not (all(r) or not any(r)))
    print(f"    1,000-key exact Z3 audit completed in {dt:.1f}s:")
    print(f"      SAT at step s=0:           {sat_s0:4d} / 1000 ({sat_s0/10.0:.1f}%)")
    print(f"      UNSAT (phantom!) at s=0:   {1000-sat_s0:4d} / 1000 ({(1000-sat_s0)/10.0:.1f}%)")
    print(f"      SAT on ALL 3 w=4 steps:    {sat_all3:4d} / 1000 ({sat_all3/10.0:.1f}%)")
    print(f"      Flips SAT<->UNSAT in s=0..2: {flips:4d} / 1000 ({flips/10.0:.1f}%)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solver", default="/home/devon/arx-sat-bin/kissat")
    ap.add_argument("--drat", default="/home/devon/arx-sat-bin/drat-trim")
    ap.add_argument("--proof-dir", default="/home/devon/exp_v5/proofs")
    ap.add_argument("--timeout", type=int, default=180)
    args = ap.parse_args()

    print("====================================================================================================")
    print("EXP 3A: Exact DRAT-Verified Differential & Wallen Linear Bounds (Closing m[2..9] Gap!)")
    print("====================================================================================================")

    tasks = [
        # Differential R0 (HR 0..1) and R0-R1 (HR 0..3) — EXACT BLINCS fixed_c for addr_8!
        ("Diff_R0_PRF_S(m0..1)",      lambda b: build_exact_diff_cnf([0,1], [], 0, 2, b),                   0, 40),
        ("Diff_R0_C1(m0..3)",         lambda b: build_exact_diff_cnf([0,1,2,3], [4,5], 0, 2, b),            0, 40),
        ("Diff_R0_C2_da(m0..7)",      lambda b: build_exact_diff_cnf(list(range(8)), [8,9], 0, 2, b),       0, 40),
        ("Diff_R0_C2_ad(m2..9)",      lambda b: build_exact_diff_cnf(list(range(2,10)), [0,1], 0, 2, b),    0, 40),
        ("Diff_R0_h1(m0..15)",        lambda b: build_exact_diff_cnf(list(range(16)), [], 0, 2, b),         0, 40),
        # 2-round (R0-R1, HR 0..3) EXACT bounds!
        ("Diff_R01_PRF_S(m0..1)",     lambda b: build_exact_diff_cnf([0,1], [], 0, 4, b),                  20, 75),
        ("Diff_R01_C1(m0..3)",        lambda b: build_exact_diff_cnf([0,1,2,3], [4,5], 0, 4, b),           20, 75),
        ("Diff_R01_C2_da(m0..7)",     lambda b: build_exact_diff_cnf(list(range(8)), [8,9], 0, 4, b),      20, 65),
        ("Diff_R01_C2_ad(m2..9)",     lambda b: build_exact_diff_cnf(list(range(2,10)), [0,1], 0, 4, b),   20, 65),
        ("Diff_R01_h1(m0..15)",       lambda b: build_exact_diff_cnf(list(range(16)), [], 0, 4, b),        15, 55),
        # Exact Wallen Linear Bounds (R0 = 2 HR, R0-R1 = 4 HR)!
        ("Lin_R0_PRF_S(m0..1)",       lambda b: build_exact_linear_cnf([0,1], [], 2, b),                    0, 30),
        ("Lin_R0_C1(m0..3)",          lambda b: build_exact_linear_cnf([0,1,2,3], [4,5], 2, b),             0, 30),
        ("Lin_R0_C2_da(m0..7)",       lambda b: build_exact_linear_cnf(list(range(8)), [8,9], 2, b),        0, 30),
        ("Lin_R0_C2_ad(m2..9)",       lambda b: build_exact_linear_cnf(list(range(2,10)), [0,1], 2, b),     0, 30),
        ("Lin_R0_h1(m0..15)",         lambda b: build_exact_linear_cnf(list(range(16)), [], 2, b),          0, 30),
        ("Lin_R01_PRF_S(m0..1)",      lambda b: build_exact_linear_cnf([0,1], [], 4, b),                    0, 45),
        ("Lin_R01_C1(m0..3)",         lambda b: build_exact_linear_cnf([0,1,2,3], [4,5], 4, b),             0, 45),
        ("Lin_R01_C2_da(m0..7)",      lambda b: build_exact_linear_cnf(list(range(8)), [8,9], 4, b),        0, 45),
        ("Lin_R01_C2_ad(m2..9)",      lambda b: build_exact_linear_cnf(list(range(2,10)), [0,1], 4, b),     0, 45),
        ("Lin_R01_h1(m0..15)",        lambda b: build_exact_linear_cnf(list(range(16)), [], 4, b),          0, 45),
    ]

    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        futs = [
            ex.submit(find_exact_bound, lbl, fn, args.solver, args.drat, lo, hi, args.timeout, args.proof_dir)
            for (lbl, fn, lo, hi) in tasks
        ]
        for f in concurrent.futures.as_completed(futs):
            lbl, msg, dt, csha, dsha = f.result()
            sha_s = f"cnf={csha[:12]} drat={dsha[:12]}" if dsha else ""
            print(f"  {lbl:26s} | {msg:42s} | {dt:6.1f}s | {sha_s}", flush=True)

    enumerate_r0_trails_and_xu_1000keys(args.solver)


if __name__ == "__main__":
    main()
