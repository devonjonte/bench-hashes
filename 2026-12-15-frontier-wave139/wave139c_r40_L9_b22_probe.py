import time, json, subprocess, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v

def probe_b(args):
    b, cj_only, tlim = args
    # Test BOTH general_L9 AND Chabaud-Joux (ΔA[32..35]==0!) on b = 0..22!
    # Remember for b=23..31 general_L9 was UNSAT in 4..11s; check if Chabaud-Joux (ΔA[32..35]==0) refutes b=0..22 fast OR hits SAT!!
    c = CNF()
    W1 = {t: c.vec(32) for t in range(31, 40)}; W2 = {t: c.vec(32) for t in range(31, 40)}
    z0 = c.new(); c.cl.append([-z0])
    def xor3(a, b_, d): return [c.xor2(c.xor2(a[j], b_[j]), d[j]) for j in range(32)]
    def s1v(x): return xor3(ror_v(x, 17), ror_v(x, 19), x[10:] + [z0]*10)
    def ch_v(x, y, z):
        out = c.vec(32)
        for j in range(32):
            a, b_, d, o = x[j], y[j], z[j], out[j]
            c.cl.extend([[-a,-b_,o],[-a,b_,-o],[a,-d,o],[a,d,-o]])
        return out
    def maj_v(x, y, z):
        out = c.vec(32)
        for j in range(32):
            a, b_, d, o = x[j], y[j], z[j], out[j]
            c.cl.extend([[-a,-b_,o],[-a,-d,o],[-b_,-d,o],[a,b_,-o],[a,d,-o],[b_,d,-o]])
        return out
    c.eqv(W2[31], add_const_vec(c, W1[31], 1 << b))
    for t in (34, 35, 36, 37):
        c.eqv(c.add32(W2[t], s1v(W1[t-2])), c.add32(W1[t], s1v(W2[t-2])))
    c.eqv(c.add32(c.add32(W2[38], s1v(W1[36])), W1[31]), c.add32(c.add32(W1[38], s1v(W2[36])), W2[31]))
    c.eqv(c.add32(c.add32(W2[39], s1v(W1[37])), W1[32]), c.add32(c.add32(W1[39], s1v(W2[37])), W2[32]))
    Ax = {t: c.vec(32) for t in range(27, 40)}; Ex = {t: c.vec(32) for t in range(27, 40)}
    if cj_only:
        Ay = {t: (c.vec(32) if t == 31 else Ax[t]) for t in range(27, 40)}
        Ey = {t: (c.vec(32) if 31 <= t <= 35 else Ex[t]) for t in range(27, 40)}
        c.eqv(c.add32(W1[31], W1[39]), c.add32(W2[31], W2[39]))
    else:
        Ay = {t: (c.vec(32) if 31 <= t <= 35 else Ax[t]) for t in range(27, 40)}
        Ey = {t: (c.vec(32) if 31 <= t <= 35 else Ex[t]) for t in range(27, 40)}
    for t in range(31, 40):
        for Vx, Vy, Wt in [(Ax, Ex, W1[t]), (Ay, Ey, W2[t])]:
            S1e = xor3(ror_v(Vy[t-1],6), ror_v(Vy[t-1],11), ror_v(Vy[t-1],25))
            CHe = ch_v(Vy[t-1], Vy[t-2], Vy[t-3])
            T1 = c.add32(c.add32(Vy[t-4], S1e), c.add32(CHe, add_const_vec(c, Wt, K256[t])))
            S0a = xor3(ror_v(Vx[t-1],2), ror_v(Vx[t-1],13), ror_v(Vx[t-1],22))
            MJa = maj_v(Vx[t-1], Vx[t-2], Vx[t-3])
            T2 = c.add32(S0a, MJa)
            c.eqv(Vx[t], c.add32(T1, T2))
            c.eqv(Vy[t], c.add32(Vx[t-4], T1))
    fn = f"/tmp/w139c_b{b:02d}_{int(cj_only)}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "-q", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.remove(fn)
    st = "SAT!!" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    return (b, cj_only, st, round(dt, 2))

if __name__ == "__main__":
    print("=== WAVE 139C: CHABAUD-JOUX L=9 ACROSS ALL 23 LOWER BITS b = 0..22 (SHA256-r40) ===", flush=True)
    jobs = [(b, True, 45) for b in range(23)]
    res = []
    u = s = to = 0
    with ProcessPoolExecutor(max_workers=23) as ex:
        for fut in as_completed([ex.submit(probe_b, j) for j in jobs]):
            r = fut.result(); res.append(r)
            b, cj, st, dt = r
            if st == "UNSAT": u += 1
            elif st == "SAT!!": s += 1
            else: to += 1
            if st != "TO": print(f"  [CJ L=9 b={b:2d}] {st:6s} ({dt:5.2f}s)", flush=True)
    print(f"=== CJ L=9 SUMMARY (b=0..22): UNSAT={u}, SAT={s}, TO={to} ===", flush=True)
    res.sort()
    json.dump(res, open("/home/devon/overnight_bt/wave139c_RESULTS.json", "w"), indent=2)
