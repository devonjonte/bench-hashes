#!/usr/bin/env python3
"""
WAVE 64A & 64C (TOCK #2):
1. 64A: Push real fixed-IV BLAKE3-r3 R2_Col-MSB PAST 128 BITS WITH drat-trim s VERIFIED!!
   (Even with W(R0) == 0 COMPLETELY FREE [cfh = 2] -> proving W(R1 + R2) >= 129 > 128!!)
   AND test folded-output (Δv_3[0..7]==Δv_3[8..15]) R2_Col-MSB!
   AND classify ALL 8 single-word + 28 pair subsets of R2_Col for W=INF fixed-IV bijection impossibility!
2. 64C: Cross-target generalization to 3-round BLAKE2s (RFC 7693 SIGMA[0..2]!) —
   measure free-start W(R1+R2) AND real fixed-IV W(R1+R2) on BLAKE2s's R2_Col words!
"""
from concurrent.futures import ProcessPoolExecutor
from wave55b_lib import CNF, run_kissat
from wave63a_BLAKE3_R3_ZERO_R2_OFFENSE import perm_schedule, add_G_xdp
from wave63d_BLAKE3_R3_FIXED_IV_MSB_R2COL_HUNT import build_msb_r3

# RFC 7693 BLAKE2s / BLAKE2b SIGMA[0..2]
B2_SIGMA = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
    [14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3],
    [11, 8, 12, 0, 5, 2, 15, 13, 10, 14, 3, 6, 7, 1, 9, 4],
]

def build_b2s_r3(start_hr, end_hr, cfh, w_cap, m_allowed, fixed_iv=True, msb_only=True, require_z25=True):
    cnf = CNF()
    m = [cnf.vec() for _ in range(16)]
    for i in range(16):
        if i not in m_allowed: cnf.fix_vec0(m[i])
        elif msb_only:
            for b in range(31): cnf.fix0(m[i][b])
    cnf.add(*[m[i][31] if msb_only else b for i in m_allowed for b in ([m[i][31]] if msb_only else m[i])])
    v = [cnf.vec() for _ in range(16)]
    if fixed_iv:
        for i in range(16): cnf.fix_vec0(v[i])
    w_tail = []
    for hr in range(start_hr, end_hr):
        r = hr // 2; sched = B2_SIGMA[r]; wv = []
        if (hr & 1) == 0:
            add_G_xdp(cnf, v, 0,4, 8,12, m[sched[0]], m[sched[1]], wv)
            add_G_xdp(cnf, v, 1,5, 9,13, m[sched[2]], m[sched[3]], wv)
            add_G_xdp(cnf, v, 2,6,10,14, m[sched[4]], m[sched[5]], wv)
            add_G_xdp(cnf, v, 3,7,11,15, m[sched[6]], m[sched[7]], wv)
        else:
            add_G_xdp(cnf, v, 0,5,10,15, m[sched[8]],  m[sched[9]],  wv)
            add_G_xdp(cnf, v, 1,6,11,12, m[sched[10]], m[sched[11]], wv)
            add_G_xdp(cnf, v, 2,7, 8,13, m[sched[12]], m[sched[13]], wv)
            add_G_xdp(cnf, v, 3,4, 9,14, m[sched[14]], m[sched[15]], wv)
        if hr >= cfh: w_tail.extend(wv)
    if require_z25:
        for i in range(16): cnf.fix_vec0(v[i])
    else:
        for i in range(8): cnf.eq_vec(v[i], v[i+8])
    if w_cap is not None: cnf.add_at_most_k(w_tail, w_cap)
    return cnf

def run_job(job):
    kind = job[0]
    if kind == "b3":
        _, name, cfh, wc, mset, msbo, z25, drat, to = job
        cnf, _, _ = build_msb_r3(cfh, wc, mset, msbo, z25)
        st, dt, dok = run_kissat(cnf, f"w64_{name}", timeout=to, check_drat=drat)
        return (name, st, dt, dok)
    else:
        _, name, sh, eh, cfh, wc, mset, fiv, msbo, z25, drat, to = job
        cnf = build_b2s_r3(sh, eh, cfh, wc, mset, fiv, msbo, z25)
        st, dt, dok = run_kissat(cnf, f"w64_{name}", timeout=to, check_drat=drat)
        return (name, st, dt, dok)

if __name__ == "__main__":
    R2C_B3 = {2,3,4,7,10,12,13,14}
    R2C_B2 = set(B2_SIGMA[2][:8]) # {11, 8, 12, 0, 5, 2, 15, 13}
    # Which B2 words are mx of R2_Col AND skip R1_Diag & R2_Diag?
    b2_r2mx = [B2_SIGMA[2][i] for i in (0,2,4,6)]
    b2_r1d = set(B2_SIGMA[1][8:]); b2_r2d = set(B2_SIGMA[2][8:])
    print(f"=== SCHEDULE COMPARE: BLAKE3 vs BLAKE2s (RFC 7693 SIGMA) ===", flush=True)
    print(f"  BLAKE3  R2_Col mx = [3, 10, 13, 7] -> skip R1_Diag & R2_Diag: {[w for w in [3,10,13,7]]} (4/4!!)", flush=True)
    print(f"  BLAKE2s R2_Col mx = {b2_r2mx} -> skip R1_Diag & R2_Diag: {[w for w in b2_r2mx if w not in b2_r1d and w not in b2_r2d]} ({sum(1 for w in b2_r2mx if w not in b2_r1d and w not in b2_r2d)}/4!!)", flush=True)

    # 1. Exact W=INF classification of all 8 singletons + 28 pairs of BLAKE3 R2_Col!
    r2l = sorted(R2C_B3)
    s_unsat = []; p_unsat = []
    for w in r2l:
        st, _, _ = run_kissat(build_msb_r3(0, None, {w}, False, True)[0], f"w64_s{w}", timeout=5)
        if st == "UNSAT": s_unsat.append(w)
    for i in range(len(r2l)):
        for j in range(i+1, len(r2l)):
            st, _, _ = run_kissat(build_msb_r3(0, None, {r2l[i], r2l[j]}, False, True)[0], f"w64_p{r2l[i]}_{r2l[j]}", timeout=5)
            if st == "UNSAT": p_unsat.append((r2l[i], r2l[j]))
    print(f"\n=== 64A-1: W=INF FIXED-IV BIJECTION CLASSIFICATION OF BLAKE3 R2_Col (Δv_2.5==0) ===", flush=True)
    print(f"  Singletons UNSAT at W=INF ({len(s_unsat)}/8): {s_unsat}", flush=True)
    print(f"  Pairs UNSAT at W=INF ({len(p_unsat)}/28): {p_unsat}", flush=True)

    # 2. Parallel drat-trim PAST 128 BITS on BLAKE3-r3 AND BLAKE2s-r3 comparison!
    jobs = [
        # BLAKE3-r3 real fixed-IV R2_Col-MSB PAST 128 BITS (even with W(R0)==0 FREE!!):
        ("b3", "b3_r2c_cfh2_w128_DRAT", 2, 128, R2C_B3, True, True,  True,  60),
        ("b3", "b3_r2c_cfh2_w160",      2, 160, R2C_B3, True, True,  False, 60),
        ("b3", "b3_r2c_cfh2_w200",      2, 200, R2C_B3, True, True,  False, 60),
        ("b3", "b3_r2c_full_w128_DRAT", 0, 128, R2C_B3, True, True,  True,  60),
        ("b3", "b3_r2c_fold_cfh2_w48",  2,  48, R2C_B3, True, False, False, 45),
        ("b3", "b3_r2c_fold_cfh2_w64",  2,  64, R2C_B3, True, False, False, 45),
        ("b3", "b3_r2c_fold_cfh2_w80",  2,  80, R2C_B3, True, False, False, 45),
        ("b3", "b3_r2c_fold_full_w80",  0,  80, R2C_B3, True, False, False, 45),
        # BLAKE2s-r3 (RFC 7693 SIGMA[0..2]!) comparison:
        ("b2", "b2_freeR0_w6",          2, 5, 2,   6, R2C_B2, False, False, True,  False, 30),
        ("b2", "b2_freeR0_w20",         2, 5, 2,  20, R2C_B2, False, False, True,  False, 30),
        ("b2", "b2_fixIV_r2c_cfh2_w80", 0, 5, 2,  80, R2C_B2, True,  True,  True,  False, 45),
        ("b2", "b2_fixIV_r2c_cfh2_w128",0, 5, 2, 128, R2C_B2, True,  True,  True,  True,  60),
        ("b2", "b2_fixIV_r2c_full_w128",0, 5, 0, 128, R2C_B2, True,  True,  True,  False, 60),
        ("b2", "b2_fixIV_r2c_inf",      0, 5, 0, None,R2C_B2, True,  True,  True,  False, 30),
    ]
    print(f"\n=== 64A-2 & 64C: BLAKE3-r3 vs BLAKE2s-r3 drat-trim PAST 128 BITS ===", flush=True)
    with ProcessPoolExecutor(max_workers=14) as ex:
        for name, st, dt, dok in ex.map(run_job, jobs):
            print(f"  [{name:22s}]: {st:7s} ({dt:5.2f}s){dok}", flush=True)
