import subprocess, time, json, re
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m
from wave87d_2R_REAL_IV_BLAKE3_CLOSED_FORM_300M_SWEEP import connect_r0_real_iv

class CNF32:
    def __init__(self): self.nv = 1; self.cl = [[1]]; self.T = 1; self.F = -1
    def new(self): self.nv += 1; return self.nv
    def new_w(self): return [self.new() for _ in range(32)]
    def const_w(self, v): return [self.T if ((v >> i) & 1) else self.F for i in range(32)]
    def xor2(self, a, b):
        if a == self.F: return b
        if b == self.F: return a
        if a == self.T: return -b
        if b == self.T: return -a
        if a == b: return self.F
        if a == -b: return self.T
        o = self.new(); self.cl.extend([[-o,a,b],[-o,-a,-b],[o,-a,b],[o,a,-b]]); return o
    def and2(self, a, b):
        if a == self.F or b == self.F: return self.F
        if a == self.T: return b
        if b == self.T: return a
        if a == b: return a
        if a == -b: return self.F
        o = self.new(); self.cl.extend([[-o,a],[-o,b],[o,-a,-b]]); return o
    def or2(self, a, b): return -self.and2(-a, -b)
    def xor_w(self, A, B): return [self.xor2(A[i], B[i]) for i in range(32)]
    def ror_w(self, A, r): return A[r:] + A[:r]
    def eq_w(self, A, B):
        for i in range(32): self.cl.extend([[-A[i], B[i]], [A[i], -B[i]]])
    def add_w(self, A, B):
        S = []; c = self.F
        for i in range(32):
            x = self.xor2(A[i], B[i]); S.append(self.xor2(x, c))
            if i < 31: c = self.or2(self.and2(A[i], B[i]), self.and2(c, x))
        return S
    def G_cnf(self, a, b, c, d, mx, my):
        a = self.add_w(self.add_w(a, b), mx); d = self.ror_w(self.xor_w(d, a), 16)
        c = self.add_w(c, d);                 b = self.ror_w(self.xor_w(b, c), 12)
        a = self.add_w(self.add_w(a, b), my); d = self.ror_w(self.xor_w(d, a), 8)
        c = self.add_w(c, d);                 b = self.ror_w(self.xor_w(b, c), 7)
        return a, b, c, d
    def at_most(self, lits, k):
        lits = [l for l in lits if l != self.F]; n = len(lits)
        if k >= n: return
        if k == 0:
            for l in lits: self.cl.append([-l])
            return
        s = [[self.new() for _ in range(k)] for _ in range(n-1)]
        self.cl.append([-lits[0], s[0][0]])
        for j in range(1, k): self.cl.append([-s[0][j]])
        for i in range(1, n-1):
            self.cl.append([-lits[i], s[i][0]]); self.cl.append([-s[i-1][0], s[i][0]])
            for j in range(1, k):
                self.cl.append([-lits[i], -s[i-1][j-1], s[i][j]])
                self.cl.append([-s[i-1][j], s[i][j]])
            self.cl.append([-lits[i], -s[i-1][k-1]])
        self.cl.append([-lits[n-1], -s[n-2][k-1]])

rd = lambda W, vals: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))

print("=== MINIMIZING hw(dc7) + hw(dc15) FOR DOUBLE-ZERO G_3 (dc3 = dc11 = 0) ACROSS d IN {1, 2, 4, 8, 16} ===")
optima = []
for dval in [1, 2, 4, 8, 16]:
    best = None
    for k in range(2, 36, 2):
        cnf = CNF32()
        a,b,c,d,mx,my = [cnf.new_w() for _ in range(6)]
        o1 = cnf.G_cnf(a,b,c,d,mx,my)
        o2 = cnf.G_cnf(a,b,c,d,cnf.add_w(mx, cnf.const_w(dval)),my)
        cnf.eq_w(o1[0], o2[0]); cnf.eq_w(o1[2], o2[2]) # dc3 = dc11 = 0
        dc7 = cnf.xor_w(o1[1], o2[1]); dc15 = cnf.xor_w(o1[3], o2[3])
        cnf.at_most(dc7 + dc15, k)
        fn = f"/tmp/w97e_d{dval}_k{k}.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        t0 = time.time()
        r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=3", fn], capture_output=True, text=True)
        if r.returncode == 10:
            vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
            d7v, d15v = rd(dc7, vals), rd(dc15, vals)
            print(f"  *** [d={dval:2d}] min hw(dc7)+hw(dc15) <= {k:2d} SAT ({time.time()-t0:.2f}s)! hw={d7v.bit_count()}+{d15v.bit_count()}={d7v.bit_count()+d15v.bit_count()} | dc7=0x{d7v:08x}, dc15=0x{d15v:08x} ***", flush=True)
            best = dict(d=dval, g3_in=[rd(x,vals) for x in (a,b,c,d,mx,my)],
                        oA=[rd(x,vals) for x in o1], oB=[rd(x,vals) for x in o2],
                        hw7=d7v.bit_count(), hw15=d15v.bit_count())
            optima.append(best)
            break
    if not best:
        print(f"  [d={dval:2d}] UNSAT/TO for k<=34", flush=True)

json.dump(optima, open("/home/devon/overnight_bt/wave97e_c3c11_min_dc7_dc15.json", "w"), indent=2)
