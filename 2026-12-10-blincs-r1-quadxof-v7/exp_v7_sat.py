#!/usr/bin/env python3
"""
Study V7-B: Exact SAT + drat-trim analysis of BLINCS-128 (rev 2026-12-10-r1, ffdc55c):
  1. CBDP max-degree + 32-bit cubes on 64B Quad XOF (Lower y, Upper z=s8^h, Cross w=s0^h, Full 512b)
     and exact 206-bit parsed H_MSG_FIN (0x2, b=32) vs 2-call H_MSG (b=64).
  2. Exact DRAT Wallen linear bounds (HR=2, 4) for m=0 counter-tweak t ->
     Folded Lower y vs UNFOLDED Upper z=s8^h vs UNFOLDED Cross w=s0^h vs Full 512b!
  3. Exact RX mismatch across all 12 domain tags 0x1..0xC in t[57:54], Slide counts,
     and exact WOTS_PRF (0x8) full-512b-quad & cross-lane exposure rates.
"""
import concurrent.futures, math, subprocess, sys
sys.path.insert(0, "/home/devon/exp_v5")
import exp2_cbdp_sat as e2
import exp3_drat_xu_clustering as e3
import blake3_arx_sat as b3

SOLVER = "/home/devon/arx-sat-bin/kissat"
DRAT   = "/home/devon/arx-sat-bin/drat-trim"
IV32   = e2.IV32
PERM   = e2.PERM
ALL32  = 0xFFFFFFFF

def build_cbdp_obs(active_msg, blen, num_hr, active_t=(), t_hi_mask=ALL32,
                   obs_mode="lower", out_bits=256, min_w=None, max_w=None, target_bit=None):
    """CBDP supporting obs_mode in {'lower' (s0..7^s8..15), 'upper' (s8..15^h), 'cross' (s0..7^h), 'full512'}."""
    cb = e2.CBDPBuilder(word_bits=32)
    msg_uses = {w: [] for w in active_msg}
    def get_m(w):
        if w in msg_uses:
            v = cb.new_word(); msg_uses[w].append(v); return ("var", v)
        return ("const", 0)
    in_vars = []
    s = [("const", ALL32) for _ in range(8)] + [("const", IV32[i]) for i in range(4)]
    for ti in (0, 1):
        if ti in active_t:
            tv = cb.new_word()
            if ti == 1:
                for b in range(22, 32): cb.fix(tv[b], 0)
                in_vars.extend(tv[:22])
            else:
                in_vars.extend(tv)
            s.append(("var", tv))
        else:
            s.append(("const", ALL32 if ti == 0 else t_hi_mask))
    s.append(("const", blen)); s.append(("const", 27))

    def op_add(u, v):
        ut, uv = u; vt, vv = v
        if ut == "const" and vt == "const": return ("const", cb.add_const_const(uv, vv))
        if ut == "var" and vt == "const":   return ("var", cb.add_var_const(uv, vv))
        if ut == "const" and vt == "var":   return ("var", cb.add_var_const(vv, uv))
        return ("var", cb.add_var_var(uv, vv))
    def op_xor(u, v):
        ut, uv = u; vt, vv = v
        if ut == "const" and vt == "const": return ("const", (uv | vv) if (uv == ALL32 or vv == ALL32) else (uv ^ vv))
        if ut == "var" and vt == "const": return ("var", uv)
        if ut == "const" and vt == "var": return ("var", vv)
        return ("var", cb.xor_words(uv, vv))
    def op_rotr(u, r):
        ut, uv = u
        return ("const", ((uv >> r) | ((uv << (32 - r)) & ALL32)) & ALL32) if ut == "const" else ("var", cb.rotr_word(uv, r))
    def op_split(u):
        ut, uv = u
        if ut == "const": return ("const", uv), ("const", uv)
        c0, c1 = cb.copy_word(uv, 2); return ("var", c0), ("var", c1)
    def do_G(a, b, c, d, mx, my):
        b1, b2 = op_split(s[b]); s[a] = op_add(op_add(s[a], b1), get_m(mx)); s[b] = b2
        a1, a2 = op_split(s[a]); s[d] = op_rotr(op_xor(s[d], a1), 16); s[a] = a2
        d1, d2 = op_split(s[d]); s[c] = op_add(s[c], d1); s[d] = d2
        c1, c2 = op_split(s[c]); s[b] = op_rotr(op_xor(s[b], c1), 12); s[c] = c2
        b1, b2 = op_split(s[b]); s[a] = op_add(op_add(s[a], b1), get_m(my)); s[b] = b2
        a1, a2 = op_split(s[a]); s[d] = op_rotr(op_xor(s[d], a1), 8); s[a] = a2
        d1, d2 = op_split(s[d]); s[c] = op_add(s[c], d1); s[d] = d2
        c1, c2 = op_split(s[c]); s[b] = op_rotr(op_xor(s[b], c1), 7); s[c] = c2

    mo = list(range(16))
    for hr in range(num_hr):
        if (hr & 1) == 0:
            do_G(0,4,8,12, mo[0],mo[1]); do_G(1,5,9,13, mo[2],mo[3])
            do_G(2,6,10,14, mo[4],mo[5]); do_G(3,7,11,15, mo[6],mo[7])
        else:
            do_G(0,5,10,15, mo[8],mo[9]); do_G(1,6,11,12, mo[10],mo[11])
            do_G(2,7,8,13, mo[12],mo[13]); do_G(3,4,9,14, mo[14],mo[15])
            if hr + 1 < num_hr: mo = [mo[PERM[i]] for i in range(16)]
    for w in sorted(active_msg):
        rw = cb.new_word(); in_vars.extend(rw)
        for bit in range(32): cb.copy(rw[bit], [u[bit] for u in msg_uses[w]])

    out_vars = []
    if obs_mode == "lower":
        nw = (out_bits + 31) // 32
        for i in range(nw):
            yi = op_xor(s[i], s[i+8])
            if yi[0] == "const": zw = cb.new_word(); cb.fix_word_zero(zw); out_vars.extend(zw)
            else: out_vars.extend(yi[1])
        for i in range(nw, 8):
            if s[i][0] == "var": cb.fix_word_zero(s[i][1])
            if s[i+8][0] == "var": cb.fix_word_zero(s[i+8][1])
    elif obs_mode == "upper":
        for i in range(8):
            if s[i][0] == "var": cb.fix_word_zero(s[i][1])
            if s[i+8][0] == "const": zw = cb.new_word(); cb.fix_word_zero(zw); out_vars.extend(zw)
            else: out_vars.extend(s[i+8][1])
    elif obs_mode == "cross":
        for i in range(8):
            if s[i+8][0] == "var": cb.fix_word_zero(s[i+8][1])
            if s[i][0] == "const": zw = cb.new_word(); cb.fix_word_zero(zw); out_vars.extend(zw)
            else: out_vars.extend(s[i][1])
    elif obs_mode == "full512":
        for i in range(16):
            if s[i][0] == "const": zw = cb.new_word(); cb.fix_word_zero(zw); out_vars.extend(zw)
            else: out_vars.extend(s[i][1])

    for j in range(out_bits, len(out_vars)): cb.fix(out_vars[j], 0)
    out_vars = out_vars[:out_bits]
    if target_bit is not None:
        for j, v in enumerate(out_vars): cb.fix(v, 1 if j == target_bit else 0)
    else:
        cb.seq_counter_at_most(out_vars, 1); cb.add(*out_vars)
    if min_w is not None: cb.seq_counter_at_least(in_vars, min_w)
    if max_w is not None: cb.seq_counter_at_most(in_vars, max_w)
    return cb, in_vars, out_vars

def find_max_deg(args):
    cfg, hr = args
    lbl, act_m, blen, act_t, obs, obits = cfg
    dof = 32 * len(act_m) + (54 if act_t == (0,1) else 0)
    lo, hi, best = 1, dof, 0
    while lo <= hi:
        mid = (lo + hi) // 2
        cb, _, _ = build_cbdp_obs(act_m, blen, hr, act_t, ALL32, obs, obits, min_w=mid, max_w=mid)
        st, _ = e2.solve_kissat(cb.to_dimacs(), SOLVER, timeout_s=45)
        if st == "SAT": best = mid; lo = mid + 1
        elif st == "UNSAT": hi = mid - 1
        else: return (lbl, hr, f"TO@{mid}")
    return (lbl, hr, f"SAT({dof})" if best == dof else str(best))

def count_cube(args):
    lbl, act_m, blen, act_t, obs, obits, active_pos, hr = args
    bal = unk = to = 0
    for ob in range(obits):
        cb, in_vars, _ = build_cbdp_obs(act_m, blen, hr, act_t, ALL32, obs, obits, target_bit=ob)
        for idx, v in enumerate(in_vars): cb.fix(v, 1 if idx in active_pos else 0)
        st, _ = e2.solve_kissat(cb.to_dimacs(), SOLVER, timeout_s=15)
        if st == "UNSAT": bal += 1
        elif st == "SAT": unk += 1
        else: to += 1
    return (lbl, hr, obits, bal, unk, to)

def build_wallen_t_linear(num_hr, obs_mode, bound):
    """Exact Wallen linear mask CNF for m=0 Quad XOF: input mask on v[12..13]=t (54-bit payload)
    to non-zero output mask on obs_mode in {'lower', 'upper', 'cross', 'full512'}."""
    cnf = b3.CNF()
    state = [cnf.new_word() for _ in range(16)]
    cnf.add(*(state[12] + state[13][:22]))
    weights = []
    def branch(g_in, g1, g2):
        for i in range(32): cnf.xor2(g1[i], g2[i], g_in[i])
    for hr in range(num_hr):
        step = e3.DIAGS if (hr & 1) else e3.COLS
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
    if obs_mode == "lower":
        for i in range(8):
            for bit in range(32): cnf.eq(state[i][bit], state[i+8][bit])
        cnf.add(*[b for i in range(8) for b in state[i]])
    elif obs_mode == "upper":
        for i in range(8): cnf.fix_word_zero(state[i])
        cnf.add(*[b for i in range(8, 16) for b in state[i]])
    elif obs_mode == "cross":
        for i in range(8, 16): cnf.fix_word_zero(state[i])
        cnf.add(*[b for i in range(8) for b in state[i]])
    elif obs_mode == "full512":
        cnf.add(*[b for i in range(16) for b in state[i]])
    cnf.add_at_most(weights, bound)
    return cnf

def run_lin(job):
    lbl, nhr, obs, b = job
    cnf = build_wallen_t_linear(nhr, obs, b)
    try:
        st, dt, _, csha, dsha = e3.solve_with_drat(cnf, SOLVER, DRAT, verify_drat=True, timeout_s=90)
    except subprocess.TimeoutExpired:
        return (lbl, nhr, b, "DRAT_TO", 90.0, "", None)
    return (lbl, nhr, b, st, dt, csha, dsha)

def main():
    print("=== PART 1: CBDP MAX DEGREE (64B Quad XOF y/z/w/512b + 206b H_MSG_FIN vs 2call) ===", flush=True)
    cfgs = [
        ("QuadXOF_Lower(y,256b)",   [],              0,  (0,1), "lower",   256),
        ("QuadXOF_Upper(z=s8^h)",   [],              0,  (0,1), "upper",   256),
        ("QuadXOF_Cross(w=s0^h)",   [],              0,  (0,1), "cross",   256),
        ("QuadXOF_Full512(y||z)",   [],              0,  (0,1), "full512", 512),
        ("0x2_H_MSG_FIN(32B,206b)", list(range(8)),  32, (),    "lower",   206),
        ("2call_H_MSG(64B,206b)",   list(range(16)), 64, (),    "lower",   206),
    ]
    with concurrent.futures.ProcessPoolExecutor(max_workers=24) as ex:
        res = list(ex.map(find_max_deg, [(c, hr) for c in cfgs for hr in (1,2,3,4)]))
    by = {}
    for l, h, v in res: by.setdefault(l, {})[h] = v
    for c in cfgs:
        l = c[0]
        print(f"  {l:26s} | HR1={by[l][1]:8s} HR2={by[l][2]:8s} HR3={by[l][3]:8s} HR4={by[l][4]:8s}", flush=True)

    print("\n=== PART 2: 32-BIT WORD CUBE BALANCED BITS ===", flush=True)
    cjobs = [
        ("QuadXOF_Lower(y) tlo32",  [],              0,  (0,1), "lower", 256, set(range(32))),
        ("QuadXOF_Upper(z) tlo32",  [],              0,  (0,1), "upper", 256, set(range(32))),
        ("QuadXOF_Cross(w) tlo32",  [],              0,  (0,1), "cross", 256, set(range(32))),
        ("0x2_H_MSG_FIN 206b m7",   list(range(8)),  32, (),    "lower", 206, set(range(7*32, 8*32))),
        ("2call_H_MSG 206b m15",    list(range(16)), 64, (),    "lower", 206, set(range(15*32, 16*32))),
    ]
    with concurrent.futures.ProcessPoolExecutor(max_workers=24) as ex:
        cres = sorted(ex.map(count_cube, [(*cj, hr) for cj in cjobs for hr in (1,2,3,4)]))
    for l, hr, ob, bal, unk, to in cres:
        print(f"  {l:25s} | HR={hr} | balanced={bal:3d}/{ob} | unk={unk:3d} | to={to}", flush=True)

    print("\n=== PART 3: EXACT DRAT WALLEN LINEAR BOUNDS ON 64B QUAD XOF (m=0, t -> y vs z vs w vs 512b) ===", flush=True)
    ljobs = []
    for obs in ("lower", "upper", "cross", "full512"):
        for b in (0, 1, 2, 3, 4, 6, 8, 10, 12, 14, 16):
            ljobs.append((f"LIN_HR2_{obs}", 2, obs, b))
        for b in (8, 12, 16, 20, 24):
            ljobs.append((f"LIN_HR4_{obs}", 4, obs, b))
    with concurrent.futures.ProcessPoolExecutor(max_workers=32) as ex:
        for l, hr, b, st, dt, csha, dsha in ex.map(run_lin, ljobs):
            ds = dsha[:12] if dsha else "None"
            print(f"  {l:16s} b={b:2d} | {st:7s} | {dt:5.1f}s | cnf={csha[:12]} drat={ds}", flush=True)

    print("\n=== PART 4: RX MISMATCH ACROSS ALL 12 DOMAINS (0x1..0xC in t[57:54]) & EXPOSURE MATH ===", flush=True)
    def rotr32(x, r): return ((x >> r) | ((x << (32 - r)) & ALL32)) & ALL32
    for dom in range(1, 13):
        t_hi = dom << 22
        blen = {1:32,2:32,3:32,4:0,5:16,6:32,7:64,8:0,9:16,10:64,11:32,12:32}[dom]
        cw = [IV32[0], IV32[1], IV32[2], IV32[3], 0, t_hi, blen, 27]
        min_rx, br = min((sum(bin(w ^ rotr32(w, r)).count("1") for w in cw), r) for r in range(1, 32))
        print(f"  dom=0x{dom:X} (b={blen:2d}, t_hi=0x{t_hi:08x}): min RX = {min_rx:2d} bits (at rot={br:2d})", flush=True)
    C = math.comb
    e_full4_per_layer = 16 * C(6, 4) / C(64, 4)
    e_match_pairs_per_layer = 16 * 2 * (6 * 5) / (64 * 63)
    distinct_l0 = (2**30) * (1.0 - math.exp(-(10**9) / (2**30)))
    tot_wots_leaves = distinct_l0 + 2**22 + 2**14
    print(f"  0x8 WOTS_PRF (6 raw chains / 64 per WOTS leaf):")
    print(f"    E[full 512-bit 4-lane quads] per leaf   = {e_full4_per_layer:.6e} (~{3*e_full4_per_layer:.4e}/sig)")
    print(f"    E[matching (y_r, z_r) pairs] per leaf   = {e_match_pairs_per_layer:.4f} (~{3*e_match_pairs_per_layer:.3f}/sig)")
    print(f"    Over q_s=10^9 sigs ({tot_wots_leaves/1e6:.2f}M distinct WOTS leaves):")
    print(f"      Expected COMPLETE 512-bit full-state blocks = {tot_wots_leaves * e_full4_per_layer:,.0f}")
    print(f"      Expected matching (y_r, z_r) cross-lane pairs = {tot_wots_leaves * e_match_pairs_per_layer:,.0f}")

if __name__ == "__main__":
    main()
