import time, json, random, subprocess, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129b_SHA256_R39_B31_SIGNED_BIT_CHARACTERISTIC_SOLVER import (
    build_sha256_signed_cnf, fix_sd_bit, fix_sd_word_mod
)
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import (
    add_const_vec, ror_v, constrain_concrete_pair_to_sd
)

M = M32
rotl = lambda x, n: ((x << n) | (x >> (32 - n))) & M
rotr = lambda x, n: ((x >> n) | (x << (32 - n))) & M
S1 = lambda x: rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)
S0 = lambda x: rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)
ch = lambda x, y, z: (x & y) ^ ((~x & M) & z)
maj = lambda x, y, z: (x & y) ^ (x & z) ^ (y & z)
def sha256_step(a, b, c, d, e, f, g, h, k, w):
    t1 = (h + S1(e) + ch(e, f, g) + k + w) & M
    t2 = (S0(a) + maj(a, b, c)) & M
    return (t1 + t2) & M, a, b, c, (d + t1) & M, e, f, g

H = 1 << 31; Y = 0x00100040; Z = 0x06020000
A14, B14 = rotl(0xbd4f5653, 1), rotl(0xfd4b5673, 1)
A15, B15 = rotl(0x269f8f4f, 1), rotl(0x36998e6f, 1)
A16, B16 = rotl(0xcc8fd4cb, 1), rotl(0xc98ed4cb, 1)
A17, B17 = rotl(0xce7b54b4, 1), rotl(0xce7b54b4, 1)
E15, F15 = rotl(0xd2c3ec33, 1), rotl(0xc2c3ec33, 1)
E16, F16 = rotl(0x9776869e, 1), rotl(0x9776879e, 1)
E17, F17 = rotl(0x771adf7e, 1) ^ 1, rotl(0xf798437f, 1) ^ 1
E14 = 0; F14 = (E14 - (B14 - A14) - (S1(F17) - S1(E17)) - (ch(F17, F16, F15) - ch(E17, E16, E15))) & M

def pair_to_sd(x, y): return [((y >> j) & 1) - ((x >> j) & 1) for j in range(32)]

dw_map = {8: H, 9: 0x10ffe000, 10: H, 11: 0xf3fc4558, 12: (-0x00205000)&M, 13: 0, 14: 0, 15: 0, 16: 0x10ffe000, 17: H}

def get_signed_front(seed, lock_k31_vals_sd=True, tmax=25):
    c, A, E, dW, _ = build_sha256_signed_cnf(dw_map, 8, 17, zero_in=True, zero_out=False, max_act=None)
    if lock_k31_vals_sd:
        for t, (x, y) in [(14,(A14,B14)), (15,(A15,B15)), (16,(A16,B16)), (17,(A17,B17))]:
            for j, d in enumerate(pair_to_sd(x, y)): fix_sd_bit(c, A[t][j], d)
        for t, (x, y) in [(15,(E15,F15)), (16,(E16,F16)), (17,(E17,F17))]:
            for j, d in enumerate(pair_to_sd(x, y)): fix_sd_bit(c, E[t][j], d)
        fix_sd_word_mod(c, E[14], (F14 - E14) & M)
    fn = f"/tmp/w135a_sd_{seed}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "-q", f"--seed={seed}", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.remove(fn)
    if p.returncode != 10: return (seed, None, round(dt, 2))
    vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    rd = lambda W: [(1 if pv in vals else (-1 if nv in vals else 0)) for pv, nv in W]
    rows = {t: (rd(A[t]), rd(E[t]), rd(dW[t])) for t in range(8, 18)}
    return (seed, rows, round(dt, 2))

def lift_signed_to_concrete(args):
    seed, rows, relax_mode, tmax = args
    # Concrete-pair SAT for Steps 8..17 constrained to signed-bit path `rows`!
    # Check BOTH exact signed-bit lock AND mod-only on t=8..13 + signed-bit lock on t=14..17!
    c = CNF()
    Ax = {i: c.vec(32) for i in range(4, 18)}; Ay = {i: c.vec(32) for i in range(4, 18)}
    Ex = {i: c.vec(32) for i in range(4, 18)}; Ey = {i: c.vec(32) for i in range(4, 18)}
    Wx = {i: c.vec(32) for i in range(8, 18)}; Wy = {i: c.vec(32) for i in range(8, 18)}
    for i in (4, 5, 6, 7): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])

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

    for t in range(8, 18):
        dw = dw_map[t]
        if dw == 0: c.eqv(Wx[t], Wy[t])
        else: c.eqv(Wy[t], add_const_vec(c, Wx[t], dw))
        # Also constrain dW[t] signed bits if strict!
        for Vx, Vy, K_t, W_t in [(Ax, Ex, K256[t], Wx[t]), (Ay, Ey, K256[t], Wy[t])]:
            S1_e = xor3_v(ror_v(Vy[t-1],6), ror_v(Vy[t-1],11), ror_v(Vy[t-1],25))
            CH_e = ch_v(Vy[t-1], Vy[t-2], Vy[t-3])
            T1 = c.add32(c.add32(Vy[t-4], S1_e), c.add32(CH_e, add_const_vec(c, W_t, K_t)))
            S0_a = xor3_v(ror_v(Vx[t-1],2), ror_v(Vx[t-1],13), ror_v(Vx[t-1],22))
            MJ_a = maj_v(Vx[t-1], Vx[t-2], Vx[t-3])
            T2 = c.add32(S0_a, MJ_a)
            c.eqv(Vx[t], c.add32(T1, T2))
            c.eqv(Vy[t], c.add32(Vx[t-4], T1))

    # Apply signed-bit path constraints from `rows`!
    lo_sd = 8 if relax_mode == "full_sd" else 11
    for t in range(lo_sd, 18):
        sa, se, sw = rows[t]
        constrain_concrete_pair_to_sd(c, Ax[t], Ay[t], sa)
        constrain_concrete_pair_to_sd(c, Ex[t], Ey[t], se)
        if relax_mode == "full_sd":
            constrain_concrete_pair_to_sd(c, Wx[t], Wy[t], sw)

    fn = f"/tmp/w135a_lift_{seed}_{relax_mode}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    wit = None
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda V: sum(((1 if x in vals else 0) << j) for j, x in enumerate(V))
        # Verify on REAL unmodified FIPS 180-4 SHA-256 Steps 8..17!
        st1 = (rd(Ax[7]), rd(Ax[6]), rd(Ax[5]), rd(Ax[4]), rd(Ex[7]), rd(Ex[6]), rd(Ex[5]), rd(Ex[4]))
        st2 = st1
        w1 = [rd(Wx[t]) for t in range(8, 18)]
        w2 = [rd(Wy[t]) for t in range(8, 18)]
        for idx, t in enumerate(range(8, 18)):
            st1 = sha256_step(*st1, K256[t], w1[idx])
            st2 = sha256_step(*st2, K256[t], w2[idx])
            assert st1[0] == rd(Ax[t]) and st2[0] == rd(Ay[t]) and st1[4] == rd(Ex[t]) and st2[4] == rd(Ey[t])
        wit = {
            "S7": [hex(v) for v in (rd(Ax[7]), rd(Ax[6]), rd(Ax[5]), rd(Ax[4]), rd(Ex[7]), rd(Ex[6]), rd(Ex[5]), rd(Ex[4]))],
            "W1_8_17": [hex(v) for v in w1],
            "W2_8_17": [hex(v) for v in w2],
            "S1_17": [hex(v) for v in st1],
            "S2_17": [hex(v) for v in st2],
        }
    os.remove(fn)
    return (seed, relax_mode, st, round(dt, 2), wit)

if __name__ == "__main__":
    print("=== WAVE 135A-LIFT: SIGNED-BIT FRONT BRIDGE -> CONCRETE Steps 8..17 CORE_31 LIFT!! ===", flush=True)
    # Generate 16 diverse signed-bit front bridges in parallel (~15s total!)
    paths = []
    with ProcessPoolExecutor(max_workers=16) as ex:
        for seed, rows, dt in ex.map(get_signed_front, range(1, 17)):
            if rows is not None:
                act = sum(sum(x!=0 for x in rows[t][0]) + sum(x!=0 for x in rows[t][1]) for t in range(8, 14))
                paths.append((act, seed, rows))
                print(f"  [SIGNED seed={seed:2d}] SAT in {dt:5.2f}s (act8..13={act})", flush=True)
    paths.sort(key=lambda x: x[0])
    print(f"\nFound {len(paths)} signed-bit bridges! Lifting top 8 to 100% CONCRETE SHA-256 Steps 8..17...", flush=True)
    lift_jobs = []
    for act, seed, rows in paths[:8]:
        lift_jobs.append((seed, rows, "full_sd", 25))
        lift_jobs.append((seed, rows, "tail11_sd", 25))
    wins = []
    with ProcessPoolExecutor(max_workers=16) as ex:
        for r in ex.map(lift_signed_to_concrete, lift_jobs):
            seed, mode, st, dt, wit = r
            print(f"  [LIFT seed={seed:2d} {mode:10s}] {st:6s} ({dt:5.2f}s)" + (" *** REAL CONCRETE Steps 8..17 CORE_31 FOUND!! ***" if wit else ""), flush=True)
            if wit: wins.append(r)
    json.dump({"n_signed": len(paths), "n_concrete_wins": len(wins), "wins": wins[:5]},
              open("/home/devon/overnight_bt/wave135a_lift_RESULTS.json", "w"), indent=2)
