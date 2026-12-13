#!/usr/bin/env python3
"""
WAVE 66D (TOCK 3 — 32-BIT SHA-256 vs. 64-BIT SHA-512 σ_1 SIGNED-MODULAR CONTRACTION SEPARATION!):
Check with Kissat + drat-trim:
  1. Can SHA-256 σ_1(x) = ror17 ^ ror19 ^ shr10 map a 1-bit signed diff (NAF=1) to a 1-bit signed diff (NAF=1)?
     YES! (e.g., +4 -> -2^{15}, -8 -> +2^{16}) — AND enumerate ALL (din, dout) NAF=1 -> NAF=1 transitions!
  2. Can SHA-512 σ_1(x) = ror19 ^ ror61 ^ shr6 map ANY 1-bit signed diff (NAF=1) to ANY 1-bit signed diff (NAF=1)?!
     If UNSAT [drat-trim], that proves a brand-new 32->64 width reversal caused by (19-17=2) vs (61-19=42/22)!
  3. Also check SHA-512 σ_1 3-step cycle min NAF weight (NAF(d0)+NAF(d1)+NAF(d2) <= 4, 5, 6)!
"""
import subprocess
from wave55b_lib import CNF, run_kissat
from wave65a_SHA256_R39_R40_SIGNED_MODULAR_OFFENSE import add_s1, add_naf_diff, s1_py, naf_weight_py
from wave66b_DRAT_OPTIMALITY_AND_SHA512_S1_QUENCH import add_s1_64, add_naf_diff64, s1_64, naf_weight64_py, cnf_xor2

def test_s1_1to1_sha256():
    cnf = CNF()
    X = [cnf.var() for _ in range(32)]; Xp = [cnf.var() for _ in range(32)]
    nz = []
    for i in range(32):
        d = cnf.var(); cnf_xor2(cnf, d, X[i], Xp[i]); nz.append(d)
    cnf.add(*nz)
    in_naf = []; add_naf_diff(cnf, X, Xp, in_naf)
    out_naf = []; add_naf_diff(cnf, add_s1(cnf, X), add_s1(cnf, Xp), out_naf)
    cnf.add_at_most_k(in_naf, 1)
    cnf.add_at_most_k(out_naf, 1)
    st, dt, dv = run_kissat(cnf, "w66d_s256_1to1", timeout=30, check_drat=True)
    print(f"  [SHA-256 σ_1: NAF=1 -> NAF=1] {st} ({dt:.3f}s) {dv}", flush=True)

def test_s1_1to1_sha512(out_cap, check_drat=True):
    cnf = CNF()
    X = [cnf.var() for _ in range(64)]; Xp = [cnf.var() for _ in range(64)]
    nz = []
    for i in range(64):
        d = cnf.var(); cnf_xor2(cnf, d, X[i], Xp[i]); nz.append(d)
    cnf.add(*nz)
    in_naf = add_naf_diff64(cnf, X, Xp)
    out_naf = add_naf_diff64(cnf, add_s1_64(cnf, X), add_s1_64(cnf, Xp))
    cnf.add_at_most_k(in_naf, 1)
    cnf.add_at_most_k(out_naf, out_cap)
    st, dt, dv = run_kissat(cnf, f"w66d_s512_1to{out_cap}", timeout=60, check_drat=check_drat)
    print(f"  [SHA-512 σ_1: NAF=1 -> NAF<={out_cap}] {st} ({dt:.3f}s) {dv}", flush=True)
    if st == "SAT":
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"/tmp/w55bf_w66d_s512_1to{out_cap}.cnf"], capture_output=True, text=True)
        vs = {}
        for ln in res.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    v = int(tok)
                    if v != 0: vs[abs(v)] = 1 if v > 0 else 0
        val = lambda vec: sum((vs[vec[i]] << i) for i in range(64))
        x = val(X); xp = val(Xp)
        din = (xp - x) & 0xffffffffffffffff
        dout = (s1_64(xp) - s1_64(x)) & 0xffffffffffffffff
        print(f"    WITNESS: x=0x{x:016x} din=0x{din:016x} (NAF={naf_weight64_py(din)}) -> dout=0x{dout:016x} (NAF={naf_weight64_py(dout)})", flush=True)

def test_s1_1to1_sha256_all():
    # Enumerate all (k, sign) for SHA-256 σ_1: how many of 64 signed 1-bit inputs admit NAF(dout)==1?
    hits = []
    for k in range(32):
        for sgn in (+1, -1):
            din = (sgn * (1 << k)) & 0xffffffff
            cnf = CNF()
            X = [cnf.var() for _ in range(32)]; Xp = [cnf.var() for _ in range(32)]
            # Fix Xp = X + din via NAF single lit? Simpler: add_mod32(X, const) -> or reuse add_naf_diff with P/N fixed!
            # Direct ripple-carry X + din == Xp:
            c = None
            for i in range(32):
                bi = (din >> i) & 1
                if i == 0:
                    if bi == 0: cnf.eq(Xp[0], X[0]); c = 0
                    else:       cnf.add(-Xp[0], -X[0]); cnf.add(Xp[0], X[0]); c = X[0]
                else:
                    if c == 0:
                        if bi == 0: cnf.eq(Xp[i], X[i])
                        else:       cnf.add(-Xp[i], -X[i]); cnf.add(Xp[i], X[i]); c = X[i]
                    else:
                        if bi == 0:
                            cnf_xor2(cnf, Xp[i], X[i], c)
                            cn = cnf.var(); cnf.add(-cn, X[i]); cnf.add(-cn, c); cnf.add(cn, -X[i], -c); c = cn
                        else:
                            # X[i] ^ 1 ^ c = ~(X[i] ^ c), carry = X[i] | c
                            t = cnf.var(); cnf_xor2(cnf, t, X[i], c)
                            cnf.add(-Xp[i], -t); cnf.add(Xp[i], t)
                            cn = cnf.var(); cnf.add(-X[i], cn); cnf.add(-c, cn); cnf.add(X[i], c, -cn); c = cn
            out_naf = []; add_naf_diff(cnf, add_s1(cnf, X), add_s1(cnf, Xp), out_naf)
            cnf.add_at_most_k(out_naf, 1)
            st, _, _ = run_kissat(cnf, "w66d_enum", timeout=5)
            if st == "SAT": hits.append((k, sgn))
    print(f"  [SHA-256 σ_1 EXACT CENSUS] {len(hits)} / 64 single-bit inputs admit NAF(δσ_1)==1: bits={sorted(set(k for k,_ in hits))}", flush=True)

if __name__ == "__main__":
    print("=== WAVE 66D: SHA-256 vs. SHA-512 σ_1 SIGNED-MODULAR CONTRACTION SEPARATION ===", flush=True)
    test_s1_1to1_sha256()
    test_s1_1to1_sha256_all()
    test_s1_1to1_sha512(1, check_drat=True)
    test_s1_1to1_sha512(2, check_drat=False)
