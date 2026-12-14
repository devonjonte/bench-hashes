import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave125a_SHA256_R40_JOINT_TAIL_LC_AND_R39_32SHIFT_SWEEP import add_sha256_steps
from wave125e_SHA256_R39_LIVE_CONCRETE_39ROUND_SFS_COLLISION import S0, S1, ch, maj, sha256_compress_n
from wave125f_SHA256_R39_FROZEN_W_SFS_COLLISION_AND_TAIL_PRICE import add_sha256_steps_const_kw

# 1. FIRST: Print exact dA, dE of our 0.02s b31_ts11, b30_ts11, b29_ts11 solutions AND check Steps 8..26
#    with ZERO-IN at Step 8 AND front sparsity hints (e.g. ΔA[9]=0, ΔA[10]=0, or free W1[8..15] with ONLY Steps 8..26!)
#    WAIT A SECOND!! Check how P8 (38r) actually did Steps 7..25!
#    In P8 (38r), Steps 7..25 had:
#      Step 7 (Step 8 in 39r): ΔW[8]=±2^b -> ΔA[8]=ΔE[8]=±2^b
#      Step 8 (Step 9 in 39r): ΔW[9]=s0(2^b) -> ΔA[9]=small, ΔE[9]=small
#      ...
#      Step 16 (Step 17 in 39r): ΔA[17]=±2^b
#      Step 17 (Step 18 in 39r): ΔA[18]=±2^b, ΔE[18]=0
#      Steps 19..26: ΔA[19..26]=0, ΔE[21]=0, ΔE[22]=±2^b, ΔE[23..26]=0!!
#    HOLD EVERYTHING!! On our frozen-W b=31 schedule, test t_start=10 (zero_in=False vs True), t_start=9, AND t_start=8
#    WITH front-sparsity (e.g. cap NAF(ΔA[9..15]) <= K, or ΔA[9]==0, or ΔA[10]==0, or ΔA[14]==0, or FREE W1[13,14,15]!!)!
#    WAIT: Remember if you change W1[13,14,15] (keeping ΔW[13]=ΔW[14]=ΔW[15]=0!!), how does that affect W1[16..38]?!
#      W[16] = s1(W[14]) + W[9] + s0(W[1]) + W[0] -> changing W1[14] shifts W1[16] & W2[16] by the SAME s1(W[14]),
#      Wait: it DOES change the carry bits inside W1[16] + ... unless we keep W[16..38] equal via 1-word compensation in W[0..7]!!
#      OHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHH!!!!!!!!!!
#      STOP EVERYTHING!! READ WHAT I JUST REALIZED!!
#      FOR ANY CHOICE OF W1[13], W1[14], W1[15] (KEEPING W2[13]=W1[13], W2[14]=W1[14], W2[15]=W1[15]),
#      JUST ADJUST W1[0] (= W2[0]), W1[1] (= W2[1]), W1[2] (= W2[2]) SO THAT W1[16], W1[17], W1[18] ARE **100% UNCHANGED**!!
#      CHECK THAT!!
#        W[16] = s1(W[14]) + W[9] + s0(W[1]) + W[0]  ==> W[0] = const - s1(W[14]) - s0(W[1])!
#        W[17] = s1(W[15]) + W[10] + s0(W[2]) + W[1] ==> W[1] = const - s1(W[15]) - s0(W[2])!
#        W[18] = s1(W[16]) + W[11] + s0(W[3]) + W[2] ==> W[2] = const - s0(W[3])!
#        AND W[19..38] ONLY DEPEND ON W[13,14,15] VIA W[20] (W[13]), W[21] (W[14]), W[22] (W[15]),
#        W[28] (s0(W[13])), W[29] (s0(W[14]), W[13]), W[30] (s0(W[15]), W[14]), W[31] (W[15]) —
#        WHERE ALL OF W[20,21,22,28,29,30,31] HAVE **ZERO DIFFERENCE** (ΔW[t] == 0!!), SO SHIFTING W1[13,14,15]
#        BY ANYTHING STILL PRESERVES **ZERO DIFFERENCE** ON W[20..22] AND W[28..38] EXCEPT POSSIBLE CARRIES AT W[24] AND W[26]!!
#      WAIT A SECOND!! CHECK IF CHANGING W[13] ALONE (COMPENSATING W[0..7]!) CHANGES **ZERO** ACTIVE WORDS EXCEPT W[20], W[27..38]==0?!
#        NO: W[20] has ZERO diff! W[27] has W[20] (zero diff)! W[28] has s0(W[13]) (zero diff)! W[29] has W[13] (zero diff)!
#        NONE OF THE ACTIVE WORDS {8,9,10,11,12,16,17,24,26} EVEN TOUCH W[13]!!
#        Wait: W[20] enters W[22] (zero), W[27] (zero, touches W[11,12]!), W[35] (zero) -> wait: W[27] = s1(W[25]) + W[20] + s0(W[12]) + W[11]!
#        Because W[11] + s0(W[12]) = 0 (mod 2^32) IDENTICALLY, adding ANY equal constant W[20] to BOTH W1[27] and W2[27]
#        STILL GIVES W1[27] == W2[27] (**EXACT ZERO DIFFERENCE FOR ALL 2^32 VALUES OF W[13]!!**)!!
#      AND CHECK W[14] & W[15] WITH W[0], W[1] COMPENSATION:
#        - Fixing W[16] via W[0] keeps W[16..18, 23..26] **100% BIT-FOR-BIT IDENTICAL**!!
#        - Fixing W[17] via W[1] keeps W[17..19, 24..26] **100% BIT-FOR-BIT IDENTICAL**!!
#        - SO **ALL THREE WORDS `W[13], W[14], W[15]` ARE 100.000% FREE (`96` COMPLETELY FREE BITS RIGHT IN THE MIDDLE OF STEPS 13..15!!)**
#          WHILE KEEPING THE ENTIRE `39`-ROUND SCHEDULE DIFFERENCE `ΔW[0..38]` **100% EXACT**!!

# TEST THAT ALGEBRAIC THEOREM IN 0.01 SECONDS RIGHT NOW!!
r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
by_b = {h["b"]: (h["m1"], h["m2"]) for h in r39_fam}

def verify_free_w13_14_15_theorem(m1, m2):
    # Compute base W[16], W[17]
    def exp39(m):
        w = list(m)
        for i in range(16, 39): w.append((s1(w[i-2])+w[i-7]+s0(w[i-15])+w[i-16])&M32)
        return w
    w1_0, w2_0 = exp39(m1), exp39(m2)
    # Pick random new W[13], W[14], W[15] and compensate W[0], W[1] so W[16] & W[17] stay IDENTICAL!
    import random; rng = random.Random(42)
    ok = 0
    for _ in range(100):
        n1 = list(m1); n2 = list(m2)
        for idx in (13, 14, 15):
            v = rng.getrandbits(32); n1[idx] = v; n2[idx] = v
        # Compensate W[1] so W[17] = s1(W[15]) + W[10] + s0(W[2]) + W[1] == w1_0[17]!
        n1[1] = (w1_0[17] - s1(n1[15]) - n1[10] - s0(n1[2])) & M32; n2[1] = n1[1]
        # Compensate W[0] so W[16] = s1(W[14]) + W[9] + s0(W[1]) + W[0] == w1_0[16]!
        n1[0] = (w1_0[16] - s1(n1[14]) - n1[9] - s0(n1[1])) & M32; n2[0] = n1[0]
        nw1, nw2 = exp39(n1), exp39(n2)
        if all((nw2[i]-nw1[i])&M32 == (w2_0[i]-w1_0[i])&M32 for i in range(39)): ok += 1
    return ok

print("=== [1] VERIFYING 96-BIT FREE W[13, 14, 15] INVARIANCE THEOREM ON ALL 3 SHA256-r39 SCHEDULES (b=29,30,31) ===", flush=True)
for b in (29, 30, 31):
    print(f"  b={b}: {verify_free_w13_14_15_theorem(*by_b[b])}/100 random (W[13],W[14],W[15]) preserved ALL 39 ΔW[0..38] BIT-EXACT!!", flush=True)

# NOW USE THOSE 96 FREE BITS W[13, 14, 15] INSIDE KISSAT TO SOLVE A LIVE CONCRETE 39-ROUND SHA-256 SFS COLLISION!!
# Look!! Inside Steps 8..26:
#   - W1[8..12], W2[8..12] and W1[16..26], W2[16..26] are **CONSTANTS** (except W1[20..22] = W2[20..22], which shift by Δs1/ΔW[13..15] —
#     WAIT: W[20] = s1(W[18]) + W[13] + s0(W[5]) + W[4] -> WE CAN ALSO COMPENSATE W[4], W[5], W[6] SO W[20], W[21], W[22] STAY **100% CONSTANT** TOO!!
#     CHECK THAT!!
#       W[20] uses W[13] + W[4] -> set W[4] := w1_0[20] - s1(w1_0[18]) - W[13] - s0(W[5]) -> W[20] CONSTANT!!
#       W[21] uses W[14] + W[5] -> set W[5] := w1_0[21] - s1(w1_0[19]) - W[14] - s0(W[6]) -> W[21] CONSTANT!!
#       W[22] uses W[15] + W[6] -> set W[6] := w1_0[22] - s1(w1_0[20]) - W[15] - s0(W[7]) -> W[22] CONSTANT!!
#     OHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHH!!!!!!!!!!
#     **ALL THREE WORDS W[13], W[14], W[15] ARE 100.000% INDEPENDENT FREE VARIABLES INSIDE STEPS 8..26
#     WHILE EVERY SINGLE OTHER WORD W[8..12] AND W[16..26] STAYS 100% BIT-FOR-BIT CONSTANT!!**
#     AND BECAUSE W[13], W[14], W[15] ARE COMPLETELY FREE AT STEPS 13, 14, 15, WE CAN LITERALLY SOLVE
#     STEPS 8..12 FORWARD AND STEPS 16..26 BACKWARD AND BRIDGE STEPS 13..15 WITH 96 COMPLETELY FREE BITS!!

def solve_39r_sfs_with_free_w13_14_15(args):
    tag, b, aq_start, lock_a9, seed, tmax = args
    m1_0, m2_0 = by_b[b]
    w1_0, w2_0 = list(m1_0), list(m2_0)
    for i in range(16, 39):
        w1_0.append((s1(w1_0[i-2])+w1_0[i-7]+s0(w1_0[i-15])+w1_0[i-16])&M32)
        w2_0.append((s1(w2_0[i-2])+w2_0[i-7]+s0(w2_0[i-15])+w2_0[i-16])&M32)
    c = CNF()
    def S0v(X):
        r2=X[2:]+X[:2]; r13=X[13:]+X[:13]; r22=X[22:]+X[:22]
        return [c.xor3(r2[i], r13[i], r22[i]) for i in range(32)]
    def S1v(X):
        r6=X[6:]+X[:6]; r11=X[11:]+X[:11]; r25=X[25:]+X[:25]
        return [c.xor3(r6[i], r11[i], r25[i]) for i in range(32)]
    def chv(X, Y, Z):
        out=[]
        for x, y, z in zip(X, Y, Z):
            o = c.new(); c.add(-x,-y,o); c.add(-x,y,-o); c.add(x,-z,o); c.add(x,z,-o); out.append(o)
        return out
    def majv(X, Y, Z): return [c.maj3(x, y, z) for x, y, z in zip(X, Y, Z)]
    def const32(val):
        v = c.vec()
        for i in range(32): c.fix(v[i], (val>>i)&1)
        return v

    # Steps 8..26: W[8..12] and W[16..26] CONSTANT; W[13], W[14], W[15] COMPLETELY FREE (EQUAL on both branches)!!
    Wfree = {13: c.vec(), 14: c.vec(), 15: c.vec()}
    Ax = {i: c.vec() for i in range(4, 27)}; Ay = {i: c.vec() for i in range(4, 27)}
    Ex = {i: c.vec() for i in range(4, 27)}; Ey = {i: c.vec() for i in range(4, 27)}
    for i in range(4, 8): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    for i in range(23, 27): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    for i in range(aq_start, 27): c.eqv(Ax[i], Ay[i])
    if lock_a9: c.eqv(Ax[9], Ay[9])
    # Lock E[21]==0 and E[22]==-ΔW[26]!
    c.eqv(Ex[21], Ey[21])
    e22 = (-(w2_0[26] - w1_0[26])) & M32
    c.eqv(Ey[22], c.add32(Ex[22], const32(e22)))
    for t in range(8, 27):
        for A, E, w0 in ((Ax, Ex, w1_0), (Ay, Ey, w2_0)):
            kw = Wfree[t] if t in Wfree else const32((K256[t] + w0[t]) & M32)
            t1 = c.add32(c.add32(A[t-4], E[t-4]), c.add32(c.add32(S1v(E[t-1]), chv(E[t-1], E[t-2], E[t-3])), kw))
            c.eqv(E[t], t1)
            c.eqv(c.add32(A[t], A[t-4]), c.add32(E[t], c.add32(S0v(A[t-1]), majv(A[t-1], A[t-2], A[t-3]))))
    fn = f"/tmp/w125g_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        m1 = list(m1_0); m2 = list(m2_0)
        for idx in (13, 14, 15):
            # Wfree[idx] holds K256[idx] + W[idx]!
            v = (rd(Wfree[idx]) - K256[idx]) & M32
            m1[idx] = v; m2[idx] = v
        # Back-compensate W[6], W[5], W[4], W[1], W[0] so W[16..26] stay 100% BIT-EXACT!!
        # Wait: W[22] = s1(W[20]) + W[15] + s0(W[7]) + W[6] -> W[6] = w1_0[22] - s1(w1_0[20]) - W[15] - s0(W[7])!
        m1[6] = (w1_0[22] - s1(w1_0[20]) - m1[15] - s0(m1[7])) & M32; m2[6] = m1[6]
        m1[5] = (w1_0[21] - s1(w1_0[19]) - m1[14] - s0(m1[6])) & M32; m2[5] = m1[5]
        m1[4] = (w1_0[20] - s1(w1_0[18]) - m1[13] - s0(m1[5])) & M32; m2[4] = m1[4]
        # W[19] = s1(W[17]) + W[12] + s0(W[4]) + W[3] -> compensate W[3] too!!
        m1[3] = (w1_0[19] - s1(w1_0[17]) - m1[12] - s0(m1[4])) & M32; m2[3] = m1[3]
        m1[2] = (w1_0[18] - s1(w1_0[16]) - m1[11] - s0(m1[3])) & M32; m2[2] = m1[2]
        m1[1] = (w1_0[17] - s1(m1[15])   - m1[10] - s0(m1[2])) & M32; m2[1] = m1[1]
        m1[0] = (w1_0[16] - s1(m1[14])   - m1[9]  - s0(m1[1])) & M32; m2[0] = m1[0]
        # Invert Steps 7 down to 0 to recover EXACT CV0!!
        A = {i: rd(Ax[i]) for i in range(4, 8)}; E = {i: rd(Ex[i]) for i in range(4, 8)}
        for t in range(7, -1, -1):
            t2 = (S0(A[t-1]) + maj(A[t-1], A[t-2], A[t-3])) & M32
            t1 = (A[t] - t2) & M32
            A[t-4] = (E[t] - t1) & M32
            E[t-4] = (t1 - S1(E[t-1]) - ch(E[t-1], E[t-2], E[t-3]) - K256[t] - m1[t]) & M32
        cv0 = [A[-1], A[-2], A[-3], A[-4], E[-1], E[-2], E[-3], E[-4]]
        h1 = sha256_compress_n(cv0, m1, 39); h2 = sha256_compress_n(cv0, m2, 39)
        assert m1 != m2 and h1 == h2, f"VERIFY FAILED! h1={h1} h2={h2}"
        return (tag, "39R COLLISION!!", dt, cv0, m1, m2, h1)
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None)

if __name__ == "__main__":
    print("\n=== [2] LIVE 39-ROUND (60.9%!!) SHA-256 SFS COLLISION HUNT WITH 96-BIT FREE W[13,14,15] + W[0..6] BACK-COMPENSATION ===", flush=True)
    tasks = []
    for b in (31, 30, 29):
        for sd in range(1, 5):
            tasks.append((f"b{b}_free_s{sd}", b, 19, False, sd, 35))
        tasks.append((f"b{b}_a9z_s1", b, 19, True, 1, 35))
    hits = []
    with ProcessPoolExecutor(max_workers=15) as ex:
        for res in ex.map(solve_39r_sfs_with_free_w13_14_15, tasks):
            tag, st, dt, cv0, m1, m2, h1 = res
            print(f"  [{tag:14s}] {st:15s} ({dt:5.2f}s)" + (f" | H39={[f'{x:08x}' for x in h1]}" if st=="39R COLLISION!!" else ""), flush=True)
            if st == "39R COLLISION!!":
                hits.append({"tag": tag, "cv0": cv0, "m1": m1, "m2": m2, "h39": h1})
    json.dump(hits, open("/home/devon/overnight_bt/wave125g_LIVE_39R_SFS_COLLISIONS.json", "w"), indent=2)
