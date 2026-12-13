from concurrent.futures import ProcessPoolExecutor
from wave68c_BLINCS_2R_32B_VS_64B_DRAT import run_job
if __name__ == "__main__":
    jobs = [(f"hr2_m0to7_w{w}", list(range(8)), w, 2, False, False, 15) for w in (18, 20, 22, 24, 32, 64)]
    with ProcessPoolExecutor(max_workers=6) as ex:
        for name, hr, wc, zf, st, dt, dv in ex.map(run_job, jobs):
            print(f"  [CAUSAL {name:14s}] 1.0r m[0..7] W<={wc:2d}: {st:7s} ({dt:5.2f}s)", flush=True)
