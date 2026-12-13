#!/usr/bin/env python3
"""
WAVE 4C (self-contained) — `C1` (`Keccak[r=40, c=160, n_r=2` vs `n_r=3`):
EXACT GUESS-AND-DETERMINE CLIFF ON `B_{nr-1}[*, 0](S_in ^ M_k) == chi^-1(H_0)`!!
"""
import subprocess, tempfile, os, time, random, math
from concurrent.futures import ProcessPoolExecutor

RHO8 = [[0,4,3,1,2],[1,4,2,5,2],[6,6,3,7,5],[4,7,1,5,0],[3,4,7,0,6]]
R = 1; RC8 = []
for _ in range(18):
    c = 0
    for j in range(7):
        if R & 1: c |= (1 << ((1 << j) - 1))
        R <<= 1
        if R & 0x100: R ^= 0x171
    RC8.append(c & 0xFF)
def rol8(x, n): n &= 7; return ((x << n) | (x >> (8 - n))) & 0xFF if n else x
def keccak_f200(A_in, nrounds):
    A = [list(r) for r in A_in]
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
    out = [0]*5
    for z in range(8):
        y = [(row5[x] >> z) & 1 for x in range(5)]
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
        cur = xs[0]
        for x in xs[1:-1]:
            t = self.v()
            self.add(-cur,-x,-t); self.add(-cur,x,t); self.add(cur,-x,t); self.add(cur,x,-t)
            cur = t
        x = xs[-1]
        self.add(-cur,-x,-out); self.add(-cur,x,out); self.add(cur,-x,out); self.add(cur,x,-out)
    def chi_bit(self, b0, b1, b2, out):
        a = self.v(); self.add(-a,-b1); self.add(-a,b2); self.add(b1,-b2,a)
        self.add(-b0,-a,-out); self.add(-b0,a,out); self.add(b0,-a,out); self.add(b0,a,-out)

def bench_gd(args):
    nr_total, g_bits, seed_id, tmax = args
    rng = random.Random(202600 + nr_total*100 + seed_id)
    S_in = [[rng.getrandbits(8) for _ in range(5)] for _ in range(5)]
    M_sec = [rng.getrandbits(8) for _ in range(5)]
    A0 = [list(r) for r in S_in]
    for x in range(5): A0[x][0] ^= M_sec[x]
    A_out = keccak_f200(A0, nr_total)
    row0 = [A_out[x][0] for x in range(5)]; row0[0] ^= RC8[nr_total - 1]
    B_tgt = chi_inv_row(row0)

    cnf = CNF()
    A = [[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(1, 5):
            for z in range(8): cnf.fix(A[x][y][z], (S_in[x][y] >> z) & 1)
    for b in range(g_bits):
        x, z = b // 8, b % 8
        cnf.fix(A[x][0][z], (A0[x][0] >> z) & 1)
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
                    bit = cnf.v(); cnf.xor_list([A[x][y][z], D[x][z]], bit)
                    B[nx][ny][(z + sh) & 7] = bit
        if r == nr_total - 1:
            for x in range(5):
                for z in range(8): cnf.fix(B[x][0][z], (B_tgt[x] >> z) & 1)
            break
        nA = [[[cnf.v() for _ in range(8)] for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                for z in range(8):
                    o = nA[x][y][z]
                    if x == 0 and y == 0 and ((RC8[r] >> z) & 1):
                        t = cnf.v(); cnf.chi_bit(B[x][y][z], B[(x+1)%5][y][z], B[(x+2)%5][y][z], t)
                        cnf.add(-t, -o); cnf.add(t, o)
                    else: cnf.chi_bit(B[x][y][z], B[(x+1)%5][y][z], B[(x+2)%5][y][z], o)
        A = nA
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    os.unlink(fn)
    dt = time.time() - t0
    st = "SAT  " if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO   ")
    confs = -1
    for ln in p.stdout.splitlines():
        if ln.startswith("c conflicts:"): confs = int(ln.split()[2])
    eff = g_bits + math.log2(max(1, confs)) if confs >= 0 else 99.0
    return f"  [{st} {dt:6.3f}s | conf={confs:8d}] n_r={nr_total}, guessed={g_bits:2d}/40 (free={40-g_bits:2d}b) | eff_work ≈ 2^{eff:5.2f} confs"

if __name__ == "__main__":
    print("=== WAVE 4C: `C1 Keccak[r=40, c=160]` EXACT GUESS-AND-DETERMINE CLIFF (`n_r=2` vs `n_r=3`) ===", flush=True)
    jobs = (
        [(2, g, 0, 15) for g in (8, 12, 16, 20, 24, 28)] +
        [(3, g, 0, 15) for g in (16, 20, 24, 28, 30, 32, 34)]
    )
    with ProcessPoolExecutor(max_workers=13) as ex:
        for r in ex.map(bench_gd, jobs): print(r, flush=True)
