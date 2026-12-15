import time, subprocess, os
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v, constrain_concrete_pair_to_sd
from wave135a_lift_signed_front_to_concrete import get_signed_front, dw_map, M, H

def test_slice(args):
    t_start, lo_sd, rows, tmax = args
    # Concrete pair for Steps t_start..17!
    # If t_start == 8: ΔS[7] == 0. If t_start == 9: ΔS[8] = [H,0,0,0, H,0,0,0] (EXACT Step-8 output!). If t_start == 10: ΔS[9] FREE!
    c = CNF()
    Ax = {i: c.vec(32) for i in range(t_start-4, 18)}; Ay = {i: c.vec(32) for i in range(t_start-4, 18)}
    Ex = {i: c.vec(32) for i in range(t_start-4, 18)}; Ey = {i: c.vec(32) for i in range(t_start-4, 18)}
    Wx = {i: c.vec(32) for i in range(t_start, 18)}; Wy = {i: c.vec(32) for i in range(t_start, 18)}
    if t_start == 8:
        for i in (4, 5, 6, 7): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    elif t_start == 9:
        for i in (5, 6, 7): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
        c.eqv(Ay[8], Ax[8][:31] + [-Ax[8][31]])
        c.eqv(Ey[8], Ex[8][:31] + [-Ex[8][31]])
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
    for t in range(t_start, 18):
        dw = dw_map[t]
        if dw == 0: c.eqv(Wx[t], Wy[t])
        else: c.eqv(Wy[t], add_const_vec(c, Wx[t], dw))
        for Vx, Vy, K_t, W_t in [(Ax, Ex, K256[t], Wx[t]), (Ay, Ey, K256[t], Wy[t])]:
            S1_e = xor3_v(ror_v(Vy[t-1],6), ror_v(Vy[t-1],11), ror_v(Vy[t-1],25))
            CH_e = ch_v(Vy[t-1], Vy[t-2], Vy[t-3])
            T1 = c.add32(c.add32(Vy[t-4], S1_e), c.add32(CH_e, add_const_vec(c, W_t, K_t)))
            S0_a = xor3_v(ror_v(Vx[t-1],2), ror_v(Vx[t-1],13), ror_v(Vx[t-1],22))
            MJ_a = maj_v(Vx[t-1], Vx[t-2], Vx[t-3])
            T2 = c.add32(S0_a, MJ_a)
            c.eqv(Vx[t], c.add32(T1, T2))
            c.eqv(Vy[t], c.add32(Vx[t-4], T1))
    for t in range(lo_sd, 18):
        sa, se, sw = rows[t]
        constrain_concrete_pair_to_sd(c, Ax[t], Ay[t], sa)
        constrain_concrete_pair_to_sd(c, Ex[t], Ey[t], se)
    fn = f"/tmp/w135a_diag_{t_start}_{lo_sd}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.remove(fn)
    st = "SAT!!" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    return (t_start, lo_sd, st, round(dt, 2))

if __name__ == "__main__":
    _, rows, dt = get_signed_front(9, True, 25)
    print(f"Got seed 9 signed front in {dt}s; running slice diagnostics...", flush=True)
    jobs = [
        (10, 14, rows, 15), (10, 13, rows, 15), (10, 12, rows, 15), (10, 11, rows, 15),
        (9,  15, rows, 20), (9,  14, rows, 20), (9,  13, rows, 20), (9,  12, rows, 20),
        (8,  15, rows, 20), (8,  14, rows, 20), (8,  13, rows, 20), (8,  12, rows, 20),
    ]
    with ProcessPoolExecutor(max_workers=12) as ex:
        for r in ex.map(test_slice, jobs):
            print(" ", r, flush=True)
