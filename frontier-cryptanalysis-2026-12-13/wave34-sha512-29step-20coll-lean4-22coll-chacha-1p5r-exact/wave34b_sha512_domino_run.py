#!/usr/bin/env python3
import time, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0, "/home/devon/overnight_bt")
from wave34b_SHA512_KISSAT_DOMINO_CASCADE import enum_sha512_even_fps, worker

if __name__ == "__main__":
    fps = []
    for hw in (4, 5, 6, 7, 8):
        t0 = time.time()
        f = enum_sha512_even_fps(hw, 12)
        print(f"  EVEN hw <= {hw} SHA-512 s_0 fixed points: {len(f)} ({time.time()-t0:.2f}s)", flush=True)
        if f:
            fps = f
            for xv, dv in fps[:6]:
                print(f"    hw={dv.bit_count()} x=0x{xv:016x} delta=0x{dv:016x}", flush=True)
            break
    if not fps:
        # Fallback to Wave 31A's odd hw=4 fixed point
        fps = [(0x8d7fffffffffffff, 0x1a00000000000001)]
    # Also include Wave 31A's odd hw=4 fixed point alongside even ones!
    fps = fps + [(0x8d7fffffffffffff, 0x1a00000000000001)]
    print(f"\n=== LAUNCHING 64-CORE 64-BIT SHA-512 KISSAT DOMINO CASCADE ({len(fps)} FPs, 30s) ===", flush=True)
    t0 = time.time(); best_all = (0, None)
    with ProcessPoolExecutor(max_workers=64) as ex:
        futs = [ex.submit(worker, (i, fps)) for i in range(64)]
        for f in as_completed(futs):
            res = f.result()
            if res[0] > best_all[0]:
                best_all = res
                print(f"  [{time.time()-t0:.1f}s] *** SHA-512 NEW RECORD DEPTH = {res[0]} ({19+res[0]} COMPLETE ZERO-DIFF STEPS!!) ***", flush=True)
                print(f"    TUPLE = {[hex(x) for x in res[1]]}", flush=True)
    print(f"DONE ({time.time()-t0:.1f}s)! SHA-512 MAX DEPTH = {best_all[0]} ({19+best_all[0]} ZERO-DIFF STEPS!!)", flush=True)
    if best_all[1]:
        print("SHA-512 WINNING TUPLE:", [hex(x) for x in best_all[1]], flush=True)
