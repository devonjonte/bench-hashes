import time, json, subprocess, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129b_SHA256_R39_B31_SIGNED_BIT_CHARACTERISTIC_SOLVER import build_sha256_signed_cnf, fix_sd_word_zero
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v, constrain_concrete_pair_to_sd

M = M32
# 1. Extract concrete s=19, q=12 (dW[39]!=0) NAF=4 AND s=18, q=13 (dW[39]!=0) NAF=6 schedules!
# Wait: build the 1-second concrete NAF SAT directly here for rounds=40!
def find_r40_sched(s, q, max_naf):
    c = CNF()
    W1 = [c.vec(32) for _ in range(40)]; W2 = [c.vec(32) for _ in range(40)]
    def xor3(a, b, d): return [c.xor2(c.xor2(a[j], b[j]), d[j]) for j in range(32)]
    z0 = c.new(); c.cl.append([-z0])
    def s0v(x): return xor3(ror_v(x, 7), ror_v(x, 18), x[3:] + [z0]*3)
    def s1v(x): return xor3(ror_v(x, 17), ror_v(x, 19), x[10:] + [z0]*10)
    for t in range(16, 40):
        c.eqv(W1[t], c.add32(c.add32(s1v(W1[t-2]), W1[t-7]), c.add32(s0v(W1[t-15]), W1[t-16])))
        c.eqv(W2[t], c.add32(c.add32(s1v(W2[t-2]), W2[t-7]), c.add32(s0v(W2[t-15]), W2[t-16])))
    # Quiet zone: W1[t] == W2[t] for t in s .. s+q-1
    for t in range(s, s + q): c.eqv(W1[t], W2[t])
    # Mandatory dW[39] != 0!
    d39 = [c.xor2(W1[39][j], W2[39][j]) for j in range(32)]
    c.cl.append(d39)
    # Signed NAF bits on tail t in s+q .. 39!
    act = []
    for t in range(s + q, 40):
        # Simple modular diff via signed bits p[j]-n[j]: W2[t] + N_t == W1[t] + P_t
        P = c.vec(32); N = c.vec(32)
        c.eqv(c.add32(W2[t], N), c.add32(W1[t], P))
        for j in range(32):
            c.cl.append([-P[j], -N[j]])
            v = c.new(); c.cl.extend([[-P[j], v], [-N[j], v], [-v, P[j], N[j]]])
            act.append(v)
    c.at_most(act, max_naf)
    fn = f"/tmp/w135d_sched_{s}_{q}_{max_naf}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["kissat", "-q", "--time=30", fn], capture_output=True, text=True)
    os.remove(fn)
    if p.returncode != 10: return None
    vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    rd = lambda V: sum(((1 if x in vals else 0) << j) for j, x in enumerate(V))
    w1 = [rd(W1[t]) for t in range(40)]; w2 = [rd(W2[t]) for t in range(40)]
    return (w1, w2)

def solve_r40_tail(args):
    tag, t_start, dw_map, max_act, tmax = args
    # Signed-bit tail for Steps t_start..39 with zero_in=True at S[t_start-1] AND zero_out=True at S[39] (FULL 256-BIT COLLISION AT STEP 39!!)!
    c, A, E, dW, w_vars = build_sha256_signed_cnf(dw_map, t_start, 39, zero_in=True, zero_out=True, max_act=max_act)
    fn = f"/tmp/w135d_tail_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.remove(fn)
    st = "SAT!!" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    rows = None; act = None
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda W: [(1 if pv in vals else (-1 if nv in vals else 0)) for pv, nv in W]
        rows = {t: (rd(A[t]), rd(E[t]), rd(dW[t])) for t in range(t_start, 40)}
        act = sum(sum(x!=0 for x in rows[t][0]) + sum(x!=0 for x in rows[t][1]) for t in range(t_start, 40))
    return (tag, st, round(dt, 2), act, rows)

if __name__ == "__main__":
    print("=== WAVE 135D: SHA256-r40 OPTIMAL dW[39]!=0 SCHEDULES -> FULL STEP-39 COLLISION TAIL!! ===", flush=True)
    scheds = {}
    for nm, s, q, mn in [("s19_q12_n4", 19, 12, 4), ("s18_q13_n6", 18, 13, 6)]:
        sc = find_r40_sched(s, q, mn)
        if sc:
            w1, w2 = sc
            nz = {t: hex((w2[t]-w1[t])&M) for t in range(s, 40) if w1[t] != w2[t]}
            print(f"  [{nm}] FOUND SCHEDULE! Active tail dW[{s}..39]: {nz}", flush=True)
            scheds[nm] = (s, {t: (w2[t]-w1[t])&M for t in range(s, 40)}, w1, w2)
        else:
            print(f"  [{nm}] NOT FOUND", flush=True)
    jobs = []
    for nm, (s, dwm, w1, w2) in scheds.items():
        # Start tail at s+q (right when dW reignites!) with ΔS[s+q-1] == 0 AND ΔS[39] == 0!!
        t_re = min(t for t, v in dwm.items() if v != 0)
        for ma in [None, 24, 18, 14, 10, 8, 6]:
            jobs.append((f"{nm}_t{t_re}_a{ma}", t_re, dwm, ma, 30))
    res = []
    with ProcessPoolExecutor(max_workers=14) as ex:
        for fut in as_completed([ex.submit(solve_r40_tail, j) for j in jobs]):
            tag, st, dt, act, rows = fut.result()
            res.append((tag, st, dt, act))
            print(f"  [{tag:24s}] {st:6s} ({dt:5.2f}s) act={act}", flush=True)
            if rows and (act is not None and act <= 24):
                fmt = lambda sd: "".join("+" if x==1 else ("-" if x==-1 else ".") for x in reversed(sd))
                for t in sorted(rows):
                    sa, se, sw = rows[t]
                    if any(sa) or any(se) or any(sw):
                        print(f"      t={t:2d} | dW={fmt(sw)} | A={fmt(sa)} | E={fmt(se)}", flush=True)
    json.dump({"scheds": {k: {"s": v[0], "dw": v[1], "w1": v[2], "w2": v[3]} for k,v in scheds.items()}, "tails": res},
              open("/home/devon/overnight_bt/wave135d_RESULTS.json", "w"), indent=2)
