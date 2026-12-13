#!/usr/bin/env python3
"""
JOINT KISSAT SOLVER FOR DEPTH 4 (23-STEP FULL COLLISION / 33-STEP 51.6% SHA-256!)
AND DEPTH 5 (24-STEP 37.5% FULL COLLISION / 34-STEP 53.1% SHA-256!!):

Starting from our verified Depth-2 state (w0..w5, dW[16..20]==0), encode ONE single joint CNF
for (w6, w7) [Depth 4: dW[21]==0 & dW[22]==0] AND (w6, w7, w8) [Depth 5: dW[21..23]==0],
solving across 64 parallel Kissat seeds / Depth-2 parents!
"""
import subprocess, tempfile, os, time, random
from concurrent.futures import ProcessPoolExecutor, as_completed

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

class FullCNF:
    def __init__(self):
        self.nv = 0; self.cl = []
    def v(self, n=1):
        if n == 1: self.nv += 1; return self.nv
        a = list(range(self.nv+1, self.nv+1+n)); self.nv += n; return a
    def add(self, *l): self.cl.append(l)
    def const32(self, val):
        a = self.v(32)
        for i in range(32): self.add(a[i] if ((val>>i)&1) else -a[i])
        return a
    def xor2(self, a, b, c):
        self.add(-a,-b,-c); self.add(a,b,-c); self.add(a,-b,c); self.add(-a,b,c)
    def xor3(self, a, b, c, d):
        t = self.v(); self.xor2(a, b, t); self.xor2(t, c, d)
    def add32(self, a, b):
        s = self.v(32); c = 0
        for i in range(32):
            if i == 0:
                self.xor2(a[0], b[0], s[0])
                c = self.v()
                self.add(-a[0],-b[0],c); self.add(a[0],-c); self.add(b[0],-c)
            else:
                self.xor3(a[i], b[i], c, s[i])
                if i < 31:
                    nc = self.v()
                    self.add(-a[i],-b[i],nc); self.add(-a[i],-c,nc); self.add(-b[i],-c,nc)
                    self.add(a[i],b[i],-nc); self.add(a[i],c,-nc); self.add(b[i],c,-nc)
                    c = nc
        return s
    def eq32(self, a, b):
        for i in range(32):
            self.add(-a[i], b[i]); self.add(a[i], -b[i])
    def eq_add32(self, a, b, s):
        # Enforce a + b == s (mod 2^32)
        t = self.add32(a, b); self.eq32(t, s)
    def s0_bits(self, x):
        o = self.v(32)
        for i in range(32):
            a = x[(i+7)%32]; b = x[(i+18)%32]
            if i + 3 < 32: self.xor3(a, b, x[i+3], o[i])
            else: self.xor2(a, b, o[i])
        return o
    def S1_bits(self, x):
        o = self.v(32)
        for i in range(32): self.xor3(x[(i+6)%32], x[(i+11)%32], x[(i+25)%32], o[i])
        return o
    def Ch_bits(self, x, y, z):
        o = self.v(32)
        for i in range(32):
            # o = (x & y) | (~x & z)
            self.add(-x[i], -y[i], o[i]); self.add(-x[i], y[i], -o[i])
            self.add(x[i], -z[i], o[i]);  self.add(x[i], z[i], -o[i])
        return o

def build_joint_w6_w7_w8(s1_6, s2_6, dW5, dW6, DELTA, depth_target=4):
    """
    Given fixed states s1_6, s2_6 after Step 5 (with dW[16..20] == 0!):
    - Step 6: w6 is free 32b variable, w6_2 = w6 + dW6 (fixed dW6!).
      Enforce dW[21] == 0: s0(w6_2) == s0(w6) - dW5 (mod 2^32).
      Notice s1_7 and s2_7 after Step 6:
        ONLY e_7 = s[3] + t1_6 changes as a function of w6 (a_7 = t1_6 + t2_6 also changes,
        and a_7^1 == a_7^2 ALWAYS by definition of dW6!!).
        Wait: e_7^1 = (s1_6[3] + b1_6) + w6, e_7^2 = (s2_6[3] + b2_6) + (w6 + dW6) = (s2_6[3] + b2_6 + dW6) + w6!
        And ALL other state words of s1_7, s2_7 (b,c,d,f,g,h) are CONSTANTS!
    - Step 7:
        b1_7 = const_h7_1 + S1(e_7^1) + Ch(e_7^1, const_f7_1, const_g7_1) + K32[7]
        b2_7 = const_h7_2 + S1(e_7^2) + Ch(e_7^2, const_f7_2, const_g7_2) + K32[7]
        dW7  = b1_7 - b2_7  (enforced as b2_7 + dW7 == b1_7!)
        w7_2 = w7 + dW7
        Enforce e_8^1 & DELTA == 0 where e_8^1 = const_d7_1 + b1_7 + w7!
        Enforce dW[22] == 0: s0(w7_2) == s0(w7) - dW6 (mod 2^32)!
    - If depth_target == 5 (Step 8!!):
        Since dW7 = b1_7 - b2_7, t1_7^1 == t1_7^2! So e_8^1 = const_d7_1 + b1_7 + w7, e_8^2 = const_d7_2 + b1_7 + w7!
        b1_8 = const_h8_1 + S1(e_8^1) + Ch(e_8^1, e_7^1, const_g8_1) + K32[8]
        b2_8 = const_h8_2 + S1(e_8^2) + Ch(e_8^2, e_7^2, const_g8_2) + K32[8]
        dW8  = b1_8 - b2_8
        w8_2 = w8 + dW8
        Enforce e_9^1 & DELTA == 0 where e_9^1 = const_d8_1 + b1_8 + w8!
        Enforce dW[23] == 0: s0(w8_2) + dW7 == s0(w8) (mod 2^32)!
    """
    cnf = FullCNF()
    w6 = cnf.v(32)
    c_dw6 = cnf.const32(dW6)
    w6_2 = cnf.add32(w6, c_dw6)
    # dW[21] == 0: s0(w6_2) + dW5 == s0(w6)
    cnf.eq_add32(cnf.s0_bits(w6_2), cnf.const32(dW5), cnf.s0_bits(w6))

    # Step 6 -> e_7^1, e_7^2
    b1_6 = (s1_6[7] + S1(s1_6[4]) + Ch(s1_6[4], s1_6[5], s1_6[6]) + K32[6]) & 0xffffffff
    b2_6 = (s2_6[7] + S1(s2_6[4]) + Ch(s2_6[4], s2_6[5], s2_6[6]) + K32[6]) & 0xffffffff
    e7_1 = cnf.add32(cnf.const32((s1_6[3] + b1_6) & 0xffffffff), w6)
    e7_2 = cnf.add32(cnf.const32((s2_6[3] + b2_6 + dW6) & 0xffffffff), w6)

    # Step 7 -> b1_7, b2_7, dW7
    c_hk1_7 = cnf.const32((s1_6[6] + K32[7]) & 0xffffffff)
    c_hk2_7 = cnf.const32((s2_6[6] + K32[7]) & 0xffffffff)
    b1_7 = cnf.add32(cnf.add32(c_hk1_7, cnf.S1_bits(e7_1)), cnf.Ch_bits(e7_1, cnf.const32(s1_6[4]), cnf.const32(s1_6[5])))
    b2_7 = cnf.add32(cnf.add32(c_hk2_7, cnf.S1_bits(e7_2)), cnf.Ch_bits(e7_2, cnf.const32(s2_6[4]), cnf.const32(s2_6[5])))
    dW7 = cnf.v(32)
    cnf.eq_add32(b2_7, dW7, b1_7) # b2_7 + dW7 == b1_7 => dW7 = b1_7 - b2_7!

    w7 = cnf.v(32)
    w7_2 = cnf.add32(w7, dW7)
    # e_8^1 = s1_6[2] + b1_7 + w7; enforce e_8^1 & DELTA == 0!
    t1_7 = cnf.add32(b1_7, w7)
    e8_1 = cnf.add32(cnf.const32(s1_6[2]), t1_7)
    for i in range(32):
        if (DELTA >> i) & 1: cnf.add(-e8_1[i])
    # dW[22] == 0: s0(w7_2) + dW6 == s0(w7)
    cnf.eq_add32(cnf.s0_bits(w7_2), c_dw6, cnf.s0_bits(w7))

    w8 = None; dW8 = None
    if depth_target >= 5:
        e8_2 = cnf.add32(cnf.const32(s2_6[2]), t1_7) # since t1_7^1 == t1_7^2!!
        c_hk1_8 = cnf.const32((s1_6[5] + K32[8]) & 0xffffffff)
        c_hk2_8 = cnf.const32((s2_6[5] + K32[8]) & 0xffffffff)
        b1_8 = cnf.add32(cnf.add32(c_hk1_8, cnf.S1_bits(e8_1)), cnf.Ch_bits(e8_1, e7_1, cnf.const32(s1_6[4])))
        b2_8 = cnf.add32(cnf.add32(c_hk2_8, cnf.S1_bits(e8_2)), cnf.Ch_bits(e8_2, e7_2, cnf.const32(s2_6[4])))
        dW8 = cnf.v(32)
        cnf.eq_add32(b2_8, dW8, b1_8)
        w8 = cnf.v(32)
        w8_2 = cnf.add32(w8, dW8)
        e9_1 = cnf.add32(cnf.const32(s1_6[1]), cnf.add32(b1_8, w8))
        for i in range(32):
            if (DELTA >> i) & 1: cnf.add(-e9_1[i])
        # dW[23] == 0: s0(w8_2) + dW7 == s0(w8)
        cnf.eq_add32(cnf.s0_bits(w8_2), dW7, cnf.s0_bits(w8))

    return cnf, w6, w7, dW7, w8, dW8

def solve_joint(args):
    parent, depth_target, seed, timeout_s = args
    w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5 = parent
    s1 = step32(step32(step32(list(IV32), K32[0], w0), K32[1], w1), K32[2], w2)
    s2 = step32(s1, K32[3], (W3+DELTA)&0xffffffff); s1 = step32(s1, K32[3], W3)
    s1 = step32(s1, K32[4], w4); s2 = step32(s2, K32[4], (w4+dW4)&0xffffffff)
    s1 = step32(s1, K32[5], w5); s2 = step32(s2, K32[5], (w5+dW5)&0xffffffff)
    b1 = (s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K32[6])&0xffffffff; t21=(S0(s1[0])+Maj(s1[0],s1[1],s1[2]))&0xffffffff
    b2 = (s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K32[6])&0xffffffff; t22=(S0(s2[0])+Maj(s2[0],s2[1],s2[2]))&0xffffffff
    dW6 = (b1+t21-t22-b2)&0xffffffff
    cnf, w6, w7, dW7, w8, dW8 = build_joint_w6_w7_w8(s1, s2, dW5, dW6, DELTA, depth_target)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
        fn = f.name
    t0 = time.time()
    r = subprocess.run([KISSAT, "-q", f"--time={timeout_s}", f"--seed={seed}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    if r.returncode != 10: return (r.returncode, dt, cnf.nv, len(cnf.cl), None)
    vals = {}
    for line in r.stdout.splitlines():
        if line.startswith("v "):
            for tok in line.split()[1:]:
                v = int(tok)
                if v != 0: vals[abs(v)] = (v > 0)
    rd = lambda arr: sum((1<<i) for i in range(32) if vals.get(arr[i], False))
    w6v = rd(w6); w7v = rd(w7); dw7v = rd(dW7)
    w8v = rd(w8) if w8 else None; dw8v = rd(dW8) if dW8 else None
    return (10, dt, cnf.nv, len(cnf.cl), (parent, dW6, w6v, w7v, dw7v, w8v, dw8v))

if __name__ == "__main__":
    # Test our TWO already-known Depth-2 parents!
    p1 = (0xf8e51b66, 0x462d732f, 0xea381abd, 0xef621c8d, 0x11200400, 0xa5ec374c, 0xa4b4e3c4, 0x6c4687a5, 0x70348929)
    p2 = (0xcf6bcd3e, 0x7c3bbd1c, 0x03c07a17, 0xef621c8d, 0x11200400, 0x5e0c1c46, 0x533513d4, 0x26f59e12, 0xd95d298f)
    # Also generate 20 more Depth-2 parents by enumerating more w5s from p1 & p2!
    import sys; sys.path.insert(0, "/home/devon/overnight_bt")
    from wave33a_BRANCHING_DOMINO_TO_24STEP_COLL_34STEP_SHA256 import enum_s0_diff_kissat, eval_dW_step
    parents = [p1, p2]
    for base in [p1, p2]:
        w0,w1,w2,W3,DELTA,w4,dW4,_,_ = base
        s1 = step32(step32(step32(list(IV32), K32[0], w0), K32[1], w1), K32[2], w2)
        s2 = step32(s1, K32[3], (W3+DELTA)&0xffffffff); s1 = step32(s1, K32[3], W3)
        s1_5 = step32(s1, K32[4], w4); s2_5 = step32(s2, K32[4], (w4+dW4)&0xffffffff)
        dW5, b1_5, t21_5 = eval_dW_step(s1_5, s2_5, 5, True)
        w5s = enum_s0_diff_kissat(dW5, (-dW4)&0xffffffff, (b1_5+t21_5)&0xffffffff, s1_5[0], DELTA, max_sols=30, rand_seed=3388)
        for w5 in w5s:
            cand = (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5)
            if cand not in parents: parents.append(cand)
    print(f"Generated {len(parents)} verified Depth-2 parents (21 zero-diff steps each)!", flush=True)

    print("\n=== STAGE 1: JOINT KISSAT FOR DEPTH 4 (w6, w7 -> 23 ZERO-DIFF STEPS -> 23-STEP COLL / 33-STEP 51.6% SHA-256!) ===", flush=True)
    jobs = [(parents[i % len(parents)], 4, 44000+i, 20) for i in range(64)]
    d4_hits = []
    with ProcessPoolExecutor(max_workers=64) as ex:
        for res in as_completed([ex.submit(solve_joint, j) for j in jobs]):
            rc, dt, nv, nc, sol = res.result()
            if rc == 10 and sol:
                d4_hits.append(sol)
                print(f"  *** JACKPOT DEPTH 4 (23 ZERO-DIFF STEPS!!) SAT in {dt:.2f}s (nv={nv}, nc={nc})!! ***", flush=True)
                p, dw6, w6v, w7v, dw7v, _, _ = sol
                print(f"    w0..w5={[hex(x) for x in p]} | dW6={hex(dw6)} w6={hex(w6v)} w7={hex(w7v)} dW7={hex(dw7v)}", flush=True)
    print(f"STAGE 1 COMPLETE: {len(d4_hits)} / 64 Depth-4 SAT hits!", flush=True)

    print("\n=== STAGE 2: JOINT KISSAT FOR DEPTH 5 (w6, w7, w8 -> 24 ZERO-DIFF STEPS -> 24-STEP 37.5% COLL / 34-STEP 53.1% SHA-256!!) ===", flush=True)
    jobs5 = [(parents[i % len(parents)], 5, 55000+i, 30) for i in range(64)]
    d5_hits = []
    with ProcessPoolExecutor(max_workers=64) as ex:
        for res in as_completed([ex.submit(solve_joint, j) for j in jobs5]):
            rc, dt, nv, nc, sol = res.result()
            if rc == 10 and sol:
                d5_hits.append(sol)
                print(f"  *** UNBELIEVABLE JACKPOT DEPTH 5 (24 ZERO-DIFF STEPS!!) SAT in {dt:.2f}s (nv={nv}, nc={nc})!! ***", flush=True)
                p, dw6, w6v, w7v, dw7v, w8v, dw8v = sol
                print(f"    w0..w5={[hex(x) for x in p]} | dW6={hex(dw6)} w6={hex(w6v)} w7={hex(w7v)} dW7={hex(dw7v)} w8={hex(w8v)} dW8={hex(dw8v)}", flush=True)
    print(f"STAGE 2 COMPLETE: {len(d5_hits)} / 64 Depth-5 SAT hits!", flush=True)
