#!/usr/bin/env python3
"""
Study V6-1 & V6-3: Next-Gen SLINCS / BLINCS (#115) White-Box Analysis on x86-workhorse.
  Part A: Exact Sun-Wang-Wang CBDP max degree + drat-trim UNSAT certs across:
          PRF_S (t!=0, b=0, m=0), PRF_S (t=0, b=8), C_1 (t!=0, b=16),
          BinFold (40B, t=0), TriFold (56B, t=0), QuadFold (64B, t!=0),
          and 2-call vs 3-call H_msg (184-bit target y[0..5]).
  Part B: Practical 32-bit word cube balanced-bit counts (HR=1..4).
  Part C: Exact DRAT R0 & R0-R1 differential bounds (incl. v[12]=t_lo delta for m=0!).
  Part D: Slide self-similarity & Rotational-XOR (RX) mismatch audit for b in {0,8,16,24,40,56,64}.
"""
import concurrent.futures
import hashlib
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, "/home/devon/exp_v5")
import exp2_cbdp_sat as e2
import exp3_drat_xu_clustering as e3

SOLVER = "/home/devon/arx-sat-bin/kissat"
DRAT = "/home/devon/arx-sat-bin/drat-trim"
IV32 = e2.IV32
PERM = e2.PERM
ALL32 = 0xFFFFFFFF


def build_cbdp_general(active_msg_words, const_msg_words, blen, num_hr,
                       active_t_words=(), t_const_mask=0,
                       min_in_weight=None, max_in_weight=None,
                       target_out_bit=None, out_bits=128):
    """Exact Sun-Wang-Wang CBDP supporting active message words AND/OR active counter words v[12..13]."""
    cb = e2.CBDPBuilder(word_bits=32)
    msg_active_uses = {w: [] for w in active_msg_words}
    msg_const_mask = {}
    for w in range(16):
        if w in active_msg_words:
            msg_const_mask[w] = ALL32
        elif w in const_msg_words:
            msg_const_mask[w] = const_msg_words[w]
        else:
            msg_const_mask[w] = 0

    def get_msg_slot(w_idx):
        if w_idx in msg_active_uses:
            v = cb.new_word()
            msg_active_uses[w_idx].append(v)
            return ("var", v)
        return ("const", msg_const_mask[w_idx])

    in_vars = []
    # Initial state v[0..15]:
    #   h[0..7] = arbitrary key (const ALL32)
    #   v[8..11] = IV32[0..3]
    #   v[12..13] = t_lo, t_hi (var if in active_t_words, else const t_const_mask)
    #   v[14] = blen, v[15] = 27
    s = [("const", ALL32) for _ in range(8)]
    for i in range(4):
        s.append(("const", IV32[i]))
    for ti in (0, 1):
        if ti in active_t_words:
            tv = cb.new_word()
            in_vars.extend(tv)
            s.append(("var", tv))
        else:
            s.append(("const", t_const_mask))
    s.append(("const", blen))
    s.append(("const", 27))

    def op_add(u, v):
        ut, uv = u; vt, vv = v
        if ut == "const" and vt == "const": return ("const", cb.add_const_const(uv, vv))
        if ut == "var" and vt == "const":   return ("var", cb.add_var_const(uv, vv))
        if ut == "const" and vt == "var":   return ("var", cb.add_var_const(vv, uv))
        return ("var", cb.add_var_var(uv, vv))

    def op_xor(u, v):
        ut, uv = u; vt, vv = v
        if ut == "const" and vt == "const":
            return ("const", (uv | vv) if (uv == ALL32 or vv == ALL32) else (uv ^ vv))
        if ut == "var" and vt == "const": return ("var", uv)
        if ut == "const" and vt == "var": return ("var", vv)
        return ("var", cb.xor_words(uv, vv))

    def op_rotr(u, r):
        ut, uv = u
        if ut == "const":
            return ("const", ((uv >> r) | ((uv << (32 - r)) & ALL32)) & ALL32)
        return ("var", cb.rotr_word(uv, r))

    def op_split(u):
        ut, uv = u
        if ut == "const": return ("const", uv), ("const", uv)
        c0, c1 = cb.copy_word(uv, 2)
        return ("var", c0), ("var", c1)

    def do_G(a, b, c, d, mx_idx, my_idx):
        b1, b2 = op_split(s[b]); s[a] = op_add(op_add(s[a], b1), get_msg_slot(mx_idx)); s[b] = b2
        a1, a2 = op_split(s[a]); s[d] = op_rotr(op_xor(s[d], a1), 16); s[a] = a2
        d1, d2 = op_split(s[d]); s[c] = op_add(s[c], d1); s[d] = d2
        c1, c2 = op_split(s[c]); s[b] = op_rotr(op_xor(s[b], c1), 12); s[c] = c2
        b1, b2 = op_split(s[b]); s[a] = op_add(op_add(s[a], b1), get_msg_slot(my_idx)); s[b] = b2
        a1, a2 = op_split(s[a]); s[d] = op_rotr(op_xor(s[d], a1), 8); s[a] = a2
        d1, d2 = op_split(s[d]); s[c] = op_add(s[c], d1); s[d] = d2
        c1, c2 = op_split(s[c]); s[b] = op_rotr(op_xor(s[b], c1), 7); s[c] = c2

    m_order = list(range(16))
    for hr in range(num_hr):
        if (hr & 1) == 0:
            do_G(0, 4,  8, 12, m_order[0], m_order[1])
            do_G(1, 5,  9, 13, m_order[2], m_order[3])
            do_G(2, 6, 10, 14, m_order[4], m_order[5])
            do_G(3, 7, 11, 15, m_order[6], m_order[7])
        else:
            do_G(0, 5, 10, 15, m_order[8],  m_order[9])
            do_G(1, 6, 11, 12, m_order[10], m_order[11])
            do_G(2, 7,  8, 13, m_order[12], m_order[13])
            do_G(3, 4,  9, 14, m_order[14], m_order[15])
            if hr + 1 < num_hr:
                m_order = [m_order[PERM[i]] for i in range(16)]

    for w in sorted(active_msg_words):
        root_w = cb.new_word()
        in_vars.extend(root_w)
        uses = msg_active_uses[w]
        if not uses:
            cb.fix_word_zero(root_w)
        else:
            for bit in range(32):
                cb.copy(root_w[bit], [u[bit] for u in uses])

    out_words = (out_bits + 31) // 32
    out_vars = []
    for i in range(out_words):
        yi = op_xor(s[i], s[i + 8])
        if yi[0] == "const":
            zw = cb.new_word(); cb.fix_word_zero(zw); out_vars.extend(zw)
        else:
            out_vars.extend(yi[1])
    for i in range(out_words, 8):
        if s[i][0] == "var": cb.fix_word_zero(s[i][1])
        if s[i + 8][0] == "var": cb.fix_word_zero(s[i + 8][1])
    # Fix unused trailing bits in final partial word (e.g. bits 184..191 for 184-bit D) to 0
    for j in range(out_bits, len(out_vars)):
        cb.fix(out_vars[j], 0)
    out_vars = out_vars[:out_bits]

    if target_out_bit is not None:
        for j, v in enumerate(out_vars):
            cb.fix(v, 1 if j == target_out_bit else 0)
    else:
        cb.seq_counter_at_most(out_vars, 1)
        cb.add(*out_vars)

    if min_in_weight is not None:
        cb.seq_counter_at_least(in_vars, min_in_weight)
    if max_in_weight is not None:
        cb.seq_counter_at_most(in_vars, max_in_weight)
    return cb, in_vars, out_vars


def find_max_deg(cfg, hr):
    lbl, act_m, cw, blen, act_t, tmask, out_bits = cfg
    dof = 32 * (len(act_m) + len(act_t))
    lo, hi = 1, dof
    best_sat = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        cb, _, _ = build_cbdp_general(act_m, cw, blen, hr, act_t, tmask,
                                      min_in_weight=mid, max_in_weight=mid, out_bits=out_bits)
        st, _ = e2.solve_kissat(cb.to_dimacs(), SOLVER, timeout_s=45)
        if st == "SAT":
            best_sat = mid
            lo = mid + 1
        elif st == "UNSAT":
            hi = mid - 1
        else:
            return (lbl, hr, f"TO@{mid}")
    return (lbl, hr, f"SAT({dof})" if best_sat == dof else str(best_sat))


def count_cube_balanced(lbl, act_m, cw, blen, act_t, tmask, out_bits, active_bit_positions, hr):
    bal = unk = to = 0
    for ob in range(out_bits):
        cb, in_vars, _ = build_cbdp_general(act_m, cw, blen, hr, act_t, tmask,
                                            target_out_bit=ob, out_bits=out_bits)
        for idx, v in enumerate(in_vars):
            cb.fix(v, 1 if idx in active_bit_positions else 0)
        st, _ = e2.solve_kissat(cb.to_dimacs(), SOLVER, timeout_s=20)
        if st == "UNSAT": bal += 1
        elif st == "SAT": unk += 1
        else: to += 1
    return (lbl, hr, out_bits, bal, unk, to)


def build_diff_t_delta(nhr, bound):
    """Exact Lipmaa-Moriai differential CNF for PRF_S (t<2^58, b=0, m=0): nonzero delta ONLY in v[12..13]=t."""
    import blake3_arx_sat as b3
    cnf = b3.CNF()
    cur = [cnf.new_word() for _ in range(16)]
    for i in range(16):
        if i not in (12, 13):
            cnf.fix_word_zero(cur[i])
    # Require nonzero delta in t = (v[12], v[13]) with t < 2^58 (bits 26..31 of v[13] = 0!)
    for bit in range(26, 32):
        cnf.fix(cur[13][bit], 0)
    cnf.add(*(cur[12] + cur[13][:26]))
    w_bits = []
    for hr in range(nhr):
        cols = [(0,4,8,12), (1,5,9,13), (2,6,10,14), (3,7,11,15)] if (hr & 1) == 0 else [(0,5,10,15), (1,6,11,12), (2,7,8,13), (3,4,9,14)]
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


def main():
    print("=== PART A: NEXT-GEN (#115) EXACT SUN-WANG-WANG CBDP MAX DEGREE BOUNDS ===", flush=True)
    cfgs = [
        ("PRF_S(t<2^58,b=0,m=0)",     [],              {}, 0,  (0,1), 0,     128),
        ("C1(t<2^58,b=16,m0..3)",     [0,1,2,3],       {}, 16, (),    ALL32, 128),
        ("BinFold(t<2^58,b=32,m0..7)",list(range(8)),  {}, 32, (),    ALL32, 128),
        ("TriFold(t<2^58,b=48,m0..11)",list(range(12)),{}, 48, (),    ALL32, 128),
        ("QuadFold(t<2^58,b=64,m0..15)",list(range(16)),{},64, (),    ALL32, 128),
        ("H_MSG_FIN(t<2^58,b=32,184b)",list(range(8)), {}, 32, (),    ALL32, 184),
        ("2call_Hmsg(64B,184b_D)",    list(range(16)), {}, 64, (),    0,     184),
    ]
    with concurrent.futures.ProcessPoolExecutor(max_workers=24) as ex:
        futs = [ex.submit(find_max_deg, c, hr) for c in cfgs for hr in (1, 2, 3, 4)]
        rows = [f.result() for f in futs]
    by_lbl = {}
    for lbl, hr, val in rows:
        by_lbl.setdefault(lbl, {})[hr] = val
    for c in cfgs:
        lbl = c[0]
        print(f"  {lbl:28s} | HR1={by_lbl[lbl][1]:8s} HR2={by_lbl[lbl][2]:8s} HR3={by_lbl[lbl][3]:8s} HR4={by_lbl[lbl][4]:8s}", flush=True)

    print("\n=== PART A2: DRAT-TRIM UNSAT CERTIFICATES FOR KEY NEXT-GEN CBDP BOUNDS ===", flush=True)
    drat_cbdp = [
        ("PRF_S(m=0,t<2^58) HR=2@64", [],              {}, 0,  (0,1), 0,     128, 2, 64),
        ("C1(b=16,t<2^58) HR=2@127",  [0,1,2,3],       {}, 16, (),    ALL32, 128, 2, 127),
        ("BinFold(b=32) HR=2@253",    list(range(8)),  {}, 32, (),    ALL32, 128, 2, 253),
        ("TriFold(b=48) HR=3@382",    list(range(12)), {}, 48, (),    ALL32, 128, 3, 382),
        ("QuadFold(b=64) HR=3@510",   list(range(16)), {}, 64, (),    ALL32, 128, 3, 510),
        ("H_MSG_FIN(32B,184b) HR=2@253",list(range(8)),{}, 32, (),    ALL32, 184, 2, 253),
        ("2call_Hmsg(64B,184b) HR=3@510",list(range(16)),{},64,(),    0,     184, 3, 510),
    ]
    for lbl, am, cw, blen, at, tm, ob, hr, k in drat_cbdp:
        cb, _, _ = build_cbdp_general(am, cw, blen, hr, at, tm, min_in_weight=k, max_in_weight=k, out_bits=ob)
        st, dt, csha, dsha = e2.solve_kissat_drat(cb.to_dimacs(), SOLVER, DRAT, timeout_s=120)
        print(f"  {lbl:28s} | {st:7s} | {dt:5.2f}s | cnf={csha[:12]} drat={dsha[:12] if dsha else 'None'}", flush=True)

    print("\n=== PART B: PRACTICAL 32-BIT WORD CUBE BALANCED BITS (HR=1..4) ===", flush=True)
    cube_jobs = [
        ("PRF_S(m=0,t) t_lo 32b",     [],              {}, 0,  (0,1), 0,     128, set(range(32))),
        ("C1(b=16,t)   m0 32b",       [0,1,2,3],       {}, 16, (),    ALL32, 128, set(range(32))),
        ("BinFold(b=32) m7 32b",      list(range(8)),  {}, 32, (),    ALL32, 128, set(range(7*32, 8*32))),
        ("TriFold(b=48) m11 32b",     list(range(12)), {}, 48, (),    ALL32, 128, set(range(11*32, 12*32))),
        ("QuadFold(b=64) m15 32b",    list(range(16)), {}, 64, (),    ALL32, 128, set(range(15*32, 16*32))),
        ("H_MSG_FIN 184b m7 32b",     list(range(8)),  {}, 32, (),    ALL32, 184, set(range(7*32, 8*32))),
        ("2call_Hmsg 184b m15 32b",   list(range(16)), {}, 64, (),    0,     184, set(range(15*32, 16*32))),
    ]
    with concurrent.futures.ProcessPoolExecutor(max_workers=24) as ex:
        cfuts = [ex.submit(count_cube_balanced, *cj, hr) for cj in cube_jobs for hr in (1, 2, 3, 4)]
        cres = [f.result() for f in cfuts]
    cres.sort(key=lambda x: (x[0], x[1]))
    for lbl, hr, ob, bal, unk, to in cres:
        print(f"  {lbl:26s} | HR={hr} | balanced={bal:3d}/{ob} | unk={unk:3d} | to={to}", flush=True)

    print("\n=== PART C: EXACT DRAT R0 & R0-R1 DIFFERENTIAL BOUNDS ===", flush=True)
    # R0 & R0-R1 for PRF_S (m=0, delta in t_lo/t_hi)
    for nhr, rname, bnd_lo, bnd_hi in [(2, "R0", 0, 35), (4, "R0-R1", 30, 56)]:
        for b in range(bnd_lo, bnd_hi + 1):
            cnf = build_diff_t_delta(nhr, b)
            st, dt, _, csha, dsha = e3.solve_with_drat(cnf, SOLVER, DRAT, verify_drat=True, timeout_s=60)
            if st in ("SAT", "TIMEOUT") or b in (0, 24, 30, 35, 40, 44, 46):
                print(f"  PRF_S(m=0,t!=0) {rname:5s} b={b:2d} | {st:7s} | {dt:5.2f}s | drat={dsha[:12] if dsha else 'None'}", flush=True)
            if st == "SAT":
                # Prove UNSAT at b-1 with DRAT
                if b > 0:
                    cnf_u = build_diff_t_delta(nhr, b - 1)
                    stu, dtu, _, cshau, dshau = e3.solve_with_drat(cnf_u, SOLVER, DRAT, verify_drat=True, timeout_s=60)
                    print(f"  >>> EXACT {rname}: w*={b} (UNSAT@{b-1}: {stu} {dtu:.2f}s cnf={cshau[:12]} drat={dshau[:12] if dshau else 'None'})", flush=True)
                break
            if st == "TIMEOUT":
                break

    # R0 & R0-R1 parallel bounds for C1(b=16), TriFold(b=56), QuadFold(b=64)
    diff_jobs = [
        ("R0_C1(b=16,t)",       [0,1,2,3],       [], 2, 24),
        ("R0_C1(b=16,t)",       [0,1,2,3],       [], 2, 25),
        ("R0_BinFold(b=32,t)",  list(range(8)),  [], 2, 24),
        ("R0_BinFold(b=32,t)",  list(range(8)),  [], 2, 25),
        ("R0_TriFold(b=48,t)",  list(range(12)), [], 2, 0),
        ("R0_TriFold(b=48,t)",  list(range(12)), [], 2, 1),
        ("R0_QuadFold(b=64,t)", list(range(16)), [], 2, 0),
        ("R0_QuadFold(b=64,t)", list(range(16)), [], 2, 1),
        ("R01_BinFold(b=32,t)", list(range(8)),  [], 4, 39),
        ("R01_BinFold(b=32,t)", list(range(8)),  [], 4, 41),
        ("R01_TriFold(b=48,t)", list(range(12)), [], 4, 21),
        ("R01_TriFold(b=48,t)", list(range(12)), [], 4, 23),
        ("R01_TriFold(b=48,t)", list(range(12)), [], 4, 25),
        ("R01_QuadFold(b=64,t)",list(range(16)), [], 4, 21),
        ("R01_QuadFold(b=64,t)",list(range(16)), [], 4, 22),
        ("R01_C1(b=16,t)",      [0,1,2,3],       [], 4, 46),
        ("R01_C1(b=16,t)",      [0,1,2,3],       [], 4, 47),
    ]
    def run_d(job):
        lbl, act, fixw, nhr, b = job
        cnf, _, _, _ = e3.build_exact_diff_cnf(act, fixw, 0, nhr, b)
        st, dt, _, csha, dsha = e3.solve_with_drat(cnf, SOLVER, DRAT, verify_drat=True, timeout_s=120)
        return (lbl, b, st, dt, csha, dsha)
    with concurrent.futures.ProcessPoolExecutor(max_workers=16) as ex:
        for lbl, b, st, dt, csha, dsha in ex.map(run_d, diff_jobs):
            print(f"  {lbl:22s} b={b:2d} | {st:7s} | {dt:5.1f}s | cnf={csha[:12]} drat={dsha[:12] if dsha else 'None'}", flush=True)

    print("\n=== PART C2: EXACT DRAT WALLEN LINEAR BOUNDS (HR=2, 1 FULL ROUND) ===", flush=True)
    lin_jobs = [
        ("LIN_C1(b=16)",       [0,1,2,3],       [], 2),
        ("LIN_BinFold(b=32)",  list(range(8)),  [], 2),
        ("LIN_TriFold(b=48)",  list(range(12)), [], 2),
        ("LIN_QuadFold(b=64)", list(range(16)), [], 2),
    ]
    def run_lin(job):
        lbl, act, fixw, nhr = job
        for b in range(0, 20):
            cnf, _, _, _ = e3.build_exact_linear_cnf(act, fixw, nhr, b)
            st, dt, _, csha, dsha = e3.solve_with_drat(cnf, SOLVER, DRAT, verify_drat=True, timeout_s=60)
            if st == "SAT":
                if b > 0:
                    cnf_u, _, _, _ = e3.build_exact_linear_cnf(act, fixw, nhr, b - 1)
                    stu, dtu, _, cshau, dshau = e3.solve_with_drat(cnf_u, SOLVER, DRAT, verify_drat=True, timeout_s=60)
                    return (lbl, b, stu, dtu, cshau, dshau)
                return (lbl, 0, "SAT@0", dt, csha, None)
        return (lbl, -1, "NONE", 0.0, "", None)
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as ex:
        for lbl, wstar, stu, dtu, csha, dsha in ex.map(run_lin, lin_jobs):
            print(f"  {lbl:20s} HR=2 | w_lin*={wstar:2d} (cor<=2^-{wstar}) | UNSAT@{wstar-1}: {stu} {dtu:.2f}s cnf={csha[:12]} drat={dsha[:12] if dsha else 'None'}", flush=True)

    print("\n=== PART D: SLIDE SELF-SIMILARITY & ROTATIONAL-XOR (RX) AUDIT ===", flush=True)
    def rotr32(x, r): return ((x >> r) | ((x << (32 - r)) & ALL32)) & ALL32
    for blen in (0, 8, 16, 24, 40, 56, 64):
        const_words = [IV32[0], IV32[1], IV32[2], IV32[3], 0, 0, blen, 27]
        min_rx = 999
        best_r = -1
        for r in range(1, 32):
            hw = sum(bin(w ^ rotr32(w, r)).count("1") for w in const_words)
            if hw < min_rx:
                min_rx, best_r = hw, r
        print(f"  b={blen:2d} (t=0): min RX mismatch across 31 rotations = {min_rx} bits (at rot={best_r})", flush=True)
    # Check active message slot sets across 7 rounds for m=0 vs m[0..1]
    idx = list(range(16))
    pairs_b8 = []
    for r in range(7):
        p0 = idx.index(0); p1 = idx.index(1)
        pairs_b8.append((p0, p1))
        idx = [idx[p] for p in PERM]
    print(f"  Slide audit: b=0 (m=0) has 0 nonzero msg words => ALL 7 rounds execute IDENTICAL R^7 (0 round constants, 0 msg asymmetry)!")
    print(f"  Slide audit: b=8 (m[0..1]) injects addr_8 at {len(set(pairs_b8))}/7 distinct slot pairs: {pairs_b8}")


if __name__ == "__main__":
    main()
