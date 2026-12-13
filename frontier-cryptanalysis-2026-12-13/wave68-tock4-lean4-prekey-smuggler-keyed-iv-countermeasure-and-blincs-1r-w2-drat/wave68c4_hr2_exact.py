from concurrent.futures import ProcessPoolExecutor
from wave68c_BLINCS_2R_32B_VS_64B_DRAT import run_job

if __name__ == "__main__":
    jobs = [
        ("hr2_m0to7_w9",  list(range(8)),  9, 2, False, True,  25),
        ("hr2_m0to7_w10", list(range(8)), 10, 2, False, True,  25),
        ("hr2_m0to7_w11", list(range(8)), 11, 2, False, False, 25),
        ("hr2_m0to7_w12", list(range(8)), 12, 2, False, False, 25),
        ("hr2_m0to7_w14", list(range(8)), 14, 2, False, False, 25),
    ]
    with ProcessPoolExecutor(max_workers=5) as ex:
        for name, hr, wc, zf, st, dt, dv in ex.map(run_job, jobs):
            print(f"  [{name:16s}] {hr*0.5:.1f}r ANY-TRAIL W<={wc:2d}: {st:7s} ({dt:5.2f}s) {dv}", flush=True)
