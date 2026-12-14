import time, json, random, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave125e_SHA256_R39_LIVE_CONCRETE_39ROUND_SFS_COLLISION import S0, S1, ch, maj, sha256_compress_n

r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
by_b = {h["b"]: (h["m1"], h["m2"]) for h in r39_fam}

def exp39(m):
    w = list(m)
    for i in range(16, 39): w.append((s1(w[i-2])+w[i-7]+s0(w[i-15])+w[i-16])&M32)
    return w

# === [1] VERIFY THE EXACT 128-BIT FREE (W[7], W[13], W[14], W[15]) BACK-COMPENSATION INVARIANCE THEOREM!! ===
# Look! Given ANY concrete 39-round schedule (m1, m2) with W[0..7]==W'[0..7] and W[27..38]==W'[27..38]:
# Pick ARBITRARY W[7], W[13], W[14], W[15] (128 COMPLETELY FREE BITS!!), and solve W[6], W[5], W[4], W[3], W[2], W[1], W[0]
# backward in O(1) (7 subtractions!) so W[16..22] stay 100% BIT-FOR-BIT IDENTICAL to w1_0[16..22]!!
# WAIT: check W[23..38]!
#   W[23] = s1(W[21]) + W[16] + s0(W[8])  + W[7]  -> shifts BOTH W1[23], W2[23] by ΔW[7] (same on both, ZERO diff!!),
#                                                    WAIT: W[23] enters W[25] = s1(W[23]) + ... (same on both!), W[30], W[38]!
#   SO FOR W[7] FIXED (96 FREE BITS W[13, 14, 15]!!), W[16..27] ARE ALL 100% BIT-FOR-BIT IDENTICAL (BOTH VALUES AND DIFFS!!)
#   AND W[28..38] HAVE ZERO DIFFERENCE IDENTICALLY!!
print("=== [1] VERIFYING EXACT 96-BIT FREE (W[13], W[14], W[15]) + 7-WORD W[0..6] BACK-COMPENSATION THEOREM ===", flush=True)
rng = random.Random(12345)
for b in (29, 30, 31):
    m1_0, m2_0 = by_b[b]
    w1_0, w2_0 = exp39(m1_0), exp39(m2_0)
    ok_exact_w16_27 = 0; ok_all_39_diffs = 0
    for _ in range(1000):
        n1, n2 = list(m1_0), list(m2_0)
        for idx in (13, 14, 15):
            v = rng.getrandbits(32); n1[idx] = v; n2[idx] = v
        # Exact 7-word O(1) back-compensation keeping W[16..22] BIT-EXACT!
        n1[6] = (w1_0[22] - s1(w1_0[20]) - n1[15] - s0(n1[7])) & M32; n2[6] = n1[6]
        n1[5] = (w1_0[21] - s1(w1_0[19]) - n1[14] - s0(n1[6])) & M32; n2[5] = n1[5]
        n1[4] = (w1_0[20] - s1(w1_0[18]) - n1[13] - s0(n1[5])) & M32; n2[4] = n1[4]
        n1[3] = (w1_0[19] - s1(w1_0[17]) - n1[12] - s0(n1[4])) & M32; n2[3] = n1[3]
        n1[2] = (w1_0[18] - s1(w1_0[16]) - n1[11] - s0(n1[3])) & M32; n2[2] = n1[2]
        n1[1] = (w1_0[17] - s1(n1[15])   - n1[10] - s0(n1[2])) & M32; n2[1] = n1[1]
        n1[0] = (w1_0[16] - s1(n1[14])   - n1[9]  - s0(n1[1])) & M32; n2[0] = n1[0]
        nw1, nw2 = exp39(n1), exp39(n2)
        if all(nw1[i] == w1_0[i] and nw2[i] == w2_0[i] for i in range(16, 28)): ok_exact_w16_27 += 1
        if all((nw2[i]-nw1[i])&M32 == (w2_0[i]-w1_0[i])&M32 for i in range(39)): ok_all_39_diffs += 1
    print(f"  b={b}: W[16..27] BIT-IDENTICAL: {ok_exact_w16_27}/1000 | ALL 39 ΔW[0..38] BIT-EXACT: {ok_all_39_diffs}/1000!!", flush=True)

# === [2] EXACT DIFFERENTIAL CONDITION COUNT (PROBABILITY PRICE) OF OUR SHA256-r39 b=31 / b=30 / b=29 TAILS (STEPS 18..26)!! ===
# Compute exact bit conditions in Steps 18..26 from our concrete SAT solutions in wave125d!
# Even better: minimize TOTAL active signed bits in (ΔA[16..22], ΔE[16..22]) for b=31, 30, 29 so we find the
# HIGHEST-PROBABILITY Steps 18..26 closure for SHA256-r39!!
def min_tail_diff_r39(args):
    b, max_ae_naf, tmax = args
    m1_0, m2_0 = by_b[b]
    w1_0, w2_0 = exp39(m1_0), exp39(m2_0)
    kw1 = {t: (K256[t] + w1_0[t]) & M32 for t in range(39)}
    kw2 = {t: (K256[t] + w2_0[t]) & M32 for t in range(39)}
    from wave125f_SHA256_R39_FROZEN_W_SFS_COLLISION_AND_TAIL_PRICE import add_sha256_steps_const_kw
    c = CNF()
    Ax, Ay, Ex, Ey = add_sha256_steps_const_kw(c, kw1, kw2, 18, 26, zero_in=False, zero_out=True)
    for i in range(19, 27): c.eqv(Ax[i], Ay[i])
    lits = []
    for i in range(18, 23):
        lits.extend(c.signed_diff_bits(Ax[i], Ay[i]))
        lits.extend(c.signed_diff_bits(Ex[i], Ey[i]))
    c.at_most(lits, max_ae_naf)
    fn = f"/tmp/w125h_tail_b{b}_n{max_ae_naf}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        dA = [(i, naf_w((rd(Ay[i])-rd(Ax[i]))&M32), f"0x{(rd(Ay[i])-rd(Ax[i]))&M32:08x}") for i in range(14, 27) if rd(Ax[i])!=rd(Ay[i])]
        dE = [(i, naf_w((rd(Ey[i])-rd(Ex[i]))&M32), f"0x{(rd(Ey[i])-rd(Ex[i]))&M32:08x}") for i in range(14, 27) if rd(Ex[i])!=rd(Ey[i])]
        tot = sum(x[1] for x in dA if x[0]>=18) + sum(x[1] for x in dE if x[0]>=18)
        return (b, max_ae_naf, "SAT!!", dt, tot, dA, dE)
    return (b, max_ae_naf, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None)

# === [3] ALSO TEST FRONT STEPS 8..16 (zero_in=True at Step 8!) MINIMIZING NAF(ΔA[13..16]) + NAF(ΔE[13..16])!! ===
def min_front_r39(args):
    b, max_end_naf, tmax = args
    m1_0, m2_0 = by_b[b]
    w1_0, w2_0 = exp39(m1_0), exp39(m2_0)
    kw1 = {t: (K256[t] + w1_0[t]) & M32 for t in range(39)}
    kw2 = {t: (K256[t] + w2_0[t]) & M32 for t in range(39)}
    from wave125f_SHA256_R39_FROZEN_W_SFS_COLLISION_AND_TAIL_PRICE import add_sha256_steps_const_kw
    c = CNF()
    Ax, Ay, Ex, Ey = add_sha256_steps_const_kw(c, kw1, kw2, 8, 16, zero_in=True, zero_out=False)
    lits = []
    for i in range(13, 17):
        lits.extend(c.signed_diff_bits(Ax[i], Ay[i]))
        lits.extend(c.signed_diff_bits(Ex[i], Ey[i]))
    c.at_most(lits, max_end_naf)
    fn = f"/tmp/w125h_front_b{b}_n{max_end_naf}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        dA = [(i, naf_w((rd(Ay[i])-rd(Ax[i]))&M32), f"0x{(rd(Ay[i])-rd(Ax[i]))&M32:08x}") for i in range(8, 17) if rd(Ax[i])!=rd(Ay[i])]
        dE = [(i, naf_w((rd(Ey[i])-rd(Ex[i]))&M32), f"0x{(rd(Ey[i])-rd(Ex[i]))&M32:08x}") for i in range(8, 17) if rd(Ex[i])!=rd(Ey[i])]
        return (b, max_end_naf, "SAT!!", dt, dA, dE)
    return (b, max_end_naf, "UNSAT" if p.returncode==20 else "TO", dt, None, None)

if __name__ == "__main__":
    print("\n=== [2] EXACT GLOBAL MINIMUM NAF(ΔA[18..22], ΔE[18..22]) FOR SHA256-r39 STEPS 18..26 CLOSURE ===", flush=True)
    tt = [(b, mn, 15) for b in (31, 30, 29) for mn in (6, 7, 8, 9, 10, 12)]
    tail_res = []
    with ProcessPoolExecutor(max_workers=18) as ex:
        for res in ex.map(min_tail_diff_r39, tt):
            b, mn, st, dt, tot, dA, dE = res
            if st != "TO":
                print(f"  [tail b={b} NAF<={mn:2d}] {st:6s} ({dt:5.2f}s)" + (f" exact={tot} | dA18+={[x for x in dA if x[0]>=18]} dE18+={[x for x in dE if x[0]>=18]}" if st=="SAT!!" else ""), flush=True)
            else:
                print(f"  [tail b={b} NAF<={mn:2d}] TO     ({dt:5.2f}s)", flush=True)
            tail_res.append({"b": b, "max_naf": mn, "status": st, "dt": round(dt,3), "tot": tot, "dA": dA, "dE": dE})

    print("\n=== [3] FRONT STEPS 8..16 (zero_in=True!) MIN NAF(ΔA[13..16], ΔE[13..16]) ===", flush=True)
    ft = [(b, mn, 15) for b in (31, 29) for mn in (12, 16, 20, 24)]
    with ProcessPoolExecutor(max_workers=8) as ex:
        for res in ex.map(min_front_r39, ft):
            b, mn, st, dt, dA, dE = res
            print(f"  [front b={b} NAF13..16<={mn:2d}] {st:6s} ({dt:5.2f}s)" + (f" | dA13..16={[x for x in dA if x[0]>=13]}" if st=="SAT!!" else ""), flush=True)

    json.dump({"tail_optima": tail_res}, open("/home/devon/overnight_bt/wave125h_RESULTS.json", "w"), indent=2)
