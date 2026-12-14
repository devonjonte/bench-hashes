import time, json
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave85a11_64CORE_PARALLEL_5R_TURBOSHAKE_HUNTER import build_cnf, worker

if __name__ == "__main__":
    fn, dm_l, dA1_v = build_cnf(180)
    print("Hunting bad==0 CONSISTENT 5r TurboSHAKE128 trail across 384 seeds (48 cores, early exit on winner!)...")
    t0 = time.time()
    tasks = [(fn, dm_l, dA1_v, 50000 + s * 41) for s in range(384)]
    winners = []; sat_cnt = 0; bad_hist = {}
    with ProcessPoolExecutor(max_workers=48) as ex:
        futs = [ex.submit(worker, t) for t in tasks]
        for fut in as_completed(futs):
            seed, bad, deps, info = fut.result()
            if bad >= 0:
                sat_cnt += 1
                bad_hist[bad] = bad_hist.get(bad, 0) + 1
            if bad == 0 and info is not None:
                winners.append((seed, info))
                print(f"\n  *** [{time.time()-t0:5.1f}s] JACKPOT!! CONSISTENT 5r TRAIL seed={seed}!! deps={deps} | dw={info['dw']}, nq={info['nq']}, neq={info['neq']}, FES_DIM={info['fes_dim']}!! ***", flush=True)
                json.dump(winners, open("/home/devon/overnight_bt/wave85a12_CONSISTENT_5R_WINNERS.json", "w"))
                if len(winners) >= 2:
                    for f in futs: f.cancel()
                    break
            elif bad == 1:
                print(f"  [{time.time()-t0:5.1f}s] near-miss bad=1 (seed={seed}, deps={deps})", flush=True)
            elif bad == 100:
                print(f"  [{time.time()-t0:5.1f}s] pure_u bad=0 but iterative_q_elim incons (seed={seed}, deps={deps})", flush=True)
    print(f"Done in {time.time()-t0:.1f}s: sat={sat_cnt}, bad_hist={dict(sorted(bad_hist.items()))}, WINNERS={len(winners)}!")
