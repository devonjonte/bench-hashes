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

def solve_L_tail(args):
    # General L-step tail (Steps t0..39, L = 40 - t0, quiet zone ends at t0-1, W[t0-9..t0-1]==0)!
    # Notice: for ANY t0, when W[t0-9..t0-1] == 0 (q >= 9):
    #   For t in range(t0 + 3, 40):
    #     W[t] = s1(W[t-2]) + W[t-7] + s0(W[t-15]) + W[t-16]
    #     Wait: t-15 >= t0 - 12! To guarantee ΔW[t-15] == ΔW[t-16] == 0, we need quiet zone starting at s <= t-16!
    #     For t0 = 31 (L=9): t = 34..39 -> t-16 = 18..23! So s <= 18 (q >= 13: W[18..30]==0) guarantees ΔW[t-15]=ΔW[t-16]=0 for ALL t=34..39!
    #     For t0 = 30 (L=10): t = 33..39 -> t-16 = 17..23! So s <= 17 (q >= 13: W[17..29]==0) guarantees ΔW[t-15]=ΔW[t-16]=0 for ALL t=33..39!
    #     And W[t-7] is 0 for t < t0+7, and equals W[t-7] for t >= t0+7!
    tag, t0, bit_b, tlim = args
    c = CNF()
    W1 = {t: c.vec(32) for t in range(t0, 40)}
    W2 = {t: c.vec(32) for t in range(t0, 40)}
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

    # Fix ΔW[t0] = +2^bit_b (mod 2^32)!
    c.eqv(W2[t0], add_const_vec(c, W1[t0], 1 << bit_b))
    # Exact schedule recurrences for t = t0+3 .. 39 (valid whenever q >= 13 ending at t0-1!):
    for t in range(t0 + 3, 40):
        if t - 7 < t0:
            c.eqv(c.add32(W2[t], s1v(W1[t-2])), c.add32(W1[t], s1v(W2[t-2])))
        else:
            c.eqv(c.add32(c.add32(W2[t], s1v(W1[t-2])), W1[t-7]),
                  c.add32(c.add32(W1[t], s1v(W2[t-2])), W2[t-7]))

    Ax = {t: c.vec(32) for t in range(t0 - 4, 40)}
    Ex = {t: c.vec(32) for t in range(t0 - 4, 40)}
    # ΔS[t0-1] == 0 AND ΔS[39] == 0 (all intermediate states t0..35 COMPLETELY FREE!!)
    Ay = {t: (c.vec(32) if t0 <= t <= 35 else Ax[t]) for t in range(t0 - 4, 40)}
    Ey = {t: (c.vec(32) if t0 <= t <= 35 else Ex[t]) for t in range(t0 - 4, 40)}

    for t in range(t0, 40):
        for Vx, Vy, Wt in [(Ax, Ex, W1[t]), (Ay, Ey, W2[t])]:
            S1e = xor3(ror_v(Vy[t-1],6), ror_v(Vy[t-1],11), ror_v(Vy[t-1],25))
            CHe = ch_v(Vy[t-1], Vy[t-2], Vy[t-3])
            T1 = c.add32(c.add32(Vy[t-4], S1e), c.add32(CHe, add_const_vec(c, Wt, K256[t])))
            S0a = xor3(ror_v(Vx[t-1],2), ror_v(Vx[t-1],13), ror_v(Vx[t-1],22))
            MJa = maj_v(Vx[t-1], Vx[t-2], Vx[t-3])
            T2 = c.add32(S0a, MJa)
            c.eqv(Vx[t], c.add32(T1, T2))
            c.eqv(Vy[t], c.add32(Vx[t-4], T1))

    fn = f"/tmp/w135e_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t_s = time.time()
    p = subprocess.run(["kissat", "-q", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t_s
    os.remove(fn)
    st = "SAT!!" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    wit = None
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda V: sum(((1 if x in vals else 0) << j) for j, x in enumerate(V))
        w1 = {t: rd(W1[t]) for t in range(t0, 40)}; w2 = {t: rd(W2[t]) for t in range(t0, 40)}
        st1 = (rd(Ax[t0-1]),rd(Ax[t0-2]),rd(Ax[t0-3]),rd(Ax[t0-4]),rd(Ex[t0-1]),rd(Ex[t0-2]),rd(Ex[t0-3]),rd(Ex[t0-4]))
        st2 = st1
        for t in range(t0, 40):
            st1 = sha256_step(*st1, K256[t], w1[t])
            st2 = sha256_step(*st2, K256[t], w2[t])
        assert st1 == st2
        wit = {"t0": t0, "bit": bit_b, "dW": {t: hex((w2[t]-w1[t])&M) for t in range(t0, 40)}, "S_end": [hex(v) for v in st1]}
    return (tag, t0, bit_b, st, round(dt, 2), wit)

if __name__ == "__main__":
    print("=== WAVE 135E: SHA256-r40 GENERAL L=9 (ALL 32 BITS b=0..31) & L=10 (b=0,15,30,31) COLLISION TAILS!! ===", flush=True)
    jobs = [(f"L9_b{b:02d}", 31, b, 30) for b in range(32)] + [(f"L10_b{b:02d}", 30, b, 40) for b in [0, 7, 15, 23, 30, 31]]
    res = []
    u9 = s9 = to9 = 0
    with ProcessPoolExecutor(max_workers=38) as ex:
        for fut in as_completed([ex.submit(solve_L_tail, j) for j in jobs]):
            r = fut.result(); res.append(r)
            tag, t0, b, st, dt, wit = r
            if t0 == 31:
                if st == "UNSAT": u9 += 1
                elif st == "SAT!!": s9 += 1
                else: to9 += 1
            if st != "TO" or t0 == 30:
                print(f"  [{tag:8s} L={40-t0:2d} b={b:2d}] {st:6s} ({dt:5.2f}s)" + (f" *** CONCRETE r40 TAIL!! dW={wit['dW']} ***" if wit else ""), flush=True)
    print(f"=== SUMMARY L=9 (32 bits): UNSAT={u9}, SAT={s9}, TO={to9} ===", flush=True)
    res.sort()
    json.dump(res, open("/home/devon/overnight_bt/wave135e_RESULTS.json", "w"), indent=2)
