import time, subprocess, sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave75a_SHA256_SFS_QUIET_ZONE_COLLISION as w75

def test_schedule(lc_start, lc_end, nr, max_hw_active=None, timeout_s=5):
    # Pure message schedule: W[0..lc_start-1] == W'[...], W[lc_end+1..nr-1] == W'[...], W[lc_start] != W'[lc_start], W[lc_end] != W'[lc_end]!
    cnf = w75.CNF()
    quiet = set(range(0, lc_start)) | set(range(lc_end + 1, nr))
    W = [cnf.word() for _ in range(16)]
    Wp = [W[t] if (t in quiet) else cnf.word() for t in range(16)]
    for t in range(16, nr):
        wt = cnf.add_many([cnf.s1_w(W[t-2]), W[t-7], cnf.s0_w(W[t-15]), W[t-16]])
        W.append(wt)
        if t in quiet:
            wpt = cnf.add_many([cnf.s1_w(Wp[t-2]), Wp[t-7], cnf.s0_w(Wp[t-15]), Wp[t-16]])
            cnf.eq_w(wt, wpt)
            Wp.append(wt)
        else:
            Wp.append(cnf.add_many([cnf.s1_w(Wp[t-2]), Wp[t-7], cnf.s0_w(Wp[t-15]), Wp[t-16]]))
    # Require W[lc_start] != W'[lc_start] AND W[lc_end] != W'[lc_end]
    cnf.cl.append([cnf.xor2(W[lc_start][i], Wp[lc_start][i]) for i in range(32)])
    cnf.cl.append([cnf.xor2(W[lc_end][i], Wp[lc_end][i]) for i in range(32)])

    fn = f"/tmp/w81b4_s{lc_start}_e{lc_end}_n{nr}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    try:
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", fn], capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return ("TO", timeout_s, None)
    dt = time.time() - t0
    if res.returncode == 20: return ("UNSAT", dt, None)
    if res.returncode == 10:
        vals = {}
        for line in res.stdout.splitlines():
            if line.startswith("v "):
                for tok in line.split()[1:]:
                    v = int(tok)
                    if v != 0: vals[abs(v)] = 1 if v > 0 else 0
        def gw(w): return sum(((1 if vals.get(w[i], 0) else 0) << i) for i in range(32))
        W1 = [gw(W[t]) for t in range(nr)]
        W2 = [gw(Wp[t]) for t in range(nr)]
        act = [(t, bin(W1[t]^W2[t]).count("1")) for t in range(nr) if W1[t] != W2[t]]
        return ("SAT", dt, act)
    return ("ERR", dt, None)

if __name__ == "__main__":
    print("=== PURE SHA-256 MESSAGE-SCHEDULE FEASIBILITY CENSUS FOR SINGLE-LC COLLISIONS (nr=24..28) ===")
    for nr in [24, 25, 26, 27, 28]:
        print(f"\n--- Target nr = {nr} steps ---")
        for lc_start in range(4, 15):
            for L in [9, 10, 11, 12]:
                lc_end = lc_start + L - 1
                if lc_end >= nr: continue
                st, dt, act = test_schedule(lc_start, lc_end, nr, timeout_s=4)
                if st == "SAT":
                    zeros_inside = [t for t in range(lc_start, lc_end+1) if all(a[0] != t for a in act)]
                    print(f"  SAT! [{lc_start:2d}..{lc_end:2d}] (L={L:2d}, tail_q={nr-1-lc_end:2d}) in {dt:.2f}s | active={len(act)}/{L} | forced_0_inside={zeros_inside}")
                elif st == "TO":
                    print(f"  TO   [{lc_start:2d}..{lc_end:2d}] (L={L:2d}, tail_q={nr-1-lc_end:2d})")
