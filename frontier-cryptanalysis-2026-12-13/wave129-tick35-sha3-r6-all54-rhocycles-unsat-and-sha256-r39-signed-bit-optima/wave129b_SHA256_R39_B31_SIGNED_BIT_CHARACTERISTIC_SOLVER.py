import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w

# Signed bit encoding: pair (p, n) with [-p, -n]: (0,0)=0, (1,0)=+1, (0,1)=-1.
SD_ENC = {0: (0, 0), 1: (1, 0), -1: (0, 1)}
SD_VALS = (0, 1, -1)

def add_table_clauses(c, bit_vars, allowed_tuples):
    """Exact CNF clauses forbidding all tuples NOT in allowed_tuples (uses Quine-like direct clauses for tiny arity <= 8)."""
    k = len(bit_vars)
    # Enumerate only valid combinations of signed-bit pairs (skip (1,1))
    # Instead, pass variables grouped by signed-bit pairs or plain booleans!
    assert k <= 8
    for mask in range(1 << k):
        tup = tuple((mask >> i) & 1 for i in range(k))
        if tup not in allowed_tuples:
            c.cl.append([(-bit_vars[i] if tup[i] else bit_vars[i]) for i in range(k)])

def build_func3_tables(fn):
    """For 3-input Boolean fn(x,y,z)->o, return (allowed_4sd_tuples, prob_weight_dict) over (dx,dy,dz,do)."""
    allowed = set(); weights = {}
    for dx in SD_VALS:
        xs = [(0,0),(1,1)] if dx==0 else ([(0,1)] if dx==1 else [(1,0)])
        for dy in SD_VALS:
            ys = [(0,0),(1,1)] if dy==0 else ([(0,1)] if dy==1 else [(1,0)])
            for dz in SD_VALS:
                zs = [(0,0),(1,1)] if dz==0 else ([(0,1)] if dz==1 else [(1,0)])
                tot = len(xs)*len(ys)*len(zs)
                cnt = {-1: 0, 0: 0, 1: 0}
                for x,xp in xs:
                    for y,yp in ys:
                        for z,zp in zs:
                            cnt[fn(xp,yp,zp) - fn(x,y,z)] += 1
                for do in SD_VALS:
                    if cnt[do] > 0:
                        allowed.add((dx, dy, dz, do))
                        # Exact -log2(cnt[do]/tot) in {0, 1, 2, 3} (or 0.415 for 3/4, round to integer halves!)
                        # Exact rational prob = cnt[do] / tot
                        weights[(dx, dy, dz, do)] = (cnt[do], tot)
    return allowed, weights

XOR3_OK, XOR3_W = build_func3_tables(lambda x, y, z: x ^ y ^ z)
CH_OK,   CH_W   = build_func3_tables(lambda x, y, z: (x & y) ^ ((1 - x) & z))
MAJ_OK,  MAJ_W  = build_func3_tables(lambda x, y, z: (x & y) ^ (x & z) ^ (y & z))

# Exact binary signed add: dx + dy + dcin = 2*dcout + dout, with all 5 in {-1,0,+1} AND concrete existence!
# Check concrete existence: does there exist concrete (x,x'),(y,y'),(cin,cin') matching (dx,dy,dcin) giving (dcout,dout)?
ADD2_OK = set(); ADD2_W = {}
for dx in SD_VALS:
    xs = [(0,0),(1,1)] if dx==0 else ([(0,1)] if dx==1 else [(1,0)])
    for dy in SD_VALS:
        ys = [(0,0),(1,1)] if dy==0 else ([(0,1)] if dy==1 else [(1,0)])
        for dc in SD_VALS:
            cs = [(0,0),(1,1)] if dc==0 else ([(0,1)] if dc==1 else [(1,0)])
            tot = len(xs)*len(ys)*len(cs)
            cnt = {}
            for x,xp in xs:
                for y,yp in ys:
                    for ci,cip in cs:
                        s = x + y + ci; sp = xp + yp + cip
                        key = ((sp>>1)-(s>>1), (sp&1)-(s&1))
                        cnt[key] = cnt.get(key, 0) + 1
            for (dco, do), k in cnt.items():
                ADD2_OK.add((dx, dy, dc, dco, do))
                ADD2_W[(dx, dy, dc, dco, do)] = (k, tot)

print(f"Precomputed exact signed-bit tables: XOR3={len(XOR3_OK)}, CH={len(CH_OK)}, MAJ={len(MAJ_OK)}, ADD2={len(ADD2_OK)}", flush=True)

def new_sd_bit(c):
    p, n = c.new(), c.new()
    c.cl.append([-p, -n])
    return (p, n)

def new_sd_word(c): return [new_sd_bit(c) for _ in range(32)]

def fix_sd_bit(c, b, val):
    p, n = b; vp, vn = SD_ENC[val]
    c.cl.append([p if vp else -p])
    c.cl.append([n if vn else -n])

def fix_sd_word_zero(c, W):
    for p, n in W: c.cl.append([-p]); c.cl.append([-n])

def fix_sd_word_mod(c, W, delta_mod):
    """Constrain signed word W so sum 2^j W[j] == delta_mod (mod 2^32): W[j] = bit_j(delta) + c_j - 2*c_{j+1}, c_j in {0,1}."""
    cs = [None] + [c.new() for _ in range(32)]  # c_0 = 0, c_32 free (mod 2^32)
    for j in range(32):
        bj = (delta_mod >> j) & 1
        p, n = W[j]; c1 = cs[j+1]
        if j == 0:
            # W[0] = bj - 2*c1 -> bj=0: c1=0,W=0; bj=1: (c1=0,W=+1) or (c1=1,W=-1)
            if bj == 0:
                c.cl.append([-c1]); c.cl.append([-p]); c.cl.append([-n])
            else:
                # p <-> !c1, n <-> c1
                c.cl.append([p, c1]); c.cl.append([-p, -c1])
                c.cl.append([n, -c1]); c.cl.append([-n, c1])
        else:
            c0 = cs[j]
            # Allowed (c0, c1, p, n) such that (p-n) == bj + c0 - 2*c1 and !(p&n)
            ok = set()
            for v0 in (0, 1):
                for v1 in (0, 1):
                    w = bj + v0 - 2*v1
                    if w in (-1, 0, 1):
                        vp, vn = SD_ENC[w]; ok.add((v0, v1, vp, vn))
            for v0 in (0, 1):
                for v1 in (0, 1):
                    for vp, vn in ((0,0),(1,0),(0,1)):
                        if (v0, v1, vp, vn) not in ok:
                            c.cl.append([(-c0 if v0 else c0), (-c1 if v1 else c1), (-p if vp else p), (-n if vn else n)])

def add_func3_bit(c, bx, by, bz, bo, ok_set):
    px,nx = bx; py,ny = by; pz,nz = bz; po,no = bo
    for dx in SD_VALS:
        vpx,vnx = SD_ENC[dx]
        for dy in SD_VALS:
            vpy,vny = SD_ENC[dy]
            for dz in SD_VALS:
                vpz,vnz = SD_ENC[dz]
                for do in SD_VALS:
                    if (dx,dy,dz,do) not in ok_set:
                        vpo,vno = SD_ENC[do]
                        # Minimal literal per signed bit: if dx==0 need (px or nx); if dx==+1 need -px; if dx==-1 need -nx!
                        lits = []
                        for (p, n), d in ((bx, dx), (by, dy), (bz, dz), (bo, do)):
                            if d == 0: lits.extend([p, n])
                            elif d == 1: lits.append(-p)
                            else: lits.append(-n)
                        c.cl.append(lits)

def add_sd_add2_word(c, X, Y, Out):
    """Constrain Out = X + Y (mod 2^32) with concrete-realizable signed carry in {-1,0,+1}."""
    cs = [None] + [new_sd_bit(c) for _ in range(32)]
    for j in range(32):
        bx, by, bo, bco = X[j], Y[j], Out[j], cs[j+1]
        if j == 0:
            for dx in SD_VALS:
                for dy in SD_VALS:
                    for dco in SD_VALS:
                        for do in SD_VALS:
                            if (dx, dy, 0, dco, do) not in ADD2_OK:
                                lits = []
                                for (p, n), d in ((bx, dx), (by, dy), (bco, dco), (bo, do)):
                                    if d == 0: lits.extend([p, n])
                                    elif d == 1: lits.append(-p)
                                    else: lits.append(-n)
                                c.cl.append(lits)
        else:
            bci = cs[j]
            for dx in SD_VALS:
                for dy in SD_VALS:
                    for dci in SD_VALS:
                        for dco in SD_VALS:
                            for do in SD_VALS:
                                if (dx, dy, dci, dco, do) not in ADD2_OK:
                                    lits = []
                                    for (p, n), d in ((bx, dx), (by, dy), (bci, dci), (bco, dco), (bo, do)):
                                        if d == 0: lits.extend([p, n])
                                        elif d == 1: lits.append(-p)
                                        else: lits.append(-n)
                                    c.cl.append(lits)

def ror_sd(W, r): return [W[(j + r) % 32] for j in range(32)]

def build_sha256_signed_cnf(delta_w_map, t_start, t_end, zero_in=True, zero_out=True, max_act=None, free_a_quiet=None):
    """Build exact signed-bit SHA-256 characteristic CNF on steps [t_start..t_end]."""
    c = CNF()
    A = {i: new_sd_word(c) for i in range(t_start-4, t_end+1)}
    E = {i: new_sd_word(c) for i in range(t_start-4, t_end+1)}
    if zero_in:
        for i in range(t_start-4, t_start):
            fix_sd_word_zero(c, A[i]); fix_sd_word_zero(c, E[i])
    if zero_out:
        for i in range(t_end-3, t_end+1):
            fix_sd_word_zero(c, A[i]); fix_sd_word_zero(c, E[i])
    if free_a_quiet:
        for i in free_a_quiet: fix_sd_word_zero(c, A[i])

    dW = {}
    for t in range(t_start, t_end+1):
        dW[t] = new_sd_word(c)
        dw = delta_w_map.get(t, 0)
        if dw == 0: fix_sd_word_zero(c, dW[t])
        else: fix_sd_word_mod(c, dW[t], dw)

        # S1(E[t-1]) and Ch(E[t-1], E[t-2], E[t-3])
        S1 = new_sd_word(c); Ch = new_sd_word(c)
        e6, e11, e25 = ror_sd(E[t-1], 6), ror_sd(E[t-1], 11), ror_sd(E[t-1], 25)
        for j in range(32):
            add_func3_bit(c, e6[j], e11[j], e25[j], S1[j], XOR3_OK)
            add_func3_bit(c, E[t-1][j], E[t-2][j], E[t-3][j], Ch[j], CH_OK)
        # T1 = ((E[t-4] + S1) + Ch) + dW[t]
        u1 = new_sd_word(c); u2 = new_sd_word(c); T1 = new_sd_word(c)
        add_sd_add2_word(c, E[t-4], S1, u1)
        add_sd_add2_word(c, u1, Ch, u2)
        add_sd_add2_word(c, u2, dW[t], T1)
        # E[t] = A[t-4] + T1
        add_sd_add2_word(c, A[t-4], T1, E[t])

        # S0(A[t-1]) and Maj(A[t-1], A[t-2], A[t-3])
        S0 = new_sd_word(c); Maj = new_sd_word(c)
        a2, a13, a22 = ror_sd(A[t-1], 2), ror_sd(A[t-1], 13), ror_sd(A[t-1], 22)
        for j in range(32):
            add_func3_bit(c, a2[j], a13[j], a22[j], S0[j], XOR3_OK)
            add_func3_bit(c, A[t-1][j], A[t-2][j], A[t-3][j], Maj[j], MAJ_OK)
        # A[t] = (T1 + S0) + Maj
        v1 = new_sd_word(c)
        add_sd_add2_word(c, T1, S0, v1)
        add_sd_add2_word(c, v1, Maj, A[t])

    # Active-bit indicator vars for A[t_start..t_end] and E[t_start..t_end]
    act_vars = []
    for t in range(t_start, t_end+1):
        for W in (A[t], E[t]):
            for p, n in W:
                a = c.new()
                c.cl.append([-p, a]); c.cl.append([-n, a]); c.cl.append([-a, p, n])
                act_vars.append(a)
    if max_act is not None:
        c.at_most(act_vars, max_act)
    return c, A, E, dW, act_vars

def solve_job(args):
    tag, dw_map, t_start, t_end, max_act, a_quiet, tmax = args
    c, A, E, dW, _ = build_sha256_signed_cnf(dw_map, t_start, t_end, True, True, max_act, a_quiet)
    fn = f"/tmp/w129b_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    if st != "SAT!!":
        return (tag, st, dt, None)
    vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
    def rd_sd(W): return [(1 if p in vals else (-1 if n in vals else 0)) for p, n in W]
    def hw_sd(sd): return sum(1 for x in sd if x != 0)
    def fmt_sd(sd): return "".join("+" if x==1 else ("-" if x==-1 else ".") for x in reversed(sd))
    tot_a = tot_e = 0
    rows = []
    for t in range(t_start, t_end+1):
        sa, se, sw = rd_sd(A[t]), rd_sd(E[t]), rd_sd(dW[t])
        ha, he, hw = hw_sd(sa), hw_sd(se), hw_sd(sw)
        tot_a += ha; tot_e += he
        rows.append((t, ha, he, hw, fmt_sd(sa), fmt_sd(se), fmt_sd(sw)))
    return (tag, st, dt, {"tot_act": tot_a + tot_e, "tot_a": tot_a, "tot_e": tot_e, "rows": rows})

if __name__ == "__main__":
    r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
    dw_by_b = {}
    for h in r39_fam:
        m1, m2 = h["m1"], h["m2"]
        w1, w2 = list(m1), list(m2)
        for i in range(16, 39):
            w1.append((s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32)
            w2.append((s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32)
        dw_by_b[h["b"]] = {t: (w2[t] - w1[t]) & M32 for t in range(39)}
        nz = [(t, hex(dw_by_b[h["b"]][t]), naf_w(dw_by_b[h["b"]][t])) for t in range(39) if dw_by_b[h["b"]][t]]
        print(f"  b={h['b']} modular ΔW nonzero ({len(nz)} words): {nz}", flush=True)

    print("\n=== [1] CAUSAL SELF-TEST: Steps 23..38 (known NAF=6 16-round tail) & Steps 8..26 (FULL 39-ROUND COLLISION!) ===", flush=True)
    # Wait: in our 39r schedule, ΔW[27..38]==0 and ΔW[0..7]==0!
    # So Steps 8..26 with ΔA[4..7]=ΔE[4..7]=0 AND ΔA[23..26]=ΔE[23..26]=0 is ALREADY a FULL 39-round collision (Steps 27..38 stay ZERO!)
    # Wait: NO! ΔW[26]=0x80000000 != 0, so ΔA[26]=ΔE[26]=0 requires ΔE[22] != 0 to cancel ΔW[26]!
    # That means ΔA[23..26] == 0 AND ΔE[23..26] == 0 IS ALREADY COMPLETE! Check: at Step 27, E[23..26]=0, A[23..26]=0, ΔW[27..38]=0 => ZERO ALL THE WAY TO STEP 38!!
    # Let's check BOTH Steps 18..26 (9-step tail test) AND FULL Steps 8..26 (COMPLETE 39-ROUND DIFFERENTIAL CHARACTERISTIC!!)
    tasks = [
        ("selftest_b31_18_26", dw_by_b[31], 18, 26, 40,  None, 10),
        ("b31_full_8_26_free", dw_by_b[31],  8, 26, None, None, 40),
        ("b31_full_8_26_a120", dw_by_b[31],  8, 26, 120, None, 40),
        ("b31_full_8_26_a80",  dw_by_b[31],  8, 26,  80, None, 40),
        ("b31_full_8_26_a60",  dw_by_b[31],  8, 26,  60, None, 40),
        ("b31_full_8_26_a45",  dw_by_b[31],  8, 26,  45, None, 40),
        ("b31_full_8_26_aq",   dw_by_b[31],  8, 26,  80, [19,20,21,22], 40),
        ("b29_full_8_26_free", dw_by_b[29],  8, 26, None, None, 40),
        ("b29_full_8_26_a80",  dw_by_b[29],  8, 26,  80, None, 40),
        ("b29_full_8_26_a60",  dw_by_b[29],  8, 26,  60, None, 40),
        ("b30_full_8_26_a80",  dw_by_b[30],  8, 26,  80, None, 40),
        ("b30_full_8_26_a60",  dw_by_b[30],  8, 26,  60, None, 40),
    ]
    res_all = {}
    with ProcessPoolExecutor(max_workers=12) as ex:
        for tag, st, dt, info in ex.map(solve_job, tasks):
            if info:
                print(f"  [{tag:20s}] {st:6s} ({dt:5.2f}s) tot_act={info['tot_act']} (A={info['tot_a']}, E={info['tot_e']})", flush=True)
                res_all[tag] = {"status": st, "dt": round(dt,3), **info}
            else:
                print(f"  [{tag:20s}] {st:6s} ({dt:5.2f}s)", flush=True)
                res_all[tag] = {"status": st, "dt": round(dt,3)}
    # Print the sparsest FULL 39-round signed-bit characteristic found!
    fulls = [(v["tot_act"], k, v) for k, v in res_all.items() if k != "selftest_b31_18_26" and v["status"] == "SAT!!"]
    if fulls:
        fulls.sort()
        best_act, best_k, best_v = fulls[0]
        print(f"\n=== BEST FULL 39-ROUND SIGNED-BIT CHARACTERISTIC: {best_k} (tot_act={best_act}, A={best_v['tot_a']}, E={best_v['tot_e']}) ===", flush=True)
        for t, ha, he, hw, sa, se, sw in best_v["rows"]:
            print(f"  t={t:2d} | A({ha:2d})={sa} | E({he:2d})={se} | W({hw:2d})={sw}", flush=True)
    json.dump(res_all, open("/home/devon/overnight_bt/wave129b_SHA256_R39_SIGNED_BIT_RESULTS.json", "w"), indent=2)
