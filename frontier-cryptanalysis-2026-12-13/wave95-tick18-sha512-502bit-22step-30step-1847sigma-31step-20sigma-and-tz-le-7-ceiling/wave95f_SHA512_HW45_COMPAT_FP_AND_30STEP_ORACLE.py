import subprocess, time, json, math

M64 = (1<<64)-1
def ror64(x, r): return ((x>>r)|(x<<(64-r)))&M64
def S0_64(x): return ror64(x,28)^ror64(x,34)^ror64(x,39)
def S1_64(x): return ror64(x,14)^ror64(x,18)^ror64(x,41)
def s0_64(x): return ror64(x,1)^ror64(x,8)^(x>>7)
def s1_64(x): return ror64(x,19)^ror64(x,61)^(x>>6)
def Ch64(x,y,z): return (x&y)^((~x&M64)&z)
def Maj64(x,y,z): return (x&y)^(x&z)^(y&z)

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
        o = self.new(); self.cl.extend([[-o,a,b],[-o,-a,-b],[o,-a,b],[o,a,-b]]); return o
    def and2(self, a, b):
        if a == self.F or b == self.F: return self.F
        if a == self.T: return b
        if b == self.T: return a
        if a == b: return a
        if a == -b: return self.F
        o = self.new(); self.cl.extend([[-o,a],[-o,b],[o,-a,-b]]); return o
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

print("=== PART 1: EXACT SAT SEARCH FOR D1-COMPATIBLE hw<=5 SHA-512 s0_64 FIXED POINTS ===")
# Wait: what makes a DELTA D1-compatible?!
# At Step 4, dW4 = -(S0(a4^D)-S0(a4) + S1(e4^D)-S1(e4) + dMaj + dCh).
# In particular, the MINIMUM trailing zeros of dW4 can only be <= tz(S0(D)|S1(D)|D), AND we need
# EXISTS w4, dW4 (of the form signed-sum of S0(D), S1(D), D) such that s0_64(w4 + dW4) - s0_64(w4) == -DELTA!
# Even simpler: check directly in Kissat whether ANY hw<=5 (W3, DELTA) has a valid (w4, a4, e4) where
# (a4&D)==0, (e4&D)==0, dW4 = (S0(a4)+S1(e4)) - (S0(a4^D)+S1(e4^D)) (zero dCh/dMaj), AND s0_64(w4+dW4)-s0_64(w4) == -D!!
for max_hw in [3, 4, 5]:
    cnf = CNF64()
    W3 = cnf.new_w(); D = cnf.new_w()
    cnf.cl.append(D) # D != 0
    cnf.at_most(D, max_hw)
    def cs0(X): return cnf.xor_w(cnf.xor_w(cnf.ror_w(X, 1), cnf.ror_w(X, 8)), X[7:] + [cnf.F]*7)
    def cS0(X): return cnf.xor_w(cnf.xor_w(cnf.ror_w(X, 28), cnf.ror_w(X, 34)), cnf.ror_w(X, 39))
    def cS1(X): return cnf.xor_w(cnf.xor_w(cnf.ror_w(X, 14), cnf.ror_w(X, 18)), cnf.ror_w(X, 41))
    cnf.eq_w(cnf.add_w(cs0(W3), D), cs0(cnf.add_w(W3, D)))
    # Require EXISTENCE of D1 witness (a4, e4, w4) with a4&D=0, e4&D=0, dCh=dMaj=0 (pure S0+S1) AND s0(w4+dW4)+D == s0(w4)!
    a4 = cnf.new_w(); e4 = cnf.new_w(); w4 = cnf.new_w(); dW4 = cnf.new_w()
    for i in range(64):
        cnf.cl.append([-a4[i], -D[i]]); cnf.cl.append([-e4[i], -D[i]])
    a4p = cnf.xor_w(a4, D); e4p = cnf.xor_w(e4, D)
    lhs = cnf.add_w(cS0(a4), cS1(e4))
    rhs = cnf.add_w(cS0(a4p), cS1(e4p))
    cnf.eq_w(cnf.add_w(rhs, dW4), lhs) # dW4 = lhs - rhs!
    cnf.eq_w(cnf.add_w(cs0(cnf.add_w(w4, dW4)), D), cs0(w4)) # s0(w4+dW4) - s0(w4) == -D!
    fn = f"/tmp/w95f_hw{max_hw}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=95", "--time=15", fn], capture_output=True, text=True)
    st = {10:"SAT", 20:"UNSAT"}.get(r.returncode, "TO")
    if st == "SAT":
        vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda X: sum(((1 if l in vals else 0) << i) for i, l in enumerate(X))
        w3v, dv, w4v, dw4v = rd(W3), rd(D), rd(w4), rd(dW4)
        assert ((s0_64((w3v+dv)&M64) - s0_64(w3v)) & M64) == dv
        assert ((s0_64((w4v+dw4v)&M64) - s0_64(w4v)) & M64) == ((-dv) & M64)
        tz = (dv & -dv).bit_length() - 1
        print(f"  *** [D1-COMPAT hw<={max_hw}] SAT in {time.time()-t0:.2f}s! hw={dv.bit_count()} tz={tz} W3=0x{w3v:016x} DELTA=0x{dv:016x} ***", flush=True)
    else:
        print(f"  [D1-COMPAT hw<={max_hw}] {st:5s} in {time.time()-t0:.2f}s", flush=True)
