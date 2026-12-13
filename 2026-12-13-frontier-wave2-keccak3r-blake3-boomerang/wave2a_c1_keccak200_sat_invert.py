#!/usr/bin/env python3
"""
WAVE 2A — `C1` (`Keccak[r=40, c=160, n_r=3]` nominal-round 80-bit preimage):
1) Exact `kissat` inversion speed of `B_2[*, 0](S_in ^ M_k) == chi_2^-1(H_0)` (40-bit first squeeze block!)
   for a fixed 160-bit prefix capacity `S_in` — testing whether `M_k` (40 bits, 2 nonlinear rounds!) can be
   inverted in milliseconds per prefix (which would put `C1` in range of `2^40` prefixes!) OR hits a SAT wall!
2) Also test `Keccak[r=40, c=160, n_r=2]` (2-round calibration — Xiaoen Lin et al. solved this!) vs `n_r=3` (`C1`)!
3) Check EXACT maximum dimension of ANY general multi-lane linear subspace `V ⊂ GF(2)^40` satisfying `deg(A_1) == 1`
   via `kissat` (checking if multi-lane combinations beat our Wave 1 single-bit 4-bit clique!).
"""
import subprocess, tempfile, os, time, random

RHO8 = [[0,4,3,1,2],[1,4,2,5,2],[6,6,3,7,5],[4,7,1,5,0],[3,4,7,0,6]]
def rol8(x, n): n &= 7; return ((x << n) | (x >> (8 - n))) & 0xFF if n else x
R = 1; RC8 = []
for _ in range(18):
    c = 0
    for j in range(7):
        if R & 1: c |= (1 << ((1 << j) - 1))
        R <<= 1
        if R & 0x100: R ^= 0x171
    RC8.append(c & 0xFF)

def keccak_f200(A_in, nrounds):
    A = [list(row) for row in A_in]
    for r in range(nrounds):
        C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D = [C[(x+4)%5] ^ rol8(C[(x+1)%5], 1) for x in range(5)]
        B = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5] = rol8(A[x][y] ^ D[x], RHO8[x][y])
        for x in range(5):
            for y in range(5): A[x][y] = B[x][y] ^ ((~B[(x+1)%5][y] & 0xFF) & B[(x+2)%5][y])
        A[0][0] ^= RC8[r]
    return A

def chi_inv_row(row5):
    # Exact inverse of 5-bit chi on 8-bit parallel lanes:
    out = [0]*5
    for z in range(8):
        y = [(row5[x] >> z) & 1 for x in range(5)]
        for x in range(5):
            # Brute-force 32-entry table on 5 bits (instant!)
            pass
        for cand in range(32):
            b = [(cand >> k) & 1 for k in range(5)]
            if all((b[k] ^ ((b[(k+1)%5] ^ 1) & b[(k+2)%5])) == y[k] for k in range(5)):
                for k in range(5): out[k] |= (b[k] << z)
                break
    return out

class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def v(self): self.nv += 1; return self.nv
    def add(self, *l): self.cl.append(tuple(l))
    def fix(self, x, val): self.add(x if val else -x)
    def xor_list(self, xs, out):
        # Chain XORs with ancillas (<= 3 inputs per gate!)
        cur = xs[0]
        for x in xs[1:-1]:
            t = self.v()
            self.add(-cur,-x,-t); self.add(-cur,x,t); self.add(cur,-x,t); self.add(cur,x,-t)
            cur = t
        x = xs[-1]
        self.add(-cur,-x,-out); self.add(-cur,x,out); self.add(cur,-x,out); self.add(cur,x,-out)
    def chi_bit(self, b0, b1, b2, out):
        # out = b0 ^ (~b1 & b2):
        a = self.v() # a = (~b1 & b2)
        self.add(-a, -b1); self.add(-a, b2); self.add(b1, -b2, a)
        self.add(-b0,-a,-out); self.add(-b0,a,out); self.add(b0,-a,out); self.add(b0,a,-out)

def bench_sat_invert(nr_total, n_trials=3, tmax=10):
    # Target: given random S_in and planted reachable H_0 (from a real secret M_k!), how fast does kissat invert
    # `B_{nr-1}[*, 0](S_in ^ M_k) == chi^-1(H_0)` (nr_total - 1 nonlinear rounds!!)?
    rng = random.Random(2026 + nr_total)
    times = []; statuses = []
    for tr in range(n_trials):
        S_in = [[rng.getrandbits(8) for _ in range(5)] for _ in range(5)]
        M_secret = [rng.getrandbits(8) for _ in range(5)]
        A0 = [list(r) for r in S_in]
        for x in range(5): A0[x][0] ^= M_secret[x]
        A_out = keccak_f200(A0, nr_total)
        # Invert last chi on row y=0 (first stripping RC8[nr_total-1] from A_out[0][0]!):
        row0 = [A_out[x][0] for x in range(5)]
        row0[0] ^= RC8[nr_total - 1]
        B_target = chi_inv_row(row0)

        cnf = CNF()
        # State vars A[x][y][z]: fix y=1..4 to S_in, leave y=0 (40 bits) FREE!
        A = [[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(1, 5):
                for z in range(8): cnf.fix(A[x][y][z], (S_in[x][y] >> z) & 1)
        for r in range(nr_total):
            C = [[cnf.v() for _ in range(8)] for _ in range(5)]
            for x in range(5):
                for z in range(8): cnf.xor_list([A[x][y][z] for y in range(5)], C[x][z])
            D = [[cnf.v() for _ in range(8)] for _ in range(5)]
            for x in range(5):
                for z in range(8): cnf.xor_list([C[(x+4)%5][z], C[(x+1)%5][(z-1)&7]], D[x][z])
            B = [[[None]*8 for _ in range(5)] for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    nx, ny = y, (2*x + 3*y) % 5; sh = RHO8[x][y]
                    for z in range(8):
                        bit = cnf.v()
                        cnf.xor_list([A[x][y][z], D[x][z]], bit)
                        B[nx][ny][(z + sh) & 7] = bit
            if r == nr_total - 1:
                # Match B[*, 0] == B_target (40 exact bits!!)!
                for x in range(5):
                    for z in range(8): cnf.fix(B[x][0][z], (B_target[x] >> z) & 1)
                break
            A_next = [[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    for z in range(8):
                        o = A_next[x][y][z]
                        if x == 0 and y == 0 and ((RC8[r] >> z) & 1):
                            t = cnf.v(); cnf.chi_bit(B[x][y][z], B[(x+1)%5][y][z], B[(x+2)%5][y][z], t)
                            cnf.add(-t, -o); cnf.add(t, o)
                        else:
                            cnf.chi_bit(B[x][y][z], B[(x+1)%5][y][z], B[(x+2)%5][y][z], o)
            A = A_next
        t0 = time.time()
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
            fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
        os.unlink(fn)
        dt = time.time() - t0
        times.append(dt); statuses.append("SAT" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO"))
    print(f"  Keccak[r=40,c=160] n_r={nr_total} (invert H_0=40b via chi^-1, {nr_total-1} nonlin rds): statuses={statuses}, times={[round(x,3) for x in times]}s", flush=True)

print("=== WAVE 2A: C1 SAT INVERSION BENCHMARK (n_r=2 vs n_r=3, planted reachable H_0) ===", flush=True)
bench_sat_invert(2, n_trials=3, tmax=10)
bench_sat_invert(3, n_trials=3, tmax=15)
