import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256, check_lc_window

def add_sha256_steps(c, W1, W2, t_start, t_end, zero_in=True, zero_out=True):
    def S0v(X):
        r2=X[2:]+X[:2]; r13=X[13:]+X[:13]; r22=X[22:]+X[:22]
        return [c.xor3(r2[i], r13[i], r22[i]) for i in range(32)]
    def S1v(X):
        r6=X[6:]+X[:6]; r11=X[11:]+X[:11]; r25=X[25:]+X[:25]
        return [c.xor3(r6[i], r11[i], r25[i]) for i in range(32)]
    def chv(X, Y, Z):
        out=[]
        for x, y, z in zip(X, Y, Z):
            o = c.new(); c.add(-x,-y,o); c.add(-x,y,-o); c.add(x,-z,o); c.add(x,z,-o); out.append(o)
        return out
    def majv(X, Y, Z): return [c.maj3(x, y, z) for x, y, z in zip(X, Y, Z)]
    def const32(val):
        v = c.vec()
        for i in range(32): c.fix(v[i], (val>>i)&1)
        return v
    Ax = {i: c.vec() for i in range(t_start-4, t_end+1)}; Ay = {i: c.vec() for i in range(t_start-4, t_end+1)}
    Ex = {i: c.vec() for i in range(t_start-4, t_end+1)}; Ey = {i: c.vec() for i in range(t_start-4, t_end+1)}
    if zero_in:
        for i in range(t_start-4, t_start): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    if zero_out:
        for i in range(t_end-3, t_end+1): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    for t in range(t_start, t_end+1):
        Kt = const32(K256[t])
        for A, E, W in ((Ax, Ex, W1[t]), (Ay, Ey, W2[t])):
            t1 = c.add32(c.add32(c.add32(A[t-4], E[t-4]), c.add32(S1v(E[t-1]), chv(E[t-1], E[t-2], E[t-3]))), c.add32(Kt, W))
            c.eqv(E[t], t1)
            c.eqv(c.add32(A[t], A[t-4]), c.add32(E[t], c.add32(S0v(A[t-1]), majv(A[t-1], A[t-2], A[t-3]))))
    return Ax, Ay, Ex, Ey

def solve_r40_joint_schedule_and_lc(args):
    # JOINT SAT: 40-round SHA-256 concrete schedule (W1, W2) with quiet zone W[qs..qe-1]==0, W[qe]!=0,
    #            AND exact concrete SHA-256 local collision closing steps qe..39 (ΔA[qe-4..qe-1]=ΔE=0 -> ΔA[36..39]=ΔE[36..39]=0)!!
    tag, qs, qe, w_qe_naf1, enforce_a_zero_early, tmax = args
    R = 40; c = CNF()
    W1 = [c.vec() for _ in range(R)]; W2 = [c.vec() for _ in range(R)]
    for i in range(16, R):
        c.eqv(W1[i], c.add32(c.add32(c.s1v(W1[i-2]), W1[i-7]), c.add32(c.s0v(W1[i-15]), W1[i-16])))
        c.eqv(W2[i], c.add32(c.add32(c.s1v(W2[i-2]), W2[i-7]), c.add32(c.s0v(W2[i-15]), W2[i-16])))
    for i in range(qs, qe): c.eqv(W1[i], W2[i])
    c.diff_nonzero(W1[qe], W2[qe])
    if w_qe_naf1:
        c.at_most(c.signed_diff_bits(W1[qe], W2[qe]), 1)
    Ax, Ay, Ex, Ey = add_sha256_steps(c, W1, W2, qe, 39, zero_in=True, zero_out=True)
    if enforce_a_zero_early and qe == 31:
        # Classic Mendel et al. 9-step LC skeleton: ΔA[32..35] == 0 (only ΔA[31] nonzero!) -> HUGE speedup!
        for i in range(32, 36): c.eqv(Ax[i], Ay[i])
        # And ΔE[32..34] nonzero or free, ΔE[35] == -ΔW[39]!
    fn = f"/tmp/w125a_joint_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        w1 = [rd(W1[i]) for i in range(R)]; w2 = [rd(W2[i]) for i in range(R)]
        nz_t = [(i, naf_w((w2[i]-w1[i])&M32), f"0x{(w2[i]-w1[i])&M32:08x}") for i in range(qe, R) if w1[i]!=w2[i]]
        da = [(i, f"0x{(rd(Ay[i])-rd(Ax[i]))&M32:08x}") for i in range(qe, 40) if rd(Ax[i])!=rd(Ay[i])]
        de = [(i, f"0x{(rd(Ey[i])-rd(Ex[i]))&M32:08x}") for i in range(qe, 40) if rd(Ex[i])!=rd(Ey[i])]
        return (tag, "SAT!!", dt, sum(x[1] for x in nz_t), nz_t, da, de, w1[:16], w2[:16])
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None, None, None)

def sweep_r39_bitshift(args):
    # Test ALL 32 bit positions b in 0..31 for R=39 sparse schedule (W[0..7]==0, W[27..38]==0,
    # active support ONLY {8,9,10,11,12, 16,17, 24,26}, with ΔW[26] = +2^b!!)!
    b, tmax = args
    R = 39; c = CNF()
    W1 = [c.vec() for _ in range(R)]; W2 = [c.vec() for _ in range(R)]
    for i in range(16, R):
        c.eqv(W1[i], c.add32(c.add32(c.s1v(W1[i-2]), W1[i-7]), c.add32(c.s0v(W1[i-15]), W1[i-16])))
        c.eqv(W2[i], c.add32(c.add32(c.s1v(W2[i-2]), W2[i-7]), c.add32(c.s0v(W2[i-15]), W2[i-16])))
    active = {8, 9, 10, 11, 12, 16, 17, 24, 26}
    for i in range(R):
        if i not in active: c.eqv(W1[i], W2[i])
    # Fix ΔW[26] = +2^b (exact modular addition W2[26] = W1[26] + (1<<b))!
    dv = c.vec()
    for j in range(32): c.fix(dv[j], 1 if j == b else 0)
    c.eqv(W2[26], c.add32(W1[26], dv))
    fn = f"/tmp/w125a_r39_b{b}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        w1 = [rd(W1[i]) for i in range(R)]; w2 = [rd(W2[i]) for i in range(R)]
        nz = [(i, naf_w((w2[i]-w1[i])&M32), f"0x{(w2[i]-w1[i])&M32:08x}") for i in range(R) if w1[i]!=w2[i]]
        tot_naf = sum(x[1] for x in nz)
        exp_naf = sum(x[1] for x in nz if x[0] >= 16)
        return (b, "SAT!!", dt, tot_naf, exp_naf, nz, w1[:16], w2[:16])
    return (b, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None, None)

if __name__ == "__main__":
    print("=== [1] DIRECT LC CHECK ON WAVE 121G SHA256-r40 ΔW[39]!=0 SCHEDULES (steps 31..39) ===", flush=True)
    for tag, dm in [
        ("q18_31_w39_n6", {31: 1, 32: 0x40, 34: 0x80000, 36: 0xffffff7f, 39: 0x40}),
        ("q19_31_w39_n4", {31: 0x80000000, 32: 0x20000000, 38: 0x80000000, 39: 0x20000000}),
    ]:
        t, s, dt = check_lc_window(tag, 31, dm, tmax=12)
        print(f"  [{t:16s}] {s:6s} ({dt:.2f}s)", flush=True)

    print("\n=== [2] JOINT SHA256-r40 SCHEDULE + CONCRETE 9-STEP (31..39) LOCAL-COLLISION SYNTHESIS ===", flush=True)
    jt = [
        ("q17_31_a0_naf1", 17, 31, True,  True,  25),
        ("q18_31_a0_naf1", 18, 31, True,  True,  25),
        ("q19_31_a0_naf1", 19, 31, True,  True,  25),
        ("q20_31_a0_naf1", 20, 31, True,  True,  25),
        ("q21_31_a0_naf1", 21, 31, True,  True,  25),
        ("q22_31_a0_naf1", 22, 31, True,  True,  25),
        ("q18_31_a0_free", 18, 31, False, True,  25),
        ("q19_31_a0_free", 19, 31, False, True,  25),
        ("q20_31_a0_free", 20, 31, False, True,  25),
        ("q21_31_a0_free", 21, 31, False, True,  25),
    ]
    j_hits = []
    with ProcessPoolExecutor(max_workers=10) as ex:
        for res in ex.map(solve_r40_joint_schedule_and_lc, jt):
            tag, st, dt, tot, nz_t, da, de, m1, m2 = res
            print(f"  [{tag:16s}] {st:6s} ({dt:5.2f}s)" + (f" tail_naf={tot} dW={nz_t} dA={da} dE={de}" if st=="SAT!!" else ""), flush=True)
            if st == "SAT!!":
                j_hits.append({"tag": tag, "tail_naf": tot, "nz_tail": nz_t, "dA": da, "dE": de, "m1": m1, "m2": m2})

    print("\n=== [3] ALL 32 BIT-SHIFTS b IN [0..31] OF SHA256-r39 (L=8, s=27, q=12) 9-WORD SPARSE SCHEDULE ===", flush=True)
    r39_hits = []
    with ProcessPoolExecutor(max_workers=32) as ex:
        for res in ex.map(sweep_r39_bitshift, [(b, 15) for b in range(32)]):
            b, st, dt, tnaf, enaf, nz, m1, m2 = res
            if st == "SAT!!":
                print(f"  [r39 b={b:2d} (d=2^{b:2d})] SAT!! ({dt:5.2f}s) tot_naf={tnaf:2d} exp_naf={enaf:2d} | exp={[(i,n,h) for i,n,h in nz if i>=16]}", flush=True)
                r39_hits.append({"b": b, "tot_naf": tnaf, "exp_naf": enaf, "nz": nz, "m1": m1, "m2": m2})
            elif st == "UNSAT":
                print(f"  [r39 b={b:2d}] UNSAT ({dt:5.2f}s)", flush=True)
            else:
                print(f"  [r39 b={b:2d}] TO    ({dt:5.2f}s)", flush=True)
    json.dump({"r40_joint_lc": j_hits, "r39_32shifts": r39_hits},
              open("/home/devon/overnight_bt/wave125a_RESULTS.json", "w"), indent=2)
