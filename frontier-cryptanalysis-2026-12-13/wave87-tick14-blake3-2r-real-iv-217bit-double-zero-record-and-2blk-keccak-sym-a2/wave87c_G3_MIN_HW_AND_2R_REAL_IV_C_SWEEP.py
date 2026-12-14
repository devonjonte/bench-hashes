import time, subprocess, json, math
from wave87a_BLAKE3_2R_DIFFLEN_R1_EXACT_FOLD_STRIKE import CNF
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m

# STEP 1: Find EXACT minimum unfolded hw(Δc3, Δc7, Δc11, Δc15) of G_3 for Δmx = +d (d in {1, 2, 4, 8, 16, 32})!
# AND also check minimum of hw(Δc3) + hw(Δc7) + hw(Δc15) + hw(ΔG_5_out)!!
def solve_g3_min(d_val, max_hw, mode="unfolded_4w", tlim=10):
    cnf = CNF()
    a, b, c, d, mx, my = [cnf.new_w() for _ in range(6)]
    mxB = cnf.add_w(mx, cnf.const_w(d_val))
    c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, mx, my)
    c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, mxB, my)
    diff = []
    if mode == "unfolded_4w":
        for xA, xB in [(c3A,c3B),(c7A,c7B),(c11A,c11B),(c15A,c15B)]:
            diff.extend(cnf.xor_w(xA, xB))
    elif mode == "g3_plus_g5":
        c1, c6, c12, m12, m5A = [cnf.new_w() for _ in range(5)]
        m5B = cnf.add_w(m5A, cnf.const_w((1<<32) - d_val))
        d1A,d6A,d11A,d12A = cnf.G(c1, c6, c11A, c12, m12, m5A)
        d1B,d6B,d11B,d12B = cnf.G(c1, c6, c11B, c12, m12, m5B)
        for xA, xB in [(c3A,c3B),(c7A,c7B),(c15A,c15B),(d1A,d1B),(d6A,d6B),(d11A,d11B),(d12A,d12B)]:
            diff.extend(cnf.xor_w(xA, xB))
    cnf.at_most(diff, max_hw)
    fn = f"/tmp/w87c_{mode}_d{d_val}_hw{max_hw}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=873", f"--time={tlim}", fn],
                         capture_output=True, text=True)
    dt = time.time() - t0
    st = {10: "SAT", 20: "UNSAT"}.get(res.returncode, "TO")
    sol = None
    if st == "SAT":
        vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda W: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
        v3,v7,v11,v15,m4,m13 = rd(a),rd(b),rd(c),rd(d),rd(mx),rd(my)
        oA = g_py(v3,v7,v11,v15,m4,m13); oB = g_py(v3,v7,v11,v15,(m4+d_val)&M32,m13)
        hws = [(oA[i]^oB[i]).bit_count() for i in range(4)]
        sol = {"d": d_val, "D0_col3": [v3,v7,v11,v15], "m4": m4, "m13": m13, "c_hws": hws, "sum_c_hw": sum(hws),
               "oA": list(oA), "oB": list(oB)}
        if mode == "g3_plus_g5":
            sol["g5_in"] = [rd(c1), rd(c6), rd(c12), rd(m12), rd(m5A)]
            gA = g_py(sol["g5_in"][0], sol["g5_in"][1], oA[2], sol["g5_in"][2], sol["g5_in"][3], sol["g5_in"][4])
            gB = g_py(sol["g5_in"][0], sol["g5_in"][1], oB[2], sol["g5_in"][2], sol["g5_in"][3], (sol["g5_in"][4]-d_val)&M32)
            sol["g5_hws"] = [(gA[i]^gB[i]).bit_count() for i in range(4)]
    print(f"  [{mode:11s} d={d_val:2d} hw<={max_hw:2d}] {st:5s} in {dt:5.2f}s" + (f" c_hws={sol['c_hws']} (tot={sol['sum_c_hw']})" + (f" g5_hws={sol['g5_hws']}" if mode=='g3_plus_g5' else "") if sol else ""), flush=True)
    return st, sol

if __name__ == "__main__":
    print("=== STEP 1: EXACT MINIMUM UNFOLDED hw(Δc3, Δc7, Δc11, Δc15) OF G_3 (Δmx = +d) ===")
    best_u = None
    for d in [1, 2, 16, 32]:
        for hw in [4, 5, 6, 7, 8, 9, 10, 11, 12]:
            st, sol = solve_g3_min(d, hw, "unfolded_4w", tlim=6)
            if st == "SAT":
                if best_u is None or sol["sum_c_hw"] < best_u["sum_c_hw"]: best_u = sol
                break
    print("\n=== STEP 2: EXACT MINIMUM hw(Δc3, Δc7, Δc15) + hw(ΔG_5_out) (CANCELLING Δc11 WITH Δm[5]=-d!!) ===")
    best_g5 = None
    for hw in [6, 8, 10, 12, 14, 16]:
        st, sol = solve_g3_min(1, hw, "g3_plus_g5", tlim=10)
        if st == "SAT":
            best_g5 = sol; break
    json.dump({"best_unfolded": best_u, "best_g3_g5": best_g5},
              open("/home/devon/overnight_bt/wave87c_g3_optima.json", "w"), indent=2)
