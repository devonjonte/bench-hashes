from concurrent.futures import ProcessPoolExecutor
from wave136a_r40_L9_sweep_and_drat import run_L9_bit
if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=5) as ex:
        for r in ex.map(run_L9_bit, [(b, 60, True) for b in [23, 24, 26, 27, 29]]):
            print(" ", r, flush=True)
