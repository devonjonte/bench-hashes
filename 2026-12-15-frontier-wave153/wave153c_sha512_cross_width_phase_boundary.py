import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify
from sha2_naf_schedule_sat import _sha2_consts, sha2_params, sigma_lin

_, K512 = _sha2_consts(64)
P512 = sha2_params("sha512")

def run_sha512_tail(task):
    mode, b, tlim = task
    c = CNF()
    if mode == "L9":
        t0_s = 31
        W1 = {t: c.vec(64) for t in range(31, 40)}; W2 = {t: c.vec(64) for t in range(31, 40)}
        s1v = lambda x: sigma_lin(c, x, *P512["s1"])
        c.eq_vec(W2[31], c.add_const(W1[31], 1 << b))
        for t in (34, 35, 36, 37):
            c.eq_vec(c.add_mod(W2[t], s1v(W1[t-2])), c.add_mod(W1[t], s1v(W2[t-2])))
        for t in (38, 39):
            c.eq_vec(c.add_mod(c.add_mod(W2[t], s1v(W1[t-2])), W1[t-7]),
                     c.add_mod(c.add_mod(W1[t], s1v(W2[t-2])), W2[t-7]))
    elif mode == "L10_sparse":
        t0_s = 30
        W1 = {t: c.vec(64) for t in range(30, 40)}; W2 = {t: c.vec(64) for t in range(30, 40)}
        s1v = lambda x: sigma_lin(c, x, *P512["s1"])
        c.eq_vec(W2[30], c.add_const(W1[30], 1 << b))
        c.eq_vec(W1[31], W2[31]); c.eq_vec(W1[32], W2[32])
        for t in (33, 34, 35, 36):
            c.eq_vec(c.add_mod(W2[t], s1v(W1[t-2])), c.add_mod(W1[t], s1v(W2[t-2])))
        for t in (37, 38, 39):
            c.eq_vec(c.add_mod(c.add_mod(W2[t], s1v(W1[t-2])), W1[t-7]),
                     c.add_mod(c.add_mod(W1[t], s1v(W2[t-2])), W2[t-7]))
    elif mode == "L9_causal_no_sched":
        t0_s = 31
        W1 = {t: c.vec(64) for t in range(31, 40)}; W2 = {t: c.vec(64) for t in range(31, 40)}
        c.eq_vec(W2[31], c.add_const(W1[31], 1 << b))
    Ax = {t: c.vec(64) for t in range(t0_s - 4, 40)}; Ex = {t: c.vec(64) for t in range(t0_s - 4, 40)}
    Ay = {t: (c.vec(64) if t0_s <= t <= 35 else Ax[t]) for t in range(t0_s - 4, 40)}
    Ey = {t: (c.vec(64) if t0_s <= t <= 35 else Ex[t]) for t in range(t0_s - 4, 40)}
    for t in range(t0_s, 40):
        kt = K512[t]
        for Vx, Vy, Wt in [(Ax, Ex, W1[t]), (Ay, Ey, W2[t])]:
            S1e = c.xor3_vec(c.ror_vec(Vy[t-1],14), c.ror_vec(Vy[t-1],18), c.ror_vec(Vy[t-1],41))
            T1 = c.add_mod(c.add_mod(Vy[t-4], S1e), c.add_mod(c.ch_vec(Vy[t-1], Vy[t-2], Vy[t-3]), c.add_const(Wt, kt)))
            S0a = c.xor3_vec(c.ror_vec(Vx[t-1],28), c.ror_vec(Vx[t-1],34), c.ror_vec(Vx[t-1],39))
            T2 = c.add_mod(S0a, c.maj_vec(Vx[t-1], Vx[t-2], Vx[t-3]))
            c.eq_vec(Vx[t], c.add_mod(T1, T2)); c.eq_vec(Vy[t], c.add_mod(Vx[t-4], T1))
    drat = f"/tmp/w153c_s512_{mode}_b{b}.drat" if mode != "L9_causal_no_sched" else None
    t0 = time.time()
    st = solve_and_certify(c, f"SHA512 {mode} b={b}", drat_out=drat, tlim=tlim)
    dt = time.time() - t0
    if drat and os.path.exists(drat): os.remove(drat)
    return {"mode": mode, "b": b, "status": st, "sec": round(dt, 2), "drat": bool(drat and st == "UNSAT")}

if __name__ == "__main__":
    tasks = (
        [("L9_causal_no_sched", 63, 20)]
        + [("L9", b, 50) for b in (38, 39, 40, 41, 42, 48, 55, 60, 61, 62, 63)]
        + [("L10_sparse", b, 50) for b in (39, 40, 42, 55, 62, 63)]
    )
    with ProcessPoolExecutor(max_workers=18) as ex:
        out = list(ex.map(run_sha512_tail, tasks))
    json.dump(out, open("wave153c_RESULTS.json", "w"), indent=2)
    for r in out: print(" ", r, flush=True)
    print("WAVE153C_DONE", flush=True)
