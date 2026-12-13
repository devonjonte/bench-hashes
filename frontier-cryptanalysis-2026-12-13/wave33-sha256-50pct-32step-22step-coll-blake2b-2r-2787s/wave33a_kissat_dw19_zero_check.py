#!/usr/bin/env python3
"""
Check via Kissat in <3 seconds:
Given our exact W[3..11] parameters from wave33a_p2 (where dW[19] == 0x80000000 hit!),
does there exist W4 (for that dW4 OR for 20 random real Step-4 dW4s) solving:
  (s_0(W4 + dW4) - s_0(W4)) + delta == 0 (mod 2^32)
AND satisfying (((fa5 + W4) ^ a_3) & delta) == 0?!
WAIT A SECOND: Also check if ANY dW4 has parity obstruction on bit 0, or if Kissat IMMEDIATELY
HANDS US A CONCRETE 20-ZERO-STEP (dW[16..19] == 0) SHA-256 SOLUTION!!
"""
import subprocess, tempfile, os, random

KISSAT = "/home/devon/arx-sat-bin/kissat"
IV32 = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
K32  = [0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5]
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

import sys; sys.path.insert(0, "/home/devon/overnight_bt")
from wave33a_sha256_20zero_steps_30step_hunt import CNF

def solve_w4_kissat(dW4, delta, fa5, a_3, target=0, enforce_a5=True):
    """Solve (s0(w4 + dW4) - s0(w4)) + delta == target (mod 2^32) & optionally (((fa5+w4)^a_3)&delta)==0."""
    cnf = CNF()
    w4 = cnf.v(32)
    c_dw4 = cnf.v(32)
    for i in range(32): cnf.add(c_dw4[i] if ((dW4>>i)&1) else -c_dw4[i])
    w4_2 = cnf.v(32)
    cnf.add32(w4, c_dw4, w4_2)
    s1 = cnf.s0_bits(w4); s2 = cnf.s0_bits(w4_2)
    rhs = (target - delta) & 0xffffffff
    c_rhs = cnf.v(32)
    for i in range(32): cnf.add(c_rhs[i] if ((rhs>>i)&1) else -c_rhs[i])
    # s2 == s1 + rhs (mod 2^32)
    cnf.add32(s1, c_rhs, s2)
    if enforce_a5:
        c_fa5 = cnf.v(32)
        for i in range(32): cnf.add(c_fa5[i] if ((fa5>>i)&1) else -c_fa5[i])
        a5 = cnf.v(32)
        cnf.add32(c_fa5, w4, a5)
        for i in range(32):
            if (delta >> i) & 1:
                bit = (a_3 >> i) & 1
                cnf.add(a5[i] if bit else -a5[i])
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
    w4v = sum((1<<i) for i in range(32) if vals.get(w4[i], False))
    assert (((s0((w4v+dW4)&0xffffffff) - s0(w4v)) + delta) & 0xffffffff) == target
    if enforce_a5:
        assert ((((fa5 + w4v) & 0xffffffff) ^ a_3) & delta) == 0
    return w4v

if __name__ == "__main__":
    # First test the exact winning MSB_dW19 tuple from wave33a_p2!
    W0, W1, W2, W3, DELTA = 0xca4139c0, 0x3dba7651, 0xed3d9103, 0xef621c8d, 0x11200400
    s1 = list(IV32); s1 = step32(s1, K32[0], W0); s1 = step32(s1, K32[1], W1); s1 = step32(s1, K32[2], W2)
    a_3 = s1[0]; s2 = list(s1)
    s1 = step32(s1, K32[3], W3); s2 = step32(s2, K32[3], (W3+DELTA)&0xffffffff)
    b1 = (s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K32[4])&0xffffffff; t21=(S0(s1[0])+Maj(s1[0],s1[1],s1[2]))&0xffffffff
    b2 = (s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K32[4])&0xffffffff; t22=(S0(s2[0])+Maj(s2[0],s2[1],s2[2]))&0xffffffff
    dW4 = (b1+t21-t22-b2)&0xffffffff; fa5 = (b1+t21)&0xffffffff
    print(f"Checking exact MSB_dW19 instance (dW4=0x{dW4:08x}, delta=0x{DELTA:08x}):", flush=True)
    for tgt in (0x80000000, 0x00000000):
        res_u = solve_w4_kissat(dW4, DELTA, fa5, a_3, target=tgt, enforce_a5=False)
        res_c = solve_w4_kissat(dW4, DELTA, fa5, a_3, target=tgt, enforce_a5=True)
        print(f"  target=0x{tgt:08x}: unconstrained={hex(res_u) if res_u is not None else 'UNSAT'} | a5-constrained={hex(res_c) if res_c is not None else 'UNSAT'}", flush=True)

    # Now test 120 random real (W0, W1, W2) instances across delta=0x00040001 and delta=0x11200400 using Kissat (~0.02s each)!
    rng = random.Random(33001)
    for W3, DELTA in [(0x088dffff, 0x00040001), (0x4cc6efff, 0x00022001), (0xef621c8d, 0x11200400), (0x7dcc0500, 0x02880100)]:
        sat_u = 0; sat_c = 0; trials = 40; hit = None
        for tr in range(trials):
            w0 = rng.getrandbits(32); w1 = rng.getrandbits(32)
            st = step32(step32(list(IV32), K32[0], w0), K32[1], w1)
            ok = False
            for _ in range(256):
                w2 = rng.getrandbits(32); s1 = step32(st, K32[2], w2); sc = step32(s1, K32[3], W3)
                if ((sc[0]&DELTA)==0) and ((sc[4]&DELTA)==0): ok = True; break
            if not ok: continue
            a_3 = s1[0]; s2 = step32(s1, K32[3], (W3+DELTA)&0xffffffff); s1 = step32(s1, K32[3], W3)
            b1 = (s1[7]+S1(s1[4])+Ch(s1[4],s1[5],s1[6])+K32[4])&0xffffffff; t21=(S0(s1[0])+Maj(s1[0],s1[1],s1[2]))&0xffffffff
            b2 = (s2[7]+S1(s2[4])+Ch(s2[4],s2[5],s2[6])+K32[4])&0xffffffff; t22=(S0(s2[0])+Maj(s2[0],s2[1],s2[2]))&0xffffffff
            dW4 = (b1+t21-t22-b2)&0xffffffff; fa5 = (b1+t21)&0xffffffff
            ru = solve_w4_kissat(dW4, DELTA, fa5, a_3, target=0, enforce_a5=False)
            if ru is not None:
                sat_u += 1
                rc = solve_w4_kissat(dW4, DELTA, fa5, a_3, target=0, enforce_a5=True)
                if rc is not None:
                    sat_c += 1
                    hit = (w0, w1, w2, W3, DELTA, rc, (rc+dW4)&0xffffffff)
                    print(f"  *** JACKPOT dW[19]==0x00000000!! delta=0x{DELTA:08x} w0=0x{w0:08x} w1=0x{w1:08x} w2=0x{w2:08x} W3=0x{W3:08x} W4=0x{rc:08x} W4_2=0x{(rc+dW4)&0xffffffff:08x} ***", flush=True)
                    break
        print(f"  delta=0x{DELTA:08x}: dW[19]==0 SAT unconstrained={sat_u}/{trials}, a5-constrained={sat_c}/{trials}", flush=True)
        if hit: break
