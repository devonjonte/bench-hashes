import time, json, subprocess, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v

def run_L9_bit(args):
    b, tlim, do_drat = args
    c = CNF()
    W1 = {t: c.vec(32) for t in range(31, 40)}
    W2 = {t: c.vec(32) for t in range(31, 40)}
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

    Ax = {t: c.vec(32) for t in range(27, 40)}
    Ex = {t: c.vec(32) for t in range(27, 40)}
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

    fn = f"/tmp/w136a_L9_b{b:02d}.cnf"
    drat = f"/home/devon/overnight_bt/wave136a_r40_L9_b{b:02d}.drat" if do_drat else None
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    cmd = ["kissat", "-q", f"--time={tlim}", fn] + ([drat] if drat else [])
    p = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    ver = "N/A"
    if st == "UNSAT" and drat:
        pv = subprocess.run(["drat-trim", fn, drat], capture_output=True, text=True, timeout=180)
        ver = "s VERIFIED" if "s VERIFIED" in pv.stdout else f"FAIL:{pv.returncode}"
    os.remove(fn)
    return (b, do_drat, st, round(dt, 2), ver)

if __name__ == "__main__":
    print("=== WAVE 136A: SHA256-r40 GENERAL L=9 SWEEP b=0..22 (tlim=120s) + drat-trim ON b=25,28,30,31 ===", flush=True)
    jobs = [(b, 120, False) for b in range(23)] + [(b, 60, True) for b in [25, 28, 30, 31]]
    res = []
    with ProcessPoolExecutor(max_workers=27) as ex:
        for fut in as_completed([ex.submit(run_L9_bit, j) for j in jobs]):
            r = fut.result(); res.append(r)
            b, dd, st, dt, ver = r
            print(f"  [L9 b={b:2d} drat={str(dd):5s}] {st:6s} ({dt:6.2f}s) ver={ver}", flush=True)
    res.sort()
    json.dump(res, open("/home/devon/overnight_bt/wave136a_RESULTS.json", "w"), indent=2)
