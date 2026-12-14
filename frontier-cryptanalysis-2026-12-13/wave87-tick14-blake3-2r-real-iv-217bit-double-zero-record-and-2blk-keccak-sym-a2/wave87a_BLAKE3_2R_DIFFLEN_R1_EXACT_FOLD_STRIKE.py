import time, subprocess, os, json

class CNF:
    def __init__(self): self.nv = 1; self.cl = [[1]]; self.T = 1; self.F = -1
    def new(self): self.nv += 1; return self.nv
    def new_w(self): return [self.new() for _ in range(32)]
    def const_w(self, val): return [self.T if ((val>>i)&1) else self.F for i in range(32)]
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
    def xor_w(self, A, B): return [self.xor2(A[i], B[i]) for i in range(32)]
    def ror_w(self, A, r): return A[r:] + A[:r]
    def eq_w(self, A, B):
        for i in range(32): self.cl.extend([[-A[i], B[i]], [A[i], -B[i]]])
    def add_w(self, A, B):
        S = []; c = self.F
        for i in range(32):
            x = self.xor2(A[i], B[i])
            s = self.xor2(x, c)
            S.append(s)
            if i < 31:
                c = self.or2(self.and2(A[i], B[i]), self.and2(c, x))
        return S
    def add3_w(self, A, B, C): return self.add_w(self.add_w(A, B), C)
    def G(self, a, b, c, d, mx, my):
        a = self.add3_w(a, b, mx)
        d = self.ror_w(self.xor_w(d, a), 16)
        c = self.add_w(c, d)
        b = self.ror_w(self.xor_w(b, c), 12)
        a = self.add3_w(a, b, my)
        d = self.ror_w(self.xor_w(d, a), 8)
        c = self.add_w(c, d)
        b = self.ror_w(self.xor_w(b, c), 7)
        return a, b, c, d
    def at_most(self, lits, k):
        lits = [l for l in lits if l != self.F]
        n = len(lits)
        if k >= n: return
        if k == 0:
            for l in lits: self.cl.append([-l])
            return
        # Sinz sequential counter
        s = [[self.new() for _ in range(k)] for _ in range(n-1)]
        self.cl.append([-lits[0], s[0][0]])
        for j in range(1, k): self.cl.append([-s[0][j]])
        for i in range(1, n-1):
            self.cl.append([-lits[i], s[i][0]])
            self.cl.append([-s[i-1][0], s[i][0]])
            for j in range(1, k):
                self.cl.append([-lits[i], -s[i-1][j-1], s[i][j]])
                self.cl.append([-s[i-1][j], s[i][j]])
            self.cl.append([-lits[i], -s[i-1][k-1]])
        self.cl.append([-lits[n-1], -s[n-2][k-1]])

def test_r1_fold(d_val, mode, max_hw, tlim=25, seed=87):
    """
    Exact bit-exact SAT model of Round 1 (R1_Col + R1_Diag) starting from ΔD_0 == 0
    with Δm[4] = +d_val (mod 2^32) and Δm[5] = -d_val (mod 2^32), all other Δm[i] = 0!
    mode in {"even_half" (H0,H2,H5,H7), "odd_half" (H1,H3,H4,H6), "full_256", "g5_cancel"}
    """
    cnf = CNF()
    # Notice: in R1_Col, ONLY G_3(3,7,11,15; m[4], m[13]) has a nonzero difference!
    # The other 12 words c[0,1,2,4,5,6,8,9,10,12,13,14] are IDENTICAL on lanes A and B (free 32-bit vars!).
    c = [cnf.new_w() for _ in range(16)] # c[3,7,11,15] are input to G_3 (D0[3,7,11,15]); others are post-R1_Col identical words!
    m4A = cnf.new_w(); m13 = cnf.new_w()
    m4B = cnf.add_w(m4A, cnf.const_w(d_val))
    c3A, c7A, c11A, c15A = cnf.G(c[3], c[7], c[11], c[15], m4A, m13)
    c3B, c7B, c11B, c15B = cnf.G(c[3], c[7], c[11], c[15], m4B, m13)

    # Now R1_Diag:
    # G_4(0, 5, 10, 15; m[1], m[11])
    # G_5(1, 6, 11, 12; m[12], m[5])  <-- Δm[5] = -d_val!!
    # G_6(2, 7, 8, 13; m[9], m[14])
    # G_7(3, 4, 9, 14; m[15], m[8])
    diff_bits = []
    if mode in ("even_half", "full_256"):
        m1, m11, m9, m14 = cnf.new_w(), cnf.new_w(), cnf.new_w(), cnf.new_w()
        d0A, d5A, d10A, d15A = cnf.G(c[0], c[5], c[10], c15A, m1, m11)
        d0B, d5B, d10B, d15B = cnf.G(c[0], c[5], c[10], c15B, m1, m11)
        d2A, d7A, d8A,  d13A = cnf.G(c[2], c7A,  c[8],  c[13], m9, m14)
        d2B, d7B, d8B,  d13B = cnf.G(c[2], c7B,  c[8],  c[13], m9, m14)
        for (aA, bA, aB, bB) in [(d0A, d8A, d0B, d8B), (d2A, d10A, d2B, d10B),
                                  (d5A, d13A, d5B, d13B), (d7A, d15A, d7B, d15B)]:
            hA = cnf.xor_w(aA, bA); hB = cnf.xor_w(aB, bB)
            diff_bits.extend(cnf.xor_w(hA, hB))
    if mode in ("odd_half", "full_256", "g5_cancel"):
        m12, m5A = cnf.new_w(), cnf.new_w()
        m5B = cnf.add_w(m5A, cnf.const_w((1<<32) - d_val))
        d1A, d6A, d11A, d12A = cnf.G(c[1], c[6], c11A, c[12], m12, m5A)
        d1B, d6B, d11B, d12B = cnf.G(c[1], c[6], c11B, c[12], m12, m5B)
        if mode == "g5_cancel":
            for (xA, xB) in [(d1A, d1B), (d6A, d6B), (d11A, d11B), (d12A, d12B)]:
                diff_bits.extend(cnf.xor_w(xA, xB))
        else:
            m15, m8 = cnf.new_w(), cnf.new_w()
            d3A, d4A, d9A, d14A = cnf.G(c3A, c[4], c[9], c[14], m15, m8)
            d3B, d4B, d9B, d14B = cnf.G(c3B, c[4], c[9], c[14], m15, m8)
            for (aA, bA, aB, bB) in [(d1A, d9A, d1B, d9B), (d3A, d11A, d3B, d11B),
                                      (d4A, d12A, d4B, d12B), (d6A, d14A, d6B, d14B)]:
                hA = cnf.xor_w(aA, bA); hB = cnf.xor_w(aB, bB)
                diff_bits.extend(cnf.xor_w(hA, hB))

    cnf.at_most(diff_bits, max_hw)
    fn = f"/tmp/w87a_{mode}_d{d_val}_hw{max_hw}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tlim}", fn],
                         capture_output=True, text=True)
    dt = time.time() - t0
    st = {10: "SAT", 20: "UNSAT"}.get(res.returncode, "TO")
    print(f"  [d={d_val:2d} | {mode:10s} | hw<={max_hw:2d}] {st:5s} in {dt:5.2f}s (vars={cnf.nv}, cl={len(cnf.cl)})", flush=True)
    return st, dt

if __name__ == "__main__":
    print("=== WAVE 87A: BLAKE3 DIFFERENT-LENGTH 2.0-ROUND (R1_Col + R1_Diag) EXACT BIT-LEVEL FOLD STRIKE ===")
    for mode in ["g5_cancel", "even_half", "odd_half"]:
        for hw in [0, 4, 8, 12]:
            st, _ = test_r1_fold(1, mode, hw, tlim=15)
            if st == "SAT": break
    print("--- Testing full_256 (ALL 256 folded output bits at 2.0 rounds!) ---")
    for hw in [0, 16, 24, 32, 40]:
        st, _ = test_r1_fold(1, "full_256", hw, tlim=20)
        if st == "SAT": break
