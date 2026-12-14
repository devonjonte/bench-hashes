import time, subprocess, json, sys, random
sys.path.insert(0, "/home/devon/overnight_bt")
import wave75a_SHA256_SFS_QUIET_ZONE_COLLISION as w75
from wave81b2_DOUBLECLAW_24STEP_SHA256_SMASH import (
    MASK32, ror32, S0, S1, s0, s1, ch, maj, f2, sha256_run, double_claw_connect_9
)

# Exact @0xplemonade Sha2DoubleClaw E[5]+E[6]+E[7]-neutral absorb (bit-exact with proofs/Sha2DoubleClaw.lean!)
def double_claw_full_w(iv, core, a0, e5p, e6p, e7p, eL9, wL_core, wR_core):
    # core = [a, b, c, d, e, f, g, h] = state[9]; perturbE567 replaces f=e7p, g=e6p, h=e5p!
    tgt = [core[0], core[1], core[2], core[3], core[4], e7p, e6p, e5p]
    W0_8 = double_claw_connect_9(iv, tgt, a0)
    sh9  = ((core[7] + ch(core[4], core[5], core[6])) - (e5p + ch(core[4], e7p, e6p))) & MASK32
    sh10 = ((core[6] + ch(eL9, core[4], core[5]))     - (e6p + ch(eL9, core[4], e7p))) & MASK32
    sh11 = (core[5] - e7p) & MASK32
    M1 = W0_8 + [(wL_core[9]+sh9)&MASK32, (wL_core[10]+sh10)&MASK32, (wL_core[11]+sh11)&MASK32,
                 wL_core[12], wL_core[13], wL_core[14], wL_core[15]]
    M2 = W0_8 + [(wR_core[9]+sh9)&MASK32, (wR_core[10]+sh10)&MASK32, (wR_core[11]+sh11)&MASK32,
                 wR_core[12], wR_core[13], wR_core[14], wR_core[15]]
    return M1, M2

# STEP 1: Solve the 11-step free-state core t = 9..19!
#   - W[9..14] active; W[15] EQUAL; W[16] EQUAL (dW[16] = dW[9] + ds1(W[14]) == 0!)
#   - dW[17] == dW[10] (mod 2^32)
#   - dW[18] == dW[11] (mod 2^32)
#   - dW[19] == dW[12] + ds1(W[17]) (mod 2^32)
#   - dW[20] == 0 <=> dW[13] + ds1(W[18]) == 0
#   - dW[21] == 0 <=> dW[14] + ds1(W[19]) == 0
#   - Optional (25-step!): dW[24] == 0 <=> ds0(W[9]) + dW[10] == 0!
#   - Optional: sparse dW[17], dW[18], dW[19] (low hw) for INSTANT DoubleClaw C17/C18/C19 matching!
def solve_t9_19_core(name, want_25step=False, dw9_msb=False, sparse_17_18_19=None,
                     active_a=None, active_e=None, solver="kissat", timeout_s=35):
    cnf = w75.CNF()
    st9 = [cnf.word() for _ in range(8)]
    W = {}; Wp = {}
    for t in range(9, 20):
        W[t] = cnf.word()
        Wp[t] = W[t] if t in (15, 16) else cnf.word()

    # Non-trivial dW[9] != 0
    if dw9_msb:
        for i in range(31): cnf.eq(W[9][i], Wp[9][i])
        cnf.cl.append([W[9][31], Wp[9][31]]); cnf.cl.append([-W[9][31], -Wp[9][31]])
    else:
        cnf.cl.append([cnf.xor2(W[9][i], Wp[9][i]) for i in range(32)])

    # dW[16] == 0: W[9] + s1(W[14]) == Wp[9] + s1(Wp[14])
    cnf.eq_w(cnf.add2(W[9], cnf.s1_w(W[14])), cnf.add2(Wp[9], cnf.s1_w(Wp[14])))
    # dW[17] == dW[10]: W[17] + Wp[10] == Wp[17] + W[10]
    cnf.eq_w(cnf.add2(W[17], Wp[10]), cnf.add2(Wp[17], W[10]))
    # dW[18] == dW[11]: W[18] + Wp[11] == Wp[18] + W[11]
    cnf.eq_w(cnf.add2(W[18], Wp[11]), cnf.add2(Wp[18], W[11]))
    # dW[19] == dW[12] + ds1(W[17]): W[19] + Wp[12] + s1(Wp[17]) == Wp[19] + W[12] + s1(W[17])
    cnf.eq_w(cnf.add_many([W[19], Wp[12], cnf.s1_w(Wp[17])]),
             cnf.add_many([Wp[19], W[12], cnf.s1_w(W[17])]))
    # dW[20] == 0: W[13] + s1(W[18]) == Wp[13] + s1(Wp[18])
    cnf.eq_w(cnf.add2(W[13], cnf.s1_w(W[18])), cnf.add2(Wp[13], cnf.s1_w(Wp[18])))
    # dW[21] == 0: W[14] + s1(W[19]) == Wp[14] + s1(Wp[19])
    cnf.eq_w(cnf.add2(W[14], cnf.s1_w(W[19])), cnf.add2(Wp[14], cnf.s1_w(Wp[19])))

    if want_25step:
        # dW[24] == 0: s0(W[9]) + W[10] == s0(Wp[9]) + Wp[10]
        cnf.eq_w(cnf.add2(cnf.s0_w(W[9]), W[10]), cnf.add2(cnf.s0_w(Wp[9]), Wp[10]))

    def at_most(lits, m):
        n = len(lits)
        if m == 0:
            for x in lits: cnf.cl.append([-x])
            return
        if m >= n: return
        s = [[cnf.new() for _ in range(m)] for _ in range(n - 1)]
        cnf.cl.append([-lits[0], s[0][0]])
        for j in range(1, m): cnf.cl.append([-s[0][j]])
        for i in range(1, n - 1):
            cnf.cl.append([-lits[i], s[i][0]])
            cnf.cl.append([-s[i-1][0], s[i][0]])
            for j in range(1, m):
                cnf.cl.append([-lits[i], -s[i-1][j-1], s[i][j]])
                cnf.cl.append([-s[i-1][j], s[i][j]])
            cnf.cl.append([-lits[i], -s[i-1][m-1]])
        cnf.cl.append([-lits[n-1], -s[n-2][m-1]])

    if sparse_17_18_19 is not None:
        m17, m18, m19 = sparse_17_18_19
        at_most([cnf.xor2(W[17][i], Wp[17][i]) for i in range(32)], m17)
        at_most([cnf.xor2(W[18][i], Wp[18][i]) for i in range(32)], m18)
        at_most([cnf.xor2(W[19][i], Wp[19][i]) for i in range(32)], m19)

    def step_one(st, wt, kt):
        a,b,c,d,e,f,g,h = st
        t1 = cnf.add_many([h, cnf.S1_w(e), cnf.ch_w(e,f,g), cnf.const_w(kt), wt])
        t2 = cnf.add2(cnf.S0_w(a), cnf.maj_w(a,b,c))
        return [cnf.add2(t1, t2), a, b, c, cnf.add2(d, t1), e, f, g]

    st = list(st9); stp = list(st9)
    for t in range(9, 20):
        st = step_one(st, W[t], w75.K256[t])
        stp = step_one(stp, Wp[t], w75.K256[t])
        step_out = t + 1 # 10..20
        if active_a is not None and (step_out not in active_a):
            cnf.eq_w(st[0], stp[0]); stp[0] = st[0]
        if active_e is not None and (step_out not in active_e):
            cnf.eq_w(st[4], stp[4]); stp[4] = st[4]
    for k in range(8): cnf.eq_w(st[k], stp[k])

    fn = f"/tmp/w81b3_{name}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    bin_path = "/home/devon/arx-sat-bin/kissat" if solver == "kissat" else "/home/devon/arx-sat-bin/cadical"
    cmd = [bin_path, "-q", fn] if solver == "kissat" else [bin_path, fn]
    t0 = time.time()
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        print(f"  [{name}] TIMEOUT {timeout_s}s (nv={cnf.nv})", flush=True)
        return None
    dt = time.time() - t0
    if res.returncode == 20:
        print(f"  [{name}] UNSAT in {dt:.2f}s (nv={cnf.nv})", flush=True)
        return "UNSAT"
    elif res.returncode == 10:
        vals = {}
        for line in res.stdout.splitlines():
            if line.startswith("v "):
                for tok in line.split()[1:]:
                    v = int(tok)
                    if v != 0: vals[abs(v)] = 1 if v > 0 else 0
        def gw(w): return sum(((1 if vals.get(w[i], 0) else 0) << i) for i in range(32))
        s9 = [gw(st9[i]) for i in range(8)]
        wL = {t: gw(W[t]) for t in range(9, 20)}
        wR = {t: gw(Wp[t]) for t in range(9, 20)}
        hws = [bin(wL[t]^wR[t]).count("1") for t in range(9, 20)]
        # Also compute hw(eL9 ^ eR9) for DoubleClaw neutral bit count!
        t1L = (s9[7] + S1(s9[4]) + ch(s9[4],s9[5],s9[6]) + w75.K256[9] + wL[9]) & MASK32
        t1R = (s9[7] + S1(s9[4]) + ch(s9[4],s9[5],s9[6]) + w75.K256[9] + wR[9]) & MASK32
        eL9 = (s9[3] + t1L) & MASK32; eR9 = (s9[3] + t1R) & MASK32
        neut_bits = 3*32 + (32 - bin(eL9 ^ eR9).count("1"))
        print(f"  *** [{name}] CORE SAT in {dt:.2f}s!! hw(dW[9..19])={hws} | DoubleClaw neutral bits = {neut_bits}/128!! ***", flush=True)
        return (s9, wL, wR, eL9, eR9)
    return None

if __name__ == "__main__":
    print("=== TESTING t=9..19 (L=11) FREE-STATE CORES FOR 24-STEP & 25-STEP REAL FIXED-IV SHA-256 COLLISIONS!! ===")
    # Active A at {10,11,12}, active E at {10..16} (closes at step_out=20!)
    # Also try smaller active_a={10,11} (10-step-like inside 11 steps!) and {10,11,12}!
    found_cores = []
    for nm, w25, msb9, sp, aa, ae, solv in [
        ("24r_aa101112_sp222", False, False, (2, 2, 2), {10,11,12}, {10,11,12,13,14,15,16}, "kissat"),
        ("24r_aa101112_sp333", False, False, (3, 3, 3), {10,11,12}, {10,11,12,13,14,15,16}, "kissat"),
        ("24r_aa101112_free",  False, False, None,      {10,11,12}, {10,11,12,13,14,15,16}, "kissat"),
        ("24r_aa1011_free",    False, False, None,      {10,11},    {10,11,12,13,14,15,16}, "kissat"),
        ("25r_aa101112_free",  True,  False, None,      {10,11,12}, {10,11,12,13,14,15,16}, "kissat"),
    ]:
        r = solve_t9_19_core(nm, want_25step=w25, dw9_msb=msb9, sparse_17_18_19=sp,
                             active_a=aa, active_e=ae, solver=solv, timeout_s=30)
        if isinstance(r, tuple):
            found_cores.append((nm, w25, r))
            if sp is not None:
                break # Sparse core = instant DoubleClaw match!

    # Test DoubleClaw connection on EVERY found core!
    for nm, w25, (s9, wL, wR, eL9, eR9) in found_cores:
        # First verify @0xplemonade's DoubleClaw bit-exact invariance on a random neutral perturbation!
        rng = random.Random(2026)
        neut_mask = (~(eL9 ^ eR9)) & MASK32
        a0_t = rng.getrandbits(32); e5p_t = rng.getrandbits(32); e6p_t = rng.getrandbits(32)
        e7p_t = s9[5] ^ (rng.getrandbits(32) & neut_mask)
        M1_t, M2_t = double_claw_full_w(w75.H0, s9, a0_t, e5p_t, e6p_t, e7p_t, eL9, wL, wR)
        _, st12_L, _ = sha256_run(M1_t, 12, w75.H0); _, st12_R, _ = sha256_run(M2_t, 12, w75.H0)
        # Reference 3 steps from s9:
        def step3(wmap):
            a,b,c,d,e,f,g,h = s9
            for t in (9, 10, 11):
                t1=(h+S1(e)+ch(e,f,g)+w75.K256[t]+wmap[t])&MASK32; t2=f2(a,b,c)
                a,b,c,d,e,f,g,h=(t1+t2)&MASK32,a,b,c,(d+t1)&MASK32,e,f,g
            return [a,b,c,d,e,f,g,h]
        assert st12_L == step3(wL) and st12_R == step3(wR), "DoubleClaw step-12 invariance FAIL!"
        print(f"  [CAUSAL PASS] DoubleClaw E[5..7]-neutral absorb verified BIT-EXACT at Step 12 on {nm}!")

        # Check exact probability of ds1(W17), ds1(W18), ds1(W19) matching core via DoubleClaw!
        dw10 = (wL[10]-wR[10])&MASK32; dw11 = (wL[11]-wR[11])&MASK32
        tgt17 = ((s1(wL[17]) - s1(wR[17])) & MASK32)
        tgt18 = (wR[13] - wL[13]) & MASK32
        tgt19 = (wR[14] - wL[14]) & MASK32
        h17 = h18 = h19 = 0
        t_sw = time.time()
        nr_tgt = 25 if w25 else 24
        for it in range(20000):
            a0 = rng.getrandbits(32); e5p = rng.getrandbits(32); e6p = rng.getrandbits(32)
            e7p = s9[5] ^ (rng.getrandbits(32) & neut_mask)
            M1, M2 = double_claw_full_w(w75.H0, s9, a0, e5p, e6p, e7p, eL9, wL, wR)
            W16L = (s1(M1[14]) + M1[9]  + s0(M1[1]) + M1[0]) & MASK32
            W17L = (s1(M1[15]) + M1[10] + s0(M1[2]) + M1[1]) & MASK32
            W17R = (W17L - dw10) & MASK32
            o17 = (((s1(W17L) - s1(W17R)) & MASK32) == tgt17)
            if o17: h17 += 1
            W18L = (s1(W16L) + M1[11] + s0(M1[3]) + M1[2]) & MASK32
            W18R = (W18L - dw11) & MASK32
            o18 = (((s1(W18L) - s1(W18R)) & MASK32) == tgt18)
            if o18: h18 += 1
            W19L = (s1(W17L) + M1[12] + s0(M1[4]) + M1[3]) & MASK32
            W19R = (s1(W17R) + M2[12] + s0(M2[4]) + M2[3]) & MASK32
            o19 = (((s1(W19L) - s1(W19R)) & MASK32) == tgt19)
            if o19: h19 += 1
            if o17 and o18 and o19:
                # Also check 25-step if w25!
                H1, st1, fW1 = sha256_run(M1, nr_tgt, w75.H0)
                H2, st2, fW2 = sha256_run(M2, nr_tgt, w75.H0)
                if H1 == H2 and st1 == st2:
                    H1p, _, _ = sha256_run(M1, nr_tgt+1, w75.H0); H2p, _, _ = sha256_run(M2, nr_tgt+1, w75.H0)
                    hwp = sum(bin(H1p[i]^H2p[i]).count("1") for i in range(8))
                    print(f"\n  ***********************************************************************************")
                    print(f"  *** WORLD-RECORD LIVE {nr_tgt}-STEP REAL FIXED-IV FULL 256/256-BIT SHA-256 COLLISION!! ***")
                    print(f"  *** Found in {it+1} DoubleClaw trials ({time.time()-t_sw:.3f}s)! H_{nr_tgt}={''.join(f'{x:08x}' for x in H1)} ***")
                    print(f"  *** {nr_tgt+1}-step near-collision hw={hwp} ({256-hwp}/256 matching bits!!) ***")
                    print(f"  ***********************************************************************************")
                    json.dump({"name": nm, "nr": nr_tgt, "M1": M1, "M2": M2, "H": H1, "hw_p1": hwp},
                              open(f"/home/devon/overnight_bt/wave81b3_{nr_tgt}STEP_SHA256_WINNER.json", "w"), indent=2)
                    break
        else:
            print(f"  [{nm}] 20k DoubleClaw trials ({time.time()-t_sw:.2f}s): h17={h17}, h18={h18}, h19={h19} (save core for 64-core C sweep!)")
            json.dump({"name": nm, "w25": w25, "s9": s9, "wL": {str(k):v for k,v in wL.items()},
                       "wR": {str(k):v for k,v in wR.items()}, "eL9": eL9, "eR9": eR9},
                      open(f"/home/devon/overnight_bt/wave81b3_core_{nm}.json", "w"), indent=2)
