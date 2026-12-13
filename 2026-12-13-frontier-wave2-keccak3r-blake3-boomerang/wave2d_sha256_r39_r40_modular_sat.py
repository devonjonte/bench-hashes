#!/usr/bin/env python3
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def v(self): self.nv += 1; return self.nv
    def v32(self): return [self.v() for _ in range(32)]
    def add(self, *l): self.cl.append(tuple(l))
    def eq32(self, a, b):
        for i in range(32): self.add(-a[i], b[i]); self.add(a[i], -b[i])
    def xor2(self, a, b, c):
        self.add(-a,-b,-c); self.add(-a,b,c); self.add(a,-b,c); self.add(a,b,-c)
    def xor3(self, a, b, c, out):
        t = self.v(); self.xor2(a, b, t); self.xor2(t, c, out)
    def full_add(self, a, b, cin):
        s = self.v(); cout = self.v()
        t = self.v(); self.xor2(a, b, t); self.xor2(t, cin, s)
        self.add(-a,-b,cout); self.add(-a,-cin,cout); self.add(-b,-cin,cout)
        self.add(a,b,-cout); self.add(a,cin,-cout); self.add(b,cin,-cout)
        return s, cout
    def add32(self, a, b):
        out = []; c = None
        for i in range(32):
            if i == 0:
                s = self.v(); self.xor2(a[0], b[0], s)
                c = self.v(); self.add(-c, a[0]); self.add(-c, b[0]); self.add(-a[0], -b[0], c)
                out.append(s)
            else:
                s, c = self.full_add(a[i], b[i], c)
                out.append(s)
        return out
    def s0(self, x):
        out = []
        for i in range(32):
            a = x[(i+7)&31]; b = x[(i+18)&31]
            if i + 3 < 32: o = self.v(); self.xor3(a, b, x[i+3], o); out.append(o)
            else: o = self.v(); self.xor2(a, b, o); out.append(o)
        return out
    def s1(self, x):
        out = []
        for i in range(32):
            a = x[(i+17)&31]; b = x[(i+19)&31]
            if i + 10 < 32: o = self.v(); self.xor3(a, b, x[i+10], o); out.append(o)
            else: o = self.v(); self.xor2(a, b, o); out.append(o)
        return out
    def at_most_k(self, lits, k):
        n = len(lits)
        if k >= n: return
        if k == 0:
            for l in lits: self.add(-l)
            return
        s = [[self.v() for _ in range(k)] for _ in range(n)]
        self.add(-lits[0], s[0][0])
        for j in range(1, k): self.add(-s[0][j])
        for i in range(1, n):
            self.add(-lits[i], s[i][0]); self.add(-s[i-1][0], s[i][0])
            for j in range(1, k):
                self.add(-lits[i], -s[i-1][j-1], s[i][j]); self.add(-s[i-1][j], s[i][j])
            self.add(-lits[i], -s[i-1][k-1])

def solve_mod_ms(args):
    label, first_nz, last_nz, max_step, cap_hw, tmax = args
    t0 = time.time()
    cnf = CNF()
    W1 = [cnf.v32() for _ in range(16)]; W2 = [cnf.v32() for _ in range(16)]
    for i in range(first_nz): cnf.eq32(W1[i], W2[i])
    for i in range(16, max_step + 1):
        W1.append(cnf.add32(cnf.add32(cnf.s1(W1[i-2]), W1[i-7]), cnf.add32(cnf.s0(W1[i-15]), W1[i-16])))
        W2.append(cnf.add32(cnf.add32(cnf.s1(W2[i-2]), W2[i-7]), cnf.add32(cnf.s0(W2[i-15]), W2[i-16])))
    for i in range(last_nz + 1, max_step + 1): cnf.eq32(W1[i], W2[i])
    d_tail = []; d_last = []
    for i in range(16, last_nz + 1):
        for b in range(32):
            d = cnf.v(); cnf.xor2(W1[i][b], W2[i][b], d)
            d_tail.append(d)
            if i == last_nz: d_last.append(d)
    cnf.cl.append(tuple(d_last))
    cnf.at_most_k(d_tail, cap_hw)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    os.unlink(fn)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        def r32(xs): return sum((vals.get(xs[i], 0) << i) for i in range(32))
        hw = sum((r32(W1[i]) ^ r32(W2[i])).bit_count() for i in range(16, last_nz + 1))
        nz = [(i, hex(r32(W1[i]) ^ r32(W2[i])), hex((r32(W2[i]) - r32(W1[i])) & 0xFFFFFFFF))
              for i in range(16, last_nz + 1) if r32(W1[i]) != r32(W2[i])]
        return f"  [SAT   {dt:5.2f}s] {label:26s} cap={cap_hw:2d} => mod_xor_hw={hw:2d} | {nz}"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] {label:26s} cap={cap_hw:2d}"

if __name__ == "__main__":
    print("=== WAVE 2D: TRUE 32-BIT SIGNED-MODULAR CARRY MESSAGE-SCHEDULE SAT SEARCH ON SHA-256-r38 / r39 / r40 ===", flush=True)
    jobs = [
        ("r38_cal 12z W7..25",  7, 25, 37, 4, 20),
        ("r38_cal 12z W7..25",  7, 25, 37, 5, 20),
        ("r39_12z_sh+1 W7..26", 7, 26, 38, 5, 25),
        ("r39_12z_sh+1 W7..26", 7, 26, 38, 6, 25),
        ("r39_12z_sh+1 W7..26", 7, 26, 38, 7, 25),
        ("r39_13z W6..25",      6, 25, 38, 6, 25),
        ("r39_13z W6..25",      6, 25, 38, 10, 25),
        ("r40_12z W8..27",      8, 27, 39, 8, 25),
        ("r40_12z W9..27",      9, 27, 39, 8, 25),
    ]
    with ProcessPoolExecutor(max_workers=9) as ex:
        for r in ex.map(solve_mod_ms, jobs): print(r, flush=True)
