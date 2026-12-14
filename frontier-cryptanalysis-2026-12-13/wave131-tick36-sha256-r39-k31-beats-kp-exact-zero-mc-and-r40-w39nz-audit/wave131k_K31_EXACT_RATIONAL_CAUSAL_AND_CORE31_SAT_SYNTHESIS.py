import time, json, math, random, subprocess
from fractions import Fraction
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v

M = M32
rotr = lambda x, n: ((x >> n) | (x << (32 - n))) & M
rotl = lambda x, n: ((x << n) | (x >> (32 - n))) & M
S1 = lambda x: rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)
S0 = lambda x: rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)
ch = lambda x, y, z: (x & y) ^ ((~x & M) & z)
maj = lambda x, y, z: (x & y) ^ (x & z) ^ (y & z)
def sha256_step(a, b, c, d, e, f, g, h, k, w):
    t1 = (h + S1(e) + ch(e, f, g) + k + w) & M
    t2 = (S0(a) + maj(a, b, c)) & M
    return (t1 + t2) & M, a, b, c, (d + t1) & M, e, f, g

# === [1] PRINT EXACT RATIONAL OF K_31 flip-b0 & CAUSALLY AUDIT ON REAL SHA-256 ===
# Modify wave131j slightly or inspect exact integers via small helper:
cpp = open("/home/devon/overnight_bt/wave131j_K31_EXACT_BEAT_KP_TEST.cpp").read()
# Extract exact xyz_tot for K_31 flip-b0 by running tiny printf patch
cpp2 = cpp.replace('std::cout << "[" << tag << "] R18="',
                   'std::cout << "EXACT_INT[" << tag << "]: xs=" << xs.size() << " xy=" << xy_tot << " xyz=" << (uint64_t)xyz_tot << " hi=" << (uint64_t)(xyz_tot>>64) << "\\n"; std::cout << "[" << tag << "] R18="')
open("/tmp/k31_exact_int.cpp", "w").write(cpp2)
subprocess.run(["g++", "-O3", "-std=c++20", "-fopenmp", "/tmp/k31_exact_int.cpp", "-o", "/tmp/k31_exact_int"], check=True)
out_c = subprocess.run(["/tmp/k31_exact_int"], capture_output=True, text=True, check=True).stdout
for ln in out_c.splitlines():
    if "flip-b0" in ln or "flip-b1" in ln or "blind" in ln: print(" ", ln, flush=True)

# === [2] CAUSAL BIT-EXACT CHECK OF K_31 flip-b0 ON REAL FIPS 180-4 SHA-256 (0 MISMATCHES!) ===
H = 1 << 31; Y = 0x00100040; Z = 0x06020000; d19 = (0x40 - 0x100000) & M
A14, B14 = rotl(0xbd4f5653, 1), rotl(0xfd4b5673, 1)
A15, B15 = rotl(0x269f8f4f, 1), rotl(0x36998e6f, 1)
A16, B16 = rotl(0xcc8fd4cb, 1), rotl(0xc98ed4cb, 1)
A17, B17 = rotl(0xce7b54b4, 1), rotl(0xce7b54b4, 1)
E15, F15 = rotl(0xd2c3ec33, 1), rotl(0xc2c3ec33, 1)
E16, F16 = rotl(0x9776869e, 1), rotl(0x9776879e, 1)
E17, F17 = rotl(0x771adf7e, 1) ^ 1, rotl(0xf798437f, 1) ^ 1 # flip-b0 -> dE17 = 0x00fac801!
assert ((F17 - E17) & M) == 0x00fac801 and (E17 ^ F17) == 0x01053803
E14 = 0; F14 = (E14 - (B14 - A14) - (S1(F17) - S1(E17)) - (ch(F17, F16, F15) - ch(E17, E16, E15))) & M

rng = random.Random(13102)
# Audit 100,000 random (W18) values comparing REAL FIPS SHA-256 Step 18+19 against ok18!
ok_cnt = 0; mis = 0
for _ in range(100000):
    w18 = rng.getrandbits(32)
    s1 = sha256_step(A17,A16,A15,A14,E17,E16,E15,E14, K256[18], w18)
    s2 = sha256_step(B17,B16,B15,B14,F17,F16,F15,F14, K256[18], w18)
    assert s1[4] == s2[4] # E18 == F18 ALWAYS!
    x = s1[4]
    # Run step 19 with arbitrary w19=0 to check real ΔA19, ΔE19!
    t1 = sha256_step(*s1, K256[19], 0)
    t2 = sha256_step(*s2, K256[19], 0)
    real_ok = ((s1[0]^s2[0]) == H) and (t1[0] == t2[0]) and (((t2[4]-t1[4])&M) == d19)
    # Compare against ok18(x) formula!
    a = (x - A14 + S0(A17) + maj(A17, A16, A15)) & M
    b = (x - B14 + S0(A17) + maj(A17, B16, B15)) & M
    de = (B15 - A15 + F15 - E15 + ch(x, F17, F16) - ch(x, E17, E16)) & M
    da = (de - (B15 - A15) + S0(b) - S0(a) + maj(b, A17, B16) - maj(a, A17, A16)) & M
    pred_ok = ((a^b)==H) and (de==d19) and (da==0)
    if real_ok != pred_ok: mis += 1
    if real_ok: ok_cnt += 1
print(f"CAUSAL AUDIT (100,000 real SHA-256 Steps 18+19 trials on K_31 flip-b0): {mis}/100000 mismatches, {ok_cnt} hits (pred {100000/32768:.2f})!!", flush=True)

# === [3] SAT SYNTHESIS OF A REAL CONCRETE CORE_31 (Steps 8..17 WITH REAL FIPS K256[8..17] AND b=31 SCHEDULE!!) ===
def solve_core31(args):
    tag, t_lo, lock_mode, seed, tmax = args
    c = CNF()
    Ax = {i: c.vec(32) for i in range(t_lo-4, 18)}
    Ay = {i: c.vec(32) for i in range(t_lo-4, 18)}
    Ex = {i: c.vec(32) for i in range(t_lo-4, 18)}
    Ey = {i: c.vec(32) for i in range(t_lo-4, 18)}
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

    # Message words W[8..17] obeying EXACT b=31 schedule constraints!
    # Wait: W[8..12] have ΔW[8]=2^31, ΔW[9]=-(s0(W8^2^31)-s0(W8)), ΔW[10]=2^31, ΔW[12]=-0x00205000,
    #   ΔW[11]=-(s0(W12')-s0(W12)) WITH s0(W11')-s0(W11) == -0x40018341 (GOOD CLASS!!),
    #   ΔW[13]=ΔW[14]=ΔW[15]=0,
    #   ΔW[16]=ΔW[9] (AND Δs0(W16) == -Z = -0x06020000!!),
    #   ΔW[17]=2^31 (AND Δs0(W17) == -ΔW[16]!!)!
    # Notice: W[16] = s1(W[14]) + W[9] + s0(W[1]) + W[0] -> since W[0], W[1] are completely FREE (same in both messages, ΔW[0]=ΔW[1]=0!),
    #   W[16] is COMPLETELY INDEPENDENT of W[8..15], AND W[17] = s1(W[15]) + W[10] + s0(W[2]) + W[1] is ALSO INDEPENDENT via W[2]!!
    #   HOLD EVERYTHING!! READ THAT AGAIN!!
    #   Because W[0..7] are FREE (with ΔW[0..7]==0!), W[16] and W[17] only need to satisfy:
    #     1) W16' - W16 == W9' - W9  (so ΔW[16] == ΔW[9] -> ΔW[24] == +0x06020000 when Δs0(W[9]) == +0x06020000!)
    #        Wait: W[24] = s1(W[22]) + W[17] + s0(W[9]) + W[8] -> ΔW[24] = Δs0(W[9]) (since ΔW[17]+ΔW[8] = 2^31+2^31 = 0!)
    #        AND W[31] = s1(W[29]) + W[24] + s0(W[16]) + W[15] -> ΔW[31] = ΔW[24] + Δs0(W[16]) == 0 => Δs0(W[16]) == -ΔW[24] == -0x06020000!!
    #     2) W17' == W17 ^ 2^31 AND s0(W17') - s0(W17) == -(W16' - W16) (so ΔW[32] == 0!)
    #        AND s0(W8') - s0(W8) == -(W9' - W9) (so ΔW[23] == 0!)
    #     3) W12' == W12 - 0x00205000, W11' - W11 == -(s0(W12') - s0(W12)), AND s0(W11') - s0(W11) == -0x40018341 (GOOD CLASS!!)!
    Wx = {t: c.vec(32) for t in range(8, 18)}
    Wy = {}
    # W8: Wy[8] = Wx[8] ^ 2^31
    Wy[8] = Wx[8][:31] + [-Wx[8][31]]
    # W9: Wy[9] + s0(Wy[8]) == Wx[9] + s0(Wx[8]) AND s0(Wy[9]) == s0(Wx[9]) + Z (+0x06020000)!
    Wy[9] = c.vec(32)
    c.eqv(c.add32(Wy[9], s0_v(Wy[8])), c.add32(Wx[9], s0_v(Wx[8])))
    c.eqv(s0_v(Wy[9]), add_const_vec(c, s0_v(Wx[9]), Z))
    # W10: Wy[10] = Wx[10] ^ 2^31
    Wy[10] = Wx[10][:31] + [-Wx[10][31]]
    # W12: Wy[12] = Wx[12] - 0x00205000
    Wy[12] = add_const_vec(c, Wx[12], (-0x00205000) & M)
    # W11: Wy[11] + s0(Wy[12]) == Wx[11] + s0(Wx[12]) AND s0(Wy[11]) == s0(Wx[11]) - 0x40018341 (GOOD CLASS!)
    Wy[11] = c.vec(32)
    c.eqv(c.add32(Wy[11], s0_v(Wy[12])), c.add32(Wx[11], s0_v(Wx[12])))
    c.eqv(s0_v(Wy[11]), add_const_vec(c, s0_v(Wx[11]), (-0x40018341) & M))
    # W13..W15: identical!
    for t in (13, 14, 15): Wy[t] = Wx[t]
    # W16: Wy[16] - Wx[16] == Wy[9] - Wx[9] AND s0(Wy[16]) == s0(Wx[16]) - Z!
    Wy[16] = c.vec(32)
    c.eqv(c.add32(Wy[16], Wx[9]), c.add32(Wx[16], Wy[9]))
    c.eqv(s0_v(Wy[16]), add_const_vec(c, s0_v(Wx[16]), (-Z) & M))
    # W17: Wy[17] = Wx[17] ^ 2^31 AND s0(Wy[17]) + Wy[16] == s0(Wx[17]) + Wx[16]!
    Wy[17] = Wx[17][:31] + [-Wx[17][31]]
    c.eqv(c.add32(s0_v(Wy[17]), Wy[16]), c.add32(s0_v(Wx[17]), Wx[16]))

    for t in range(t_lo, 18):
        for A, E, W in ((Ax, Ex, Wx), (Ay, Ey, Wy)):
            S1v = xor3_v(ror_v(E[t-1],6), ror_v(E[t-1],11), ror_v(E[t-1],25))
            CHv = ch_v(E[t-1], E[t-2], E[t-3])
            T1v = c.add32(c.add32(c.add32(E[t-4], S1v), CHv), add_const_vec(c, W[t], K256[t]))
            c.eqv(E[t], c.add32(A[t-4], T1v))
            S0v = xor3_v(ror_v(A[t-1],2), ror_v(A[t-1],13), ror_v(A[t-1],22))
            MJv = maj_v(A[t-1], A[t-2], A[t-3])
            c.eqv(A[t], c.add32(c.add32(T1v, S0v), MJv))

    if t_lo == 8:
        for i in range(4, 8): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])

    # Lock output Steps 14..17 to K_31 flip-b0!
    def fix_diff(Vx, Vy, dmod, dxor=None):
        c.eqv(Vy, add_const_vec(c, Vx, dmod))
        if dxor is not None:
            for j in range(32):
                if (dxor >> j) & 1: c.cl.extend([[Vx[j], Vy[j]], [-Vx[j], -Vy[j]]])
                else: c.cl.extend([[-Vx[j], Vy[j]], [Vx[j], -Vy[j]]])
    def fix_val(V, val):
        for j in range(32): c.cl.append([V[j] if ((val>>j)&1) else -V[j]])

    if lock_mode == "exact_vals":
        for V, val in [(Ax[14],A14),(Ay[14],B14),(Ax[15],A15),(Ay[15],B15),(Ax[16],A16),(Ay[16],B16),
                       (Ax[17],A17),(Ay[17],B17),(Ex[15],E15),(Ey[15],F15),(Ex[16],E16),(Ey[16],F16),
                       (Ex[17],E17),(Ey[17],F17)]:
            fix_val(V, val)
    elif lock_mode == "exact_diffs":
        # Lock ONLY modular + XOR differences of A14..A17, E15..E17 (plus ΔE18==0 via ΔT1[18]==-ΔA14 and ΔA18==H!)
        fix_diff(Ax[14], Ay[14], (B14-A14)&M, A14^B14)
        fix_diff(Ax[15], Ay[15], (B15-A15)&M, A15^B15)
        fix_diff(Ax[16], Ay[16], (B16-A16)&M, A16^B16)
        c.eqv(Ax[17], Ay[17])
        fix_diff(Ex[15], Ey[15], (F15-E15)&M, E15^F15)
        fix_diff(Ex[16], Ey[16], (F16-E16)&M, E16^F16)
        fix_diff(Ex[17], Ey[17], (F17-E17)&M, E17^F17)
        # Also require ΔMaj(A17, A16, A15) == ΔA14 + H (so Row 18 ΔA18 == H automatically!)
        m1 = maj_v(Ax[17], Ax[16], Ax[15]); m2 = maj_v(Ay[17], Ay[16], Ay[15])
        c.eqv(m2, add_const_vec(c, m1, ((B14 - A14) ^ H) & M))
        # Also require ΔE14 + ΔS1(E17) + ΔCh(E17, E16, E15) == -ΔA14 (so ΔE18 == 0 automatically!)
        s1a = xor3_v(ror_v(Ex[17],6), ror_v(Ex[17],11), ror_v(Ex[17],25))
        s1b = xor3_v(ror_v(Ey[17],6), ror_v(Ey[17],11), ror_v(Ey[17],25))
        cha = ch_v(Ex[17], Ex[16], Ex[15]); chb = ch_v(Ey[17], Ey[16], Ey[15])
        c.eqv(c.add32(c.add32(Ey[14], s1b), chb), add_const_vec(c, c.add32(c.add32(Ex[14], s1a), cha), (A14 - B14) & M))
    elif lock_mode == "mod_diffs_only":
        # Even looser: ONLY modular diffs on A14..A17, E15..E17 + Row-18 auto-conditions!
        fix_diff(Ax[14], Ay[14], (B14-A14)&M)
        fix_diff(Ax[15], Ay[15], (B15-A15)&M)
        fix_diff(Ax[16], Ay[16], (B16-A16)&M)
        c.eqv(Ax[17], Ay[17])
        fix_diff(Ex[15], Ey[15], (F15-E15)&M)
        fix_diff(Ex[16], Ey[16], (F16-E16)&M)
        fix_diff(Ex[17], Ey[17], (F17-E17)&M)
        m1 = maj_v(Ax[17], Ax[16], Ax[15]); m2 = maj_v(Ay[17], Ay[16], Ay[15])
        c.eqv(m2, add_const_vec(c, m1, ((B14 - A14) ^ H) & M))
        s1a = xor3_v(ror_v(Ex[17],6), ror_v(Ex[17],11), ror_v(Ex[17],25))
        s1b = xor3_v(ror_v(Ey[17],6), ror_v(Ey[17],11), ror_v(Ey[17],25))
        cha = ch_v(Ex[17], Ex[16], Ex[15]); chb = ch_v(Ey[17], Ey[16], Ey[15])
        c.eqv(c.add32(c.add32(Ey[14], s1b), chb), add_const_vec(c, c.add32(c.add32(Ex[14], s1a), cha), (A14 - B14) & M))

    fn = f"/tmp/w131k_{tag}.cnf"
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
        wit = {
            "A14_17": [hex(rd(Ax[i])) for i in range(14,18)], "B14_17": [hex(rd(Ay[i])) for i in range(14,18)],
            "E14_17": [hex(rd(Ex[i])) for i in range(14,18)], "F14_17": [hex(rd(Ey[i])) for i in range(14,18)],
            "W1_8_17": [hex(rd(Wx[i])) for i in range(8,18)], "W2_8_17": [hex(rd(Wy[i])) for i in range(8,18)],
            "A_in": [hex(rd(Ax[i])) for i in range(t_lo-4, t_lo)], "E_in": [hex(rd(Ex[i])) for i in range(t_lo-4, t_lo)],
        }
    return (tag, st, dt, wit)

if __name__ == "__main__":
    print("\n=== [3] SYNTHESIZING REAL CONCRETE CORE_31 (Steps 14..17 & FULL Steps 8..17 WITH REAL K256[8..17]!!) ===", flush=True)
    tasks = [
        ("c31_t14_exactvals",  14, "exact_vals",     1, 20),
        ("c31_t12_exactvals",  12, "exact_vals",     1, 30),
        ("c31_t10_exactvals",  10, "exact_vals",     1, 45),
        ("c31_t08_exactvals",   8, "exact_vals",     1, 55),
        ("c31_t08_exactdiffs1", 8, "exact_diffs",    1, 55),
        ("c31_t08_exactdiffs2", 8, "exact_diffs",    2, 55),
        ("c31_t08_moddiffs1",   8, "mod_diffs_only", 1, 55),
        ("c31_t08_moddiffs2",   8, "mod_diffs_only", 2, 55),
        ("c31_t10_exactdiffs", 10, "exact_diffs",    1, 45),
        ("c31_t12_exactdiffs", 12, "exact_diffs",    1, 30),
    ]
    res = {}
    with ProcessPoolExecutor(max_workers=10) as ex:
        for tag, st, dt, wit in ex.map(solve_core31, tasks):
            print(f"  [{tag:20s}] {st:6s} ({dt:5.2f}s)" + (f" [CONCRETE CORE_31 FOUND!! A17={wit['A14_17'][3]}]" if wit else ""), flush=True)
            res[tag] = {"status": st, "dt": round(dt,3), "wit": wit}
    json.dump(res, open("/home/devon/overnight_bt/wave131k_CORE31_RESULTS.json", "w"), indent=2)
