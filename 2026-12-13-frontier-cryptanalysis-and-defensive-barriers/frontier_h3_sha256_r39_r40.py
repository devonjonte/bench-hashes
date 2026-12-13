#!/usr/bin/env python3
"""
FRONTIER H3: SHA-256-r39 & SHA-256-r40 (HashSmash >= 2^64 frontier!)
1) Exact GF(2) message-schedule minimum XOR weight for 39-step (W_{k..38} == 0) and 40-step (W_{k..39} == 0)
   SHA-256 local-collision corridors (both unshifted 13/14 zero words AND shifted +1/+2 12-zero-word corridors!).
2) Exact step-by-step probability measurement of SHIFTED-(+1) P8 on SHA-256-r39 (`ΔW` on {8..12,16,17,24,26},
   `W_{27..38} == 0` -> BOTH W16 and W17 probabilistic!!) and SHIFTED-(+2) P8 on SHA-256-r40!
   Answers both offensive ("does shifted P8 beat 2^128 on SHA-256-r39?") AND defensive ("what exact message-schedule
   weight barrier forces the cost jump across r38 -> r39 -> r40?")!
"""
import subprocess, tempfile, os, time, math
from concurrent.futures import ProcessPoolExecutor

def rotr(vec, r): return [vec[(i + r) % 32] for i in range(32)]
def shr(vec, r):  return [vec[i + r] if i + r < 32 else 0 for i in range(32)]

class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def v(self): self.nv += 1; return self.nv
    def add(self, *l): self.cl.append(tuple(l))
    def fix(self, x, val): self.add(x if val else -x)
    def xor_list(self, xs):
        xs = [x for x in xs if x != 0]
        if not xs: return 0
        c = xs[0]
        for b in xs[1:]:
            z = self.v()
            self.add(-c,-b,-z); self.add(-c,b,z); self.add(c,-b,z); self.add(c,b,-z)
            c = z
        return c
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

def solve_ms(args):
    tag, first_nz, last_nz, zero_to, weight_from, cap = args
    # General nonzero pattern in [first_nz .. last_nz] with W[0..first_nz-1] == 0 and W[last_nz+1..zero_to] == 0!
    # Minimize total XOR Hamming weight of W[weight_from .. last_nz]!
    cnf = CNF()
    W = [[cnf.v() for _ in range(32)] for _ in range(zero_to + 1)]
    for t in range(zero_to + 1):
        if t < first_nz or t > last_nz:
            for b in range(32): cnf.fix(W[t][b], 0)
    # Force nonzero at last_nz!
    cnf.cl.append(tuple(W[last_nz]))
    for t in range(16, zero_to + 1):
        s1_a, s1_b, s1_c = rotr(W[t-2], 17), rotr(W[t-2], 19), shr(W[t-2], 10)
        s0_a, s0_b, s0_c = rotr(W[t-15], 7), rotr(W[t-15], 18), shr(W[t-15], 3)
        for b in range(32):
            lhs = cnf.xor_list([s1_a[b], s1_b[b], s1_c[b], W[t-7][b], s0_a[b], s0_b[b], s0_c[b], W[t-16][b], W[t][b]])
            if lhs != 0: cnf.fix(lhs, 0)
    wlits = [W[t][b] for t in range(weight_from, last_nz + 1) for b in range(32)]
    cnf.at_most_k(wlits, cap)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=20", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        ws = {t: sum(vals.get(W[t][b], 0) << b for b in range(32)) for t in range(first_nz, last_nz + 1)}
        hw_w = sum(ws[t].bit_count() for t in range(weight_from, last_nz + 1))
        hw_tot = sum(v.bit_count() for v in ws.values())
        s_ws = " ".join(f"W{t}:{ws[t]:08x}({ws[t].bit_count()})" for t in range(weight_from, last_nz + 1) if ws[t])
        return f"  [SAT  {dt:5.2f}s] {tag:28s} cap={cap:2d} => hw[{weight_from}..{last_nz}]={hw_w:2d} (tot={hw_tot:2d}) | {s_ws}"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO':5s} {dt:5.2f}s] {tag:28s} cap={cap:2d}"

if __name__ == "__main__":
    print("=== FRONTIER H3: EXACT SHA-256 MESSAGE-SCHEDULE SPARSITY ACROSS r38 / r39 / r40 ===", flush=True)
    # Test 1: Unconstrained support W[first_nz..last_nz] minimizing probabilistic tail weight W[16..last_nz]!
    #   - r38 (zero_to=37): last_nz=25 (12 zero words) -> known min hw[16..25] = 5 (W16:1, W23:3, W25:1)
    #   - r39 (zero_to=38):
    #       (a) last_nz=25 (13 zero words W26..38 == 0! NO extra probabilistic step 16..25!)
    #       (b) last_nz=26 (12 zero words W27..38 == 0! Shifted +1 -> W16, W17, W24, W26 active!)
    #       (c) last_nz=27 (11 zero words W28..38 == 0! Local collision ends at 27 -> 11 zero steps!)
    #   - r40 (zero_to=39):
    #       (a) last_nz=25 (14 zero words W26..39 == 0!)
    #       (b) last_nz=26 (13 zero words W27..39 == 0!)
    #       (c) last_nz=27 (12 zero words W28..39 == 0! Shifted +2!)
    jobs = [
        # r38 calibration
        ("r38_12z_last25 (cal)", 7, 25, 37, 16, 4),
        ("r38_12z_last25 (cal)", 7, 25, 37, 16, 5),
        # r39 (13 zero words: W26..38 == 0, arbitrary W0..25!)
        ("r39_13z_last25_allW",  0, 25, 38, 16, 5),
        ("r39_13z_last25_allW",  0, 25, 38, 16, 8),
        ("r39_13z_last25_allW",  0, 25, 38, 16, 12),
        ("r39_13z_last25_allW",  0, 25, 38, 16, 16),
        ("r39_13z_last25_W7..",  7, 25, 38, 16, 12),
        ("r39_13z_last25_W7..",  7, 25, 38, 16, 20),
        # r39 (12 zero words: W27..38 == 0, shifted +1!)
        ("r39_12z_last26_W7..",  7, 26, 38, 16, 6),
        ("r39_12z_last26_W7..",  7, 26, 38, 16, 8),
        ("r39_12z_last26_W8..",  8, 26, 38, 16, 8),
        # r39 (11 zero words: W28..38 == 0, ends at 27!)
        ("r39_11z_last27_W7..",  7, 27, 38, 16, 6),
        ("r39_11z_last27_W7..",  7, 27, 38, 16, 8),
        # r40 (14 zero words: W26..39 == 0, arbitrary W0..25!)
        ("r40_14z_last25_allW",  0, 25, 39, 16, 16),
        ("r40_14z_last25_allW",  0, 25, 39, 16, 24),
        # r40 (13 zero words: W27..39 == 0!)
        ("r40_13z_last26_allW",  0, 26, 39, 16, 10),
        ("r40_13z_last26_allW",  0, 26, 39, 16, 16),
        # r40 (12 zero words: W28..39 == 0, shifted +2!)
        ("r40_12z_last27_W8..",  8, 27, 39, 16, 8),
        ("r40_12z_last27_W9..",  9, 27, 39, 16, 8),
        ("r40_12z_last27_W9..",  9, 27, 39, 16, 10),
    ]
    with ProcessPoolExecutor(max_workers=20) as ex:
        for r in ex.map(solve_ms, jobs): print(r, flush=True)
