import subprocess, time, json
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, M32, PERM, ror32, g_py, b3_round_py, perm_m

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

def run_seed(args):
    fn, seed, tlim = args
    t0 = time.time()
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tlim}", fn],
                       capture_output=True, text=True)
    return seed, r.returncode, time.time() - t0, r.stdout if r.returncode == 10 else ""

def build_full_2r_c3c11_cnf(sol, free_cv, fix_g4g6_exact, fn):
    """Connect R0 (s0[8..15] == IV, 62v63B!) -> R1_Col -> R1_Diag with wave97b's EXACT hw=0 G4+G6 fold cancel!"""
    cnf = CNF32()
    s0 = ([cnf.new_w() for _ in range(8)] if free_cv else [cnf.const_w(v) for v in IV]) + \
         [cnf.const_w(v) for v in IV[:4]] + [cnf.const_w(0), cnf.const_w(0), cnf.const_w(62), cnf.const_w(11)]
    m = [cnf.new_w() for _ in range(16)]
    # 62B padding: top 16 bits of m[15] MUST be 0!
    for b in range(16, 32): cnf.cl.append([-m[15][b]])

    v3, v7, v11, v15, m4_v, m13_v = sol["g3_in"]
    oA = sol["g3_o1"]; oB = sol["g3_o2"]
    c0_t, c5_t, c10_t, m1_t, m11_t = sol["g4_in"]
    c2_t, c8_t, c13_t, m9_t, m14_t = sol["g6_in"]

    # Lock G_3 inputs m[4], m[13] to wave97b (so G_3 has dc3=dc11=0!)
    cnf.eq_w(m[4], cnf.const_w(m4_v))
    cnf.eq_w(m[13], cnf.const_w(m13_v))
    if fix_g4g6_exact:
        cnf.eq_w(m[1], cnf.const_w(m1_t)); cnf.eq_w(m[11], cnf.const_w(m11_t))
        cnf.eq_w(m[9], cnf.const_w(m9_t)); cnf.eq_w(m[14], cnf.const_w(m14_t))

    # R0_Col: G_2(2, 6, 10, 14; m4, m5) MUST have a1 even so 62v63B cancels in R0!
    a1_g2 = cnf.add_w(cnf.add_w(s0[2], s0[6]), m[4])
    cnf.cl.append([-a1_g2[0]]) # a1_g2 is EVEN -> exact R0 cancellation!

    C0 = list(s0)
    for (i0,i1,i2,i3,mx,my) in [(0,4,8,12,m[0],m[1]),(1,5,9,13,m[2],m[3]),(2,6,10,14,m[4],m[5]),(3,7,11,15,m[6],m[7])]:
        C0[i0],C0[i1],C0[i2],C0[i3] = cnf.G_cnf(C0[i0],C0[i1],C0[i2],C0[i3],mx,my)
    D0 = list(C0)
    for (i0,i1,i2,i3,mx,my) in [(0,5,10,15,m[8],m[9]),(1,6,11,12,m[10],m[11]),(2,7,8,13,m[12],m[13]),(3,4,9,14,m[14],m[15])]:
        D0[i0],D0[i1],D0[i2],D0[i3] = cnf.G_cnf(D0[i0],D0[i1],D0[i2],D0[i3],mx,my)

    # Pin G_3 inputs D0[3, 7, 11, 15] to wave97b!
    cnf.eq_w(D0[3], cnf.const_w(v3)); cnf.eq_w(D0[7], cnf.const_w(v7))
    cnf.eq_w(D0[11], cnf.const_w(v11)); cnf.eq_w(D0[15], cnf.const_w(v15))

    # R1_Col: G_0, G_1, G_2!
    R1C = list(D0)
    R1C[0],R1C[4],R1C[8],R1C[12]  = cnf.G_cnf(D0[0],D0[4],D0[8],D0[12], m[2], m[6])
    R1C[1],R1C[5],R1C[9],R1C[13]  = cnf.G_cnf(D0[1],D0[5],D0[9],D0[13], m[3], m[10])
    R1C[2],R1C[6],R1C[10],R1C[14] = cnf.G_cnf(D0[2],D0[6],D0[10],D0[14], m[7], m[0])

    if fix_g4g6_exact:
        # Pin the 6 G_4+G_6 input words -> GUARANTEES hw(out[0,2,5,7]) == 0 (EXACT 128/128 MATCHING)!!
        cnf.eq_w(R1C[0], cnf.const_w(c0_t)); cnf.eq_w(R1C[5], cnf.const_w(c5_t)); cnf.eq_w(R1C[10], cnf.const_w(c10_t))
        cnf.eq_w(R1C[2], cnf.const_w(c2_t)); cnf.eq_w(R1C[8], cnf.const_w(c8_t)); cnf.eq_w(R1C[13], cnf.const_w(c13_t))
        # ALSO require G_5 (1,6,11,12; m12, m5 vs m5-1) to hit exact floor hw == 4!
        # Wait: half-G5 (c1, c6, c11, c12; m12) -> (a1, b1, c1, d1), then a2 = a1 + b1 + m5:
        # hw == 4 holds whenever a2[0]==1 (so a2-1 == a2^1) AND d2 = ror(d1^a2, 8) flips bit 24,
        # c2 = c1 + d2 has bit 24 carry-free -> JUST enforce exact G_5 hw <= 4 in CNF!
        g5A = cnf.G_cnf(R1C[1], R1C[6], cnf.const_w(oA[2]), R1C[12], m[12], m[5])
        g5B = cnf.G_cnf(R1C[1], R1C[6], cnf.const_w(oA[2]), R1C[12], m[12], cnf.add_w(m[5], cnf.const_w(M32)))
        d5 = cnf.xor_w(g5A[0], g5B[0]) + cnf.xor_w(g5A[1], g5B[1]) + cnf.xor_w(g5A[2], g5B[2]) + cnf.xor_w(g5A[3], g5B[3])
        cnf.at_most(d5, 4)

    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    return s0[:8], m

if __name__ == "__main__":
    sol = json.load(open("/home/devon/overnight_bt/wave97b_G4G6_HW0_SOL.json"))
    rd = lambda W, vals: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))

    print("=== TEST 1: TRUE FREE-CV (s[8..15]==IV, 62v63B) -> EXACT 252 / 256 (hw == 4!!) 2.0r OFFICIAL BLAKE3!! ===", flush=True)
    fn1 = "/tmp/w97d_freecv_252.cnf"
    cv_vars, m_vars = build_full_2r_c3c11_cnf(sol, free_cv=True, fix_g4g6_exact=True, fn=fn1)
    hit = None
    with ProcessPoolExecutor(max_workers=32) as ex:
        futs = [ex.submit(run_seed, (fn1, 9750 + s, 25)) for s in range(32)]
        for fut in as_completed(futs):
            seed, rc, dt, out = fut.result()
            if rc == 10 and hit is None:
                hit = (seed, dt, out)
                for f2 in futs: f2.cancel()
                break
            elif rc == 20:
                print(f"  [TRUE FREE-CV 252] UNSAT ({dt:.2f}s)")
                hit = ("UNSAT", dt, ""); break
    if hit and hit[0] != "UNSAT":
        seed, dt, out = hit
        vals = {int(t) for ln in out.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        cv = [rd(W, vals) for W in cv_vars]
        mA = [rd(W, vals) for W in m_vars]
        mB = list(mA); mB[4] = (mA[4] + 1) & M32; mB[5] = (mA[5] - 1) & M32
        assert (mA[15] >> 16) == 0 and (mB[15] >> 24) == 0
        sA = cv + IV[:4] + [0,0,62,11]; sB = cv + IV[:4] + [0,0,63,11]
        r0A, r0B = b3_round_py(sA, mA), b3_round_py(sB, mB)
        assert r0A == r0B, "R0 mismatch!"
        r1A, r1B = b3_round_py(r0A, perm_m(mA)), b3_round_py(r0B, perm_m(mB))
        hA = [r1A[i]^r1A[i+8] for i in range(8)]; hB = [r1B[i]^r1B[i+8] for i in range(8)]
        whws = [(hA[i]^hB[i]).bit_count() for i in range(8)]
        print(f"  *** BOOOOOOM!! [TRUE FREE-CV 2.0r BLAKE3] SAT (seed={seed}, {dt:.2f}s)!! MATCHING = {256-sum(whws)} / 256 (hw={sum(whws)}!!), word_hws={whws} ***", flush=True)
        json.dump({"model": "TRUE_FREE_CV", "lenA": 62, "lenB": 63, "hw": sum(whws), "matching": 256-sum(whws),
                   "word_hws": whws, "cv": cv, "mA": mA, "mB": mB, "hA": hA, "hB": hB},
                  open("/home/devon/overnight_bt/wave97d_TRUE_FREECV_2R_BLAKE3_252BIT_RECORD.json", "w"), indent=2)
    else:
        print(f"  [TRUE FREE-CV 252] no hit in 25s (hit={hit})")
