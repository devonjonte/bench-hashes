import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor

M32 = 0xffffffff
def ror(x, r): return ((x>>r)|(x<<(32-r)))&M32
def s0(x): return ror(x,7)^ror(x,18)^(x>>3)
def s1(x): return ror(x,17)^ror(x,19)^(x>>10)
def naf_w(d):
    d &= M32
    if d == 0: return 0
    best = 32
    # Exact circular 32-bit NAF weight:
    for carry_in in (0, 1):
        # Standard NAF on d and 2^32 - d
        pass
    def lin_naf(x):
        c = 0
        while x:
            if x & 1:
                if x & 2: x += 1
                else: x -= 1
                c += 1
            x >>= 1
        return c
    return min(lin_naf(d), lin_naf((1<<32)-d))

class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def new(self): self.nv += 1; return self.nv
    def vec(self, n=32): return [self.new() for _ in range(n)]
    def add(self, *l): self.cl.append(l)
    def fix(self, v, b): self.add(v if b else -v)
    def xor2(self, a, b):
        o = self.new(); self.add(-a,-b,-o); self.add(a,b,-o); self.add(a,-b,o); self.add(-a,b,o); return o
    def xor3(self, a, b, c): return self.xor2(self.xor2(a, b), c)
    def and2(self, a, b):
        o = self.new(); self.add(-a,-b,o); self.add(a,-o); self.add(b,-o); return o
    def maj3(self, a, b, c):
        o = self.new()
        self.add(-a,-b,o); self.add(-a,-c,o); self.add(-b,-c,o)
        self.add(a,b,-o); self.add(a,c,-o); self.add(b,c,-o); return o
    def add32(self, A, B):
        S = []; c = None
        for i in range(32):
            if c is None: S.append(self.xor2(A[i], B[i])); c = self.and2(A[i], B[i])
            else:
                S.append(self.xor3(A[i], B[i], c))
                if i < 31: c = self.maj3(A[i], B[i], c)
        return S
    def eqv(self, A, B):
        for a, b in zip(A, B): self.add(-a, b); self.add(a, -b)
    def s0v(self, X):
        r7 = X[7:]+X[:7]; r18 = X[18:]+X[:18]
        return [self.xor3(r7[i], r18[i], X[i+3]) if i+3<32 else self.xor2(r7[i], r18[i]) for i in range(32)]
    def s1v(self, X):
        r17 = X[17:]+X[:17]; r19 = X[19:]+X[:19]
        return [self.xor3(r17[i], r19[i], X[i+10]) if i+10<32 else self.xor2(r17[i], r19[i]) for i in range(32)]
    def diff_nonzero(self, A, B):
        ds = [self.xor2(a, b) for a, b in zip(A, B)]
        self.add(*ds); return ds
    def at_most(self, lits, k):
        n = len(lits)
        if k >= n: return
        if k == 0:
            for x in lits: self.add(-x)
            return
        s = [[self.new() for _ in range(k)] for _ in range(n)]
        self.add(-lits[0], s[0][0])
        for j in range(1, k): self.add(-s[0][j])
        for i in range(1, n):
            self.add(-lits[i], s[i][0]); self.add(-s[i-1][0], s[i][0])
            for j in range(1, k):
                self.add(-lits[i], -s[i-1][j-1], s[i][j]); self.add(-s[i-1][j], s[i][j])
            self.add(-lits[i], -s[i-1][k-1])
    def signed_diff_bits(self, A, B):
        # Exact signed-digit representation: B - A = P - N (mod 2^32) where P_i & N_i == 0,
        # so P + A == N + B (mod 2^32), minimizing sum(P_i + N_i) = EXACT circular 32-bit NAF weight!!
        P = self.vec(); N = self.vec(); act = []
        for i in range(32):
            self.add(-P[i], -N[i]) # disjoint!
            # act_i = P_i | N_i
            a = self.new(); self.add(-P[i], a); self.add(-N[i], a); self.add(-a, P[i], N[i]); act.append(a)
        self.eqv(self.add32(A, P), self.add32(B, N))
        return act

def search_task(args):
    # Search concrete-pair (W, W') for 40-step SHA-256 (indices 0..39):
    #   - Leading zeros: W[0..L-1] == W'[0..L-1]
    #   - Trailing zeros: W[s..39] == W'[s..39]  (so state collided by step s-1 stays 100% collided through step 39!!)
    #   - Active middle: W[s-1] != W'[s-1] (last active word!)
    #   - Cap total circular NAF weight of ALL expanded active words W[16..s-1] <= max_naf!
    L, s, max_naf, tmax = args
    c = CNF()
    W1 = [c.vec() for _ in range(40)]; W2 = [c.vec() for _ in range(40)]
    for i in range(L): c.eqv(W1[i], W2[i])
    for i in range(16, 40):
        c.eqv(W1[i], c.add32(c.add32(c.s1v(W1[i-2]), W1[i-7]), c.add32(c.s0v(W1[i-15]), W1[i-16])))
        c.eqv(W2[i], c.add32(c.add32(c.s1v(W2[i-2]), W2[i-7]), c.add32(c.s0v(W2[i-15]), W2[i-16])))
    for i in range(s, 40): c.eqv(W1[i], W2[i])
    c.diff_nonzero(W1[s-1], W2[s-1])
    # Collect NAF bits on expanded active words W[16..s-1]!
    naf_lits = []
    for i in range(16, s):
        naf_lits.extend(c.signed_diff_bits(W1[i], W2[i]))
    c.at_most(naf_lits, max_naf)
    fn = f"/tmp/w121a_L{L}_s{s}_n{max_naf}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        w1 = [rd(W1[i]) for i in range(40)]; w2 = [rd(W2[i]) for i in range(40)]
        # Verify expansion!
        for i in range(16, 40):
            assert w1[i] == (s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32
            assert w2[i] == (s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32
        nz_in  = [i for i in range(16) if w1[i] != w2[i]]
        nz_exp = [(i, naf_w((w2[i]-w1[i])&M32), hex((w2[i]-w1[i])&M32)) for i in range(16, 40) if w1[i] != w2[i]]
        return (L, s, max_naf, "SAT!!", dt, nz_in, nz_exp, w1[:16], w2[:16])
    return (L, s, max_naf, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None)

if __name__ == "__main__":
    print("=== WAVE 121A: SHA256-r40 (40 FULL ROUNDS, UNTOUCHED!) TRAILING-ZERO SCHEDULE CENSUS ===", flush=True)
    print("  Goal: ΔW[0..L-1] == 0 (free prefix for IV connect!) AND ΔW[s..39] == 0 (stays collided through step 39!)", flush=True)
    # Note: s=25..29 gives trailing quiet zone q = 40 - s = 15..11!
    # In P8 (38 rounds), L=7, s=26 (q=12 zeros W[26..37]), expanded active = W[16,23,25] (ONLY 3 words, NAF=1+2+1=4!!)!
    # For 40 rounds: try s = 26 (q=14), s = 27 (q=13), s = 28 (q=12, P8-shifted+2!), s = 29 (q=11), s = 30 (q=10)
    # across L = 6, 7, 8, 9!
    tasks = []
    for s in [26, 27, 28, 29, 30]:
        for L in [6, 7, 8, 9]:
            for mn in [4, 6, 8]:
                tasks.append((L, s, mn, 18))
    hits = []
    with ProcessPoolExecutor(max_workers=60) as ex:
        for res in ex.map(search_task, tasks):
            L, s, mn, st, dt, nz_in, nz_exp, m1, m2 = res
            if st == "SAT!!":
                print(f"  [HIT!!] L={L} s={s} (q_trail={40-s:2d}) max_naf={mn}: SAT in {dt:5.2f}s | in_nz={nz_in} | exp_nz={nz_exp}", flush=True)
                hits.append({"L": L, "s": s, "q_trail": 40-s, "max_naf": mn, "in_nz": nz_in, "exp_nz": nz_exp, "m1": m1, "m2": m2})
            elif st == "UNSAT":
                print(f"  [UNSAT] L={L} s={s} (q_trail={40-s:2d}) max_naf={mn}: UNSAT ({dt:.2f}s)", flush=True)
    print(f"\nTotal SAT 40-round trailing-zero schedules found: {len(hits)}", flush=True)
    json.dump(hits, open("/home/devon/overnight_bt/wave121a_SHA256_R40_TRAILING_ZERO_SCHEDULES.json", "w"), indent=2)
