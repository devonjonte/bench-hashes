#!/usr/bin/env python3
"""
Fast 64-core diagnostic + hunt for 64-bit SHA-512 Depth 1 (dW[19]==0 -> 20 zero-diff steps ->
O(1) 20-step full 512-bit SHA-512 collision + LIVE 29/30-step SHA-512!!) AND Depth 2 (21 zero-diff steps!!).
Fix: w2 loop up to 20,000 tries (needed for 12-bit sc[0]&DELTA==0 & sc[4]&DELTA==0 when hw=6!),
and also check unconstrained vs a5-constrained hit rate of 64-bit s0_64(w4+dW4)-s0_64(w4) == -DELTA!
"""
import time, random, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0, "/home/devon/overnight_bt")
from wave34b_SHA512_KISSAT_DOMINO_CASCADE import (
    IV64, K64, M64, step64, eval_dW_64, enum_s0_diff_64, s0_64
)

FPS64 = [
    (0x0fdfbf5f3efdfdd8, 0x0040010082000810),
    (0x7fbd7dfc07f01fc0, 0x0205000800200080),
    (0xfefbf7dfbf7e5fbc, 0x0200100080020408),
    (0x7efbf81f97afdfc1, 0x0200100080a00080),
    (0x0203f5f3f01fc07e, 0x0400100820008002),
    (0x07f01f8fa07f01fc, 0x00200080c0020008),
    (0x8d7fffffffffffff, 0x1a00000000000001), # hw=4 (only 8-bit filter!)
]

def worker(wid):
    rng = random.Random(345900 + wid)
    W3, DELTA = FPS64[wid % len(FPS64)]
    t0 = time.time(); deadline = t0 + 25.0
    tried = 0; sat_u = 0; best = (0, None)
    while time.time() < deadline:
        w0 = rng.getrandbits(64); w1 = rng.getrandbits(64)
        st = step64(step64(list(IV64), K64[0], w0), K64[1], w1)
        ok = False
        for _ in range(20000):
            w2 = rng.getrandbits(64); s1 = step64(st, K64[2], w2); sc = step64(s1, K64[3], W3)
            if ((sc[0]&DELTA)==0) and ((sc[4]&DELTA)==0): ok = True; break
        if not ok: continue
        tried += 1
        a_3 = s1[0]
        s2 = step64(s1, K64[3], (W3+DELTA)&M64); s1 = step64(s1, K64[3], W3)
        dW4, b1_4, t21_4 = eval_dW_64(s1, s2, 4, True)
        # Check unconstrained first!
        wu = enum_s0_diff_64(dW4, (-DELTA)&M64, max_sols=1, rand_seed=wid*100+tried)
        if not wu: continue
        sat_u += 1
        w4s = enum_s0_diff_64(dW4, (-DELTA)&M64, (b1_4+t21_4)&M64, a_3, DELTA, max_sols=4, rand_seed=wid*100+tried)
        if not w4s: continue
        for w4 in w4s:
            if best[0] < 1: best = (1, (w0,w1,w2,W3,DELTA,w4,dW4))
            # Immediately try Depth 2 (dW[20]==0 -> 21 zero-diff steps!)
            s1_5 = step64(s1, K64[4], w4); s2_5 = step64(s2, K64[4], (w4+dW4)&M64)
            dW5, b1_5, t21_5 = eval_dW_64(s1_5, s2_5, 5, True)
            w5s = enum_s0_diff_64(dW5, (-dW4)&M64, (b1_5+t21_5)&M64, s1_5[0], DELTA, max_sols=4, rand_seed=wid*100+9)
            if w5s:
                return (tried, sat_u, 2, (w0,w1,w2,W3,DELTA,w4,dW4,w5s[0],dW5))
    return (tried, sat_u, best[0], best[1])

if __name__ == "__main__":
    print("=== WAVE 34B: 64-CORE SHA-512 DOMINO CASCADE (FIXED w2 LOOP, 25s) ===", flush=True)
    t0 = time.time(); tot_t = 0; tot_u = 0; best = (0, None)
    with ProcessPoolExecutor(max_workers=64) as ex:
        for f in as_completed([ex.submit(worker, i) for i in range(64)]):
            tr, su, dep, sol = f.result()
            tot_t += tr; tot_u += su
            if dep > best[0]:
                best = (dep, sol)
                print(f"  [{time.time()-t0:.1f}s] *** SHA-512 JACKPOT DEPTH={dep} ({19+dep} ZERO-DIFF STEPS!!) ***", flush=True)
                print(f"    TUPLE = {[hex(x) for x in sol]}", flush=True)
    print(f"DONE ({time.time()-t0:.1f}s): tried={tot_t} real Step-4 dW4s, unconstrained dW[19]==0 SAT={tot_u} | MAX DEPTH={best[0]}", flush=True)
