import time, subprocess, os
from wave87a_BLAKE3_2R_DIFFLEN_R1_EXACT_FOLD_STRIKE import CNF

def run_drat(tag, cnf):
    fn = f"/tmp/w88a_{tag}.cnf"
    pn = f"/tmp/w88a_{tag}.drat"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    r1 = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--no-binary", fn, pn], capture_output=True, text=True, timeout=30)
    t_sat = time.time() - t0
    if r1.returncode == 10:
        os.unlink(fn)
        if os.path.exists(pn): os.unlink(pn)
        print(f"  [SAT (CAUSAL!)]        {tag:24s} | vars={cnf.nv:5d} cl={len(cnf.cl):6d} | kissat={t_sat:5.2f}s", flush=True)
        return "SAT"
    assert r1.returncode == 20, f"{tag} expected UNSAT, got {r1.returncode}"
    t1 = time.time()
    r2 = subprocess.run(["/home/devon/arx-sat-bin/drat-trim", fn, pn], capture_output=True, text=True, timeout=30)
    t_ver = time.time() - t1
    assert "s VERIFIED" in r2.stdout, f"{tag} drat-trim FAIL: {r2.stdout}"
    psize = os.path.getsize(pn)
    os.unlink(fn); os.unlink(pn)
    print(f"  [drat-trim s VERIFIED] {tag:24s} | vars={cnf.nv:5d} cl={len(cnf.cl):6d} | kissat={t_sat:5.2f}s | verify={t_ver:5.2f}s | proof={psize/1024:6.1f} KiB", flush=True)
    return "UNSAT"

if __name__ == "__main__":
    print("=== 1. drat-trim CERTIFYING G_3(Δmx = +d) Δa_out = Δb_out = 0 UNSAT FOR ALL d in {2, 4, 8, 16, 32} (d=1 CAUSAL SAT!) ===")
    for d_val in [1, 2, 4, 8, 16, 32]:
        cnf = CNF()
        a, b, c, d, mx, my = [cnf.new_w() for _ in range(6)]
        mxB = cnf.add_w(mx, cnf.const_w(d_val))
        c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, mx, my)
        c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, mxB, my)
        cnf.eq_w(c3A, c3B); cnf.eq_w(c7A, c7B)
        run_drat(f"g3_ab_zero_d{d_val}", cnf)

    print("\n=== 2. drat-trim CERTIFYING G_3(d=1, Δc3=Δc7=0) + G_5(Δmy=-1) EXACT ODD-HALF FLOOR hw <= 3 UNSAT (hw <= 4 CAUSAL SAT!) ===")
    for hw in [0, 1, 2, 3, 4]:
        cnf = CNF()
        a, b, c, d, m4, m13 = [cnf.new_w() for _ in range(6)]
        m4B = cnf.add_w(m4, cnf.const_w(1))
        c3A, c7A, c11A, c15A = cnf.G(a, b, c, d, m4, m13)
        c3B, c7B, c11B, c15B = cnf.G(a, b, c, d, m4B, m13)
        cnf.eq_w(c3A, c3B); cnf.eq_w(c7A, c7B)
        c1, c6, c12, m12, m5A = [cnf.new_w() for _ in range(5)]
        m5B = cnf.add_w(m5A, cnf.const_w((1<<32) - 1))
        d1A,d6A,d11A,d12A = cnf.G(c1, c6, c11A, c12, m12, m5A)
        d1B,d6B,d11B,d12B = cnf.G(c1, c6, c11B, c12, m12, m5B)
        diff = []
        for xA, xB in [(d1A,d1B),(d6A,d6B),(d11A,d11B),(d12A,d12B)]: diff.extend(cnf.xor_w(xA, xB))
        cnf.at_most(diff, hw)
        run_drat(f"g3_z01_g5_hw_le_{hw}", cnf)

    print("\n=== 3. drat-trim CERTIFYING ALL 4 IMPOSSIBLE G_3 DOUBLE-ZERO PAIRS FOR d=1: (0,3),(1,2),(1,3),(2,3) ===")
    for (i, j) in [(0,3), (1,2), (1,3), (2,3)]:
        cnf = CNF()
        a, b, c, d, m4, m13 = [cnf.new_w() for _ in range(6)]
        m4B = cnf.add_w(m4, cnf.const_w(1))
        oA = cnf.G(a, b, c, d, m4, m13)
        oB = cnf.G(a, b, c, d, m4B, m13)
        cnf.eq_w(oA[i], oB[i]); cnf.eq_w(oA[j], oB[j])
        run_drat(f"g3_d1_zero_{i}_{j}", cnf)
