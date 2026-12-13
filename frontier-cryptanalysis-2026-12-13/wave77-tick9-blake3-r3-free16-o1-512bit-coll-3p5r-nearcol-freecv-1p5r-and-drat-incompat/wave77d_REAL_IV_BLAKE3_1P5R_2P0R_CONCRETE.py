#!/usr/bin/env python3
"""
Wave 77D (TICK 9): Hunt LIVE, CONCRETE REAL FIXED-IV OFFICIAL BLAKE3 FULL 256/256-BIT FOLDED COLLISIONS!
  1. 1.5r (3 half-rounds: R0_Col, R0_Diag, R1_Col) REAL FIXED-IV FULL 256-BIT COLLISION
     (smashing our Wave 41 1.5r 208/256-bit near-collision record all the way to 256/256 FULL COLLISION!!):
     Direct concrete-pair (M, M') SAT (Kissat) on 1.5r official BLAKE3!
     Remember: in 1.5r, R0_Col + R0_Diag + R1_Col is ONLY 12 G-calls — and if we set Δm[0..7]=0,
     R0_Col is IDENTICAL in M & M' -> ONLY 8 G-calls differ!!
  2. 2.0r (4 half-rounds!) REAL FIXED-IV: find minimum W(R1) trail (we ALREADY hit SAT at W(R1)=20!)
     AND test if concrete-pair (M, M') SAT / C++ sweep solves a LIVE 2.0r REAL FIXED-IV 256-bit collision!
"""
import json, os, subprocess, tempfile, time

src = open("/home/devon/overnight_bt/wave77a_BLAKE3_2R_2P5R_3R_NONMSB_FOLDED_HUNT.py").read()
exec(src.split('print("=== 77A-1')[0], globals())

class BitCNF:
    def __init__(self): self.nv = 1; self.cl = [[1]]; self.T = 1; self.F = -1
    def new(self): self.nv += 1; return self.nv
    def word(self): return [self.new() for _ in range(32)]
    def const_w(self, v): return [self.T if ((v>>i)&1) else self.F for i in range(32)]
    def eq(self, a, b):
        if a == b: return
        if a == -b: self.cl.append([]); return
        if a == self.T: self.cl.append([b]); return
        if a == self.F: self.cl.append([-b]); return
        if b == self.T: self.cl.append([a]); return
        if b == self.F: self.cl.append([-a]); return
        self.cl.extend([[-a, b], [a, -b]])
    def eq_w(self, A, B):
        for a, b in zip(A, B): self.eq(a, b)
    def xor2(self, a, b):
        if a == self.F: return b
        if b == self.F: return a
        if a == self.T: return -b
        if b == self.T: return -a
        if a == b: return self.F
        if a == -b: return self.T
        o = self.new(); self.cl.extend([[-o,a,b],[-o,-a,-b],[o,-a,b],[o,a,-b]]); return o
    def xor3(self, a, b, c): return self.xor2(self.xor2(a, b), c)
    def maj(self, a, b, c):
        if a == b: return a
        if a == c: return a
        if b == c: return b
        o = self.new(); self.cl.extend([[-o,a,b],[-o,a,c],[-o,b,c],[o,-a,-b],[o,-a,-c],[o,-b,-c]]); return o
    def add2(self, A, B):
        out = []; c = self.F
        for i in range(32):
            out.append(self.xor3(A[i], B[i], c))
            if i < 31: c = self.maj(A[i], B[i], c)
        return out
    def xor_w(self, A, B): return [self.xor2(A[i], B[i]) for i in range(32)]
    def ror_w(self, A, r): return [A[(i+r)%32] for i in range(32)]

def solve_concrete_blake3(name, n_hr, fixed_iv=True, free_cv=False, active_m=None, fix_dm=None,
                          target="folded256", tlim=30, seed=77):
    cnf = BitCNF()
    if active_m is None: active_m = set(range(16))
    m1 = [cnf.word() for _ in range(16)]
    m2 = [m1[i] if (i not in active_m) else cnf.word() for i in range(16)]
    if fix_dm is not None:
        for i in range(16):
            if fix_dm[i] == 0: m2[i] = m1[i]
            else: cnf.eq_w(cnf.xor_w(m1[i], m2[i]), cnf.const_w(fix_dm[i]))
    else:
        cnf.cl.append([cnf.xor2(m1[i][b], m2[i][b]) for i in active_m for b in range(32)])

    if free_cv:
        cv = [cnf.word() for _ in range(8)]
    elif fixed_iv:
        cv = [cnf.const_w(v) for v in B3_IV]
    else:
        cv = [cnf.word() for _ in range(8)]
    bot = [cnf.const_w(v) for v in (B3_IV[:4] + [0, 0, 64, 11])]
    s1 = list(cv) + list(bot)
    s2 = list(s1)

    def do_G(s, a, b, c, d, mx, my):
        s[a] = cnf.add2(cnf.add2(s[a], s[b]), mx); s[d] = cnf.ror_w(cnf.xor_w(s[d], s[a]), 16)
        s[c] = cnf.add2(s[c], s[d]);               s[b] = cnf.ror_w(cnf.xor_w(s[b], s[c]), 12)
        s[a] = cnf.add2(cnf.add2(s[a], s[b]), my); s[d] = cnf.ror_w(cnf.xor_w(s[d], s[a]), 8)
        s[c] = cnf.add2(cnf.add2(s[c], s[d]), [cnf.F]*32) if False else cnf.add2(s[c], s[d])
        s[b] = cnf.ror_w(cnf.xor_w(s[b], s[c]), 7)

    for hr in range(n_hr):
        sc = SCHED[hr]
        gs = [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)] if hr%2==0 else [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]
        for j, (a,b,c,d) in enumerate(gs):
            ix, iy = sc[2*j], sc[2*j+1]
            same_in = (s1[a]==s2[a] and s1[b]==s2[b] and s1[c]==s2[c] and s1[d]==s2[d] and m1[ix]==m2[ix] and m1[iy]==m2[iy])
            do_G(s1, a, b, c, d, m1[ix], m1[iy])
            if same_in:
                s2[a], s2[b], s2[c], s2[d] = s1[a], s1[b], s1[c], s1[d]
            else:
                do_G(s2, a, b, c, d, m2[ix], m2[iy])

    if target == "folded256":
        for i in range(8): cnf.eq_w(cnf.xor_w(s1[i], s1[i+8]), cnf.xor_w(s2[i], s2[i+8]))
    elif target == "full512":
        for i in range(16): cnf.eq_w(s1[i], s2[i])

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    if res.returncode != 10:
        print(f"  [{name:46s}] {'UNSAT' if res.returncode==20 else f'T/O({res.returncode})'} in {dt:.2f}s (vars={cnf.nv})", flush=True)
        return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    def rw(w): return sum((1<<i) for i, l in enumerate(w) if l == cnf.T or (l > 1 and l in vals))
    cv_v = [rw(w) for w in cv]; M1 = [rw(w) for w in m1]; M2 = [rw(w) for w in m2]
    o1, st1 = blake3_compress(cv_v, M1, nr=n_hr/2.0); o2, st2 = blake3_compress(cv_v, M2, nr=n_hr/2.0)
    assert M1 != M2 and (o1 == o2 if target == "folded256" else st1 == st2)
    print(f"  [{name:46s}] *** LIVE FULL COLLISION *** in {dt:.2f}s!! H={o1[0]:08x}{o1[1]:08x}...", flush=True)
    return {"name": name, "n_hr": n_hr, "fixed_iv": fixed_iv, "target": target, "sec": round(dt, 2),
            "cv": [f"{x:08x}" for x in cv_v], "m1": [f"{x:08x}" for x in M1], "m2": [f"{x:08x}" for x in M2],
            "out": [f"{x:08x}" for x in o1]}

winners = []
print("=== 1. LIVE CONCRETE REAL FIXED-IV 1.5r (3hr) OFFICIAL BLAKE3 FULL 256/256-BIT COLLISION ===", flush=True)
# Try clean single-column / sparse subsets of m!
for nm, am, dm in [
    ("REAL-IV 1.5r ALL m (free)", set(range(16)), None),
    ("REAL-IV 1.5r m[8..15] (0 R0_Col)", set(range(8,16)), None),
    ("REAL-IV 1.5r {m0,m2,m4,m6} MSB", {0,2,4,6}, [0x80000000 if i in {0,2,4,6} else 0 for i in range(16)]),
    ("REAL-IV 1.5r {m2,m6} (1 G in R1_Col!)", {2,6}, None),
    ("REAL-IV 1.5r {m3,m10} (1 G in R1_Col!)", {3,10}, None),
    ("REAL-IV 1.5r {m1,m5,m8,m9,m11,m12,m14,m15} (0 R1_Col!!)", {1,5,8,9,11,12,14,15}, None),
]:
    r = solve_concrete_blake3(nm, 3, fixed_iv=True, active_m=am, fix_dm=dm, tlim=20)
    if r: winners.append(r)

print("\n=== 2. LIVE CONCRETE REAL FIXED-IV 2.0r (4hr) OFFICIAL BLAKE3 FULL 256/256-BIT COLLISION ===", flush=True)
# Test 2.0r with Wave 77B's SAT W(R1)=20 active mask AND {m0,m1,m2,m3,m4,m6} AND SFS (same free cv)!
for nm, am, fiv, fcv in [
    ("REAL-IV 2.0r {m0,m1,m2,m3,m4,m6}", {0,1,2,3,4,6}, True, False),
    ("SFS-CV  1.5r {m1,m5,m8,m9,m11,m12,m14,m15}", {1,5,8,9,11,12,14,15}, False, True),
    ("SFS-CV  2.0r ALL m", set(range(16)), False, True),
]:
    r = solve_concrete_blake3(nm, 4 if "2.0r" in nm else 3, fixed_iv=fiv, free_cv=fcv, active_m=am, tlim=25)
    if r: winners.append(r)

if winners:
    json.dump(winners, open("/home/devon/overnight_bt/wave77d_blake3_winners.json", "w"), indent=2)
    print(f"\n[SAVED] {len(winners)} concrete official BLAKE3 full 256-bit collisions!", flush=True)
