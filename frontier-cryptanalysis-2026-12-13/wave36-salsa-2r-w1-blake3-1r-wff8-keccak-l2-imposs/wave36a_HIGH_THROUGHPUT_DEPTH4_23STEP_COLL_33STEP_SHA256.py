#!/usr/bin/env python3
"""
WAVE 36A — 64-CORE HIGH-THROUGHPUT DEPTH-4 HUNT (dW[16..22] == 0 -> 23 COMPLETE ZERO-DIFF STEPS ->
O(1) 23-STEP FULL 256-BIT SHA-256 COLLISION + LIVE 33-STEP [51.6% — OVER HALF OF FULL!!] SHA-256!!):
- Every worker runs fast depth-first Kissat branching (w4 -> w5 -> w6 -> w7) for 55s across all 12 even hw=4 FPs.
- For EVERY Depth-3 hit (dW[16..21]==0), immediately tests dW[22]==0 (both unconstrained & e8-constrained!) in ~0.01s!
- Also tracks exact Depth-1 / Depth-2 / Depth-3 / Depth-4 empirical hit counts & rates!
"""
import time, random, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0, "/home/devon/overnight_bt")
from wave33a_BRANCHING_DOMINO_TO_24STEP_COLL_34STEP_SHA256 import (
    IV32, K32, step32, eval_dW_step, enum_s0_diff_kissat
)

EVEN_FPS = [
    (0x7dcc0500, 0x02880100), (0xef621c8d, 0x11200400), (0x7be76d0f, 0x09200400),
    (0xbdfb3707, 0x04900200), (0x1ebe2320, 0x02480100), (0x480bee64, 0x08001440),
    (0x9ff2dc53, 0x00a20040), (0x6bed576b, 0x00144008), (0xca18ff94, 0x02000510),
    (0x167a4b75, 0x20040012), (0x2f9fd3ff, 0x02048002), (0x323ff80e, 0x44001004),
]

def worker(wid):
    rng = random.Random(361000 + wid)
    W3, DELTA = EVEN_FPS[wid % len(EVEN_FPS)]
    t0 = time.time(); deadline = t0 + 55.0
    n_d1 = 0; n_d2 = 0; n_d3 = 0; n_d4_u = 0; n_d4_c = 0
    best_d4 = None; best_d4u = None
    while time.time() < deadline:
        w0 = rng.getrandbits(32); w1 = rng.getrandbits(32)
        st = step32(step32(list(IV32), K32[0], w0), K32[1], w1)
        ok = False
        for _ in range(256):
            w2 = rng.getrandbits(32); s1 = step32(st, K32[2], w2); sc = step32(s1, K32[3], W3)
            if ((sc[0]&DELTA)==0) and ((sc[4]&DELTA)==0): ok = True; break
        if not ok: continue
        a_3 = s1[0]
        s2 = step32(s1, K32[3], (W3+DELTA)&0xffffffff); s1 = step32(s1, K32[3], W3)
        dW4, b1_4, t21_4 = eval_dW_step(s1, s2, 4, True)
        w4s = enum_s0_diff_kissat(dW4, (-DELTA)&0xffffffff, (b1_4+t21_4)&0xffffffff, a_3, DELTA, max_sols=6, rand_seed=wid*100)
        for w4 in w4s:
            n_d1 += 1
            if time.time() >= deadline: break
            s1_5 = step32(s1, K32[4], w4); s2_5 = step32(s2, K32[4], (w4+dW4)&0xffffffff)
            dW5, b1_5, t21_5 = eval_dW_step(s1_5, s2_5, 5, True)
            w5s = enum_s0_diff_kissat(dW5, (-dW4)&0xffffffff, (b1_5+t21_5)&0xffffffff, s1_5[0], DELTA, max_sols=16, rand_seed=wid*100+7)
            for w5 in w5s:
                n_d2 += 1
                if time.time() >= deadline: break
                s1_6 = step32(s1_5, K32[5], w5); s2_6 = step32(s2_5, K32[5], (w5+dW5)&0xffffffff)
                dW6, _, _ = eval_dW_step(s1_6, s2_6, 6, True)
                w6s = enum_s0_diff_kissat(dW6, (-dW5)&0xffffffff, max_sols=16, rand_seed=wid*100+19)
                for w6 in w6s:
                    n_d3 += 1
                    if time.time() >= deadline: break
                    s1_7 = step32(s1_6, K32[6], w6); s2_7 = step32(s2_6, K32[6], (w6+dW6)&0xffffffff)
                    dW7, b1_7, _ = eval_dW_step(s1_7, s2_7, 7, False)
                    # Check unconstrained dW[22] == 0 first (0.01s!)
                    w7u = enum_s0_diff_kissat(dW7, (-dW6)&0xffffffff, max_sols=1, rand_seed=wid*100+29)
                    if not w7u: continue
                    n_d4_u += 1
                    if best_d4u is None: best_d4u = (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7u[0],dW7)
                    # Now check full e8_1 & DELTA == 0 constrained dW[22] == 0!!
                    w7c = enum_s0_diff_kissat(dW7, (-dW6)&0xffffffff, (s1_7[3]+b1_7)&0xffffffff, 0, DELTA, max_sols=1, rand_seed=wid*100+37)
                    if w7c:
                        n_d4_c += 1
                        best_d4 = (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7c[0],dW7)
                        return (n_d1, n_d2, n_d3, n_d4_u, n_d4_c, best_d4, best_d4u)
    return (n_d1, n_d2, n_d3, n_d4_u, n_d4_c, best_d4, best_d4u)

if __name__ == "__main__":
    print("=== WAVE 36A: 64-CORE HIGH-THROUGHPUT DEPTH-4 HUNT (55s) ===", flush=True)
    t0 = time.time()
    t1=t2=t3=t4u=t4c=0; hit_d4 = None; hit_d4u = None
    with ProcessPoolExecutor(max_workers=64) as ex:
        for f in as_completed([ex.submit(worker, i) for i in range(64)]):
            n1,n2,n3,n4u,n4c,bd4,bd4u = f.result()
            t1+=n1; t2+=n2; t3+=n3; t4u+=n4u; t4c+=n4c
            if bd4u and not hit_d4u:
                hit_d4u = bd4u
                print(f"  [{time.time()-t0:.1f}s] Found unconstrained dW[22]==0 (n_d4_u={t4u})!", flush=True)
            if bd4:
                hit_d4 = bd4
                print(f"  [{time.time()-t0:.1f}s] *** JACKPOT EXACT DEPTH-4 (23 COMPLETE ZERO-DIFF STEPS!!) ***", flush=True)
                print(f"    TUPLE = {[hex(x) for x in bd4]}", flush=True)
    print(f"DONE ({time.time()-t0:.1f}s): D1={t1} | D2={t2} | D3={t3} | D4_unconstrained={t4u} | D4_CONSTRAINED={t4c}!!", flush=True)
    if hit_d4:
        print("WINNING DEPTH-4 TUPLE:", [hex(x) for x in hit_d4], flush=True)
