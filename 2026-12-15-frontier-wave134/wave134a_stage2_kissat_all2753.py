import time, json
from concurrent.futures import ProcessPoolExecutor
from wave123f_SHA3_256_R6_NONKERNEL_A5_3R_TRAIL_BREAK import solve_fixed_a3_to_r6_nonker_a5

if __name__ == "__main__":
    t0 = time.time()
    orbits = []
    with open("/home/devon/overnight_bt/wave134a_stage1_survivors.tsv") as f:
        for line in f:
            x1, y1a, y1b, x2, y2a, y2b, dz, ns = map(int, line.strip().split("\t"))
            orbits.append((x1, y1a, y1b, x2, y2a, y2b, dz, ns))
    print(f"=== WAVE 134A STAGE 2: EXACT KISSAT W=INF ON ALL {len(orbits)} STAGE-1 SURVIVORS ===", flush=True)
    tasks = [
        (f"o_{i}_{x1}{y1a}{y1b}_{x2}{y2a}{y2b}_{dz}",
         ((x1, y1a, 0), (x1, y1b, 0), (x2, y2a, dz), (x2, y2b, dz)),
         None, 0, 20)
        for i, (x1, y1a, y1b, x2, y2a, y2b, dz, ns) in enumerate(orbits)
    ]
    n_unsat = n_sat = n_to = 0
    sat_hits = []
    to_list = []
    max_dt = 0.0
    hardest = None
    with ProcessPoolExecutor(max_workers=64) as ex:
        for idx, res in enumerate(ex.map(solve_fixed_a3_to_r6_nonker_a5, tasks, chunksize=8)):
            tag, st, dt, w3, w4, w5, *_ = res
            if dt > max_dt:
                max_dt = dt
                hardest = (tag, st, round(dt, 3), orbits[idx])
            if st == "UNSAT":
                n_unsat += 1
            elif st == "SAT!!":
                n_sat += 1
                sat_hits.append((tag, w3, w4, w5, w3 + w4 + w5, orbits[idx]))
                print(f"  [!! W=INF SAT HIT !!] {tag}: w3={w3} w4={w4} w5={w5} tot={w3+w4+w5} orb={orbits[idx]}", flush=True)
            else:
                n_to += 1
                to_list.append((tag, st, round(dt, 3), orbits[idx]))
    elapsed = time.time() - t0
    print(f"=== STAGE 2 COMPLETE in {elapsed:.2f}s: UNSAT={n_unsat}/{len(orbits)}, SAT={n_sat}, TO={n_to}, max_dt={max_dt:.3f}s ===", flush=True)
    print(f"  hardest={hardest}", flush=True)
    if sat_hits:
        print(f"  SAT HITS ({len(sat_hits)}): min_tot={min(h[4] for h in sat_hits)}", flush=True)
        # Immediately test W_3+W_4+W_5 <= 106 (i.e. W_4+W_5 <= 98) on EVERY SAT hit!
        t106 = [
            (h[0] + "_w106",
             ((h[5][0], h[5][1], 0), (h[5][0], h[5][2], 0), (h[5][3], h[5][4], h[5][6]), (h[5][3], h[5][5], h[5][6])),
             98, 0, 60)
            for h in sat_hits
        ]
        u106 = s106 = to106 = 0
        with ProcessPoolExecutor(max_workers=min(64, len(t106))) as ex:
            for r in ex.map(solve_fixed_a3_to_r6_nonker_a5, t106):
                tag, st, dt, w3, w4, w5, *_ = r
                if st == "UNSAT": u106 += 1
                elif st == "SAT!!":
                    s106 += 1
                    print(f"  [!!! <107 BREAKTHROUGH !!!] {tag}: {w3}+{w4}+{w5}={w3+w4+w5}", flush=True)
                else:
                    to106 += 1
                    print(f"  [W<=106 TO] {tag}: {st} {dt:.2f}s", flush=True)
        print(f"  [ALL {len(sat_hits)} W=INF SAT HITS AT W<=106]: UNSAT={u106}, SAT={s106}, TO={to106}", flush=True)
    out = {
        "total_orbits": 64000,
        "stage1_killed": 64000 - len(orbits),
        "stage1_survivors": len(orbits),
        "stage2_unsat": n_unsat,
        "stage2_sat": n_sat,
        "stage2_to": n_to,
        "elapsed_s": round(elapsed, 2),
        "hardest": hardest,
        "sat_hits": sat_hits[:50],
        "to_list": to_list[:50],
    }
    json.dump(out, open("/home/devon/overnight_bt/wave134a_RESULTS.json", "w"), indent=2)
