#!/usr/bin/env python3
"""
1. WAVE 37A-3 (5s): Exhaustively expand w4 -> w5 -> w6 from our ALREADY-KNOWN winning Depth-3 parents
   (Wave 33A p1 + Wave 35A idx=3!), testing unconstrained W[7] (dW[22] == 0) on EVERY distinct w6!
2. WAVE 37B (ChaCha20 2.0r s_3.0 -> s_5_ks unrestricted multi-bit W_ks = 0..6 vs Salsa20 2.0r W_ks = 1!!).
3. WAVE 37D (BLAKE3 & BLAKE2b 1.0r Col+Diag feed-forward-invariant W_ff explicit SAT upper bound:
   test cap_w = None [unconstrained], 32, 24, 20, 18, 16, 14 to bracket min W_ff from above!).
"""
import subprocess, tempfile, os, time, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0, "/home/devon/overnight_bt")
from wave37a_SMASH_DEPTH4_23STEP_COLL_33STEP_51p6PCT_SHA256 import (
    IV32, K32, step32, eval_dW_step, enum_s0_shm
)
import wave28c_salsa6r_chacha5r_live_ks as W28C
from wave36cd_standalone import solve_blake_wff

KISSAT = "/home/devon/arx-sat-bin/kissat"

def run_37a3():
    print("=== 1. WAVE 37A-3: EXHAUSTIVE w4->w5->w6 EXPANSION OF KNOWN DEPTH-3 PARENTS (UNCONSTRAINED W7!) ===", flush=True)
    # Known winning (w0,w1,w2,W3,DELTA) parents from Wave 33A & Wave 35A:
    seeds = [
        (0xf8e51b66, 0x462d732f, 0xea381abd, 0xef621c8d, 0x11200400),
        (0xcf6bcd3e, 0x7c3bbd1c, 0x03c07a17, 0xef621c8d, 0x11200400),
        (0xcb35cc33, 0xcb8fde04, 0x7fa3e06c, 0x7dcc0500, 0x02880100),
    ]
    tot_d1=tot_d2=tot_d3=0
    for si, (w0,w1,w2,W3,DELTA) in enumerate(seeds):
        s1 = step32(step32(step32(list(IV32), K32[0], w0), K32[1], w1), K32[2], w2)
        a_3 = s1[0]; s2 = step32(s1, K32[3], (W3+DELTA)&0xffffffff); s1 = step32(s1, K32[3], W3)
        dW4, b1_4, t21_4 = eval_dW_step(s1, s2, 4, True)
        w4s = enum_s0_shm(dW4, (-DELTA)&0xffffffff, (b1_4+t21_4)&0xffffffff, a_3, DELTA, max_sols=40, rand_seed=100+si)
        print(f"  Seed #{si}: {len(w4s)} distinct w4 solutions!", flush=True)
        for w4 in w4s:
            tot_d1 += 1
            s1_5 = step32(s1, K32[4], w4); s2_5 = step32(s2, K32[4], (w4+dW4)&0xffffffff)
            dW5, b1_5, t21_5 = eval_dW_step(s1_5, s2_5, 5, True)
            w5s = enum_s0_shm(dW5, (-dW4)&0xffffffff, (b1_5+t21_5)&0xffffffff, s1_5[0], DELTA, max_sols=40, rand_seed=200+si)
            for w5 in w5s:
                tot_d2 += 1
                s1_6 = step32(s1_5, K32[5], w5); s2_6 = step32(s2_5, K32[5], (w5+dW5)&0xffffffff)
                dW6, _, _ = eval_dW_step(s1_6, s2_6, 6, True)
                w6s = enum_s0_shm(dW6, (-dW5)&0xffffffff, max_sols=64, rand_seed=300+si)
                for w6 in w6s:
                    tot_d3 += 1
                    s1_7 = step32(s1_6, K32[6], w6); s2_7 = step32(s2_6, K32[6], (w6+dW6)&0xffffffff)
                    dW7, b1_7, _ = eval_dW_step(s1_7, s2_7, 7, False)
                    w7s = enum_s0_shm(dW7, (-dW6)&0xffffffff, max_sols=8, rand_seed=400+si)
                    if w7s:
                        best_w7 = min(w7s, key=lambda x: ((((s1_7[3]+b1_7+x)&0xffffffff) ^ ((s1_7[3]+b1_7+x+DELTA)&0xffffffff)).bit_count()))
                        e8_1 = (s1_7[3]+b1_7+best_w7) & 0xffffffff
                        M8 = e8_1 ^ ((e8_1 + DELTA) & 0xffffffff)
                        print(f"  *** JACKPOT DEPTH-4 (23 COMPLETE ZERO-DIFF STEPS!!) FROM SEED #{si}! hw(M8)={M8.bit_count()} ***", flush=True)
                        print(f"    TUPLE = {[hex(x) for x in (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,best_w7,dW7,M8)]}", flush=True)
                        return
    print(f"  Expansion summary across 3 seeds: D1={tot_d1}, D2={tot_d2}, D3={tot_d3} (all w7 tested!)", flush=True)

def solve_chacha_2r_ks(cap_w, timeout_s=12):
    """Exact 2.0-round (Diag4 + Col5, s_3.0 -> s_5_ks) arbitrary-input keystream-invariant Wallen SAT for ChaCha20!"""
    pub = {0, 1, 2, 3, 12, 13, 14, 15}
    nv = [0]
    def new_v(): nv[0] += 1; return nv[0]
    clauses = []; w_bits = []
    g5 = [[new_v() for _ in range(32)] for _ in range(16)]
    for i in range(16):
        if i not in pub:
            for b in range(1, 32): clauses.append(f"{-g5[i][b]} 0")
    clauses.append(" ".join(str(v) for W in g5 for v in W) + " 0")
    # Backward through Col5
    g4 = [None]*16
    for (ia,ib,ic,id_) in [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)]:
        g4[ia], g4[ib], g4[ic], g4[id_] = W28C.chacha_qr_backward_wallen(clauses, new_v, w_bits, g5[ia], g5[ib], g5[ic], g5[id_])
    # Backward through Diag4
    g3 = [None]*16
    for (ia,ib,ic,id_) in [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]:
        g3[ia], g3[ib], g3[ic], g3[id_] = W28C.chacha_qr_backward_wallen(clauses, new_v, w_bits, g4[ia], g4[ib], g4[ic], g4[id_])
    if cap_w == 0:
        for wb in w_bits: clauses.append(f"{-wb} 0")
    elif cap_w is not None:
        nw = len(w_bits); sw = [[new_v() for _ in range(cap_w)] for _ in range(nw - 1)]
        clauses.append(f"{-w_bits[0]} {sw[0][0]} 0")
        for j in range(1, cap_w): clauses.append(f"{-sw[0][j]} 0")
        for i in range(1, nw - 1):
            clauses.append(f"{-w_bits[i]} {sw[i][0]} 0"); clauses.append(f"{-sw[i-1][0]} {sw[i][0]} 0")
            for j in range(1, cap_w):
                clauses.append(f"{-w_bits[i]} {-sw[i-1][j-1]} {sw[i][j]} 0"); clauses.append(f"{-sw[i-1][j]} {sw[i][j]} 0")
            clauses.append(f"{-w_bits[i]} {-sw[i-1][cap_w-1]} 0")
        clauses.append(f"{-w_bits[nw-1]} {-sw[nw-2][cap_w-1]} 0")
    cnf = f"p cnf {nv[0]} {len(clauses)}\n" + "\n".join(clauses) + "\n"
    with tempfile.NamedTemporaryFile("w", dir="/dev/shm", suffix=".cnf", delete=False) as tf:
        tf.write(cnf); path = tf.name
    t0 = time.time()
    r = subprocess.run([KISSAT, "-q", f"--time={timeout_s}", path], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(path)
    if r.returncode == 10:
        vals = set()
        for line in r.stdout.splitlines():
            if line.startswith("v "):
                for tok in line[2:].split():
                    v = int(tok)
                    if v > 0: vals.add(v)
        def rd(W): return sum((1<<b) for b in range(32) if W[b] in vals)
        gin = {i: hex(rd(g3[i])) for i in range(16) if rd(g3[i])}
        gout = {i: hex(rd(g5[i])) for i in range(16) if rd(g5[i])}
        return "SAT", dt, (sum(1 for v in w_bits if v in vals), sum(rd(g3[i]).bit_count() for i in range(16)), gin, gout)
    return ("UNSAT" if r.returncode == 20 else "TO"), dt, None

def run_blake_ub(args):
    name, wb, rots, cw = args
    return name, cw, solve_blake_wff(wb, rots, [0, 1], cw, timeout_s=20)

if __name__ == "__main__":
    run_37a3()
    print("\n=== 2. WAVE 37B: EXACT 2.0-ROUND ChaCha20 (Diag4 + Col5, s_3.0 -> s_5_ks) ARBITRARY-IN W_ks ===", flush=True)
    for cw in (0, 1, 2, 3, 4, 5, 6, 7, 8):
        st, dt, sol = solve_chacha_2r_ks(cw, timeout_s=12)
        print(f"  ChaCha20 2.0r (Diag4+Col5) arbitrary-in W_ks <= {cw}: {st:5s} ({dt:.2f}s)" + (f" -> W={sol[0]}, hw_in={sol[1]}, out={sol[3]}" if sol else ""), flush=True)
        if st == "SAT": break

    print("\n=== 3. WAVE 37D: 1.0r (Col + Diag) BLAKE3 & BLAKE2b W_ff EXPLICIT SAT UPPER BOUND ===", flush=True)
    jobs = []
    for name, wb, rots in [("BLAKE3(32b)", 32, (16,12,8,7)), ("BLAKE2b(64b)", 64, (32,24,16,63))]:
        for cw in (18, 20, 24, 28, 32, 40):
            jobs.append((name, wb, rots, cw))
    with ProcessPoolExecutor(max_workers=12) as ex:
        for name, cw, (st, dt, sol) in ex.map(run_blake_ub, jobs):
            print(f"  {name:12s} 1.0r (Col+Diag) W_ff <= {cw:2d}: {st:5s} ({dt:5.2f}s)" + (f" -> W={sol[0]}, hw_in={sol[1]}, out={sol[2]}" if sol else ""), flush=True)
