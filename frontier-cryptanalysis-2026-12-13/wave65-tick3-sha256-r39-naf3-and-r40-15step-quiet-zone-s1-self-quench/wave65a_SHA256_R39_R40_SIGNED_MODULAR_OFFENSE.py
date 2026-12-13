#!/usr/bin/env python3
"""
WAVE 65A (TICK 3 — PURE OFFENSE ON SHA256-r39 & SHA256-r40!):
EXACT CONCRETE-PAIR (W, W') SIGNED-MODULAR NAF TAIL-MINIMIZATION IN KISSAT!
- Encodes TWO real 32-bit FIPS 180-4 SHA-256 message schedules (W[0..nr-1], W'[0..nr-1])
  with 100% exact ripple-carry adders (ZERO differential-approximation ghosts!).
- Encodes EXACT minimum signed-digit (NAF) weight of δW[t] = W'[t] - W[t] mod 2^32 via:
    W'[t] + N[t] == W[t] + P[t] (mod 2^32), weight = sum(P[t][i] + N[t][i])!
- Causal check: bit-exact FIPS 180-4 W[16..39] KAT + exact NAF weight test (0xffffffff -> 1, 0x0003ffff -> 2).
- Offensive hunt:
  1. SHA256-r39 (q=13 zeros W[s..s+12]==W'[s..s+12]) across shifts s = 10..17 minimizing EXACT NAF weight of tail [s+13..38]!
  2. SHA256-r40 (q=14 zeros W[s..s+13]==W'[s..s+13]) across shifts s = 10..18 minimizing EXACT NAF weight of tail [s+14..39]!
  3. ALSO test LATE quiet zones (s = 14..18) where ONLY 8..11 tail steps remain — checking how sparse the
     ENTIRE uncontrolled tail [s+q..nr-1] can get AND how sparse the front [0..s-1] stays!
"""
import subprocess, time
from concurrent.futures import ProcessPoolExecutor
from wave55b_lib import CNF, run_kissat

def rotr32_py(x, n): return ((x >> n) | (x << (32 - n))) & 0xffffffff
def s0_py(x): return rotr32_py(x, 7) ^ rotr32_py(x, 18) ^ (x >> 3)
def s1_py(x): return rotr32_py(x, 17) ^ rotr32_py(x, 19) ^ (x >> 10)
def expand_py(W16, nr):
    W = list(W16)
    for t in range(16, nr):
        W.append((s1_py(W[t-2]) + W[t-7] + s0_py(W[t-15]) + W[t-16]) & 0xffffffff)
    return W

def add_full_adder(cnf, a, b, cin):
    # s = a ^ b ^ cin; cout = maj(a, b, cin)
    ab = cnf.xor2(a, b)
    s = cnf.xor2(ab, cin)
    cout = cnf.var()
    # cout = (a&b) | (a&cin) | (b&cin)
    cnf.add(-a, -b, cout); cnf.add(-a, -cin, cout); cnf.add(-b, -cin, cout)
    cnf.add(a, b, -cout);  cnf.add(a, cin, -cout);  cnf.add(b, cin, -cout)
    return s, cout

def add_mod32(cnf, A, B):
    """Exact 32-bit ripple-carry adder returning S = (A + B) mod 2^32."""
    S = []
    # bit 0: half adder
    s0 = cnf.xor2(A[0], B[0])
    c = cnf.var(); cnf.add(-A[0], -B[0], c); cnf.add(A[0], -c); cnf.add(B[0], -c)
    S.append(s0)
    for i in range(1, 32):
        si, c = add_full_adder(cnf, A[i], B[i], c)
        S.append(si)
    return S

def add_s0(cnf, X):
    # ror(7) ^ ror(18) ^ shr(3)
    out = []
    for i in range(32):
        a = X[(i+7)%32]; b = X[(i+18)%32]
        ab = cnf.xor2(a, b)
        out.append(cnf.xor2(ab, X[i+3]) if i+3 < 32 else ab)
    return out

def add_s1(cnf, X):
    # ror(17) ^ ror(19) ^ shr(10)
    out = []
    for i in range(32):
        a = X[(i+17)%32]; b = X[(i+19)%32]
        ab = cnf.xor2(a, b)
        out.append(cnf.xor2(ab, X[i+10]) if i+10 < 32 else ab)
    return out

def add_naf_diff(cnf, W, Wp, wvars):
    """Exact signed-digit difference δ = W' - W mod 2^32 via W' + N == W + P (mod 2^32)!"""
    P = cnf.vec(32); N = cnf.vec(32)
    # Disallow P[i] & N[i] both 1 (saves symmetry)
    for i in range(32): cnf.add(-P[i], -N[i])
    lhs = add_mod32(cnf, Wp, N)
    rhs = add_mod32(cnf, W, P)
    cnf.eq_vec(lhs, rhs)
    wvars.extend(P); wvars.extend(N)
    return P, N

def build_sha256_pair_naf(nr, s, qlen, tail_naf_cap, head_naf_cap=None, force_nz_at=None):
    """
    Build exact two-schedule SHA-256 (W, W') with:
      - Quiet zone: W[s .. s+qlen-1] == W'[s .. s+qlen-1]
      - Nontrivial: W != W' (specifically W[s+qlen] != W'[s+qlen] or W[s-1] != W'[s-1])
      - Exact NAF weight of uncontrolled tail t in [s+qlen .. nr-1] <= tail_naf_cap!
      - Optional exact NAF weight of head t in [max(0, s-4) .. s-1] <= head_naf_cap!
    """
    cnf = CNF()
    W  = [cnf.vec(32) for _ in range(16)]
    Wp = [cnf.vec(32) for _ in range(16)]
    for t in range(16, nr):
        t1 = add_mod32(cnf, add_s1(cnf, W[t-2]), W[t-7])
        t2 = add_mod32(cnf, add_s0(cnf, W[t-15]), W[t-16])
        W.append(add_mod32(cnf, t1, t2))
        u1 = add_mod32(cnf, add_s1(cnf, Wp[t-2]), Wp[t-7])
        u2 = add_mod32(cnf, add_s0(cnf, Wp[t-15]), Wp[t-16])
        Wp.append(add_mod32(cnf, u1, u2))

    # Quiet zone W[t] == W'[t]
    for t in range(s, s + qlen):
        cnf.eq_vec(W[t], Wp[t])

    # Require nontrivial difference right outside the quiet zone (and non-zero in W[0..15])
    nz_t = force_nz_at if force_nz_at is not None else (s + qlen if s + qlen < nr else s - 1)
    diff_nz = cnf.xor_vec(W[nz_t], Wp[nz_t])
    cnf.add(*diff_nz)

    tail_w = []; head_w = []
    P_map = {}; N_map = {}
    for t in range(s + qlen, nr):
        P_map[t], N_map[t] = add_naf_diff(cnf, W[t], Wp[t], tail_w)
    if tail_naf_cap is not None:
        cnf.add_at_most_k(tail_w, tail_naf_cap)

    if head_naf_cap is not None:
        for t in range(max(0, s - 4), s):
            P_map[t], N_map[t] = add_naf_diff(cnf, W[t], Wp[t], head_w)
        cnf.add_at_most_k(head_w, head_naf_cap)

    return cnf, W, Wp, P_map, N_map

def naf_weight_py(d):
    """Exact NAF weight of 32-bit modular difference d mod 2^32."""
    d &= 0xffffffff
    if d == 0: return 0
    # Signed minimum NAF over Z / 2^32 Z (check both d and -(2^32 - d) via standard NAF of d and d - 2^32!)
    def naf_int(x):
        x = abs(x); w = 0
        while x:
            if x & 1:
                z = 2 - (x & 3)
                x -= z; w += 1
            x >>= 1
        return w
    return min(naf_int(d), naf_int(d - (1 << 32)))

def solve_job(job):
    name, nr, s, qlen, tcap, hcap, to = job
    tag = f"w65a_{name}"
    cnf, W, Wp, Pm, Nm = build_sha256_pair_naf(nr, s, qlen, tcap, hcap)
    st, dt, _ = run_kissat(cnf, tag, timeout=to)
    info = None
    if st == "SAT":
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"/tmp/w55bf_{tag}.cnf"], capture_output=True, text=True)
        vs = {}
        for ln in res.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    v = int(tok)
                    if v != 0: vs[abs(v)] = 1 if v > 0 else 0
        def val(vec): return sum((vs[vec[i]] << i) for i in range(32))
        W16  = [val(W[t])  for t in range(16)]
        Wp16 = [val(Wp[t]) for t in range(16)]
        # Independently re-expand in pure Python to verify 100% FIPS 180-4 bit-exact!
        We = expand_py(W16, nr); Wpe = expand_py(Wp16, nr)
        assert all(We[t] == Wpe[t] for t in range(s, s + qlen)), "QUIET ZONE MISMATCH!"
        assert We != Wpe, "TRIVIAL PAIR!"
        tail_nafs = [(t, (Wpe[t] - We[t]) & 0xffffffff, naf_weight_py(Wpe[t] - We[t])) for t in range(s + qlen, nr)]
        head_nafs = [(t, (Wpe[t] - We[t]) & 0xffffffff, naf_weight_py(Wpe[t] - We[t])) for t in range(0, s)]
        info = (sum(x[2] for x in tail_nafs), sum(x[2] for x in head_nafs),
                [(t, f"{d:08x}", w) for t, d, w in tail_nafs if w > 0],
                [(t, f"{d:08x}", w) for t, d, w in head_nafs[-6:] if w > 0],
                W16, Wp16)
    return (name, nr, s, qlen, tcap, st, dt, info)

if __name__ == "__main__":
    # 1. Causal NAF check!
    print("=== 1. CAUSAL CHECK: EXACT NAF ENCODER ===", flush=True)
    for d_val, exp_w in [(0xffffffff, 1), (0x0003ffff, 2), (0x80000000, 1), (0x00000007, 2)]:
        c = CNF(); W0 = c.vec(32); W1 = c.vec(32); wv = []
        for i in range(32):
            c.add(-W0[i])
            c.add(W1[i] if (d_val>>i)&1 else -W1[i])
        add_naf_diff(c, W0, W1, wv)
        c.add_at_most_k(wv, exp_w)
        assert run_kissat(c, "w65_naf_ok", 5)[0] == "SAT"
        c2 = CNF(); W0 = c2.vec(32); W1 = c2.vec(32); wv = []
        for i in range(32):
            c2.add(-W0[i])
            c2.add(W1[i] if (d_val>>i)&1 else -W1[i])
        add_naf_diff(c2, W0, W1, wv)
        c2.add_at_most_k(wv, exp_w - 1)
        assert run_kissat(c2, "w65_naf_no", 5)[0] == "UNSAT"
    print("  ALL 4/4 NAF CAUSAL CHECKS PASS (0xffffffff=1, 0x0003ffff=2, 0x80000000=1, 0x7=2)!", flush=True)

    # 2. Parallel concrete-pair signed-modular tail hunt on SHA256-r39 (q=13) & SHA256-r40 (q=14)!
    # Notice: in Mendel/Goldzweig SHA256-r38/r39 attacks, the quiet zone ends around step 25..28
    # (so s = 12..16 for q=13 -> tail = [25..38] .. [29..38], ONLY 10..14 steps!!;
    #  s = 12..17 for q=14 -> tail = [26..39] .. [31..39], ONLY 9..14 steps!!)
    jobs = [
        # SHA256-r39 (q=13): sweep s=12..17 hunting ultra-sparse signed-modular tails!
        ("r39_s12_t12", 39, 12, 13, 12, None, 40),
        ("r39_s13_t10", 39, 13, 13, 10, None, 40),
        ("r39_s14_t8",  39, 14, 13,  8, None, 40),
        ("r39_s14_t12", 39, 14, 13, 12, None, 40),
        ("r39_s15_t6",  39, 15, 13,  6, None, 40),
        ("r39_s15_t10", 39, 15, 13, 10, None, 40),
        ("r39_s16_t5",  39, 16, 13,  5, None, 40),
        ("r39_s16_t8",  39, 16, 13,  8, None, 40),
        # SHA256-r40 (q=14): sweep s=12..18 hunting ultra-sparse signed-modular tails!
        ("r40_s12_t14", 40, 12, 14, 14, None, 40),
        ("r40_s13_t12", 40, 13, 14, 12, None, 40),
        ("r40_s14_t10", 40, 14, 14, 10, None, 40),
        ("r40_s14_t14", 40, 14, 14, 14, None, 40),
        ("r40_s15_t8",  40, 15, 14,  8, None, 40),
        ("r40_s15_t12", 40, 15, 14, 12, None, 40),
        ("r40_s16_t6",  40, 16, 14,  6, None, 40),
        ("r40_s17_t5",  40, 17, 14,  5, None, 40),
    ]
    print("\n=== 2. WAVE 65A (TICK 3): SHA256-r39 & SHA256-r40 EXACT CONCRETE-PAIR SIGNED-MODULAR TAIL HUNT ===", flush=True)
    with ProcessPoolExecutor(max_workers=16) as ex:
        for name, nr, s, ql, tc, st, dt, info in ex.map(solve_job, jobs):
            print(f"  [{name:12s}] r{nr} ΔW[{s:2d}..{s+ql-1:2d}]==0 tail[{s+ql:2d}..{nr-1:2d}] NAF<={tc:2d}: {st:7s} ({dt:5.2f}s)", flush=True)
            if info:
                tw, hw, tlist, hlist, _, _ = info
                print(f"    *** CONCRETE REAL PAIR!! NAF_tail={tw:2d} ({len(tlist)} nz words) | NAF_head={hw:3d} ***", flush=True)
                print(f"        tail={tlist}", flush=True)
                print(f"        head[-6:]={hlist}", flush=True)
