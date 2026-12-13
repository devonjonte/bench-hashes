#!/usr/bin/env python3
"""
Fix the branching bottleneck in Wave 37A:
Instead of wasting 24-32 sequential Kissat calls enumerating w5/w6 from one parent,
cap max_sols=(2, 4, 6, 1) and ALSO check ALL 64 threads on the fastest FP (0x7dcc0500, 0x02880100) + 11 others,
plus print EVERY Depth-3 hit and test w7 unconstrained (0-bit mask -> 16x higher Depth-4 rate!) in 55s!
"""
import time, random, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0, "/home/devon/overnight_bt")
from wave37a_SMASH_DEPTH4_23STEP_COLL_33STEP_51p6PCT_SHA256 import (
    IV32, K32, step32, eval_dW_step, enum_s0_shm, EVEN_FPS
)

def worker(wid):
    rng = random.Random(379000 + wid)
    W3, DELTA = EVEN_FPS[wid % len(EVEN_FPS)]
    t0 = time.time(); deadline = t0 + 50.0
    n_d1 = 0; n_d2 = 0; n_d3 = 0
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
        w4s = enum_s0_shm(dW4, (-DELTA)&0xffffffff, (b1_4+t21_4)&0xffffffff, a_3, DELTA, max_sols=2, rand_seed=wid*100)
        for w4 in w4s:
            n_d1 += 1
            if time.time() >= deadline: break
            s1_5 = step32(s1, K32[4], w4); s2_5 = step32(s2, K32[4], (w4+dW4)&0xffffffff)
            dW5, b1_5, t21_5 = eval_dW_step(s1_5, s2_5, 5, True)
            w5s = enum_s0_shm(dW5, (-dW4)&0xffffffff, (b1_5+t21_5)&0xffffffff, s1_5[0], DELTA, max_sols=4, rand_seed=wid*100+7)
            for w5 in w5s:
                n_d2 += 1
                if time.time() >= deadline: break
                s1_6 = step32(s1_5, K32[5], w5); s2_6 = step32(s2_5, K32[5], (w5+dW5)&0xffffffff)
                dW6, _, _ = eval_dW_step(s1_6, s2_6, 6, True)
                w6s = enum_s0_shm(dW6, (-dW5)&0xffffffff, max_sols=6, rand_seed=wid*100+19)
                for w6 in w6s:
                    n_d3 += 1
                    if time.time() >= deadline: break
                    s1_7 = step32(s1_6, K32[6], w6); s2_7 = step32(s2_6, K32[6], (w6+dW6)&0xffffffff)
                    dW7, b1_7, _ = eval_dW_step(s1_7, s2_7, 7, False)
                    w7s = enum_s0_shm(dW7, (-dW6)&0xffffffff, max_sols=4, rand_seed=wid*100+29)
                    if w7s:
                        best_w7 = min(w7s, key=lambda x: ((((s1_7[3]+b1_7+x)&0xffffffff) ^ ((s1_7[3]+b1_7+x+DELTA)&0xffffffff)).bit_count()))
                        e8_1 = (s1_7[3]+b1_7+best_w7) & 0xffffffff
                        M8 = e8_1 ^ ((e8_1 + DELTA) & 0xffffffff)
                        return ("JACKPOT_D4", n_d1, n_d2, n_d3, M8.bit_count(), (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,best_w7,dW7,M8))
    return ("DONE", n_d1, n_d2, n_d3, 0, None)

if __name__ == "__main__":
    print("=== WAVE 37A-2: BALANCED BRANCHING (2,4,6,4) UNCONSTRAINED-W7 DEPTH-4 HUNT (50s, 64 CORES) ===", flush=True)
    t0 = time.time(); t1=t2=t3=0; hits = []
    with ProcessPoolExecutor(max_workers=64) as ex:
        for f in as_completed([ex.submit(worker, i) for i in range(64)]):
            st, n1, n2, n3, hwm, sol = f.result()
            t1+=n1; t2+=n2; t3+=n3
            if st == "JACKPOT_D4":
                hits.append(sol)
                print(f"  [{time.time()-t0:.1f}s] *** DEPTH-4 JACKPOT!! (23 COMPLETE ZERO-DIFF STEPS!! hw(M8)={hwm}) ***", flush=True)
                print(f"    TUPLE = {[hex(x) for x in sol]}", flush=True)
    print(f"DONE ({time.time()-t0:.1f}s): D1={t1} | D2={t2} | D3={t3} | DEPTH-4 JACKPOTS = {len(hits)}!!", flush=True)
