import time, json, subprocess

M64 = (1<<64)-1
def ror64(x, n): return ((x>>n)|(x<<(64-n))) & M64
def s0_64(x): return ror64(x,1) ^ ror64(x,8) ^ (x>>7)
def s1_64(x): return ror64(x,19) ^ ror64(x,61) ^ (x>>6)
def expand_512(W16):
    W = list(W16)
    for t in range(16, 40):
        W.append((s1_64(W[t-2]) + W[t-7] + s0_64(W[t-15]) + W[t-16]) & M64)
    return W
def naf_w64(d):
    d &= M64
    if d == 0: return 0
    best = 999
    for v in (d, (-d) & M64):
        c = 0
        while v:
            if v & 1:
                if v & 2: v += 1
                else: v -= 1
                c += 1
            v >>= 1
        if c < best: best = c
    return best

d = json.load(open("/home/devon/overnight_bt/wave95_VERIFIED_SHA512_WORLD_RECORDS.json"))
r31 = d["record_31step_dw23_dw25_zero"]
m1 = [int(x, 16) for x in r31["m1"]]
m2 = [int(x, 16) for x in r31["m2"]]
W1 = expand_512(m1); W2 = expand_512(m2)
print("=== WAVE 95 SHA-512 WITNESS dW[0..28] ===", flush=True)
for t in range(29):
    dw = (W2[t] - W1[t]) & M64
    dx = W2[t] ^ W1[t]
    print(f"  t={t:2d}: W1={W1[t]:016x} dW_mod={dw:016x} (naf={naf_w64(dw):2d}) dW_xor={dx:016x} (hw={bin(dx).count('1'):2d})", flush=True)

# CHECK ORTHOGONALITY OF W[15] ON W[0..25]!
# Let's see what changing W[15] by +delta (same in m1 and m2) affects!
d15 = 0x123456789abcdef0
m1t = list(m1); m2t = list(m2); m1t[15] = (m1t[15]+d15)&M64; m2t[15] = (m2t[15]+d15)&M64
W1t = expand_512(m1t); W2t = expand_512(m2t)
changed = [t for t in range(29) if ((W2t[t]-W1t[t])&M64) != ((W2[t]-W1[t])&M64)]
print(f"\nChanging W[15] (same in M1,M2) changes dW at steps: {changed}!", flush=True)
print(f"  (dW[22] = {(W2[22]-W1[22])&M64:016x}; C24 = dW[8]+d(s0(W[9])) = {((W2[8]-W1[8]) + (s0_64(W2[9])-s0_64(W1[9])))&M64:016x})", flush=True)

# Also check W[12], W[13] orthogonality!
for idx in (12, 13, 14, 15):
    a = list(m1); b = list(m2); a[idx] = (a[idx]+d15)&M64; b[idx] = (b[idx]+d15)&M64
    Wa = expand_512(a); Wb = expand_512(b)
    ch = [t for t in range(29) if ((Wb[t]-Wa[t])&M64) != ((W2[t]-W1[t])&M64)]
    print(f"  Changing W[{idx:2d}] changes dW at steps: {ch}", flush=True)

# NOW USE KISSAT TO SOLVE: s1_64(W22 + dW22) - s1_64(W22) + C24 == target (0, MSB, or min-NAF)!
class CNF:
    def __init__(self):
        self.nv = 1; self.T = 1; self.F = -1; self.cl = [[1]]
    def new(self): self.nv += 1; return self.nv
    def eq(self, a, b):
        if a == b: return
        self.cl.append([-a, b]); self.cl.append([a, -b])
    def xor2(self, a, b):
        if a == self.F: return b
        if b == self.F: return a
        if a == self.T: return -b
        if b == self.T: return -a
        if a == b: return self.F
        if a == -b: return self.T
        z = self.new()
        self.cl.extend([[-a,-b,-z],[a,b,-z],[a,-b,z],[-a,b,z]])
        return z
    def xor3(self, a, b, c): return self.xor2(self.xor2(a, b), c)
    def and2(self, a, b):
        if a == self.F or b == self.F: return self.F
        if a == self.T: return b
        if b == self.T: return a
        z = self.new()
        self.cl.extend([[-a,-b,z],[a,-z],[b,-z]])
        return z
    def maj3(self, a, b, c):
        # (a&b) | (a&c) | (b&c)
        z = self.new()
        self.cl.extend([[-a,-b,z],[-a,-c,z],[-b,-c,z],[a,b,-z],[a,c,-z],[b,c,-z]])
        return z
    def add_const(self, x, c_val):
        out = []; carry = self.F
        for i in range(64):
            cb = self.T if ((c_val>>i)&1) else self.F
            out.append(self.xor3(x[i], cb, carry))
            if i < 63: carry = self.maj3(x[i], cb, carry)
        return out
    def add_vec(self, x, y):
        out = []; carry = self.F
        for i in range(64):
            out.append(self.xor3(x[i], y[i], carry))
            if i < 63: carry = self.maj3(x[i], y[i], carry)
        return out
    def s1_vec(self, x):
        return [self.xor3(x[(i+19)%64], x[(i+61)%64], x[i+6] if i+6<64 else self.F) for i in range(64)]

dW22 = (W2[22] - W1[22]) & M64
C24 = ((W2[8] - W1[8]) + (s0_64(W2[9]) - s0_64(W1[9]))) & M64
print(f"\n=== KISSAT EXACT SEARCH FOR W[22] (via free W[15]!) -> dW[24] == TARGET ===", flush=True)
targets = [
    ("ZERO (0x0)", 0),
    ("MSB (1<<63)", 1<<63),
    ("+1", 1),
    ("-1", M64),
]
# Also test ALL 128 single-bit +-2^b targets!
for name, tgt in targets:
    cnf = CNF()
    x = [cnf.new() for _ in range(64)]
    xp = cnf.add_const(x, dW22)
    s1x = cnf.s1_vec(x); s1xp = cnf.s1_vec(xp)
    # Check: s1(x) + (tgt - C24) == s1(x + dW22)!!
    need = (tgt - C24) & M64
    lhs = cnf.add_const(s1x, need)
    for i in range(64): cnf.eq(lhs[i], s1xp[i])
    fn = f"/tmp/w103a_dw24_{name[:3]}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=10", fn], capture_output=True, text=True)
    st = {10:"SAT", 20:"UNSAT"}.get(r.returncode, "TO")
    print(f"  dW[24] == {name:14s}: {st:5s} in {time.time()-t0:.3f}s", flush=True)
    if st == "SAT":
        vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        w22 = sum((1<<i) for i in range(64) if x[i] in vals)
        w15_new = (m1[15] + (w22 - W1[22])) & M64
        m1n = list(m1); m2n = list(m2); m1n[15] = w15_new; m2n[15] = w15_new
        W1n = expand_512(m1n); W2n = expand_512(m2n)
        print(f"    *** BOOM!! W15_new={w15_new:016x} -> VERIFIED dW[23]={((W2n[23]-W1n[23])&M64):016x}, dW[24]={((W2n[24]-W1n[24])&M64):016x}, dW[25]={((W2n[25]-W1n[25])&M64):016x}, dW[26]={((W2n[26]-W1n[26])&M64):016x} (naf26={naf_w64((W2n[26]-W1n[26])&M64)})!! ***", flush=True)

# ALSO scan ALL 128 +-2^b single-bit targets for dW[24] if ZERO/MSB weren't SAT!
print("\nScanning ALL 128 single-bit +-2^b targets for dW[24] via free W[15]:", flush=True)
hits = []
for b in range(64):
    for sgn in (1, -1):
        tgt = (1<<b) if sgn == 1 else (M64 - (1<<b) + 1) & M64
        cnf = CNF()
        x = [cnf.new() for _ in range(64)]
        xp = cnf.add_const(x, dW22)
        s1x = cnf.s1_vec(x); s1xp = cnf.s1_vec(xp)
        lhs = cnf.add_const(s1x, (tgt - C24) & M64)
        for i in range(64): cnf.eq(lhs[i], s1xp[i])
        fn = "/tmp/w103a_1b.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
        r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=2", fn], capture_output=True, text=True)
        if r.returncode == 10:
            vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
            w22 = sum((1<<i) for i in range(64) if x[i] in vals)
            w15_new = (m1[15] + (w22 - W1[22])) & M64
            hits.append((b, sgn, w15_new, tgt))
            print(f"  *** HIT!! dW[24] = {'+' if sgn>0 else '-'}2^{b:2d} ({tgt:016x}) | W[15]={w15_new:016x}!! ***", flush=True)
print(f"Total NAF==1 dW[24] hits via free W[15]: {len(hits)} / 128!", flush=True)
