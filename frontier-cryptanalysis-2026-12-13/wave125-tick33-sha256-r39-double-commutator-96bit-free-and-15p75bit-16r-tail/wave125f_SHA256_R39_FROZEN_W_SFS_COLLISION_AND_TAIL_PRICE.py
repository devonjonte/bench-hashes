import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave125e_SHA256_R39_LIVE_CONCRETE_39ROUND_SFS_COLLISION import S0, S1, ch, maj, sha256_compress_n

def add_sha256_steps_const_kw(c, kw1, kw2, t_start, t_end, zero_in=True, zero_out=True):
    # Fold K[t] + W[t] into a SINGLE 32-bit constant -> eliminates 2 full 32-bit adders per step per branch!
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
        for A, E, kw in ((Ax, Ex, kw1[t]), (Ay, Ey, kw2[t])):
            t1 = c.add32(c.add32(A[t-4], E[t-4]), c.add32(c.add32(S1v(E[t-1]), chv(E[t-1], E[t-2], E[t-3])), const32(kw)))
            c.eqv(E[t], t1)
            c.eqv(c.add32(A[t], A[t-4]), c.add32(E[t], c.add32(S0v(A[t-1]), majv(A[t-1], A[t-2], A[t-3]))))
    return Ax, Ay, Ex, Ey

def solve_frozen_w_39r_sfs(args):
    # Wait: with W1[0..15], W2[0..15] FIXED, Steps 8..26 has 19 steps & ONLY 256 state vars (A[4..7], E[4..7])!
    # Also test Steps 15..26 (12 steps!) and Steps 12..26 (15 steps!) first to see the exact SAT/speed scaling!
    tag, b, m1, m2, t_start, aq_start, lock_e21_22, seed, tmax = args
    w1 = list(m1); w2 = list(m2)
    for i in range(16, 39):
        w1.append((s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32)
        w2.append((s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32)
    assert all(w1[i] == w2[i] for i in list(range(8)) + list(range(27, 39)))
    kw1 = {t: (K256[t] + w1[t]) & M32 for t in range(39)}
    kw2 = {t: (K256[t] + w2[t]) & M32 for t in range(39)}
    c = CNF()
    Ax, Ay, Ex, Ey = add_sha256_steps_const_kw(c, kw1, kw2, t_start, 26, zero_in=(t_start==8), zero_out=True)
    for i in range(aq_start, 27): c.eqv(Ax[i], Ay[i])
    if lock_e21_22:
        c.eqv(Ex[21], Ey[21])
        dv = c.vec()
        d26 = (w2[26] - w1[26]) & M32 # = ±2^b; ΔE[22] must equal -ΔW[26]!!
        e22 = (-d26) & M32
        for j in range(32): c.fix(dv[j], (e22 >> j) & 1)
        c.eqv(Ey[22], c.add32(Ex[22], dv))
    fn = f"/tmp/w125f_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        dA = [(i, naf_w((rd(Ay[i])-rd(Ax[i]))&M32), f"0x{(rd(Ay[i])-rd(Ax[i]))&M32:08x}") for i in range(t_start, 27) if rd(Ax[i])!=rd(Ay[i])]
        dE = [(i, naf_w((rd(Ey[i])-rd(Ex[i]))&M32), f"0x{(rd(Ey[i])-rd(Ex[i]))&M32:08x}") for i in range(t_start, 27) if rd(Ex[i])!=rd(Ey[i])]
        cv0 = None; h1 = None
        if t_start == 8:
            A = {i: rd(Ax[i]) for i in range(4, 8)}; E = {i: rd(Ex[i]) for i in range(4, 8)}
            for t in range(7, -1, -1):
                t2 = (S0(A[t-1]) + maj(A[t-1], A[t-2], A[t-3])) & M32
                t1 = (A[t] - t2) & M32
                A[t-4] = (E[t] - t1) & M32
                E[t-4] = (t1 - S1(E[t-1]) - ch(E[t-1], E[t-2], E[t-3]) - K256[t] - m1[t]) & M32
            cv0 = [A[-1], A[-2], A[-3], A[-4], E[-1], E[-2], E[-3], E[-4]]
            h1 = sha256_compress_n(cv0, m1, 39); h2 = sha256_compress_n(cv0, m2, 39)
            assert h1 == h2 and m1 != m2
        return (tag, "SAT!!", dt, cv0, h1, dA, dE)
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None)

if __name__ == "__main__":
    print("=== WAVE 125F: FROZEN-W SHA256-r39 (b=29, 30, 31) SFS COLLISION & EXACT STEP-SPAN SCALING ===", flush=True)
    r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
    by_b = {h["b"]: (h["m1"], h["m2"]) for h in r39_fam}
    tasks = []
    # First test t_start = 15, 13, 11, 8 for b=31, 30, 29 (plus 8 parallel seeds on b=31 t_start=8!)
    for b in (31, 30, 29):
        m1, m2 = by_b[b]
        for ts in (15, 13, 11):
            tasks.append((f"b{b}_ts{ts}", b, m1, m2, ts, 19, True, 1, 20))
    for sd in range(1, 9):
        m1, m2 = by_b[31]
        tasks.append((f"b31_ts8_s{sd}", 31, m1, m2, 8, 19, True, sd, 35))
    for sd in range(1, 5):
        m1, m2 = by_b[29]
        tasks.append((f"b29_ts8_s{sd}", 29, m1, m2, 8, 19, True, sd, 35))
    hits = []
    with ProcessPoolExecutor(max_workers=21) as ex:
        for res in ex.map(solve_frozen_w_39r_sfs, tasks):
            tag, st, dt, cv0, h1, dA, dE = res
            print(f"  [{tag:14s}] {st:6s} ({dt:5.2f}s)" + (f" | len(dA)={len(dA)} len(dE)={len(dE)}" + (f" | 39R SFS COLLISION!! H39={[f'{x:08x}' for x in h1[:3]]}..." if h1 else "") if st=="SAT!!" else ""), flush=True)
            if st == "SAT!!":
                hits.append({"tag": tag, "cv0": cv0, "h39": h1, "dA": dA, "dE": dE})
    json.dump(hits, open("/home/devon/overnight_bt/wave125f_SHA256_R39_FROZEN_W_HITS.json", "w"), indent=2)
