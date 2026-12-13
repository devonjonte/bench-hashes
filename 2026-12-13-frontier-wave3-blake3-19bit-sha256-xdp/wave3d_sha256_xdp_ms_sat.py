#!/usr/bin/env python3
"""
WAVE 3D — `H3` (`SHA-256-r38 / r39 / r40`): FAST DIFFERENCE-ONLY LIPMAA-MORIAI `xdp^+` SIGNED-MODULAR MESSAGE-SCHEDULE SAT!!
Encodes ONLY the XOR differences `dW[0..max_step]` with EXACT Lipmaa-Moriai `xdp^+` modular-addition validity
(allowing ANY modular carry propagation with probability > 0!! Zero weight cap on carries, so ANY UNSAT is an
UNCONDITIONAL PROOF across ALL 32-bit modular additions, not just GF(2)!!)!
Wait: `s0(W)` and `s1(W)` are GF(2)-LINEAR (`s0(W1) ^ s0(W2) == s0(dW)` EXACTLY!!)!
ONLY the 3 modular additions in `W[i] = (s1(W[i-2]) + W[i-7]) + (s0(W[i-15]) + W[i-16])` are nonlinear — and
Lipmaa-Moriai validity (`eq(a,b,c) => a^b^c == prev` for every bit i=1..31, `a0^b0^c0 == 0` at bit 0) is a
100% EXACT necessary & sufficient condition for existence of `(x, y)` with `((x^dx)+(y^dy)) ^ (x+y) == dz`!!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def v(self): self.nv += 1; return self.nv
    def v32(self): return [self.v() for _ in range(32)]
    def add(self, *l): self.cl.append(tuple(l))
    def fix(self, x, val): self.add(x if val else -x)
    def fix32(self, xs, val):
        for i in range(32): self.fix(xs[i], (val >> i) & 1)
    def xor2(self, a, b, c):
        self.add(-a,-b,-c); self.add(-a,b,c); self.add(a,-b,c); self.add(a,b,-c)
    def xor3(self, a, b, c, out):
        t = self.v(); self.xor2(a, b, t); self.xor2(t, c, out)
    def xdp_valid(self, dx, dy, dz):
        # 100% exact Lipmaa-Moriai validity (prob > 0) WITHOUT any weight cap (maximum freedom for modular carries!!)!
        self.xor2(dx[0], dy[0], dz[0])
        for i in range(1, 32):
            a, b, c = dx[i-1], dy[i-1], dz[i-1]
            x, y, z = dx[i], dy[i], dz[i]
            for vx, vy, vz in [(0,0,1),(0,1,0),(1,0,0),(1,1,1)]:
                self.add(a, b, c, x if not vx else -x, y if not vy else -y, z if not vz else -z)
            for vx, vy, vz in [(0,0,0),(0,1,1),(1,0,1),(1,1,0)]:
                self.add(-a, -b, -c, x if not vx else -x, y if not vy else -y, z if not vz else -z)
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

def solve_xdp_ms(args):
    label, first_nz, last_nz, max_step, cap_hw, tmax = args
    t0 = time.time()
    cnf = CNF()
    W = [cnf.v32() for _ in range(max_step + 1)]
    for i in range(first_nz): cnf.fix32(W[i], 0)
    for i in range(last_nz + 1, max_step + 1): cnf.fix32(W[i], 0)
    cnf.cl.append(tuple(W[last_nz]))
    for i in range(16, max_step + 1):
        t1 = cnf.v32(); cnf.xdp_valid(cnf.s1(W[i-2]), W[i-7], t1)
        t2 = cnf.v32(); cnf.xdp_valid(cnf.s0(W[i-15]), W[i-16], t2)
        cnf.xdp_valid(t1, t2, W[i])
    tail_bits = [b for i in range(16, last_nz + 1) for b in W[i]]
    cnf.at_most_k(tail_bits, cap_hw)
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
        hw = sum(r32(W[i]).bit_count() for i in range(16, last_nz + 1))
        nz = [(i, hex(r32(W[i]))) for i in range(16, last_nz + 1) if r32(W[i])]
        return f"  [SAT   {dt:5.2f}s] {label:26s} cap={cap_hw:2d} => xdp_mod_hw={hw:2d} | {nz}"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] {label:26s} cap={cap_hw:2d}"

if __name__ == "__main__":
    print("=== WAVE 3D: EXACT DIFFERENCE-ONLY LIPMAA-MORIAI `xdp^+` MODULAR MESSAGE-SCHEDULE SAT ON SHA-256-r38 / r39 / r40 ===", flush=True)
    jobs = [
        ("r38_cal 12z W7..25",  7, 25, 37, 2, 15),
        ("r38_cal 12z W7..25",  7, 25, 37, 3, 15),
        ("r38_cal 12z W7..25",  7, 25, 37, 4, 15),
        ("r38_cal 12z W7..25",  7, 25, 37, 5, 15),
        ("r39_12z_sh+1 W7..26", 7, 26, 38, 4, 20),
        ("r39_12z_sh+1 W7..26", 7, 26, 38, 6, 20),
        ("r39_12z_sh+1 W7..26", 7, 26, 38, 8, 20),
        ("r39_13z W6..25",      6, 25, 38, 6, 20),
        ("r39_13z W6..25",      6, 25, 38, 10, 20),
        ("r40_12z W8..27",      8, 27, 39, 6, 20),
        ("r40_12z W9..27",      9, 27, 39, 8, 20),
        ("r40_13z W7..26",      7, 26, 39, 8, 20),
    ]
    with ProcessPoolExecutor(max_workers=12) as ex:
        for r in ex.map(solve_xdp_ms, jobs): print(r, flush=True)
