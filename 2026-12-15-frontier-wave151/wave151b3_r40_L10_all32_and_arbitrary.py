import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify
from sha2_naf_schedule_sat import _sha2_consts, sigma_lin

_, K256 = _sha2_consts(32)

def run_job(task):
    tag, kind, val, tlim = task
    c = CNF()
    W1 = {t: c.vec(32) for t in range(30, 40)}; W2 = {t: c.vec(32) for t in range(30, 40)}
    s1v = lambda x: sigma_lin(c, x, 17, 19, 10)
    if kind == "bit":
        c.eq_vec(W2[30], c.add_const(W1[30], 1 << val))
    elif kind in ("arbitrary", "causal_free_sched"):
        c.neq_vec(W1[30], W2[30])
    if kind != "causal_free_sched":
        c.eq_vec(W1[31], W2[31]); c.eq_vec(W1[32], W2[32])
        for t in (33, 34, 35, 36):
            c.eq_vec(c.add_mod(W2[t], s1v(W1[t-2])), c.add_mod(W1[t], s1v(W2[t-2])))
        for t in (37, 38, 39):
            c.eq_vec(c.add_mod(c.add_mod(W2[t], s1v(W1[t-2])), W1[t-7]),
                     c.add_mod(c.add_mod(W1[t], s1v(W2[t-2])), W2[t-7]))
    Ax = {t: c.vec(32) for t in range(26, 40)}; Ex = {t: c.vec(32) for t in range(26, 40)}
    Ay = {t: (c.vec(32) if 30 <= t <= 35 else Ax[t]) for t in range(26, 40)}
    Ey = {t: (c.vec(32) if 30 <= t <= 35 else Ex[t]) for t in range(26, 40)}
    for t in range(30, 40):
        kt = K256[t]
        for Vx, Vy, Wt in [(Ax, Ex, W1[t]), (Ay, Ey, W2[t])]:
            S1e = c.xor3_vec(c.ror_vec(Vy[t-1],6), c.ror_vec(Vy[t-1],11), c.ror_vec(Vy[t-1],25))
            T1 = c.add_mod(c.add_mod(Vy[t-4], S1e), c.add_mod(c.ch_vec(Vy[t-1], Vy[t-2], Vy[t-3]), c.add_const(Wt, kt)))
            S0a = c.xor3_vec(c.ror_vec(Vx[t-1],2), c.ror_vec(Vx[t-1],13), c.ror_vec(Vx[t-1],22))
            T2 = c.add_mod(S0a, c.maj_vec(Vx[t-1], Vx[t-2], Vx[t-3]))
            c.eq_vec(Vx[t], c.add_mod(T1, T2)); c.eq_vec(Vy[t], c.add_mod(Vx[t-4], T1))
    drat = f"/tmp/w151b3_{tag}.drat" if kind in ("arbitrary",) else None
    t0 = time.time()
    st = solve_and_certify(c, f"r40 L=10 {tag}", drat_out=drat, tlim=tlim)
    dt = time.time() - t0
    if drat and os.path.exists(drat): os.remove(drat)
    return {"tag": tag, "status": st, "sec": round(dt, 2), "drat": bool(drat and st == "UNSAT")}

if __name__ == "__main__":
    tasks = (
        [("causal_no_sched", "causal_free_sched", 0, 20)]
        + [("ARBITRARY_2pow32_dW30", "arbitrary", 0, 60)]
        + [(f"b{b:02d}", "bit", b, 30) for b in range(23)]
    )
    with ProcessPoolExecutor(max_workers=25) as ex:
        out = list(ex.map(run_job, tasks))
    json.dump(out, open("wave151b3_RESULTS.json", "w"), indent=2)
    unsats = sum(1 for r in out if r["tag"].startswith("b") and r["status"] == "UNSAT")
    print(f"\nSUMMARY: causal={out[0]} | ARBITRARY_2^32={out[1]} | b0..22 UNSAT={unsats}/23!", flush=True)
    for r in out:
        if r["status"] != "UNSAT" or not r["tag"].startswith("b"): print(" ", r, flush=True)
