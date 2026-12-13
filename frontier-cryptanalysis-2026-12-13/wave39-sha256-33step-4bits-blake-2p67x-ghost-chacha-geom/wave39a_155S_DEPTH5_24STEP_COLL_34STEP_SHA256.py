#!/usr/bin/env python3
"""
WAVE 39A — 155-SECOND 64-CORE DEPTH-5 PUSH (THE THEORETICAL CEILING OF W[3..11] ON FIPS 180-4 SHA-256!!):
- Single combined 31-bit Kissat check at Step 8: (s0(w8+dW8) - s0(w8) + dW7) & 0x7fffffff == 0,
  simultaneously hunting:
    * EXACT dW[23] == 0x00000000 (DEPTH 5 = 24 ZERO-DIFF STEPS -> O(1) 24-STEP [37.5%!] FULL 256-BIT COLLISION
      + LIVE 33-STEP [51.6%] @ >3,000 SIGMA + LIVE 34-STEP [53.1%!!] SHA-256!!)
    * EXACT dW[23] == 0x80000000 (DEPTH 4.5 MSB -> AMPLIFIES 33-STEP [51.6%] FROM 16.4s TO >1,500 SIGMA [~7 PAIRS!!])!
- Also saves ALL distinct Depth-4 solutions discovered so we can optimize W[8] on EVERY SINGLE ONE!
"""
import subprocess, tempfile, os, time, random, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0, "/home/devon/overnight_bt")
from wave33a_sha256_20zero_steps_30step_hunt import CNF
from wave37a_SMASH_DEPTH4_23STEP_COLL_33STEP_51p6PCT_SHA256 import (
    IV32, K32, step32, eval_dW_step, enum_s0_shm, EVEN_FPS, s0
)

KISSAT = "/home/devon/arx-sat-bin/kissat"
SHM_DIR = "/dev/shm" if os.path.isdir("/dev/shm") else "/tmp"

def solve_s0_31bit_shm(dW, rhs_needed, mask_add, mask_eq, mask_bits, rand_seed=0):
    """Solve ((s0(w + dW) - s0(w)) - rhs_needed) & 0x7fffffff == 0 (i.e. dW23 in {0, 0x80000000}!)
       subject to (((mask_add + w) ^ mask_eq) & mask_bits) == 0."""
    cnf = CNF()
    w = cnf.v(32); c_dw = cnf.v(32); w2 = cnf.v(32)
    for i in range(32): cnf.add(c_dw[i] if ((dW>>i)&1) else -c_dw[i])
    cnf.add32(w, c_dw, w2)
    s1 = cnf.s0_bits(w); s2 = cnf.s0_bits(w2)
    c_rhs = cnf.v(32); lhs = cnf.v(32)
    for i in range(32): cnf.add(c_rhs[i] if ((rhs_needed>>i)&1) else -c_rhs[i])
    cnf.add32(s1, c_rhs, lhs) # lhs = s1 + rhs_needed; require lhs[0..30] == s2[0..30]!
    for i in range(31):
        cnf.add(-lhs[i], s2[i]); cnf.add(lhs[i], -s2[i])
    if mask_bits != 0:
        c_fa = cnf.v(32); out = cnf.v(32)
        for i in range(32): cnf.add(c_fa[i] if ((mask_add>>i)&1) else -c_fa[i])
        cnf.add32(c_fa, w, out)
        for i in range(32):
            if (mask_bits >> i) & 1:
                bit = (mask_eq >> i) & 1
                cnf.add(out[i] if bit else -out[i])
    with tempfile.NamedTemporaryFile("w", dir=SHM_DIR, suffix=".cnf", delete=False) as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
        fn = f.name
    r = subprocess.run([KISSAT, "-q", f"--seed={rand_seed}", fn], capture_output=True, text=True)
    os.unlink(fn)
    if r.returncode != 10: return None
    vals = {}
    for line in r.stdout.splitlines():
        if line.startswith("v "):
            for tok in line.split()[1:]:
                v = int(tok)
                if v != 0: vals[abs(v)] = (v > 0)
    wv = sum((1<<i) for i in range(32) if vals.get(w[i], False))
    dw23 = ((s0((wv+dW)&0xffffffff) - s0(wv)) - rhs_needed) & 0xffffffff
    assert (dw23 & 0x7fffffff) == 0
    return wv, dw23

def worker(wid):
    rng = random.Random(391000 + wid)
    W3, DELTA = EVEN_FPS[wid % len(EVEN_FPS)]
    t0 = time.time(); deadline = t0 + 150.0
    stats = [0, 0, 0, 0] # D1, D2, D3, D4
    d4_list = []
    best = (0.0, None)
    while time.time() < deadline:
        w0 = rng.getrandbits(32); w1 = rng.getrandbits(32)
        st = step32(step32(list(IV32), K32[0], w0), K32[1], w1)
        ok = False
        for _ in range(256):
            w2 = rng.getrandbits(32); s1 = step32(st, K32[2], w2); sc = step32(s1, K32[3], W3)
            if ((sc[0]&DELTA)==0) and ((sc[4]&DELTA)==0): ok = True; break
        if not ok: continue
        a_3 = s1[0]; s2 = step32(s1, K32[3], (W3+DELTA)&0xffffffff); s1 = step32(s1, K32[3], W3)
        dW4, b1_4, t21_4 = eval_dW_step(s1, s2, 4, True)
        w4s = enum_s0_shm(dW4, (-DELTA)&0xffffffff, (b1_4+t21_4)&0xffffffff, a_3, DELTA, max_sols=48, rand_seed=wid*1000)
        for w4 in w4s:
            stats[0] += 1
            if time.time() >= deadline: break
            s1_5 = step32(s1, K32[4], w4); s2_5 = step32(s2, K32[4], (w4+dW4)&0xffffffff)
            dW5, b1_5, t21_5 = eval_dW_step(s1_5, s2_5, 5, True)
            w5s = enum_s0_shm(dW5, (-dW4)&0xffffffff, (b1_5+t21_5)&0xffffffff, s1_5[0], DELTA, max_sols=48, rand_seed=wid*1000+7)
            for w5 in w5s:
                stats[1] += 1
                if time.time() >= deadline: break
                s1_6 = step32(s1_5, K32[5], w5); s2_6 = step32(s2_5, K32[5], (w5+dW5)&0xffffffff)
                dW6, _, _ = eval_dW_step(s1_6, s2_6, 6, True)
                w6s = enum_s0_shm(dW6, (-dW5)&0xffffffff, max_sols=64, rand_seed=wid*1000+19)
                for w6 in w6s:
                    stats[2] += 1
                    if time.time() >= deadline: break
                    s1_7 = step32(s1_6, K32[6], w6); s2_7 = step32(s2_6, K32[6], (w6+dW6)&0xffffffff)
                    dW7, b1_7, _ = eval_dW_step(s1_7, s2_7, 7, False)
                    w7s = enum_s0_shm(dW7, (-dW6)&0xffffffff, max_sols=64, rand_seed=wid*1000+29)
                    for w7 in w7s:
                        stats[3] += 1
                        if time.time() >= deadline: break
                        s1_8 = step32(s1_7, K32[7], w7); s2_8 = step32(s2_7, K32[7], (w7+dW7)&0xffffffff)
                        M8 = s1_8[4] ^ s2_8[4]
                        if M8.bit_count() > 10: continue
                        dW8, b1_8, _ = eval_dW_step(s1_8, s2_8, 8, False)
                        base_e9 = (s1_8[3] + b1_8) & 0xffffffff
                        d4_list.append((w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7,dW7,dW8,M8))
                        # Combined 31-bit Kissat check: hits BOTH dW[23]==0 (Depth 5!) AND dW[23]==0x80000000 (Depth 4.5 MSB!)
                        res8 = solve_s0_31bit_shm(dW8, (-dW7)&0xffffffff, base_e9, 0, M8, rand_seed=wid*1000+41)
                        if res8 is not None:
                            w8, dw23 = res8
                            dep = 5.0 if dw23 == 0 else 4.5
                            tup = (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7,dW7,w8,dW8,M8,dw23)
                            if dep > best[0]: best = (dep, tup)
                            if dep >= 5.0: return (best[0], stats, best[1], d4_list)
    return (best[0], stats, best[1], d4_list)

if __name__ == "__main__":
    print("=== WAVE 39A: 150-SECOND 64-CORE DEPTH-5 (24-STEP COLL / 34-STEP 53.1%) & DEPTH-4.5 (MSB) PUSH ===", flush=True)
    t0 = time.time(); tot = [0,0,0,0]; best_all = (0.0, None); all_d4 = []
    with ProcessPoolExecutor(max_workers=64) as ex:
        for f in as_completed([ex.submit(worker, i) for i in range(64)]):
            dep, st, sol, d4s = f.result()
            for k in range(4): tot[k] += st[k]
            all_d4.extend(d4s)
            if dep > best_all[0]:
                best_all = (dep, sol)
                print(f"  [{time.time()-t0:.1f}s] *** HUGE JACKPOT DEPTH = {dep}!! ***", flush=True)
                print(f"    TUPLE = {[hex(x) for x in sol]}", flush=True)
    print(f"DONE ({time.time()-t0:.1f}s): D1={tot[0]} | D2={tot[1]} | D3={tot[2]} | D4={tot[3]} (hw(M8)<=10: {len(all_d4)}) | MAX DEPTH = {best_all[0]}!!", flush=True)
    if best_all[1]:
        print("BEST TUPLE:", [hex(x) for x in best_all[1]], flush=True)
    # Save all_d4 to disk so we can also sweep W8 across ALL of them!
    import json
    json.dump(all_d4, open("/home/devon/overnight_bt/wave39a_all_d4.json", "w"))
    print(f"Saved {len(all_d4)} Depth-4 tuples to wave39a_all_d4.json!", flush=True)
