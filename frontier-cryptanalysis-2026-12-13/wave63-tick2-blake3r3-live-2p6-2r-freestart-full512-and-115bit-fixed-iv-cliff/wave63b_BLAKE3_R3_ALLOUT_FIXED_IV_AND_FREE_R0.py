#!/usr/bin/env python3
"""
WAVE 63B (TICK #2 — ALL-OUT ASSAULT ON REAL FIXED-IV BLAKE3-r3!!):
We JUST discovered in Wave 63A:
  - Δm[13] = 0x80000000 has W(R1_Diag + R2_Col + R2_Diag) = 0 (PROB 1.000!!)
  - Δm[13] = 0x80000000 has W(R1_Col + R1_Diag + R2_Col + R2_Diag) = 6 (PROB 2^-6!!)
  - AND m[13] doesn't even enter R0 until the VERY LAST HALF-G of R0_Diag (W(R0) = 1!!)!
NOW TEST:
  1. REAL FIXED-IV BLAKE3-r3 (hr = 1..6, Δv_{0.5} == 0, Δm in {8..15} so R0_Col has Δ == 0 EXACTLY!!):
     - {13}, {10}, {10, 13}, {10, 13, 8, 11}, {8..15} at W <= 48, 64, 80, 96, 112, 124!
  2. ALSO test REAL FIXED-IV BLAKE3-r3 with `W(R0)` & `W(R1_Col)` EXCLUDED from the cap
     (measuring ONLY `W(R1_Diag + R2)` while keeping `Δv_0 == 0` exact through R0 + R1_Col —
      because `m[0..15]` give 512 free message bits to absorb R0 + R1_Col via message modification!!)!
  3. ALSO test `freeR0` (hr = 2..6) minimum exact W (is W = 6 global minimum? Test W <= 4, 5, 6)!
"""
import subprocess
from concurrent.futures import ProcessPoolExecutor
from wave55b_lib import CNF, run_kissat
from wave63a_BLAKE3_R3_ZERO_R2_OFFENSE import build_blake3_tail, extract_trail, perm_schedule, add_G_xdp

def build_blake3_r3_weighted_tail(count_from_hr, w_cap, active_m_words=None, require_zero_v25=False):
    """
    EXACT REAL FIXED-IV BLAKE3-r3 (Δv_0 == 0 through ALL 6 half-rounds hr=0..5!!),
    counting xdp^+ weight ONLY from `count_from_hr` onward (e.g., count_from_hr=0 counts ALL 3 rounds;
    count_from_hr=2 counts R1+R2 while enforcing REAL FIXED-IV compatibility through R0;
    count_from_hr=3 counts ONLY R1_Diag+R2 while enforcing REAL FIXED-IV compatibility through R0+R1_Col!!).
    """
    cnf = CNF()
    m = [cnf.vec() for _ in range(16)]
    if active_m_words is not None:
        for i in range(16):
            if i not in active_m_words: cnf.fix_vec0(m[i])
        cnf.add(*[b for i in active_m_words for b in m[i]])
    else:
        cnf.add(*[b for i in range(16) for b in m[i]])
    v = [cnf.vec() for _ in range(16)]
    for i in range(16): cnf.fix_vec0(v[i]) # REAL FIXED IV Δv_0 == 0!!
    w_all = []; w_tail = []
    end_hr = 5 if require_zero_v25 else 6
    for hr in range(0, end_hr):
        r = hr // 2; sched = perm_schedule(r)
        wv = []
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
        w_all.append((hr, wv))
        if hr >= count_from_hr: w_tail.extend(wv)
    if require_zero_v25:
        for i in range(16): cnf.fix_vec0(v[i])
    else:
        for i in range(8): cnf.eq_vec(v[i], v[i+8])
    if w_cap is not None:
        cnf.add_at_most_k(w_tail, w_cap)
    return cnf, m, w_all

def run_job(job):
    name, cfh, wc, mset, z25, to = job
    tag = f"w63b_{name}"
    cnf, m, w_all = build_blake3_r3_weighted_tail(cfh, wc, mset, z25)
    st, dt, _ = run_kissat(cnf, tag, timeout=to)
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
        hr_ws = [sum(vs[w] for w in wv) for _, wv in w_all]
        info = (sum(hr_ws), hr_ws, sum(hr_ws[cfh:]), mnz)
    return (name, st, dt, info)

if __name__ == "__main__":
    print("=== WAVE 63B (TICK #2): REAL FIXED-IV BLAKE3-r3 FULL & MESSAGE-MODIFICATION TRAIL HUNT ===", flush=True)
    jobs = [
        # 1. Exact fixed-IV BLAKE3-r3 with Δm = {13} ONLY! (count_from_hr=0 -> ALL 3 rounds!)
        ("fixIV_m13_z25_inf",  0, None, {13},       True,  45),
        ("fixIV_m13_fold_w60", 0, 60,   {13},       False, 45),
        ("fixIV_m13_fold_w96", 0, 96,   {13},       False, 45),
        ("fixIV_m13_fold_w124",0, 124,  {13},       False, 45),
        # 2. Exact fixed-IV BLAKE3-r3 with {10, 13} and {3, 7, 10, 13} (R2_Diag W=0 FREE!):
        ("fixIV_10_13_z25_inf",0, None, {10,13},    True,  45),
        ("fixIV_10_13_w96",    0, 96,   {10,13},    False, 45),
        ("fixIV_4w_z25_w80",   0, 80,   {3,7,10,13},True,  45),
        ("fixIV_4w_z25_w120",  0, 120,  {3,7,10,13},True,  45),
        # 3. MESSAGE-MODIFICATION MODE (REAL FIXED-IV Δv_0==0, cap ONLY W(R1+R2) [cfh=2] or W(R1_Diag+R2) [cfh=3]!!):
        ("mmR0_m13_tail20",    2, 20,   {13},       False, 45),
        ("mmR0_4w_tail20",     2, 20,   {3,7,10,13},True,  45),
        ("mmR0_4w_tail40",     2, 40,   {3,7,10,13},True,  45),
        ("mmR0_all_tail32",    2, 32,   None,       False, 45),
        ("mmR01c_m13_tail10",  3, 10,   {13},       False, 45),
        ("mmR01c_4w_tail10",   3, 10,   {3,7,10,13},True,  45),
        ("mmR01c_all_tail16",  3, 16,   None,       False, 45),
        ("mmR01c_all_tail32",  3, 32,   None,       False, 45),
    ]
    with ProcessPoolExecutor(max_workers=16) as ex:
        for name, st, dt, info in ex.map(run_job, jobs):
            print(f"  [{name:20s}]: {st:7s} ({dt:5.2f}s)", flush=True)
            if info:
                wtot, hws, wtail, mnz = info
                print(f"    *** REAL FIXED-IV BLAKE3-r3 HIT!! W_TOT={wtot} | W_TAIL={wtail} | per_HR={hws} | Δm={mnz} ***", flush=True)
