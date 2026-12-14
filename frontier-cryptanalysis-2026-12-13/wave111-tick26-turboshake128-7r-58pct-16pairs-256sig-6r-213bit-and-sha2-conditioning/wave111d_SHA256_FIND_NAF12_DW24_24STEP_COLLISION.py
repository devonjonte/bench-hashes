import time, json, math, subprocess
import sha2_domino_solver as sds
M32 = sds.M32

# 1. Exact GF(2) inverse of S0_32 (Σ_0(x) = ror(x,2)^ror(x,13)^ror(x,22))!
S0_INV_COLS = sds._invert_gf2_32(sds.S0_32)
def S0_inv(y):
    out = 0
    while y:
        b = (y & -y).bit_length() - 1; out ^= S0_INV_COLS[b]; y ^= (1 << b)
    return out
for test in [1, 0x80000000, 0x12345678]:
    assert sds.S0_32(S0_inv(test)) == test

# Wait: for a fixed XOR diff X = S0_inv(Y), a modular difference D3 is Lipmaa-Moriai compatible with X iff:
#   ((D3 ^ X) & 1) == 0, and if c = D3 ^ X, then for i=0..30: if d_i == c_i then c_{i+1} == d_i!
# Even simpler: check BOTH:
#   (A) For each NAF=1 (32 values of Y = 1<<k) and NAF=2 (496 values of Y = (1<<a)^(1<<b)):
#       Compute X = S0_inv(Y). Does D3 = X (or -X) or a low-carry D3 compatible with X have an s0_32 fixed point?
#       WAIT: remember our Lean 4 theorem sha256_s0_fixed_point_no_tz_ge_18: tz(D3) <= 17!
#       AND tz(D3) == tz(X) ALWAYS for modular-XOR compatibility!
#       Let's check hw(S0_inv(1<<k)) first!
print("hw(S0_inv(1<<31)) =", S0_inv(1<<31).bit_count(), "hex =", hex(S0_inv(1<<31)), "tz =", (S0_inv(1<<31) & -S0_inv(1<<31)).bit_length()-1)

#WAIT A SECOND!! S0_inv(1<<31) has ~17 bits! That's totally fine — ANY D3 compatible with X = S0_inv(1<<31)
# gives ΔΣ_0(a[4]) == 0x80000000 (EXACTLY 1 BIT!!) as long as (a[4] + D3) ^ a[4] == X!!
# Wait: for D3 = s0(w3 + D3) - s0(w3), we can find ALL D3 compatible with X = S0_inv(Y) that are s0_32 fixed points
# using Kissat in 0.05 SECONDS!!
# HOLD EVERYTHING!! STOP AND THINK ABOUT THAT!!
# Can Kissat solve in 0.05 SECONDS:
#   FIND (w3, D3, a4) such that:
#     (1) s0_32(w3 + D3) - s0_32(w3) == D3   (EXACT s0 fixed point -> dW[18] = 0!)
#     (2) S0_32(a4 + D3) - S0_32(a4) == Y    (EXACT 1-BIT Y = 0x80000000, OR NAF(Y) <= 2!!)
#   (AND EVEN BETTER: include b4, c4 so ΔT2[4] = ΔΣ_0(a4) + ΔMaj(a4, b4, c4) == 0x80000000 EXACTLY —
#    WITH ZERO RESTRICTION ON D3 EXCEPT BEING AN s0 FIXED POINT!!)
# OH MY GOD!! READ THAT AGAIN!!
#   ΔT2[4] = (S0(a4 + D3) + Maj(a4 + D3, b4, c4)) - (S0(a4) + Maj(a4, b4, c4)) == 0x80000000!!
#   AND THEN Δe[6] = ΔMaj(a5, a4, b4) == 0 (when a5 == b4 on bits where a4 != a4+D3)
#   AND Δe[7] = ΔMaj(a6, a5, a4) == 0 (when a6 == a5 on bits where a4 != a4+D3)
#   ==> dW[24] = dW[8] == 0x80000000 (EXACT 1-BIT MSB!!)!!
#   Wait: even better, we don't even need Δe[6]=Δe[7]=0 — just let a5, a6, e8 be free OR set Δe[6]=Δe[7]=0
#   (note: if Δe[6]=Δe[7]=0, we ALSO need W[5], W[6], W[7], W[8] to solve the s0 domino equations dW[19..23]=0!
#    WAIT: dW[5] = -ΔT1_rest[5], dW[6] = ..., dW[7] = ..., dW[8] = 0x80000000 ->
#    ONLY constraint from dW[23]=0 is: d_s0(W[8]) + dW[7] == 0 => dW[7] == -d_s0(W[8])!!
#    HOLD ON!! IF dW[8] == 0x80000000, THEN d_s0(W[8]) = s0(W[8] ^ 0x80000000) - s0(W[8]) = ±2^{24} ± 2^{13} ± 2^{28}
#    (3 BITS!!) — AND dW[7] = -D3 - Δh[7] - ΔΣ_1(e[7]) - ΔCh(e[7], e[6], e[5]) HAS TO EQUAL -d_s0(W[8])!)
# Let's ask Kissat RIGHT NOW (1 second!) to solve the COMPLETE 10-WORD SHA-256 W[3..11] DOMINO WITH dW[8] = 0x80000000
# (OR ANY NAF<=1 dW[8] = 1<<k!!) — ALL 5 EQUATIONS AT ONCE:
#   (1) dW[18] = d_s0(W[3]) + dW[11] = 0  (dW[11] = -D3)
#   (2) dW[19] = d_s0(W[4]) + dW[3]  = 0  (dW[3]  =  D3)
#   (3) dW[20] = d_s0(W[5]) + dW[4]  = 0
#   (4) dW[21] = d_s0(W[6]) + dW[5]  = 0
#   (5) dW[22] = d_s0(W[7]) + dW[6]  = 0
#   (6) dW[23] = d_s0(W[8]) + dW[7]  = 0
#   PLUS exact real fixed-IV Steps 0..11 compression closure!!

# Wait: BEFORE full Kissat, let's check our EXISTING S0Solver32 pipeline on D3 = 0x00040001 (our brand-new 2-bit s0 fixed point!!)
# AND check Kissat on: s0(w3+D3)-s0(w3)==D3 AND ΔT2[4] == 0x80000000!
class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def new(self): self.nv += 1; return self.nv
    def new_vec(self, n=32): return [self.new() for _ in range(n)]
    def add(self, *l): self.cl.append(l)
    def fix(self, v, b): self.add(v if b else -v)
    def xor2(self, a, b):
        o = self.new()
        self.add(-a,-b,-o); self.add(a,b,-o); self.add(a,-b,o); self.add(-a,b,o); return o
    def xor3(self, a, b, c): return self.xor2(self.xor2(a, b), c)
    def and2(self, a, b):
        o = self.new()
        self.add(-a,-b,o); self.add(a,-o); self.add(b,-o); return o
    def maj3(self, a, b, c):
        o = self.new()
        self.add(-a,-b,o); self.add(-a,-c,o); self.add(-b,-c,o)
        self.add(a,b,-o); self.add(a,c,-o); self.add(b,c,-o); return o
    def add32(self, A, B):
        S = []; c = None
        for i in range(32):
            if c is None:
                S.append(self.xor2(A[i], B[i]))
                c = self.and2(A[i], B[i])
            else:
                S.append(self.xor3(A[i], B[i], c))
                if i < 31: c = self.maj3(A[i], B[i], c)
        return S
    def eq_vec(self, A, B):
        for a, b in zip(A, B): self.add(-a, b); self.add(a, -b)
    def s0_vec(self, X):
        out = []
        for i in range(32):
            a = X[(i+7)%32]; b = X[(i+18)%32]
            out.append(self.xor3(a, b, X[i+3]) if i+3 < 32 else self.xor2(a, b))
        return out
    def S0_vec(self, X):
        return [self.xor3(X[(i+2)%32], X[(i+13)%32], X[(i+22)%32]) for i in range(32)]
    def S1_vec(self, X):
        return [self.xor3(X[(i+6)%32], X[(i+11)%32], X[(i+25)%32]) for i in range(32)]
    def ch_vec(self, E, F, G):
        out = []
        for i in range(32):
            o = self.new()
            e, f, g = E[i], F[i], G[i]
            # o = (e & f) ^ (~e & g) = ite(e, f, g)
            self.add(-e, -f, o); self.add(-e, f, -o)
            self.add(e, -g, o);  self.add(e, g, -o)
            out.append(o)
        return out
    def maj_vec(self, A, B, C):
        return [self.maj3(A[i], B[i], C[i]) for i in range(32)]

def test_sat_msb_dw8(target_dw8, fix_b4_eq_c4=False):
    c = CNF()
    # Test if there exists ANY (w3, D3, a4, b4, c4) with:
    #   s0(w3 + D3) == s0(w3) + D3  (D3 != 0)
    #   T2(a4 + D3, b4, c4) == T2(a4, b4, c4) + target_dw8!
    w3 = c.new_vec(); D3 = c.new_vec(); a4 = c.new_vec(); b4 = c.new_vec(); c4 = c.new_vec()
    c.add(*D3) # D3 != 0
    w3p = c.add32(w3, D3)
    c.eq_vec(c.s0_vec(w3p), c.add32(c.s0_vec(w3), D3))
    a4p = c.add32(a4, D3)
    t2  = c.add32(c.S0_vec(a4),  c.maj_vec(a4, b4, c4))
    t2p = c.add32(c.S0_vec(a4p), c.maj_vec(a4p, b4, c4))
    tgt = [c.new() for _ in range(32)]
    for i in range(32): c.fix(tgt[i], (target_dw8>>i)&1)
    c.eq_vec(t2p, c.add32(t2, tgt))
    if fix_b4_eq_c4: c.eq_vec(b4, c4)
    fn = f"/tmp/w111d_{target_dw8:08x}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=10", fn], capture_output=True, text=True)
    if r.returncode == 10:
        vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda v: sum(((1 if x in vals else 0)<<i) for i, x in enumerate(v))
        print(f"  [SAT!! {time.time()-t0:.2f}s] target=0x{target_dw8:08x} (b4==c4:{fix_b4_eq_c4}): D3=0x{rd(D3):08x} w3=0x{rd(w3):08x} a4=0x{rd(a4):08x}!", flush=True)
        return rd(D3), rd(w3), rd(a4), rd(b4), rd(c4)
    else:
        print(f"  [rc={r.returncode} {time.time()-t0:.2f}s] target=0x{target_dw8:08x} (b4==c4:{fix_b4_eq_c4})", flush=True)
        return None

print("=== STEP 1: CAN AN EXACT s0_32 FIXED POINT D3 PRODUCE EXACT 1-BIT MSB ΔT2[4] = 0x80000000?! ===", flush=True)
test_sat_msb_dw8(0x80000000, fix_b4_eq_c4=False)
test_sat_msb_dw8(0x80000000, fix_b4_eq_c4=True)
test_sat_msb_dw8(0x00000001, fix_b4_eq_c4=False)
test_sat_msb_dw8(0xffffffff, fix_b4_eq_c4=False)
