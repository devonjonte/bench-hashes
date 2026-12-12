#!/usr/bin/env python3
"""WAVE-9 GRANDMASTER BREAKTHROUGH ATTEMPT:
SAT-Optimized Fold-Compatible Differential-Linear (FDL) Cryptanalysis on:
  (A) 4-ROUND 32B-FOLDED ChaCha (4/20 = 20.0%!!)
  (B) 2.0-ROUND (HR=4!) 32B-FOLDED BLINCS BLAKE3 (2/7 = 28.6%!!)

Step 1: Find the EXACT minimum-weight 1-half-round DIAGONAL fold-compatible (M_out[i] == M_out[i+8])
        linear masks for BOTH ChaCha and BLAKE3, specifically minimizing weight for a 1-word (or 1-bit!)
        input mask at the entry of the final diagonal round (R3 for ChaCha, HR3 for BLAKE3)!
Step 2: Simultaneously measure the EXACT bit-level differential biases at the entry of the final diagonal round
        (after 3 rounds of ChaCha / 1.5 rounds of BLAKE3, including R0-filtered!) and also test 2-bit/multi-bit
        input masks matching the highest-bias bits!
Step 3: Compose (Differential through first R-1 half-rounds) x (SAT-optimal fold-compatible linear mask through final diagonal HR)
        and test LIVE on REAL 4-round 32B-folded ChaCha & 2.0-round 32B-folded BLINCS BLAKE3!!"""
import os, sys, time, subprocess, json
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
import blake3_arx_sat as b3

KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")

def find_diag_hr1_fold_masks(variant):
    """Exact Wallen CNF for 1 DIAGONAL half-round of `variant` ('chacha' or 'blake3')
    with M_out[i] == M_out[i+8] for i=0..7, finding the MINIMUM weight for EACH input word (or single bit!)!"""
    print(f"\n=== {variant.upper()}: Exact 1-HR DIAGONAL 32B-Fold-Compatible Linear Masks (M_out[i]==M_out[i+8]) ===", flush=True)
    # Build 1 DIAGONAL half-round (QR on DIAGS = (0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14))!
    # Notice: the 4 diagonals are DISJOINT, EXCEPT the fold M_out[i]==M_out[i+8] COUPLES diagonals!
    #   Wait: look at which output words fold together!
    #     y0 = v0 ^ v8   (couples Diag 0 [v0]  with Diag 2 [v8]!)
    #     y1 = v1 ^ v9   (couples Diag 1 [v1]  with Diag 3 [v9]!)
    #     y2 = v2 ^ v10  (couples Diag 2 [v2]  with Diag 0 [v10]!)
    #     y3 = v3 ^ v11  (couples Diag 3 [v3]  with Diag 1 [v11]!)
    #     y4 = v4 ^ v12  (couples Diag 3 [v4]  with Diag 1 [v12]!)
    #     y5 = v5 ^ v13  (couples Diag 0 [v5]  with Diag 2 [v13]!)
    #     y6 = v6 ^ v14  (couples Diag 1 [v6]  with Diag 3 [v14]!)
    #     y7 = v7 ^ v15  (couples Diag 2 [v7]  with Diag 0 [v15]!)
    #   **OH!! Diag 0 & Diag 2 form ONE closed pair, and Diag 1 & Diag 3 form an identical closed pair!!**
    results = []
    for target_type in ("any_in", "1bit_in", "2bit_in", "diag0_only"):
        for w in range(0, 12):
            cnf = b3.CNF()
            s_init = [cnf.new_word() for _ in range(16)]
            state = list(s_init)
            weights = []
            def branch(g_in, g1, g2):
                for i in range(32): cnf.xor2(g1[i], g2[i], g_in[i])
            def rot_mask(ww, r):
                return cnf.ror(ww, r) if variant == "blake3" else cnf.rol(ww, r)
            for a, b, c, d in b3.DIAGS:
                for r_d, r_b in ((16, 12), (8, 7)):
                    ba, bp = cnf.new_word(), cnf.new_word(); branch(state[b], ba, bp)
                    a1 = cnf.add2_lin_exact(state[a], ba, weights)
                    ax, ap = state[d], cnf.new_word(); branch(a1, ax, ap); state[a] = ap
                    d1 = rot_mask(state[d], r_d)
                    da, dp = cnf.new_word(), cnf.new_word(); branch(d1, da, dp); state[d] = dp
                    c1 = cnf.add2_lin_exact(state[c], da, weights)
                    cx, cp = bp, cnf.new_word(); branch(c1, cx, cp); state[c] = cp
                    state[b] = rot_mask(bp, r_b)
            # Fold constraint: M_out[i] == M_out[i+8] for i=0..7!
            for i in range(8):
                for bit in range(32): cnf.eq(state[i][bit], state[i+8][bit])
            cnf.add(*[bit for i in range(8) for bit in state[i]])
            # Symmetry break: only use Diag 0 + Diag 2 (words 0,5,10,15, 2,7,8,13); zero out Diag 1 + Diag 3!
            for i in (1, 6, 11, 12, 3, 4, 9, 14): cnf.fix_word_zero(s_init[i])
            if target_type == "1bit_in":
                all_in = [bit for i in (0,5,10,15,2,7,8,13) for bit in s_init[i]]
                cnf.add_at_most(all_in, 1)
            elif target_type == "2bit_in":
                all_in = [bit for i in (0,5,10,15,2,7,8,13) for bit in s_init[i]]
                cnf.add_at_most(all_in, 2)
            elif target_type == "diag0_only":
                for i in (2, 7, 8, 13): cnf.fix_word_zero(s_init[i])
            cnf.add_at_most(weights, w)
            p_cnf = f"/tmp/fdl_{variant}_{target_type}_w{w}.cnf"
            cnf.write_dimacs(p_cnf)
            r = subprocess.run([KISSAT, "--time=10", p_cnf], capture_output=True, text=True)
            if r.returncode == 10:
                vals = {abs(int(t)): (int(t)>0) for l in r.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
                gin  = [sum((1<<b) for b in range(32) if vals.get(s_init[i][b], False)) for i in range(16)]
                gout = [sum((1<<b) for b in range(32) if vals.get(state[i][b], False)) for i in range(16)]
                wt   = sum(1 for v in weights if vals.get(v, False))
                in_pop = sum(bin(x).count('1') for x in gin)
                print(f"  [{target_type:10s}] EXACT W_min={wt:2d} (in_pop={in_pop:2d}) | in={[(i,hex(x)) for i,x in enumerate(gin) if x]} | out={[(i,hex(x)) for i,x in enumerate(gout[:8]) if x]}", flush=True)
                results.append((target_type, wt, gin, gout))
                break
            elif r.returncode != 20:
                print(f"  [{target_type:10s}] w={w}: timeout", flush=True)
                break
    return results

res_cc = find_diag_hr1_fold_masks("chacha")
res_b3 = find_diag_hr1_fold_masks("blake3")
