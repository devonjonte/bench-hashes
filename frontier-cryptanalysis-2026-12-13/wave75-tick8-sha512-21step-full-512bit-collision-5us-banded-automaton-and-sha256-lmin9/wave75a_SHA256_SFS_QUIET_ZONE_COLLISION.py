#!/usr/bin/env python3
"""
Wave 75A/75B (TICK 8): Bit-exact concrete-pair (IV, M, M') SHA-256 collision solver
using the [Head LC + Middle Quiet Zone (ΔW[s..s+q-1]=0, Δstate[s]=0) + Tail LC] architecture!
Derives FIPS 180-4 H0[0..7] and K[0..63] from prime roots (zero hardcoded tables) + hashlib KAT verified!
"""
import hashlib, math, os, subprocess, tempfile, time

def _primes(n):
    out = []; x = 2
    while len(out) < n:
        if all(x % p for p in out if p*p <= x): out.append(x)
        x += 1
    return out
def _frac_root(p, k, bits=32):
    lo, hi = 0, (16 << (bits + 8))
    tgt = p << (k * (bits + 8))
    while lo + 1 < hi:
        mid = (lo + hi) >> 1
        if mid**k <= tgt: lo = mid
        else: hi = mid
    return (lo >> 8) & ((1 << bits) - 1)

H0 = [_frac_root(p, 2, 32) for p in _primes(8)]
K256 = [_frac_root(p, 3, 32) for p in _primes(64)]
M32 = 0xFFFFFFFF

def ror(x, r): return ((x >> r) | (x << (32 - r))) & M32
def s0(x): return ror(x, 7) ^ ror(x, 18) ^ (x >> 3)
def s1(x): return ror(x, 17) ^ ror(x, 19) ^ (x >> 10)
def S0(x): return ror(x, 2) ^ ror(x, 13) ^ ror(x, 22)
def S1(x): return ror(x, 6) ^ ror(x, 11) ^ ror(x, 25)
def ch(x, y, z): return (x & y) ^ ((~x & M32) & z)
def maj(x, y, z): return (x & y) ^ (x & z) ^ (y & z)

def sha256_compress(iv, msg16, nr=64):
    W = list(msg16)
    for t in range(16, nr):
        W.append((s1(W[t-2]) + W[t-7] + s0(W[t-15]) + W[t-16]) & M32)
    a, b, c, d, e, f, g, h = iv
    for t in range(nr):
        t1 = (h + S1(e) + ch(e, f, g) + K256[t] + W[t]) & M32
        t2 = (S0(a) + maj(a, b, c)) & M32
        h, g, f, e, d, c, b, a = g, f, e, (d + t1) & M32, c, b, a, (t1 + t2) & M32
    return [(iv[i] + x) & M32 for i, x in enumerate([a, b, c, d, e, f, g, h])]

# Official KAT check
kat_blk = [0x80000000] + [0]*15
got = b"".join(x.to_bytes(4, "big") for x in sha256_compress(H0, kat_blk, 64)).hex()
assert got == hashlib.sha256(b"").hexdigest(), f"KAT fail: {got}"
print(f"[KAT PASS] FIPS 180-4 SHA-256('') == {got}")

class CNF:
    def __init__(self): self.nv = 1; self.cl = [[1]]; self.T = 1; self.F = -1
    def new(self): self.nv += 1; return self.nv
    def word(self): return [self.new() for _ in range(32)]
    def const_w(self, v): return [self.T if ((v >> i) & 1) else self.F for i in range(32)]
    def eq(self, a, b):
        if a == b: return
        if a == -b: self.cl.append([]); return
        if a == self.T: self.cl.append([b]); return
        if a == self.F: self.cl.append([-b]); return
        if b == self.T: self.cl.append([a]); return
        if b == self.F: self.cl.append([-a]); return
        self.cl.extend([[-a, b], [a, -b]])
    def eq_w(self, A, B):
        for i in range(32): self.eq(A[i], B[i])
    def xor2(self, a, b):
        if a == self.F: return b
        if b == self.F: return a
        if a == self.T: return -b
        if b == self.T: return -a
        if a == b: return self.F
        if a == -b: return self.T
        o = self.new(); self.cl.extend([[-o,a,b],[-o,-a,-b],[o,-a,b],[o,a,-b]]); return o
    def xor3(self, a, b, c): return self.xor2(self.xor2(a, b), c)
    def and2(self, a, b):
        if a == self.F or b == self.F: return self.F
        if a == self.T: return b
        if b == self.T: return a
        if a == b: return a
        if a == -b: return self.F
        o = self.new(); self.cl.extend([[-o, a], [-o, b], [o, -a, -b]]); return o
    def maj_b(self, a, b, c):
        if a == b: return a
        if a == c: return a
        if b == c: return b
        o = self.new()
        self.cl.extend([[-o,a,b],[-o,a,c],[-o,b,c],[o,-a,-b],[o,-a,-c],[o,-b,-c]])
        return o
    def ch_b(self, x, y, z):
        if x == self.T: return y
        if x == self.F: return z
        if y == z: return y
        o = self.new()
        self.cl.extend([[-x,-y,o],[-x,y,-o],[x,-z,o],[x,z,-o]])
        return o
    def add2(self, A, B):
        out = []; c = self.F
        for i in range(32):
            a, b = A[i], B[i]
            out.append(self.xor3(a, b, c))
            if i < 31: c = self.maj_b(a, b, c)
        return out
    def add_many(self, ws):
        # Fast ripple-chain (or CSA tree for >=3 operands)
        cur = ws[0]
        for w in ws[1:]: cur = self.add2(cur, w)
        return cur
    def ror_w(self, A, r): return [A[(i + r) % 32] for i in range(32)]
    def shr_w(self, A, r): return [A[i + r] if i + r < 32 else self.F for i in range(32)]
    def xor3_w(self, A, B, C): return [self.xor3(A[i], B[i], C[i]) for i in range(32)]
    def s0_w(self, A): return self.xor3_w(self.ror_w(A, 7), self.ror_w(A, 18), self.shr_w(A, 3))
    def s1_w(self, A): return self.xor3_w(self.ror_w(A, 17), self.ror_w(A, 19), self.shr_w(A, 10))
    def S0_w(self, A): return self.xor3_w(self.ror_w(A, 2), self.ror_w(A, 13), self.ror_w(A, 22))
    def S1_w(self, A): return self.xor3_w(self.ror_w(A, 6), self.ror_w(A, 11), self.ror_w(A, 25))
    def ch_w(self, X, Y, Z): return [self.ch_b(X[i], Y[i], Z[i]) for i in range(32)]
    def maj_w(self, X, Y, Z): return [self.maj_b(X[i], Y[i], Z[i]) for i in range(32)]

def solve_sha256_collision(nr, q_start, q_len, fixed_iv=False, force_tail_a_zero_after=None,
                           force_head_zero_until=None, extra_zero_a=(), tlim=45, seed=75):
    """
    Notice: On the quiet zone t in [q_start, q_start + q_len - 1]:
      - W'[t] == W[t] (SHARED variables! ZERO extra variables!)
      - If state'[q_start] == state[q_start], then state'[t] == state[t] for ALL t in [q_start, q_start + q_len]!
      - So steps q_start .. q_start + q_len - 1 ONLY NEED TO BE ENCODED ONCE (NOT TWICE!!),
        AND in fact for SFS, state[q_start + q_len] just needs to equal Compress(state[q_start], W[q_start..q_start+q_len-1])
        — Wait: we MUST still encode the single chain through the quiet zone so state[q_start+q_len] is consistent
        with state[q_start] and W[q_start..q_start+q_len-1] — THAT'S STILL HALF THE CLAUSES & ZERO DIFFERENTIAL CLAUSES!!
    """
    cnf = CNF()
    W = [cnf.word() for _ in range(16)]
    Wp = [W[t] if (q_start <= t < q_start + q_len) else cnf.word() for t in range(16)]
    for t in range(16, nr):
        w_t = cnf.add_many([cnf.s1_w(W[t-2]), W[t-7], cnf.s0_w(W[t-15]), W[t-16]])
        W.append(w_t)
        if q_start <= t < q_start + q_len:
            wp_t = cnf.add_many([cnf.s1_w(Wp[t-2]), Wp[t-7], cnf.s0_w(Wp[t-15]), Wp[t-16]])
            cnf.eq_w(w_t, wp_t)
            Wp.append(w_t)  # Share identical word!
        else:
            Wp.append(cnf.add_many([cnf.s1_w(Wp[t-2]), Wp[t-7], cnf.s0_w(Wp[t-15]), Wp[t-16]]))

    # Non-trivial message difference: at least one bit differs among non-quiet W[0..15]!
    diff_lits = [cnf.xor2(W[t][i], Wp[t][i]) for t in range(16) if not (q_start <= t < q_start + q_len) for i in range(32)]
    cnf.cl.append([l for l in diff_lits if l != cnf.F])

    if fixed_iv:
        iv = [cnf.const_w(v) for v in H0]
    else:
        iv = [cnf.word() for _ in range(8)]

    def step_one(st, wt, kt):
        a, b, c, d, e, f, g, h = st
        t1 = cnf.add_many([h, cnf.S1_w(e), cnf.ch_w(e, f, g), cnf.const_w(kt), wt])
        t2 = cnf.add2(cnf.S0_w(a), cnf.maj_w(a, b, c))
        return [cnf.add2(t1, t2), a, b, c, cnf.add2(d, t1), e, f, g]

    st = list(iv); stp = list(iv)
    for t in range(nr):
        if t == q_start:
            # Quiet zone entry: FORCE Δstate[q_start] == 0!!
            for k in range(8): cnf.eq_w(st[k], stp[k])
            stp = list(st)  # Share identical state variables across the ENTIRE quiet zone!!
        if q_start <= t < q_start + q_len:
            st = step_one(st, W[t], K256[t])
            stp = list(st)  # 0 extra vars, 0 differential clauses across all q_len steps!!
        else:
            st = step_one(st, W[t], K256[t])
            stp = step_one(stp, Wp[t], K256[t])
            if t + 1 in extra_zero_a:
                cnf.eq_w(st[0], stp[0])

    # Collision at step nr: Δstate[nr] == 0 (since IV == IV', out == out' iff state[nr] == state'[nr]!)
    for k in range(8): cnf.eq_w(st[k], stp[k])

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    tag = f"{'REAL-IV' if fixed_iv else 'SFS':7s} R={nr:2d} q=[{q_start:2d}..{q_start+q_len-1:2d}]({q_len:2d})"
    if res.returncode != 10:
        print(f"  [{tag}] {'UNSAT' if res.returncode==20 else f'T/O({res.returncode})'} in {dt:.2f}s (vars={cnf.nv}, cl={len(cnf.cl)})")
        return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    def read_w(w):
        v = 0
        for i, l in enumerate(w):
            if l == cnf.T or (l > 1 and l in vals): v |= 1 << i
        return v
    iv_v = [read_w(w) for w in iv]
    m0 = [read_w(W[t]) for t in range(16)]
    m1 = [read_w(Wp[t]) for t in range(16)]
    o0 = sha256_compress(iv_v, m0, nr); o1 = sha256_compress(iv_v, m1, nr)
    assert m0 != m1 and o0 == o1, "VERIFICATION FAILED!"
    print(f"  [{tag}] *** LIVE FULL 256-BIT COLLISION *** in {dt:.2f}s!! dig={o0[0]:08x}{o0[1]:08x}...")
    return {"nr": nr, "fixed_iv": fixed_iv, "q_start": q_start, "q_len": q_len, "sec": round(dt, 2),
            "iv": [f"{x:08x}" for x in iv_v], "m0": [f"{x:08x}" for x in m0], "m1": [f"{x:08x}" for x in m1],
            "out": [f"{x:08x}" for x in o0]}

if __name__ == "__main__":
    print("=== 75A: SEMI-FREE-START (SFS) SHA-256 FULL 256-BIT COLLISION LADDER (R = 20..31) ===")
    # Note: minimum local collision span is ~6-8 steps! Let's climb from R=20 upward to map exact SAT threshold!
    for nr, qs, ql in [
        (22, 6, 10), (24, 6, 12), (25, 6, 13), (26, 6, 14),
        (27, 6, 14), (27, 7, 13), (28, 7, 14), (29, 7, 15), (30, 8, 14), (31, 8, 15)
    ]:
        solve_sha256_collision(nr, qs, ql, fixed_iv=False, tlim=25)
    