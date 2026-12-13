#!/usr/bin/env python3
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

SIGMA = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]
G_COL  = [(0,4,8,12), (1,5,9,13), (2,6,10,14), (3,7,11,15)]
G_DIAG = [(0,5,10,15), (1,6,11,12), (2,7,8,13), (3,4,9,14)]

def msg_sched(r):
    p = list(range(16))
    for _ in range(r): p = [p[SIGMA[i]] for i in range(16)]
    return p

class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def v(self): self.nv += 1; return self.nv
    def v32(self): return [self.v() for _ in range(32)]
    def add(self, *l): self.cl.append(tuple(l))
    def fix(self, x, val): self.add(x if val else -x)
    def fix32(self, xs, val):
        for i in range(32): self.fix(xs[i], (val >> i) & 1)
    def eq32(self, a, b):
        for i in range(32): self.add(-a[i], b[i]); self.add(a[i], -b[i])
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

def apply_half_round(cnf, cur, m, ms, is_diag, w_lits, has_msg=True):
    gpos = G_DIAG if is_diag else G_COL
    off = 8 if is_diag else 0
    for k, (ia, ib, ic, id_) in enumerate(gpos):
        a, b, c, d = cur[ia], cur[ib], cur[ic], cur[id_]
        if has_msg:
            mx, my = m[ms[off + 2*k]], m[ms[off + 2*k + 1]]
            t1 = cnf.v32(); cnf.xdp_add(a, b, t1, w_lits)
            a1 = cnf.v32(); cnf.xdp_add(t1, mx, a1, w_lits)
        else:
            a1 = cnf.v32(); cnf.xdp_add(a, b, a1, w_lits)
        d1 = cnf.ror32(cnf.xor32(d, a1), 16)
        c1 = cnf.v32(); cnf.xdp_add(c, d1, c1, w_lits)
        b1 = cnf.ror32(cnf.xor32(b, c1), 12)
        if has_msg:
            t2 = cnf.v32(); cnf.xdp_add(a1, b1, t2, w_lits)
            a2 = cnf.v32(); cnf.xdp_add(t2, my, a2, w_lits)
        else:
            a2 = cnf.v32(); cnf.xdp_add(a1, b1, a2, w_lits)
        d2 = cnf.ror32(cnf.xor32(d1, a2), 8)
        c2 = cnf.v32(); cnf.xdp_add(c1, d2, c2, w_lits)
        b2 = cnf.ror32(cnf.xor32(b1, c2), 7)
        cur[ia], cur[ib], cur[ic], cur[id_] = a2, b2, c2, d2

def solve_half(args):
    label, mode, cap_w, tmax = args
    t0 = time.time()
    cnf = CNF()
    v = [cnf.v32() for _ in range(16)]
    m = [cnf.v32() for _ in range(16)]
    w_lits = []
    cur = [list(x) for x in v]
    if mode == "perm_1p5r":
        cnf.cl.append(tuple(b for w in v for b in w))
        apply_half_round(cnf, cur, m, msg_sched(0), False, w_lits, has_msg=False)
        apply_half_round(cnf, cur, m, msg_sched(0), True,  w_lits, has_msg=False)
        apply_half_round(cnf, cur, m, msg_sched(1), False, w_lits, has_msg=False)
    elif mode == "perm_2r":
        cnf.cl.append(tuple(b for w in v for b in w))
        for r in range(2):
            apply_half_round(cnf, cur, m, msg_sched(r), False, w_lits, has_msg=False)
            apply_half_round(cnf, cur, m, msg_sched(r), True,  w_lits, has_msg=False)
    elif mode == "e0_1blk_same_len_1p5r":
        for i in range(16): cnf.fix32(v[i], 0)
        cnf.cl.append(tuple(b for w in m for b in w))
        apply_half_round(cnf, cur, m, msg_sched(0), False, w_lits, has_msg=True)
        apply_half_round(cnf, cur, m, msg_sched(0), True,  w_lits, has_msg=True)
        apply_half_round(cnf, cur, m, msg_sched(1), False, w_lits, has_msg=True)
    elif mode == "e1_perm_ff_1p5r":
        cnf.cl.append(tuple(b for w in v for b in w))
        apply_half_round(cnf, cur, m, msg_sched(1), True,  w_lits, has_msg=False)
        apply_half_round(cnf, cur, m, msg_sched(2), False, w_lits, has_msg=False)
        apply_half_round(cnf, cur, m, msg_sched(2), True,  w_lits, has_msg=False)
        for i in range(8): cnf.eq32(cur[i], cur[i+8])

    cnf.at_most_k(w_lits, cap_w)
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
        tw = sum(vals.get(x, 0) for x in w_lits)
        ihw = sum(r32(v[i]).bit_count() for i in range(16))
        ohw = sum(r32(cur[i]).bit_count() for i in range(16))
        am = [(i, hex(r32(m[i]))) for i in range(16) if r32(m[i])]
        return f"  [SAT   {dt:5.2f}s] {label:26s} capW={cap_w:2d} => xdp_w={tw:2d} | in_hw={ihw:3d}, out_hw={ohw:3d}, Δm={am[:4]}"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] {label:26s} capW={cap_w:2d}"

if __name__ == "__main__":
    print("=== WAVE 2C: BLAKE3-r3 EXACT 1.5-ROUND BOOMERANG (`E_0` + `E_1`) & 2-ROUND PERMUTATION `xdp^+` BOUNDS ===", flush=True)
    jobs = (
        [("perm_1p5r (Δm=0)", "perm_1p5r", c, 20) for c in (0, 2, 4, 6, 8, 12)] +
        [("perm_2r   (Δm=0)", "perm_2r",   c, 25) for c in (8, 12, 16, 20)] +
        [("e0_1blk_same_len_1p5r", "e0_1blk_same_len_1p5r", c, 20) for c in (0, 4, 8, 12)] +
        [("e1_perm_ff_1p5r (Δm=0)", "e1_perm_ff_1p5r", c, 20) for c in (8, 12, 16, 20)]
    )
    with ProcessPoolExecutor(max_workers=18) as ex:
        for r in ex.map(solve_half, jobs): print(r, flush=True)
