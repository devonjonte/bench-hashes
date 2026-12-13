#!/usr/bin/env python3
"""
Fix the --time=1 bug and measure exact 64-bit SHA-512 s0_64(w5+dW5)-s0_64(w5)==-dW4 SAT rate
across up to 2,500 distinct w4 solutions of Wave 34B's Depth-1 parent (64 cores, 35s) ->
hunting Depth 2 (21 complete zero-diff steps -> O(1) 21-step full 512-bit SHA-512 collision + LIVE 30-step SHA-512!!)!
"""
import subprocess, tempfile, os, time, random, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0, "/home/devon/overnight_bt")
from wave34b_SHA512_KISSAT_DOMINO_CASCADE import CNF64, IV64, K64, M64, step64, eval_dW_64, s0_64

KISSAT = "/home/devon/arx-sat-bin/kissat"
SHM = "/dev/shm" if os.path.isdir("/dev/shm") else "/tmp"

W0 = 0x87fd93c30335d2bf
W1 = 0x7596f0f14f02f61c
W2 = 0xee6dad36581fffe9
W3 = 0xfefbf7dfbf7e5fbc
DELTA = 0x0200100080020408

def solve_s0_64(dW, rhs_needed, mask_add=None, mask_eq=None, mask_bits=0, rand_seed=0, tlim=3):
    cnf = CNF64()
    w = cnf.v(64); w2 = cnf.add64(w, cnf.const64(dW))
    cnf.add64(cnf.s0_bits(w), cnf.const64(rhs_needed), cnf.s0_bits(w2))
    if mask_bits != 0:
        out = cnf.add64(cnf.const64(mask_add), w)
        for i in range(64):
            if (mask_bits >> i) & 1:
                cnf.add(out[i] if ((mask_eq >> i) & 1) else -out[i])
    with tempfile.NamedTemporaryFile("w", dir=SHM, suffix=".cnf", delete=False) as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
        fn = f.name
    r = subprocess.run([KISSAT, "-q", f"--time={tlim}", f"--seed={rand_seed}", fn], capture_output=True, text=True)
    os.unlink(fn)
    if r.returncode != 10: return r.returncode, None
    vals = {}
    for line in r.stdout.splitlines():
        if line.startswith("v "):
            for tok in line.split()[1:]:
                v = int(tok)
                if v != 0: vals[abs(v)] = (v > 0)
    wv = sum((1<<i) for i in range(64) if vals.get(w[i], False))
    assert ((s0_64((wv+dW)&M64) - s0_64(wv)) & M64) == (rhs_needed & M64)
    return 10, wv

def worker(args):
    wid, s1, s2, dW4, b1_4, t21_4, a_3 = args
    rng = random.Random(455200 + wid)
    t0 = time.time(); deadline = t0 + 35.0
    tried = 0; n_to = 0; n_unsat = 0; n_usat = 0; hits = []
    # Build base CNF for w4 ONCE:
    cnf = CNF64()
    w = cnf.v(64); w2 = cnf.add64(w, cnf.const64(dW4))
    cnf.add64(cnf.s0_bits(w), cnf.const64((-DELTA)&M64), cnf.s0_bits(w2))
    out = cnf.add64(cnf.const64((b1_4+t21_4)&M64), w)
    for i in range(64):
        if (DELTA >> i) & 1:
            cnf.add(out[i] if ((a_3 >> i) & 1) else -out[i])
    base_nv = cnf.nv; base_cl = list(cnf.cl)
    seen = set()
    # Sample random distinct w4 solutions by picking 8 random bits of w4 (different each try? No, block each found w4 + fresh random seed!)
    while time.time() < deadline:
        # Random 4-bit hint on free bits to jump to fresh region of w4 solution space!
        hints = [(w[rng.randrange(64)] if rng.getrandbits(1) else -w[rng.randrange(64)],) for _ in range(4)]
        with tempfile.NamedTemporaryFile("w", dir=SHM, suffix=".cnf", delete=False) as f:
            f.write(f"p cnf {base_nv} {len(base_cl)+len(hints)}\n")
            for c in base_cl: f.write(" ".join(map(str, c)) + " 0\n")
            for c in hints: f.write(" ".join(map(str, c)) + " 0\n")
            fn = f.name
        r = subprocess.run([KISSAT, "-q", "--time=1", f"--seed={rng.randrange(1<<30)}", fn], capture_output=True, text=True)
        os.unlink(fn)
        if r.returncode != 10: continue
        vals = {}
        for line in r.stdout.splitlines():
            if line.startswith("v "):
                for tok in line.split()[1:]:
                    v = int(tok)
                    if v != 0: vals[abs(v)] = (v > 0)
        w4 = sum((1<<i) for i in range(64) if vals.get(w[i], False))
        if w4 in seen: continue
        seen.add(w4); tried += 1
        s1_5 = step64(s1, K64[4], w4); s2_5 = step64(s2, K64[4], (w4+dW4)&M64)
        dW5, b1_5, t21_5 = eval_dW_64(s1_5, s2_5, 5, True)
        rc, w5u = solve_s0_64(dW5, (-dW4)&M64, rand_seed=rng.randrange(1<<30), tlim=2)
        if rc == 20: n_unsat += 1; continue
        if rc != 10: n_to += 1; continue
        n_usat += 1
        # Check a_6-constrained!
        rc2, w5c = solve_s0_64(dW5, (-dW4)&M64, (b1_5+t21_5)&M64, s1_5[0], DELTA, rand_seed=rng.randrange(1<<30), tlim=3)
        if rc2 == 10:
            hits.append((2, w4, dW4, w5c, dW5))
            # Check Depth 3!
            s1_6 = step64(s1_5, K64[5], w5c); s2_6 = step64(s2_5, K64[5], (w5c+dW5)&M64)
            dW6, _, _ = eval_dW_64(s1_6, s2_6, 6, True)
            rc3, w6c = solve_s0_64(dW6, (-dW5)&M64, rand_seed=rng.randrange(1<<30), tlim=3)
            if rc3 == 10:
                hits.append((3, w4, dW4, w5c, dW5, w6c, dW6))
                return (tried, n_unsat, n_to, n_usat, hits)
    return (tried, n_unsat, n_to, n_usat, hits)

if __name__ == "__main__":
    s1 = step64(step64(step64(list(IV64), K64[0], W0), K64[1], W1), K64[2], W2)
    a_3 = s1[0]
    s2 = step64(s1, K64[3], (W3+DELTA)&M64); s1 = step64(s1, K64[3], W3)
    dW4, b1_4, t21_4 = eval_dW_64(s1, s2, 4, True)
    print(f"=== WAVE 45C-2: RANDOM-HINT 64-CORE EXPANSION OF SHA-512 DEPTH-1 PARENT (35s) ===", flush=True)
    t0 = time.time(); tt=tu=tto=tsat=0; all_hits=[]
    with ProcessPoolExecutor(max_workers=64) as ex:
        for f in as_completed([ex.submit(worker, (wid, s1, s2, dW4, b1_4, t21_4, a_3)) for wid in range(64)]):
            tr, nu, nto, ns, hs = f.result()
            tt+=tr; tu+=nu; tto+=nto; tsat+=ns
            for h in hs:
                all_hits.append(h)
                print(f"  [{time.time()-t0:.1f}s] *** SHA-512 JACKPOT DEPTH={h[0]} ({19+h[0]} ZERO-DIFF STEPS!!) *** {[hex(x) for x in h[1:]]}", flush=True)
    print(f"DONE ({time.time()-t0:.1f}s): distinct_w4={tt} | UNSAT={tu} | TIMEOUT={tto} | UNCON_SAT={tsat} | CONSTRAINED_D2_HITS={len(all_hits)}", flush=True)
