#!/usr/bin/env python3
"""
WAVE 68C (TOCK 4 — EXACT drat-trim PROOF OF THE BLINCS 2.0r Π_THF 32B vs. 64B W2 CLIFF!):
Encode exact 2.0r (HR=4) and 2.5r (HR=5) folded BLINCS Π_THF (`v[0..7]` fixed PK, `v[12..13]` fixed tweak,
active message difference in `m[0..7]` (<= 32 B) vs `m[8..15]` (64 B), folded output `Z[i] = v[i] ^ v[i+8]`
with `ΔZ == 0` for SM-TCR collision OR arbitrary `ΔZ != 0` with low `W_xdp`!)!
Check:
  1. 2.0r folded BLINCS `|B| <= 32 B` (`m[0..7]` arbitrary, `ΔZ == 0` SM-TCR collision!): W_xdp <= 24, 32, 40 UNSAT [drat-trim]!
  2. 2.0r folded BLINCS `|B| = 64 B` (`m[9]` alone, `ΔZ` ANY with `hw(ΔZ) <= 2` / `W_xdp`!): compare exact min `W_xdp` of `m[9]` vs `m[0..7]`!
  3. 2.5r folded BLINCS `|B| = 64 B` (`m[9]` alone, `ΔZ == 0`): `W_xdp <= 32` UNSAT [drat-trim]!
"""
from concurrent.futures import ProcessPoolExecutor
from wave55b_lib import CNF, run_kissat

B3_PERM = [2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8]

def build_blincs_thf_xdp(active_m_words, w_cap, half_rounds, zero_fold=True):
    cnf = CNF()
    # Initial state v[0..15]: all 0 difference (fixed PK and fixed tweak!)
    v = [cnf.vec(32) for _ in range(16)]
    for i in range(16): cnf.fix_vec0(v[i])
    # Message block m[0..15]: active only in active_m_words
    m = [cnf.vec(32) for _ in range(16)]
    nz = []
    for i in range(16):
        if i in active_m_words: nz.extend(m[i])
        else: cnf.fix_vec0(m[i])
    cnf.add(*nz)
    wvars = []
    def g_step(a, b, c, d, mx, my):
        t1 = cnf.vec(32); cnf.xdp_add(v[a], v[b], t1, wvars)
        va1 = cnf.vec(32); cnf.xdp_add(t1, mx, va1, wvars)
        vd1 = cnf.ror_vec(cnf.xor_vec(v[d], va1), 16)
        vc1 = cnf.vec(32); cnf.xdp_add(v[c], vd1, vc1, wvars)
        vb1 = cnf.ror_vec(cnf.xor_vec(v[b], vc1), 12)
        t2 = cnf.vec(32); cnf.xdp_add(va1, vb1, t2, wvars)
        va2 = cnf.vec(32); cnf.xdp_add(t2, my, va2, wvars)
        vd2 = cnf.ror_vec(cnf.xor_vec(vd1, va2), 8)
        vc2 = cnf.vec(32); cnf.xdp_add(vc1, vd2, vc2, wvars)
        vb2 = cnf.ror_vec(cnf.xor_vec(vb1, vc2), 7)
        v[a], v[b], v[c], v[d] = va2, vb2, vc2, vd2

    cur_m = list(m)
    for hr in range(half_rounds):
        if hr % 2 == 0:
            g_step(0,4, 8,12, cur_m[0],cur_m[1]); g_step(1,5, 9,13, cur_m[2],cur_m[3])
            g_step(2,6,10,14, cur_m[4],cur_m[5]); g_step(3,7,11,15, cur_m[6],cur_m[7])
        else:
            g_step(0,5,10,15, cur_m[8],cur_m[9]);  g_step(1,6,11,12, cur_m[10],cur_m[11])
            g_step(2,7, 8,13, cur_m[12],cur_m[13]); g_step(3,4, 9,14, cur_m[14],cur_m[15])
            cur_m = [cur_m[B3_PERM[i]] for i in range(16)]
    if zero_fold:
        # Folded output Z[i] = v[i] ^ v[i+8] == 0 (SM-TCR collision!)
        for i in range(8):
            cnf.eq_vec(v[i], v[i+8])
    cnf.add_at_most_k(wvars, w_cap)
    return cnf

def run_job(args):
    name, active, wcap, hr, zf, drat, to = args
    cnf = build_blincs_thf_xdp(active, wcap, hr, zero_fold=zf)
    st, dt, dv = run_kissat(cnf, f"w68c_{name}", timeout=to, check_drat=drat)
    return (name, hr, wcap, zf, st, dt, dv)

if __name__ == "__main__":
    print("\n=== 68C: EXACT Kissat + drat-trim BLINCS Π_THF 32B (m[0..7]) vs 64B (m[9]) W2 SEPARATION ===", flush=True)
    jobs = [
        # Causal check: 1.0r (HR=2) m[9] unconstrained W<=0 MUST BE SAT!
        ("causal_hr2_m9_w0",    [9],          0, 2, False, False, 15),
        # 2.0r (HR=4) ANY folded output (distinguisher / differential trail): m[9] vs m[0..7]!
        ("hr4_any_m9_w2",       [9],          2, 4, False, False, 20),
        ("hr4_any_m9_w1",       [9],          1, 4, False, True,  20),
        ("hr4_any_m0to7_w10",   list(range(8)), 10, 4, False, True,  40),
        ("hr4_any_m0to7_w14",   list(range(8)), 14, 4, False, True,  40),
        ("hr4_any_m0to7_w18",   list(range(8)), 18, 4, False, False, 40),
        # 2.0r (HR=4) SM-TCR collision (ΔZ == 0): m[0..7] (all 32 B!) vs m[9] (64 B)!
        ("hr4_coll_m0to7_w28",  list(range(8)), 28, 4, True,  True,  45),
        ("hr4_coll_m0to7_w36",  list(range(8)), 36, 4, True,  False, 45),
        ("hr4_coll_m9_w28",     [9],         28, 4, True,  True,  45),
        # 2.5r (HR=5) ANY folded output on m[9]: compare against 2.0r m[9]'s W=2!
        ("hr5_any_m9_w12",      [9],         12, 5, False, True,  45),
        ("hr5_any_m9_w18",      [9],         18, 5, False, False, 45),
    ]
    with ProcessPoolExecutor(max_workers=11) as ex:
        for name, hr, wc, zf, st, dt, dv in ex.map(run_job, jobs):
            mode = "SM-TCR(ΔZ=0)" if zf else "ANY-TRAIL   "
            print(f"  [{name:20s}] {hr*0.5:.1f}r {mode} W<={wc:2d}: {st:7s} ({dt:5.2f}s) {dv}", flush=True)
