#!/usr/bin/env python3
"""
WAVE 63D (TICK #2): Real Fixed-IV BLAKE3-r3 Assault on the R2_Col MSB Subspace!
1. Restrict Δm[i] to {0, 0x80000000} for i in R2_Col = {2, 3, 4, 7, 10, 12, 13, 14} (so R2_Diag has Δm == 0!).
2. Hunt for REAL FIXED-IV (Δv_0 == 0!) BLAKE3-r3 trails minimizing W(R1_Col + R1_Diag + R2_Col) [cfh=2]
   AND full W(R0 + R1 + R2) [cfh=0] — trying directly to beat 2^128 on real fixed-IV BLAKE3-r3!!
3. Also test W = INF (weight-independent!) on {3,7}, {10,13}, {3,7,10,13}, and ALL 8 R2_Col words with Δv_{2.5} == 0!
"""
import subprocess
from concurrent.futures import ProcessPoolExecutor
from wave55b_lib import CNF, run_kissat
from wave63a_BLAKE3_R3_ZERO_R2_OFFENSE import perm_schedule, add_G_xdp

def build_msb_r3(cfh, w_cap, m_allowed, msb_only=True, require_z25=True):
    cnf = CNF()
    m = [cnf.vec() for _ in range(16)]
    for i in range(16):
        if i not in m_allowed:
            cnf.fix_vec0(m[i])
        elif msb_only:
            for b in range(31): cnf.fix0(m[i][b])
    cnf.add(*[m[i][31] if msb_only else b for i in m_allowed for b in ([m[i][31]] if msb_only else m[i])])
    v = [cnf.vec() for _ in range(16)]
    for i in range(16): cnf.fix_vec0(v[i]) # REAL FIXED IV!
    w_all = []; w_tail = []
    end_hr = 5 if require_z25 else 6
    for hr in range(0, end_hr):
        r = hr // 2; sched = perm_schedule(r); wv = []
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
        w_all.append(wv)
        if hr >= cfh: w_tail.extend(wv)
    if require_z25:
        for i in range(16): cnf.fix_vec0(v[i])
    else:
        for i in range(8): cnf.eq_vec(v[i], v[i+8])
    if w_cap is not None:
        cnf.add_at_most_k(w_tail, w_cap)
    return cnf, m, w_all

def run_job(job):
    name, cfh, wc, mset, msbo, z25, to = job
    tag = f"w63d_{name}"
    cnf, m, w_all = build_msb_r3(cfh, wc, mset, msbo, z25)
    st, dt, dok = run_kissat(cnf, tag, timeout=to, check_drat=(name in ("z25_inf_10_13","z25_inf_3_7")))
    info = None
    if st == "SAT":
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"/tmp/w55bf_{tag}.cnf"], capture_output=True, text=True)
        vs = {}
        for ln in res.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    v = int(tok)
                    if v != 0: vs[abs(v)] = 1 if v > 0 else 0
        def val(vec): return sum((vs[vec[i]] << i) for i in range(32))
        mnz = {i: f"0x{val(m[i]):08x}" for i in range(16) if val(m[i])}
        hws = [sum(vs[w] for w in wv) for wv in w_all]
        info = (sum(hws), sum(hws[cfh:]), hws, mnz)
    return (name, st, dt, dok, info)

if __name__ == "__main__":
    R2C = {2,3,4,7,10,12,13,14}
    jobs = [
        # 1. Exact W=INF (weight-independent!) tests on real fixed-IV BLAKE3-r3 hitting Δv_{2.5}==0!
        ("z25_inf_10_13",    0, None, {10,13},       False, True, 30),
        ("z25_inf_3_7",      0, None, {3,7},         False, True, 30),
        ("z25_inf_4w_mx",    0, None, {3,7,10,13},   False, True, 30),
        ("z25_inf_8w_r2c",   0, None, R2C,           True,  True, 30),
        # 2. Real fixed-IV MSB-R2_Col: minimize W(R1+R2) [cfh=2] (absorbing R0 with 512 free message bits!)
        ("msb_r2c_cfh2_w24", 2, 24,   R2C,           True,  True, 45),
        ("msb_r2c_cfh2_w40", 2, 40,   R2C,           True,  True, 45),
        ("msb_r2c_cfh2_w60", 2, 60,   R2C,           True,  True, 45),
        ("msb_r2c_cfh2_w80", 2, 80,   R2C,           True,  True, 45),
        ("msb_r2c_cfh2_w100",2, 100,  R2C,           True,  True, 45),
        ("msb_r2c_cfh2_w120",2, 120,  R2C,           True,  True, 45),
        # 3. Also test ALL 16 words MSB-only with cfh=2 (W(R1+R2)!) and cfh=3 (W(R1_Diag+R2)!)
        ("msb_16w_cfh2_w60", 2, 60,   set(range(16)),True,  False,45),
        ("msb_16w_cfh2_w96", 2, 96,   set(range(16)),True,  False,45),
        ("msb_16w_cfh3_w0",  3, 0,    set(range(16)),True,  False,30),
        ("msb_16w_cfh3_w4",  3, 4,    set(range(16)),True,  False,30),
        # 4. Real fixed-IV FULL 3-round W(R0+R1+R2) [cfh=0] on MSB-R2_Col:
        ("msb_r2c_full_w80", 0, 80,   R2C,           True,  True, 45),
        ("msb_r2c_full_w120",0, 120,  R2C,           True,  True, 45),
    ]
    print("=== WAVE 63D: REAL FIXED-IV BLAKE3-r3 MSB-R2_Col OFFENSIVE ASSAULT ===", flush=True)
    with ProcessPoolExecutor(max_workers=16) as ex:
        for name, st, dt, dok, info in ex.map(run_job, jobs):
            print(f"  [{name:18s}]: {st:7s} ({dt:5.2f}s){dok}", flush=True)
            if info:
                wt, wtl, hws, mnz = info
                print(f"    *** HIT!! W_TOT={wt} | W_TAIL={wtl} | per_HR={hws} | Δm={mnz} ***", flush=True)
