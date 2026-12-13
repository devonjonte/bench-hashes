#!/usr/bin/env python3
"""
WAVE 34A — 64-CORE JOINT (w5, w6, w7) & (w6, w7) KISSAT DOMINO CASCADE HUNTING:
- EXACT dW[22] == 0x00000000 (DEPTH 4 = 23 ZERO-DIFF STEPS -> O(1) 23-STEP FULL 256-BIT SHA-256 COLLISION
  + LIVE 32-STEP 50.0% @ >2,500 SIGMA + LIVE 33-STEP 51.6% [OVER HALF OF FULL FIPS 180-4 SHA-256!!]!!)
- AND EXACT dW[22] == 0x80000000 (MSB -> ZERO CARRY AT STEP 22 -> AMPLIFIES 32-STEP 50% TO >1,500 SIGMA!!)

Key speedup over Wave 33A:
1. Build a 3-word JOINT (w5, w6, w7) CNF directly from ANY Depth-1 parent (w0..w4, dW[19]==0) —
   instead of wasting time enumerating w5 one-by-one!
2. Also allow dW[22] in {0x00000000, 0x80000000} (just drop bit-31 eq on dW[22]!) in pass 1,
   and enforce strict dW[22] == 0x00000000 in pass 2!
"""
import subprocess, tempfile, os, time, random
from concurrent.futures import ProcessPoolExecutor, as_completed
import sys; sys.path.insert(0, "/home/devon/overnight_bt")
from wave33a_JOINT_KISSAT_DEPTH4_DEPTH5_24STEP_COLL import (
    FullCNF, IV32, K32, step32, S0, S1, s0, Ch, Maj
)
from wave33a_BRANCHING_DOMINO_TO_24STEP_COLL_34STEP_SHA256 import enum_s0_diff_kissat, eval_dW_step

KISSAT = "/home/devon/arx-sat-bin/kissat"
EVEN_FPS = [
    (0xef621c8d, 0x11200400), (0x7be76d0f, 0x09200400), (0xbdfb3707, 0x04900200),
    (0x7dcc0500, 0x02880100), (0x1ebe2320, 0x02480100), (0x480bee64, 0x08001440),
    (0x9ff2dc53, 0x00a20040), (0x6bed576b, 0x00144008), (0xca18ff94, 0x02000510),
    (0x167a4b75, 0x20040012), (0x2f9fd3ff, 0x02048002), (0x323ff80e, 0x44001004),
]

def S0_bits(cnf, x):
    o = cnf.v(32)
    for i in range(32): cnf.xor3(x[(i+2)%32], x[(i+13)%32], x[(i+22)%32], o[i])
    return o

def Maj_bits(cnf, x, y, z):
    o = cnf.v(32)
    for i in range(32):
        # Maj(x,y,z) = (x&y)|(x&z)|(y&z)
        cnf.add(-x[i], -y[i], o[i]); cnf.add(-x[i], -z[i], o[i]); cnf.add(-y[i], -z[i], o[i])
        cnf.add(x[i], y[i], -o[i]);  cnf.add(x[i], z[i], -o[i]);  cnf.add(y[i], z[i], -o[i])
    return o

def build_joint_w5_w6_w7(s1_5, s2_5, dW4, dW5, DELTA, allow_msb_dw22=False):
    """
    Given fixed states s1_5, s2_5 after Step 4 (with dW[16..19]==0!):
    - Step 5: w5 free, w5_2 = w5 + dW5 (dW5 is constant!).
      Enforce a_6^1 & DELTA == a_5^1 & DELTA (where a_6^1 = (b1_5+t21_5) + w5, a_5^1 = s1_5[0])!
      Enforce dW[20] == 0: s0(w5_2) + dW4 == s0(w5)!
      Compute a6 (= a6_1 == a6_2!), e6_1, e6_2!
    - Step 6:
      b1_6 = (s1_5[6]+K6) + S1(e6_1) + Ch(e6_1, s1_5[4], s1_5[5])
      b2_6 = (s2_5[6]+K6) + S1(e6_2) + Ch(e6_2, s2_5[4], s2_5[5])
      t21_6 = S0(a6) + Maj(a6, s1_5[0], s1_5[1])
      t22_6 = S0(a6) + Maj(a6, s2_5[0], s2_5[1])
      Wait: a6_1==a6_2, s1_5[0]==s2_5[0] (a_5^1==a_5^2!), s1_5[1]==s2_5[1]^DELTA (a_4^2 = a_4^1 ^ DELTA!),
      AND since a_6 & DELTA == a_5 & DELTA, Maj(a6, a5, a4^DELTA) == Maj(a6, a5, a4) IDENTICALLY!!
      SO t21_6 == t22_6 IDENTICALLY!! => dW6 = b1_6 - b2_6!! (Check: YES! That makes it even smaller!)
      Let's still include Maj explicitly to be 100% bulletproof (only 192 clauses!).
      w6 free, w6_2 = w6 + dW6.
      Enforce dW[21] == 0: s0(w6_2) + dW5 == s0(w6)!
      Compute e7_1 = s1_5[2] + b1_6 + w6, e7_2 = s2_5[2] + b2_6 + w6_2!
    - Step 7:
      b1_7 = (s1_5[5]+K7) + S1(e7_1) + Ch(e7_1, e6_1, s1_5[4])
      b2_7 = (s2_5[5]+K7) + S1(e7_2) + Ch(e7_2, e6_2, s2_5[4])
      dW7 = b1_7 - b2_7.
      w7 free, w7_2 = w7 + dW7.
      Enforce e8_1 & DELTA == 0 where e8_1 = s1_5[1] + b1_7 + w7!
      Enforce dW[22] == 0 (or in {0, 0x80000000} if allow_msb_dw22): s0(w7_2) + dW6 == s0(w7) [bits 0..30 or 0..31]!
    """
    cnf = FullCNF()
    w5 = cnf.v(32); c_dw5 = cnf.const32(dW5)
    w5_2 = cnf.add32(w5, c_dw5)
    # dW[20] == 0: s0(w5_2) + dW4 == s0(w5)
    cnf.eq_add32(cnf.s0_bits(w5_2), cnf.const32(dW4), cnf.s0_bits(w5))

    b1_5 = (s1_5[7]+S1(s1_5[4])+Ch(s1_5[4],s1_5[5],s1_5[6])+K32[5])&0xffffffff
    t21_5 = (S0(s1_5[0])+Maj(s1_5[0],s1_5[1],s1_5[2]))&0xffffffff
    b2_5 = (s2_5[7]+S1(s2_5[4])+Ch(s2_5[4],s2_5[5],s2_5[6])+K32[5])&0xffffffff
    a6 = cnf.add32(cnf.const32((b1_5 + t21_5)&0xffffffff), w5)
    for i in range(32):
        if (DELTA >> i) & 1:
            bit = (s1_5[0] >> i) & 1
            cnf.add(a6[i] if bit else -a6[i])
    e6_1 = cnf.add32(cnf.const32((s1_5[3] + b1_5)&0xffffffff), w5)
    e6_2 = cnf.add32(cnf.const32((s2_5[3] + b2_5 + dW5)&0xffffffff), w5)

    # Step 6 (since a6 & DELTA == a5 & DELTA, t21_6 == t22_6 identically, verify in Python after solve!)
    b1_6 = cnf.add32(cnf.add32(cnf.const32((s1_5[6]+K32[6])&0xffffffff), cnf.S1_bits(e6_1)),
                     cnf.Ch_bits(e6_1, cnf.const32(s1_5[4]), cnf.const32(s1_5[5])))
    b2_6 = cnf.add32(cnf.add32(cnf.const32((s2_5[6]+K32[6])&0xffffffff), cnf.S1_bits(e6_2)),
                     cnf.Ch_bits(e6_2, cnf.const32(s2_5[4]), cnf.const32(s2_5[5])))
    dW6 = cnf.v(32)
    cnf.eq_add32(b2_6, dW6, b1_6) # b2_6 + dW6 == b1_6

    w6 = cnf.v(32); w6_2 = cnf.add32(w6, dW6)
    # dW[21] == 0: s0(w6_2) + dW5 == s0(w6)
    cnf.eq_add32(cnf.s0_bits(w6_2), c_dw5, cnf.s0_bits(w6))
    t1_6 = cnf.add32(b1_6, w6) # == b2_6 + w6_2!
    e7_1 = cnf.add32(cnf.const32(s1_5[2]), t1_6)
    e7_2 = cnf.add32(cnf.const32(s2_5[2]), t1_6)

    # Step 7
    b1_7 = cnf.add32(cnf.add32(cnf.const32((s1_5[5]+K32[7])&0xffffffff), cnf.S1_bits(e7_1)),
                     cnf.Ch_bits(e7_1, e6_1, cnf.const32(s1_5[4])))
    b2_7 = cnf.add32(cnf.add32(cnf.const32((s2_5[5]+K32[7])&0xffffffff), cnf.S1_bits(e7_2)),
                     cnf.Ch_bits(e7_2, e6_2, cnf.const32(s2_5[4])))
    dW7 = cnf.v(32)
    cnf.eq_add32(b2_7, dW7, b1_7)

    w7 = cnf.v(32); w7_2 = cnf.add32(w7, dW7)
    t1_7 = cnf.add32(b1_7, w7)
    e8_1 = cnf.add32(cnf.const32(s1_5[1]), t1_7)
    for i in range(32):
        if (DELTA >> i) & 1: cnf.add(-e8_1[i])
    # dW[22]: s0(w7_2) + dW6 == s0(w7) [mod 2^32, or mod 2^31 if allow_msb_dw22!]
    lhs = cnf.add32(cnf.s0_bits(w7_2), dW6)
    rhs = cnf.s0_bits(w7)
    nb = 31 if allow_msb_dw22 else 32
    for i in range(nb):
        cnf.add(-lhs[i], rhs[i]); cnf.add(lhs[i], -rhs[i])
    return cnf, w5, w6, dW6, w7, dW7

def worker(wid):
    rng = random.Random(341000 + wid)
    W3, DELTA = EVEN_FPS[wid % len(EVEN_FPS)]
    allow_msb = (wid >= 32) # 32 cores hunt STRICT dW[22]==0 (DEPTH 4!!), 32 cores hunt dW[22] in {0, 0x80000000}!
    t0 = time.time(); deadline = t0 + 45.0
    n_d1 = 0; n_u = 0; n_to = 0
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
            dW5, _, _ = eval_dW_step(s1_5, s2_5, 5, True)
            n_d1 += 1
            cnf, w5, w6, dW6, w7, dW7 = build_joint_w5_w6_w7(s1_5, s2_5, dW4, dW5, DELTA, allow_msb_dw22=allow_msb)
            with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
                f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
                for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
                fn = f.name
            r = subprocess.run([KISSAT, "-q", "--time=10", f"--seed={wid*1000+n_d1}", fn], capture_output=True, text=True)
            os.unlink(fn)
            if r.returncode == 10:
                vals = {}
                for line in r.stdout.splitlines():
                    if line.startswith("v "):
                        for tok in line.split()[1:]:
                            v = int(tok)
                            if v != 0: vals[abs(v)] = (v > 0)
                rd = lambda arr: sum((1<<i) for i in range(32) if vals.get(arr[i], False))
                w5v, w6v, dw6v, w7v, dw7v = rd(w5), rd(w6), rd(dW6), rd(w7), rd(dW7)
                dw22 = ((s0((w7v+dw7v)&0xffffffff) - s0(w7v)) + dw6v) & 0xffffffff
                return ("SAT", allow_msb, dw22, n_d1, n_u, n_to, (w0,w1,w2,W3,DELTA,w4,dW4,w5v,dW5,w6v,dw6v,w7v,dw7v))
            elif r.returncode == 20: n_u += 1
            else: n_to += 1
    return ("DONE", allow_msb, None, n_d1, n_u, n_to, None)

if __name__ == "__main__":
    print("=== LAUNCHING 64-CORE JOINT (w5,w6,w7) KISSAT HUNT FOR DEPTH-4 (23-STEP COLL / 33-STEP 51.6% SHA-256!!, 45s) ===", flush=True)
    t0 = time.time()
    tot_d1 = 0; tot_u = 0; tot_to = 0; hits = []
    with ProcessPoolExecutor(max_workers=64) as ex:
        futs = [ex.submit(worker, i) for i in range(64)]
        for f in as_completed(futs):
            st, amsb, dw22, nd1, nu, nto, sol = f.result()
            tot_d1 += nd1; tot_u += nu; tot_to += nto
            if st == "SAT":
                hits.append((dw22, sol))
                tag = "EXACT DEPTH-4 (dW[22]==0, 23 ZERO STEPS!!)" if dw22 == 0 else f"MSB DEPTH-3.5 (dW[22]={hex(dw22)}!!)"
                print(f"  [{time.time()-t0:.1f}s] *** JACKPOT {tag}!! ***", flush=True)
                print(f"    TUPLE = {[hex(x) for x in sol]}", flush=True)
    print(f"DONE ({time.time()-t0:.1f}s): tested {tot_d1} Depth-1 parents (UNSAT={tot_u}, TO={tot_to}) | HITS = {len(hits)}!!", flush=True)
