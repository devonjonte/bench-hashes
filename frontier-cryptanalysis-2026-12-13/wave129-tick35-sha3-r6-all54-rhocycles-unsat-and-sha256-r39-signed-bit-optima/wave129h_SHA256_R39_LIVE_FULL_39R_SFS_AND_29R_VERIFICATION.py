import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import lift_concrete, parse_sd, constrain_concrete_pair_to_sd, add_const_vec, ror_v

def ror32(x, r): return ((x >> r) | (x << (32 - r))) & M32
def S0(x): return ror32(x, 2) ^ ror32(x, 13) ^ ror32(x, 22)
def S1(x): return ror32(x, 6) ^ ror32(x, 11) ^ ror32(x, 25)

def verify_full_39r_sfs(A4_7, E4_7, W1_16, W2_16):
    """Verify full 39-round SFS collision (invert Steps 7..0 to get exact 8-word chaining value H0, then run ALL 39 rounds!)."""
    w1, w2 = list(W1_16), list(W2_16)
    for i in range(16, 39):
        w1.append((s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32)
        w2.append((s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32)
    assert W1_16 != W2_16, "Trivial M1==M2!"
    # Invert steps 7 down to 0 (identical for W1 and W2 since W1[0..7]==W2[0..7]!)
    assert w1[:8] == w2[:8]
    A = {4+k: A4_7[k] for k in range(4)}
    E = {4+k: E4_7[k] for k in range(4)}
    for t in range(7, -1, -1):
        # A[t] = T1 + S0(A[t-1]) + Maj(A[t-1], A[t-2], A[t-3])  -> T1 = A[t] - S0 - Maj!
        # Wait: we need A[t-1..t-3] to invert t! Wait: A[4..7] already knows A[4,5,6] for t=7 -> needs A[3]!
        # No: SHA-256 forward: (a,b,c,d,e,f,g,h) -> (T1+T2, a, b, c, d+T1, e, f, g)!
        # So to invert step t from (a'=A[t], b'=A[t-1], c'=A[t-2], d'=A[t-3], e'=E[t], f'=E[t-1], g'=E[t-2], h'=E[t-3]):
        # a=b'=A[t-1], b=c'=A[t-2], c=d'=A[t-3], e=f'=E[t-1], f=g'=E[t-2], g=h'=E[t-3];
        # T2 = S0(a) + Maj(a,b,c); T1 = a' - T2; d = e' - T1 (= A[t-4]); h = T1 - S1(e) - Ch(e,f,g) - K[t] - W[t] (= E[t-4])!
        a, b, c = A[t-1], A[t-2], A[t-3]
        e, f, g = E[t-1], E[t-2], E[t-3]
        t2 = (S0(a) + ((a&b)^(a&c)^(b&c))) & M32
        t1 = (A[t] - t2) & M32
        A[t-4] = (E[t] - t1) & M32
        E[t-4] = (t1 - S1(e) - ((e&f)^((~e&M32)&g)) - K256[t] - w1[t]) & M32
    H0 = [A[-1], A[-2], A[-3], A[-4], E[-1], E[-2], E[-3], E[-4]]
    def sha256_39(iv, W):
        a,b,c,d,e,f,g,h = iv
        for t in range(39):
            t1 = (h + S1(e) + ((e&f)^((~e&M32)&g)) + K256[t] + W[t]) & M32
            t2 = (S0(a) + ((a&b)^(a&c)^(b&c))) & M32
            h,g,f,e,d,c,b,a = g,f,e,(d+t1)&M32,c,b,a,(t1+t2)&M32
        return [(iv[i]+s)&M32 for i,s in enumerate((a,b,c,d,e,f,g,h))]
    H1 = sha256_39(H0, w1); H2 = sha256_39(H0, w2)
    assert H1 == H2, f"Mismatch! H1={H1}, H2={H2}"
    return H0, H1

def solve_39r_sfs_guided(args):
    """Full 39-round SFS collision solver (Steps 8..26 with zero_in & zero_out) with targeted partial locks!"""
    tag, char_rows, m1_0, m2_0, lock_A_steps, lock_E_steps, mode, seed, tmax = args
    w1, w2 = list(m1_0), list(m2_0)
    for i in range(16, 39):
        w1.append((s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32)
        w2.append((s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32)
    c = CNF()
    Ax = {i: c.vec(32) for i in range(4, 27)}
    Ay = {i: c.vec(32) for i in range(4, 27)}
    Ex = {i: c.vec(32) for i in range(4, 27)}
    Ey = {i: c.vec(32) for i in range(4, 27)}
    def ch_v(x, y, z):
        out = c.vec(32)
        for j in range(32):
            a, b, d, o = x[j], y[j], z[j], out[j]
            c.cl.extend([[-a,-b,o],[-a,b,-o],[a,-d,o],[a,d,-o]])
        return out
    def maj_v(x, y, z):
        out = c.vec(32)
        for j in range(32):
            a, b, d, o = x[j], y[j], z[j], out[j]
            c.cl.extend([[-a,-b,o],[-a,-d,o],[-b,-d,o],[a,b,-o],[a,d,-o],[b,d,-o]])
        return out
    def xor3_v(a, b, d): return [c.xor2(c.xor2(a[j], b[j]), d[j]) for j in range(32)]
    def s0_v(x):
        z = c.new(); c.cl.append([-z])
        return xor3_v(ror_v(x, 7), ror_v(x, 18), [x[j+3] if j+3<32 else z for j in range(32)])
    def s1_v(x):
        z = c.new(); c.cl.append([-z])
        return xor3_v(ror_v(x, 17), ror_v(x, 19), [x[j+10] if j+10<32 else z for j in range(32)])

    Wx = {}; Wy = {}
    if mode == "full_sched":
        for i in range(16):
            Wx[i] = c.vec(32)
            dw = (w2[i] - w1[i]) & M32
            Wy[i] = Wx[i] if dw == 0 else add_const_vec(c, Wx[i], dw)
        for i in range(16, 39):
            Wx[i] = c.add32(c.add32(c.add32(s1_v(Wx[i-2]), Wx[i-7]), s0_v(Wx[i-15])), Wx[i-16])
            Wy[i] = c.add32(c.add32(c.add32(s1_v(Wy[i-2]), Wy[i-7]), s0_v(Wy[i-15])), Wy[i-16])
            dw = (w2[i] - w1[i]) & M32
            if dw == 0: c.eqv(Wx[i], Wy[i])
            else: c.eqv(Wy[i], add_const_vec(c, Wx[i], dw))
    elif mode == "frozen":
        for t in range(8, 27):
            Wx[t] = c.vec(32); Wy[t] = c.vec(32)
            for j in range(32):
                c.cl.append([Wx[t][j] if ((w1[t]>>j)&1) else -Wx[t][j]])
                c.cl.append([Wy[t][j] if ((w2[t]>>j)&1) else -Wy[t][j]])
    for t in range(8, 27):
        for A, E, W in ((Ax, Ex, Wx), (Ay, Ey, Wy)):
            S1v = xor3_v(ror_v(E[t-1],6), ror_v(E[t-1],11), ror_v(E[t-1],25))
            CHv = ch_v(E[t-1], E[t-2], E[t-3])
            T1v = c.add32(c.add32(c.add32(E[t-4], S1v), CHv), add_const_vec(c, W[t], K256[t]))
            c.eqv(E[t], c.add32(A[t-4], T1v))
            S0v = xor3_v(ror_v(A[t-1],2), ror_v(A[t-1],13), ror_v(A[t-1],22))
            MJv = maj_v(A[t-1], A[t-2], A[t-3])
            c.eqv(A[t], c.add32(c.add32(T1v, S0v), MJv))
    for i in range(4, 8): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    for i in range(23, 27): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])

    row_map = {t: (sa, se) for t, _, _, _, sa, se, _ in char_rows}
    for t in lock_A_steps: constrain_concrete_pair_to_sd(c, Ax[t], Ay[t], parse_sd(row_map[t][0]))
    for t in lock_E_steps: constrain_concrete_pair_to_sd(c, Ex[t], Ey[t], parse_sd(row_map[t][1]))

    fn = f"/tmp/w129h_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<j) for j,x in enumerate(V))
        A4_7 = [rd(Ax[i]) for i in range(4, 8)]
        E4_7 = [rd(Ex[i]) for i in range(4, 8)]
        W1 = [rd(Wx[i]) for i in range(16)] if mode=="full_sched" else list(m1_0)
        W2 = [rd(Wy[i]) for i in range(16)] if mode=="full_sched" else list(m2_0)
        H0, H1 = verify_full_39r_sfs(A4_7, E4_7, W1, W2)
        return (tag, st, dt, {"H0": [hex(x) for x in H0], "H39": [hex(x) for x in H1], "M1": [hex(x) for x in W1], "M2": [hex(x) for x in W2]})
    return (tag, st, dt, None)

if __name__ == "__main__":
    r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
    m1_31, m2_31 = next((h["m1"], h["m2"]) for h in r39_fam if h["b"] == 31)
    d = json.load(open("/home/devon/overnight_bt/wave129d_SHA256_R39_GLOBAL_MIN_TAIL_RESULTS.json"))
    r_b31_18 = d["b31_w16_18"]["rows"]
    r_b31_25 = d["b31_w15_26"]["rows"]

    print("=== WAVE 129H: FULL 39-ROUND SHA-256 SFS COLLISION HUNT (lock A[18..22]/E[21..22] & step-by-step front diagnostic!) ===", flush=True)
    # Also test which exact steps [8..t_hi] of r_b31_18 / r_b31_25 are concretely realizable!
    tasks = [
        ("sfs_A18_22_E21_22_s1", r_b31_18, m1_31, m2_31, [18,19,20,21,22], [21,22], "full_sched", 1, 50),
        ("sfs_A18_22_E21_22_s2", r_b31_18, m1_31, m2_31, [18,19,20,21,22], [21,22], "full_sched", 2, 50),
        ("sfs_A17_22_E21_22_s1", r_b31_18, m1_31, m2_31, [17,18,19,20,21,22], [21,22], "full_sched", 1, 50),
        ("sfs_A16_22_E18_22_s1", r_b31_18, m1_31, m2_31, [16,17,18,19,20,21,22], [18,19,20,21,22], "full_sched", 1, 50),
        ("sfs_A15_22_E18_22_s1", r_b31_25, m1_31, m2_31, [15,16,17,18,19,20,21,22], [18,19,20,21,22], "full_sched", 1, 50),
        ("sfs_froz_A18_22_E21",  r_b31_18, m1_31, m2_31, [18,19,20,21,22], [21,22], "frozen", 1, 50),
        ("sfs_froz_A17_22_E21",  r_b31_18, m1_31, m2_31, [17,18,19,20,21,22], [21,22], "frozen", 1, 50),
        ("sfs_froz_A18_22_E18",  r_b31_18, m1_31, m2_31, [18,19,20,21,22], [18,19,20,21,22], "frozen", 1, 50),
        # Also test LOCKING A[10]=0, A[11]=0 (from Wave 127D!) + A[18..22], E[21..22]!
        ("sfs_b31_18_allA14_22", r_b31_18, m1_31, m2_31, list(range(14,23)), [16,18,21,22], "full_sched", 1, 50),
        ("sfs_b31_25_allA15_22", r_b31_25, m1_31, m2_31, list(range(15,23)), [15,18,21,22], "full_sched", 1, 50),
    ]
    res = {}
    with ProcessPoolExecutor(max_workers=10) as ex:
        for tag, st, dt, wit in ex.map(solve_39r_sfs_guided, tasks):
            print(f"  [{tag:22s}] {st:6s} ({dt:5.2f}s)" + (f" *** LIVE 39R SFS COLLISION!! H39={wit['H39'][:2]} ***" if wit else ""), flush=True)
            res[tag] = {"status": st, "dt": round(dt,3), "wit": wit}
    json.dump(res, open("/home/devon/overnight_bt/wave129h_RESULTS.json", "w"), indent=2)
