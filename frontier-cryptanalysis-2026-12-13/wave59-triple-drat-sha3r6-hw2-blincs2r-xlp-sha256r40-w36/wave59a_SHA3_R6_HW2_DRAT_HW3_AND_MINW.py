#!/usr/bin/env python3
"""
WAVE 59A:
1. Generate drat-trim s VERIFIED proof for `hw(ΔB_4) <= 2` W=INF 3-round SHA3-256 impossibility!
2. Resolve `hw(ΔB_4) == 3` (W=INF) with 120s budget!
3. Add EXACT chi_5 differential weight encoding (`w(pat)` = 0 if hw=0, 2 if hw=1, 3 if hw=2 adj, 4 otherwise!)
   and search for the MINIMUM-WEIGHT 3-round SHA3-256-r6 target-collision trail `ΔB_4 -> ΔA_6[0..3]==0`
   (first checking 2-round `ΔB_5 -> ΔA_6[0..3]==0` causal SAT at W=6!!)!
"""
import subprocess, time
from wave58a_SHA3_R6_HW2_HW3_EXACT_KISSAT import (
    build_sha3_r6_3r_target, add_chi5_ddt_row, add_theta_rhopi, add_row0_digest_zero, RHO, DDT5
)
from wave55b_lib import CNF, run_kissat

# First: drat-trim on hw(ΔB_4) <= 2 AND resolve hw(ΔB_4) <= 3!
print("=== 1. WAVE 59A-1: drat-trim ON hw(ΔB_4) <= 2 (W=INF) & RESOLVE hw(ΔB_4) <= 3 (W=INF) ===", flush=True)
cnf2, *_ = build_sha3_r6_3r_target(2, sym_break_z0=True)
st2, dt2, dok2 = run_kissat(cnf2, "w59a_hw2_drat", timeout=90, check_drat=True)
print(f"  3-ROUND SHA3-256 hw(ΔB_4) <= 2 (W=INF): {st2:7s} ({dt2:5.2f}s){dok2}", flush=True)

cnf3, B4, A4, B5, A5 = build_sha3_r6_3r_target(3, sym_break_z0=True)
st3, dt3, dok3 = run_kissat(cnf3, "w59a_hw3", timeout=120, check_drat=False)
print(f"  3-ROUND SHA3-256 hw(ΔB_4) <= 3 (W=INF): {st3:7s} ({dt3:5.2f}s){dok3}", flush=True)
if st3 == "SAT":
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "/tmp/w55bf_w59a_hw3.cnf"], capture_output=True, text=True)
    vals = {}
    for ln in res.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                v = int(tok)
                if v != 0: vals[abs(v)] = 1 if v > 0 else 0
    hb4 = sum(vals[B4[l][z]] for l in range(25) for z in range(64))
    ha4 = sum(vals[A4[l][z]] for l in range(25) for z in range(64))
    hb5 = sum(vals[B5[l][z]] for l in range(25) for z in range(64))
    ha5 = sum(vals[A5[l][z]] for l in range(25) for z in range(64))
    print(f"    *** EXACT PHASE TRANSITION FOUND: hw(ΔB_4)={hb4} SAT!! hw(A4)={ha4}, hw(B5)={hb5}, hw(A5)={ha5}!! ***", flush=True)
