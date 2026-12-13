#!/usr/bin/env python3
"""
1. WAVE 59B: BLINCS 2.0r (m=0, v[12..13] tweak -> folded output v[i]^v[i+8]) Wallen xlp^+
   exact causal SAT check (0.5r Col & 1.0r W=INF) + 2.0r drat-trim lower bound!
2. WAVE 59C: SHA256-r39 (q=13) vs SHA256-r40 (q=14) exact SAT/UNSAT modular xdp^+ threshold!
"""
from wave55b_lib import CNF, run_kissat
from wave57b_CLEAN_R40_ALL8_SHIFTS import build_ms

def add_xlp_wallen(cnf, A, B, C, wvars):
    n = len(A)
    S = [cnf.var() for _ in range(n)]
    cnf.add(-S[n-1])
    for i in range(n):
        cnf.add(S[i], -A[i], B[i]); cnf.add(S[i], A[i], -B[i])
        cnf.add(S[i], -A[i], C[i]); cnf.add(S[i], A[i], -C[i])
        if i > 0:
            t1 = cnf.xor2(S[i], A[i]); t2 = cnf.xor2(B[i], C[i])
            cnf.eq(S[i-1], cnf.xor2(t1, t2))
            wvars.append(S[i-1])

def build_blincs_xlp_hr(half_rounds, w_cap, require_tweak_nz=True):
    cnf = CNF()
    v = [cnf.vec() for _ in range(16)]
    for i in range(8): cnf.eq_vec(v[i], v[i+8])
    cnf.add(*[b for i in range(8) for b in v[i]])
    wvars = []
    def rol_vec(A, n): return [A[(i-n)%32] for i in range(32)]
    def inv_halfG(a, b, c, d, r1, r2):
        mb_xor = rol_vec(v[b], r2)
        mc_out = cnf.xor_vec(v[c], mb_xor)
        v[b] = mb_xor
        mc_in = cnf.vec(); md_add = cnf.vec()
        add_xlp_wallen(cnf, mc_in, md_add, mc_out, wvars)
        v[c] = mc_in
        md_out = cnf.xor_vec(v[d], md_add)
        md_xor = rol_vec(md_out, r1)
        ma_out = cnf.xor_vec(v[a], md_xor)
        v[d] = md_xor
        ma_in = cnf.vec(); mb_add = cnf.vec()
        add_xlp_wallen(cnf, ma_in, mb_add, ma_out, wvars)
        v[a] = ma_in
        v[b] = cnf.xor_vec(v[b], mb_add)
    def inv_G(a, b, c, d):
        inv_halfG(a, b, c, d, 8, 7); inv_halfG(a, b, c, d, 16, 12)
    # Reverse order of half-rounds: hr-1 down to 0
    for h in range(half_rounds - 1, -1, -1):
        if (h & 1) == 1:
            inv_G(0,5,10,15); inv_G(1,6,11,12); inv_G(2,7,8,13); inv_G(3,4,9,14)
        else:
            inv_G(0,4,8,12); inv_G(1,5,9,13); inv_G(2,6,10,14); inv_G(3,7,11,15)
    if require_tweak_nz:
        cnf.add(*(v[12] + v[13][:22]))
    cnf.add_at_most_k(wvars, w_cap)
    return cnf

print("=== 1. WAVE 59B: BLINCS m=0 FOLDED WALLEN xlp^+ CAUSAL SAT + 2.0r PROOF ===", flush=True)
st_c1, dt_c1, _ = run_kissat(build_blincs_xlp_hr(1, 4), "xlp_hr1_w4", 15)
print(f"  CAUSAL HR=1 (0.5r Col) BLINCS folded xlp^+ W<=4: {st_c1} ({dt_c1:.2f}s)", flush=True)
assert st_c1 == "SAT"
st_c2, dt_c2, _ = run_kissat(build_blincs_xlp_hr(2, 999999), "xlp_hr2_inf", 15)
print(f"  CAUSAL HR=2 (1.0r)     BLINCS folded xlp^+ W=INF: {st_c2} ({dt_c2:.2f}s)", flush=True)
assert st_c2 == "SAT"
for wc in [4, 6, 8, 10]:
    st, dt, dok = run_kissat(build_blincs_xlp_hr(4, wc), f"xlp_hr4_w{wc}", timeout=30, check_drat=(wc==6))
    print(f"  BLINCS 2.0r (HR=4) m=0 folded xlp^+ (tweak->out) W<={wc:2d}: {st:7s} ({dt:5.2f}s){dok}", flush=True)
    if st != "UNSAT": break

print("\n=== 2. WAVE 59C: SHA256-r39 (q=13) vs SHA256-r40 (q=14) HIGHER WEIGHT THRESHOLDS ===", flush=True)
for nr, s, qlen, caps in [(39, 12, 13, [24, 28, 32, 40]), (40, 12, 14, [28, 32, 36, 40])]:
    for wc in caps:
        st, dt, dok = run_kissat(build_ms(nr, s, qlen, wc), f"w59c_r{nr}_s{s}_w{wc}", timeout=30, check_drat=(nr==40 and wc==28))
        print(f"  SHA256-r{nr} s={s} q={qlen} W<={wc:2d}: {st:7s} ({dt:5.2f}s){dok}", flush=True)
        if st != "UNSAT": break
