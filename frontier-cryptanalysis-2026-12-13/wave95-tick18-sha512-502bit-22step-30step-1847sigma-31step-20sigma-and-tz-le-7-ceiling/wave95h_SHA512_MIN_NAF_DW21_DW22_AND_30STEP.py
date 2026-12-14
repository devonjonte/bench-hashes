import subprocess, time, json

M64 = (1<<64)-1
def ror64(x, r): return ((x>>r)|(x<<(64-r)))&M64
def S0_64(x): return ror64(x,28)^ror64(x,34)^ror64(x,39)
def S1_64(x): return ror64(x,14)^ror64(x,18)^ror64(x,41)
def s0_64(x): return ror64(x,1)^ror64(x,8)^(x>>7)
def s1_64(x): return ror64(x,19)^ror64(x,61)^(x>>6)
def Ch64(x,y,z): return (x&y)^((~x&M64)&z)
def Maj64(x,y,z): return (x&y)^(x&z)^(y&z)

def is_prime(n):
    return n > 1 and all(n % d for d in range(2, int(n**0.5)+1))
primes = []; x = 2
while len(primes) < 80:
    if is_prime(x): primes.append(x)
    x += 1
def frac_root(p, k):
    lo, hi = 0, 1<<70
    while lo + 1 < hi:
        m = (lo + hi)//2
        if (m**k) <= p * (1 << (64*k)): lo = m
        else: hi = m
    return lo & M64
H0 = [frac_root(p, 2) for p in primes[:8]]
K512 = [frac_root(p, 3) for p in primes[:80]]

def step64(s, k, w):
    a,b,c,d,e,f,g,h = s
    t1 = (h + S1_64(e) + Ch64(e,f,g) + k + w) & M64
    t2 = (S0_64(a) + Maj64(a,b,c)) & M64
    return [(t1+t2)&M64, a, b, c, (d+t1)&M64, e, f, g]

def sha512_compress(m, nr):
    W = list(m) + [0]*(nr-16)
    for t in range(16, nr):
        W[t] = (s1_64(W[t-2]) + W[t-7] + s0_64(W[t-15]) + W[t-16]) & M64
    s = list(H0)
    for t in range(nr): s = step64(s, K512[t], W[t])
    return [(s[i]+H0[i])&M64 for i in range(8)]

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

def min_naf_w(dW_in, dW_prev, tag, max_k=9):
    """Find w minimizing signed-digit weight hw(P)+hw(N) of (s0_64(w + dW_in) - s0_64(w)) + dW_prev == P - N!"""
    for k in range(0, max_k + 1):
        cnf = CNF64()
        W = cnf.new_w(); P = cnf.new_w(); N = cnf.new_w()
        Di = [cnf.T if ((dW_in>>i)&1) else cnf.F for i in range(64)]
        Dp = [cnf.T if ((dW_prev>>i)&1) else cnf.F for i in range(64)]
        def cs0(X): return cnf.xor_w(cnf.xor_w(cnf.ror_w(X, 1), cnf.ror_w(X, 8)), X[7:] + [cnf.F]*7)
        # s0(W+Di) + Dp + N == s0(W) + P
        cnf.eq_w(cnf.add_w(cnf.add_w(cs0(cnf.add_w(W, Di)), Dp), N), cnf.add_w(cs0(W), P))
        cnf.at_most(P + N, k)
        fn = f"/tmp/w95h_naf_{tag}_{k}.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        t0 = time.time()
        r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=4", fn], capture_output=True, text=True)
        if r.returncode == 10:
            vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
            rd = lambda X: sum(((1 if l in vals else 0) << i) for i, l in enumerate(X))
            wv, pv, nv = rd(W), rd(P), rd(N)
            dw = (((s0_64((wv+dW_in)&M64) - s0_64(wv)) + dW_prev) & M64)
            assert dw == ((pv - nv) & M64)
            print(f"  [{tag}] min signed-weight = {k} ({time.time()-t0:.2f}s)! w=0x{wv:016x} -> dW=0x{dw:016x} (+0x{pv:016x} -0x{nv:016x})", flush=True)
            return wv, dw, k
    return None, None, 99

# Optimize BOTH w6 (dW[21]) AND w7 (dW[22]) on all 3 21-step collisions!
bases = [
    ("wave95b_km2",
     [0x682a0f12357aaba9,0x6044fb002cfbd60a,0xa0579755121be3ed,0x1fc0fe07f01f9bcf,0x5df3297a97264567,0x6fd005a2cca88f8c,0x1111222233334444,0xd15bf38b3662c784,0x939b4fe9f90dc9d3,0x55af7fe5026eb209,1,0x5555666677778888,0,0,0,0],
     [0x682a0f12357aaba9,0x6044fb002cfbd60a,0xa0579755121be3ed,0x2041020810201cd1,0x721294f77b483e71,0xf053e69254461ede,0x308973023310c44a,0xc9d3b0ad16430670,0x777ae06bf4ebc1c9,0x55af7fe5026eb209,1,0x54d5626657770786,0,0,0,0]),
    ("wave95d_km2",
     [0xe75be4523d72a6e6,0xf2af7197bc3e376f,0xa219d8832264f7c4,0x1fc0fe07f01f9bcf,0xee08773a82388355,0xca51b1b8110a0603,0x1111222233334444,0x9a736f2a5312ee61,0x6d60051de8afb269,0x33f05371a8f8edfc,1,0x5555666677778888,0,0,0,0],
     [0xe75be4523d72a6e6,0xf2af7197bc3e376f,0xa219d8832264f7c4,0x2041020810201cd1,0xd18908376e56f84b,0xef8a0e07b8bcdaf5,0x10d143261334864a,0x9a33cb4933106d67,0x40bf781ffc8f2d71,0x33f05371a8f8edfc,1,0x54d5626657770786,0,0,0,0]),
    ("wave75_k0",
     [0xc9acad70c7ec481b,0xb7ff8d81f64f8e02,0x904b3db0f7d45ed5,0xfefbf7dfbf7e5fbc,0xc7f423d61763089e,0x55e0fd450f4c7643,0xa14d9585845f4784,0x04615df684a588bb,0x1f2a7a1bfaf8ca41,0xb1b4342c70c5fa74,1,0x5555666677778888,0,0,0,0],
     [0xc9acad70c7ec481b,0xb7ff8d81f64f8e02,0x904b3db0f7d45ed5,0x00fc07e03f8063c4,0x7872d5e1a6dae4c6,0xe9682bcbca3caccd,0x9fcda80b7f64438c,0xdaa120803aa784ab,0x6aa7d6106b7aaa21,0xb1b4342c70c5fa74,1,0x53555665f7758480,0,0,0,0]),
]

winners = []
for name, m1, m2 in bases:
    print(f"\n=== OPTIMIZING {name} (FREE w6 -> dW[21], FREE w7 -> dW[22]) ===")
    dW5 = (m2[5] - m1[5]) & M64; dW6 = (m2[6] - m1[6]) & M64
    w6, dw21, k21 = min_naf_w(dW6, dW5, name+"_dw21")
    # Advance to step 7 with new w6!
    s1 = list(H0); s2 = list(H0)
    for t in range(6): s1 = step64(s1, K512[t], m1[t]); s2 = step64(s2, K512[t], m2[t])
    s1 = step64(s1, K512[6], w6); s2 = step64(s2, K512[6], (w6+dW6)&M64)
    b1_7 = (s1[7] + S1_64(s1[4]) + Ch64(s1[4],s1[5],s1[6]) + K512[7]) & M64
    b2_7 = (s2[7] + S1_64(s2[4]) + Ch64(s2[4],s2[5],s2[6]) + K512[7]) & M64
    dW7 = (b1_7 - b2_7) & M64
    w7, dw22, k22 = min_naf_w(dW7, dW6, name+"_dw22")
    # Close step 8 and step 9!
    s1_8 = step64(s1, K512[7], w7); s2_8 = step64(s2, K512[7], (w7+dW7)&M64)
    M8 = s1_8[4] ^ s2_8[4]
    b1_8 = (s1_8[7] + S1_64(s1_8[4]) + Ch64(s1_8[4],s1_8[5],s1_8[6]) + K512[8]) & M64
    b2_8 = (s2_8[7] + S1_64(s2_8[4]) + Ch64(s2_8[4],s2_8[5],s2_8[6]) + K512[8]) & M64
    dW8 = (b1_8 - b2_8) & M64
    w8 = (-(s1_8[3] + b1_8)) & M64
    s1_9 = step64(s1_8, K512[8], w8)
    b1_9 = (s1_9[7] + S1_64(s1_9[4]) + Ch64(s1_9[4],s1_9[5],s1_9[6]) + K512[9]) & M64
    w9 = (M8 - (s1_9[3] + b1_9)) & M64
    nm1 = m1[:6] + [w6, w7, w8, w9] + m1[10:]
    nm2 = m2[:6] + [(w6+dW6)&M64, (w7+dW7)&M64, (w8+dW8)&M64, w9] + m2[10:]
    assert sha512_compress(nm1, 21) == sha512_compress(nm2, 21), "21-step closure failed!"
    # Check 22-step matching bits!
    h22_1, h22_2 = sha512_compress(nm1, 22), sha512_compress(nm2, 22)
    hw22 = sum((h22_1[i]^h22_2[i]).bit_count() for i in range(8))
    print(f"  [VERIFIED 21-STEP FULL 512/512 COLLISION!] naf(dW21)={k21}, naf(dW22)={k22}, 22-step matching={512-hw22}/512 (hw={hw22})", flush=True)
    winners.append({"name": name, "k21": k21, "k22": k22, "dw21": f"0x{dw21:016x}", "dw22": f"0x{dw22:016x}",
                    "hw22": hw22, "m1": [f"0x{v:016x}" for v in nm1], "m2": [f"0x{v:016x}" for v in nm2]})

json.dump(winners, open("/home/devon/overnight_bt/wave95h_sha512_min_naf_winners.json", "w"), indent=2)
