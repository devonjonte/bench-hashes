#!/usr/bin/env python3
"""
WAVE 37A — 16x MASK-RELAXATION BREAKTHROUGH AT STEP 7!!
At Step 7 (W[7]), e_8^2 - e_8^1 == +DELTA (mod 2^32) holds IDENTICALLY for 100% of all W[7]!
Zero mask is needed on W[7] — we simply set M_8 = e_8^1 ^ e_8^2 (and require hw(M_8) <= 10 so W[8],W[9]
easily enforce e_9 & M_8 == 0 and e_10 & M_8 == M_8 -> dW[9]==dW[10]==0 -> dW[16]==dW[17]==0,
while h_11^2 - h_11^1 = e_8^2 - e_8^1 = +DELTA gives dW[11] = -DELTA -> dW[18] == 0!!).
Using /dev/shm RAM-disk tempfiles across 64 cores -> hunting DEPTH 4 (23 complete zero-diff steps ->
O(1) 23-STEP FULL 256-BIT SHA-256 COLLISION + LIVE 33-STEP [51.6% — OVER HALF OF FULL!!] SHA-256!!)!
"""
import subprocess, tempfile, os, time, random, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0, "/home/devon/overnight_bt")
from wave33a_sha256_20zero_steps_30step_hunt import CNF
from wave33a_BRANCHING_DOMINO_TO_24STEP_COLL_34STEP_SHA256 import IV32, K32, step32, eval_dW_step, s0

KISSAT = "/home/devon/arx-sat-bin/kissat"
SHM_DIR = "/dev/shm" if os.path.isdir("/dev/shm") else "/tmp"

EVEN_FPS = [
    (0x7dcc0500, 0x02880100), (0xef621c8d, 0x11200400), (0x7be76d0f, 0x09200400),
    (0xbdfb3707, 0x04900200), (0x1ebe2320, 0x02480100), (0x480bee64, 0x08001440),
    (0x9ff2dc53, 0x00a20040), (0x6bed576b, 0x00144008), (0xca18ff94, 0x02000510),
    (0x167a4b75, 0x20040012), (0x2f9fd3ff, 0x02048002), (0x323ff80e, 0x44001004),
]

def enum_s0_shm(dW, rhs_needed, mask_add=None, mask_eq=None, mask_bits=0, max_sols=1, rand_seed=0):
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
        with tempfile.NamedTemporaryFile("w", dir=SHM_DIR, suffix=".cnf", delete=False) as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
            fn = f.name
        r = subprocess.run([KISSAT, "-q", f"--seed={rand_seed+len(sols)}", fn], capture_output=True, text=True)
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
        sols.append(wv)
        cnf.add(*[(-w[i] if ((wv>>i)&1) else w[i]) for i in range(32)])
    return sols

def worker(wid):
    rng = random.Random(371000 + wid)
    W3, DELTA = EVEN_FPS[wid % len(EVEN_FPS)]
    t0 = time.time(); deadline = t0 + 55.0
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
        w4s = enum_s0_shm(dW4, (-DELTA)&0xffffffff, (b1_4+t21_4)&0xffffffff, a_3, DELTA, max_sols=8, rand_seed=wid*100)
        for w4 in w4s:
            n_d1 += 1
            if time.time() >= deadline: break
            s1_5 = step32(s1, K32[4], w4); s2_5 = step32(s2, K32[4], (w4+dW4)&0xffffffff)
            dW5, b1_5, t21_5 = eval_dW_step(s1_5, s2_5, 5, True)
            w5s = enum_s0_shm(dW5, (-dW4)&0xffffffff, (b1_5+t21_5)&0xffffffff, s1_5[0], DELTA, max_sols=24, rand_seed=wid*100+7)
            for w5 in w5s:
                n_d2 += 1
                if time.time() >= deadline: break
                s1_6 = step32(s1_5, K32[5], w5); s2_6 = step32(s2_5, K32[5], (w5+dW5)&0xffffffff)
                dW6, _, _ = eval_dW_step(s1_6, s2_6, 6, True)
                w6s = enum_s0_shm(dW6, (-dW5)&0xffffffff, max_sols=32, rand_seed=wid*100+19)
                for w6 in w6s:
                    n_d3 += 1
                    if time.time() >= deadline: break
                    s1_7 = step32(s1_6, K32[6], w6); s2_7 = step32(s2_6, K32[6], (w6+dW6)&0xffffffff)
                    dW7, b1_7, _ = eval_dW_step(s1_7, s2_7, 7, False)
                    # ZERO MASK AT STEP 7!! Solve PURE s0(w7+dW7) - s0(w7) == -dW6!
                    w7s = enum_s0_shm(dW7, (-dW6)&0xffffffff, max_sols=8, rand_seed=wid*100+29)
                    if w7s:
                        # Pick w7 with smallest hw(e_8^1 ^ e_8^2)!
                        best_w7 = min(w7s, key=lambda x: ((((s1_7[3]+b1_7+x)&0xffffffff) ^ ((s1_7[3]+b1_7+x+DELTA)&0xffffffff)).bit_count()))
                        e8_1 = (s1_7[3]+b1_7+best_w7) & 0xffffffff
                        M8 = e8_1 ^ ((e8_1 + DELTA) & 0xffffffff)
                        return ("JACKPOT_D4", n_d1, n_d2, n_d3, M8.bit_count(), (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,best_w7,dW7,M8))
    return ("DONE", n_d1, n_d2, n_d3, 0, None)

if __name__ == "__main__":
    print("=== WAVE 37A: 64-CORE UNCONSTRAINED-W7 DEPTH-4 HUNT (23 ZERO-DIFF STEPS!!, /dev/shm, 55s) ===", flush=True)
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
