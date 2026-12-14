import time, json
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave85a11_64CORE_PARALLEL_5R_TURBOSHAKE_HUNTER import build_cnf, worker

if __name__ == "__main__":
    print("=== WAVE 97G: MULTI-max_hw2 (165, 175, 190, 210, 230) 64-CORE 5r TURBOSHAKE128 bad==0 HUNT ===")
    t0 = time.time()
    all_summary = {}
    for mh2 in [195, 215, 170, 155, 235]:
        fn, dm_l, dA1_v = build_cnf(mh2)
        tasks = [(fn, dm_l, dA1_v, 97000 + mh2 * 1000 + s * 37) for s in range(192)]
        sat_cnt = 0; bad_hist = {}; deps_list = []; winners = []
        t1 = time.time()
        with ProcessPoolExecutor(max_workers=64) as ex:
            futs = [ex.submit(worker, t) for t in tasks]
            for fut in as_completed(futs):
                seed, bad, deps, info = fut.result()
                if bad >= 0:
                    sat_cnt += 1
                    bad_hist[bad] = bad_hist.get(bad, 0) + 1
                    deps_list.append(deps)
                if bad == 0 and info is not None:
                    winners.append((seed, deps, info))
                    print(f"\n  *** [{time.time()-t0:5.1f}s] JACKPOT!! CONSISTENT 5r TURBOSHAKE128 TRAIL (mh2={mh2}, seed={seed})!! deps={deps} | info={info} ***", flush=True)
                    json.dump(winners, open(f"/home/devon/overnight_bt/wave97g_CONSISTENT_5R_WINNERS_mh2_{mh2}.json", "w"))
                    for f in futs: f.cancel()
                    break
                elif bad == 1:
                    print(f"  [{time.time()-t0:5.1f}s] mh2={mh2} NEAR-MISS bad=1 (seed={seed}, deps={deps})", flush=True)
                elif bad == 100:
                    print(f"  [{time.time()-t0:5.1f}s] mh2={mh2} pure_u bad=0!! (q_elim incons, seed={seed}, deps={deps})", flush=True)
        avg_d = sum(deps_list)/len(deps_list) if deps_list else 0
        print(f"  [mh2={mh2:3d}] {time.time()-t1:5.1f}s: sat={sat_cnt}/192 | avg_deps={avg_d:.1f} | bad_hist={dict(sorted(bad_hist.items()))} | WINNERS={len(winners)}", flush=True)
        all_summary[mh2] = {"sat": sat_cnt, "avg_deps": round(avg_d, 2), "bad_hist": bad_hist, "winners": len(winners)}
        if winners: break
    json.dump(all_summary, open("/home/devon/overnight_bt/wave97g_5r_turboshake_bad0_summary.json", "w"), indent=2)
