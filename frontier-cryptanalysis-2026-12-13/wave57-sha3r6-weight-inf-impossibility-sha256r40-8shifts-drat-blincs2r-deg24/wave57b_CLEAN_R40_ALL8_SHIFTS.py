#!/usr/bin/env python3
"""
WAVE 57B: Shift-Independent Modular xdp^+ Sweep Across ALL 8 Shifts s in {6..13}
for SHA256-r40 (14-step quiet zone ΔW[s..s+13]==0) AND SHA256-r39 (13-step quiet zone)!
Standalone (no side-effect imports!) — 8 cores parallel!
"""
from concurrent.futures import ProcessPoolExecutor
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

def build_ms(nr, q_start, q_len, w_cap):
    cnf = CNF()
    W = [cnf.vec() for _ in range(nr)]
    for t in range(q_start, q_start + q_len): cnf.fix_vec0(W[t])
    cnf.add(*[b for t in range(nr) if not (q_start <= t < q_start + q_len) for b in W[t]])
    wvars = []
    for t in range(16, nr):
        a = s1_vec(cnf, W[t-2]); b = W[t-7]; c = s0_vec(cnf, W[t-15]); d = W[t-16]
        t1 = cnf.vec(); cnf.xdp_add(a, b, t1, wvars)
        t2 = cnf.vec(); cnf.xdp_add(c, d, t2, wvars)
        cnf.xdp_add(t1, t2, W[t], wvars)
    cnf.add_at_most_k(wvars, w_cap)
    return cnf

def check_one(args):
    nr, s, qlen, wc, drat = args
    st, dt, dok = run_kissat(build_ms(nr, s, qlen, wc), f"w57b_r{nr}_s{s}_q{qlen}_w{wc}", timeout=30, check_drat=drat)
    return (nr, s, qlen, wc, st, dt, dok)

if __name__ == "__main__":
    print("=== WAVE 57B-1: SHA256-r40 ALL 8 SHIFTS s=6..13 (14-STEP QUIET ZONE ΔW[s..s+13]==0) ===", flush=True)
    for wc in [16, 20, 24]:
        with ProcessPoolExecutor(max_workers=8) as ex:
            res = list(ex.map(check_one, [(40, s, 14, wc, wc == 20) for s in range(6, 14)]))
        nu = sum(1 for r in res if r[4] == "UNSAT")
        ns = sum(1 for r in res if r[4] == "SAT")
        print(f"  --- SHA256-r40 q=14 W <= {wc:2d}: {nu}/8 UNSAT, {ns}/8 SAT ---", flush=True)
        for nr, s, ql, w, st, dt, dok in res:
            print(f"    s={s:2d} (ΔW[{s:2d}..{s+13:2d}]==0) W<={w:2d}: {st:7s} ({dt:5.2f}s){dok}", flush=True)

    print("\n=== WAVE 57B-2: SHA256-r39 ALL 8 SHIFTS s=6..13 (13-STEP QUIET ZONE ΔW[s..s+12]==0) ===", flush=True)
    for wc in [16, 20]:
        with ProcessPoolExecutor(max_workers=8) as ex:
            res = list(ex.map(check_one, [(39, s, 13, wc, False) for s in range(6, 14)]))
        nu = sum(1 for r in res if r[4] == "UNSAT")
        ns = sum(1 for r in res if r[4] == "SAT")
        print(f"  --- SHA256-r39 q=13 W <= {wc:2d}: {nu}/8 UNSAT, {ns}/8 SAT ---", flush=True)
        for nr, s, ql, w, st, dt, dok in res:
            print(f"    s={s:2d} (ΔW[{s:2d}..{s+12:2d}]==0) W<={w:2d}: {st:7s} ({dt:5.2f}s){dok}", flush=True)
