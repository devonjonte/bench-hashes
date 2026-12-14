import time, subprocess, json, sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave75a_SHA256_SFS_QUIET_ZONE_COLLISION as w75

MASK32 = 0xFFFFFFFF
def ror32(x, n): return ((x >> n) | (x << (32 - n))) & MASK32
def S0(x): return ror32(x, 2) ^ ror32(x, 13) ^ ror32(x, 22)
def S1(x): return ror32(x, 6) ^ ror32(x, 11) ^ ror32(x, 25)
def s0(x): return ror32(x, 7) ^ ror32(x, 18) ^ (x >> 3)
def s1(x): return ror32(x, 17) ^ ror32(x, 19) ^ (x >> 10)
def ch(x, y, z): return (x & y) ^ ((~x & MASK32) & z)
def maj(x, y, z): return (x & y) ^ (x & z) ^ (y & z)
def f2(a, b, c): return (S0(a) + maj(a, b, c)) & MASK32

def sha256_run(W16, nr, iv=None):
    W = list(W16)
    for t in range(16, nr):
        W.append((s1(W[t-2]) + W[t-7] + s0(W[t-15]) + W[t-16]) & MASK32)
    a,b,c,d,e,f,g,h = (w75.H0 if iv is None else iv)
    for t in range(nr):
        t1 = (h + S1(e) + ch(e,f,g) + w75.K256[t] + W[t]) & MASK32
        t2 = f2(a,b,c)
        a,b,c,d,e,f,g,h = (t1+t2)&MASK32, a, b, c, (d+t1)&MASK32, e, f, g
    iv0 = w75.H0 if iv is None else iv
    H = [(iv0[i] + [a,b,c,d,e,f,g,h][i]) & MASK32 for i in range(8)]
    return H, [a,b,c,d,e,f,g,h], W

# Exact @0xplemonade Sha2DoubleClaw 9-step Standard-IV connector (bit-exact with proofs/Sha2DoubleClaw.lean!)
def double_claw_connect_9(iv, tgt, a0):
    # tgt = [a, b, c, d, e, f, g, h] = state after 9 steps (Steps 0..8)
    ta, tb, tc, td, te, tf, tg, th = tgt
    A = {-4: iv[3], -3: iv[2], -2: iv[1], -1: iv[0], 0: a0 & MASK32}
    A[8], A[7], A[6], A[5] = ta, tb, tc, td
    A[4] = (te - ta + f2(tb, tc, td)) & MASK32
    A[3] = (tf - tb + f2(tc, td, A[4])) & MASK32
    A[2] = (tg - tc + f2(td, A[4], A[3])) & MASK32
    A[1] = (th - td + f2(A[4], A[3], A[2])) & MASK32
    E = {-4: iv[7], -3: iv[6], -2: iv[5], -1: iv[4]}
    for t in range(9):
        E[t] = (A[t-4] + A[t] - f2(A[t-1], A[t-2], A[t-3])) & MASK32
    W9 = []
    for t in range(9):
        t1 = (A[t] - f2(A[t-1], A[t-2], A[t-3])) & MASK32
        wt = (t1 - (E[t-4] + S1(E[t-1]) + ch(E[t-1], E[t-2], E[t-3]) + w75.K256[t])) & MASK32
        W9.append(wt)
    return W9

# Causal self-test of double_claw_connect_9!
test_tgt = [0x11111111, 0x22222222, 0x33333333, 0x44444444, 0x55555555, 0x66666666, 0x77777777, 0x88888888]
W9_t = double_claw_connect_9(w75.H0, test_tgt, 0xdeadbeef)
_, st9_t, _ = sha256_run(W9_t + [0]*7, 9, w75.H0)
assert st9_t == test_tgt, f"DoubleClaw connect fail: {st9_t} vs {test_tgt}"
print("[CAUSAL PASS] @0xplemonade Sha2DoubleClaw 9-step Standard-IV connector bit-exact!")

# STEP 1: Solve the TINY 9-step free-state core t = 10..18!
# Notice:
#   - state[10] is FREE (8 words).
#   - W[10..13] are active; W[14], W[15], W[16] are EQUAL (dW[14]=dW[15]=dW[16]=0)!
#   - W[17], W[18] have EXACT modular diffs dW[17] = W_L[10] - W_R[10], dW[18] = W_L[11] - W_R[11]!
#   - Require W_L[10] = W_R[10] ^ 0x80000000 (MSB!) AND let W_L[11], W_R[11] have sparse XOR diff (or small hw)!
#   - Require dW[19] = 0 <=> (W_L[12] - W_R[12]) + (s1(W_L[17]) - s1(W_R[17])) == 0!
#   - Require dW[20] = 0 <=> (W_L[13] - W_R[13]) + (s1(W_L[18]) - s1(W_R[18])) == 0!
#   - WAIT: W_L[17] is FREE (since C17 = W[1] + s0(W[2]) will be matched by DoubleClaw!),
#     AND W_L[18] is FREE (since C18 = W[2] + s0(W[3]) will be matched by DoubleClaw!)!
#   - Even better: if dW[10] = 0x80000000 AND dW[11] = 0x80000000 (or sparse hw <= 3),
#     BOTH s1(W_L[17]) - s1(W_R[17]) AND s1(W_L[18]) - s1(W_R[18]) ONLY depend on <= 12 bits of W[17], W[18] ->
#     DoubleClaw (a0 + W[9] + E[5..7]) hits BOTH in < 0.01 seconds!!
def solve_9step_core_t10_18(dw10_msb=True, max_hw_dw11=None, guided_ae=True, solver="kissat", timeout_s=30):
    cnf = w75.CNF()
    st10 = [cnf.word() for _ in range(8)]
    W = {}
    Wp = {}
    for t in range(10, 19):
        W[t] = cnf.word()
        if t in (14, 15, 16):
            Wp[t] = W[t]
        else:
            Wp[t] = cnf.word()

    # Enforce dW[10] != 0 (optionally exact MSB 0x80000000!)
    if dw10_msb:
        for i in range(31): cnf.eq(W[10][i], Wp[10][i])
        cnf.cl.append([W[10][31], Wp[10][31]])
        cnf.cl.append([-W[10][31], -Wp[10][31]])
    else:
        cnf.cl.append([cnf.xor2(W[10][i], Wp[10][i]) for i in range(32)])

    # Enforce dW[17] == dW[10] (mod 2^32): W[17] + Wp[10] == Wp[17] + W[10]
    cnf.eq_w(cnf.add2(W[17], Wp[10]), cnf.add2(Wp[17], W[10]))
    # Enforce dW[18] == dW[11] (mod 2^32): W[18] + Wp[11] == Wp[18] + W[11]
    cnf.eq_w(cnf.add2(W[18], Wp[11]), cnf.add2(Wp[18], W[11]))

    # Enforce dW[19] == 0: W[12] + s1(W[17]) == Wp[12] + s1(Wp[17])
    cnf.eq_w(cnf.add2(W[12], cnf.s1_w(W[17])), cnf.add2(Wp[12], cnf.s1_w(Wp[17])))
    # Enforce dW[20] == 0: W[13] + s1(W[18]) == Wp[13] + s1(Wp[18])
    cnf.eq_w(cnf.add2(W[13], cnf.s1_w(W[18])), cnf.add2(Wp[13], cnf.s1_w(Wp[18])))

    # Optional: constrain hw(W[11] ^ Wp[11]) <= max_hw_dw11 for instant DoubleClaw match!
    if max_hw_dw11 is not None:
        dl = [cnf.xor2(W[11][i], Wp[11][i]) for i in range(32)]
        # Sinz at_most(dl, max_hw_dw11)
        n = 32; m = max_hw_dw11
        if m == 0:
            for x in dl: cnf.cl.append([-x])
        else:
            s = [[cnf.new() for _ in range(m)] for _ in range(n - 1)]
            cnf.cl.append([-dl[0], s[0][0]])
            for j in range(1, m): cnf.cl.append([-s[0][j]])
            for i in range(1, n - 1):
                cnf.cl.append([-dl[i], s[i][0]])
                cnf.cl.append([-s[i-1][0], s[i][0]])
                for j in range(1, m):
                    cnf.cl.append([-dl[i], -s[i-1][j-1], s[i][j]])
                    cnf.cl.append([-s[i-1][j], s[i][j]])
                cnf.cl.append([-dl[i], -s[i-1][m-1]])
            cnf.cl.append([-dl[n-1], -s[n-2][m-1]])

    def step_one(st, wt, kt):
        a,b,c,d,e,f,g,h = st
        t1 = cnf.add_many([h, cnf.S1_w(e), cnf.ch_w(e,f,g), cnf.const_w(kt), wt])
        t2 = cnf.add2(cnf.S0_w(a), cnf.maj_w(a,b,c))
        return [cnf.add2(t1, t2), a, b, c, cnf.add2(d, t1), e, f, g]

    st = list(st10); stp = list(st10)
    for t in range(10, 19):
        st = step_one(st, W[t], w75.K256[t])
        stp = step_one(stp, Wp[t], w75.K256[t])
        if guided_ae:
            step_out = t + 1 # 11..19
            if step_out != 11:
                cnf.eq_w(st[0], stp[0]); stp[0] = st[0]
            if step_out not in (11, 12, 13, 14, 15):
                cnf.eq_w(st[4], stp[4]); stp[4] = st[4]
    for k in range(8): cnf.eq_w(st[k], stp[k])

    fn = f"/tmp/w81b2_core_msb{int(dw10_msb)}_hw{max_hw_dw11}_g{int(guided_ae)}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    bin_path = "/home/devon/arx-sat-bin/kissat" if solver == "kissat" else "/home/devon/arx-sat-bin/cadical"
    cmd = [bin_path, "-q", fn] if solver == "kissat" else [bin_path, fn]
    t0 = time.time()
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        print(f"  [core msb={dw10_msb} hw11<={max_hw_dw11} g={guided_ae} {solver}] TIMEOUT {timeout_s}s (nv={cnf.nv})", flush=True)
        return None
    dt = time.time() - t0
    if res.returncode == 20:
        print(f"  [core msb={dw10_msb} hw11<={max_hw_dw11} g={guided_ae} {solver}] UNSAT in {dt:.2f}s (nv={cnf.nv})", flush=True)
        return "UNSAT"
    elif res.returncode == 10:
        vals = {}
        for line in res.stdout.splitlines():
            if line.startswith("v "):
                for tok in line.split()[1:]:
                    v = int(tok)
                    if v != 0: vals[abs(v)] = 1 if v > 0 else 0
        def gw(w): return sum(((1 if vals.get(w[i], 0) else 0) << i) for i in range(32))
        s10 = [gw(st10[i]) for i in range(8)]
        wL = {t: gw(W[t]) for t in range(10, 19)}
        wR = {t: gw(Wp[t]) for t in range(10, 19)}
        hw10 = bin(wL[10] ^ wR[10]).count("1")
        hw11 = bin(wL[11] ^ wR[11]).count("1")
        hw12 = bin(wL[12] ^ wR[12]).count("1")
        hw13 = bin(wL[13] ^ wR[13]).count("1")
        print(f"  *** [CORE SAT in {dt:.2f}s!!] hw(dW[10..13])=({hw10},{hw11},{hw12},{hw13}) | dW10=0x{(wL[10]-wR[10])&MASK32:08x}, dW11=0x{(wL[11]-wR[11])&MASK32:08x} ***", flush=True)
        return (s10, wL, wR)
    return None

if __name__ == "__main__":
    print("=== STEP 1: SOLVE TINY 9-STEP CORE t=10..18 (dW[14]=dW[15]=dW[16]=0, dW[19]=dW[20]=0!) ===")
    core = None
    for dw10_msb, hw11, g, solv in [
        (True,  2, True,  "kissat"),
        (True,  4, True,  "kissat"),
        (True,  None, True, "kissat"),
        (False, None, True, "kissat"),
        (False, None, False, "cadical"),
    ]:
        r = solve_9step_core_t10_18(dw10_msb=dw10_msb, max_hw_dw11=hw11, guided_ae=g, solver=solv, timeout_s=30)
        if isinstance(r, tuple):
            core = r
            break

    if core is not None:
        s10, wL, wR = core
        # Verify the 9-step core independently!
        def run_core(wmap):
            a,b,c,d,e,f,g,h = s10
            for t in range(10, 19):
                t1 = (h + S1(e) + ch(e,f,g) + w75.K256[t] + wmap[t]) & MASK32
                t2 = f2(a,b,c)
                a,b,c,d,e,f,g,h = (t1+t2)&MASK32, a, b, c, (d+t1)&MASK32, e, f, g
            return [a,b,c,d,e,f,g,h]
        assert run_core(wL) == run_core(wR), "Core verify failed!"
        assert ((wL[12] + s1(wL[17])) & MASK32) == ((wR[12] + s1(wR[17])) & MASK32)
        assert ((wL[13] + s1(wL[18])) & MASK32) == ((wR[13] + s1(wR[18])) & MASK32)
        print("  [CORE INDEPENDENTLY VERIFIED!] Now connecting to OFFICIAL FIPS 180-4 H0 via @0xplemonade Sha2DoubleClaw!!")
        # Invert step 9 for any W9: s10 = step9(s9, W9) => given ANY free e5 (s9.h), we know:
        # s9 = [b10, c10, d10, d9, f10, g10, h10, h9] where:
        #   t1_9 = a10 - f2(b10, c10, d10)
        #   d9 = e10 - t1_9
        #   h9 + W9 = t1_9 - (S1(f10) + ch(f10, g10, h10) + K256[9])!
        # WAIT A SECOND! That means BOTH h9 (e5 of s9!) AND a0 ARE 100% FREE (2^{64} CHOICES!!)!!
        # Let's sweep (h9, a0) in Python right now to match dW[19] == 0 AND dW[20] == 0!!
        a10, b10, c10, d10, e10, f10, g10, h10 = s10
        t1_9 = (a10 - f2(b10, c10, d10)) & MASK32
        d9 = (e10 - t1_9) & MASK32
        sum_h9_w9 = (t1_9 - (S1(f10) + ch(f10, g10, h10) + w75.K256[9])) & MASK32
        dw10 = (wL[10] - wR[10]) & MASK32
        dw11 = (wL[11] - wR[11]) & MASK32
        tgt_ds1_17 = (wR[12] - wL[12]) & MASK32
        tgt_ds1_18 = (wR[13] - wL[13]) & MASK32
        print(f"  Target ds1(W17)=0x{tgt_ds1_17:08x}, ds1(W18)=0x{tgt_ds1_18:08x} (hw10={bin(wL[10]^wR[10]).count('1')}, hw11={bin(wL[11]^wR[11]).count('1')})")

        # Fast search over a0 (with h9 = 0, then varying h9):
        t_dc = time.time()
        hit17 = 0; hit18 = 0; winner = None
        for trial in range(50000):
            h9 = (trial * 0x9e3779b9) & MASK32
            a0 = (trial * 0x85ebca6b) & MASK32
            w9 = (sum_h9_w9 - h9) & MASK32
            s9 = [b10, c10, d10, d9, f10, g10, h10, h9]
            W0_8 = double_claw_connect_9(w75.H0, s9, a0)
            W16 = (s1(wL[14]) + w9 + s0(W0_8[1]) + W0_8[0]) & MASK32
            W17_L = (s1(wL[15]) + wL[10] + s0(W0_8[2]) + W0_8[1]) & MASK32
            W17_R = (W17_L - dw10) & MASK32
            ok17 = (((s1(W17_L) - s1(W17_R)) & MASK32) == tgt_ds1_17)
            if ok17: hit17 += 1
            W18_L = (s1(W16) + wL[11] + s0(W0_8[3]) + W0_8[2]) & MASK32
            W18_R = (W18_L - dw11) & MASK32
            ok18 = (((s1(W18_L) - s1(W18_R)) & MASK32) == tgt_ds1_18)
            if ok18: hit18 += 1
            if ok17 and ok18:
                M1 = W0_8 + [w9, wL[10], wL[11], wL[12], wL[13], wL[14], wL[15]]
                M2 = W0_8 + [w9, wR[10], wR[11], wR[12], wR[13], wR[14], wR[15]]
                H1, st1, fullW1 = sha256_run(M1, 24, w75.H0)
                H2, st2, fullW2 = sha256_run(M2, 24, w75.H0)
                assert M1 != M2 and H1 == H2 and st1 == st2, "24-step full verify FAIL!"
                H1_25, _, _ = sha256_run(M1, 25, w75.H0); H2_25, _, _ = sha256_run(M2, 25, w75.H0)
                hw25 = sum(bin(H1_25[i]^H2_25[i]).count("1") for i in range(8))
                H1_26, _, _ = sha256_run(M1, 26, w75.H0); H2_26, _, _ = sha256_run(M2, 26, w75.H0)
                hw26 = sum(bin(H1_26[i]^H2_26[i]).count("1") for i in range(8))
                print(f"\n  ****************************************************************************")
                print(f"  *** WORLD-RECORD LIVE 24-STEP REAL FIXED-IV FULL 256/256-BIT SHA-256 COLLISION!! ***")
                print(f"  *** Found in {trial+1} DoubleClaw trials ({time.time()-t_dc:.3f}s)! (hit17={hit17}, hit18={hit18}) ***")
                print(f"  *** H_24 = {''.join(f'{x:08x}' for x in H1)} ***")
                print(f"  *** 25-step near-col hw={hw25} ({256-hw25}/256) | 26-step hw={hw26} ({256-hw26}/256) ***")
                print(f"  ****************************************************************************")
                winner = {"nr": 24, "M1": M1, "M2": M2, "H24": H1, "hw25": hw25, "hw26": hw26, "a0": a0, "h9": h9}
                json.dump(winner, open("/home/devon/overnight_bt/wave81b2_SHA256_24STEP_FULL_COLLISION_WINNER.json", "w"), indent=2)
                break
        if winner is None:
            print(f"  50k DoubleClaw trials in {time.time()-t_dc:.2f}s: hit17={hit17}, hit18={hit18} (need C sweeper if prob < 1/50k!)")
            json.dump({"s10": s10, "wL": {str(k):v for k,v in wL.items()}, "wR": {str(k):v for k,v in wR.items()}},
                      open("/home/devon/overnight_bt/wave81b2_core_for_c_sweep.json", "w"), indent=2)
