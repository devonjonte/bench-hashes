import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w

def _primes(n):
    ps=[]; x=2
    while len(ps)<n:
        if all(x%p for p in ps if p*p<=x): ps.append(x)
        x+=1
    return ps
def _r32(p, k):
    lo,hi=0,1<<36; tgt=p<<(32*k)
    while lo+1<hi:
        m=(lo+hi)>>1
        if pow(m,k)<=tgt: lo=m
        else: hi=m
    return lo&M32
K256 = [_r32(p, 3) for p in _primes(64)]

def run_q18_31_w39_nz(args):
    # Find minimum NAF(W[31..39]) for R=40 with W[18..30]==0, W[31]!=0, AND W[39]!=0 (mandatory for 9-step LC!)
    qs, qe, mn, tmax = args
    R = 40; c = CNF()
    W1 = [c.vec() for _ in range(R)]; W2 = [c.vec() for _ in range(R)]
    for i in range(16, R):
        c.eqv(W1[i], c.add32(c.add32(c.s1v(W1[i-2]), W1[i-7]), c.add32(c.s0v(W1[i-15]), W1[i-16])))
        c.eqv(W2[i], c.add32(c.add32(c.s1v(W2[i-2]), W2[i-7]), c.add32(c.s0v(W2[i-15]), W2[i-16])))
    for i in range(qs, qe): c.eqv(W1[i], W2[i])
    c.diff_nonzero(W1[qe], W2[qe])
    c.diff_nonzero(W1[39], W2[39]) # MANDATORY for closing a local collision at step 39!
    tail_lits = []
    for i in range(qe, R): tail_lits.extend(c.signed_diff_bits(W1[i], W2[i]))
    c.at_most(tail_lits, mn)
    fn = f"/tmp/w121g_q{qs}_{qe}_w39_n{mn}.cnf"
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
        return (f"q{qs}_{qe}_w39_n{mn}", "SAT!!", dt, sum(x[1] for x in nz_t), nz_t, w1[:16], w2[:16])
    return (f"q{qs}_{qe}_w39_n{mn}", "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None)

def check_lc_window(tag, t_start, dW_map, tmax=12):
    # Concrete-pair Kissat check: does there exist ANY SHA-256 state pair with zero diff entering t_start
    # and zero diff leaving step 39 using modular message differences dW_map?
    c = CNF()
    def S0v(X):
        r2=X[2:]+X[:2]; r13=X[13:]+X[:13]; r22=X[22:]+X[:22]
        return [c.xor3(r2[i], r13[i], r22[i]) for i in range(32)]
    def S1v(X):
        r6=X[6:]+X[:6]; r11=X[11:]+X[:11]; r25=X[25:]+X[:25]
        return [c.xor3(r6[i], r11[i], r25[i]) for i in range(32)]
    def chv(X, Y, Z):
        out=[]
        for x, y, z in zip(X, Y, Z):
            o = c.new()
            c.add(-x,-y,o); c.add(-x,y,-o); c.add(x,-z,o); c.add(x,z,-o)
            out.append(o)
        return out
    def majv(X, Y, Z): return [c.maj3(x, y, z) for x, y, z in zip(X, Y, Z)]
    def const32(val):
        v = c.vec()
        for i in range(32): c.fix(v[i], (val>>i)&1)
        return v
    Ax = {i: c.vec() for i in range(t_start-4, 40)}; Ay = {i: c.vec() for i in range(t_start-4, 40)}
    Ex = {i: c.vec() for i in range(t_start-4, 40)}; Ey = {i: c.vec() for i in range(t_start-4, 40)}
    for i in range(t_start-4, t_start): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    for i in range(36, 40): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    for t in range(t_start, 40):
        Wx = c.vec()
        dv = dW_map.get(t, 0)
        Wy = c.add32(Wx, const32(dv)) if dv else Wx
        Kt = const32(K256[t])
        for A, E, W in ((Ax, Ex, Wx), (Ay, Ey, Wy)):
            t1 = c.add32(c.add32(c.add32(A[t-4], E[t-4]), c.add32(S1v(E[t-1]), chv(E[t-1], E[t-2], E[t-3]))), c.add32(Kt, W))
            c.eqv(E[t], t1)
            c.eqv(c.add32(A[t], A[t-4]), c.add32(E[t], c.add32(S0v(A[t-1]), majv(A[t-1], A[t-2], A[t-3]))))
    fn = f"/tmp/w121g_lc_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    return (tag, "SAT!!" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO"), time.time()-t0)

def lift_r39_eigen_schedule():
    # Lift R=39 L=8 s=27 (q=12) GF(2) eigen-schedule vec #1 (tot_hw=25, n_nz=9) to a CONCRETE modular SHA-256 pair!
    # Exact GF(2) XOR mask:
    #   W[8]=0x80000000, W[9]=W[16]=0x11002000, W[10]=W[17]=0x80000000, W[11]=0x14044aa8,
    #   W[12]=0x00205000, W[24]=0x0a020000, W[26]=0x80000000, ALL W[0..7]==0 AND W[27..38]==0!
    R = 39; c = CNF()
    W1 = [c.vec() for _ in range(R)]; W2 = [c.vec() for _ in range(R)]
    for i in range(16, R):
        c.eqv(W1[i], c.add32(c.add32(c.s1v(W1[i-2]), W1[i-7]), c.add32(c.s0v(W1[i-15]), W1[i-16])))
        c.eqv(W2[i], c.add32(c.add32(c.s1v(W2[i-2]), W2[i-7]), c.add32(c.s0v(W2[i-15]), W2[i-16])))
    xor_mask = {8: 0x80000000, 9: 0x11002000, 10: 0x80000000, 11: 0x14044aa8, 12: 0x00205000,
                16: 0x11002000, 17: 0x80000000, 24: 0x0a020000, 26: 0x80000000}
    for i in range(R):
        m = xor_mask.get(i, 0)
        for b in range(32):
            if (m >> b) & 1:
                c.add(W1[i][b], W2[i][b]); c.add(-W1[i][b], -W2[i][b])
            else:
                c.add(-W1[i][b], W2[i][b]); c.add(W1[i][b], -W2[i][b])
    fn = "/tmp/w121g_r39_lift.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=15", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        w1 = [rd(W1[i]) for i in range(R)]; w2 = [rd(W2[i]) for i in range(R)]
        for i in range(16, R):
            assert w1[i] == (s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32
            assert w2[i] == (s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32
        nz = [(i, naf_w((w2[i]-w1[i])&M32), f"xor=0x{w1[i]^w2[i]:08x}", f"mod=0x{(w2[i]-w1[i])&M32:08x}") for i in range(R) if w1[i]!=w2[i]]
        return ("SAT!!", dt, nz, w1[:16], w2[:16])
    return ("UNSAT" if p.returncode==20 else "TO", dt, None, None, None)

if __name__ == "__main__":
    print("=== [1] SHA256-r39 (L=8, s=27, q=12) EXACT MODULAR LIFT OF GF(2) EIGEN-SCHEDULE vec #1 (tot_hw=25, n_nz=9) ===", flush=True)
    st39, dt39, nz39, m1_39, m2_39 = lift_r39_eigen_schedule()
    print(f"  R=39 modular lift: {st39} ({dt39:.3f}s)", flush=True)
    if nz39:
        print(f"  Total modular NAF = {sum(x[1] for x in nz39)}, active={len(nz39)}/39, ZERO prefix W[0..7], ZERO tail W[27..38]!", flush=True)
        for row in nz39: print("   ", row, flush=True)

    print("\n=== [2] SHA256-r40 CONCRETE LOCAL-COLLISION CLOSURE ON q17_30 (10-step window 30..39, W[39]!=0) ===", flush=True)
    for tag, ts, dm in [
        ("q17_30_exact_n4", 30, {30: 0x00000200, 37: 0x00000200, 39: 0x01400000}),
        ("q17_30_msb_pair", 30, {30: 0x80000000, 37: 0x80000000, 39: 0x00205000}),
    ]:
        t, s, dt = check_lc_window(tag, ts, dm, tmax=12)
        print(f"  [{t:18s}] {s:6s} ({dt:.2f}s)", flush=True)

    print("\n=== [3] SHA256-r40 q18_31 WITH MANDATORY ΔW[39] != 0 (9-step window 31..39) MIN TAIL NAF ===", flush=True)
    tasks = [(18, 31, mn, 15) for mn in (2, 3, 4, 5, 6, 8)] + [(19, 31, mn, 15) for mn in (2, 3, 4, 6)]
    out_q18 = []
    with ProcessPoolExecutor(max_workers=10) as ex:
        for res in ex.map(run_q18_31_w39_nz, tasks):
            tag, st, dt, tot, nz_t, m1, m2 = res
            print(f"  [{tag:18s}] {st:6s} ({dt:5.2f}s)" + (f" tot_naf={tot} tail={nz_t}" if nz_t else ""), flush=True)
            out_q18.append({"tag": tag, "status": st, "dt": round(dt, 3), "tot_naf": tot, "nz_tail": nz_t})

    json.dump({"r39_lift": {"status": st39, "dt": round(dt39, 3), "nz": nz39, "m1": m1_39, "m2": m2_39},
               "r40_q18_w39_nz": out_q18},
              open("/home/devon/overnight_bt/wave121g_RESULTS.json", "w"), indent=2)
