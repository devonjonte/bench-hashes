import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w

def solve_r40_twoclaw(args):
    # Two-claw 40-round SHA-256 schedule (indices 0..39):
    #   Quiet zone W[q_start .. q_end-1] == 0 (q_len = q_end - q_start >= 13),
    #   Re-ignition at W[q_end] != 0, leaving (40 - q_end) >= 9 steps for the second local collision to close at step 39!!
    #   Minimize total NAF weight of the entire closing tail W[q_end .. 39]!
    tag, q_start, q_end, max_naf_tail, require_w31_naf1, tmax = args
    R = 40
    c = CNF()
    W1 = [c.vec() for _ in range(R)]; W2 = [c.vec() for _ in range(R)]
    for i in range(16, R):
        c.eqv(W1[i], c.add32(c.add32(c.s1v(W1[i-2]), W1[i-7]), c.add32(c.s0v(W1[i-15]), W1[i-16])))
        c.eqv(W2[i], c.add32(c.add32(c.s1v(W2[i-2]), W2[i-7]), c.add32(c.s0v(W2[i-15]), W2[i-16])))
    for i in range(q_start, q_end):
        c.eqv(W1[i], W2[i])
    c.diff_nonzero(W1[q_end], W2[q_end])
    # Collect NAF bits on tail W[q_end .. 39]!
    tail_lits = []
    for i in range(q_end, R):
        ls = c.signed_diff_bits(W1[i], W2[i])
        if i == q_end and require_w31_naf1:
            c.at_most(ls, 1)
        tail_lits.extend(ls)
    c.at_most(tail_lits, max_naf_tail)
    fn = f"/tmp/w121c_{tag}.cnf"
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
        nz_tail = [(i, naf_w((w2[i]-w1[i])&M32), f"0x{(w2[i]-w1[i])&M32:08x}") for i in range(q_end, R) if w1[i]!=w2[i]]
        nz_head = [i for i in range(q_start) if w1[i]!=w2[i]]
        tot_t = sum(x[1] for x in nz_tail)
        return (tag, q_start, q_end, max_naf_tail, "SAT!!", dt, tot_t, nz_tail, nz_head, w1[:16], w2[:16])
    return (tag, q_start, q_end, max_naf_tail, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None, None)

if __name__ == "__main__":
    print("=== WAVE 121C: EXACT SHA256-r40 TWO-CLAW TAIL SCHEDULE OPTIMA (WITH L >= 9 CLOSING WINDOW W[30..39] & W[31..39]!!) ===", flush=True)
    # Remember our Lean 4 theorem sha2_all_width_no_lc_le_8: closing a local collision at step 39 REQUIRES re-ignition at q_end <= 31!!
    # Check ALL valid (q_start, q_end) with q_end in {30, 31} and quiet length q >= 13:
    #   1. (16, 31): q = 15 (MAX quiet zone!!), 9-step closing window 31..39!
    #   2. (17, 31): q = 14, 9-step closing window 31..39!
    #   3. (18, 31): q = 13, 9-step closing window 31..39!
    #   4. (16, 30): q = 14, 10-step closing window 30..39!
    #   5. (17, 30): q = 13, 10-step closing window 30..39!
    #   6. (15, 30): q = 15 (MAX quiet zone!!), 10-step closing window 30..39!
    tasks = []
    for (qs, qe) in [(16, 31), (17, 31), (18, 31), (15, 30), (16, 30), (17, 30)]:
        for mn in [4, 5, 6, 7, 8, 10]:
            tasks.append((f"q{qs}_{qe}_n{mn}", qs, qe, mn, False, 20))
    hits = []
    with ProcessPoolExecutor(max_workers=36) as ex:
        for res in ex.map(solve_r40_twoclaw, tasks):
            tag, qs, qe, mn, st, dt, tot_t, nz_t, nz_h, m1, m2 = res
            if st != "TO":
                print(f"  [{tag:14s} q={qe-qs:2d} tail={40-qe:2d}] {st:6s} ({dt:5.2f}s)" + (f" tot_naf={tot_t} tail={nz_t} head_nz={nz_h}" if nz_t else ""), flush=True)
            else:
                print(f"  [{tag:14s} q={qe-qs:2d} tail={40-qe:2d}] TO     ({dt:5.2f}s)", flush=True)
            if st == "SAT!!":
                hits.append({"tag": tag, "q_start": qs, "q_end": qe, "tot_naf_tail": tot_t, "nz_tail": nz_t, "nz_head": nz_h, "m1": m1, "m2": m2})
    json.dump(hits, open("/home/devon/overnight_bt/wave121c_SHA256_R40_TWOCLAW_HITS.json", "w"), indent=2)
