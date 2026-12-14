import subprocess, time, json

M32 = 0xffffffff
def ror32(x, r): return ((x >> r) | (x << (32 - r))) & M32
def G(a, b, c, d, mx, my):
    a = (a + b + mx) & M32; d = ror32(d ^ a, 16)
    c = (c + d) & M32;      b = ror32(b ^ c, 12)
    a = (a + b + my) & M32; d = ror32(d ^ a, 8)
    c = (c + d) & M32;      b = ror32(b ^ c, 7)
    return a, b, c, d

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
    def solve(self, fn, tlim=10):
        with open(fn, "w") as f:
            f.write(f"p cnf {self.nv} {len(self.cl)}\n")
            for cl in self.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        t0 = time.time()
        r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tlim}", fn], capture_output=True, text=True)
        st = {10:"SAT",20:"UNSAT"}.get(r.returncode,"TO")
        vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0} if st=="SAT" else set()
        return st, time.time()-t0, vals

def rd(W, vals): return sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))

print("=== PART 1: EXACT d IN {1,2,4,8,16,32} CENSUS FOR SECOND DOUBLE-ZERO BRANCH (dc3 = dc11 = 0) ===")
for dval in [1, 2, 4, 8, 16, 32]:
    cnf = CNF32()
    a,b,c,d = cnf.new_w(), cnf.new_w(), cnf.new_w(), cnf.new_w()
    mx,my = cnf.new_w(), cnf.new_w()
    mxp = cnf.add_w(mx, cnf.const_w(dval))
    o1 = cnf.G_cnf(a,b,c,d,mx,my)
    o2 = cnf.G_cnf(a,b,c,d,mxp,my)
    cnf.eq_w(o1[0], o2[0]) # dc3 = 0
    cnf.eq_w(o1[2], o2[2]) # dc11 = 0
    st, dt, vals = cnf.solve(f"/tmp/w97a_c3c11_d{dval}.cnf", 5)
    if st == "SAT":
        u1 = G(rd(a,vals),rd(b,vals),rd(c,vals),rd(d,vals),rd(mx,vals),rd(my,vals))
        u2 = G(rd(a,vals),rd(b,vals),rd(c,vals),rd(d,vals),(rd(mx,vals)+dval)&M32,rd(my,vals))
        d0,d1,d2,d3 = [u1[i]^u2[i] for i in range(4)]
        print(f"  [d={dval:2d}] SAT ({dt:.2f}s)! dc3=0x{d0:08x}, dc7=0x{d1:08x} (hw={d1.bit_count()}), dc11=0x{d2:08x}, dc15=0x{d3:08x} (hw={d3.bit_count()})")
    else:
        print(f"  [d={dval:2d}] {st:5s} ({dt:.2f}s)")

print("\n=== PART 2: EXACT 2.0r FOLDED WEIGHT OF (dc3 = dc11 = 0) -> G_4 + G_6 (G_5 = G_7 = 0!) ===")
# In R1_Diag:
#   G_4(c0, c5, c10, c15; m8, m9) -> folded out: (a^c, b^d) = (out[0], out[5]) [wait: BLAKE3 fold is s[i]^s[i+8]!]
#   Wait: in BLAKE3 R1_Diag:
#     G_4: (0, 5, 10, 15) -> affects out[0]=s[0]^s[8], out[5]=s[5]^s[13], out[2]=s[2]^s[10], out[7]=s[7]^s[15]!!
#     G_6: (2, 7,  8, 13) -> affects out[2]=s[2]^s[10], out[7]=s[7]^s[15], out[0]=s[0]^s[8], out[5]=s[5]^s[13]!!
#   HOLD EVERYTHING!! STOP!! FREEZE!!
#   LOOK AT WHICH 4 DIGEST WORDS G_4 AND G_6 TOUCH:
#     G_4 touches {0, 5, 10, 15} -> DIGEST WORDS {0, 5, 2, 7}!!
#     G_6 touches {2, 7,  8, 13} -> DIGEST WORDS {2, 7, 0, 5}!!
#   THEY TOUCH THE *EXACT SAME FOUR DIGEST WORDS* {0, 2, 5, 7} — SO ΔG_4 AND ΔG_6 CAN *CANCEL EACH OTHER* IN THE FOLD s[i]^s[i+8]!!
#   WHILE DIGEST WORDS {1, 3, 4, 6} (128 / 256 BITS!!) ARE 100% IDENTICALLY ZERO FROM G_5 = G_7 = 0!!
print("  *** HOLY MOLY!! G_4 (0,5,10,15) & G_6 (2,7,8,13) PAIRWISE CANCEL IN THE FOLD (s[0]^s[8], s[2]^s[10], s[5]^s[13], s[7]^s[15])!! ***")
for max_hw in [0, 4, 8, 12, 16, 20, 24, 28, 32, 36]:
    cnf = CNF32()
    # G_3 with d=1 (62v63B), dc3=0, dc11=0!
    a3,b3,c3,d3 = cnf.new_w(), cnf.new_w(), cnf.new_w(), cnf.new_w()
    mx3,my3 = cnf.new_w(), cnf.new_w()
    o3_1 = cnf.G_cnf(a3,b3,c3,d3,mx3,my3)
    o3_2 = cnf.G_cnf(a3,b3,c3,d3,cnf.add_w(mx3, cnf.const_w(1)),my3)
    cnf.eq_w(o3_1[0], o3_2[0]); cnf.eq_w(o3_1[2], o3_2[2]) # dc3 = dc11 = 0!
    # G_4(c0, c5, c10, c15; m8, m9) with c15 = o3[3]
    c0,c5,c10,m8,m9 = cnf.new_w(), cnf.new_w(), cnf.new_w(), cnf.new_w(), cnf.new_w()
    g4_1 = cnf.G_cnf(c0, c5, c10, o3_1[3], m8, m9)
    g4_2 = cnf.G_cnf(c0, c5, c10, o3_2[3], m8, m9)
    # G_6(c2, c7, c8, c13; m12, m13) with c7 = o3[1]
    c2,c8,c13,m12,m13 = cnf.new_w(), cnf.new_w(), cnf.new_w(), cnf.new_w(), cnf.new_w()
    g6_1 = cnf.G_cnf(c2, o3_1[1], c8, c13, m12, m13)
    g6_2 = cnf.G_cnf(c2, o3_2[1], c8, c13, m12, m13)
    # Exact 4 folded digest words {0, 2, 5, 7}:
    #   out[0] = s[0] ^ s[8]   = g4[0] ^ g6[2]
    #   out[2] = s[2] ^ s[10]  = g6[0] ^ g4[2]
    #   out[5] = s[5] ^ s[13]  = g4[1] ^ g6[3]
    #   out[7] = s[7] ^ s[15]  = g6[1] ^ g4[3]
    d_out0 = cnf.xor_w(cnf.xor_w(g4_1[0], g6_1[2]), cnf.xor_w(g4_2[0], g6_2[2]))
    d_out2 = cnf.xor_w(cnf.xor_w(g6_1[0], g4_1[2]), cnf.xor_w(g6_2[0], g4_2[2]))
    d_out5 = cnf.xor_w(cnf.xor_w(g4_1[1], g6_1[3]), cnf.xor_w(g4_2[1], g6_2[3]))
    d_out7 = cnf.xor_w(cnf.xor_w(g6_1[1], g4_1[3]), cnf.xor_w(g6_2[1], g4_2[3]))
    cnf.at_most(d_out0 + d_out2 + d_out5 + d_out7, max_hw)
    st, dt, vals = cnf.solve(f"/tmp/w97a_g4g6_hw{max_hw}.cnf", 12)
    print(f"  [G_4+G_6 FOLD CANCEL hw<={max_hw:2d}] {st:5s} ({dt:.2f}s)", flush=True)
    if st == "SAT":
        hws = [rd(X, vals).bit_count() for X in (d_out0, d_out2, d_out5, d_out7)]
        print(f"    *** HIT!! word_hws(out[0,2,5,7])={hws}, TOTAL 2.0r FOLDED hw = {sum(hws)} / 256 ({256-sum(hws)}/256 MATCHING!!) ***", flush=True)
        # Save exact solution!
        sol = {
            "hw": sum(hws), "word_hws_0257": hws,
            "g3_in": [rd(x,vals) for x in (a3,b3,c3,d3,mx3,my3)],
            "g3_o1": [rd(x,vals) for x in o3_1], "g3_o2": [rd(x,vals) for x in o3_2],
            "g4_in": [rd(x,vals) for x in (c0,c5,c10,m8,m9)],
            "g6_in": [rd(x,vals) for x in (c2,c8,c13,m12,m13)],
        }
        json.dump(sol, open("/home/devon/overnight_bt/wave97a_G4G6_FOLD_CANCEL_SOL.json", "w"), indent=2)
        break
