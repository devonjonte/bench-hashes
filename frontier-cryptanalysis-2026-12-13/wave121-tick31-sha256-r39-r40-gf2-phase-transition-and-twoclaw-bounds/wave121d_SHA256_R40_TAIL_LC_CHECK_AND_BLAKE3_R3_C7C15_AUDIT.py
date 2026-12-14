import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w

# 1. FIRST: Check the EXACT SHA-256 9-step (31..39) & 10-step (30..39) local-collision closure feasibility
#    on `q18_31` (`W[18..30] == 0`, `W[31]=0x80000000, W[38]=0x80000000`) AND check max leading-zero prefix L
#    for `q18_31` / `q17_30` / `q19_31` (`q=12`, `W[19..30]==0`) / `q20_31` (`q=11`)!!
#    NOTE: In `q18_31`:
#      W[31]=d, W[32]=0, W[33]=0, W[34]=0, W[35]=0, W[36]=0, W[37]=0, W[38]=d, W[39]=0!
#      Wait: AT STEP 39, E[39] depends on E[35..38] and A[35] and W[39]=0!
#      AND AT STEP 31, ΔE[31]=ΔA[31]=d!
#      Wait: can ΔW[31]=d, ΔW[32..37]=0, ΔW[38]=d, ΔW[39]=0 EVER close ΔA[36..39]=ΔE[36..39]=0?
#      Let's check directly with Kissat in 0.5 seconds! (And ALSO check with arbitrary small-NAF ΔW[31..39]
#      coming from a REAL 40-round expanded schedule with W[q_start..30] == 0!!)

def test_r40_prefix_and_tail_schedule(args):
    tag, L, qs, qe, max_naf_tail, tmax = args
    R = 40
    c = CNF()
    W1 = [c.vec() for _ in range(R)]; W2 = [c.vec() for _ in range(R)]
    for i in range(L): c.eqv(W1[i], W2[i])
    for i in range(16, R):
        c.eqv(W1[i], c.add32(c.add32(c.s1v(W1[i-2]), W1[i-7]), c.add32(c.s0v(W1[i-15]), W1[i-16])))
        c.eqv(W2[i], c.add32(c.add32(c.s1v(W2[i-2]), W2[i-7]), c.add32(c.s0v(W2[i-15]), W2[i-16])))
    for i in range(qs, qe): c.eqv(W1[i], W2[i])
    c.diff_nonzero(W1[qe], W2[qe])
    # Require W[39] != W'[39] OR W[38] != W'[38] (necessary for closing a local collision by step 39: wait —
    # at step 39, if ΔA[35..38]==0 and ΔE[35..38]==0, then ΔA[39]=ΔE[39]=0 iff ΔW[39]=0; if ΔE[35]!=0 & ΔA[35]==0
    # & ΔA[36..38]==ΔE[36..38]==0, then ΔW[39] MUST equal -ΔE[35] != 0!! So closing at step 39 uses W[39] != 0,
    # whereas closing at step 38 uses W[38] != 0 and W[39] == 0!!)
    tail_lits = []
    for i in range(qe, R): tail_lits.extend(c.signed_diff_bits(W1[i], W2[i]))
    c.at_most(tail_lits, max_naf_tail)
    fn = f"/tmp/w121d_{tag}.cnf"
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
        nz_tail = [(i, naf_w((w2[i]-w1[i])&M32), f"0x{(w2[i]-w1[i])&M32:08x}") for i in range(qe, R) if w1[i]!=w2[i]]
        nz_head = [i for i in range(qs) if w1[i]!=w2[i]]
        return (tag, L, qs, qe, max_naf_tail, "SAT!!", dt, nz_tail, nz_head)
    return (tag, L, qs, qe, max_naf_tail, "UNSAT" if p.returncode==20 else "TO", dt, None, None)

def check_step31_39_lc_for_q18_31():
    # Direct concrete-pair Kissat check: starting from ZERO state diff at steps 27..30,
    # with ΔW[31]=0x80000000, ΔW[32..37]=0, ΔW[38]=0x80000000, ΔW[39]=0, can ΔA[36..39]=ΔE[36..39]=0 hold?!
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
    K = [_r32(p, 3) for p in _primes(64)]
    c = CNF()
    # Add S0, S1, CH, MAJ helpers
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

    # Test steps 31..39: A[27..39], E[27..39]!
    Ax = {i: c.vec() for i in range(27, 40)}; Ay = {i: c.vec() for i in range(27, 40)}
    Ex = {i: c.vec() for i in range(27, 40)}; Ey = {i: c.vec() for i in range(27, 40)}
    for i in range(27, 31): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i]) # zero diff entering step 31!
    for i in range(36, 40): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i]) # FULL COLLISION at step 39!
    msb = const32(0x80000000)
    for t in range(31, 40):
        Wx = c.vec()
        Wy = c.add32(Wx, msb) if t in (31, 38) else Wx
        Kt = const32(K[t])
        for A, E, W in ((Ax, Ex, Wx), (Ay, Ey, Wy)):
            t1 = c.add32(c.add32(c.add32(A[t-4], E[t-4]), c.add32(S1v(E[t-1]), chv(E[t-1], E[t-2], E[t-3]))), c.add32(Kt, W))
            c.eqv(E[t], t1)
            c.eqv(c.add32(A[t], A[t-4]), c.add32(E[t], c.add32(S0v(A[t-1]), majv(A[t-1], A[t-2], A[t-3]))))
    fn = "/tmp/w121d_lc_31_39.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=10", fn], capture_output=True, text=True)
    st = "SAT!!" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    print(f"=== [LOCAL COLLISION CHECK steps 31..39 for ΔW[31]=ΔW[38]=0x80000000]: {st} ({time.time()-t0:.2f}s) ===", flush=True)

if __name__ == "__main__":
    check_step31_39_lc_for_q18_31()
    print("\n=== [SHA256-r40 LEADING-ZERO PREFIX L x QUIET-ZONE CENSUS (q18_31, q17_30, q19_31, q18_30)] ===", flush=True)
    tasks = []
    for (qs, qe, mn) in [(18, 31, 2), (18, 31, 6), (17, 30, 4), (17, 30, 6), (19, 31, 4), (18, 30, 6)]:
        for L in [1, 2, 3, 4, 5, 6, 7]:
            tasks.append((f"L{L}_q{qs}_{qe}_n{mn}", L, qs, qe, mn, 12))
    with ProcessPoolExecutor(max_workers=42) as ex:
        for res in ex.map(test_r40_prefix_and_tail_schedule, tasks):
            tag, L, qs, qe, mn, st, dt, nz_t, nz_h = res
            if st != "TO":
                print(f"  [{tag:18s}] {st:6s} ({dt:5.2f}s)" + (f" tail={nz_t} head_nz={nz_h}" if nz_t else ""), flush=True)
