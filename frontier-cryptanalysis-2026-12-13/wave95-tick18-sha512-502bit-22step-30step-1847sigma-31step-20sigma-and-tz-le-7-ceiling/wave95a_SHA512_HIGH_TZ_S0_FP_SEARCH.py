import time, subprocess, json

class CNF64:
    def __init__(self): self.nv = 1; self.cl = [[1]]; self.T = 1; self.F = -1
    def new(self): self.nv += 1; return self.nv
    def new_w(self): return [self.new() for _ in range(64)]
    def xor2(self, a, b):
        if a == self.F: return b
        if b == self.F: return a
        if a == self.T: return -b
        if b == self.T: return -a
        if a == b: return self.F
        if a == -b: return self.T
        o = self.new()
        self.cl.extend([[-o,a,b],[-o,-a,-b],[o,-a,b],[o,a,-b]])
        return o
    def and2(self, a, b):
        if a == self.F or b == self.F: return self.F
        if a == self.T: return b
        if b == self.T: return a
        if a == b: return a
        if a == -b: return self.F
        o = self.new()
        self.cl.extend([[-o,a],[-o,b],[o,-a,-b]])
        return o
    def or2(self, a, b): return -self.and2(-a, -b)
    def xor_w(self, A, B): return [self.xor2(A[i], B[i]) for i in range(64)]
    def ror_w(self, A, r): return A[r:] + A[:r]
    def eq_w(self, A, B):
        for i in range(64): self.cl.extend([[-A[i], B[i]], [A[i], -B[i]]])
    def add_w(self, A, B):
        S = []; c = self.F
        for i in range(64):
            x = self.xor2(A[i], B[i]); S.append(self.xor2(x, c))
            if i < 63: c = self.or2(self.and2(A[i], B[i]), self.and2(c, x))
        return S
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

M64 = (1<<64)-1
def ror64(x, r): return ((x>>r)|(x<<(64-r)))&M64
def s0_64(x): return ror64(x,1)^ror64(x,8)^(x>>7)

print("=== WAVE 95A: HUNTING OPTIMAL HIGH-TRAILING-ZERO 64-BIT SHA-512 s0_64 FIXED POINTS (W3, DELTA) ===")
found = []
for tz in [8, 12, 16, 20, 24, 32]:
    for max_hw in [3, 4, 5, 6]:
        cnf = CNF64()
        W = cnf.new_w(); D = cnf.new_w()
        for b in range(tz): cnf.cl.append([-D[b]]) # tz trailing zeros!
        cnf.cl.append(D[tz:]) # D != 0
        cnf.at_most(D[tz:], max_hw)
        Wp = cnf.add_w(W, D)
        def cs0(X): return cnf.xor_w(cnf.xor_w(cnf.ror_w(X, 1), cnf.ror_w(X, 8)), X[7:] + [cnf.F]*7)
        cnf.eq_w(cnf.add_w(cs0(W), D), cs0(Wp))
        fn = f"/tmp/w95a_tz{tz}_hw{max_hw}.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        t0 = time.time()
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=95", "--time=4", fn], capture_output=True, text=True)
        st = {10:"SAT",20:"UNSAT"}.get(res.returncode,"TO")
        if st == "SAT":
            vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
            rd = lambda X: sum(((1 if l in vals else 0) << i) for i, l in enumerate(X))
            wv, dv = rd(W), rd(D)
            assert ((s0_64((wv+dv)&M64) - s0_64(wv)) & M64) == dv
            tz_act = (dv & -dv).bit_length() - 1
            print(f"  *** [tz>={tz:2d}, hw<={max_hw}] SAT in {time.time()-t0:.2f}s -> W3=0x{wv:016x}, DELTA=0x{dv:016x} (hw={dv.bit_count()}, tz={tz_act}) ***", flush=True)
            found.append({"tz": tz_act, "hw": dv.bit_count(), "W3": f"0x{wv:016x}", "DELTA": f"0x{dv:016x}"})
            break
        else:
            print(f"  [tz>={tz:2d}, hw<={max_hw}] {st:5s} in {time.time()-t0:.2f}s", flush=True)
json.dump(found, open("/home/devon/overnight_bt/wave95a_sha512_high_tz_fps.json", "w"), indent=2)
