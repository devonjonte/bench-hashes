#!/usr/bin/env python3
"""
Breakthrough 1.1: Exact Multi-Trail Differential & Linear Hull Enumeration (CaDiCaL AllSAT)
+ Z3 Exact Coupled-Carry Ghost-Trail Audit on BLAKE3f (all BLINCS regimes).
"""
import concurrent.futures, json, math, os, subprocess, sys, tempfile, time
import z3

sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import blake3_arx_sat as b3

KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")
ALLSAT = os.path.expanduser("~/arx-sat-bin/allsat_hull")
COLS, DIAGS, MSG_SCHED = b3.COLS, b3.DIAGS, b3.MSG_SCHED
IV32 = [0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
        0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19]


def add_seq_counter_shells(cnf: b3.CNF, lits, k_max: int):
    n = len(lits)
    if n == 0:
        return {w: 0 for w in range(k_max + 1)}
    m = min(k_max + 1, n)
    s = [[cnf.new_var() for _ in range(m)] for _ in range(n)]
    cnf.add(-lits[0], s[0][0])
    for j in range(1, m):
        cnf.add(-s[0][j])
    for i in range(1, n):
        cnf.add(-lits[i], s[i][0])
        cnf.add(-s[i - 1][0], s[i][0])
        for j in range(1, m):
            cnf.add(-lits[i], -s[i - 1][j - 1], s[i][j])
            cnf.add(-s[i - 1][j], s[i][j])
    return {w: (-s[n - 1][w] if w + 1 <= m else 0) for w in range(k_max + 1)}


def solve_model(cnf: b3.CNF, timeout=180):
    with tempfile.TemporaryDirectory(prefix="bt1_opt_") as td:
        cp = os.path.join(td, "q.cnf")
        cnf.write_dimacs(cp)
        p = subprocess.run([KISSAT, cp], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           text=True, timeout=timeout)
        if p.returncode != 10:
            return None
        vals = {}
        for line in p.stdout.splitlines():
            if line.startswith("v "):
                for tok in line.split()[1:]:
                    v = int(tok)
                    if v != 0:
                        vals[abs(v)] = (v > 0)
        # Strict invariant check: every clause in CNF must be satisfied!
        for cl in cnf.clauses:
            if not any((lit > 0 and vals.get(lit, False)) or (lit < 0 and not vals.get(-lit, False)) for lit in cl):
                raise RuntimeError(f"Solver witness violated clause {cl}!")
        return vals


def word_val(vals, w):
    x = 0
    for i, v in enumerate(w):
        if vals.get(v, False):
            x |= (1 << i)
    return x


def fix_word(cnf: b3.CNF, w, val: int):
    for i, v in enumerate(w):
        cnf.fix(v, (val >> i) & 1)


def build_single_g_diff(bound=None, fixed_in=None, fixed_out=None, force_lsb=False):
    cnf = b3.CNF()
    s0 = [cnf.new_word() for _ in range(4)]
    a, b, c, d = s0
    if fixed_in is not None:
        for i in range(4):
            fix_word(cnf, s0[i], fixed_in[i])
    elif force_lsb:
        cnf.fix(s0[0][0], 1)
    else:
        cnf.add(*[v for w in s0 for v in w])
    weights, proj = [], []
    a1 = cnf.add2_diff_exact(a, b, weights); proj.extend(a1)
    d1 = cnf.ror(cnf.xor2_word(d, a1), 16)
    c1 = cnf.add2_diff_exact(c, d1, weights); proj.extend(c1)
    b1 = cnf.ror(cnf.xor2_word(b, c1), 12)
    a2 = cnf.add2_diff_exact(a1, b1, weights); proj.extend(a2)
    d2 = cnf.ror(cnf.xor2_word(d1, a2), 8)
    c2 = cnf.add2_diff_exact(c1, d2, weights); proj.extend(c2)
    b2 = cnf.ror(cnf.xor2_word(b1, c2), 7)
    sout = [a2, b2, c2, d2]
    if fixed_out is not None:
        for i in range(4):
            fix_word(cnf, sout[i], fixed_out[i])
    if bound is not None:
        cnf.add_at_most(weights, bound)
    return cnf, s0, sout, proj, weights


def build_single_g_lin(bound=None, fixed_in=None, fixed_out=None, force_lsb=False):
    cnf = b3.CNF()
    s0 = [cnf.new_word() for _ in range(4)]
    a, b, c, d = s0
    if fixed_in is not None:
        for i in range(4):
            fix_word(cnf, s0[i], fixed_in[i])
    elif force_lsb:
        cnf.fix(s0[0][0], 1)
    else:
        cnf.add(*[v for w in s0 for v in w])
    weights, proj = [], []

    def branch(g_in, g1, g2):
        for i in range(32):
            cnf.xor2(g1[i], g2[i], g_in[i])

    for r_d, r_b in ((16, 12), (8, 7)):
        ba, bp = cnf.new_word(), cnf.new_word(); branch(b, ba, bp)
        a1 = cnf.add2_lin_exact(a, ba, weights)
        ax, ap = d, cnf.new_word(); branch(a1, ax, ap); a = ap
        d1 = cnf.ror(d, r_d)
        da, dp = cnf.new_word(), cnf.new_word(); branch(d1, da, dp); d = dp
        c1 = cnf.add2_lin_exact(c, da, weights)
        cx, cp = bp, cnf.new_word(); branch(c1, cx, cp); c = cp
        b = cnf.ror(bp, r_b)
        proj.extend(ba + a1 + da + c1)
    sout = [a, b, c, d]
    if fixed_out is not None:
        for i in range(4):
            fix_word(cnf, sout[i], fixed_out[i])
    if bound is not None:
        cnf.add_at_most(weights, bound)
    return cnf, s0, sout, proj, weights


def build_hr_diff(mode: str, num_hr: int, bound=None, fixed_in=None, fixed_out=None, fixed_msg=None):
    cnf = b3.CNF()
    s_init = [cnf.new_word() for _ in range(16)]
    state = list(s_init)
    msg = [cnf.new_word() for _ in range(16)]
    if mode in ("m0_free", "m0_0x4"):
        for j in range(16):
            cnf.fix_word_zero(msg[j])
    if fixed_in is not None:
        for i in range(16):
            fix_word(cnf, s_init[i], fixed_in[i])
    else:
        if mode == "m0_0x4":
            for w in list(range(12)) + [14, 15]:
                cnf.fix_word_zero(s_init[w])
            for bit in range(26, 32):
                cnf.add(-s_init[13][bit])
            cnf.add(*(s_init[12] + s_init[13][:26]))
        elif mode == "quad_coll":
            for i in range(16):
                cnf.fix_word_zero(s_init[i])
            if fixed_msg is None:
                cnf.add(*[v for w in msg for v in w])
        else:
            cnf.add(*(s_init[0] + s_init[4] + s_init[8] + s_init[12]))
    if fixed_msg is not None:
        for j in range(16):
            fix_word(cnf, msg[j], fixed_msg[j])

    weights, proj = [], []
    for hr in range(num_hr):
        r, is_diag = hr // 2, (hr & 1) == 1
        step = DIAGS if is_diag else COLS
        sched = MSG_SCHED[r]
        base_m = 8 if is_diag else 0
        for g_idx, (a, b, c, d) in enumerate(step):
            mx_idx, my_idx = sched[base_m + 2 * g_idx], sched[base_m + 2 * g_idx + 1]
            if mode == "quad_coll":
                state[a] = cnf.add3_diff_sound(state[a], state[b], msg[mx_idx], weights)
            else:
                state[a] = cnf.add2_diff_exact(state[a], state[b], weights)
            proj.extend(state[a])
            state[d] = cnf.ror(cnf.xor2_word(state[d], state[a]), 16)
            state[c] = cnf.add2_diff_exact(state[c], state[d], weights)
            proj.extend(state[c])
            state[b] = cnf.ror(cnf.xor2_word(state[b], state[c]), 12)
            if mode == "quad_coll":
                state[a] = cnf.add3_diff_sound(state[a], state[b], msg[my_idx], weights)
            else:
                state[a] = cnf.add2_diff_exact(state[a], state[b], weights)
            proj.extend(state[a])
            state[d] = cnf.ror(cnf.xor2_word(state[d], state[a]), 8)
            state[c] = cnf.add2_diff_exact(state[c], state[d], weights)
            proj.extend(state[c])
            state[b] = cnf.ror(cnf.xor2_word(state[b], state[c]), 7)
    if fixed_out is not None:
        for i in range(16):
            fix_word(cnf, state[i], fixed_out[i])
    elif mode == "quad_coll":
        for i in range(4):
            for bit in range(32):
                cnf.eq(state[i][bit], state[i + 8][bit])
    if bound is not None:
        cnf.add_at_most(weights, bound)
    return cnf, s_init, state, msg, proj, weights


def build_hr_lin(num_hr: int, bound=None, fixed_in=None, fixed_out=None, folded_out=True):
    cnf = b3.CNF()
    s_init = [cnf.new_word() for _ in range(16)]
    state = list(s_init)
    if fixed_in is not None:
        for i in range(16):
            fix_word(cnf, s_init[i], fixed_in[i])
    elif not folded_out:
        cnf.add(*(s_init[0] + s_init[4] + s_init[8] + s_init[12]))
    weights, proj = [], []

    def branch(g_in, g1, g2):
        for i in range(32):
            cnf.xor2(g1[i], g2[i], g_in[i])

    for hr in range(num_hr):
        step = DIAGS if (hr & 1) == 1 else COLS
        for a, b, c, d in step:
            for r_d, r_b in ((16, 12), (8, 7)):
                ba, bp = cnf.new_word(), cnf.new_word(); branch(state[b], ba, bp)
                a1 = cnf.add2_lin_exact(state[a], ba, weights)
                ax, ap = state[d], cnf.new_word(); branch(a1, ax, ap); state[a] = ap
                d1 = cnf.ror(state[d], r_d)
                da, dp = cnf.new_word(), cnf.new_word(); branch(d1, da, dp); state[d] = dp
                c1 = cnf.add2_lin_exact(state[c], da, weights)
                cx, cp = bp, cnf.new_word(); branch(c1, cx, cp); state[c] = cp
                state[b] = cnf.ror(bp, r_b)
                proj.extend(ba + a1 + da + c1)
    if fixed_out is not None:
        for i in range(16):
            fix_word(cnf, state[i], fixed_out[i])
    elif folded_out:
        for i in range(8):
            for bit in range(32):
                cnf.eq(state[i][bit], state[i + 8][bit])
        cnf.add(*(state[0] + state[4]))
    if bound is not None:
        cnf.add_at_most(weights, bound)
    return cnf, s_init, state, proj, weights


def run_allsat_shells(cnf: b3.CNF, proj, weights, w_min: int, w_max: int,
                      max_per_shell=20000, timeout_sec=90.0, dump_max=300):
    shells = add_seq_counter_shells(cnf, weights, w_max)
    with tempfile.TemporaryDirectory(prefix="bt1_hull_") as td:
        cp = os.path.join(td, "hull.cnf")
        mp = os.path.join(td, "hull.meta")
        dp = os.path.join(td, "trails.dump")
        cnf.write_dimacs(cp)
        with open(mp, "w") as f:
            f.write("P " + " ".join(str(v) for v in proj) + "\n")
            f.write("W " + " ".join(str(v) for v in weights) + "\n")
            for w in range(w_min, w_max + 1):
                f.write(f"S {w} {shells[w]}\n")
        cmd = [ALLSAT, cp, mp, dp, str(max_per_shell), str(timeout_sec), str(dump_max)]
        out = subprocess.check_output(cmd, text=True)
        shell_res = []
        for line in out.splitlines():
            if line.startswith("SHELL "):
                parts = dict(tok.split("=", 1) for tok in line.split()[1:] if "=" in tok)
                shell_res.append({
                    "w": int(parts["w"]),
                    "status": parts["status"],
                    "count": int(parts["count"]),
                    "t": float(parts["t"]),
                })
        trails = []
        if os.path.exists(dp):
            with open(dp) as f:
                for line in f:
                    w_s, bits = line.strip().split()
                    trails.append((int(w_s), bits))
        return shell_res, trails


def z3_audit_diff_trails(mode: str, num_hr: int, din, dout, dmsg, trails, max_check=80):
    if not trails:
        return {"checked": 0, "sat": 0, "ghost": 0, "unknown": 0}
    sat_cnt = ghost_cnt = unk_cnt = 0
    to_check = trails[:max_check]
    for w_tr, bits in to_check:
        s = z3.Solver()
        s.set("timeout", 4000)
        pos = 0

        def next_w():
            nonlocal pos
            val = 0
            for b in range(32):
                if bits[pos + b] == "1":
                    val |= (1 << b)
            pos += 32
            return val

        if mode == "single_g":
            v0 = [z3.BitVec(f"v{i}", 32) for i in range(4)]
            v1 = [v0[i] ^ z3.BitVecVal(din[i], 32) for i in range(4)]
            a, b, c, d = v0
            A, B, C, D = v1
            for r_d, r_b in ((16, 12), (8, 7)):
                da = next_w(); a = a + b; A = A + B; s.add((a ^ A) == da)
                d = z3.RotateRight(d ^ a, r_d); D = z3.RotateRight(D ^ A, r_d)
                dc = next_w(); c = c + d; C = C + D; s.add((c ^ C) == dc)
                b = z3.RotateRight(b ^ c, r_b); B = z3.RotateRight(B ^ C, r_b)
            for i, (x, X) in enumerate([(a, A), (b, B), (c, C), (d, D)]):
                s.add((x ^ X) == dout[i])
        else:
            v0 = [z3.BitVec(f"v{i}", 32) for i in range(16)]
            if mode == "m0_0x4":
                for i in range(4):
                    s.add(v0[8 + i] == IV32[i])
                s.add(v0[14] == 0)
                s.add(v0[15] == 0x1B)
            v1 = [v0[i] ^ z3.BitVecVal(din[i], 32) for i in range(16)]
            if mode == "quad_coll":
                m0 = [z3.BitVec(f"m{i}", 32) for i in range(16)]
                m1 = [m0[i] ^ z3.BitVecVal(dmsg[i], 32) for i in range(16)]
            st0, st1 = list(v0), list(v1)
            for hr in range(num_hr):
                r, is_diag = hr // 2, (hr & 1) == 1
                step = DIAGS if is_diag else COLS
                sched = MSG_SCHED[r]
                base_m = 8 if is_diag else 0
                for g_idx, (a, b, c, d) in enumerate(step):
                    mx_idx, my_idx = sched[base_m + 2 * g_idx], sched[base_m + 2 * g_idx + 1]
                    da1 = next_w()
                    if mode == "quad_coll":
                        st0[a] = st0[a] + st0[b] + m0[mx_idx]
                        st1[a] = st1[a] + st1[b] + m1[mx_idx]
                    else:
                        st0[a] = st0[a] + st0[b]
                        st1[a] = st1[a] + st1[b]
                    s.add((st0[a] ^ st1[a]) == da1)
                    st0[d] = z3.RotateRight(st0[d] ^ st0[a], 16); st1[d] = z3.RotateRight(st1[d] ^ st1[a], 16)
                    dc1 = next_w()
                    st0[c] = st0[c] + st0[d]; st1[c] = st1[c] + st1[d]
                    s.add((st0[c] ^ st1[c]) == dc1)
                    st0[b] = z3.RotateRight(st0[b] ^ st0[c], 12); st1[b] = z3.RotateRight(st1[b] ^ st1[c], 12)
                    da2 = next_w()
                    if mode == "quad_coll":
                        st0[a] = st0[a] + st0[b] + m0[my_idx]
                        st1[a] = st1[a] + st1[b] + m1[my_idx]
                    else:
                        st0[a] = st0[a] + st0[b]
                        st1[a] = st1[a] + st1[b]
                    s.add((st0[a] ^ st1[a]) == da2)
                    st0[d] = z3.RotateRight(st0[d] ^ st0[a], 8); st1[d] = z3.RotateRight(st1[d] ^ st1[a], 8)
                    dc2 = next_w()
                    st0[c] = st0[c] + st0[d]; st1[c] = st1[c] + st1[d]
                    s.add((st0[c] ^ st1[c]) == dc2)
                    st0[b] = z3.RotateRight(st0[b] ^ st0[c], 7); st1[b] = z3.RotateRight(st1[b] ^ st1[c], 7)
            for i in range(16):
                s.add((st0[i] ^ st1[i]) == dout[i])
        res = s.check()
        if res == z3.sat:
            sat_cnt += 1
        elif res == z3.unsat:
            ghost_cnt += 1
        else:
            unk_cnt += 1
    return {"checked": len(to_check), "sat": sat_cnt, "ghost": ghost_cnt, "unknown": unk_cnt}


def summarize_hull(kind: str, w_min: int, shells):
    if kind == "diff":
        p_sum = sum(sh["count"] * (2.0 ** (-sh["w"])) for sh in shells)
        p_single = 2.0 ** (-w_min)
        clust = math.log2(p_sum / p_single) if p_sum > 0 else 0.0
        eff_w = -math.log2(p_sum) if p_sum > 0 else float("inf")
        return {"w_min": w_min, "eff_hull_bits": round(eff_w, 4),
                "clustering_bits": round(clust, 4),
                "exact_up_to_w": max((sh["w"] for sh in shells if sh["status"] == "EXACT"), default=w_min - 1),
                "total_trails": sum(sh["count"] for sh in shells)}
    c2_parseval = sum(sh["count"] * (2.0 ** (-2 * sh["w"])) for sh in shells)
    c1_max = sum(sh["count"] * (2.0 ** (-sh["w"])) for sh in shells)
    c2_single = 2.0 ** (-2 * w_min)
    return {
        "w_min": w_min,
        "single_cor2_bits": 2 * w_min,
        "parseval_cor2_bits": round(-math.log2(c2_parseval), 4) if c2_parseval > 0 else float("inf"),
        "parseval_clust_bits": round(math.log2(c2_parseval / c2_single), 4) if c2_parseval > 0 else 0.0,
        "max_constructive_cor2_bits": round(-2 * math.log2(c1_max), 4) if c1_max > 0 else float("inf"),
        "exact_up_to_w": max((sh["w"] for sh in shells if sh["status"] == "EXACT"), default=w_min - 1),
        "total_trails": sum(sh["count"] for sh in shells),
    }


def analyze_case(cfg):
    name, kind, mode, num_hr = cfg["name"], cfg["kind"], cfg["mode"], cfg["num_hr"]
    t0 = time.monotonic()
    opt_w = opt_vals = opt_objs = None
    for b in range(cfg["w_search"][0], cfg["w_search"][1] + 1):
        if mode == "single_g" and kind == "diff":
            cnf, s0, sout, proj, weights = build_single_g_diff(bound=b, force_lsb=name.endswith("_lsb")); msg = None
        elif mode == "single_g" and kind == "lin":
            cnf, s0, sout, proj, weights = build_single_g_lin(bound=b, force_lsb=name.endswith("_lsb")); msg = None
        elif kind == "diff":
            cnf, s0, sout, msg, proj, weights = build_hr_diff(mode, num_hr, bound=b)
        else:
            cnf, s0, sout, proj, weights = build_hr_lin(num_hr, bound=b, folded_out=cfg.get("folded_out", True))
            msg = None
        vals = solve_model(cnf, timeout=180)
        if vals is not None:
            opt_w = sum(1 for v in weights if vals.get(v, False))
            opt_vals, opt_objs = vals, (s0, sout, msg)
            break
    if opt_vals is None:
        return {"name": name, "error": f"No SAT trail in {cfg['w_search']}"}

    s0, sout, msg = opt_objs
    din = [word_val(opt_vals, w) for w in s0]
    dout = [word_val(opt_vals, w) for w in sout]
    dmsg = [word_val(opt_vals, w) for w in msg] if msg is not None else None

    w_max = opt_w + cfg["delta_w"]
    if mode == "single_g" and kind == "diff":
        cnf2, _, _, proj2, weights2 = build_single_g_diff(fixed_in=din, fixed_out=dout)
    elif mode == "single_g" and kind == "lin":
        cnf2, _, _, proj2, weights2 = build_single_g_lin(fixed_in=din, fixed_out=dout)
    elif kind == "diff":
        cnf2, _, _, _, proj2, weights2 = build_hr_diff(mode, num_hr, fixed_in=din, fixed_out=dout, fixed_msg=dmsg)
    else:
        cnf2, _, _, proj2, weights2 = build_hr_lin(num_hr, fixed_in=din, fixed_out=dout, folded_out=False)

    shells, trails = run_allsat_shells(cnf2, proj2, weights2, opt_w, w_max,
                                       max_per_shell=cfg.get("max_per_shell", 25000),
                                       timeout_sec=cfg.get("timeout_sec", 120.0))
    summ = summarize_hull(kind, opt_w, shells)
    z3_audit = z3_audit_diff_trails(mode, num_hr, din, dout, dmsg, trails, max_check=80) if kind == "diff" else None

    res = {
        "name": name, "kind": kind, "mode": mode, "num_hr": num_hr,
        "din": [f"0x{x:08x}" for x in din],
        "dout": [f"0x{x:08x}" for x in dout],
        "dmsg": [f"0x{x:08x}" for x in dmsg] if dmsg is not None else None,
        "summary": summ, "shells": shells, "z3_carry_audit": z3_audit,
        "elapsed_s": round(time.monotonic() - t0, 2),
    }
    print(f"[{name:14s}] opt_w={opt_w:2d} | {summ} | z3={z3_audit} | {res['elapsed_s']}s", flush=True)
    return res


def main():
    cases = [
        # Non-trivial LSB-active single-G (avoids trivial MSB 0x80000000 weight-0 case!)
        {"name": "G_diff_lsb",    "kind": "diff", "mode": "single_g",  "num_hr": 0, "w_search": (4, 15),  "delta_w": 12, "max_per_shell": 50000, "timeout_sec": 90},
        {"name": "G_lin_lsb",     "kind": "lin",  "mode": "single_g",  "num_hr": 0, "w_search": (4, 15),  "delta_w": 12, "max_per_shell": 50000, "timeout_sec": 90},
        {"name": "Diff_free_HR2", "kind": "diff", "mode": "m0_free",   "num_hr": 2, "w_search": (2, 12),  "delta_w": 12, "max_per_shell": 40000, "timeout_sec": 120},
        {"name": "Diff_free_HR3", "kind": "diff", "mode": "m0_free",   "num_hr": 3, "w_search": (12, 24), "delta_w": 10, "max_per_shell": 30000, "timeout_sec": 180},
        {"name": "Diff_free_HR4", "kind": "diff", "mode": "m0_free",   "num_hr": 4, "w_search": (27, 45), "delta_w": 8,  "max_per_shell": 20000, "timeout_sec": 240},
        {"name": "Diff_0x4_HR2",  "kind": "diff", "mode": "m0_0x4",    "num_hr": 2, "w_search": (37, 45), "delta_w": 8,  "max_per_shell": 20000, "timeout_sec": 180},
        {"name": "Diff_0x4_HR3",  "kind": "diff", "mode": "m0_0x4",    "num_hr": 3, "w_search": (45, 75), "delta_w": 6,  "max_per_shell": 15000, "timeout_sec": 240},
        {"name": "QuadColl_HR2",  "kind": "diff", "mode": "quad_coll", "num_hr": 2, "w_search": (1, 15),  "delta_w": 10, "max_per_shell": 30000, "timeout_sec": 120},
        {"name": "QuadColl_HR3",  "kind": "diff", "mode": "quad_coll", "num_hr": 3, "w_search": (19, 35), "delta_w": 8,  "max_per_shell": 20000, "timeout_sec": 180},
        {"name": "QuadColl_HR4",  "kind": "diff", "mode": "quad_coll", "num_hr": 4, "w_search": (21, 50), "delta_w": 6,  "max_per_shell": 15000, "timeout_sec": 240},
        {"name": "Lin_free_HR2",  "kind": "lin",  "mode": "m0_lin",    "num_hr": 2, "w_search": (1, 10),  "delta_w": 10, "folded_out": False, "max_per_shell": 40000, "timeout_sec": 120},
        {"name": "Lin_fold_HR2",  "kind": "lin",  "mode": "m0_lin",    "num_hr": 2, "w_search": (12, 22), "delta_w": 8,  "folded_out": True,  "max_per_shell": 25000, "timeout_sec": 180},
        {"name": "Lin_free_HR3",  "kind": "lin",  "mode": "m0_lin",    "num_hr": 3, "w_search": (6, 18),  "delta_w": 8,  "folded_out": False, "max_per_shell": 25000, "timeout_sec": 180},
        {"name": "Lin_free_HR4",  "kind": "lin",  "mode": "m0_lin",    "num_hr": 4, "w_search": (18, 42), "delta_w": 6,  "folded_out": False, "max_per_shell": 15000, "timeout_sec": 240},
    ]
    out_dir = os.path.expanduser("~/breakthroughs/bt1_arx_hulls")
    os.makedirs(out_dir, exist_ok=True)
    results = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=14) as ex:
        futs = [ex.submit(analyze_case, c) for c in cases]
        for fut in concurrent.futures.as_completed(futs):
            results.append(fut.result())
    results.sort(key=lambda r: r["name"])
    out_path = os.path.join(out_dir, "bt1_hull_results.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"=== SAVED {len(results)} HULL RESULTS TO {out_path} ===", flush=True)


if __name__ == "__main__":
    main()
