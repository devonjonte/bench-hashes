#!/usr/bin/env python3
"""
WAVE 66B (TOCK 3 — EXACT GLOBAL OPTIMALITY DRAT-TRIM + 64-BIT SHA-512 GENERALIZATION!):
Part 1: Test GLOBAL OPTIMALITY (with drat-trim s VERIFIED!) of Wave 65's concrete pairs:
  - SHA256-r39 (s=16, q=13): we found NAF_tail=3 SAT in 1.19s. Is NAF_tail <= 2 UNSAT [drat-trim]?!
  - SHA256-r40 (s=17, q=15 max quiet zone!): we found NAF_tail=6 SAT. Is NAF_tail <= 5 UNSAT [drat-trim]?!
  - SHA256-r40 (s=18, q=14): is NAF_tail <= 5 UNSAT [drat-trim]?!
Part 2: Exact 64-bit FIPS 180-4 SHA-512 concrete-pair (W, W') NAF SAT encoder!
  - Verify official SHA-512("abc") KAT bit-exact first!
  - Compare 64-bit SHA-512 vs 32-bit SHA-256 at:
    (a) r39 (s=16, q=13): NAF_tail <= 2, 3, 4!
    (b) r40 (s=17, q=15 max quiet zone): NAF_tail <= 5, 6, 7, 8, 10!
  - Does 64-bit SHA-512 ALSO have a self-quenching σ_1 cycle (1 -> 2 -> 1 -> 1)?!
"""
import subprocess, time, hashlib
from concurrent.futures import ProcessPoolExecutor
from wave55b_lib import CNF, run_kissat
from wave65a_SHA256_R39_R40_SIGNED_MODULAR_OFFENSE import build_sha256_pair_naf

# === Exact 64-bit SHA-512 message expansion KAT ===
def ror64(x, r): return ((x >> r) | ((x << (64 - r)) & 0xffffffffffffffff)) & 0xffffffffffffffff
def s0_64(x): return ror64(x, 1) ^ ror64(x, 8) ^ (x >> 7)
def s1_64(x): return ror64(x, 19) ^ ror64(x, 61) ^ (x >> 6)

def expand512_py(W16, nr):
    W = list(W16)
    for t in range(16, nr):
        W.append((s1_64(W[t-2]) + W[t-7] + s0_64(W[t-15]) + W[t-16]) & 0xffffffffffffffff)
    return W

def naf_weight64_py(d):
    d &= 0xffffffffffffffff
    w = 0
    while d:
        if d & 1:
            z = 2 - (d & 3)
            d = (d - z) >> 1
            w += 1
        else:
            d >>= 1
    return w

def verify_sha512_kat():
    # Official FIPS 180-4 SHA-512("abc")
    K512 = [
        0x428a2f98d728ae22,0x7137449123ef65cd,0xb5c0fbcfec4d3b2f,0xe9b5dba58189dbbc,
        0x3956c25bf348b538,0x59f111f1b605d019,0x923f82a4af194f9b,0xab1c5ed5da6d8118,
        0xd807aa98a3030242,0x12835b0145706fbe,0x243185be4ee4b28c,0x550c7dc3d5ffb4e2,
        0x72be5d74f27b896f,0x80deb1fe3b1696b1,0x9bdc06a725c71235,0xc19bf174cf692694,
        0xe49b69c19ef14ad2,0xefbe4786384f25e3,0x0fc19dc68b8cd5b5,0x240ca1cc77ac9c65,
        0x2de92c6f592b0275,0x4a7484aa6ea6e483,0x5cb0a9dcbd41fbd4,0x76f988da831153b5,
        0x983e5152ee66dfab,0xa831c66d2db43210,0xb00327c898fb213f,0xbf597fc7beef0ee4,
        0xc6e00bf33da88fc2,0xd5a79147930aa725,0x06ca6351e003826f,0x142929670a0e6e70,
        0x27b70a8546d22ffc,0x2e1b21385c26c926,0x4d2c6dfc5ac42aed,0x53380d139d95b3df,
        0x650a73548baf63de,0x766a0abb3c77b2a8,0x81c2c92e47edaee6,0x92722c851482353b,
        0xa2bfe8a14cf10364,0xa81a664bbc423001,0xc24b8b70d0f89791,0xc76c51a30654be30,
        0xd192e819d6ef5218,0xd69906245565a910,0xf40e35855771202a,0x106aa07032bbd1b8,
        0x19a4c116b8d2d0c8,0x1e376c085141ab53,0x2748774cdf8eeb99,0x34b0bcb5e19b48a8,
        0x391c0cb3c5c95a63,0x4ed8aa4ae3418acb,0x5b9cca4f7763e373,0x682e6ff3d6b2b8a3,
        0x748f82ee5defb2fc,0x78a5636f43172f60,0x84c87814a1f0ab72,0x8cc702081a6439ec,
        0x90befffa23631e28,0xa4506cebde82bde9,0xbef9a3f7b2c67915,0xc67178f2e372532b,
        0xca273eceea26619c,0xd186b8c721c0c207,0xeada7dd6cde0eb1e,0xf57d4f7fee6ed178,
        0x06f067aa72176fba,0x0a637dc5a2c898a6,0x113f9804bef90dae,0x1b710b35131c471b,
        0x28db77f523047d84,0x32caab7b40c72493,0x3c9ebe0a15c9bebc,0x431d67c49c100d4c,
        0x4cc5d4becb3e42b6,0x597f299cfc657e2a,0x5fcb6fab3ad6faec,0x6c44198c4a475817,
    ]
    IV = [0x6a09e667f3bcc908,0xbb67ae8584caa73b,0x3c6ef372fe94f82b,0xa54ff53a5f1d36f1,
          0x510e527fade682d1,0x9b05688c2b3e6c1f,0x1f83d9abfb41bd6b,0x5be0cd19137e2179]
    M = [0]*16; M[0] = 0x6162638000000000; M[15] = 24
    W = expand512_py(M, 80)
    a,b,c,d,e,f,g,h = IV
    for t in range(80):
        S1 = ror64(e,14)^ror64(e,18)^ror64(e,41); ch = (e&f)^((~e)&g)
        t1 = (h + S1 + ch + K512[t] + W[t]) & 0xffffffffffffffff
        S0 = ror64(a,28)^ror64(a,34)^ror64(a,39); maj = (a&b)^(a&c)^(b&c)
        t2 = (S0 + maj) & 0xffffffffffffffff
        h,g,f,e,d,c,b,a = g,f,e,(d+t1)&0xffffffffffffffff,c,b,a,(t1+t2)&0xffffffffffffffff
    H = "".join(f"{(IV[i]+x)&0xffffffffffffffff:016x}" for i,x in enumerate([a,b,c,d,e,f,g,h]))
    ref = hashlib.sha512(b"abc").hexdigest()
    assert H == ref, f"SHA-512 KAT mismatch: {H} != {ref}"
    print(f"SHA-512('abc') KAT BIT-EXACT PASS: {H[:32]}...{H[-16:]}")

# === 64-bit CNF primitives (using wave55b_lib.CNF exact API: .var(), .add(*lits), .add_at_most_k) ===
def cnf_xor2(cnf, z, a, b):
    cnf.add(-a,-b,-z); cnf.add(a,b,-z); cnf.add(a,-b,z); cnf.add(-a,b,z)
def cnf_xor3(cnf, z, a, b, c):
    t = cnf.var(); cnf_xor2(cnf, t, a, b); cnf_xor2(cnf, z, t, c)
def cnf_and2(cnf, z, a, b):
    cnf.add(-z, a); cnf.add(-z, b); cnf.add(z, -a, -b)

def add_mod64(cnf, A, B):
    S = [cnf.var() for _ in range(64)]
    c = None
    for i in range(64):
        if i == 0:
            cnf_xor2(cnf, S[0], A[0], B[0])
            c = cnf.var(); cnf_and2(cnf, c, A[0], B[0])
        else:
            cnf_xor3(cnf, S[i], A[i], B[i], c)
            if i < 63:
                cn = cnf.var()
                a, b, cin = A[i], B[i], c
                cnf.add(-a, -b, cn); cnf.add(-a, -cin, cn); cnf.add(-b, -cin, cn)
                cnf.add(a, b, -cn);  cnf.add(a, cin, -cn);  cnf.add(b, cin, -cn)
                c = cn
    return S

def add_s0_64(cnf, X):
    O = [cnf.var() for _ in range(64)]
    for i in range(64):
        a = X[(i + 1) % 64]; b = X[(i + 8) % 64]
        if i + 7 < 64: cnf_xor3(cnf, O[i], a, b, X[i + 7])
        else:          cnf_xor2(cnf, O[i], a, b)
    return O

def add_s1_64(cnf, X):
    O = [cnf.var() for _ in range(64)]
    for i in range(64):
        a = X[(i + 19) % 64]; b = X[(i + 61) % 64]
        if i + 6 < 64: cnf_xor3(cnf, O[i], a, b, X[i + 6])
        else:          cnf_xor2(cnf, O[i], a, b)
    return O

def add_naf_diff64(cnf, A, B):
    P = [cnf.var() for _ in range(64)]
    N = [cnf.var() for _ in range(64)]
    lhs = add_mod64(cnf, B, N)
    rhs = add_mod64(cnf, A, P)
    for i in range(64):
        cnf.eq(lhs[i], rhs[i]); cnf.add(-P[i], -N[i])
    return P + N

def build_sha512_pair_naf(n_rounds, s, qlen, tail_cap):
    cnf = CNF()
    W  = [[cnf.var() for _ in range(64)] for _ in range(16)]
    Wp = [[cnf.var() for _ in range(64)] for _ in range(16)]
    for t in range(16, n_rounds):
        for arr in (W, Wp):
            u1 = add_mod64(cnf, add_s1_64(cnf, arr[t-2]), arr[t-7])
            u2 = add_mod64(cnf, add_s0_64(cnf, arr[t-15]), arr[t-16])
            arr.append(add_mod64(cnf, u1, u2))
    for t in range(s, s + qlen):
        cnf.eq_vec(W[t], Wp[t])
    nz = []
    for t in range(s + qlen, n_rounds):
        for i in range(64):
            d = cnf.var(); cnf_xor2(cnf, d, W[t][i], Wp[t][i]); nz.append(d)
    cnf.add(*nz)
    tail_lits = []
    for t in range(s + qlen, n_rounds):
        tail_lits.extend(add_naf_diff64(cnf, W[t], Wp[t]))
    cnf.add_at_most_k(tail_lits, tail_cap)
    return cnf, W, Wp

def run_drat_job(args):
    name, nr, s, ql, tc, timeout = args
    cnf, _, _, _, _ = build_sha256_pair_naf(nr, s, ql, tc, None)
    st, dt, dv = run_kissat(cnf, f"w66b_{name}", timeout=timeout, check_drat=True)
    return (name, nr, s, ql, tc, st, dt, dv)

def run_sha512_job(args):
    name, nr, s, ql, tc, timeout = args
    cnf, W, Wp = build_sha512_pair_naf(nr, s, ql, tc)
    st, dt, _ = run_kissat(cnf, f"w66b_{name}", timeout=timeout, check_drat=False)
    info = None
    if st == "SAT":
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"/tmp/w55bf_w66b_{name}.cnf"], capture_output=True, text=True)
        vs = {}
        for ln in res.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    v = int(tok)
                    if v != 0: vs[abs(v)] = 1 if v > 0 else 0
        val = lambda vec: sum((vs[vec[i]] << i) for i in range(64))
        W16 = [val(W[t]) for t in range(16)]; Wp16 = [val(Wp[t]) for t in range(16)]
        We = expand512_py(W16, nr); Wpe = expand512_py(Wp16, nr)
        assert all(We[t] == Wpe[t] for t in range(s, s + ql))
        tl = [(t, f"0x{(Wpe[t]-We[t])&0xffffffffffffffff:016x}", naf_weight64_py(Wpe[t]-We[t]))
              for t in range(s + ql, nr) if We[t] != Wpe[t]]
        tw = sum(x[2] for x in tl)
        assert 0 < tw <= tc
        info = (tw, tl)
    return (name, nr, s, ql, tc, st, dt, info)

if __name__ == "__main__":
    verify_sha512_kat()
    print("\n=== PART 1: EXACT GLOBAL OPTIMALITY (drat-trim s VERIFIED!) ON SHA-256 WAVE 65 WITNESSES ===", flush=True)
    drat_jobs = [
        ("sha256_r39_s16_q13_t2", 39, 16, 13, 2, 60),
        ("sha256_r40_s17_q15_t5", 40, 17, 15, 5, 90),
        ("sha256_r40_s18_q14_t5", 40, 18, 14, 5, 90),
        ("sha256_r40_s16_q15_t7", 40, 16, 15, 7, 90),
    ]
    with ProcessPoolExecutor(max_workers=4) as ex:
        for name, nr, s, ql, tc, st, dt, dv in ex.map(run_drat_job, drat_jobs):
            print(f"  [{name:22s}] r{nr} s={s} q={ql} t<={tc}: {st:7s} ({dt:5.2f}s) drat={dv}", flush=True)

    print("\n=== PART 2: 64-BIT SHA-512 CROSS-TARGET GENERALIZATION (r39 q=13 & r40 max-15 quiet zone!) ===", flush=True)
    s512_jobs = [
        ("sha512_r39_s16_q13_t2",  39, 16, 13,  2, 60),
        ("sha512_r39_s16_q13_t3",  39, 16, 13,  3, 60),
        ("sha512_r39_s16_q13_t4",  39, 16, 13,  4, 60),
        ("sha512_r40_s17_q15_t5",  40, 17, 15,  5, 60),
        ("sha512_r40_s17_q15_t6",  40, 17, 15,  6, 60),
        ("sha512_r40_s17_q15_t7",  40, 17, 15,  7, 60),
        ("sha512_r40_s17_q15_t8",  40, 17, 15,  8, 60),
        ("sha512_r40_s17_q15_t10", 40, 17, 15, 10, 60),
        ("sha512_r40_s18_q14_t6",  40, 18, 14,  6, 60),
        ("sha512_r40_s18_q14_t8",  40, 18, 14,  8, 60),
    ]
    with ProcessPoolExecutor(max_workers=10) as ex:
        for name, nr, s, ql, tc, st, dt, info in ex.map(run_sha512_job, s512_jobs):
            print(f"  [{name:22s}] r{nr} s={s} q={ql} t<={tc:2d}: {st:7s} ({dt:5.2f}s)", flush=True)
            if info:
                tw, tl = info
                print(f"    *** 64-BIT SHA-512 HIT!! NAF_tail={tw:2d} ({len(tl)} nz) | {tl} ***", flush=True)
