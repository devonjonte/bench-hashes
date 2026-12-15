import time, json
from concurrent.futures import ProcessPoolExecutor
from wave123f_SHA3_256_R6_NONKERNEL_A5_3R_TRAIL_BREAK import solve_fixed_a3_to_r6_nonker_a5

if __name__ == "__main__":
    # Re-load ALL 2,753 stage-1 survivors and filter to the 680 SAT hits from stage 2 (re-run only those 680!)
    # Wait: stage2 only saved first 50 sat_hits in JSON! Let's re-identify all 680 in 4.9s AND immediately check W<=128, W<=160, W<=200, and exact min!
    orbits = []
    with open("/home/devon/overnight_bt/wave134a_stage1_survivors.tsv") as f:
        for line in f:
            orbits.append(tuple(map(int, line.strip().split("\t"))))
    t0 = time.time()
    tasks_inf = [
        (f"o_{i}", ((o[0],o[1],0),(o[0],o[2],0),(o[3],o[4],o[6]),(o[3],o[5],o[6])), None, 0, 20)
        for i, o in enumerate(orbits)
    ]
    sat_orbs = []
    with ProcessPoolExecutor(max_workers=64) as ex:
        for i, r in enumerate(ex.map(solve_fixed_a3_to_r6_nonker_a5, tasks_inf, chunksize=8)):
            if r[1] == "SAT!!":
                sat_orbs.append((i, orbits[i], r[3] + r[4] + r[5]))
    print(f"[Reloaded {len(sat_orbs)} W=inf SAT orbits in {time.time()-t0:.2f}s; arbitrary-SAT min_tot={min(x[2] for x in sat_orbs)}]", flush=True)

    # Sweep W_3+W_4+W_5 <= B (so max_w45 = B - 8 since W_3 = 8) for B in [128, 160, 192, 224, 256]!
    summary = {"n_sat_inf": len(sat_orbs), "thresholds": {}}
    survivors = list(sat_orbs)
    for B in [128, 160, 192, 224, 256, 280]:
        t1 = time.time()
        tasks = [
            (f"b{B}_{idx}", ((o[0],o[1],0),(o[0],o[2],0),(o[3],o[4],o[6]),(o[3],o[5],o[6])), B - 8, 0, 30)
            for idx, o, _ in survivors
        ]
        u = s = to = 0
        sat_list = []
        with ProcessPoolExecutor(max_workers=min(64, max(1, len(tasks)))) as ex:
            for item, r in zip(survivors, ex.map(solve_fixed_a3_to_r6_nonker_a5, tasks, chunksize=4)):
                tag, st, dt, w3, w4, w5, *_ = r
                if st == "UNSAT": u += 1
                elif st == "SAT!!":
                    s += 1
                    sat_list.append((item[0], item[1], w3, w4, w5, w3 + w4 + w5))
                else: to += 1
        dt_b = time.time() - t1
        min_s = min((x[5] for x in sat_list), default=None)
        print(f"  [W_3+W_4+W_5 <= {B} on {len(survivors)} orbits in {dt_b:.2f}s]: UNSAT={u}, SAT={s} (min={min_s}), TO={to}", flush=True)
        summary["thresholds"][str(B)] = {"tested": len(survivors), "UNSAT": u, "SAT": s, "TO": to, "min_tot": min_s, "dt_s": round(dt_b, 2), "top_hits": sorted(sat_list, key=lambda x: x[5])[:10]}
        if s > 0:
            # Find exact global minimum among ALL orbits that were SAT at B!
            print(f"  >>> FOUND {s} ORBITS AT W <= {B}! Top hits: {sorted(sat_list, key=lambda x: x[5])[:5]}", flush=True)
            break
    json.dump(summary, open("/home/devon/overnight_bt/wave134a_stage3_RESULTS.json", "w"), indent=2)
