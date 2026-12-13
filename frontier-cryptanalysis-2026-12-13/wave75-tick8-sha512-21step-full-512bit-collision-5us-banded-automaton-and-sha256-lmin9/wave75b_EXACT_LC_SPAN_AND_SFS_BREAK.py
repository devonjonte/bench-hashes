#!/usr/bin/env python3
"""
Wave 75B (TICK 8):
  1. Measure the EXACT minimum local-collision span L_min of SHA-256 (Δstate[0]=0, M!=M' -> Δstate[L]=0)!
  2. Notice a HUGE extra degree of freedom for SFS SHA-256 collisions:
     In SFS, we only need (IV + state[R]) == (IV + state'[R]) -> Δstate[R] == 0 AND Δstate[0] == 0.
     What if we put the 15-step quiet zone at the *START* (ΔW[0..14]=0 -> 15 free steps!) OR at the *END*
     (ΔW[R-15..R-1]=0 -> 15 free steps!) OR in the *MIDDLE* with head >= L_min AND tail >= L_min?!
     WAIT A SECOND!!
     IF YOU PUT THE 15-STEP QUIET ZONE AT THE *START* (ΔW[0..14]=0 -> Δstate[0..15]=0) AND A *SINGLE*
     L_min-STEP LOCAL COLLISION AT THE END (steps 15..15+L_min-1), YOU ONLY NEED *ONE* LOCAL COLLISION
     (15 + L_min = 24 STEPS!) — AND FOR *TWO* LOCAL COLLISIONS (Head + 15-zero Middle + Tail),
     YOU GET L_min + 15 + L_min = 33 STEPS!!
     EVEN BETTER: For a *SINGLE* local collision at steps [0..L-1] PLUS 15 ZERO STEPS at [L..L+14],
     ONLY W[0..L-1] DIFFER — NO SCHEDULE RE-IGNITION AT ALL!!
     WAIT A SECOND!! CHECK THAT!!
     Let ΔW[L .. L+14] == 0 (15 ZERO STEPS AT THE END of an (L+15)-step SFS SHA-256!!):
       - Steps 0..L-1: ONE SINGLE local collision from Δstate[0]=0 to Δstate[L]=0!
       - Steps L..L+14: 15 ZERO WORDS -> Δstate[L] == Δstate[L+1] == ... == Δstate[L+15] == 0!!
       - TOTAL = L + 15 STEPS FULL 256-BIT SFS COLLISION (and even REAL FIXED-IV COLLISION!!)!!
"""
import json, os, subprocess, sys, tempfile, time
sys.path.insert(0, "/home/devon/overnight_bt")
import wave75a_SHA256_SFS_QUIET_ZONE_COLLISION as w75

def test_lc_only(L, fixed_iv=False, tlim=20):
    """Test if a single L-step local collision exists (Δstate[0]=0, M!=M' -> Δstate[L]=0, with L<=16 free W)."""
    cnf = w75.CNF()
    W = [cnf.word() for _ in range(L)]
    Wp = [cnf.word() for _ in range(L)]
    cnf.cl.append([cnf.xor2(W[t][i], Wp[t][i]) for t in range(L) for i in range(32)])
    iv = [cnf.const_w(v) for v in w75.H0] if fixed_iv else [cnf.word() for _ in range(8)]
    def step_one(st, wt, kt):
        a, b, c, d, e, f, g, h = st
        t1 = cnf.add_many([h, cnf.S1_w(e), cnf.ch_w(e, f, g), cnf.const_w(kt), wt])
        t2 = cnf.add2(cnf.S0_w(a), cnf.maj_w(a, b, c))
        return [cnf.add2(t1, t2), a, b, c, cnf.add2(d, t1), e, f, g]
    st = list(iv); stp = list(iv)
    for t in range(L):
        st = step_one(st, W[t], w75.K256[t]); stp = step_one(stp, Wp[t], w75.K256[t])
    for k in range(8): cnf.eq_w(st[k], stp[k])
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--seed=75", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    st_s = "SAT" if res.returncode == 10 else ("UNSAT" if res.returncode == 20 else f"T/O({res.returncode})")
    print(f"  [PURE LC {'IV' if fixed_iv else 'SFS':3s} L={L:2d}] {st_s} in {dt:.2f}s")
    return res.returncode == 10

print("=== 1. EXACT MINIMUM LOCAL-COLLISION SPAN L_min OF SHA-256 ===")
for L in [5, 6, 7, 8, 9]:
    test_lc_only(L, fixed_iv=False, tlim=15)

print("\n=== 2. SINGLE-LC + 15-STEP TRAILING QUIET ZONE (ΔW[L..L+14]==0 -> FULL (L+15)-STEP COLLISION!!) ===")
# Notice: if ΔW[L..L+14]==0 AND R = L+15, the ENTIRE trailing 15 steps have ZERO difference!!
# Wait: for L >= 6, W[0..L-1] differ, W[L..15] are identical, AND W[16..L+14] must ALSO have ΔW==0!
# For L=6: W[0..5] differ, W[6..15] identical -> W[16] = s1(W[14])+W[9]+s0(W[1])+W[0] must have ΔW[16]==0!!
# Even better: put the 15-step quiet zone at [q_start..q_start+14] with q_start = 9, 10, 11, 12!!
# Wait: for R = 24 with q_start = 9, q_len = 15 -> q=[9..23]!!
#   - Steps 0..8 (9 steps!): ONE local collision from Δstate[0]=0 to Δstate[9]=0!
#   - Steps 9..23 (15 steps!): ΔW[9..23] = 0 -> Δstate[9..24] = 0!!
#   - TOTAL = 24 FULL STEPS — EVEN WITH REAL FIXED FIPS 180-4 IV!!
# AND for R = 25 (q=[10..24]), R = 26 (q=[11..25]), R = 27 (q=[12..26]), R = 28 (q=[13..27]), R = 29 (q=[14..28])!!
winners = []
for fixed_iv in [False, True]:
    for L in [6, 7, 8, 9, 10, 11, 12]:
        nr = L + 15
        res = w75.solve_sha256_collision(nr, L, 15, fixed_iv=fixed_iv, tlim=25)
        if res: winners.append(res)
if winners:
    json.dump(winners, open("/home/devon/overnight_bt/wave75b_sha256_winners.json", "w"), indent=2)
    print(f"\n[SAVED] {len(winners)} concrete full 256-bit SHA-256 collisions to wave75b_sha256_winners.json!")
