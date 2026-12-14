import subprocess, time, json
from concurrent.futures import ProcessPoolExecutor, as_completed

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

def run_seed(args):
    fn, seed, tlim = args
    t0 = time.time()
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tlim}", fn],
                       capture_output=True, text=True)
    return seed, r.returncode, time.time() - t0, r.stdout if r.returncode == 10 else ""

def build_cnf(max_hw, fn):
    # Wait: fix o3_1[1], o3_2[1] (c7, c7^0xffffffff) & o3_1[3], o3_2[3] (c15, c15^0xffffffff) directly from wave97a's G_3!
    # Wait: c7 and c15 ONLY need c7' = c7 ^ 0xffffffff (= ~c7) and c15' = c15 ^ 0xffffffff (= ~c15) — MUCH smaller CNF (2 G's instead of 3!)
    # AND we ALSO verify G_3 exists for the exact (c7, c15)! Better: keep G_3 inside so it's 100% self-contained!
    cnf = CNF32()
    a3,b3,c3,d3 = cnf.new_w(), cnf.new_w(), cnf.new_w(), cnf.new_w()
    mx3,my3 = cnf.new_w(), cnf.new_w()
    o3_1 = cnf.G_cnf(a3,b3,c3,d3,mx3,my3)
    o3_2 = cnf.G_cnf(a3,b3,c3,d3,cnf.add_w(mx3, cnf.const_w(1)),my3)
    cnf.eq_w(o3_1[0], o3_2[0]); cnf.eq_w(o3_1[2], o3_2[2])
    c0,c5,c10,m8,m9 = cnf.new_w(), cnf.new_w(), cnf.new_w(), cnf.new_w(), cnf.new_w()
    g4_1 = cnf.G_cnf(c0, c5, c10, o3_1[3], m8, m9)
    g4_2 = cnf.G_cnf(c0, c5, c10, o3_2[3], m8, m9)
    c2,c8,c13,m12,m13 = cnf.new_w(), cnf.new_w(), cnf.new_w(), cnf.new_w(), cnf.new_w()
    g6_1 = cnf.G_cnf(c2, o3_1[1], c8, c13, m12, m13)
    g6_2 = cnf.G_cnf(c2, o3_2[1], c8, c13, m12, m13)
    d_out0 = cnf.xor_w(cnf.xor_w(g4_1[0], g6_1[2]), cnf.xor_w(g4_2[0], g6_2[2]))
    d_out2 = cnf.xor_w(cnf.xor_w(g6_1[0], g4_1[2]), cnf.xor_w(g6_2[0], g4_2[2]))
    d_out5 = cnf.xor_w(cnf.xor_w(g4_1[1], g6_1[3]), cnf.xor_w(g4_2[1], g6_2[3]))
    d_out7 = cnf.xor_w(cnf.xor_w(g6_1[1], g4_1[3]), cnf.xor_w(g6_2[1], g4_2[3]))
    cnf.at_most(d_out0 + d_out2 + d_out5 + d_out7, max_hw)
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    return dict(g3=(a3,b3,c3,d3,mx3,my3), o3_1=o3_1, o3_2=o3_2,
                g4=(c0,c5,c10,m8,m9), g6=(c2,c8,c13,m12,m13),
                outs=(d_out0,d_out2,d_out5,d_out7))

if __name__ == "__main__":
    rd = lambda W, vals: sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
    for max_hw in [0, 2, 4, 6]:
        fn = f"/tmp/w97b_hw{max_hw}.cnf"
        vmap = build_cnf(max_hw, fn)
        print(f"=== 32-SEED PARALLEL KISSAT HUNT FOR G_4+G_6 FOLD CANCEL hw <= {max_hw} (20s/seed) ===", flush=True)
        hit = None
        with ProcessPoolExecutor(max_workers=32) as ex:
            futs = [ex.submit(run_seed, (fn, 9700 + s, 20)) for s in range(32)]
            for fut in as_completed(futs):
                seed, rc, dt, out = fut.result()
                if rc == 10 and hit is None:
                    hit = (seed, dt, out)
                    for f2 in futs: f2.cancel()
                    break
                elif rc == 20:
                    print(f"  *** [hw <= {max_hw}] PROVEN UNSAT by seed={seed} in {dt:.2f}s! ***", flush=True)
                    hit = ("UNSAT", dt, "")
                    for f2 in futs: f2.cancel()
                    break
        if hit and hit[0] != "UNSAT":
            seed, dt, out = hit
            vals = {int(t) for ln in out.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
            hws = [rd(X, vals).bit_count() for X in vmap["outs"]]
            print(f"  *** BOOM!! [hw <= {max_hw}] SAT (seed={seed}, {dt:.2f}s)!! word_hws={hws}, TOTAL hw = {sum(hws)} / 256 ({256-sum(hws)}/256 MATCHING!!) ***", flush=True)
            sol = {
                "hw": sum(hws), "word_hws_0257": hws,
                "g3_in": [rd(x,vals) for x in vmap["g3"]],
                "g3_o1": [rd(x,vals) for x in vmap["o3_1"]], "g3_o2": [rd(x,vals) for x in vmap["o3_2"]],
                "g4_in": [rd(x,vals) for x in vmap["g4"]],
                "g6_in": [rd(x,vals) for x in vmap["g6"]],
            }
            json.dump(sol, open(f"/home/devon/overnight_bt/wave97b_G4G6_HW{sum(hws)}_SOL.json", "w"), indent=2)
            if sum(hws) == 0: break
        elif not hit:
            print(f"  [hw <= {max_hw}] 32/32 seeds TO at 20s", flush=True)
