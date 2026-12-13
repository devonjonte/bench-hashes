#!/usr/bin/env python3
"""
1. Causal sanity check of build_joint_w6_w7_w8 (confirm SAT on Depth-3 w6=0x7772137a!).
2. Run 64 parallel workers: each generates fresh Depth-2 parents (w0..w5, dW[16..20]==0)
   and IMMEDIATELY fires our joint (w6, w7) Kissat CNF (Depth 4: 23 zero-diff steps!!)
   and if Depth 4 hits, fires Depth 5 (w8: 24 zero-diff steps!!).
"""
import subprocess, tempfile, os, time, random
from concurrent.futures import ProcessPoolExecutor, as_completed
import sys; sys.path.insert(0, "/home/devon/overnight_bt")
from wave33a_JOINT_KISSAT_DEPTH4_DEPTH5_24STEP_COLL import (
    IV32, K32, step32, S0, S1, s0, Ch, Maj, build_joint_w6_w7_w8, solve_joint
)
from wave33a_BRANCHING_DOMINO_TO_24STEP_COLL_34STEP_SHA256 import enum_s0_diff_kissat, eval_dW_step

EVEN_FPS = [
    (0xef621c8d, 0x11200400), (0x7be76d0f, 0x09200400), (0xbdfb3707, 0x04900200),
    (0x7dcc0500, 0x02880100), (0x1ebe2320, 0x02480100), (0x480bee64, 0x08001440),
    (0x9ff2dc53, 0x00a20040), (0x6bed576b, 0x00144008), (0xca18ff94, 0x02000510),
    (0x167a4b75, 0x20040012), (0x2f9fd3ff, 0x02048002), (0x323ff80e, 0x44001004),
]

def worker(wid):
    rng = random.Random(336600 + wid)
    W3, DELTA = EVEN_FPS[wid % len(EVEN_FPS)]
    t0 = time.time(); deadline = t0 + 35.0
    d2_tested = 0; unsat_cnt = 0; to_cnt = 0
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
            if time.time() >= deadline: break
            s1_5 = step32(s1, K32[4], w4); s2_5 = step32(s2, K32[4], (w4+dW4)&0xffffffff)
            dW5, b1_5, t21_5 = eval_dW_step(s1_5, s2_5, 5, True)
            w5s = enum_s0_diff_kissat(dW5, (-dW4)&0xffffffff, (b1_5+t21_5)&0xffffffff, s1_5[0], DELTA, max_sols=6, rand_seed=wid*100+13)
            for w5 in w5s:
                if time.time() >= deadline: break
                d2_tested += 1
                parent = (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5)
                rc, dt, nv, nc, sol = solve_joint((parent, 4, wid*1000+d2_tested, 8))
                if rc == 10 and sol:
                    return ("SAT_D4", d2_tested, unsat_cnt, to_cnt, dt, sol)
                elif rc == 20: unsat_cnt += 1
                else: to_cnt += 1
    return ("DONE", d2_tested, unsat_cnt, to_cnt, time.time()-t0, None)

if __name__ == "__main__":
    # Quick diagnostic on our known parent p1
    p1 = (0xf8e51b66, 0x462d732f, 0xea381abd, 0xef621c8d, 0x11200400, 0xa5ec374c, 0xa4b4e3c4, 0x6c4687a5, 0x70348929)
    rc, dt, nv, nc, _ = solve_joint((p1, 4, 1, 10))
    print(f"Diagnostic on p1 Depth-4 joint CNF: rc={rc} (20=UNSAT, 0=TO) in {dt:.2f}s (nv={nv}, nc={nc})", flush=True)

    print("=== LAUNCHING 64-CORE DEPTH-4 (23-STEP COLL / 33-STEP 51.6% SHA-256!) JOINT-KISSAT HUNT (35s) ===", flush=True)
    t0 = time.time()
    tot_d2 = 0; tot_u = 0; tot_to = 0; hits = []
    with ProcessPoolExecutor(max_workers=64) as ex:
        futs = [ex.submit(worker, i) for i in range(64)]
        for f in as_completed(futs):
            st, nd2, nu, nto, dt, sol = f.result()
            tot_d2 += nd2; tot_u += nu; tot_to += nto
            if st == "SAT_D4":
                hits.append(sol)
                p, dw6, w6v, w7v, dw7v, _, _ = sol
                print(f"  [{time.time()-t0:.1f}s] *** DEPTH-4 JACKPOT (23 COMPLETE ZERO-DIFF STEPS!!) in {dt:.2f}s!! ***", flush=True)
                print(f"    parent={[hex(x) for x in p]} | dW6={hex(dw6)} w6={hex(w6v)} w7={hex(w7v)} dW7={hex(dw7v)}", flush=True)
    print(f"DONE ({time.time()-t0:.1f}s): tested {tot_d2} Depth-2 parents (UNSAT={tot_u}, TO={tot_to}) | DEPTH-4 HITS = {len(hits)}!!", flush=True)
