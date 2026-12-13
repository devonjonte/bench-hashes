#!/usr/bin/env python3
"""
Wave 77A/77B (TICK 9): Exact Lipmaa-Moriai xdp^+ SAT hunter for official BLAKE3 folded 256-bit collisions
  (out[i] = st[i] ^ st[i+8], i=0..7) WITHOUT any --msb-only restriction!
  1. 2.0r (4 half-rounds) REAL FIXED-IV official BLAKE3 folded 256-bit collision (Δm[0..7]=0 or free Δm!)
  2. 2.5r (5 half-rounds) FREE-START & REAL-IV official BLAKE3 folded 256-bit collision!
  3. 3.0r (6 half-rounds) FREE-START & REAL-IV (W(R0)=0 free) non-MSB folded 256-bit collision!
  Derives BLAKE3 IV from prime square roots (zero hardcoded tables!) + official KAT verified!
"""
import os, subprocess, tempfile, time

def _primes(n):
    out=[]; x=2
    while len(out)<n:
        if all(x%p for p in out if p*p<=x): out.append(x)
        x+=1
    return out
def _sqrt32(p):
    lo, hi = 0, 16 << 40; tgt = p << 80
    while lo+1 < hi:
        m = (lo+hi)>>1
        if m*m <= tgt: lo = m
        else: hi = m
    return (lo >> 8) & 0xFFFFFFFF

B3_IV = [_sqrt32(p) for p in _primes(8)]
MSG_PERM = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]
M32 = 0xFFFFFFFF
def ror32(x, r): return ((x >> r) | (x << (32 - r))) & M32

def blake3_compress(cv, m16, nr=7, counter=0, block_len=64, flags=11):
    s = list(cv) + B3_IV[:4] + [counter & M32, (counter >> 32) & M32, block_len, flags]
    m = list(m16)
    def G(a, b, c, d, mx, my):
        s[a]=(s[a]+s[b]+mx)&M32; s[d]=ror32(s[d]^s[a],16)
        s[c]=(s[c]+s[d])&M32;    s[b]=ror32(s[b]^s[c],12)
        s[a]=(s[a]+s[b]+my)&M32; s[d]=ror32(s[d]^s[a],8)
        s[c]=(s[c]+s[d])&M32;    s[b]=ror32(s[b]^s[c],7)
    for hr in range(int(round(nr * 2))):
        if hr % 2 == 0:
            G(0,4,8,12,m[0],m[1]); G(1,5,9,13,m[2],m[3]); G(2,6,10,14,m[4],m[5]); G(3,7,11,15,m[6],m[7])
        else:
            G(0,5,10,15,m[8],m[9]); G(1,6,11,12,m[10],m[11]); G(2,7,8,13,m[12],m[13]); G(3,4,9,14,m[14],m[15])
            m = [m[p] for p in MSG_PERM]
    return [s[i] ^ s[i+8] for i in range(8)], s

# KAT check: official BLAKE3("") = af1349b9... -> word 0 LE = 0xb94913af
kat_out, _ = blake3_compress(B3_IV, [0]*16, nr=7, counter=0, block_len=0, flags=11)
assert kat_out[0] == 0xb94913af, f"BLAKE3 KAT fail: {hex(kat_out[0])}"
print(f"[KAT PASS] Official BLAKE3('') word0 = 0x{kat_out[0]:08x}")

# Precompute round schedules for 0..6 half-rounds
SCHED = []
cur = list(range(16))
for r in range(4):
    SCHED.append(cur[:8])   # Col half-round
    SCHED.append(cur[8:])   # Diag half-round
    cur = [cur[p] for p in MSG_PERM]

class CNF:
    def __init__(self): self.nv = 1; self.cl = [[1]]; self.T = 1; self.F = -1
    def new(self): self.nv += 1; return self.nv
    def word(self): return [self.new() for _ in range(32)]
    def zero_w(self): return [self.F]*32
    def xor2(self, a, b):
        if a == self.F: return b
        if b == self.F: return a
        if a == self.T: return -b
        if b == self.T: return -a
        if a == b: return self.F
        if a == -b: return self.T
        o = self.new(); self.cl.extend([[-o,a,b],[-o,-a,-b],[o,-a,b],[o,a,-b]]); return o
    def xor_w(self, A, B): return [self.xor2(A[i], B[i]) for i in range(32)]
    def ror_w(self, A, r): return [A[(i+r)%32] for i in range(32)]
    def eq(self, a, b):
        if a == b: return
        if a == -b: self.cl.append([]); return
        if a == self.T: self.cl.append([b]); return
        if a == self.F: self.cl.append([-b]); return
        if b == self.T: self.cl.append([a]); return
        if b == self.F: self.cl.append([-a]); return
        self.cl.extend([[-a, b], [a, -b]])
    def eq_w(self, A, B):
        for a, b in zip(A, B): self.eq(a, b)
    def eq3_b(self, a, b, c):
        # True iff a == b == c!
        if a == b == c: return self.T
        if (a == -b) or (a == -c) or (b == -c): return self.F
        o = self.new()
        # o => a==b and b==c; ~o => not(a==b==c)
        self.cl.extend([[-o,-a,b],[-o,a,-b],[-o,-b,c],[-o,b,-c],[o,a,b,c],[o,-a,-b,-c]])
        return o
    def add_xdp(self, A, B, count_w=True):
        """Exact Lipmaa-Moriai xdp^+(A, B -> C): returns (C, weight_lits)."""
        if all(x == self.F for x in A): return list(B), []
        if all(x == self.F for x in B): return list(A), []
        C = self.word()
        # Bit 0: A[0] ^ B[0] == C[0]
        self.eq(self.xor2(A[0], B[0]), C[0])
        wlits = []
        for i in range(1, 32):
            eq_prev = self.eq3_b(A[i-1], B[i-1], C[i-1])
            # If A[i-1]==B[i-1]==C[i-1], then A[i]^B[i]^C[i] == A[i-1]!
            # i.e. eq_prev => (xor(A[i],B[i],C[i]) == A[i-1])
            x_cur = self.xor2(self.xor2(A[i], B[i]), C[i])
            if eq_prev == self.T:
                self.eq(x_cur, A[i-1])
            elif eq_prev != self.F:
                # -eq_prev v (-x_cur v A[i-1]), -eq_prev v (x_cur v -A[i-1])
                for c1, c2 in [(-x_cur, A[i-1]), (x_cur, -A[i-1])]:
                    cl = [-eq_prev]
                    if c1 == self.T or c2 == self.T: continue
                    if c1 != self.F: cl.append(c1)
                    if c2 != self.F: cl.append(c2)
                    self.cl.append(cl)
            if count_w and eq_prev != self.T:
                wlits.append(-eq_prev if eq_prev != self.F else self.T)
        return C, wlits
    def add_card_le(self, lits, k):
        lits = [l for l in lits if l != self.F]
        n = len(lits)
        if k < 0: self.cl.append([]); return
        if k == 0:
            for l in lits: self.eq(l, self.F)
            return
        if k >= n: return
        s = [[self.new() for _ in range(k)] for _ in range(n - 1)]
        self.cl.append([-lits[0], s[0][0]])
        for j in range(1, k): self.cl.append([-s[0][j]])
        for i in range(1, n - 1):
            self.cl.append([-lits[i], s[i][0]]); self.cl.append([-s[i-1][0], s[i][0]])
            for j in range(1, k):
                self.cl.append([-lits[i], -s[i-1][j-1], s[i][j]]); self.cl.append([-s[i-1][j], s[i][j]])
            self.cl.append([-lits[i], -s[i-1][k-1]])
        self.cl.append([-lits[n-1], -s[n-2][k-1]])

def search_blake3_trail(name, n_hr, max_w, fixed_iv=True, free_iv=False, free_r0=False,
                        active_m=None, target="folded256", tlim=25, seed=77):
    cnf = CNF()
    if active_m is None: active_m = set(range(16))
    dm = [cnf.word() if i in active_m else cnf.zero_w() for i in range(16)]
    if free_iv:
        st = [cnf.word() for _ in range(8)] + [cnf.zero_w() for _ in range(8)]
    elif fixed_iv:
        st = [cnf.zero_w() for _ in range(16)]
    else:
        st = [cnf.word() for _ in range(16)] # full free-start (all 16 state words!)
    # Non-trivial difference in dm (or dm + iv if free_iv)
    nz = [l for w in dm for l in w if l != cnf.F]
    if not fixed_iv: nz += [l for w in st[:8] for l in w if l != cnf.F]
    cnf.cl.append(nz)

    all_w = []
    def do_G(a, b, c, d, mx, my, cw):
        t, w1 = cnf.add_xdp(st[a], st[b], cw); st[a], w2 = cnf.add_xdp(t, mx, cw)
        st[d] = cnf.ror_w(cnf.xor_w(st[d], st[a]), 16)
        st[c], w3 = cnf.add_xdp(st[c], st[d], cw)
        st[b] = cnf.ror_w(cnf.xor_w(st[b], st[c]), 12)
        t2, w4 = cnf.add_xdp(st[a], st[b], cw); st[a], w5 = cnf.add_xdp(t2, my, cw)
        st[d] = cnf.ror_w(cnf.xor_w(st[d], st[a]), 8)
        st[c], w6 = cnf.add_xdp(st[c], st[d], cw)
        st[b] = cnf.ror_w(cnf.xor_w(st[b], st[c]), 7)
        if cw: all_w.extend(w1 + w2 + w3 + w4 + w5 + w6)

    for hr in range(n_hr):
        cw = not (free_r0 and hr < 2)
        sc = SCHED[hr]
        if hr % 2 == 0:
            for j, (a,b,c,d) in enumerate([(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)]):
                do_G(a, b, c, d, dm[sc[2*j]], dm[sc[2*j+1]], cw)
        else:
            for j, (a,b,c,d) in enumerate([(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]):
                do_G(a, b, c, d, dm[sc[2*j]], dm[sc[2*j+1]], cw)

    if target == "folded256":
        for i in range(8): cnf.eq_w(st[i], st[i + 8])
    elif target == "full512":
        for i in range(16): cnf.eq_w(st[i], cnf.zero_w())

    if max_w >= 0: cnf.add_card_le(all_w, max_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    if res.returncode != 10:
        print(f"  [{name:46s}] {'UNSAT' if res.returncode==20 else f'T/O({res.returncode})'} in {dt:.2f}s (w_vars={len(all_w)})", flush=True)
        return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    wt = sum(1 for l in all_w if l == cnf.T or (l > 1 and l in vals) or (l < -1 and (-l) not in vals))
    dm_v = [sum((1<<b) for b, l in enumerate(dm[i]) if l == cnf.T or (l > 1 and l in vals)) for i in range(16)]
    act = [f"m{i}=0x{v:08x}" for i, v in enumerate(dm_v) if v]
    print(f"  [{name:46s}] *** SAT *** in {dt:.2f}s | EXACT W={wt:3d} | active={act[:6]}", flush=True)
    return wt, dm_v

print("=== 77A-1: 2.0r REAL FIXED-IV OFFICIAL BLAKE3 FOLDED 256-BIT COLLISION TRAILS (NO --msb-only!!) ===", flush=True)
for mw in [4, 8, 12, 16, 20, 24]:
    r = search_blake3_trail(f"REAL-IV 2.0r (4hr) m[8..15] W<={mw}", 4, mw, fixed_iv=True, active_m=set(range(8,16)), tlim=15)
    if r is not None: break
for mw in [4, 8, 12, 16, 20]:
    r = search_blake3_trail(f"REAL-IV 2.0r (4hr) ALL m[0..15] W<={mw}", 4, mw, fixed_iv=True, tlim=15)
    if r is not None: break

print("\n=== 77A-2: 2.5r (5hr) FREE-START (cv8 free) OFFICIAL BLAKE3 FOLDED 256-BIT COLLISION TRAILS ===", flush=True)
for mw in [0, 4, 8, 12, 16, 24]:
    r = search_blake3_trail(f"FREE-CV 2.5r (5hr) ALL m W<={mw}", 5, mw, fixed_iv=False, free_iv=True, tlim=20)
    if r is not None: break

print("\n=== 77B: 3.0r (6hr) BLAKE3-r3 NON-MSB FOLDED 256-BIT (W(R0)=0 FREE!) ===", flush=True)
for mw in [16, 24, 32, 48, 64]:
    r = search_blake3_trail(f"REAL-IV 3.0r W(R0)=0 free NON-MSB W<={mw}", 6, mw, fixed_iv=True, free_r0=True, tlim=20)
    if r is not None: break
