import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor

# Exact Keccak-f[1600] L = pi o rho o theta (derived programmatically, zero verbatim tables!)
def _gen_rho():
    r = [[0]*5 for _ in range(5)]
    x, y = 1, 0
    for t in range(24):
        r[x][y] = ((t + 1) * (t + 2) // 2) % 64
        x, y = y, (2 * x + 3 * y) % 5
    return r
RHO = _gen_rho()
M64 = (1 << 64) - 1
def rol64(v, s): s &= 63; return ((v << s) | (v >> (64 - s))) & M64 if s else v & M64
def chi5(v):
    out = 0
    for i in range(5):
        out |= (((v>>i)&1) ^ ((1 ^ ((v>>((i+1)%5))&1)) & ((v>>((i+2)%5))&1))) << i
    return out
DDT = [[0]*32 for _ in range(32)]
for x in range(32):
    cx = chi5(x)
    for dx in range(32): DDT[dx][cx ^ chi5(x ^ dx)] += 1

# Exact chi_5 DDT costs & CNF clauses (5-bit dx -> 5-bit dy + 3 weight bits w_row in {0, 2, 3, 4}!)
# Wait: for ANY dx in 0..31, dy in 0..31:
#   DDT[dx][dy] in {0, 2, 4, 8, 32} => exact weight W in {invalid, 4, 3, 2, 0}!
#   Even better: let's encode EXACT chi_5 DDT weight (exact bits: 0, 2, 3, 4!) directly via 4 Boolean bits
#   OR exact truth-table prime-implicant / Quine-McCluskey encoding for (dx, dy, w0, w1, w2, w3)!
#   WAIT A SECOND!! For a 5-bit dx -> 5-bit dy transition, exact weight W(dx, dy) ONLY DEPENDS ON dx!!
#   HOLD EVERYTHING!! CHECK THAT FAMOUS KECCAK PROPERTY RIGHT NOW!!
#   Does W(dx, dy) depend ONLY on dx (independent of dy, as long as DDT[dx][dy] > 0)?!
for dx in range(32):
    ws = {5 - (DDT[dx][dy].bit_length() - 1) for dy in range(32) if DDT[dx][dy] > 0}
    assert len(ws) == 1, f"dx={dx} has multiple weights {ws}"
W_DX = [5 - (next(c for c in DDT[dx] if c > 0).bit_length() - 1) for dx in range(32)]
print("Verified: chi_5 differential weight W(dx, dy) depends ONLY on dx! Exact values:",
      {w: [dx for dx in range(32) if W_DX[dx] == w] for w in sorted(set(W_DX))}, flush=True)

# Exact Row-0 digest-zero validity & weight for ΔB_5[0..4, 0, z] = dx:
#   cnt = DDT[dx][0] + DDT[dx][16] -> valid iff cnt > 0, weight = 5 - log2(cnt) in {0, 2, 3, 4}!
ROW0_W = {}
for dx in range(32):
    cnt = DDT[dx][0] + DDT[dx][16]
    if cnt > 0: ROW0_W[dx] = 5 - (cnt.bit_length() - 1)

# Clean minimal SAT CNF builder for Keccak differential trails (with exact W(chi_r)!!):
class KCNF:
    def __init__(self): self.nv = 0; self.cl = []
    def new(self): self.nv += 1; return self.nv
    def add(self, *ls): self.cl.append(list(ls))
    def xor2(self, a, b):
        o = self.new(); self.cl.extend([[-o,a,b],[-o,-a,-b],[o,-a,b],[o,a,-b]]); return o
    def xor_list(self, xs):
        acc = xs[0]
        for x in xs[1:]: acc = self.xor2(acc, x)
        return acc
    def state(self): return [[[self.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    def apply_L(self, A):
        # Exact linear layer B = pi(rho(theta(A))) in CNF!
        C = [[self.xor_list([A[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D = [[self.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B = [[[0]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                nx, ny, sh = y, (2*x + 3*y) % 5, RHO[x][y]
                for z in range(64):
                    B[nx][ny][(z + sh) % 64] = self.xor2(A[x][y][z], D[x][z])
        return B
    def chi5_ddt_and_weight(self, dxv, dyv):
        # Encode DDT[dx][dy] > 0 AND exact weight unary bits [w1, w2, w3, w4] (sum = W_DX[dx] in {0, 2, 3, 4}!)
        # Wait: exact algebraic characterization of DDT[dx][dy] > 0 for chi_5 (only ~25 clauses per row!):
        #   Let's derive exact CNF for DDT[dx][dy] > 0 using 5-bit auxiliary variables OR direct forbidden cubes!
        #   Actually: for any fixed dx, dy = dx ^ e where e_i can be 1 only if dx_{i+1}=1 or dx_{i+2}=1 (plus
        #   specific correlation constraints when hw(dx) in {1, 2, 3, 4, 5}). Even cleaner: introduce 5 concrete x bits?
        #   NO!! Introducing 5 concrete x bits (x0..x4) per row gives EXACT DDT[dx][dy] > 0 in ONLY 20 clauses!!
        #   CHECK: dy_i = dx_i ^ (~x_{i+1} & x_{i+2}) ^ (~(x_{i+1}^dx_{i+1}) & (x_{i+2}^dx_{i+2}))
        #               = dx_i ^ (dx_{i+1} & x_{i+2}) ^ (dx_{i+2} & ~x_{i+1}) ^ (dx_{i+1} & dx_{i+2})!!
        #   OH!! THAT IS LITERALLY **EXACT** DDT[dx][dy] > 0 WITH ONLY 5 AUXILIARY BITS `x[0..4]`!!
        xv = [self.new() for _ in range(5)]
        for i in range(5):
            # Term1 = dx_{i+1} & x_{i+2}, Term2 = dx_{i+2} & (~x_{i+1} ^ dx_{i+1})
            d1, d2 = dxv[(i+1)%5], dxv[(i+2)%5]
            x1, x2 = xv[(i+1)%5], xv[(i+2)%5]
            # Let a = (1^x1)&x2, b = (1^(x1^d1))&(x2^d2), dy_i = dx_i ^ a ^ b!
            # Direct 5-variable truth table for (dx_i, d1, d2, x1, x2, dy_i) is just:
            #   diff_i = dy_i ^ dx_i = ((~x1)&x2) ^ ((~(x1^d1))&(x2^d2))!
            df = self.xor2(dyv[i], dxv[i])
            # For all 16 assignments to (d1, d2, x1, x2), emit the 16 exact 5-lit clauses forcing df!
            for mask in range(16):
                vd1 = mask & 1; vd2 = (mask>>1) & 1; vx1 = (mask>>2) & 1; vx2 = (mask>>3) & 1
                vdf = ((1^vx1)&vx2) ^ ((1^(vx1^vd1))&(vx2^vd2))
                # (d1==vd1 & d2==vd2 & x1==vx1 & x2==vx2) -> df==vdf
                self.add((-d1 if vd1 else d1), (-d2 if vd2 else d2), (-x1 if vx1 else x1), (-x2 if vx2 else x2),
                         (df if vdf else -df))
        # Exact weight bits for W_DX[dx] in {0, 2, 3, 4}:
        #   W_DX == 0 iff dx == 0; W_DX == 4 iff hw(dx) == 5 OR dx in {3,6,12,24,17? wait: check exact set!}
        #   Emit 32-entry exact implication on 4 unary weight vars (u0,u1,u2,u3): actually just use 2 bits + 2 copies,
        #   or 32 exact 6-lit clauses for (dx -> exact unary weight bits [u1, u2, u3, u4])!
        #   Wait: W_DX is in {0, 2, 3, 4}: if active (dx!=0) then u1=u2=1 (always >=2!), u3=1 iff W>=3, u4=1 iff W==4!
        act = self.new()
        for b in dxv: self.add(-b, act)
        self.add(-act, *dxv)
        w3 = self.new(); w4 = self.new()
        for dx in range(32):
            lits = [(-dxv[b] if ((dx>>b)&1) else dxv[b]) for b in range(5)]
            if W_DX[dx] >= 3: self.add(*lits, w3)
            else: self.add(*lits, -w3)
            if W_DX[dx] >= 4: self.add(*lits, w4)
            else: self.add(*lits, -w4)
        return [act, act, w3, w4] # sum == exact W_DX[dx] in {0, 2, 3, 4}!!
    def row0_digest_zero_and_weight(self, dxv):
        # Exact ΔA_6[0..3] == 0 validity + exact weight ROW0_W[dx] in {0, 2, 3, 4}!
        act = self.new(); w3 = self.new(); w4 = self.new()
        for dx in range(32):
            lits = [(-dxv[b] if ((dx>>b)&1) else dxv[b]) for b in range(5)]
            if dx not in ROW0_W:
                self.add(*lits) # FORBID invalid Row-0 pattern!
            else:
                w = ROW0_W[dx]
                self.add(*lits, act if w >= 2 else -act)
                self.add(*lits, w3 if w >= 3 else -w3)
                self.add(*lits, w4 if w >= 4 else -w4)
        return [act, act, w3, w4] # sum == exact ROW0_W[dx]!!
    def at_most_k(self, xs, k):
        # Note: xs may have duplicate literals ([act, act, ...]) — handle cleanly with fresh proxy if needed!
        clean = []
        seen = set()
        for v in xs:
            if v in seen:
                nv = self.new(); self.add(-v, nv); self.add(v, -nv); clean.append(nv)
            else:
                seen.add(v); clean.append(v)
        xs = clean; n = len(xs)
        if k >= n: return
        if k == 0:
            for v in xs: self.add(-v)
            return
        s = [[self.new() for _ in range(k)] for _ in range(n - 1)]
        self.add(-xs[0], s[0][0])
        for j in range(1, k): self.add(-s[0][j])
        for i in range(1, n - 1):
            self.add(-xs[i], s[i][0]); self.add(-s[i-1][0], s[i][0])
            for j in range(1, k):
                self.add(-xs[i], -s[i-1][j-1], s[i][j])
                self.add(-s[i-1][j], s[i][j])
            self.add(-xs[i], -s[i-1][k-1])
        self.add(-xs[n-1], -s[n-2][k-1])

def solve_2r_ending_trail(args):
    # Find minimum W(chi_4) + W(chi_5 -> ΔA_6[0..3]==0) for ΔA_4 -> L_4 -> ΔB_4 -> chi_4 -> ΔA_5 -> L_5 -> ΔB_5[Row 0 valid]!
    # Optionally cap hw(ΔA_4) <= max_hw_a4 (so ΔA_4 is easily reachable from ΔA_3 via chi_3!)
    tag, max_hw_a4, max_w45, tmax = args
    c = KCNF()
    A4 = c.state()
    # Nonzero A4, and fix z=0 symmetry breaking (at least one bit in slice z=0 active!)
    c.add(*[A4[x][y][0] for x in range(5) for y in range(5)])
    if max_hw_a4 is not None:
        c.at_most_k([A4[x][y][z] for x in range(5) for y in range(5) for z in range(64)], max_hw_a4)
    B4 = c.apply_L(A4)
    A5 = c.state()
    wlits = []
    for y in range(5):
        for z in range(64):
            wlits.extend(c.chi5_ddt_and_weight([B4[x][y][z] for x in range(5)], [A5[x][y][z] for x in range(5)]))
    B5 = c.apply_L(A5)
    for z in range(64):
        wlits.extend(c.row0_digest_zero_and_weight([B5[x][0][z] for x in range(5)]))
    c.at_most_k(wlits, max_w45)
    fn = f"/tmp/w123b_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        def rd(S): return [[sum(((1 if S[x][y][z] in vals else 0)<<z) for z in range(64)) for y in range(5)] for x in range(5)]
        a4, b4, a5, b5 = rd(A4), rd(B4), rd(A5), rd(B5)
        w4 = sum(W_DX[sum((((b4[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
        w5 = sum(ROW0_W[sum((((b5[x][0]>>z)&1)<<x) for x in range(5))] for z in range(64))
        return (tag, "SAT!!", dt, sum(a4[x][y].bit_count() for x in range(5) for y in range(5)),
                sum(b4[x][y].bit_count() for x in range(5) for y in range(5)),
                sum(a5[x][y].bit_count() for x in range(5) for y in range(5)), w4, w5, a4, b4, a5)
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None, None, None, None, None)

if __name__ == "__main__":
    print("=== WAVE 123B: EXACT MINIMUM-WEIGHT 2-ROUND ENDING TRAILS (ΔA_4 -> R_4 -> R_5 -> ΔA_6[0..3]==0) ===", flush=True)
    tasks = [
        ("a4_le2_w40", 2, 40, 20),
        ("a4_le3_w40", 3, 40, 20),
        ("a4_le4_w16", 4, 16, 20),
        ("a4_le4_w20", 4, 20, 20),
        ("a4_le4_w24", 4, 24, 20),
        ("a4_le4_w32", 4, 32, 20),
        ("a4_le6_w16", 6, 16, 20),
        ("a4_le6_w24", 6, 24, 20),
        ("a4_le6_w32", 6, 32, 20),
        ("a4_free_w8",  None, 8, 20),
        ("a4_free_w12", None, 12, 20),
        ("a4_free_w16", None, 16, 20),
        ("a4_free_w20", None, 20, 20),
        ("a4_free_w24", None, 24, 20),
    ]
    hits = []
    with ProcessPoolExecutor(max_workers=14) as ex:
        for res in ex.map(solve_2r_ending_trail, tasks):
            tag, st, dt, ha4, hb4, ha5, w4, w5, a4, b4, a5 = res
            if st == "SAT!!":
                print(f"  [{tag:14s}] {st:6s} ({dt:5.2f}s) | hw(A4)={ha4:2d} hw(B4)={hb4:2d} hw(A5)={ha5:2d} | W4={w4:2d} + W5={w5:2d} = {w4+w5:2d}!!", flush=True)
                hits.append({"tag": tag, "hw_A4": ha4, "hw_B4": hb4, "hw_A5": ha5, "W4": w4, "W5": w5, "A4": a4, "B4": b4, "A5": a5})
            else:
                print(f"  [{tag:14s}] {st:6s} ({dt:5.2f}s)", flush=True)
    json.dump(hits, open("/home/devon/overnight_bt/wave123b_SHA3_256_R6_2R_ENDING_TRAILS.json", "w"), indent=2)
