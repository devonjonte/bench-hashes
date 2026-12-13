#!/usr/bin/env python3
"""
WAVE 56B: SHA256-r39 vs SHA256-r40 Collision Resistance — Exact Lipmaa-Moriai xdp^+
minimum modular message-schedule weight for a 13-step (r39) vs 14-step (r40) quiet zone!
In SHA-256: W[t] = s1(W[t-2]) + W[t-7] + s0(W[t-15]) + W[t-16].
We encode exact 32-bit xdp^+ across a 40-step message schedule W[0..39] with:
  - Nonzero ΔW somewhere in [0..39]
  - A K-step quiet zone ΔW[s .. s+K-1] == 0 (for K = 12, 13, 14, 15!)
  - Causal SAT check on K=12 / K=13 first!
"""
import subprocess, time
from wave55b_lib import CNF, run_kissat

def s0_vec(cnf, X):
    out = []
    for i in range(32):
        a = X[(i+7)%32]; b = X[(i+18)%32]
        if i + 3 < 32: out.append(cnf.xor2(cnf.xor2(a, b), X[i+3]))
        else: out.append(cnf.xor2(a, b))
    return out
def s1_vec(cnf, X):
    out = []
    for i in range(32):
        a = X[(i+17)%32]; b = X[(i+19)%32]
        if i + 10 < 32: out.append(cnf.xor2(cnf.xor2(a, b), X[i+10]))
        else: out.append(cnf.xor2(a, b))
    return out

def build_sha256_ms_quiet(nr, q_start, q_len, w_cap):
    cnf = CNF()
    W = [cnf.vec() for _ in range(nr)]
    for t in range(q_start, q_start + q_len):
        cnf.fix_vec0(W[t])
    # Nonzero ΔW outside the quiet zone!
    nz = [b for t in range(nr) if not (q_start <= t < q_start + q_len) for b in W[t]]
    cnf.add(*nz)
    wvars = []
    for t in range(16, nr):
        a = s1_vec(cnf, W[t-2])
        b = W[t-7]
        c = s0_vec(cnf, W[t-15])
        d = W[t-16]
        t1 = cnf.vec(); cnf.xdp_add(a, b, t1, wvars)
        t2 = cnf.vec(); cnf.xdp_add(c, d, t2, wvars)
        cnf.xdp_add(t1, t2, W[t], wvars)
    cnf.add_at_most_k(wvars, w_cap)
    return cnf

print("=== WAVE 56B: EXACT MODULAR xdp^+ MINIMUM WEIGHT OF K-STEP QUIET ZONES IN SHA-256 (r39 & r40) ===", flush=True)
# Test quiet zone starting at s=8 (classic Mendel/Porechna/Goldzweig placement!) for K=12, 13, 14, 15 on 39-step & 40-step!
for nr, q_start, q_len, caps in [
    (39, 8, 12, [4, 8, 12, 16]),
    (39, 8, 13, [4, 8, 12, 16, 20, 24]),
    (40, 8, 14, [8, 12, 16, 20, 24, 28, 32]),
]:
    print(f"\n  --- SHA256-r{nr}, quiet ΔW[{q_start}..{q_start+q_len-1}]==0 ({q_len} quiet steps) ---", flush=True)
    for wc in caps:
        st, dt, dok = run_kissat(build_sha256_ms_quiet(nr, q_start, q_len, wc), f"s256_r{nr}_q{q_len}_{wc}", timeout=25, check_drat=(nr==40 and wc==24))
        print(f"    r{nr} q={q_len} W<={wc:2d}: {st:7s} ({dt:5.2f}s){dok}", flush=True)
        if st != "UNSAT": break
