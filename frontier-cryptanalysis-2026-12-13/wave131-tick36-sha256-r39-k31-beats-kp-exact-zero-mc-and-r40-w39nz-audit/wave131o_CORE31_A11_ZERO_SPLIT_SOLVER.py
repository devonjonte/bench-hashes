import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v
from wave131m_CORE31_W_ELIMINATED_CONCRETE_8_17_SOLVER import (
    M, H, A14,B14,A15,B15,A16,B16,A17,B17,E15,F15,E16,F16,E17,F17, S0, S1, ch, maj
)

def solve_a11_split(args):
    tag, dw_map, zero_A_steps, seed, tmax = args
    c = CNF()
    Ax = {i: c.vec(32) for i in range(5, 18)}; Ay = {i: c.vec(32) for i in range(5, 18)}
    Ex = {i: c.vec(32) for i in range(5, 18)}; Ey = {i: c.vec(32) for i in range(5, 18)}
    for i in (5, 6, 7): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    c.eqv(Ay[8], Ax[8][:31] + [-Ax[8][31]])
    c.eqv(Ey[8], Ex[8][:31] + [-Ex[8][31]])
    for i in zero_A_steps: c.eqv(Ax[i], Ay[i])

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

    for t in range(9, 18):
        T1x = c.vec(32); T1y = c.vec(32)
        c.eqv(Ex[t], c.add32(Ax[t-4], T1x)); c.eqv(Ey[t], c.add32(Ay[t-4], T1y))
        S0x = xor3_v(ror_v(Ax[t-1],2), ror_v(Ax[t-1],13), ror_v(Ax[t-1],22))
        S0y = xor3_v(ror_v(Ay[t-1],2), ror_v(Ay[t-1],13), ror_v(Ay[t-1],22))
        MJx = maj_v(Ax[t-1], Ax[t-2], Ax[t-3]); MJy = maj_v(Ay[t-1], Ay[t-2], Ay[t-3])
        c.eqv(Ax[t], c.add32(c.add32(T1x, S0x), MJx)); c.eqv(Ay[t], c.add32(c.add32(T1y, S0y), MJy))
        S1x = xor3_v(ror_v(Ex[t-1],6), ror_v(Ex[t-1],11), ror_v(Ex[t-1],25))
        S1y = xor3_v(ror_v(Ey[t-1],6), ror_v(Ey[t-1],11), ror_v(Ey[t-1],25))
        CHx = ch_v(Ex[t-1], Ex[t-2], Ex[t-3]); CHy = ch_v(Ey[t-1], Ey[t-2], Ey[t-3])
        Ux = c.add32(c.add32(Ex[t-4], S1x), CHx); Uy = c.add32(c.add32(Ey[t-4], S1y), CHy)
        dw = dw_map[t]
        if dw == 0: c.eqv(c.add32(T1y, Ux), c.add32(T1x, Uy))
        else: c.eqv(c.add32(T1y, Ux), add_const_vec(c, c.add32(T1x, Uy), dw))

    def fix_diff(Vx, Vy, dmod, dxor=None):
        c.eqv(Vy, add_const_vec(c, Vx, dmod))
        if dxor is not None:
            for j in range(32):
                if (dxor >> j) & 1: c.cl.extend([[Vx[j], Vy[j]], [-Vx[j], -Vy[j]]])
                else: c.cl.extend([[-Vx[j], Vy[j]], [Vx[j], -Vy[j]]])

    fix_diff(Ax[14], Ay[14], (B14-A14)&M, A14^B14)
    fix_diff(Ax[15], Ay[15], (B15-A15)&M, A15^B15)
    fix_diff(Ax[16], Ay[16], (B16-A16)&M, A16^B16)
    c.eqv(Ax[17], Ay[17])
    fix_diff(Ex[15], Ey[15], (F15-E15)&M, E15^F15)
    fix_diff(Ex[16], Ey[16], (F16-E16)&M, E16^F16)
    fix_diff(Ex[17], Ey[17], (F17-E17)&M, E17^F17)
    m1 = maj_v(Ax[17], Ax[16], Ax[15]); m2 = maj_v(Ay[17], Ay[16], Ay[15])
    c.eqv(m2, add_const_vec(c, m1, ((B14 - A14) ^ H) & M))
    s1a = xor3_v(ror_v(Ex[17],6), ror_v(Ex[17],11), ror_v(Ex[17],25))
    s1b = xor3_v(ror_v(Ey[17],6), ror_v(Ey[17],11), ror_v(Ey[17],25))
    cha = ch_v(Ex[17], Ex[16], Ex[15]); chb = ch_v(Ey[17], Ey[16], Ey[15])
    c.eqv(c.add32(c.add32(Ey[14], s1b), chb), add_const_vec(c, c.add32(c.add32(Ex[14], s1a), cha), (A14 - B14) & M))

    fn = f"/tmp/w131o_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    wit = None
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<j) for j,x in enumerate(V))
        wit = {k: [hex(rd(D[i])) for i in range(14,18)] for k,D in [("A14_17",Ax),("B14_17",Ay),("E14_17",Ex),("F14_17",Ey)]}
    return (tag, st, dt, wit)

if __name__ == "__main__":
    dw_map = {8: 0x80000000, 9: 0x10ffe000, 10: 0x80000000, 11: 0xf3fc4558, 12: 0xffdfb000,
              13: 0, 14: 0, 15: 0, 16: 0x10ffe000, 17: 0x80000000}
    print("=== WAVE 131O: CORE_31 WITH ΔA[11]==0 (AND ΔA[10]==0) SPLIT!! ===", flush=True)
    tasks = [
        ("zA11_s1",    dw_map, [11],     1, 25),
        ("zA11_s2",    dw_map, [11],     2, 25),
        ("zA10_11_s1", dw_map, [10, 11], 1, 25),
        ("zA10_11_s2", dw_map, [10, 11], 2, 25),
        ("zA10_s1",    dw_map, [10],     1, 25),
        ("zA10_s2",    dw_map, [10],     2, 25),
        ("zA9_11_s1",  dw_map, [9, 11],  1, 25),
        ("zA11_12_s1", dw_map, [11, 12], 1, 25),
    ]
    with ProcessPoolExecutor(max_workers=8) as ex:
        for tag, st, dt, wit in ex.map(solve_a11_split, tasks):
            print(f"  [{tag:12s}] {st:6s} ({dt:5.2f}s)" + (f" *** CORE_31 FOUND!! {wit['A14_17']} ***" if wit else ""), flush=True)
