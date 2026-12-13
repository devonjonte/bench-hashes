#!/usr/bin/env python3
"""
WAVE 58C: Complete ALL-27-Shift Map (s = 0..26) of SHA256-r40 14-Step Quiet Zones (ΔW[s..s+13]==0)!
We already proved s=6..13 are 8/8 W<=20 drat-trim UNSAT & W<=24 UNSAT.
Now sweep ALL remaining shifts s in {0..5, 14..26} at W <= 16, 20, 24 in parallel!
"""
from concurrent.futures import ProcessPoolExecutor
from wave57b_CLEAN_R40_ALL8_SHIFTS import build_ms
from wave55b_lib import run_kissat

def check_shift(args):
    s, wc = args
    st, dt, dok = run_kissat(build_ms(40, s, 14, wc), f"w58c_r40_s{s}_w{wc}", timeout=25, check_drat=False)
    return (s, wc, st, dt)

if __name__ == "__main__":
    rem_shifts = list(range(0, 6)) + list(range(14, 27))
    print(f"=== WAVE 58C: SHA256-r40 REMAINING {len(rem_shifts)} SHIFTS s in {{0..5, 14..26}} (14-STEP QUIET ZONE) ===", flush=True)
    for wc in [12, 16, 20]:
        with ProcessPoolExecutor(max_workers=12) as ex:
            res = list(ex.map(check_shift, [(s, wc) for s in rem_shifts]))
        nu = sum(1 for r in res if r[2] == "UNSAT")
        ns = sum(1 for r in res if r[2] == "SAT")
        print(f"  --- W <= {wc:2d}: {nu}/{len(rem_shifts)} UNSAT, {ns}/{len(rem_shifts)} SAT ---", flush=True)
        for s, w, st, dt in res:
            if st != "UNSAT" or wc == 20:
                print(f"    s={s:2d} (ΔW[{s:2d}..{s+13:2d}]==0) W<={w:2d}: {st:7s} ({dt:5.2f}s)", flush=True)
