import time, json, subprocess, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v, constrain_concrete_pair_to_sd
from wave131m_CORE31_W_ELIMINATED_CONCRETE_8_17_SOLVER import (
    M, H, A14, B14, A15, B15, A16, B16, A17, B17, E15, F15, E16, F16, E17, F17
)

def pair_to_sd(x, y): return [((y >> j) & 1) - ((x >> j) & 1) for j in range(32)]

def solve_core(args):
    tag, b_shift, dw_map, lock_mode, seed, tmax = args
    # b_shift = 31 (K_31) or 30 (K_P causal control!)
    c = CNF()
    Ax = {i: c.vec(32) for i in range(5, 18)}; Ay = {i: c.vec(32) for i in range(5, 18)}
    Ex = {i: c.vec(32) for i in range(5, 18)}; Ey = {i: c.vec(32) for i in range(5, 18)}
    for i in (5, 6, 7): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    # Exact Step 8: ΔW[8] = 1<<b_shift => ΔA[8] = 1<<b_shift (mod), ΔE[8] = 1<<b_shift (mod)!
    c.eqv(Ay[8], add_const_vec(c, Ax[8], 1 << b_shift))
    c.eqv(Ey[8], add_const_vec(c, Ex[8], 1 << b_shift))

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

    # Target at Step 17:
    c.eqv(Ax[17], Ay[17])
    if lock_mode == "k31_sd":
        for t, (x, y) in [(14,(A14,B14)), (15,(A15,B15)), (16,(A16,B16))]:
            constrain_concrete_pair_to_sd(c, Ax[t], Ay[t], pair_to_sd(x, y))
        for t, (x, y) in [(15,(E15,F15)), (16,(E16,F16)), (17,(E17,F17))]:
            constrain_concrete_pair_to_sd(c, Ex[t], Ey[t], pair_to_sd(x, y))
    elif lock_mode == "k31_mod_only":
        for t, (x, y) in [(14,(A14,B14)), (15,(A15,B15)), (16,(A16,B16))]:
            c.eqv(Ay[t], add_const_vec(c, Ax[t], (y - x) & M))
        for t, (x, y) in [(15,(E15,F15)), (16,(E16,F16)), (17,(E17,F17))]:
            c.eqv(Ey[t], add_const_vec(c, Ex[t], (y - x) & M))
    elif lock_mode == "a16_only":
        c.eqv(Ay[16], add_const_vec(c, Ax[16], (B16 - A16) & M))
    elif lock_mode == "kp_ctrl_a16":
        # K_P (b=30) exact target: ΔA17==0, ΔA16==-0x03010000
        c.eqv(Ay[16], add_const_vec(c, Ax[16], (-0x03010000) & M))
    elif lock_mode == "kp_ctrl_sd":
        # K_P (b=30) exact signed diffs at 14..17!
        kp = [(14,0xbd4f5653,0xfd4b5673),(15,0x269f8f4f,0x36998e6f),(16,0xcc8fd4cb,0xc98ed4cb)]
        ke = [(15,0xd2c3ec33,0xc2c3ec33),(16,0x9776869e,0x9776879e),(17,0x771adf7e,0xf798437f)]
        for t, x, y in kp: constrain_concrete_pair_to_sd(c, Ax[t], Ay[t], pair_to_sd(x, y))
        for t, x, y in ke: constrain_concrete_pair_to_sd(c, Ex[t], Ey[t], pair_to_sd(x, y))

    fn = f"/tmp/w135a_we_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "--sat", "-q", f"--seed={seed}", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    wit = None
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda V: sum(((1 if x in vals else 0) << j) for j, x in enumerate(V))
        wit = {
            "A14_17": [hex(rd(Ax[i])) for i in range(14, 18)],
            "B14_17": [hex(rd(Ay[i])) for i in range(14, 18)],
            "E15_17": [hex(rd(Ex[i])) for i in range(15, 18)],
            "F15_17": [hex(rd(Ey[i])) for i in range(15, 18)],
        }
    os.remove(fn)
    return (tag, lock_mode, st, round(dt, 2), wit)

if __name__ == "__main__":
    dw31 = {8: H, 9: 0x10ffe000, 10: H, 11: 0xf3fc4558, 12: (-0x00205000)&M, 13: 0, 14: 0, 15: 0, 16: 0x10ffe000, 17: H}
    # K_P b=30 dw_map (shifted right by 1!)
    dw30 = {8: 1<<30, 9: 0x087ff000, 10: 1<<30, 11: 0xf9fe22ac, 12: (-0x00102800)&M, 13: 0, 14: 0, 15: 0, 16: 0x087ff000, 17: 1<<30}
    print("=== WAVE 135A-SAT: W-ELIMINATED Steps 8..17 WITH kissat --sat (+ K_P CAUSAL CONTROL!) ===", flush=True)
    jobs = (
        [(f"k31_sd_s{s}",  31, dw31, "k31_sd",      s, 60) for s in range(1, 7)] +
        [(f"k31_mod_s{s}", 31, dw31, "k31_mod_only", s, 60) for s in range(1, 7)] +
        [(f"k31_a16_s{s}", 31, dw31, "a16_only",     s, 60) for s in range(1, 5)] +
        [(f"kp_sd_s{s}",   30, dw30, "kp_ctrl_sd",   s, 60) for s in range(1, 5)] +
        [(f"kp_a16_s{s}",  30, dw30, "kp_ctrl_a16",  s, 60) for s in range(1, 5)]
    )
    res = []
    with ProcessPoolExecutor(max_workers=24) as ex:
        for fut in as_completed([ex.submit(solve_core, j) for j in jobs]):
            r = fut.result(); res.append(r)
            tag, mode, st, dt, wit = r
            print(f"  [{tag:14s} {mode:14s}] {st:6s} ({dt:5.2f}s) {wit if wit else ''}", flush=True)
    json.dump(res, open("/home/devon/overnight_bt/wave135a_sat_RESULTS.json", "w"), indent=2)
