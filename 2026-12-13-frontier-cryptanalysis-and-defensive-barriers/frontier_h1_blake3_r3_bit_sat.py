#!/usr/bin/env python3
import subprocess, tempfile, os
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
    def xor32(self, a, b):
        c = self.v32()
        for i in range(32): self.xor2(a[i], b[i], c[i])
        return c
    def ror32(self, a, n): return [a[(i + n) & 31] for i in range(32)]
    def xdp_add(self, dx, dy, dz, w_lits):
        self.xor2(dx[0], dy[0], dz[0])
        for i in range(1, 32):
            a, b, c = dx[i-1], dy[i-1], dz[i-1]
            w = self.v(); w_lits.append(w)
            self.add(a, b, c, -w); self.add(-a, -b, -c, -w)
            for va, vb, vc in [(0,0,1),(0,1,0),(0,1,1),(1,0,0),(1,0,1),(1,1,0)]:
                self.add(a if not va else -a, b if not vb else -b, c if not vc else -c, w)
            x, y, z = dx[i], dy[i], dz[i]
            for vx, vy, vz in [(0,0,1),(0,1,0),(1,0,0),(1,1,1)]:
                self.add(a, b, c, x if not vx else -x, y if not vy else -y, z if not vz else -z)
            for vx, vy, vz in [(0,0,0),(0,1,1),(1,0,1),(1,1,0)]:
                self.add(-a, -b, -c, x if not vx else -x, y if not vy else -y, z if not vz else -z)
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

def solve_single_g(args):
    label, mode, cap_w = args
    cnf = CNF()
    a, b, c, d, mx, my = [cnf.v32() for _ in range(6)]
    w_lits = []
    t1 = cnf.v32(); cnf.xdp_add(a, b, t1, w_lits)
    a1 = cnf.v32(); cnf.xdp_add(t1, mx, a1, w_lits)
    d1 = cnf.ror32(cnf.xor32(d, a1), 16)
    c1 = cnf.v32(); cnf.xdp_add(c, d1, c1, w_lits)
    b1 = cnf.ror32(cnf.xor32(b, c1), 12)
    t2 = cnf.v32(); cnf.xdp_add(a1, b1, t2, w_lits)
    a2 = cnf.v32(); cnf.xdp_add(t2, my, a2, w_lits)
    d2 = cnf.ror32(cnf.xor32(d1, a2), 8)
    c2 = cnf.v32(); cnf.xdp_add(c1, d2, c2, w_lits)
    b2 = cnf.ror32(cnf.xor32(b1, c2), 7)

    if mode == "no_msg_nonzero":
        cnf.fix32(mx, 0); cnf.fix32(my, 0); cnf.cl.append(tuple(a + b + c + d))
    elif mode == "no_msg_2in_to_1out":
        cnf.fix32(mx, 0); cnf.fix32(my, 0); cnf.cl.append(tuple(a + b + c + d))
        cnf.at_most_k(a2 + b2 + c2 + d2, 2)
    elif mode == "cancel_to_zero_out":
        cnf.cl.append(tuple(a + b + c + d + mx + my))
        cnf.fix32(a2, 0); cnf.fix32(b2, 0); cnf.fix32(c2, 0); cnf.fix32(d2, 0)
    elif mode == "zero_in_to_zero_out_msg":
        cnf.fix32(a,0); cnf.fix32(b,0); cnf.fix32(c,0); cnf.fix32(d,0)
        cnf.cl.append(tuple(mx + my))
        cnf.fix32(a2,0); cnf.fix32(b2,0); cnf.fix32(c2,0); cnf.fix32(d2,0)
    elif mode == "no_msg_min_w_plus_out":
        cnf.fix32(mx, 0); cnf.fix32(my, 0); cnf.cl.append(tuple(a + b + c + d))
        cnf.at_most_k(w_lits + a2 + b2 + c2 + d2, cap_w); cap_w = None

    if cap_w is not None: cnf.at_most_k(w_lits, cap_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=10", fn], capture_output=True, text=True)
    os.unlink(fn)
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        def r32(xs): return sum((vals.get(xs[i], 0) << i) for i in range(32))
        w = sum(vals.get(x, 0) for x in w_lits)
        ohw = sum(r32(x).bit_count() for x in (a2,b2,c2,d2)); ihw = sum(r32(x).bit_count() for x in (a,b,c,d))
        return f"  [SAT  ] {label:28s} => xdp_w={w:2d}, in_hw={ihw:2d}, out_hw={ohw:2d} | in=({r32(a):08x},{r32(b):08x},{r32(c):08x},{r32(d):08x}) m=({r32(mx):08x},{r32(my):08x}) out=({r32(a2):08x},{r32(b2):08x},{r32(c2):08x},{r32(d2):08x})"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO':5s}] {label:28s}"

if __name__ == "__main__":
    print("=== FRONTIER H1: EXACT BIT-LEVEL ARX `xdp^+` LOWER BOUNDS ON SINGLE BLAKE3 `G` FUNCTION ===", flush=True)
    jobs = [
        ("no_msg w<=0", "no_msg_nonzero", 0), ("no_msg w<=1", "no_msg_nonzero", 1),
        ("no_msg out_hw<=2 w<=3", "no_msg_2in_to_1out", 3), ("no_msg out_hw<=2 w<=5", "no_msg_2in_to_1out", 5),
        ("no_msg out_hw<=2 w<=6", "no_msg_2in_to_1out", 6), ("no_msg w+out_hw<=4", "no_msg_min_w_plus_out", 4),
        ("no_msg w+out_hw<=5", "no_msg_min_w_plus_out", 5), ("no_msg w+out_hw<=6", "no_msg_min_w_plus_out", 6),
        ("cancel->0 w<=0", "cancel_to_zero_out", 0), ("cancel->0 w<=2", "cancel_to_zero_out", 2),
        ("cancel->0 w<=4", "cancel_to_zero_out", 4), ("zero_in->zero_out (Δm!=0)", "zero_in_to_zero_out_msg", 100),
    ]
    with ProcessPoolExecutor(max_workers=12) as ex:
        for r in ex.map(solve_single_g, jobs): print(r, flush=True)
