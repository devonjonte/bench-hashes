#!/usr/bin/env python3
"""
WAVE 63A (TICK #2 — PURE OFFENSE ON BLAKE3-r3!):
Test our brand-new {m[3], m[7], m[10], m[13]} Zero-R2-Cost (W(R2)==0!) diagonal-skipping backdoor!
1. Causal SAT check: R2 with {m[3],m[7],m[10],m[13]} MUST give W(R2) == 0 SAT in <0.1s!
2. Prong A1: Exact minimum W(R1_Diag) for {m[3],m[7],m[10],m[13]} hitting W(R2)==0 (Δv_{2.5}==0)!
   (Remember: R0 + R1_Col have 512 free message bits -> if W(R1_Diag) is tiny, we check R1_Col+R0 connector!)
3. Prong A2: Exact minimum W(R1_Col + R1_Diag + R2) (FULL 2.0-round free-R0!) for:
   - {m[3], m[7]} (skips ALL 3 diagonal half-rounds!)
   - {m[3], m[7], m[10], m[13]} (Zero-R2 & folded-R2!)
   - UNRESTRICTED all 16 message words Δm != 0!
4. Prong B: Real Fixed-IV 3-round BLAKE3-r3 (Δv_0 == 0) on {m[3], m[7]} and {m[3], m[7], m[10], m[13]}!
"""
import subprocess, time
from concurrent.futures import ProcessPoolExecutor
from wave55b_lib import CNF, run_kissat

SIGMA = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]
def perm_schedule(r):
    p = list(range(16))
    for _ in range(r): p = [p[SIGMA[i]] for i in range(16)]
    return p

def ror_vec(A, n): return [A[(i+n)%32] for i in range(32)]

def add_G_xdp(cnf, v, a, b, c, d, mx, my, wvars):
    # a = (a + b) + mx
    t1 = cnf.vec(); cnf.xdp_add(v[a], v[b], t1, wvars)
    a1 = cnf.vec(); cnf.xdp_add(t1, mx, a1, wvars)
    d1 = ror_vec(cnf.xor_vec(v[d], a1), 16)
    c1 = cnf.vec(); cnf.xdp_add(v[c], d1, c1, wvars)
    b1 = ror_vec(cnf.xor_vec(v[b], c1), 12)
    t2 = cnf.vec(); cnf.xdp_add(a1, b1, t2, wvars)
    a2 = cnf.vec(); cnf.xdp_add(t2, my, a2, wvars)
    d2 = ror_vec(cnf.xor_vec(d1, a2), 8)
    c2 = cnf.vec(); cnf.xdp_add(c1, d2, c2, wvars)
    b2 = ror_vec(cnf.xor_vec(b1, c2), 7)
    v[a], v[b], v[c], v[d] = a2, b2, c2, d2

def build_blake3_tail(start_hr, end_hr, w_cap, active_m_words=None, fixed_iv=False, require_zero_v25=False):
    """
    Half-round indexing for 3-round BLAKE3 (6 half-rounds: hr = 0..5):
      hr=0: R0_Col (m_0[0..7]),   hr=1: R0_Diag (m_0[8..15])
      hr=2: R1_Col (m_1[0..7]),   hr=3: R1_Diag (m_1[8..15])
      hr=4: R2_Col (m_2[0..7]),   hr=5: R2_Diag (m_2[8..15])
    Output constraint:
      - if require_zero_v25=True (and end_hr==5): Δv after hr=4 (R2_Col) == 0 -> W(R2_Diag)==0 automatically!
      - otherwise: folded output collision Δv_end[i] == Δv_end[i+8] for i=0..7!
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
    if fixed_iv:
        for i in range(16): cnf.fix_vec0(v[i])
    v_init = [list(x) for x in v]
    wvars = []
    for hr in range(start_hr, end_hr):
        r = hr // 2
        sched = perm_schedule(r)
        if (hr & 1) == 0:
            add_G_xdp(cnf, v, 0,4, 8,12, m[sched[0]], m[sched[1]], wvars)
            add_G_xdp(cnf, v, 1,5, 9,13, m[sched[2]], m[sched[3]], wvars)
            add_G_xdp(cnf, v, 2,6,10,14, m[sched[4]], m[sched[5]], wvars)
            add_G_xdp(cnf, v, 3,7,11,15, m[sched[6]], m[sched[7]], wvars)
        else:
            add_G_xdp(cnf, v, 0,5,10,15, m[sched[8]],  m[sched[9]],  wvars)
            add_G_xdp(cnf, v, 1,6,11,12, m[sched[10]], m[sched[11]], wvars)
            add_G_xdp(cnf, v, 2,7, 8,13, m[sched[12]], m[sched[13]], wvars)
            add_G_xdp(cnf, v, 3,4, 9,14, m[sched[14]], m[sched[15]], wvars)

    if require_zero_v25:
        for i in range(16): cnf.fix_vec0(v[i])
    else:
        for i in range(8): cnf.eq_vec(v[i], v[i+8])

    if w_cap is not None:
        cnf.add_at_most_k(wvars, w_cap)
    return cnf, m, v_init, v, wvars

def extract_trail(tag, m, v_init, wvars):
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"/tmp/w55bf_{tag}.cnf"], capture_output=True, text=True)
    vs = {}
    for ln in res.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                v = int(tok)
                if v != 0: vs[abs(v)] = 1 if v > 0 else 0
    if not vs: return None
    def val(vec): return sum((vs[vec[i]] << i) for i in range(32))
    m_nz = {i: f"0x{val(m[i]):08x}" for i in range(16) if val(m[i])}
    v_nz = {i: f"0x{val(v_init[i]):08x}" for i in range(16) if val(v_init[i])}
    wt = sum(vs[w] for w in wvars)
    return (wt, m_nz, v_nz)

def run_job(job):
    name, sh, eh, wc, mset, fiv, z25, to = job
    tag = f"w63a_{name}"
    cnf, m, v0, vend, wv = build_blake3_tail(sh, eh, wc, mset, fiv, z25)
    st, dt, _ = run_kissat(cnf, tag, timeout=to)
    tr = extract_trail(tag, m, v0, wv) if st == "SAT" else None
    return (name, st, dt, tr)

if __name__ == "__main__":
    print("=== 0. VERIFY SCHEDULE OF {m[3], m[7], m[10], m[13]} ===", flush=True)
    for r in range(3):
        sc = perm_schedule(r)
        print(f"  R{r}_Col : {sc[:8]}  |  R{r}_Diag: {sc[8:]}")

    print("\n=== 1. CAUSAL CHECK: R2_Col+R2_Diag ZERO-COST COLLISION (W=0) ===", flush=True)
    cnf0, m0, v0, _, wv0 = build_blake3_tail(4, 6, 0, {3,7,10,13}, False, False)
    st0, dt0, _ = run_kissat(cnf0, "w63a_causal_r2_w0", timeout=15)
    print(f"  CAUSAL R2 (hr=4..6) {{3,7,10,13}} W <= 0: {st0} ({dt0:.3f}s) -> {extract_trail('w63a_causal_r2_w0', m0, v0, wv0)}", flush=True)
    assert st0 == "SAT"

    print("\n=== 2. PARALLEL WAVE 63A (TICK #2) BLAKE3-r3 OFFENSIVE ASSAULT ===", flush=True)
    jobs = [
        # Prong A1: Final 1.5 rounds (hr=3..5 -> Δv_2.5 == 0, so R2_Diag W=0 FREE!!):
        ("tail15_z25_w4",   3, 5,  4, {3,7,10,13}, False, True,  30),
        ("tail15_z25_w8",   3, 5,  8, {3,7,10,13}, False, True,  30),
        ("tail15_z25_w12",  3, 5, 12, {3,7,10,13}, False, True,  30),
        ("tail15_z25_w16",  3, 5, 16, {3,7,10,13}, False, True,  30),
        # Prong A1b: Final 1.5 rounds (hr=3..6 -> FOLDED output collision! arbitrary 16-word Δm!):
        ("tail15_fold_w6",  3, 6,  6, None,        False, False, 35),
        ("tail15_fold_w10", 3, 6, 10, None,        False, False, 35),
        ("tail15_fold_w14", 3, 6, 14, None,        False, False, 35),
        ("tail15_fold_w18", 3, 6, 18, None,        False, False, 35),
        # Prong A2: FULL 2.0-round FREE-R0 (hr=2..6, R1+R2!) with {3,7,10,13} AND unrestricted Δm!
        ("freeR0_4w_z25_w20", 2, 5, 20, {3,7,10,13}, False, True,  45),
        ("freeR0_4w_z25_w30", 2, 5, 30, {3,7,10,13}, False, True,  45),
        ("freeR0_4w_z25_w40", 2, 5, 40, {3,7,10,13}, False, True,  45),
        ("freeR0_all_w20",    2, 6, 20, None,        False, False, 45),
        ("freeR0_all_w32",    2, 6, 32, None,        False, False, 45),
        ("freeR0_all_w48",    2, 6, 48, None,        False, False, 45),
        # Prong B: REAL FIXED-IV 3-ROUND BLAKE3-r3 (hr=0..6, Δv_0==0!) on {3,7} and {3,7,10,13}!
        ("fixIV_2w_w32",      0, 6, 32, {3,7},       True,  False, 45),
        ("fixIV_4w_w32",      0, 6, 32, {3,7,10,13}, True,  False, 45),
    ]
    with ProcessPoolExecutor(max_workers=16) as ex:
        for name, st, dt, tr in ex.map(run_job, jobs):
            print(f"  [{name:18s}]: {st:7s} ({dt:5.2f}s)", flush=True)
            if tr:
                wt, mnz, vnz = tr
                print(f"    *** HIT!! W={wt} | Δm={mnz} | Δv_init={vnz} ***", flush=True)
