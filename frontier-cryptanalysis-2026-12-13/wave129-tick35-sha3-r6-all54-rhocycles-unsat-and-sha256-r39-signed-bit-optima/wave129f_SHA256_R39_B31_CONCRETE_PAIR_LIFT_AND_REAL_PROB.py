import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave125f_SHA256_R39_FROZEN_W_SFS_COLLISION_AND_TAIL_PRICE import add_sha256_steps_const_kw
from wave129d_SHA256_R39_B31_EXACT_GLOBAL_MIN_TAIL15_AND_TAIL16 import solve_window_opt

def parse_sd(s): return [1 if ch=='+' else (-1 if ch=='-' else 0) for ch in reversed(s)]

def constrain_concrete_pair_to_sd(c, Vx, Vy, sd):
    for j, d in enumerate(sd):
        if d == 0:
            c.cl.append([-Vx[j], Vy[j]]); c.cl.append([Vx[j], -Vy[j]])
        elif d == 1:
            c.cl.append([-Vx[j]]); c.cl.append([Vy[j]])
        else:
            c.cl.append([Vx[j]]); c.cl.append([-Vy[j]])

def add_const_vec(c, X, val):
    K = c.vec(32)
    for j in range(32): c.cl.append([K[j] if ((val>>j)&1) else -K[j]])
    return c.add32(X, K)

def ror_v(V, r): return [V[(j+r)%32] for j in range(32)]

def lift_concrete(args):
    """Concrete-pair SAT on [t_lo..26] matching signed-bit rows on [lock_from..26], with either frozen W, free modular W, or FULL SHA-256 W schedule!"""
    tag, char_rows, m1_0, m2_0, t_lo, lock_from, mode, tmax = args
    w1, w2 = list(m1_0), list(m2_0)
    for i in range(16, 39):
        w1.append((s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32)
        w2.append((s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32)
    kw1 = {t: (K256[t] + w1[t]) & M32 for t in range(39)}
    kw2 = {t: (K256[t] + w2[t]) & M32 for t in range(39)}
    c = CNF()

    if mode == "frozen":
        Ax, Ay, Ex, Ey = add_sha256_steps_const_kw(c, kw1, kw2, t_lo, 26, zero_in=(t_lo==8), zero_out=True)
        Wx = Wy = None
    else:
        Ax = {i: c.vec(32) for i in range(t_lo-4, 27)}
        Ay = {i: c.vec(32) for i in range(t_lo-4, 27)}
        Ex = {i: c.vec(32) for i in range(t_lo-4, 27)}
        Ey = {i: c.vec(32) for i in range(t_lo-4, 27)}
        Wx = {}; Wy = {}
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
            sh3 = [x[j+3] if j+3<32 else z for j in range(32)]
            return xor3_v(ror_v(x, 7), ror_v(x, 18), sh3)
        def s1_v(x):
            z = c.new(); c.cl.append([-z])
            sh10 = [x[j+10] if j+10<32 else z for j in range(32)]
            return xor3_v(ror_v(x, 17), ror_v(x, 19), sh10)

        if mode == "full_sched":
            # Full SHA-256 message schedule W[0..38] with exact ΔW[0..7]=0, ΔW[27..38]=0 and b=31 ΔW!
            for i in range(16):
                Wx[i] = c.vec(32)
                dw = (w2[i] - w1[i]) & M32
                Wy[i] = Wx[i] if dw == 0 else add_const_vec(c, Wx[i], dw)
            for i in range(16, 39):
                Wx[i] = c.add32(c.add32(c.add32(s1_v(Wx[i-2]), Wx[i-7]), s0_v(Wx[i-15])), Wx[i-16])
                Wy[i] = c.add32(c.add32(c.add32(s1_v(Wy[i-2]), Wy[i-7]), s0_v(Wy[i-15])), Wy[i-16])
                if i >= 27: c.eqv(Wx[i], Wy[i])
                else:
                    dw = (w2[i] - w1[i]) & M32
                    if dw == 0: c.eqv(Wx[i], Wy[i])
                    else: c.eqv(Wy[i], add_const_vec(c, Wx[i], dw))
        else:
            for t in range(t_lo, 27):
                Wx[t] = c.vec(32)
                dw = (w2[t] - w1[t]) & M32
                Wy[t] = Wx[t] if dw == 0 else add_const_vec(c, Wx[t], dw)

        for t in range(t_lo, 27):
            for A, E, W in ((Ax, Ex, Wx), (Ay, Ey, Wy)):
                S1 = xor3_v(ror_v(E[t-1],6), ror_v(E[t-1],11), ror_v(E[t-1],25))
                CH = ch_v(E[t-1], E[t-2], E[t-3])
                T1 = c.add32(c.add32(c.add32(E[t-4], S1), CH), add_const_vec(c, W[t], K256[t]))
                c.eqv(E[t], c.add32(A[t-4], T1))
                S0 = xor3_v(ror_v(A[t-1],2), ror_v(A[t-1],13), ror_v(A[t-1],22))
                MJ = maj_v(A[t-1], A[t-2], A[t-3])
                c.eqv(A[t], c.add32(c.add32(T1, S0), MJ))
        if t_lo == 8:
            for i in range(4, 8): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
        for i in range(23, 27): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])

    # Lock concrete pair to signed-bit characteristic!
    for t, ha, he, hw, sa, se, sw in char_rows:
        if t >= lock_from:
            constrain_concrete_pair_to_sd(c, Ax[t], Ay[t], parse_sd(sa))
            constrain_concrete_pair_to_sd(c, Ex[t], Ey[t], parse_sd(se))

    fn = f"/tmp/w129f_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    wit = None
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<j) for j,x in enumerate(V))
        wit = {
            "A4_7": [rd(Ax[i]) for i in range(t_lo-4, t_lo)],
            "E4_7": [rd(Ex[i]) for i in range(t_lo-4, t_lo)],
            "W1": [rd(Wx[i]) for i in range(16)] if mode=="full_sched" else None,
            "W2": [rd(Wy[i]) for i in range(16)] if mode=="full_sched" else None,
        }
    return (tag, st, dt, wit)

if __name__ == "__main__":
    r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
    m1_31, m2_31 = next((h["m1"], h["m2"]) for h in r39_fam if h["b"] == 31)
    m1_29, m2_29 = next((h["m1"], h["m2"]) for h in r39_fam if h["b"] == 29)
    d = json.load(open("/home/devon/overnight_bt/wave129d_SHA256_R39_GLOBAL_MIN_TAIL_RESULTS.json"))
    r_b31_18 = d["b31_w16_18"]["rows"]
    r_b31_25 = d["b31_w15_26"]["rows"]
    r_b29_18 = d["b29_w16_18"]["rows"]

    print("=== WAVE 129F: CONCRETE-PAIR LIFT OF FULL 39-ROUND SIGNED-BIT CHARACTERISTICS (frozen W, free W, AND FULL SHA-256 SCHEDULE!!) ===", flush=True)
    tasks = [
        ("b31_18_frozen_16_26", r_b31_18, m1_31, m2_31, 16, 16, "frozen",     20),
        ("b31_18_frozen_14_26", r_b31_18, m1_31, m2_31, 14, 14, "frozen",     20),
        ("b31_18_frozen_8_26",  r_b31_18, m1_31, m2_31,  8,  8, "frozen",     30),
        ("b31_18_free_16_26",   r_b31_18, m1_31, m2_31, 16, 16, "free",       20),
        ("b31_18_free_14_26",   r_b31_18, m1_31, m2_31, 14, 14, "free",       20),
        ("b31_18_free_8_26",    r_b31_18, m1_31, m2_31,  8,  8, "free",       30),
        ("b31_18_SCHED_16_26",  r_b31_18, m1_31, m2_31, 16, 16, "full_sched", 45),
        ("b31_18_SCHED_14_26",  r_b31_18, m1_31, m2_31, 14, 14, "full_sched", 45),
        ("b31_18_SCHED_8_26",   r_b31_18, m1_31, m2_31,  8,  8, "full_sched", 45),
        ("b31_25_frozen_15_26", r_b31_25, m1_31, m2_31, 15, 15, "frozen",     20),
        ("b31_25_free_15_26",   r_b31_25, m1_31, m2_31, 15, 15, "free",       20),
        ("b31_25_free_8_26",    r_b31_25, m1_31, m2_31,  8,  8, "free",       30),
        ("b31_25_SCHED_15_26",  r_b31_25, m1_31, m2_31, 15, 15, "full_sched", 45),
        ("b31_25_SCHED_8_26",   r_b31_25, m1_31, m2_31,  8,  8, "full_sched", 45),
        ("b29_18_free_16_26",   r_b29_18, m1_29, m2_29, 16, 16, "free",       20),
        ("b29_18_SCHED_8_26",   r_b29_18, m1_29, m2_29,  8,  8, "full_sched", 45),
    ]
    res = {}
    with ProcessPoolExecutor(max_workers=16) as ex:
        for tag, st, dt, wit in ex.map(lift_concrete, tasks):
            print(f"  [{tag:22s}] {st:6s} ({dt:5.2f}s)" + (" [WITNESS!]" if wit else ""), flush=True)
            res[tag] = {"status": st, "dt": round(dt,3), "wit": wit}
    json.dump(res, open("/home/devon/overnight_bt/wave129f_RESULTS.json", "w"), indent=2)
