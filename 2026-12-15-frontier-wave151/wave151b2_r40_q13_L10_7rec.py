import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify
from sha2_naf_schedule_sat import _sha2_consts, sigma_lin

_, K256 = _sha2_consts(32)

def solve_one(task):
    # q >= 13 quiet zone W[17..29] == 0 -> reignite at t=30 (L=10 Steps 30..39):
    # Exact 7 recurrences on W[33..39]:
    #   t=33,34,35,36: ΔW[t] = Δs1(W[t-2])  (t-16 in 17..20, t-15 in 18..21, t-7 in 26..29 ALL in [17..29]==0!!)
    #   t=37,38,39:    ΔW[t] = Δs1(W[t-2]) + ΔW[t-7]
    # Also test sparse reignition ΔW[31]==0 (which forces ΔW[33]==0 too!) AND general ΔW[31] free!
    mode, b, tlim = task
    c = CNF()
    W1 = {t: c.vec(32) for t in range(30, 40)}; W2 = {t: c.vec(32) for t in range(30, 40)}
    s1v = lambda x: sigma_lin(c, x, 17, 19, 10)
    c.eq_vec(W2[30], c.add_const(W1[30], 1 << b))
    if mode == "w31_zero":
        c.eq_vec(W1[31], W2[31]) # forces ΔW[33]=0, ΔW[35]=0!
    elif mode == "w31_32_zero":
        c.eq_vec(W1[31], W2[31]); c.eq_vec(W1[32], W2[32]) # forces ΔW[33..36]==0, ΔW[37]=ΔW[30]=+2^b, ΔW[38]=0, ΔW[39]=Δs1(W[37])!!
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
    drat = f"/tmp/w151b2_{mode}_b{b}.drat" if mode == "w31_32_zero" else None
    t0 = time.time()
    st = solve_and_certify(c, f"r40 q>=13 L=10(7rec) {mode} b={b}", drat_out=drat, tlim=tlim)
    dt = time.time() - t0
    if drat and os.path.exists(drat): os.remove(drat)
    return {"mode": mode, "b": b, "status": st, "sec": round(dt, 2), "drat": bool(drat and st == "UNSAT")}

if __name__ == "__main__":
    tasks = (
        [("w31_32_zero", b, 50) for b in range(23, 32)]
        + [("w31_zero", b, 50) for b in (28, 29, 30, 31)]
        + [("general", b, 50) for b in (30, 31)]
    )
    with ProcessPoolExecutor(max_workers=15) as ex:
        out = list(ex.map(solve_one, tasks))
    json.dump(out, open("wave151b2_RESULTS.json", "w"), indent=2)
    for r in out: print(" ", r, flush=True)
    print("WAVE151B2_DONE", flush=True)
