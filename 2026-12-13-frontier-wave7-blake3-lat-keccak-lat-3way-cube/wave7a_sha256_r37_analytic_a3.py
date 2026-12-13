#!/usr/bin/env python3
"""
WAVE 7A — ANALYTIC BIT-LEVEL REDUCTION OF `A1[3] == A2[3]` TO CRACK FULL 10-STEP `REAL_K37` `SHA-256-r37`!!
Step 7 equality:
  `A1[3] == A2[3]`  <=>  `(E2[7]-E1[7]) - (A2[7]-A1[7]) + (S0(A2[6])-S0(A1[6])) + (MAJ(A2[6],A5,A4)-MAJ(A1[6],A5,A4)) == 0`!
Notice:
  - `(E2[7]-E1[7]) - (A2[7]-A1[7])` is a FIXED CONSTANT in P8!
  - `A1[6] ^ A2[6]` has ONLY 2 differing bits (exact fixed signed diff in P8)!
  - Therefore `A1[3] == A2[3]` depends ONLY on:
      (a) the 2 differing bit positions of `A[6]` (Wait: `S0(A2[6]) - S0(A1[6])` ONLY depends on the 6 rotated bits of
          those 2 bits AND whether carries occur in `A[6]` — NO, `S0` is XOR-linear, so `S0(A1[6]) ^ S0(A2[6])` is
          a FIXED 6-bit mask!! Only the SIGNS of those 6 bits in `S0(A1[6])` determine `S0(A2[6]) - S0(A1[6])`!!), AND
      (b) `A5[b] ^ A4[b]` at the 2 differing bit positions `b` of `A[6]`!!
Let's extract the EXACT analytic condition on `(S0(A1[6]) at those 6 bits, A5^A4 at those 2 bits)` in 0.01s,
add ONLY those ~8 linear bit clauses directly into `wave6a_k37_neq2.cnf` (ZERO extra adder vars!!),
and solve FULL 10-STEP `REAL_K37` (`A1[3..5] == A2[3..5]`) across 32 parallel `kissat` workers!!
"""
import subprocess, tempfile, os, time, json, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0, "/home/devon/overnight_bt")
import sha256_r37_step1_clean as C
import sha256_r37_solve_step1_and_verify as S
import wave6a_sha256_r37_neq23_portfolio as W6

M = S.M; Ax, Ex, Wx = S.Ax, S.Ex, S.Wx; Ay, Ey, Wy = S.Ay, S.Ey, S.Wy
S0, MAJ = S.S0, S.MAJ

# 1) Analytically solve `A1[3] == A2[3]` over the 2 differing bits of A'[6] (= P8 A[7])!
dA6_xor = Ax[7] ^ Ay[7]
dA6_bits = [b for b in range(32) if (dA6_xor >> b) & 1]
dS0_xor = S0(Ax[7]) ^ S0(Ay[7])
dS0_bits = [b for b in range(32) if (dS0_xor >> b) & 1]
const_rhs = ((Ey[8] - Ex[8]) - (Ay[8] - Ax[8])) & M
print(f"=== WAVE 7A ANALYTIC REDUCTION OF STEP-7 `A1[3] == A2[3]` ===", flush=True)
print(f"  A'[6] (= P8 A[7]) diff bits: {dA6_bits} (Ax[7] bits={[((Ax[7]>>b)&1) for b in dA6_bits]})", flush=True)
print(f"  S0(A'[6]) diff bits ({len(dS0_bits)}): {dS0_bits}", flush=True)
print(f"  const_rhs = (dE7 - dA7) = 0x{const_rhs:08x}", flush=True)

# Enumerate ALL 2^(len(dS0_bits) + len(dA6_bits)) assignments of:
#   - `s0_x[b]` for b in dS0_bits (bit b of S0(A1[6])),
#   - `m_diff[b]` for b in dA6_bits (whether A5[b] != A4[b])!
# Compute exact modular sum `const_rhs + sum_{b in dS0} (+2^b if s0_x[b]==0 else -2^b) + sum_{b in dA6} (m_diff[b] * (+2^b if Ax7[b]==0 else -2^b)) == 0 (mod 2^32)`!!
valid_patterns = []
ns = len(dS0_bits); nm = len(dA6_bits)
for mask in range(1 << (ns + nm)):
    tot = const_rhs
    s_asgn = {}; m_asgn = {}
    for idx, b in enumerate(dS0_bits):
        val = (mask >> idx) & 1; s_asgn[b] = val
        tot = (tot + ((1 << b) if val == 0 else -(1 << b))) & M
    for idx, b in enumerate(dA6_bits):
        md = (mask >> (ns + idx)) & 1; m_asgn[b] = md
        if md:
            axb = (Ax[7] >> b) & 1
            tot = (tot + ((1 << b) if axb == 0 else -(1 << b))) & M
    if tot == 0: valid_patterns.append((s_asgn, m_asgn))

print(f"  EXACT SOLUTIONS TO `A1[3] == A2[3]` OUT OF {1<<(ns+nm)} PATTERNS: {len(valid_patterns)}!!", flush=True)
for idx, (sa, ma) in enumerate(valid_patterns):
    print(f"    Pattern #{idx}: S0(A1[6])={sa} | (A5^A4)={ma}", flush=True)

# Check which pattern P8 itself (`Ax[7], Ax[6], Ax[5]`) satisfies!
p8_s0 = {b: (S0(Ax[7]) >> b) & 1 for b in dS0_bits}
p8_ma = {b: ((Ax[6] ^ Ax[5]) >> b) & 1 for b in dA6_bits}
print(f"  P8 reference pattern: S0={p8_s0} | (A5^A4)={p8_ma} (in valid_patterns: {(p8_s0, p8_ma) in valid_patterns})!!", flush=True)

# 2) Build `wave6a_k37_neq2` + ONLY the ~8 exact linear bit clauses of `valid_patterns` (ZERO Step-7 adder vars!!)
#    and launch 32 parallel `kissat` seeds (45s)!!
def run_w(args):
    pat_idx, seed, cnf_fn, tmax = args
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tmax}", cnf_fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        out = f"/home/devon/overnight_bt/wave7a_FULL10_NEQ3_p{pat_idx}_s{seed}.txt"
        open(out, "w").write(p.stdout)
        return (pat_idx, seed, "SAT", dt, out)
    return (pat_idx, seed, "UNSAT" if p.returncode==20 else "TO", dt, None)

if __name__ == "__main__":
    cnf_files = []
    meta = {}
    for pidx, (sa, ma) in enumerate(valid_patterns[:4]):
        cnf, Ax_, Ay_, Ex_, Ey_ = W6.build_cnf(2) # ONLY neq=2 (11,456 vars — already solved in 49s!)
        S0_a6 = cnf.S0_w(Ax_[6])
        for b, val in sa.items(): cnf.fix(S0_a6[b], val)
        for b, md in ma.items():
            if md == 0: cnf.eq(Ax_[5][b], Ax_[4][b])
            else:       cnf.add(Ax_[5][b], Ax_[4][b]); cnf.add(-Ax_[5][b], -Ax_[4][b])
        fn = f"/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p{pidx}.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        cnf_files.append((pidx, fn))
        meta[pidx] = (Ax_, Ay_, Ex_, Ey_)
        print(f"  Built analytic neq3 pattern #{pidx}: {cnf.nv} vars (saved 544 adder vars!!), {len(cnf.cl)} clauses", flush=True)

    jobs = [(pidx, s, fn, 45) for pidx, fn in cnf_files for s in range(1, 1 + 32 // max(1, len(cnf_files)))]
    saved = False
    with ProcessPoolExecutor(max_workers=32) as ex:
        futs = [ex.submit(run_w, j) for j in jobs]
        for fut in as_completed(futs):
            pidx, seed, st, dt, out = fut.result()
            if st in ("SAT", "UNSAT"):
                print(f"  [*** {st:5s} {dt:5.2f}s ***] REAL_K37 ANALYTIC FULL n_eq=3 pat={pidx} s={seed} -> {out}!!", flush=True)
                if st == "SAT" and not saved:
                    saved = True
                    vals = {}
                    for ln in open(out):
                        if ln.startswith("v "):
                            for tok in ln.split()[1:]:
                                vv = int(tok)
                                if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
                    Ax_, Ay_, Ex_, Ey_ = meta[pidx]
                    def rd(w): return sum(vals.get(b, 0) << i for i, b in enumerate(w))
                    a1 = {i: rd(Ax_[i]) for i in range(4, 16)}; a2 = {i: rd(Ay_[i]) for i in range(4, 16)}
                    e1 = {i: rd(Ex_[i]) for i in range(6, 16)}; e2 = {i: rd(Ey_[i]) for i in range(6, 16)}
                    # Compute A1[3], A2[3] and A1[2], A2[2] directly and VERIFY EQUALITY!!
                    a1[3] = (e1[7] - a1[7] + S0(a1[6]) + MAJ(a1[6], a1[5], a1[4])) & M
                    a2[3] = (e2[7] - a2[7] + S0(a2[6]) + MAJ(a2[6], a2[5], a2[4])) & M
                    a1[2] = (e1[6] - a1[6] + S0(a1[5]) + MAJ(a1[5], a1[4], a1[3])) & M
                    a2[2] = (e2[6] - a2[6] + S0(a2[5]) + MAJ(a2[5], a2[4], a2[3])) & M
                    print(f"  *** INDEPENDENT VERIFY: A1[2..5]==A2[2..5]? {[a1[k]==a2[k] for k in (2,3,4,5)]}!! ***", flush=True)
                    json.dump({"A1": {str(k):v for k,v in a1.items()}, "A2": {str(k):v for k,v in a2.items()},
                               "E1": {str(k):v for k,v in e1.items()}, "E2": {str(k):v for k,v in e2.items()}},
                              open("/home/devon/overnight_bt/wave7a_REAL_K37_FULL10STEP_A2345_SOLVED.json", "w"), indent=2)
    print("DONE Wave 7A!", flush=True)
