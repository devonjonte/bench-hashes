#!/usr/bin/env python3
"""
THE BRANCHING KISSAT DOMINO CASCADE — HUNTING DEPTH 3.0 (22-STEP COLL / 32-STEP 50% SHA-256),
DEPTH 4.0 (23-STEP COLL / 33-STEP 51.6% SHA-256), AND DEPTH 5.0 (24-STEP COLL / 34-STEP 53.1% SHA-256!!)!

Key breakthrough:
Given a working prefix (w0..w_{k-1}) where Kissat found ONE solution w_k with dW[k+15] == 0,
that SAME (dW_k, rhs_k) equation typically has DOZENS/HUNDREDS of distinct solutions w_k!
Each distinct w_k produces a DIFFERENT next state s_{k+1} and hence a DIFFERENT dW_{k+1} —
giving an exponential tree of independent shots at dW[k+16] == 0!!
"""
import subprocess, tempfile, os, random, time
from concurrent.futures import ProcessPoolExecutor, as_completed
import sys; sys.path.insert(0, "/home/devon/overnight_bt")
from wave33a_sha256_20zero_steps_30step_hunt import CNF

KISSAT = "/home/devon/arx-sat-bin/kissat"
IV32 = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
K32  = [
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174
]
def ror32(x, n): return ((x >> n) | (x << (32 - n))) & 0xffffffff
def S0(x): return ror32(x,2)^ror32(x,13)^ror32(x,22)
def S1(x): return ror32(x,6)^ror32(x,11)^ror32(x,25)
def s0(x): return ror32(x,7)^ror32(x,18)^(x>>3)
def Ch(x,y,z): return (x&y)^((~x&0xffffffff)&z)
def Maj(x,y,z): return (x&y)^(x&z)^(y&z)
def step32(s, k, w):
    t1 = (s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+k+w) & 0xffffffff
    t2 = (S0(s[0])+Maj(s[0],s[1],s[2])) & 0xffffffff
    return [(t1+t2)&0xffffffff, s[0], s[1], s[2], (s[3]+t1)&0xffffffff, s[4], s[5], s[6]]

def eval_dW_step(s1, s2, step_idx, keep_a_zero=True):
    b1 = (s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K32[step_idx]) & 0xffffffff
    t21 = (S0(s1[0])+Maj(s1[0],s1[1],s1[2])) & 0xffffffff
    b2 = (s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K32[step_idx]) & 0xffffffff
    t22 = (S0(s2[0])+Maj(s2[0],s2[1],s2[2])) & 0xffffffff
    dW = (b1 + t21 - t22 - b2) & 0xffffffff if keep_a_zero else (b1 - b2) & 0xffffffff
    return dW, b1, t21

def enum_s0_diff_kissat(dW, rhs_needed, mask_add=None, mask_eq=None, mask_bits=0, max_sols=1, rand_seed=0):
    cnf = CNF()
    w = cnf.v(32); c_dw = cnf.v(32); w2 = cnf.v(32)
    for i in range(32): cnf.add(c_dw[i] if ((dW>>i)&1) else -c_dw[i])
    cnf.add32(w, c_dw, w2)
    s1 = cnf.s0_bits(w); s2 = cnf.s0_bits(w2)
    c_rhs = cnf.v(32)
    for i in range(32): cnf.add(c_rhs[i] if ((rhs_needed>>i)&1) else -c_rhs[i])
    cnf.add32(s1, c_rhs, s2)
    if mask_bits != 0:
        c_fa = cnf.v(32); out = cnf.v(32)
        for i in range(32): cnf.add(c_fa[i] if ((mask_add>>i)&1) else -c_fa[i])
        cnf.add32(c_fa, w, out)
        for i in range(32):
            if (mask_bits >> i) & 1:
                bit = (mask_eq >> i) & 1
                cnf.add(out[i] if bit else -out[i])
    sols = []
    for _ in range(max_sols):
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
            fn = f.name
        cmd = [KISSAT, "-q", f"--seed={rand_seed + len(sols)}", fn]
        r = subprocess.run(cmd, capture_output=True, text=True)
        os.unlink(fn)
        if r.returncode != 10: break
        vals = {}
        for line in r.stdout.splitlines():
            if line.startswith("v "):
                for tok in line.split()[1:]:
                    v = int(tok)
                    if v != 0: vals[abs(v)] = (v > 0)
        wv = sum((1<<i) for i in range(32) if vals.get(w[i], False))
        assert ((s0((wv+dW)&0xffffffff) - s0(wv)) & 0xffffffff) == (rhs_needed & 0xffffffff)
        if mask_bits != 0:
            assert ((((mask_add + wv) & 0xffffffff) ^ mask_eq) & mask_bits) == 0
        sols.append(wv)
        cnf.add(*[(-w[i] if ((wv>>i)&1) else w[i]) for i in range(32)])
    return sols

def expand_from_d2(w0, w1, w2, W3, DELTA, w4, dW4, wid):
    """Given a verified depth-1 (dW19==0) state, branch across up to 80 distinct w5 solutions -> w6 -> w7 -> w8!!"""
    s1 = step32(step32(step32(list(IV32), K32[0], w0), K32[1], w1), K32[2], w2)
    s2 = step32(s1, K32[3], (W3+DELTA)&0xffffffff); s1 = step32(s1, K32[3], W3)
    s1_5 = step32(s1, K32[4], w4); s2_5 = step32(s2, K32[4], (w4+dW4)&0xffffffff)
    dW5, b1_5, t21_5 = eval_dW_step(s1_5, s2_5, 5, True)
    # Enumerate distinct w5 solutions for dW20 == 0!
    w5s = enum_s0_diff_kissat(dW5, (-dW4)&0xffffffff, (b1_5+t21_5)&0xffffffff, s1_5[0], DELTA, max_sols=64, rand_seed=wid*1000)
    best = (1, len(w5s), None)
    for w5 in w5s:
        s1_6 = step32(s1_5, K32[5], w5); s2_6 = step32(s2_5, K32[5], (w5+dW5)&0xffffffff)
        dW6, b1_6, t21_6 = eval_dW_step(s1_6, s2_6, 6, True)
        w6s = enum_s0_diff_kissat(dW6, (-dW5)&0xffffffff, max_sols=64, rand_seed=wid*1000+7)
        if not w6s:
            if best[0] < 2: best = (2, len(w5s), (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5))
            continue
        # DEPTH 3 HIT (22 ZERO STEPS!!) — now branch across ALL w6s hunting DEPTH 4 (23 ZERO STEPS) & DEPTH 5 (24 ZERO STEPS)!!
        if best[0] < 3: best = (3, len(w6s), (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6s[0],dW6))
        for w6 in w6s:
            s1_7 = step32(s1_6, K32[6], w6); s2_7 = step32(s2_6, K32[6], (w6+dW6)&0xffffffff)
            dW7, b1_7, _ = eval_dW_step(s1_7, s2_7, 7, False)
            w7s = enum_s0_diff_kissat(dW7, (-dW6)&0xffffffff, (s1_7[3]+b1_7)&0xffffffff, 0, DELTA, max_sols=64, rand_seed=wid*1000+19)
            if not w7s: continue
            # DEPTH 4 HIT (23 ZERO STEPS -> 33-STEP 51.6% SHA-256!!)
            if best[0] < 4: best = (4, len(w7s), (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7s[0],dW7))
            for w7 in w7s:
                s1_8 = step32(s1_7, K32[7], w7); s2_8 = step32(s2_7, K32[7], (w7+dW7)&0xffffffff)
                dW8, b1_8, _ = eval_dW_step(s1_8, s2_8, 8, False)
                w8s = enum_s0_diff_kissat(dW8, (-dW7)&0xffffffff, (s1_8[3]+b1_8)&0xffffffff, 0, DELTA, max_sols=4, rand_seed=wid*1000+31)
                if w8s:
                    # DEPTH 5 HIT (24 ZERO STEPS -> O(1) 24-STEP COLLISION + 34-STEP 53.1% SHA-256!!)
                    return (5, len(w8s), (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7,dW7,w8s[0],dW8))
    return best

def worker(wid):
    rng = random.Random(339000 + wid)
    W3, DELTA = 0xef621c8d, 0x11200400
    t0 = time.time()
    best = (0, 0, None)
    # Worker 0 starts directly from our ALREADY-KNOWN Depth-2.0 prefix!
    if wid == 0:
        res = expand_from_d2(0xcf6bcd3e, 0x7c3bbd1c, 0x03c07a17, 0xef621c8d, 0x11200400, 0x5e0c1c46, 0x533513d4, 0)
        if res[0] >= 5: return res
        best = res
    while time.time() - t0 < 25.0:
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
        w4s = enum_s0_diff_kissat(dW4, (-DELTA)&0xffffffff, (b1_4+t21_4)&0xffffffff, a_3, DELTA, max_sols=16, rand_seed=wid*100)
        for w4 in w4s:
            res = expand_from_d2(w0, w1, w2, W3, DELTA, w4, dW4, wid)
            if res[0] > best[0]:
                best = res
                if best[0] >= 5: return best
            if time.time() - t0 >= 25.0: break
    return best

if __name__ == "__main__":
    print("=== LAUNCHING 64-CORE BRANCHING KISSAT DOMINO TREE (W4->W5->W6->W7->W8, 25s) ===", flush=True)
    t0 = time.time()
    best_all = (0, 0, None)
    with ProcessPoolExecutor(max_workers=64) as ex:
        futs = [ex.submit(worker, i) for i in range(64)]
        for f in as_completed(futs):
            res = f.result()
            if res[0] > best_all[0]:
                best_all = res
                print(f"  [{time.time()-t0:.1f}s] *** NEW RECORD DEPTH = {res[0]} (zero-diff steps = {19+res[0]}!!, branch={res[1]}) ***", flush=True)
                print(f"    TUPLE = {[hex(x) for x in res[2]]}", flush=True)
    print(f"FINISHED ({time.time()-t0:.1f}s)! MAX DEPTH = {best_all[0]} ({19+best_all[0]} COMPLETE ZERO-DIFF STEPS!!)", flush=True)
    if best_all[2]:
        print("FINAL WINNING TUPLE:", [hex(x) for x in best_all[2]], flush=True)
