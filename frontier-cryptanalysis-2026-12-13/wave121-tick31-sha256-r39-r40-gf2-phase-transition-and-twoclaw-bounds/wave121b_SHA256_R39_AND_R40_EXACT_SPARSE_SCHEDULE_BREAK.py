import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w

def solve_sparse_schedule(args):
    # Given target rounds R (39 or 40), exact zero-word set Z, and mandatory nonzero last word last_nz,
    # find concrete-pair (W1, W2) minimizing NAF(W[last_nz]) + NAF(expanded nonzero words)!
    tag, R, zero_set, last_nz, max_naf_last, max_naf_exp, tmax = args
    c = CNF()
    W1 = [c.vec() for _ in range(R)]; W2 = [c.vec() for _ in range(R)]
    for i in range(16, R):
        c.eqv(W1[i], c.add32(c.add32(c.s1v(W1[i-2]), W1[i-7]), c.add32(c.s0v(W1[i-15]), W1[i-16])))
        c.eqv(W2[i], c.add32(c.add32(c.s1v(W2[i-2]), W2[i-7]), c.add32(c.s0v(W2[i-15]), W2[i-16])))
    for i in zero_set:
        if i < R: c.eqv(W1[i], W2[i])
    c.diff_nonzero(W1[last_nz], W2[last_nz])
    # Cap NAF of last_nz (e.g. <= 1 for single-bit local collision closure!)
    l_last = c.signed_diff_bits(W1[last_nz], W2[last_nz])
    c.at_most(l_last, max_naf_last)
    # Cap total NAF of all expanded nonzero words!
    exp_lits = []
    for i in range(16, R):
        if i not in zero_set:
            exp_lits.extend(c.signed_diff_bits(W1[i], W2[i]))
    if max_naf_exp < 100:
        c.at_most(exp_lits, max_naf_exp)
    fn = f"/tmp/w121b_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        w1 = [rd(W1[i]) for i in range(R)]; w2 = [rd(W2[i]) for i in range(R)]
        for i in range(16, R):
            assert w1[i] == (s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32
            assert w2[i] == (s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32
        nz = [(i, naf_w((w2[i]-w1[i])&M32), f"0x{(w2[i]-w1[i])&M32:08x}") for i in range(R) if w1[i]!=w2[i]]
        return (tag, R, "SAT!!", dt, nz, w1[:16], w2[:16])
    return (tag, R, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None)

if __name__ == "__main__":
    print("=== WAVE 121B: EXACT P8-CLASS SPARSE SCHEDULE SEARCH FOR SHA256-r39 & SHA256-r40 (UNTOUCHED!!) ===", flush=True)
    tasks = [
        # 1. Sanity / 39-round P8-shifted+1: active {8,9,10,11,12, 16,17, 24,26}, zeros {0..7, 13..15, 18..23, 25, 27..38}!
        ("r39_p8shift1_exact", 39, set(range(0,8))|{13,14,15}|set(range(18,24))|{25}|set(range(27,39)), 26, 1, 10, 20),
        ("r39_p8shift1_free15", 39, set(range(0,8))|{13,14}|set(range(18,24))|{25}|set(range(27,39)), 26, 1, 12, 20),
        # 2. 40-round P8-shifted+2: zeros {0..8} (9 leading zeros!), trailing {28..39} (12 trailing zeros!), last_nz=27!
        #    Try allowing W[14,15] active (cancels W[16,17]?) and W[16..18] active!
        ("r40_s28_L9_a14_15",   40, set(range(0,9))|set(range(19,25))|{26}|set(range(28,40)), 27, 1, 10, 25),
        ("r40_s28_L9_a16_18",   40, set(range(0,9))|{14,15}|set(range(19,25))|{26}|set(range(28,40)), 27, 1, 12, 25),
        ("r40_s28_L8_a14_15",   40, set(range(0,8))|set(range(19,25))|{26}|set(range(28,40)), 27, 1, 10, 25),
        ("r40_s28_L7_a14_15",   40, set(range(0,7))|set(range(19,25))|{26}|set(range(28,40)), 27, 1, 10, 25),
        # 3. 40-round with 13 trailing zeros {27..39} (last_nz=26!) — EVEN SHORTER BRIDGE (18 steps from L=8!!):
        ("r40_s27_L8_a14_15",   40, set(range(0,8))|set(range(18,24))|{25}|set(range(27,40)), 26, 1, 10, 25),
        ("r40_s27_L7_a14_15",   40, set(range(0,7))|set(range(18,24))|{25}|set(range(27,40)), 26, 1, 10, 25),
        ("r40_s27_L6_a14_15",   40, set(range(0,6))|set(range(18,24))|{25}|set(range(27,40)), 26, 1, 10, 25),
        # 4. 40-round with 14 trailing zeros {26..39} (last_nz=25!) — SAME LENGTH AS P8 (7..25!!):
        ("r40_s26_L7_p8gap",    40, set(range(0,7))|set(range(17,23))|{24}|set(range(26,40)), 25, 1, 10, 25),
        ("r40_s26_L6_p8gap",    40, set(range(0,6))|set(range(17,23))|{24}|set(range(26,40)), 25, 1, 10, 25),
        ("r40_s26_L7_free16_24",40, set(range(0,7))|set(range(17,22))|set(range(26,40)),       25, 1, 12, 25),
        # 5. 40-round with 15 trailing zeros {25..39} (MAX POSSIBLE QUIET ZONE = 15!! last_nz=24!):
        ("r40_s25_L7_max15",    40, set(range(0,7))|set(range(17,22))|set(range(25,40)),       24, 1, 12, 25),
        ("r40_s25_L6_max15",    40, set(range(0,6))|set(range(17,22))|set(range(25,40)),       24, 1, 12, 25),
        # 6. 40-round with 11 trailing zeros {29..39} (last_nz=28, 10 leading zeros L=10!):
        ("r40_s29_L10_gap",     40, set(range(0,10))|set(range(20,26))|{27}|set(range(29,40)), 28, 1, 12, 25),
        ("r40_s29_L9_gap",      40, set(range(0,9))|set(range(20,26))|{27}|set(range(29,40)),  28, 1, 12, 25),
    ]
    hits = []
    with ProcessPoolExecutor(max_workers=16) as ex:
        for res in ex.map(solve_sparse_schedule, tasks):
            tag, R, st, dt, nz, m1, m2 = res
            print(f"  [{tag:22s} r={R}] {st:6s} ({dt:5.2f}s)" + (f" | nz={nz}" if nz else ""), flush=True)
            if st == "SAT!!":
                hits.append({"tag": tag, "R": R, "nz": nz, "m1": m1, "m2": m2})
    json.dump(hits, open("/home/devon/overnight_bt/wave121b_SHA256_R39_R40_HITS.json", "w"), indent=2)
