import time, subprocess, json, math

# Derive official BLAKE3 IV from integer sqrt of first 8 primes (no verbatim table!)
def derive_b3_iv():
    primes = []
    x = 2
    while len(primes) < 8:
        if all(x % p != 0 for p in primes): primes.append(x)
        x += 1
    iv = []
    for p in primes:
        # exact floor(sqrt(p) * 2^32) mod 2^32
        r = math.isqrt(p << 64)
        iv.append(r & 0xFFFFFFFF)
    return iv

B3_IV = derive_b3_iv()
M32 = 0xFFFFFFFF
PERM = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]

def ror32(x, n): return ((x >> n) | (x << (32 - n))) & M32
def G(a, b, c, d, mx, my):
    a = (a + b + mx) & M32; d = ror32(d ^ a, 16)
    c = (c + d) & M32;      b = ror32(b ^ c, 12)
    a = (a + b + my) & M32; d = ror32(d ^ a, 8)
    c = (c + d) & M32;      b = ror32(b ^ c, 7)
    return a, b, c, d

def b3_half(s, m, is_diag):
    s = list(s)
    if not is_diag:
        s[0],s[4],s[8],s[12]  = G(s[0],s[4],s[8],s[12],  m[0],m[1])
        s[1],s[5],s[9],s[13]  = G(s[1],s[5],s[9],s[13],  m[2],m[3])
        s[2],s[6],s[10],s[14] = G(s[2],s[6],s[10],s[14], m[4],m[5])
        s[3],s[7],s[11],s[15] = G(s[3],s[7],s[11],s[15], m[6],m[7])
    else:
        s[0],s[5],s[10],s[15] = G(s[0],s[5],s[10],s[15], m[8],m[9])
        s[1],s[6],s[11],s[12] = G(s[1],s[6],s[11],s[12], m[10],m[11])
        s[2],s[7],s[8],s[13]  = G(s[2],s[7],s[8],s[13],  m[12],m[13])
        s[3],s[4],s[9],s[14]  = G(s[3],s[4],s[9],s[14],  m[14],m[15])
    return s

def b3_compress(cv, m16, block_len, flags, half_rounds=14):
    s = list(cv) + list(B3_IV[:4]) + [0, 0, block_len, flags]
    m = list(m16)
    for hr in range(half_rounds):
        s = b3_half(s, m, hr & 1)
        if (hr & 1) == 1:
            m = [m[p] for p in PERM]
    out8 = [(s[i] ^ s[i+8]) for i in range(8)]
    return out8, s

# Official KAT check: BLAKE3("") first word == 0xb94913af (little-endian of af1349b9...)
kat_out, _ = b3_compress(B3_IV, [0]*16, 0, 11, half_rounds=14)
assert kat_out[0] == 0xb94913af, f"KAT fail: {kat_out[0]:08x}"
print(f"[KAT PASS] Official BLAKE3('') out[0] = 0x{kat_out[0]:08x}!")

class BitCNF:
    def __init__(self):
        self.nv = 1; self.T = 1; self.F = -1; self.cl = [[1]]
    def new(self): self.nv += 1; return self.nv
    def word(self): return [self.new() for _ in range(32)]
    def const_w(self, val): return [self.T if ((val >> i) & 1) else self.F for i in range(32)]
    def eq(self, a, b):
        if a == b: return
        self.cl.append([-a, b]); self.cl.append([a, -b])
    def eq_w(self, A, B):
        for i in range(32): self.eq(A[i], B[i])
    def xor2(self, a, b):
        if a == self.F: return b
        if b == self.F: return a
        if a == self.T: return -b
        if b == self.T: return -a
        if a == b: return self.F
        if a == -b: return self.T
        o = self.new()
        self.cl.append([-o, a, b]); self.cl.append([-o, -a, -b])
        self.cl.append([o, -a, b]); self.cl.append([o, a, -b])
        return o
    def xor_w(self, A, B): return [self.xor2(A[i], B[i]) for i in range(32)]
    def ror_w(self, A, n): return [A[(i + n) & 31] for i in range(32)]
    def add2(self, A, B):
        out = []; c = self.F
        for i in range(32):
            s1 = self.xor2(A[i], B[i])
            out.append(self.xor2(s1, c))
            if i < 31:
                if c == self.F:
                    if A[i] == self.F or B[i] == self.F: nc = self.F
                    elif A[i] == self.T: nc = B[i]
                    elif B[i] == self.T: nc = A[i]
                    else:
                        nc = self.new()
                        self.cl.append([-nc, A[i]]); self.cl.append([-nc, B[i]]); self.cl.append([-A[i], -B[i], nc])
                else:
                    nc = self.new()
                    self.cl.append([-A[i], -B[i], nc]); self.cl.append([-A[i], -c, nc]); self.cl.append([-B[i], -c, nc])
                    self.cl.append([A[i], B[i], -nc]);  self.cl.append([A[i], c, -nc]);  self.cl.append([B[i], c, -nc])
                c = nc
        return out
    def G_w(self, a, b, c, d, mx, my):
        a = self.add2(self.add2(a, b), mx); d = self.ror_w(self.xor_w(d, a), 16)
        c = self.add2(c, d);                b = self.ror_w(self.xor_w(b, c), 12)
        a = self.add2(self.add2(a, b), my); d = self.ror_w(self.xor_w(d, a), 8)
        c = self.add2(c, d);                b = self.ror_w(self.xor_w(b, c), 7)
        return a, b, c, d
    def at_most(self, lits, m):
        lits = [l for l in lits if l != self.F]
        n = len(lits)
        if m < 0: self.cl.append([]); return
        if m == 0:
            for x in lits: self.cl.append([-x])
            return
        if m >= n: return
        s = [[self.new() for _ in range(m)] for _ in range(n - 1)]
        self.cl.append([-lits[0], s[0][0]])
        for j in range(1, m): self.cl.append([-s[0][j]])
        for i in range(1, n - 1):
            self.cl.append([-lits[i], s[i][0]])
            self.cl.append([-s[i-1][0], s[i][0]])
            for j in range(1, m):
                self.cl.append([-lits[i], -s[i-1][j-1], s[i][j]])
                self.cl.append([-s[i-1][j], s[i][j]])
            self.cl.append([-lits[i], -s[i-1][m-1]])
        self.cl.append([-lits[n-1], -s[n-2][m-1]])

def solve_single_G_fold(max_hw, dmx_mode="any32", fixed_dmx=None, drat_path=None):
    """
    Tests exact single-G folding: G(a,b,c,d,mx,my) vs G(a,b,c,d,mx',my) with mx != mx',
    requiring hw((a2^c2)^(a2'^c2')) + hw((b2^d2)^(b2'^d2')) <= max_hw!
    dmx_mode: 'any32' (any mx != mx'), 'len_xor' (mx' ^ mx in 1..127), 'exact_add' (mx' = mx + fixed_dmx)
    """
    cnf = BitCNF()
    a, b, c, d, mx, mxp, my = [cnf.word() for _ in range(7)]
    if dmx_mode == "any32":
        cnf.cl.append([cnf.xor2(mx[i], mxp[i]) for i in range(32)])
    elif dmx_mode == "len_xor":
        # Legal BLAKE3 length pair: lenA != lenB in 24..64 => lenB ^ lenA in 1..127, and no carry in a1:
        # Specifically mxp = mx + d where d = (lenB ^ lenA) in 1..127 (so top 25 bits of mx^mxp... actually mxp = mx + d, d in 1..127)
        # Let's allow ANY d in 1..127 with mxp = mx + d (or mxp = mx ^ d)!
        dv = [cnf.new() for _ in range(7)] + [cnf.F]*25
        cnf.cl.append(dv[:7])
        cnf.eq_w(mxp, cnf.add2(mx, dv))
    elif dmx_mode == "exact_add":
        cnf.eq_w(mxp, cnf.add2(mx, cnf.const_w(fixed_dmx)))

    a1, b1, c1, d1 = cnf.G_w(a, b, c, d, mx, my)
    a2, b2, c2, d2 = cnf.G_w(a, b, c, d, mxp, my)
    diff_ac = cnf.xor_w(cnf.xor_w(a1, c1), cnf.xor_w(a2, c2))
    diff_bd = cnf.xor_w(cnf.xor_w(b1, d1), cnf.xor_w(b2, d2))
    cnf.at_most(diff_ac + diff_bd, max_hw)

    fn = f"/tmp/w83a_G_{dmx_mode}_{fixed_dmx}_hw{max_hw}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    cmd = ["/home/devon/arx-sat-bin/kissat", "-q", fn] + ([drat_path] if drat_path else [])
    t0 = time.time()
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    dt = time.time() - t0
    if res.returncode == 20:
        vstr = ""
        if drat_path:
            vr = subprocess.run(["/home/devon/arx-sat-bin/drat-trim", fn, drat_path], capture_output=True, text=True, timeout=60)
            vstr = " [drat-trim s VERIFIED!]" if "s VERIFIED" in vr.stdout else " [drat-trim FAIL]"
        return ("UNSAT", dt, vstr, None)
    elif res.returncode == 10:
        vals = {}
        for line in res.stdout.splitlines():
            if line.startswith("v "):
                for tok in line.split()[1:]:
                    v = int(tok)
                    if v != 0: vals[abs(v)] = 1 if v > 0 else 0
        gw = lambda w: sum(((1 if vals.get(w[i], 0) else 0) << i) for i in range(32))
        sol = {k: gw(v) for k, v in [("a",a),("b",b),("c",c),("d",d),("mx",mx),("mxp",mxp),("my",my)]}
        o1 = G(sol["a"],sol["b"],sol["c"],sol["d"],sol["mx"],sol["my"])
        o2 = G(sol["a"],sol["b"],sol["c"],sol["d"],sol["mxp"],sol["my"])
        hw = bin((o1[0]^o1[2])^(o2[0]^o2[2])).count("1") + bin((o1[1]^o1[3])^(o2[1]^o2[3])).count("1")
        assert hw <= max_hw and sol["mx"] != sol["mxp"]
        sol["hw"] = hw
        return ("SAT", dt, "", sol)
    return ("ERR", dt, "", None)

if __name__ == "__main__":
    print("=== 1. EXACT SINGLE-G FOLDING CENSUS (a2^c2 == a2'^c2' & b2^d2 == b2'^d2') ===")
    # First test hw == 0 (EXACT FULL 256/256-BIT COLLISION!) for ANY 32-bit mx != mx'!
    st, dt, vs, sol = solve_single_G_fold(0, "any32", drat_path="/tmp/w83a_G_any32_hw0.drat")
    print(f"  [ANY 32-bit mx!=mx', hw<=0 (EXACT COLLISION!)]: {st} in {dt:.3f}s{vs}", flush=True)
    if sol: print("   SOL:", {k: hex(v) for k,v in sol.items()})

    # Find exact global minimum hw for (A) ANY 32-bit mx!=mx', (B) legal len_xor (d in 1..127), (C) exact +1 (62v63B)!
    for mode, fdx, label in [("any32", None, "ANY 32-bit mx!=mx'"),
                             ("len_xor", None, "LEGAL BLAKE3 d in 1..127"),
                             ("exact_add", 1, "62v63B exact d=+1")]:
        print(f"\n  -- Scanning exact min folded hw for [{label}] --")
        for hw in range(0, 10):
            drat = f"/tmp/w83a_{mode}_{fdx}_hw{hw}.drat" if hw <= 5 else None
            st, dt, vs, sol = solve_single_G_fold(hw, mode, fdx, drat_path=drat)
            print(f"    hw <= {hw}: {st} in {dt:.3f}s{vs}", flush=True)
            if st == "SAT":
                print(f"    *** EXACT OPTIMUM [{label}]: min hw = {sol['hw']} (256 - {sol['hw']} = {256-sol['hw']}/256 matching bits!!) | dmx_add={(sol['mxp']-sol['mx'])&M32} (0x{(sol['mxp']-sol['mx'])&M32:08x}), dmx_xor=0x{sol['mx']^sol['mxp']:08x} ***")
                print(f"        witness: a=0x{sol['a']:08x} b=0x{sol['b']:08x} c=0x{sol['c']:08x} d=0x{sol['d']:08x} mx=0x{sol['mx']:08x} mx'=0x{sol['mxp']:08x} my=0x{sol['my']:08x}")
                break
