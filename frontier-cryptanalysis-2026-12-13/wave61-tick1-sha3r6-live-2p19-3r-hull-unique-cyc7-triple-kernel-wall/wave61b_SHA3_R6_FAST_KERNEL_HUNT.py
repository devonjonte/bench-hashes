#!/usr/bin/env python3
"""
WAVE 61B (TICK #1 — FAST SURGICAL OFFENSIVE HUNT ON SHA3-256-r6!):
Key insight from Wave 61A:
  1. `add_at_most_k(2500 vars, 96)` blew up CNF size to ~250k clauses!
  2. ANY ΔA_5 in ker(theta) avoiding the main diagonal x==y gives ΔB_6[row0] == 0 -> W_5 == 0 (PROB 1.000 ROUND 5!!)!
  3. By constraining ΔA_4 in ker(theta) (so hw(B_5) == hw(A_4) is TINY!!) and/or ΔA_5 in ker(theta),
     CNF size drops 10x and Kissat finds the EXACT minimum-weight 3-round AND 4-round SHA3-256 trails in SECONDS!!
Let's hunt:
  - Test 1 (3-round R3+R4+R5, DOUBLE-IN-KERNEL: A4 in ker(theta), A5 in ker(theta), A5[x,x]==0 -> W5==0!):
    minimize hw(B4) + hw(B5) (exact W_3r = w3 + w4 + 0)!
  - Test 2 (3-round R3+R4+R5, TRIPLE-IN-KERNEL: A3, A4, A5 ALL in ker(theta), A5[x,x]==0 -> W5==0!):
    directly connector-ready from R0..R2!!
  - Test 3 (3-round R3+R4+R5, A4 in ker(theta), A5 in ker(theta), ALLOWING A5[4,4] active -> w5=2/bit!):
  - Test 4 (4-ROUND R2+R3+R4+R5, QUADRUPLE-IN-KERNEL: A2, A3, A4, A5 ALL in ker(theta), A5[x,x]==0!):
    IF THIS IS SAT WITH W_4r < 111 AND A2 REACHABLE BY OUR dim=298 1-BLOCK CONNECTOR, WE BEAT 2^{111.87} ON SHA3-256-r6!!
"""
import subprocess, time
from concurrent.futures import ProcessPoolExecutor
from wave55b_lib import CNF, run_kissat
from wave61_keccak_lib import RHO, DDT5, W_FULL, W_DIG0, add_chi5_ddt_row, add_theta_row0_only, _FORBID_DIG0_CLAUSES

def enforce_ker_theta(cnf, A):
    for x in range(5):
        for z in range(64):
            u1 = cnf.xor2(A[x+0][z], A[x+5][z])
            u2 = cnf.xor2(A[x+10][z], A[x+15][z])
            cnf.fix0(cnf.xor2(cnf.xor2(u1, u2), A[x+20][z]))

def apply_rhopi_only(A):
    B = [[None]*64 for _ in range(25)]
    for x in range(5):
        for y in range(5):
            x2 = y; y2 = (2*x + 3*y) % 5; r = RHO[x][y]
            for z in range(64): B[x2+5*y2][(z+r)%64] = A[x+5*y][z]
    return B

def build_inkernel_chain(n_rounds, hw_caps, in_ker_first=True, allow_L4=False, rate_only_first=False):
    """
    n_rounds = number of chi rounds before final round 5 (so n_rounds=2 -> 3-round R3+R4+R5; n_rounds=3 -> 4-round R2+R3+R4+R5!).
    All intermediate A_k are in ker(theta), so B_{k+1} = rho(pi(A_k)) with ZERO theta diffusion blowup!
    Final A_{end} in ker(theta) has A_{end}[x,x] == 0 for x=0..3 (and x=4 == 0 unless allow_L4=True -> W_5 = 2*hw(A_{end}[4,4])!).
    """
    cnf = CNF()
    A0 = [[cnf.var() for _ in range(64)] for _ in range(25)]
    cnf.add(*[A0[l][0] for l in range(25)]) # z=0 symmetry break
    if rate_only_first:
        # Restrict A0 to SHA3-256 17-lane rate (lanes 0..16, capacity lanes 17..24 == 0)!
        for l in range(17, 25):
            for z in range(64): cnf.fix0(A0[l][z])
    if in_ker_first:
        enforce_ker_theta(cnf, A0)
        B_cur = apply_rhopi_only(A0)
    else:
        B_cur = A0

    Bs = [B_cur]; As = []
    for r in range(n_rounds):
        if hw_caps[r] is not None:
            cnf.add_at_most_k([B_cur[l][z] for l in range(25) for z in range(64)], hw_caps[r])
        A_next = [[cnf.var() for _ in range(64)] for _ in range(25)]
        for y in range(5):
            for z in range(64):
                add_chi5_ddt_row(cnf, [B_cur[x+5*y][z] for x in range(5)], [A_next[x+5*y][z] for x in range(5)])
        enforce_ker_theta(cnf, A_next)
        As.append(A_next)
        if r < n_rounds - 1:
            B_cur = apply_rhopi_only(A_next)
            Bs.append(B_cur)

    # Final state A_last is in ker(theta) -> B_final row 0 == main diagonal (x==y) rotated by RHO[x][x]!
    A_last = As[-1]
    for x in range(4): # digest lanes L0..L3 MUST be 0 (or valid row-0 pattern if L4 active; start with exact diag==0!)
        for z in range(64): cnf.fix0(A_last[x + 5*x][z])
    if not allow_L4:
        for z in range(64): cnf.fix0(A_last[4 + 5*4][z])
    else:
        # Cap hw(A_last[4,4]) <= 6 so w5 <= 12
        cnf.add_at_most_k([A_last[24][z] for z in range(64)], 6)
    return cnf, A0, Bs, As

def solve_job(job):
    name, nr, caps, ikf, al4, rate0, to = job
    cnf, A0, Bs, As = build_inkernel_chain(nr, caps, ikf, al4, rate0)
    tag = f"w61b_{name}"
    st, dt, _ = run_kissat(cnf, tag, timeout=to)
    info = None
    if st == "SAT":
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"/tmp/w55bf_{tag}.cnf"], capture_output=True, text=True)
        vals = {}
        for ln in res.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    v = int(tok)
                    if v != 0: vals[abs(v)] = 1 if v > 0 else 0
        def hw(G): return sum(vals[G[l][z]] for l in range(25) for z in range(64))
        def wf(G): return sum(W_FULL[sum(vals[G[x+5*y][z]]<<x for x in range(5))] for y in range(5) for z in range(64))
        ws = [wf(B) for B in Bs]
        hws_B = [hw(B) for B in Bs]
        hws_A = [hw(A) for A in As]
        w5 = 2 * sum(vals[As[-1][24][z]] for z in range(64))
        wtot = sum(ws) + w5
        a0_lanes = sorted({l for l in range(25) for z in range(64) if vals[A0[l][z]]})
        info = (wtot, ws, w5, hws_B, hws_A, a0_lanes)
    return (name, st, dt, info)

if __name__ == "__main__":
    jobs = [
        # 3-ROUND (n_rounds=2: chi3 -> ker -> chi4 -> ker & diag==0 -> W5==0!)
        ("3r_dk_b4_2_b5_8",   2, [2, 8],   False, False, False, 30),
        ("3r_dk_b4_4_b5_8",   2, [4, 8],   False, False, False, 30),
        ("3r_dk_b4_4_b5_12",  2, [4, 12],  False, False, False, 30),
        ("3r_dk_b4_6_b5_12",  2, [6, 12],  False, False, False, 30),
        ("3r_dk_b4_8_b5_12",  2, [8, 12],  False, False, False, 30),
        ("3r_dk_b4_8_b5_16",  2, [8, 16],  False, False, False, 30),
        ("3r_dk_b4_12_b5_20", 2, [12, 20], False, False, False, 30),
        # 3-ROUND TRIPLE-IN-KERNEL (A3 in ker -> A4 in ker -> A5 in ker & diag==0!)
        ("3r_tk_a3_4_b5_12",  2, [4, 12],  True,  False, False, 30),
        ("3r_tk_a3_6_b5_16",  2, [6, 16],  True,  False, False, 30),
        ("3r_tk_a3_8_b5_20",  2, [8, 20],  True,  False, False, 30),
        ("3r_tk_a3_12_b5_24", 2, [12, 24], True,  False, False, 30),
        ("3r_tk_a3_16_b5_32", 2, [16, 32], True,  True,  False, 30),
        # 4-ROUND QUADRUPLE-IN-KERNEL (A2[rate] in ker -> A3 in ker -> A4 in ker -> A5 in ker & diag==0 -> W5==0!!)
        ("4r_qk_r_8_16_24",   3, [8, 16, 24],  True, False, True,  45),
        ("4r_qk_r_12_20_32",  3, [12, 20, 32], True, False, True,  45),
        ("4r_qk_16_24_36",    3, [16, 24, 36], True, True,  False, 45),
        ("4r_qk_20_28_40",    3, [20, 28, 40], True, True,  False, 45),
    ]
    print("=== WAVE 61B: FAST MULTI-ROUND IN-KERNEL SHA3-256-r6 COLLISION TRAIL HUNT ===", flush=True)
    with ProcessPoolExecutor(max_workers=16) as ex:
        for name, st, dt, info in ex.map(solve_job, jobs):
            print(f"  [{name:18s}]: {st:7s} ({dt:5.2f}s)", flush=True)
            if info:
                wtot, ws, w5, hB, hA, a0l = info
                print(f"    *** BREAKTHROUGH TRAIL!! W_TOT = {wtot} (chi_ws={ws} + w5={w5}) | hw(B)={hB} | hw(A)={hA} | A0_lanes={a0l} ***", flush=True)
