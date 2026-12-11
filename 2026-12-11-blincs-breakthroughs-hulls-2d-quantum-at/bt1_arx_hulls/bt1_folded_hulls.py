#!/usr/bin/env python3
"""
Breakthrough 1.1B: Exact Multi-Trail Hull Clustering — Full-State vs. Folded-Output Hulls
on BLAKE3f (0x4/0x8 m=0, Free m=0, 0xA QuadFold b=64 128-bit Collision, & Folded Linear)!

Key scientific contrast:
  - Full-state hull: fixes all 512 bits of (Delta_in, Delta_out) -> almost zero clustering.
  - Folded-output hull (the TRUE attacker surface in BLINCS!): fixes only Delta_in and
    the observable folded output Delta_y = (s_L ^ s_R)[0:m) (leaving the 256b/384b fold
    fiber FREE!) -> measures the TRUE multi-trail hull clustering factor C!
  - Plus Z3 exact bit-vector coupled-carry audit of top enumerated trails (ghost-trail rate!).
"""
import concurrent.futures, json, math, os, subprocess, sys, tempfile, time
import z3

sys.path.insert(0, os.path.expanduser("~/breakthroughs/bt1_arx_hulls"))
import bt1_hull_enum as base
import blake3_arx_sat as b3

KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")
ALLSAT = os.path.expanduser("~/arx-sat-bin/allsat_hull")
COLS, DIAGS, MSG_SCHED, IV32 = base.COLS, base.DIAGS, base.MSG_SCHED, base.IV32


def solve_topdown(build_fn, b_hi: int, b_lo: int, per_step_to=35):
    """Start at guaranteed-SAT upper bound b_hi and walk down to minimum SAT weight cleanly!"""
    best_w, best_vals, best_objs = None, None, None
    b = b_hi
    while b >= b_lo:
        objs = build_fn(b)
        cnf, weights = objs[0], objs[-1]
        try:
            vals = base.solve_model(cnf, timeout=per_step_to)
        except subprocess.TimeoutExpired:
            break
        if vals is None:
            break  # Proven UNSAT at b -> best_w is exact global minimum!
        w_act = sum(1 for v in weights if vals.get(v, False))
        best_w, best_vals, best_objs = w_act, vals, objs
        b = w_act - 1
    return best_w, best_vals, best_objs


def build_folded_diff(mode: str, num_hr: int, fold_words: int, bound=None,
                      fixed_in=None, fixed_dy=None, fixed_msg=None, fixed_out=None):
    """Build exact differential CNF with either folded-output Delta_y[0..fold_words-1] fixed
    OR full 512-bit state fixed_out fixed. Projection includes final state if folded!"""
    cnf = b3.CNF()
    s_init = [cnf.new_word() for _ in range(16)]
    state = list(s_init)
    msg = [cnf.new_word() for _ in range(16)]
    if mode in ("m0_free", "m0_0x4"):
        for j in range(16):
            cnf.fix_word_zero(msg[j])
    if fixed_in is not None:
        for i in range(16):
            base.fix_word(cnf, s_init[i], fixed_in[i])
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
            base.fix_word(cnf, msg[j], fixed_msg[j])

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

    # Folded output words y[i] = state[i] ^ state[i+8] for i in 0..fold_words-1
    dy_words = [cnf.xor2_word(state[i], state[i + 8]) for i in range(fold_words)]
    if fixed_out is not None:
        for i in range(16):
            base.fix_word(cnf, state[i], fixed_out[i])
    elif fixed_dy is not None:
        for i in range(fold_words):
            base.fix_word(cnf, dy_words[i], fixed_dy[i])
    elif mode == "quad_coll":
        for i in range(fold_words):
            cnf.fix_word_zero(dy_words[i])
    if bound is not None:
        cnf.add_at_most(weights, bound)
    return cnf, s_init, state, dy_words, msg, proj, weights


def z3_audit_folded(mode: str, num_hr: int, fold_words: int, din, dy_target, dmsg, trails, max_check=80):
    if not trails:
        return {"checked": 0, "sat": 0, "ghost": 0, "unknown": 0}
    sat_cnt = ghost_cnt = unk_cnt = 0
    for w_tr, bits in trails[:max_check]:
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
                    st0[a] = st0[a] + st0[b] + m0[mx_idx]; st1[a] = st1[a] + st1[b] + m1[mx_idx]
                else:
                    st0[a] = st0[a] + st0[b]; st1[a] = st1[a] + st1[b]
                s.add((st0[a] ^ st1[a]) == da1)
                st0[d] = z3.RotateRight(st0[d] ^ st0[a], 16); st1[d] = z3.RotateRight(st1[d] ^ st1[a], 16)
                dc1 = next_w()
                st0[c] = st0[c] + st0[d]; st1[c] = st1[c] + st1[d]; s.add((st0[c] ^ st1[c]) == dc1)
                st0[b] = z3.RotateRight(st0[b] ^ st0[c], 12); st1[b] = z3.RotateRight(st1[b] ^ st1[c], 12)
                da2 = next_w()
                if mode == "quad_coll":
                    st0[a] = st0[a] + st0[b] + m0[my_idx]; st1[a] = st1[a] + st1[b] + m1[my_idx]
                else:
                    st0[a] = st0[a] + st0[b]; st1[a] = st1[a] + st1[b]
                s.add((st0[a] ^ st1[a]) == da2)
                st0[d] = z3.RotateRight(st0[d] ^ st0[a], 8); st1[d] = z3.RotateRight(st1[d] ^ st1[a], 8)
                dc2 = next_w()
                st0[c] = st0[c] + st0[d]; st1[c] = st1[c] + st1[d]; s.add((st0[c] ^ st1[c]) == dc2)
                st0[b] = z3.RotateRight(st0[b] ^ st0[c], 7); st1[b] = z3.RotateRight(st1[b] ^ st1[c], 7)
        for i in range(fold_words):
            s.add(((st0[i] ^ st0[i + 8]) ^ (st1[i] ^ st1[i + 8])) == dy_target[i])
        res = s.check()
        if res == z3.sat:
            sat_cnt += 1
        elif res == z3.unsat:
            ghost_cnt += 1
        else:
            unk_cnt += 1
    return {"checked": len(to_check) if (to_check := trails[:max_check]) else 0,
            "sat": sat_cnt, "ghost": ghost_cnt, "unknown": unk_cnt}


def run_case(cfg):
    name, kind, mode, num_hr = cfg["name"], cfg["kind"], cfg["mode"], cfg["num_hr"]
    fold_words = cfg.get("fold_words", 8)
    hull_type = cfg.get("hull_type", "folded")  # 'folded' or 'full512'
    t0 = time.monotonic()

    if kind == "diff":
        b_hi, b_lo = cfg["b_hi"], cfg["b_lo"]
        opt_w, opt_vals, opt_objs = solve_topdown(
            lambda b: build_folded_diff(mode, num_hr, fold_words, bound=b), b_hi, b_lo, per_step_to=40)
        if opt_vals is None:
            return {"name": name, "error": f"No SAT <= {b_hi}"}
        _, s0, sout, dy_w, msg, _, _ = opt_objs
        din = [base.word_val(opt_vals, w) for w in s0]
        dout = [base.word_val(opt_vals, w) for w in sout]
        dy = [base.word_val(opt_vals, w) for w in dy_w]
        dmsg = [base.word_val(opt_vals, w) for w in msg]

        w_max = opt_w + cfg["delta_w"]
        if hull_type == "full512":
            cnf2, _, _, _, _, proj2, w2 = build_folded_diff(
                mode, num_hr, fold_words, fixed_in=din, fixed_out=dout, fixed_msg=dmsg)
        else:
            cnf2, _, _, _, _, proj2, w2 = build_folded_diff(
                mode, num_hr, fold_words, fixed_in=din, fixed_dy=dy, fixed_msg=dmsg)
        shells, trails = base.run_allsat_shells(
            cnf2, proj2, w2, opt_w, w_max,
            max_per_shell=cfg.get("max_per_shell", 25000),
            timeout_sec=cfg.get("timeout_sec", 120.0), dump_max=200)
        summ = base.summarize_hull("diff", opt_w, shells)
        z3_aud = z3_audit_folded(mode, num_hr, fold_words, din, dy, dmsg, trails, max_check=80)
        res = {
            "name": name, "kind": kind, "mode": mode, "hull_type": hull_type,
            "num_hr": num_hr, "fold_words": fold_words,
            "din": [f"0x{x:08x}" for x in din], "dy": [f"0x{x:08x}" for x in dy],
            "dout": [f"0x{x:08x}" for x in dout], "dmsg": [f"0x{x:08x}" for x in dmsg],
            "summary": summ, "shells": shells, "z3_carry_audit": z3_aud,
            "elapsed_s": round(time.monotonic() - t0, 2),
        }
    else:
        b_hi, b_lo = cfg["b_hi"], cfg["b_lo"]
        opt_w, opt_vals, opt_objs = solve_topdown(
            lambda b: base.build_hr_lin(num_hr, bound=b, folded_out=cfg.get("folded_out", True)),
            b_hi, b_lo, per_step_to=40)
        if opt_vals is None:
            return {"name": name, "error": f"No SAT <= {b_hi}"}
        _, s0, sout, _, _ = opt_objs
        din = [base.word_val(opt_vals, w) for w in s0]
        dout = [base.word_val(opt_vals, w) for w in sout]
        w_max = opt_w + cfg["delta_w"]
        cnf2, _, _, proj2, w2 = base.build_hr_lin(num_hr, fixed_in=din, fixed_out=dout, folded_out=False)
        shells, trails = base.run_allsat_shells(
            cnf2, proj2, w2, opt_w, w_max,
            max_per_shell=cfg.get("max_per_shell", 25000),
            timeout_sec=cfg.get("timeout_sec", 120.0), dump_max=200)
        summ = base.summarize_hull("lin", opt_w, shells)
        res = {
            "name": name, "kind": kind, "mode": mode, "hull_type": "folded_lin",
            "num_hr": num_hr, "din": [f"0x{x:08x}" for x in din],
            "dout": [f"0x{x:08x}" for x in dout],
            "summary": summ, "shells": shells, "z3_carry_audit": None,
            "elapsed_s": round(time.monotonic() - t0, 2),
        }
    print(f"[{name:20s}] opt_w={opt_w:2d} | {res['summary']} | z3={res['z3_carry_audit']} | {res['elapsed_s']}s", flush=True)
    return res


def main():
    cases = [
        # --- FULL-STATE vs. FOLDED-OUTPUT DIFFERENTIAL HULLS ---
        {"name": "Full512_free_HR2",   "kind": "diff", "mode": "m0_free",   "hull_type": "full512", "num_hr": 2, "fold_words": 8, "b_hi": 10, "b_lo": 2,  "delta_w": 12, "timeout_sec": 90},
        {"name": "Fold256_free_HR2",   "kind": "diff", "mode": "m0_free",   "hull_type": "folded",  "num_hr": 2, "fold_words": 8, "b_hi": 10, "b_lo": 2,  "delta_w": 12, "timeout_sec": 120},
        {"name": "Fold256_free_HR3",   "kind": "diff", "mode": "m0_free",   "hull_type": "folded",  "num_hr": 3, "fold_words": 8, "b_hi": 22, "b_lo": 12, "delta_w": 10, "timeout_sec": 180},
        {"name": "Full512_free_HR4",   "kind": "diff", "mode": "m0_free",   "hull_type": "full512", "num_hr": 4, "fold_words": 8, "b_hi": 48, "b_lo": 27, "delta_w": 8,  "timeout_sec": 180},
        {"name": "Fold256_free_HR4",   "kind": "diff", "mode": "m0_free",   "hull_type": "folded",  "num_hr": 4, "fold_words": 8, "b_hi": 48, "b_lo": 27, "delta_w": 8,  "timeout_sec": 180},
        {"name": "Fold256_0x4_HR2",    "kind": "diff", "mode": "m0_0x4",    "hull_type": "folded",  "num_hr": 2, "fold_words": 8, "b_hi": 42, "b_lo": 37, "delta_w": 8,  "timeout_sec": 180},
        {"name": "Fold256_0x4_HR3",    "kind": "diff", "mode": "m0_0x4",    "hull_type": "folded",  "num_hr": 3, "fold_words": 8, "b_hi": 75, "b_lo": 45, "delta_w": 6,  "timeout_sec": 180},
        {"name": "Fold128_Quad_HR2",   "kind": "diff", "mode": "quad_coll", "hull_type": "folded",  "num_hr": 2, "fold_words": 4, "b_hi": 14, "b_lo": 1,  "delta_w": 10, "timeout_sec": 120},
        {"name": "Fold128_Quad_HR3",   "kind": "diff", "mode": "quad_coll", "hull_type": "folded",  "num_hr": 3, "fold_words": 4, "b_hi": 35, "b_lo": 19, "delta_w": 8,  "timeout_sec": 180},
        {"name": "Fold128_Quad_HR4",   "kind": "diff", "mode": "quad_coll", "hull_type": "folded",  "num_hr": 4, "fold_words": 4, "b_hi": 55, "b_lo": 21, "delta_w": 6,  "timeout_sec": 180},
        # --- LINEAR HULLS (FULL & FOLDED 32B) ---
        {"name": "Lin_fold_HR2",       "kind": "lin",  "mode": "m0_lin",    "num_hr": 2, "b_hi": 20, "b_lo": 10, "delta_w": 8, "folded_out": True,  "timeout_sec": 150},
        {"name": "Lin_free_HR3",       "kind": "lin",  "mode": "m0_lin",    "num_hr": 3, "b_hi": 16, "b_lo": 6,  "delta_w": 8, "folded_out": False, "timeout_sec": 150},
        {"name": "Lin_fold_HR3",       "kind": "lin",  "mode": "m0_lin",    "num_hr": 3, "b_hi": 30, "b_lo": 12, "delta_w": 6, "folded_out": True,  "timeout_sec": 180},
        {"name": "Lin_free_HR4",       "kind": "lin",  "mode": "m0_lin",    "num_hr": 4, "b_hi": 42, "b_lo": 18, "delta_w": 6, "folded_out": False, "timeout_sec": 180},
    ]
    out_dir = os.path.expanduser("~/breakthroughs/bt1_arx_hulls")
    results = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=14) as ex:
        futs = [ex.submit(run_case, c) for c in cases]
        for fut in concurrent.futures.as_completed(futs):
            results.append(fut.result())
    results.sort(key=lambda r: r["name"])
    out_path = os.path.join(out_dir, "bt1_folded_hulls.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"=== SAVED {len(results)} FOLDED/FULL HULL RESULTS TO {out_path} ===", flush=True)


if __name__ == "__main__":
    main()
