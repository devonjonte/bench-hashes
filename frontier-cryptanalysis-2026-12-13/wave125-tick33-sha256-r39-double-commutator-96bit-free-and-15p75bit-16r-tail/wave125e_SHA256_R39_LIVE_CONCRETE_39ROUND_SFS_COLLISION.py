import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave125a_SHA256_R40_JOINT_TAIL_LC_AND_R39_32SHIFT_SWEEP import add_sha256_steps

def ror32(x, r): return ((x>>r)|(x<<(32-r)))&M32
def S0(x): return ror32(x,2)^ror32(x,13)^ror32(x,22)
def S1(x): return ror32(x,6)^ror32(x,11)^ror32(x,25)
def ch(x,y,z): return (x&y)^((~x&M32)&z)
def maj(x,y,z): return (x&y)^(x&z)^(y&z)

def sha256_compress_n(cv, msg16, nr):
    W = list(msg16)
    for i in range(16, nr): W.append((s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16])&M32)
    a,b,c,d,e,f,g,h = cv
    for t in range(nr):
        t1 = (h + S1(e) + ch(e,f,g) + K256[t] + W[t]) & M32
        t2 = (S0(a) + maj(a,b,c)) & M32
        h,g,f,e,d,c,b,a = g,f,e,(d+t1)&M32,c,b,a,(t1+t2)&M32
    return [(cv[i]+x)&M32 for i,x in enumerate([a,b,c,d,e,f,g,h])]

def solve_39r_sfs(args):
    # Solve FULL 19-step concrete SHA-256 Steps 8..26 (ΔA[4..7]=ΔE[4..7]=0 -> ΔA[23..26]=ΔE[23..26]=0)
    # coupled to the EXACT 39-round message schedule W[0..38] (W[0..7]==0, W[27..38]==0)!!
    # Guide Kissat with the exact b=31 / b=30 / b=29 sparse tail skeleton we just discovered in wave125d!!
    tag, b, fixed_msg_diffs, lock_tail, tmax = args
    R = 39; c = CNF()
    def const32(val):
        v = c.vec()
        for i in range(32): c.fix(v[i], (val>>i)&1)
        return v
    W1 = [c.vec() for _ in range(R)]; W2 = [c.vec() for _ in range(R)]
    for i in range(16, R):
        c.eqv(W1[i], c.add32(c.add32(c.s1v(W1[i-2]), W1[i-7]), c.add32(c.s0v(W1[i-15]), W1[i-16])))
        c.eqv(W2[i], c.add32(c.add32(c.s1v(W2[i-2]), W2[i-7]), c.add32(c.s0v(W2[i-15]), W2[i-16])))
    # Fix W1[i], W2[i] differences on ALL 39 words:
    #   Either fix exact concrete XOR mask (free W1[0..15]!), OR fix exact modular diffs from wave125b!
    x = 1 << b
    if fixed_msg_diffs == "xor":
        xm = {8: x, 9: s0(x), 10: x, 11: s1(s0(x)), 12: s1(x), 16: s0(x), 17: x, 24: s0(s0(x)), 26: x}
        for i in range(R):
            m = xm.get(i, 0)
            for j in range(32):
                if (m >> j) & 1: c.add(W1[i][j], W2[i][j]); c.add(-W1[i][j], -W2[i][j])
                else: c.add(-W1[i][j], W2[i][j]); c.add(W1[i][j], -W2[i][j])
    else:
        for i in range(R):
            dv = fixed_msg_diffs.get(i, 0)
            if dv == 0: c.eqv(W1[i], W2[i])
            else: c.eqv(W2[i], c.add32(W1[i], const32(dv)))

    # Add SHA-256 Steps 8..26 (zero entering Step 8, zero leaving Step 26 -> automatic ZERO on 0..7 AND 27..38!!)
    Ax, Ay, Ex, Ey = add_sha256_steps(c, W1, W2, 8, 26, zero_in=True, zero_out=True)
    # Lock the wave125d sparse tail skeleton (A[19..26]==0, E[21]==0, E[22]==±2^b, A[17..18]==±2^b)!!
    for i in range(19, 27): c.eqv(Ax[i], Ay[i])
    if lock_tail == "full":
        c.eqv(Ex[18], Ey[18])
        c.eqv(Ex[21], Ey[21])
        c.eqv(Ey[22], c.add32(Ex[22], const32(x)))
        c.eqv(Ay[18], c.add32(Ax[18], const32(x)))
    elif lock_tail == "light":
        c.eqv(Ex[21], Ey[21])
        c.eqv(Ey[22], c.add32(Ex[22], const32(x)))
    # Notice: Steps 0..7 are completely free (W1[0..7]==W2[0..7]!) — we just invert Steps 7 down to 0 to recover CV_0!
    fn = f"/tmp/w125e_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        m1 = [rd(W1[i]) for i in range(16)]; m2 = [rd(W2[i]) for i in range(16)]
        # Invert Steps 7 down to 0 cleanly to get the EXACT initial chaining value CV0!!
        # At Step t, state entering t is (A[t-1], A[t-2], A[t-3], A[t-4], E[t-1], E[t-2], E[t-3], E[t-4])!
        # We have A[4..7], E[4..7] (state leaving Step 7 = entering Step 8!). Invert 8 steps!
        A = {i: rd(Ax[i]) for i in range(4, 8)}; E = {i: rd(Ex[i]) for i in range(4, 8)}
        for t in range(7, -1, -1):
            # A[t] = T1 + T2, E[t] = A[t-4] + T1 => T1 = A[t] - T2, A[t-4] = E[t] - T1, E[t-4] = T1 - S1(E[t-1]) - ch - K[t] - W[t]!
            # Wait: we need A[t-1], A[t-2], A[t-3] (which are ALREADY known!), and solve A[t-4] and E[t-4]!
            t2 = (S0(A[t-1]) + maj(A[t-1], A[t-2], A[t-3])) & M32
            t1 = (A[t] - t2) & M32
            A[t-4] = (E[t] - t1) & M32
            E[t-4] = (t1 - S1(E[t-1]) - ch(E[t-1], E[t-2], E[t-3]) - K256[t] - m1[t]) & M32
        cv0 = [A[-1], A[-2], A[-3], A[-4], E[-1], E[-2], E[-3], E[-4]]
        # INDEPENDENTLY VERIFY FULL 39-ROUND SHA-256 COLLISION!!
        h1 = sha256_compress_n(cv0, m1, 39)
        h2 = sha256_compress_n(cv0, m2, 39)
        assert m1 != m2 and h1 == h2, f"COLLISION CHECK FAILED: {h1} vs {h2}"
        dA = [(i, naf_w((rd(Ay[i])-rd(Ax[i]))&M32), f"0x{(rd(Ay[i])-rd(Ax[i]))&M32:08x}") for i in range(8, 27) if rd(Ax[i])!=rd(Ay[i])]
        dE = [(i, naf_w((rd(Ey[i])-rd(Ex[i]))&M32), f"0x{(rd(Ey[i])-rd(Ex[i]))&M32:08x}") for i in range(8, 27) if rd(Ex[i])!=rd(Ey[i])]
        return (tag, "COLLISION!!", dt, cv0, m1, m2, h1, dA, dE)
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None, None, None)

if __name__ == "__main__":
    print("=== WAVE 125E: LIVE CONCRETE 39-ROUND (60.9%!!) SHA-256 SEMI-FREE-START FULL 256-BIT COLLISION HUNT ===", flush=True)
    r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
    by_b = {h["b"]: {i: int(hx, 16) for i, _, hx in h["nz"]} for h in r39_fam}
    tasks = [
        ("b31_xor_full",   31, "xor",    "full",  40),
        ("b31_xor_light",  31, "xor",    "light", 40),
        ("b31_xor_aq19",   31, "xor",    "aq19",  40),
        ("b31_mod_full",   31, by_b[31], "full",  40),
        ("b31_mod_light",  31, by_b[31], "light", 40),
        ("b30_xor_light",  30, "xor",    "light", 40),
        ("b30_mod_light",  30, by_b[30], "light", 40),
        ("b29_xor_light",  29, "xor",    "light", 40),
        ("b29_mod_light",  29, by_b[29], "light", 40),
        ("b29_mod_aq19",   29, by_b[29], "aq19",  40),
    ]
    hits = []
    with ProcessPoolExecutor(max_workers=10) as ex:
        for res in ex.map(solve_39r_sfs, tasks):
            tag, st, dt, cv0, m1, m2, h1, dA, dE = res
            print(f"  [{tag:16s}] {st:11s} ({dt:5.2f}s)" + (f" | H39={[f'{x:08x}' for x in h1[:3]]}..." if st=="COLLISION!!" else ""), flush=True)
            if st == "COLLISION!!":
                print(f"    CV0 = {[f'0x{x:08x}' for x in cv0]}")
                print(f"    dA  = {dA}")
                print(f"    dE  = {dE}")
                hits.append({"tag": tag, "cv0": cv0, "m1": m1, "m2": m2, "h39": h1, "dA": dA, "dE": dE})
    json.dump(hits, open("/home/devon/overnight_bt/wave125e_SHA256_R39_SFS_COLLISIONS.json", "w"), indent=2)
