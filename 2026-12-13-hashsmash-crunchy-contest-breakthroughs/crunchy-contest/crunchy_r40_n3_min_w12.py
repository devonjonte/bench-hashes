#!/usr/bin/env python3
"""
15-YEAR-OPEN KECCAK CRUNCHY CRYPTO CONTEST PRIZE: `Keccak[r=40, c=160, n_r=3]` 160-BIT COLLISION!!
Find a 3-round trail on Keccak-f[200] (w=8):
  ΔA_0 (nonzero, ONLY in y=0, i.e., 40-bit rate!)
    --R0(w0)--> ΔA_1 --R1(w1)--> ΔA_2 --R2(w2)--> ΔA_3 (ONLY in y=0, i.e., 160-bit capacity diff == 0!!)
CRITICAL INSIGHT:
  Because `M` (40 free bits in y=0) + multi-block prefix `S_pre` let us solve Round-0 conditions up to `~35` bits
  (or `w0` with `y=0` free bits!), minimize **w1 + w2** (with `w0` unconstrained or `w0 <= 50`) — AND ALSO check
  the exact minimum `w0 + w1 + w2`!!
  Wait: ALSO check **BACKWARD** from `ΔA_3 (y=0 ONLY!)` -> `ΔA_3` is ONLY 40 bits -> even `hw(ΔA_3) = 1`?
  No, `ΔA_3` is after `chi2`, so `ΔB_2` has `y=1..4` ZERO (`ΔB_2` ONLY in `y=0`!!)!
  WAIT A SECOND!! STOP EVERYTHING!!
  If `ΔA_3` has `y=1..4 == 0`, then **`ΔB_2` ALSO HAS `y=1..4 == 0`** (because `chi` acts row-by-row!!)!!
  SO `ΔB_2 = L(ΔA_2)` MUST BE ZERO ON ALL 160 BITS OF `y=1..4`!!
  THAT MEANS `ΔA_2 = L^-1(ΔB_2)` HAS **ONLY `40` LINEAR DIMENSIONS** (THE `40`-DIM SUBSPACE `L^-1(y=0)`) — AND `ΔB_0 = L(ΔA_0)` ALSO HAS ONLY `40` LINEAR DIMENSIONS (`L(y=0)`)!!
  LET'S USE `kissat` TO FIND THE *EXACT* MINIMUM `(w1 + w2)` AND `(w0 + w1 + w2)` ACROSS ALL 3-ROUND `Keccak-f[200]` TRAILS `y=0 -> R0 -> R1 -> R2 -> y=0`!!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

W = 8; N = 200
RHO = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
def chi5(x):
    o = 0
    for i in range(5): o |= (((x>>i)&1) ^ ((~(x>>((i+1)%5))&1) & ((x>>((i+2)%5))&1))) << i
    return o
DDT = [[0]*32 for _ in range(32)]; CHI_W = [0]*32
for d in range(32):
    for x in range(32): DDT[d][chi5(x)^chi5(x^d)] += 1
    for o in range(32):
        if DDT[d][o]: CHI_W[d] = 5 - (DDT[d][o].bit_length() - 1)

# Build exact 3-round differential SAT model for Keccak-f[200] (w=8, 200 bits)!
class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def v(self): self.nv += 1; return self.nv
    def add(self, *l): self.cl.append(tuple(l))
    def fix(self, x, val): self.add(x if val else -x)
    def xor_chain(self, xs):
        c = xs[0]
        for b in xs[1:]:
            z = self.v()
            self.add(-c,-b,-z); self.add(-c,b,z); self.add(c,-b,z); self.add(c,b,-z)
            c = z
        return c
    def linear_L(self, A):
        C = [[self.xor_chain([A[x][y][z] for y in range(5)]) for z in range(W)] for x in range(5)]
        D = [[self.xor_chain([C[(x+4)%5][z], C[(x+1)%5][(z-1)%W]]) for z in range(W)] for x in range(5)]
        B = [[[0]*W for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                r = RHO[x][y] % W
                for z in range(W):
                    B[y][(2*x+3*y)%5][(z+r)%W] = self.xor_chain([A[x][y][z], D[x][z]])
        return B
    def chi_ddt_and_w(self, din5, dout5):
        # Enforce DDT[din][dout] > 0, and return weight bits (w_bits of length 4 summing to CHI_W[din], actually 2..4 -> return 4 bits or exact unary!)
        # Exact unary w[0..3]: w[k]=1 iff CHI_W[din] > k! (So sum(w) == CHI_W[din] EXACTLY!)
        wb = [self.v() for _ in range(4)]
        # Valid (din, dout) pairs via forbidden 10-bit clauses? 1024 entries -> wait: encode via exact 5-bit din -> allowed dout + wb!
        # Even simpler and faster: 32 cases of din -> if din==d then dout in FWD[d] and wb == unary(CHI_W[d])!
        for d in range(32):
            pref = [-din5[i] if ((d>>i)&1) else din5[i] for i in range(5)]
            w = CHI_W[d]
            for k in range(4): self.cl.append(tuple(pref + ([wb[k]] if k < w else [-wb[k]])))
            for o in range(32):
                if DDT[d][o] == 0:
                    self.cl.append(tuple(pref + [-dout5[i] if ((o>>i)&1) else dout5[i] for i in range(5)]))
        return wb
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

def solve_cap(args):
    mode, w12_cap, w0_cap = args
    cnf = CNF()
    A0 = [[[cnf.v() for _ in range(W)] for _ in range(5)] for _ in range(5)]
    # Rate-only input difference: y = 1..4 MUST be 0!
    for x in range(5):
        for y in range(1, 5):
            for z in range(W): cnf.fix(A0[x][y][z], 0)
    # Nonzero A0 (and break 8-fold z-rotation symmetry by forcing slice z=0 nonzero!)
    cnf.cl.append(tuple(A0[x][0][0] for x in range(5)))

    B0 = cnf.linear_L(A0)
    A1 = [[[cnf.v() for _ in range(W)] for _ in range(5)] for _ in range(5)]
    w0_lits = []
    for y in range(5):
        for z in range(W): w0_lits.extend(cnf.chi_ddt_and_w([B0[x][y][z] for x in range(5)], [A1[x][y][z] for x in range(5)]))

    B1 = cnf.linear_L(A1)
    A2 = [[[cnf.v() for _ in range(W)] for _ in range(5)] for _ in range(5)]
    w1_lits = []
    for y in range(5):
        for z in range(W): w1_lits.extend(cnf.chi_ddt_and_w([B1[x][y][z] for x in range(5)], [A2[x][y][z] for x in range(5)]))

    B2 = cnf.linear_L(A2)
    # Capacity-zero output after R2: B2[x][y][z] == 0 for ALL y in 1..4!!
    for x in range(5):
        for y in range(1, 5):
            for z in range(W): cnf.fix(B2[x][y][z], 0)
    # Round 2 weight (only y=0 rows can be active, and ANY output in y=0 is allowed -> weight is just sum CHI_W[B2_row] for y=0!)
    # Wait: for capacity-zero collision, we don't care what output diff chi2(B2) produces in y=0!
    # Wait: DOES chi2(B2) EVEN HAVE A WEIGHT COST IF ANY OUTPUT DIFF IN y=0 IS ALLOWED?!
    # OH!! MY!! GOD!! STOP EVERYTHING!! READ THAT AGAIN!!
    # FOR A 160-BIT CAPACITY COLLISION (`ΔC_out == 0` on y=1..4!!),
    # `ΔB_2` IS ZERO ON `y = 1..4` -> THEREFORE `chi_2(B_2) ^ chi_2(B_2 ^ ΔB_2)` IS *AUTOMATICALLY* ZERO ON `y = 1..4` WITH PROBABILITY *1.000* (`w2 = 0`!!)!!
    # WE DON'T EVEN PAY `w2` AT ALL!! ONLY `w0 + w1` (TWO ROUNDS OF CHI WEIGHT FOR A 3-ROUND CAPACITY COLLISION!!)!!
    if mode == "w01":
        cnf.at_most_k(w0_lits + w1_lits, w12_cap)
    else:
        cnf.at_most_k(w1_lits, w12_cap)
        if w0_cap < 200: cnf.at_most_k(w0_lits, w0_cap)

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=35", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        w0 = sum(vals.get(v, 0) for v in w0_lits)
        w1 = sum(vals.get(v, 0) for v in w1_lits)
        a0_hex = "".join(f"{sum(vals.get(A0[x][0][z],0)<<z for z in range(8)):02x}" for x in range(5))
        return f"  [*** SAT {dt:5.2f}s ***] mode={mode:3s} cap=({w12_cap:2d},{w0_cap:3d}) => w0={w0:3d}, w1={w1:3d}, w0+w1={w0+w1:3d} (w2=0 FREE!!) | dA0(y=0)={a0_hex}"
    st = "UNSAT" if p.returncode == 20 else "TO"
    return f"  [{st:5s} {dt:5.2f}s] mode={mode:3s} cap=({w12_cap:2d},{w0_cap:3d})"

if __name__ == "__main__":
    print("=== 15-YEAR-OPEN KECCAK CRUNCHY CONTEST `Keccak[r=40, c=160, n_r=3]` 160-BIT COLLISION TRAIL HUNT (w2=0 FREE!!) ===", flush=True)
    jobs = [("w01", c, 200) for c in range(36, 66, 2)] + [("w1", c, 60) for c in range(20, 44, 2)]
    with ProcessPoolExecutor(max_workers=28) as ex:
        for r in ex.map(solve_cap, jobs): print(r, flush=True)
