import time, json, random, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave123f_SHA3_256_R6_NONKERNEL_A5_3R_TRAIL_BREAK import solve_fixed_a3_to_r6_nonker_a5

if __name__ == "__main__":
    print("=== WAVE 133C: SHA3-256-r6 W_3+W_4+W_5 <= 106 AUDIT ON 32 (K,V)-SURVIVING 2-COL 4-BIT ker(theta) ΔA_3 STATES ===", flush=True)
    # 10 (K,V)-surviving samples from wave133b + 22 additional spanning diverse (x1,x2,dz)
    samples = [
        (0,0,1, 4,0,1, 0), (2,0,1, 3,0,1, 0), (1,0,1, 2,0,1, 2), (2,0,1, 4,0,1, 0),
        (0,0,1, 3,0,1, 0), (3,0,1, 4,0,1, 3), (2,0,1, 3,0,1, 1), (0,0,1, 3,0,1, 3),
        (3,0,1, 4,0,1, 4), (2,0,1, 4,0,1, 4),
        (0,0,2, 1,1,3, 0), (0,1,4, 2,0,3, 7), (1,2,4, 3,1,4, 15), (0,2,3, 4,1,2, 31),
        (1,0,3, 4,2,4, 19), (2,1,2, 3,0,4, 42), (0,0,4, 2,2,4, 55), (1,1,4, 4,0,3, 12),
        (0,1,2, 3,2,3, 27), (2,0,4, 4,1,3, 63), (0,3,4, 1,0,4, 8), (1,0,2, 2,3,4, 36),
        (0,0,3, 4,0,4, 22), (2,2,3, 3,1,2, 5), (1,3,4, 3,0,2, 51), (0,2,4, 2,1,3, 11),
        (1,1,2, 4,3,4, 44), (0,1,3, 3,3,4, 29), (2,1,4, 4,0,2, 17), (0,0,1, 1,2,3, 60),
        (3,1,3, 4,2,3, 9), (0,2,3, 1,1,4, 33),
    ]
    # Note: for hw(ΔA_3)=4 in ker(theta), W_3 = 8, so W_4 + W_5 <= 98 gives W_3+W_4+W_5 <= 106!
    tasks_106 = [(f"c2_4b_{i}", ((x1,y1a,0),(x1,y1b,0),(x2,y2a,dz),(x2,y2b,dz)), 98, 0, 15)
                 for i, (x1,y1a,y1b,x2,y2a,y2b,dz) in enumerate(samples)]
    tasks_inf = [(f"c2_4b_{i}_inf", ((x1,y1a,0),(x1,y1b,0),(x2,y2a,dz),(x2,y2b,dz)), None, 0, 10)
                 for i, (x1,y1a,y1b,x2,y2a,y2b,dz) in enumerate(samples)]
    u106 = s106 = to106 = 0; uinf = sinf = toinf = 0; min_tot = 999999
    with ProcessPoolExecutor(max_workers=64) as ex:
        for res in ex.map(solve_fixed_a3_to_r6_nonker_a5, tasks_106):
            tag, st, dt, w3, w4, w5, *_ = res
            if st == "UNSAT": u106 += 1
            elif st == "SAT!!": s106 += 1; print(f"  [!! <107 HIT !!] {tag}: {w3}+{w4}+{w5}={w3+w4+w5}", flush=True)
            else: to106 += 1
        for res in ex.map(solve_fixed_a3_to_r6_nonker_a5, tasks_inf):
            tag, st, dt, w3, w4, w5, *_ = res
            if st == "UNSAT": uinf += 1
            elif st == "SAT!!":
                sinf += 1
                if w3+w4+w5 < min_tot: min_tot = w3+w4+w5
            else: toinf += 1
    print(f"  [32 (K,V)-surviving 2-col 4-bit ker(theta) ΔA_3]: W=inf: UNSAT={uinf}, SAT={sinf} (min_tot_seen={min_tot}), TO={toinf} | W<=106: UNSAT={u106}, SAT={s106}, TO={to106}!!", flush=True)
    json.dump({"n": len(samples), "Winf": {"UNSAT": uinf, "SAT": sinf, "TO": toinf, "min_tot": min_tot},
               "W106": {"UNSAT": u106, "SAT": s106, "TO": to106}},
              open("/home/devon/overnight_bt/wave133c_RESULTS.json", "w"), indent=2)
