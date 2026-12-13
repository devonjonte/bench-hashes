#!/usr/bin/env python3
"""
FRONTIER H1 (`BLAKE3-r2` calibration & `BLAKE3-r3` FULL BIT-LEVEL ARX `xdp^+` SAT TRAIL SEARCH / LOWER BOUND!!):
Encodes the EXACT 512-bit state + 512-bit message + Lipmaa-Moriai `xdp^+` differential probability of
FULL 2-round and FULL 3-round BLAKE3 (`G` with rotations 16, 12, 8, 7 and exact `SIGMA` schedule,
feed-forward collision `Δv_i == Δv_{i+8}` for i=0..7) and runs parallel `kissat` sweeps!
Also tests MSB-focused (`Δm` in `{0, 0x80000000}` + general) and `Δm=[8,9]` / `Δm=[15]` / `Δv=[14],Δm=[4,5]`!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

SIGMA = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]
G_POS = [(0,4,8,12), (1,5,9,13), (2,6,10,14), (3,7,11,15),
         (0,5,10,15), (1,6,11,12), (2,7,8,13), (3,4,9,14)]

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

def solve_b3(args):
    label, nrounds, mode, cap_w, tmax = args
    t0 = time.time()
    cnf = CNF()
    v = [cnf.v32() for _ in range(16)]
    m = [cnf.v32() for _ in range(16)]
    if mode == "1blk_same_len":
        for i in range(16): cnf.fix32(v[i], 0)
        cnf.cl.append(tuple(b for w in m for b in w))
    elif mode == "1blk_root":
        for i in range(16):
            if i != 14: cnf.fix32(v[i], 0)
        # blen in 0..64 -> top 25 bits of Δv[14] are 0!
        for b in range(7, 32): cnf.fix(v[14][b], 0)
        cnf.cl.append(tuple([b for w in m for b in w] + v[14][:7]))
    elif mode == "1blk_msb_only_m":
        for i in range(16): cnf.fix32(v[i], 0)
        for i in range(16):
            for b in range(31): cnf.fix(m[i][b], 0) # ONLY bit 31 of each m[i] allowed!
        cnf.cl.append(tuple(m[i][31] for i in range(16)))
    elif mode == "1blk_m8_m9":
        for i in range(16): cnf.fix32(v[i], 0)
        for i in range(16):
            if i not in (8, 9): cnf.fix32(m[i], 0)
        cnf.cl.append(tuple(m[8] + m[9]))
    elif mode == "1blk_m15_only":
        for i in range(16): cnf.fix32(v[i], 0)
        for i in range(15): cnf.fix32(m[i], 0)
        cnf.cl.append(tuple(m[15]))
    elif mode == "freestart_msb":
        for i in range(8, 16): cnf.fix32(v[i], 0)
        for i in range(8):
            for b in range(31): cnf.fix(v[i][b], 0)
        for i in range(16):
            for b in range(31): cnf.fix(m[i][b], 0)
        cnf.cl.append(tuple([v[i][31] for i in range(8)] + [m[i][31] for i in range(16)]))

    w_lits = []
    cur = [list(x) for x in v]
    for r in range(nrounds):
        ms = msg_sched(r)
        for k, (ia, ib, ic, id_) in enumerate(G_POS):
            mx, my = m[ms[2*k]], m[ms[2*k+1]]
            a, b, c, d = cur[ia], cur[ib], cur[ic], cur[id_]
            # Only add `t1 = a + b` & `a1 = t1 + mx` (if mx is fixed 0? Let kissat propagate units!)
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
            cur[ia], cur[ib], cur[ic], cur[id_] = a2, b2, c2, b2 if False else b2
            cur[id_] = d2
    # Wait: BLAKE3 feed-forward collision: `out[i] = cur[i] ^ cur[i+8]` => Δcur[i] == Δcur[i+8] for i=0..7!
    for i in range(8): cnf.eq32(cur[i], cur[i+8])

    # Optimization: remove weight bits on rounds we don't care? No, exact total weight across all rounds!
    # Wait: for 1-block collisions, Round 0 additions can be satisfied deterministically via message freedom?
    # Keep total weight cap `cap_w` first (and also check Round 1+2 weight only in a second mode!).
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
        am = [(i, hex(r32(m[i]))) for i in range(16) if r32(m[i])]
        av = [(i, hex(r32(v[i]))) for i in range(16) if r32(v[i])]
        return f"  [SAT   {dt:5.2f}s] {label:26s} r={nrounds} capW={cap_w:3d} => xdp_w={tw:3d} | Δv={av} Δm={am}"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] {label:26s} r={nrounds} capW={cap_w:3d}"

if __name__ == "__main__":
    print("=== FRONTIER H1: FULL BIT-LEVEL ARX `xdp^+` SAT TRAIL SEARCH / LOWER BOUNDS ON BLAKE3-r2 & BLAKE3-r3 ===", flush=True)
    jobs = [
        ("r2 msb_only_m", 2, "1blk_msb_only_m", 20, 20),
        ("r2 msb_only_m", 2, "1blk_msb_only_m", 40, 20),
        ("r2 m15_only",   2, "1blk_m15_only",   20, 20),
        ("r2 m15_only",   2, "1blk_m15_only",   40, 20),
        ("r2 m8_m9",      2, "1blk_m8_m9",      20, 20),
        ("r2 m8_m9",      2, "1blk_m8_m9",      40, 20),
        ("r3 msb_only_m", 3, "1blk_msb_only_m", 32, 30),
        ("r3 msb_only_m", 3, "1blk_msb_only_m", 64, 30),
        ("r3 m15_only",   3, "1blk_m15_only",   32, 30),
        ("r3 m15_only",   3, "1blk_m15_only",   64, 30),
        ("r3 m8_m9",      3, "1blk_m8_m9",      32, 30),
        ("r3 m8_m9",      3, "1blk_m8_m9",      64, 30),
        ("r3 freestart_msb", 3, "freestart_msb", 32, 30),
        ("r3 freestart_msb", 3, "freestart_msb", 64, 30),
    ]
    with ProcessPoolExecutor(max_workers=14) as ex:
        for r in ex.map(solve_b3, jobs): print(r, flush=True)
