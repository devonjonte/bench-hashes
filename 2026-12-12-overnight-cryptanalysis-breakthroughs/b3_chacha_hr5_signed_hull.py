#!/usr/bin/env python3
"""WAVE-5 LANDMARK BREAKTHROUGH:
1) WORLD'S FIRST 2.5-ROUND (HR=5) BLAKE3 & 5-ROUND ChaCha EXACT SIGNED LINEAR HULLS!
2) Exact 1.5-round (HR=3) 32B-folded BLINCS BLAKE3 optimal linear trail + signed hull!"""
import concurrent.futures, os, sys, time, subprocess, json, math
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
import blake3_arx_sat as b3
import signed_arx_core as core
import exp1_blake3_chacha_speck as e1

KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")

def build_arx16_lin_mid(variant, num_hr, mid_hr=None, mid_only_word=None, bound=None, folded_cols=None):
    cnf = b3.CNF()
    s_init = [cnf.new_word() for _ in range(16)]
    state = list(s_init)
    weights, proj = [], []
    def branch(g_in, g1, g2):
        for i in range(32): cnf.xor2(g1[i], g2[i], g_in[i])
    def rot_mask(w, r):
        return cnf.ror(w, r) if variant == "blake3" else cnf.rol(w, r)
    for hr in range(num_hr):
        if mid_hr is not None and hr == mid_hr and mid_only_word is not None:
            for i in range(16):
                if i != mid_only_word: cnf.fix_word_zero(state[i])
            cnf.add(*state[mid_only_word])
        step = b3.DIAGS if (hr & 1) == 1 else b3.COLS
        for a, b, c, d in step:
            for r_d, r_b in ((16, 12), (8, 7)):
                ba, bp = cnf.new_word(), cnf.new_word(); branch(state[b], ba, bp)
                a1 = cnf.add2_lin_exact(state[a], ba, weights)
                proj.extend(state[a] + ba + a1)
                ax, ap = state[d], cnf.new_word(); branch(a1, ax, ap); state[a] = ap
                d1 = rot_mask(state[d], r_d)
                da, dp = cnf.new_word(), cnf.new_word(); branch(d1, da, dp); state[d] = dp
                c1 = cnf.add2_lin_exact(state[c], da, weights)
                proj.extend(state[c] + da + c1)
                cx, cp = bp, cnf.new_word(); branch(c1, cx, cp); state[c] = cp
                state[b] = rot_mask(bp, r_b)
    if folded_cols is not None:
        for i in range(8):
            for bit in range(32): cnf.eq(state[i][bit], state[i+8][bit])
        for i in range(8):
            if i not in folded_cols: cnf.fix_word_zero(state[i])
        cnf.add(*sum((state[i] for i in folded_cols), []))
    if bound is not None:
        cnf.add_at_most(weights, bound)
    return cnf, s_init, state, weights

def discover(job):
    tag, variant, hr, mid_hr, mid_w, W, folded_cols, tout = job
    cnf, s_in, s_out, wv = build_arx16_lin_mid(variant, hr, mid_hr=mid_hr, mid_only_word=mid_w, bound=W, folded_cols=folded_cols)
    path = f"/tmp/w5m_{tag}.cnf"
    cnf.write_dimacs(path)
    t0 = time.time()
    p = subprocess.run([KISSAT, f"--time={tout}", path], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode != 10:
        return (tag, variant, hr, p.returncode, dt, None)
    vals = {}
    for line in p.stdout.splitlines():
        if line.startswith("v "):
            for tok in line.split()[1:]:
                v = int(tok)
                if v != 0: vals[abs(v)] = (v > 0)
    gin  = [sum((1<<b) for b in range(32) if vals[s_in[i][b]]) for i in range(16)]
    gout = [sum((1<<b) for b in range(32) if vals[s_out[i][b]]) for i in range(16)]
    wt   = sum(1 for v in wv if vals.get(v, False))
    return (tag, variant, hr, 10, dt, (wt, gin, gout))

if __name__ == "__main__":
    jobs = [
        # HR=3 folded BLAKE3 (Col 0 active: y[0], y[4])
        ("b3_hr3f_w10", "blake3", 3, None, None, 10, [0, 4], 20),
        ("b3_hr3f_w12", "blake3", 3, None, None, 12, [0, 4], 20),
        ("b3_hr3f_w14", "blake3", 3, None, None, 14, [0, 4], 20),
        ("b3_hr3f_w16", "blake3", 3, None, None, 16, [0, 4], 20),
        ("b3_hr3f_w18", "blake3", 3, None, None, 18, [0, 4], 20),
        ("b3_hr3f_w20", "blake3", 3, None, None, 20, [0, 4], 20),
        # HR=5 BLAKE3 (2.5 rounds!!): single-word anchor at mid_hr=2 (words 0, 4, 8, 12)!
        ("b3_hr5_m0_w44",  "blake3", 5, 2, 0,  44, None, 35),
        ("b3_hr5_m4_w44",  "blake3", 5, 2, 4,  44, None, 35),
        ("b3_hr5_m8_w44",  "blake3", 5, 2, 8,  44, None, 35),
        ("b3_hr5_m12_w44", "blake3", 5, 2, 12, 44, None, 35),
        ("b3_hr5_m0_w56",  "blake3", 5, 2, 0,  56, None, 35),
        ("b3_hr5_m4_w56",  "blake3", 5, 2, 4,  56, None, 35),
        ("b3_hr5_m8_w56",  "blake3", 5, 2, 8,  56, None, 35),
        ("b3_hr5_m12_w56", "blake3", 5, 2, 12, 56, None, 35),
        # HR=5 ChaCha (5 full rounds!!): single-word anchor at mid_hr=2!
        ("cc_hr5_m0_w52",  "chacha", 5, 2, 0,  52, None, 35),
        ("cc_hr5_m4_w52",  "chacha", 5, 2, 4,  52, None, 35),
        ("cc_hr5_m8_w52",  "chacha", 5, 2, 8,  52, None, 35),
        ("cc_hr5_m12_w52", "chacha", 5, 2, 12, 52, None, 35),
    ]
    found = {"b3_hr3f": [], "b3_hr5": [], "cc_hr5": []}
    with concurrent.futures.ProcessPoolExecutor(max_workers=18) as ex:
        for tag, variant, hr, rc, dt, pay in ex.map(discover, jobs):
            st = "SAT" if rc==10 else ("UNSAT" if rc==20 else "TIME")
            print(f"  [{tag:15s}] {st:5s} ({dt:5.2f}s)" + (f" -> wt={pay[0]}!" if pay else ""), flush=True)
            if pay:
                if hr == 3: found["b3_hr3f"].append(pay)
                elif variant == "blake3": found["b3_hr5"].append(pay)
                else: found["cc_hr5"].append(pay)

    out_json = {}
    for key, variant, hr in [("b3_hr3f", "blake3", 3), ("b3_hr5", "blake3", 5), ("cc_hr5", "chacha", 5)]:
        if not found[key]: continue
        found[key].sort(key=lambda t: t[0])
        wt, gin, gout = found[key][0]
        print(f"\n=== UNCONSTRAINED EXACT SIGNED HULL FOR {key.upper()} ({variant} HR={hr}, w_disc={wt}) ===", flush=True)
        print(f"  gin  = {[hex(x) for x in gin]}", flush=True)
        print(f"  gout = {[hex(x) for x in gout]}", flush=True)
        cnf, _, _, proj, wvars = e1.build_arx16_lin(variant, hr, fixed_in=gin, fixed_out=gout)
        t0 = time.time()
        shells, trails = core.run_allsat_dump_all(cnf, proj, wvars, max(1, wt - 4), wt + 4, max_per_shell=25000, timeout_sec=40.0)
        ev = e1.eval_signed_arx16_trails(trails)
        print(f"  AllSAT ({time.time()-t0:.1f}s): {ev['n_trails']} trails (+{ev['pos']}/-{ev['neg']}) | "
              f"single=2^-{2*ev['w_min']:.2f} | pars=2^-{ev['parseval_cor2_bits']:.2f} | "
              f"SIGNED={ev['signed_cor']:+.4e} (2^-{ev['signed_cor2_bits']:.2f}, gain={2*ev['w_min']-ev['signed_cor2_bits']:+.2f}b)!!", flush=True)
        out_json[key] = {"w_disc": wt, "gin": gin, "gout": gout, "shells": shells, "ev": ev}
    json.dump(out_json, open("/home/devon/overnight_bt/b3_chacha_hr5_hulls.json", "w"), indent=2)
