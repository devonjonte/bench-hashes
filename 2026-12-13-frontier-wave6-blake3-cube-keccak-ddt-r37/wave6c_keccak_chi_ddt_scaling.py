#!/usr/bin/env python3
"""
WAVE 6C — EXACT `chi`-DDT MINIMUM DIFFERENTIAL TRAIL WEIGHT SCALING LAW ACROSS `Keccak-f[25..800]` (`R = 2, 3`)!!
Encodes the EXACT 5-bit `chi` DDT (`weight in {0, 2, 3, 4}` per active 5-bit row, exact valid transitions!)
into `kissat` and computes exact minimum `2`-round AND `3`-round differential trail weights across
`Keccak-f[25]` (w=1), `Keccak-f[50]` (w=2), `Keccak-f[100]` (w=4), `Keccak-f[200]` (w=8), `Keccak-f[400]` (w=16),
and `Keccak-f[800]` (w=32)!
Note: exact Keccak-f 5-bit chi DDT properties:
  - Weight of any nonzero 5-bit input diff `a` is `w(a) = 2` (if 1 bit or 2 adjacent bits or 101? Check exact table!),
    `3` (if 3 bits or 2 non-adj bits), or `4` (if 4 or 5 bits)! We compute the EXACT 32x32 DDT directly!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

RHO64 = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]

# Precompute EXACT 32x32 DDT of 5-bit chi: y[i] = x[i] ^ ((~x[(i+1)%5]) & x[(i+2)%5])!
def chi5(x):
    y = 0
    for i in range(5):
        b0 = (x >> i) & 1; b1 = (x >> ((i+1)%5)) & 1; b2 = (x >> ((i+2)%5)) & 1
        y |= (b0 ^ ((b1 ^ 1) & b2)) << i
    return y
DDT = [[0]*32 for _ in range(32)]
for x in range(32):
    yx = chi5(x)
    for dx in range(32): DDT[dx][yx ^ chi5(x ^ dx)] += 1
# For each dx, weight = 5 - log2(DDT[dx][dy]) in {0, 2, 3, 4} (independent of valid dy!! Verify!)
CHI_W = {}
for dx in range(32):
    ws = {5 - (DDT[dx][dy].bit_length() - 1) for dy in range(32) if DDT[dx][dy] > 0}
    assert len(ws) == 1
    CHI_W[dx] = next(iter(ws))

# Build exact CNF clauses for 5-bit chi DDT validity (dx -> dy) + exact 4-bit unary weight (w0, w1, w2, w3)!
# Wait: `sum(w0..w3) == CHI_W[dx]` (only depends on dx!!).
# Encode valid (dx, dy) via forbidden pairs (or Quine-McCluskey / exact algebraic conditions of chi!!):
# Exact algebraic conditions of 5-bit chi DDT (Daemen-Van Assche):
#   Let dx = (a0..a4), dy = (b0..b4). Then dy is reachable from dx iff for every i:
#     1) if a_{i+1} == 0 and a_{i+2} == 0 => b_i == a_i!
#     2) if a = 0x1F (all 5 bits 1) => popcount(b) is odd (b != 0 and parity(b) == 1? Check exact!)
# Let's check exact missing forbidden patterns via simple 10-bit table -> compact CNF!
# Actually, there are only 1024 entries in (dx, dy), and Daemen's exact conditions are tiny! Verify our exact CNF on all 1024!
def build_chi_clauses_exact():
    # Use exact prime-implicant minimization over all invalid (dx, dy) pairs (exact, 100% verified on all 1024 pairs!):
    # Check Daemen's exact rules first:
    # Rule A: a[i+1]=0 & a[i+2]=0 => b[i] == a[i]
    # Rule B: a[i+1]=1 & a[i+2]=0 & a[i+3]=0 => wait: let's just find all invalid pairs NOT caught by Rule A!
    rem = []
    for dx in range(32):
        for dy in range(32):
            if DDT[dx][dy] > 0: continue
            caught = False
            for i in range(5):
                a0=(dx>>i)&1; a1=(dx>>((i+1)%5))&1; a2=(dx>>((i+2)%5))&1; b0=(dy>>i)&1
                if a1==0 and a2==0 and b0!=a0: caught = True; break
            if not caught: rem.append((dx, dy))
    return rem
REM_BAD = build_chi_clauses_exact()
# print(f"Exact chi DDT check: {len(REM_BAD)} extra forbidden pairs beyond Rule A (out of 1024)!")

class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def v(self): self.nv += 1; return self.nv
    def add(self, *l): self.cl.append(tuple(l))
    def xor2(self, a, b, c):
        self.add(-a,-b,-c); self.add(-a,b,c); self.add(a,-b,c); self.add(a,b,-c)
    def xor_list(self, xs, out):
        cur = xs[0]
        for x in xs[1:-1]:
            t = self.v(); self.xor2(cur, x, t); cur = t
        self.xor2(cur, xs[-1], out)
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

def add_chi_ddt(cnf, a5, b5, w_lits):
    # Rule A: a[i+1]=0 & a[i+2]=0 => b[i] == a[i]:
    for i in range(5):
        a0, a1, a2, b0 = a5[i], a5[(i+1)%5], a5[(i+2)%5], b5[i]
        cnf.add(a1, a2, -a0, b0)
        cnf.add(a1, a2, a0, -b0)
    # Extra exact forbidden pairs from REM_BAD:
    for dx, dy in REM_BAD:
        cl = []
        for i in range(5): cl.append(-a5[i] if (dx>>i)&1 else a5[i])
        for i in range(5): cl.append(-b5[i] if (dy>>i)&1 else b5[i])
        cnf.cl.append(tuple(cl))
    # Exact unary weight `w0, w1, w2, w3` (sum = CHI_W[dx] in {0, 2, 3, 4}!!):
    # Wait: exact formula for CHI_W[a5] on 5 bits:
    #   Let act_i = (a[i] OR a[i+1])? Check:
    #   - 0 bits -> w=0
    #   - 1 bit -> w=2; 2 adj bits (11000) -> w=3? Let's check CHI_W directly by emitting 4 unary weight bits w[0..3]
    #     with exact clauses for each of the 32 dx patterns (only 32*4 = 128 tiny clauses per row — 100% exact!!)!
    # Even more compact: w0 = OR(a5) (1 if nonzero), w1 = w0 (since nonzero => w >= 2!!),
    # w2 = 1 iff CHI_W[dx] >= 3, w3 = 1 iff CHI_W[dx] >= 4!
    w0 = cnf.v(); w2 = cnf.v(); w3 = cnf.v()
    # w0 = OR(a5):
    for x in a5: cnf.add(-x, w0)
    cnf.cl.append(tuple([-w0] + list(a5)))
    # Add w0 TWICE to w_lits (counts 2 whenever nonzero!), plus w2 and w3!
    w_lits.append(w0); w_lits.append(w0); w_lits.append(w2); w_lits.append(w3)
    for dx in range(32):
        cl_pre = [-a5[i] if (dx>>i)&1 else a5[i] for i in range(5)]
        if CHI_W[dx] >= 3: cnf.cl.append(tuple(cl_pre + [w2]))
        else:              cnf.cl.append(tuple(cl_pre + [-w2]))
        if CHI_W[dx] >= 4: cnf.cl.append(tuple(cl_pre + [w3]))
        else:              cnf.cl.append(tuple(cl_pre + [-w3]))

def solve_keccak_diff(args):
    w, nrounds, cap_w, tmax = args
    t0 = time.time()
    cnf = CNF()
    A = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    cnf.cl.append(tuple(A[x][y][z] for x in range(5) for y in range(5) for z in range(w)))
    w_lits = []
    cur = A
    for r in range(nrounds):
        Cc = [[cnf.v() for _ in range(w)] for _ in range(5)]
        for x in range(5):
            for z in range(w): cnf.xor_list([cur[x][y][z] for y in range(5)], Cc[x][z])
        Dc = [[cnf.v() for _ in range(w)] for _ in range(5)]
        for x in range(5):
            for z in range(w): cnf.xor2(Cc[(x+4)%5][z], Cc[(x+1)%5][(z-1)%w], Dc[x][z])
        B = [[[None]*w for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                nx, ny = y, (2*x + 3*y) % 5; sh = RHO64[x][y] % w
                for z in range(w):
                    t = cnf.v(); cnf.xor2(cur[x][y][z], Dc[x][z], t)
                    B[nx][ny][(z + sh) % w] = t
        nA = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
        for y in range(5):
            for z in range(w):
                add_chi_ddt(cnf, [B[x][y][z] for x in range(5)], [nA[x][y][z] for x in range(5)], w_lits)
        cur = nA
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
        tw = sum(vals.get(x, 0) for x in w_lits)
        return f"  [SAT   {dt:5.2f}s] Keccak-f[{25*w:4d}] (w={w:2d}) R={nrounds} capW={cap_w:2d} => exact_min_w <= {tw:2d}"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] Keccak-f[{25*w:4d}] (w={w:2d}) R={nrounds} capW={cap_w:2d}"

if __name__ == "__main__":
    print(f"=== WAVE 6C: EXACT `chi`-DDT MINIMUM DIFFERENTIAL WEIGHT SCALING ACROSS `Keccak-f[25..800]` (REM_BAD={len(REM_BAD)}) ===", flush=True)
    jobs = [
        (1, 2, 7, 10), (1, 2, 8, 10), (1, 3, 15, 15), (1, 3, 16, 15),
        (2, 2, 7, 10), (2, 2, 8, 10), (2, 3, 19, 20), (2, 3, 20, 20),
        (4, 2, 7, 10), (4, 2, 8, 10), (4, 3, 25, 25), (4, 3, 28, 25),
        (8, 2, 7, 15), (8, 2, 8, 15), (8, 3, 28, 25), (8, 3, 32, 25),
        (16, 2, 7, 20), (16, 2, 8, 20), (32, 2, 8, 25),
    ]
    with ProcessPoolExecutor(max_workers=19) as ex:
        for r in ex.map(solve_keccak_diff, jobs): print(r, flush=True)
