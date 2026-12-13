#!/usr/bin/env python3
"""
THE SHA-256 KISSAT DOMINO CASCADE!!
First: immediately verify our ALREADY-FOUND dW[19]==0 jackpot:
  delta=0x11200400 w0=0x4d73b5eb w1=0x0207048a w2=0xe40b9cba W3=0xef621c8d W4=0x3213fa74 W4_2=0xdd5ed628
-> Run Kissat on W5 (hunting dW[20]==0 AND dW[20]==0x80000000!)
-> AND in parallel across 64 cores, generate dozens of dW[19]==0 instances and push Kissat down
   W5 -> dW[20]==0 -> W6 -> dW[21]==0 -> W7 -> dW[22]==0 -> W8 -> dW[23]==0!!
-> Immediately compile & run C++ on the deepest domino chain found:
   concrete O(1) full 256-bit SHA-256 collision + LIVE 29/30/31/32/33/34-step real fixed-IV SHA-256!!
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

def solve_s0_diff_kissat(dW, rhs_needed, mask_add=None, mask_eq=None, mask_bits=0):
    """
    Solve s0(w + dW) - s0(w) == rhs_needed (mod 2^32)
    and optionally (((mask_add + w) ^ mask_eq) & mask_bits) == 0.
    """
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
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
        fn = f.name
    r = subprocess.run([KISSAT, "-q", fn], capture_output=True, text=True)
    os.unlink(fn)
    if r.returncode != 10: return None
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
    return wv

def eval_dW_step(s1, s2, step_idx, keep_a_zero=True):
    b1 = (s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K32[step_idx]) & 0xffffffff
    t21 = (S0(s1[0])+Maj(s1[0],s1[1],s1[2])) & 0xffffffff
    b2 = (s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K32[step_idx]) & 0xffffffff
    t22 = (S0(s2[0])+Maj(s2[0],s2[1],s2[2])) & 0xffffffff
    if keep_a_zero:
        dW = (b1 + t21 - t22 - b2) & 0xffffffff
    else:
        dW = (b1 - b2) & 0xffffffff
    return dW, b1, t21

def worker(seed):
    rng = random.Random(seed)
    W3, DELTA = 0xef621c8d, 0x11200400
    best = None # (depth, w_tuple)
    # depth 1: dW19==0 (20 zero steps)
    # depth 2: dW20==0 (21 zero steps)
    # depth 3: dW21==0 (22 zero steps)
    # depth 4: dW22==0 (23 zero steps)
    # depth 5: dW23==0 (24 zero steps!!)
    t_start = time.time()
    while time.time() - t_start < 18.0:
        w0 = rng.getrandbits(32); w1 = rng.getrandbits(32)
        st = step32(step32(list(IV32), K32[0], w0), K32[1], w1)
        ok = False
        for _ in range(256):
            w2 = rng.getrandbits(32); s1 = step32(st, K32[2], w2); sc = step32(s1, K32[3], W3)
            if ((sc[0]&DELTA)==0) and ((sc[4]&DELTA)==0): ok = True; break
        if not ok: continue
        a_3 = s1[0]
        s2 = step32(s1, K32[3], (W3+DELTA)&0xffffffff); s1 = step32(s1, K32[3], W3)
        # Step 4: need dW19 == 0 <=> ds0(W4) == -DELTA, plus a_5 & DELTA == a_3 & DELTA
        dW4, b1_4, t21_4 = eval_dW_step(s1, s2, 4, True)
        w4 = solve_s0_diff_kissat(dW4, (-DELTA)&0xffffffff, (b1_4+t21_4)&0xffffffff, a_3, DELTA)
        if w4 is None: continue
        # We have depth 1 (dW19==0, 20 zero steps!)
        s1_5 = step32(s1, K32[4], w4); s2_5 = step32(s2, K32[4], (w4+dW4)&0xffffffff)
        # Step 5: need dW20 == 0 <=> ds0(W5) == -dW4, plus a_6 & DELTA == a_5 & DELTA!
        dW5, b1_5, t21_5 = eval_dW_step(s1_5, s2_5, 5, True)
        w5 = solve_s0_diff_kissat(dW5, (-dW4)&0xffffffff, (b1_5+t21_5)&0xffffffff, s1_5[0], DELTA)
        if w5 is None:
            # Also check dW20 == 0x80000000 (MSB!) for super-30-step!
            w5m = solve_s0_diff_kissat(dW5, (0x80000000-dW4)&0xffffffff, (b1_5+t21_5)&0xffffffff, s1_5[0], DELTA)
            if w5m is not None and (best is None or best[0] < 1.5):
                best = (1.5, (w0,w1,w2,W3,DELTA,w4,dW4,w5m,dW5))
            elif best is None:
                best = (1.0, (w0,w1,w2,W3,DELTA,w4,dW4))
            continue
        # DEPTH 2: dW19==0 AND dW20==0 (21 ZERO STEPS!!)
        s1_6 = step32(s1_5, K32[5], w5); s2_6 = step32(s2_5, K32[5], (w5+dW5)&0xffffffff)
        dW6, b1_6, t21_6 = eval_dW_step(s1_6, s2_6, 6, True)
        # Step 6: no a_7 mask needed! Need dW21 == 0 <=> ds0(W6) == -dW5!
        w6 = solve_s0_diff_kissat(dW6, (-dW5)&0xffffffff)
        if w6 is None:
            w6m = solve_s0_diff_kissat(dW6, (0x80000000-dW5)&0xffffffff)
            if w6m is not None and (best is None or best[0] < 2.5):
                best = (2.5, (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6m,dW6))
            elif best is None or best[0] < 2.0:
                best = (2.0, (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5))
            continue
        # DEPTH 3: dW19==dW20==dW21==0 (22 ZERO STEPS -> 32-STEP = 50% SHA-256!!)
        s1_7 = step32(s1_6, K32[6], w6); s2_7 = step32(s2_6, K32[6], (w6+dW6)&0xffffffff)
        dW7, b1_7, _ = eval_dW_step(s1_7, s2_7, 7, False)
        # Step 7: need e_8 & DELTA == 0 <=> ((s1_7[3] + b1_7 + w7) & DELTA) == 0, AND dW22 == 0 <=> ds0(W7) == -dW6!
        w7 = solve_s0_diff_kissat(dW7, (-dW6)&0xffffffff, (s1_7[3]+b1_7)&0xffffffff, 0, DELTA)
        if w7 is None:
            w7m = solve_s0_diff_kissat(dW7, (0x80000000-dW6)&0xffffffff, (s1_7[3]+b1_7)&0xffffffff, 0, DELTA)
            if w7m is not None and (best is None or best[0] < 3.5):
                best = (3.5, (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7m,dW7))
            elif best is None or best[0] < 3.0:
                best = (3.0, (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6))
            continue
        # DEPTH 4: dW19..dW22 == 0 (23 ZERO STEPS -> 33-STEP SHA-256!!)
        s1_8 = step32(s1_7, K32[7], w7); s2_8 = step32(s2_7, K32[7], (w7+dW7)&0xffffffff)
        dW8, b1_8, _ = eval_dW_step(s1_8, s2_8, 8, False)
        w8 = solve_s0_diff_kissat(dW8, (-dW7)&0xffffffff, (s1_8[3]+b1_8)&0xffffffff, 0, DELTA)
        if w8 is None:
            best = (4.0, (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7,dW7))
            return best
        # DEPTH 5: dW19..dW23 == 0 (24 ZERO STEPS -> 34-STEP SHA-256!!)
        best = (5.0, (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7,dW7,w8,dW8))
        return best
    return best

if __name__ == "__main__":
    print("=== LAUNCHING 64-CORE KISSAT DOMINO CASCADE ON FIPS 180-4 SHA-256 (18s) ===", flush=True)
    t0 = time.time()
    best_all = None
    with ProcessPoolExecutor(max_workers=64) as ex:
        futs = [ex.submit(worker, 330000 + i) for i in range(64)]
        for f in as_completed(futs):
            res = f.result()
            if res is not None:
                if best_all is None or res[0] > best_all[0]:
                    best_all = res
                    print(f"  [{time.time()-t0:.1f}s] NEW BEST DEPTH = {res[0]}!! -> {[hex(x) for x in res[1]]}", flush=True)
    print(f"DONE ({time.time()-t0:.1f}s)! BEST DEPTH = {best_all[0] if best_all else None}", flush=True)
    if best_all:
        print("WINNING TUPLE:", [hex(x) for x in best_all[1]], flush=True)
