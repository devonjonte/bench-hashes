import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave125e_SHA256_R39_LIVE_CONCRETE_39ROUND_SFS_COLLISION import S0, S1, ch, maj, sha256_compress_n

r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
by_b = {h["b"]: (h["m1"], h["m2"]) for h in r39_fam}

def exp39(m):
    w = list(m)
    for i in range(16, 39): w.append((s1(w[i-2])+w[i-7]+s0(w[i-15])+w[i-16])&M32)
    return w

# Check exact step-by-step SAT feasibility for b=31 with our 96-bit FREE (W[13], W[14], W[15]) + FREE (W[8], W[10])!
# Wait: FIRST verify how many bits of W[8] and W[10] are free while keeping Δs0(W[8]) and Δs0(W[10]) exact!
# On b=31: W1[8] ^ W2[8] = 0x80000000 => s0(W2[8]) = s0(W1[8]) ^ 0x11002000.
# For s0(W2[8]) - s0(W1[8]) to equal a FIXED modular diff (0x0f002000 = +2^28 - 2^24 + 2^13, matching -ΔW[9] = +0x0f002000!!),
# we ONLY need bits (28, 24, 13) of s0(W1[8]) to equal (0, 1, 0) — literally 3 LINEAR GF(2) EQUATIONS on W1[8]!!
# Same for W1[10] (ONLY 3 LINEAR GF(2) EQUATIONS on W1[10], plus 3 linear eqs on s1(W1[10]) = 3 more = 6 linear eqs -> 26 FREE BITS!!)!
# Wait: W[8] enters W[23] & W[24] (and W[10] enters W[17], W[25], W[26]) -> we can keep W[16..27] FIXED? No: if W[8] changes,
# W[23] = s1(W[21]) + W[16] + s0(W[8]) + W[7] -> COMPENSATE W[7] SO W[23] STAYS CONSTANT!
# And W[24] = s1(W[22]) + W[17] + s0(W[9]) + W[8] -> shifts W[24] by ΔW[8], which still preserves ΔW[24] whenever carries don't flip!
# EVEN SIMPLER: Start with ONLY our 100%-PROVED 96-bit FREE (W[13], W[14], W[15]) (ZERO carries change anywhere!)
# and test Steps 8..22 (ONLY 15 STEPS!!) targeting our EXACT NAF=6 Step-22 state
# (ΔA[18]=0x80000000, ΔA[19..22]=0, ΔE[18]=0, ΔE[19]=-0x40, ΔE[20]=+0x06020000, ΔE[21]=0, ΔE[22]=0x80000000) —
# AND ALSO test Steps 8..18 (ONLY 11 STEPS!!), 8..19 (12 STEPS!!), 8..20 (13 STEPS!!), 8..21 (14 STEPS!!), 8..22 (15 STEPS!!),
# AND 8..26 (FULL 39-ROUND SFS COLLISION!!) with BOTH locked NAF=6 tail AND slightly relaxed tail!
def solve_b31_prefix_to_naf6(args):
    tag, t_end, lock_e18_22, allow_free_w8_w10, seed, tmax = args
    m1_0, m2_0 = by_b[31]
    w1_0, w2_0 = exp39(m1_0), exp39(m2_0)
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
            o = c.new(); c.add(-x,-y,o); c.add(-x,y,-o); c.add(x,-z,o); c.add(x,z,-o); out.append(o)
        return out
    def majv(X, Y, Z): return [c.maj3(x, y, z) for x, y, z in zip(X, Y, Z)]
    def const32(val):
        v = c.vec()
        for i in range(32): c.fix(v[i], (val>>i)&1)
        return v

    # Free words W[13], W[14], W[15] (100% exact invariance via W[0..6] back-compensation!)
    Wfree1 = {13: c.vec(), 14: c.vec(), 15: c.vec()}
    Wfree2 = dict(Wfree1)
    if allow_free_w8_w10:
        # Also test allowing W[8] & W[10] free (with exact ΔW[8]=ΔW[10]=0x80000000!) to measure speedup!
        for idx in (8, 10):
            v1 = c.vec(); v2 = list(v1); v2[31] = -v1[31] # XOR 0x80000000!
            Wfree1[idx] = v1; Wfree2[idx] = v2

    Ax = {i: c.vec() for i in range(4, t_end+1)}; Ay = {i: c.vec() for i in range(4, t_end+1)}
    Ex = {i: c.vec() for i in range(4, t_end+1)}; Ey = {i: c.vec() for i in range(4, t_end+1)}
    for i in range(4, 8): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    # Lock exact NAF=6 tail from Step 18 up to t_end!!
    if 18 <= t_end:
        c.eqv(Ay[18], c.add32(Ax[18], const32(0x80000000)))
        if lock_e18_22: c.eqv(Ex[18], Ey[18])
    for i in range(19, min(t_end+1, 27)): c.eqv(Ax[i], Ay[i])
    if lock_e18_22:
        if 19 <= t_end: c.eqv(Ey[19], c.add32(Ex[19], const32(0xffffffc0)))
        if 20 <= t_end: c.eqv(Ey[20], c.add32(Ex[20], const32(0x06020000)))
        if 21 <= t_end: c.eqv(Ex[21], Ey[21])
        if 22 <= t_end: c.eqv(Ey[22], c.add32(Ex[22], const32(0x80000000)))
    if t_end == 26:
        for i in range(23, 27): c.eqv(Ex[i], Ey[i])

    for t in range(8, t_end+1):
        for A, E, w0, Wf in ((Ax, Ex, w1_0, Wfree1), (Ay, Ey, w2_0, Wfree2)):
            kw = Wf[t] if t in Wf else const32((K256[t] + w0[t]) & M32)
            t1 = c.add32(c.add32(A[t-4], E[t-4]), c.add32(c.add32(S1v(E[t-1]), chv(E[t-1], E[t-2], E[t-3])), kw))
            c.eqv(E[t], t1)
            c.eqv(c.add32(A[t], A[t-4]), c.add32(E[t], c.add32(S0v(A[t-1]), majv(A[t-1], A[t-2], A[t-3]))))
    fn = f"/tmp/w127a_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        dA = [(i, naf_w((rd(Ay[i])-rd(Ax[i]))&M32), f"0x{(rd(Ay[i])-rd(Ax[i]))&M32:08x}") for i in range(8, t_end+1) if rd(Ax[i])!=rd(Ay[i])]
        dE = [(i, naf_w((rd(Ey[i])-rd(Ex[i]))&M32), f"0x{(rd(Ey[i])-rd(Ex[i]))&M32:08x}") for i in range(8, t_end+1) if rd(Ex[i])!=rd(Ey[i])]
        m1 = list(m1_0); m2 = list(m2_0)
        for idx in (13, 14, 15):
            v = (rd(Wfree1[idx]) - K256[idx]) & M32; m1[idx] = v; m2[idx] = v
        # Back-compensate W[6..0]!
        m1[6] = (w1_0[22] - s1(w1_0[20]) - m1[15] - s0(m1[7])) & M32; m2[6] = m1[6]
        m1[5] = (w1_0[21] - s1(w1_0[19]) - m1[14] - s0(m1[6])) & M32; m2[5] = m1[5]
        m1[4] = (w1_0[20] - s1(w1_0[18]) - m1[13] - s0(m1[5])) & M32; m2[4] = m1[4]
        m1[3] = (w1_0[19] - s1(w1_0[17]) - m1[12] - s0(m1[4])) & M32; m2[3] = m1[3]
        m1[2] = (w1_0[18] - s1(w1_0[16]) - m1[11] - s0(m1[3])) & M32; m2[2] = m1[2]
        m1[1] = (w1_0[17] - s1(m1[15])   - m1[10] - s0(m1[2])) & M32; m2[1] = m1[1]
        m1[0] = (w1_0[16] - s1(m1[14])   - m1[9]  - s0(m1[1])) & M32; m2[0] = m1[0]
        cv0 = None; h39 = None
        if not allow_free_w8_w10:
            A = {i: rd(Ax[i]) for i in range(4, 8)}; E = {i: rd(Ex[i]) for i in range(4, 8)}
            for t in range(7, -1, -1):
                t2 = (S0(A[t-1]) + maj(A[t-1], A[t-2], A[t-3])) & M32
                t1 = (A[t] - t2) & M32
                A[t-4] = (E[t] - t1) & M32
                E[t-4] = (t1 - S1(E[t-1]) - ch(E[t-1], E[t-2], E[t-3]) - K256[t] - m1[t]) & M32
            cv0 = [A[-1], A[-2], A[-3], A[-4], E[-1], E[-2], E[-3], E[-4]]
            if t_end == 26:
                h1 = sha256_compress_n(cv0, m1, 39); h2 = sha256_compress_n(cv0, m2, 39)
                assert h1 == h2 and m1 != m2; h39 = h1
        return (tag, "SAT!!", dt, cv0, m1, m2, h39, dA, dE)
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None, None, None)

if __name__ == "__main__":
    print("=== WAVE 127A: SHA256-r39 b=31 STEP-BY-STEP FRONT BRIDGE (8..18 -> 8..22 -> 8..26 = FULL 39R SFS COLLISION!!) ===", flush=True)
    tasks = [
        ("t18_lock",    18, True,  False, 1, 20),
        ("t19_lock",    19, True,  False, 1, 20),
        ("t20_lock",    20, True,  False, 1, 25),
        ("t21_lock",    21, True,  False, 1, 25),
        ("t22_lock_s1", 22, True,  False, 1, 30),
        ("t22_lock_s2", 22, True,  False, 2, 30),
        ("t22_lock_s3", 22, True,  False, 3, 30),
        ("t26_lock_s1", 26, True,  False, 1, 35),
        ("t26_lock_s2", 26, True,  False, 2, 35),
        ("t26_lock_s3", 26, True,  False, 3, 35),
        ("t26_lock_s4", 26, True,  False, 4, 35),
        ("t20_free810", 20, True,  True,  1, 25),
        ("t22_free810", 22, True,  True,  1, 30),
        ("t26_free810", 26, True,  True,  1, 35),
    ]
    hits = []
    with ProcessPoolExecutor(max_workers=14) as ex:
        for res in ex.map(solve_b31_prefix_to_naf6, tasks):
            tag, st, dt, cv0, m1, m2, h39, dA, dE = res
            print(f"  [{tag:14s}] {st:6s} ({dt:5.2f}s)" + (f" | len(dA)={len(dA)} len(dE)={len(dE)}" + (f" | LIVE 39R COLLISION!! H39={[f'{x:08x}' for x in h39[:3]]}..." if h39 else "") if st=="SAT!!" else ""), flush=True)
            if st == "SAT!!":
                hits.append({"tag": tag, "cv0": cv0, "m1": m1, "m2": m2, "h39": h39, "dA": dA, "dE": dE})
    json.dump(hits, open("/home/devon/overnight_bt/wave127a_RESULTS.json", "w"), indent=2)
