#!/usr/bin/env python3
"""
WAVE 3D-2 — EXACT PROBABILITY-WEIGHTED (`ms_xdp_w`) SIGNED-MODULAR MESSAGE-SCHEDULE FRONTIER ON `SHA-256-r38 / r39 / r40`!!
Wave 3D just shocked us by proving that signed-modular carries SHATTER GF(2)'s `UNSAT <= 20` bound on `SHA-256-r39`
13-zero (`W[0..5] = 0, W[26..38] = 0`) all the way down to **`hw = 6`** (`W16, W24, W25` only!!)!
NOW WE MEASURE TWO CRITICAL THINGS IN PARALLEL:
  1) Exact `ms_xdp_w` (total Lipmaa-Moriai probability cost of ALL modular additions in `W[16..38]`!) of:
       - `r38` 12-zero (`W7..25`),
       - `r39` 13-zero (`W6..25`) — DOES `r39` 13-ZERO ACTUALLY HAVE A LOW-CARRY-COST (`ms_xdp_w <= 20`) MESSAGE SCHEDULE,
         OR DOES CARRY-CANCELLATION COST `>= 40` BITS?!
       - `r39` 12-zero shifted `+1` (`W7..26`)!
  2) Exact minimum modular-carry `hw` on `SHA-256-r40` (`12z W8..27`, `12z W9..27`, `13z W7..26`) up to `cap_hw = 10, 12, 16, 20`!!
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
    def xdp_add(self, dx, dy, dz, w_lits=None):
        self.xor2(dx[0], dy[0], dz[0])
        for i in range(1, 32):
            a, b, c = dx[i-1], dy[i-1], dz[i-1]
            if w_lits is not None:
                w = self.v(); w_lits.append(w)
                self.add(a, b, c, -w); self.add(-a, -b, -c, -w)
                for va, vb, vc in [(0,0,1),(0,1,0),(0,1,1),(1,0,0),(1,0,1),(1,1,0)]:
                    self.add(a if not va else -a, b if not vb else -b, c if not vc else -c, w)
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

def solve_job(args):
    label, first_nz, last_nz, max_step, cap_hw, cap_xdpw, tmax = args
    t0 = time.time()
    cnf = CNF()
    W = [cnf.v32() for _ in range(max_step + 1)]
    for i in range(first_nz): cnf.fix32(W[i], 0)
    for i in range(last_nz + 1, max_step + 1): cnf.fix32(W[i], 0)
    cnf.cl.append(tuple(W[last_nz]))
    w_lits = [] if cap_xdpw is not None else None
    for i in range(16, max_step + 1):
        # Count xdp weight ONLY for steps `i >= 16` where W[i-16..i-2] are active in Step 2/3 (or all i>=16)!
        wl = w_lits if (w_lits is not None and i >= 17) else None # W[16] is deterministic from W[0..15] if free, still count i>=17!
        t1 = cnf.v32(); cnf.xdp_add(cnf.s1(W[i-2]), W[i-7], t1, wl)
        t2 = cnf.v32(); cnf.xdp_add(cnf.s0(W[i-15]), W[i-16], t2, wl)
        cnf.xdp_add(t1, t2, W[i], wl)
    tail_bits = [b for i in range(16, last_nz + 1) for b in W[i]]
    if cap_hw is not None: cnf.at_most_k(tail_bits, cap_hw)
    if cap_xdpw is not None: cnf.at_most_k(w_lits, cap_xdpw)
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
        xw = sum(vals.get(x, 0) for x in w_lits) if w_lits is not None else -1
        nz = [(i, hex(r32(W[i]))) for i in range(16, last_nz + 1) if r32(W[i])]
        return f"  [SAT   {dt:5.2f}s] {label:26s} hw<={str(cap_hw):4s} xdpW<={str(cap_xdpw):4s} => hw={hw:2d}, ms_xdpW={xw:3d} | {nz}"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] {label:26s} hw<={str(cap_hw):4s} xdpW<={str(cap_xdpw):4s}"

if __name__ == "__main__":
    print("=== WAVE 3D-2: EXACT WEIGHTED MODULAR `xdp^+` FRONTIER ON SHA-256-r38 / r39 / r40 ===", flush=True)
    jobs = [
        # 1) Measure exact modular `hw` cutoff on r40!
        ("r40_12z W8..27",  8, 27, 39, 10, None, 25),
        ("r40_12z W8..27",  8, 27, 39, 14, None, 25),
        ("r40_12z W8..27",  8, 27, 39, 18, None, 25),
        ("r40_12z W9..27",  9, 27, 39, 12, None, 25),
        ("r40_13z W7..26",  7, 26, 39, 12, None, 25),
        ("r40_13z W7..26",  7, 26, 39, 16, None, 25),
        # 2) Measure exact carry-probability cost `ms_xdpW` (steps 17..end) of r38 12z vs r39 13z vs r39 12z_sh+1!
        ("r38_cal 12z W7..25",  7, 25, 37, 8, 12, 20),
        ("r38_cal 12z W7..25",  7, 25, 37, 8, 20, 20),
        ("r39_13z W6..25",      6, 25, 38, 10, 20, 25),
        ("r39_13z W6..25",      6, 25, 38, 10, 35, 25),
        ("r39_13z W6..25",      6, 25, 38, 10, 50, 25),
        ("r39_12z_sh+1 W7..26", 7, 26, 38, 10, 20, 25),
        ("r39_12z_sh+1 W7..26", 7, 26, 38, 10, 35, 25),
    ]
    with ProcessPoolExecutor(max_workers=13) as ex:
        for r in ex.map(solve_job, jobs): print(r, flush=True)
