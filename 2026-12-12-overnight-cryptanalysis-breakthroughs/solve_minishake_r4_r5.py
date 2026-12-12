#!/usr/bin/env python3
"""1. Find minimal tail_w for 1-block 4-ROUND MiniSHAKE128 (Keccak-p[800, 4], r0=10, 0x1F) with exact R0!
2. Export its exact R0 affine subspace (x0, basis, d0) to C++ 64-core sampler -> produce WORLD'S FIRST LIVE BIT-EXACT 4-ROUND MiniSHAKE128 256-BIT COLLISION!
3. Also search 5-ROUND MiniSHAKE128 (Keccak-p[800, 5]) for sub-2^128 collision trail!"""
import subprocess, time, sys, json
sys.path.insert(0, "/home/devon/overnight_bt")
from minishake_r3_exact_sat import solve_exact_r0_and_tail, theta_rho_pi, chi5, kp800, M32

print("=== STEP 1: MINIMIZING 4-ROUND MiniSHAKE128 TAIL WEIGHT (with 100% exact R0!) ===")
best = None
for tw in [20, 22, 24, 26, 28, 30, 32]:
    res = solve_exact_r0_and_tail(4, max_tail_w=tw, max_r0_w=None, timeout_s=45)
    if res is not None:
        best = (tw, res)
        break

if best is not None:
    tw, (M1_0, states) = best
    d0, d1 = states[0], states[1]
    B0_d = theta_rho_pi(d0)
    pad_base = [0]*25; pad_base[16] = 0x9F000000
    B0_const = theta_rho_pi(pad_base)
    cols = [theta_rho_pi([1<<(j%32) if i==j//32 else 0 for i in range(25)]) for j in range(536)]
    eqs = []
    for ny in range(5):
        for z in range(32):
            din  = sum(((B0_d[x+5*ny]>>z)&1)<<x for x in range(5))
            dout = sum(((d1[x+5*ny]>>z)&1)<<x for x in range(5))
            if din == 0: continue
            sols = [x for x in range(32) if (chi5(x) ^ chi5(x ^ din)) == dout]
            piv5 = {}
            for m5 in range(1, 32):
                vs = {bin(m5 & x).count('1') & 1 for x in sols}
                if len(vs) == 1:
                    r = next(iter(vs)); mm, rr = m5, r
                    while mm:
                        b = mm.bit_length()-1
                        if b in piv5: pm, pr = piv5[b]; mm^=pm; rr^=pr
                        else:
                            piv5[b]=(mm,rr)
                            rhs = r
                            for x in range(5):
                                if (m5>>x)&1: rhs ^= (B0_const[x+5*ny]>>z)&1
                            mask = 0
                            for j in range(536):
                                bit = 0
                                for x in range(5):
                                    if (m5>>x)&1: bit ^= (cols[j][x+5*ny]>>z)&1
                                if bit: mask |= (1 << j)
                            eqs.append((mask, rhs))
                            break
    pivs = {}
    for mask, rhs in eqs:
        while mask:
            b = mask.bit_length()-1
            if b in pivs: pm, pr = pivs[b]; mask^=pm; rhs^=pr
            else: pivs[b]=(mask,rhs); break
        else: assert rhs == 0
    for b in sorted(pivs.keys()):
        pm, pr = pivs[b]
        for b2 in list(pivs.keys()):
            if b2 > b and ((pivs[b2][0]>>b)&1): pivs[b2]=(pivs[b2][0]^pm, pivs[b2][1]^pr)
    x0 = sum((1<<b) for b,(pm,pr) in pivs.items() if pr)
    free_vars = [b for b in range(536) if b not in pivs]
    basis = [(1<<f) | sum((1<<b) for b,(pm,_) in pivs.items() if (pm>>f)&1) for f in free_vars]
    print(f"  [4R CONNECTOR READY!!] tail_w<={tw}, eqs={len(eqs)}, rank={len(pivs)}/536 => FREE DOF = {len(basis)}!")
    # Save x0, basis, d0 as 17-word uint32 arrays for 64-core C++ collider!
    def to17(v): return [(v >> (32*i)) & M32 for i in range(17)]
    with open("/home/devon/overnight_bt/r4_subspace.json", "w") as f:
        json.dump({"tw": tw, "x0": to17(x0), "d0": d0[:17], "d1": d1, "basis": [to17(b) for b in basis]}, f)
    print(f"  Saved /home/devon/overnight_bt/r4_subspace.json (DOF={len(basis)}, ready for 64-core C++!)")
