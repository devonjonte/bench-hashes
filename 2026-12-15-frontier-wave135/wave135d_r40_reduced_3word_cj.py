import time, json, subprocess, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v

M = M32
rotr = lambda x, n: ((x >> n) | (x << (32 - n))) & M
S1 = lambda x: rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)
S0 = lambda x: rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)
ch = lambda x, y, z: (x & y) ^ ((~x & M) & z)
maj = lambda x, y, z: (x & y) ^ (x & z) ^ (y & z)
def sha256_step(a, b, c, d, e, f, g, h, k, w):
    t1 = (h + S1(e) + ch(e, f, g) + k + w) & M
    t2 = (S0(a) + maj(a, b, c)) & M
    return (t1 + t2) & M, a, b, c, (d + t1) & M, e, f, g

# Check exact schedule-only feasibility of Chabaud-Joux 9-step LC with W[18..30]==0 (or W[19..30]==0)!
# Notice: when W[22..30]==0 (holds for ALL s <= 22, including q=13 s=18 AND q=12 s=19!),
# the EXACT SHA-256 expansion for t = 34..39 gives:
#   W[34] - W'[34] = s1(W[32]) - s1(W'[32])
#   W[35] - W'[35] = s1(W[33]) - s1(W'[33])
#   W[36] - W'[36] = s1(W[34]) - s1(W'[34])
#   W[37] - W'[37] = s1(W[35]) - s1(W'[35])
#   W[38] - W'[38] = s1(W[36]) - s1(W'[36]) + (W[31] - W'[31])
#   W[39] - W'[39] = s1(W[37]) - s1(W'[37]) + (W[32] - W'[32])
# Let's ALSO enforce the exact compression steps 31..39 WITH W[31..39] linked ONLY by those 6 recurrences
# (no W[15..30] bloat! W[15..30] are recovered deterministically afterward since W[27..30] are free additive constants!)!
def solve_reduced_cj(args):
    tag, cj_mode, fix_dw31, seed, tlim = args
    # cj_mode: "pure_cj" (ΔA[32..39]==0, ΔE[36..39]==0) | "general_L9" (ONLY ΔA[36..39]==0, ΔE[36..39]==0!)
    #          "ctrl_no_sched" (CAUSAL POSITIVE CONTROL: pure_cj WITHOUT the 6 schedule recurrences!)
    c = CNF()
    W1 = {t: c.vec(32) for t in range(31, 40)}
    W2 = {t: c.vec(32) for t in range(31, 40)}
    z0 = c.new(); c.cl.append([-z0])
    def xor3(a, b, d): return [c.xor2(c.xor2(a[j], b[j]), d[j]) for j in range(32)]
    def s1v(x): return xor3(ror_v(x, 17), ror_v(x, 19), x[10:] + [z0]*10)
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

    if fix_dw31 is not None:
        c.eqv(W2[31], add_const_vec(c, W1[31], fix_dw31))
    else:
        c.cl.append([c.xor2(W1[31][j], W2[31][j]) for j in range(32)])

    if cj_mode != "ctrl_no_sched":
        # 6 exact schedule difference recurrences (exact whenever W1[22..30] == W2[22..30]!!):
        #   W2[34] + s1(W1[32]) == W1[34] + s1(W2[32])
        #   W2[35] + s1(W1[33]) == W1[35] + s1(W2[33])
        #   W2[36] + s1(W1[34]) == W1[36] + s1(W2[34])
        #   W2[37] + s1(W1[35]) == W1[37] + s1(W2[35])
        #   W2[38] + s1(W1[36]) + W1[31] == W1[38] + s1(W2[36]) + W2[31]
        #   W2[39] + s1(W1[37]) + W1[32] == W1[39] + s1(W2[37]) + W2[32]
        for t in (34, 35, 36, 37):
            c.eqv(c.add32(W2[t], s1v(W1[t-2])), c.add32(W1[t], s1v(W2[t-2])))
        c.eqv(c.add32(c.add32(W2[38], s1v(W1[36])), W1[31]), c.add32(c.add32(W1[38], s1v(W2[36])), W2[31]))
        c.eqv(c.add32(c.add32(W2[39], s1v(W1[37])), W1[32]), c.add32(c.add32(W1[39], s1v(W2[37])), W2[32]))

    Ax = {t: c.vec(32) for t in range(27, 40)}
    Ex = {t: c.vec(32) for t in range(27, 40)}
    if cj_mode in ("pure_cj", "ctrl_no_sched"):
        Ay = {t: (c.vec(32) if t == 31 else Ax[t]) for t in range(27, 40)}
        Ey = {t: (c.vec(32) if 31 <= t <= 35 else Ex[t]) for t in range(27, 40)}
        # Extra exact shortcut: ΔW[39] = -ΔW[31] => W1[31] + W1[39] == W2[31] + W2[39]!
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

    fn = f"/tmp/w135d_red_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "--sat", "-q", f"--seed={seed}", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.remove(fn)
    st = "SAT!!" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    wit = None
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda V: sum(((1 if x in vals else 0) << j) for j, x in enumerate(V))
        w1 = {t: rd(W1[t]) for t in range(31, 40)}; w2 = {t: rd(W2[t]) for t in range(31, 40)}
        st1 = (rd(Ax[30]),rd(Ax[29]),rd(Ax[28]),rd(Ax[27]),rd(Ex[30]),rd(Ex[29]),rd(Ex[28]),rd(Ex[27]))
        st2 = st1
        for t in range(31, 40):
            st1 = sha256_step(*st1, K256[t], w1[t])
            st2 = sha256_step(*st2, K256[t], w2[t])
        assert st1 == st2
        wit = {
            "dW31_39": {t: hex((w2[t]-w1[t])&M) for t in range(31, 40)},
            "S30": [hex(v) for v in (rd(Ax[30]),rd(Ax[29]),rd(Ax[28]),rd(Ax[27]),rd(Ex[30]),rd(Ex[29]),rd(Ex[28]),rd(Ex[27]))],
            "W1_31_39": [hex(w1[t]) for t in range(31, 40)],
            "W2_31_39": [hex(w2[t]) for t in range(31, 40)],
            "S39": [hex(v) for v in st1],
        }
    return (tag, cj_mode, hex(fix_dw31) if fix_dw31 else "free", st, round(dt, 2), wit)

if __name__ == "__main__":
    print("=== WAVE 135D-REDUCED: 3-WORD SCHEDULE-REDUCED SHA256-r40 Steps 31..39 (q>=9..13) COLLISION!! ===", flush=True)
    jobs = [
        ("ctrl_nosched_H", "ctrl_no_sched", 1<<31, 1, 20),
        ("ctrl_nosched_1", "ctrl_no_sched", 1,     1, 20),
        ("cj_H_s1",        "pure_cj",       1<<31, 1, 40),
        ("cj_H_s2",        "pure_cj",       1<<31, 2, 40),
        ("cj_1_s1",        "pure_cj",       1,     1, 40),
        ("cj_2_s1",        "pure_cj",       2,     1, 40),
        ("cj_free_s1",     "pure_cj",       None,  1, 40),
        ("cj_free_s2",     "pure_cj",       None,  2, 40),
        ("gen_H_s1",       "general_L9",    1<<31, 1, 40),
        ("gen_free_s1",    "general_L9",    None,  1, 40),
    ]
    res = []
    with ProcessPoolExecutor(max_workers=10) as ex:
        for fut in as_completed([ex.submit(solve_reduced_cj, j) for j in jobs]):
            r = fut.result(); res.append(r)
            tag, cm, dw, st, dt, wit = r
            print(f"  [{tag:16s} {cm:13s} dW31={dw:10s}] {st:6s} ({dt:5.2f}s)" + (f" *** CONCRETE COLLISION!! dW={wit['dW31_39']} ***" if wit else ""), flush=True)
    json.dump(res, open("/home/devon/overnight_bt/wave135d_reduced_RESULTS.json", "w"), indent=2)
