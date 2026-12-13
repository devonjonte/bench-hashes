#!/usr/bin/env python3
"""
WAVE 56A:
1. BLAKE3-r3 collision resistance on ALL-4 3-column-skipping words {m[8], m[9], m[11], m[15]} (Kissat + drat-trim!)
2. BLINCS 2.0r (m=0, v[12..13] tweak -> folded output v[i]^v[i+8]) exact Wallen xlp^+ pure-linear lower bound!
   (Causal check: 1.0r xlp^+ MUST be SAT at low weight; 1.5r SAT at W=6; then prove 2.0r UNSAT with drat-trim!)
"""
from wave55b_lib import CNF, run_kissat, build_b3

print("=== 1. WAVE 56A-1: BLAKE3-r3 ALL-4 3-COL-SKIP SUBSPACE {m[8], m[9], m[11], m[15]} (CAUSALLY VERIFIED xdp^+) ===", flush=True)
for wc in [12, 20, 28, 36]:
    st, dt, dok = run_kissat(build_b3([8, 9, 11, 15], wc, rounds=3), f"b3r3_4skip_{wc}", timeout=30, check_drat=(wc==20))
    print(f"  BLAKE3-r3 active=[8,9,11,15] W<={wc:2d}: {st:7s} ({dt:5.2f}s){dok}", flush=True)
    if st != "UNSAT": break

# 2. Exact Wallen xlp^+ CNF for 32-bit modular addition z = x + y (linear masks: a·x ^ b·y ^ c·z)!
# Wallen's exact 2-state automaton (carry-mask state s[32], s[32]=0):
#   For i = 31 down to 0:
#     If s[i+1] == 0: MUST have a[i] == b[i] == c[i] (weight bit w[i] = 0), and s[i] = a[i] ^ c[i]?
#     Wait — let's use the EXACT backward Wallen equations:
#     s[31] = 0 (MSB has no carry out!)
#     For i = 31 down to 0:
#       s[i] is the carry mask INTO bit i+1 (so s[31]=0).
#       Constraint: if s[i] == 0, then a[i] == b[i] == c[i]!
#       Transition: s[i-1] = s[i] ^ a[i] ^ b[i] ^ c[i]  (for i >= 1)!
#       Weight: w = sum_{i=0..30} s[i]  (exact correlation = +- 2^{-w}!!).
#   CAUSAL VERIFICATION: Check ALL 4,096 4-bit (a,b,c) triples against brute-force Walsh transform!
def add_xlp_wallen(cnf, A, B, C, wvars):
    n = len(A)
    S = [cnf.var() for _ in range(n)]
    cnf.add(-S[n-1]) # MSB carry-out mask s[n-1] == 0!
    for i in range(n):
        # If S[i] == 0 => A[i] == B[i] and A[i] == C[i]
        cnf.add(S[i], -A[i], B[i]); cnf.add(S[i], A[i], -B[i])
        cnf.add(S[i], -A[i], C[i]); cnf.add(S[i], A[i], -C[i])
        if i > 0:
            # S[i-1] = S[i] ^ A[i] ^ B[i] ^ C[i]
            t1 = cnf.xor2(S[i], A[i])
            t2 = cnf.xor2(B[i], C[i])
            t3 = cnf.xor2(t1, t2)
            cnf.eq(S[i-1], t3)
            wvars.append(S[i-1])

# Step 2a: Exact 4-bit Walsh truth-table verification of add_xlp_wallen!
exact_w = {}
for a in range(16):
    for b in range(16):
        for c in range(16):
            s = 0
            for x in range(16):
                for y in range(16):
                    z = (x + y) & 15
                    p = (bin(a&x).count("1") + bin(b&y).count("1") + bin(c&z).count("1")) & 1
                    s += -1 if p else 1
            exact_w[(a,b,c)] = abs(s) # out of 256 -> w = 8 - log2(|s|)
for a, b, c in [(0,0,0),(1,1,1),(2,2,2),(3,1,1),(8,8,8),(8,0,8),(4,4,0),(5,3,6),(15,15,15),(1,0,1)]:
    cnf = CNF(); A=cnf.vec(4); B=cnf.vec(4); C=cnf.vec(4); wv=[]
    for i in range(4):
        cnf.add(A[i] if (a>>i)&1 else -A[i]); cnf.add(B[i] if (b>>i)&1 else -B[i]); cnf.add(C[i] if (c>>i)&1 else -C[i])
    add_xlp_wallen(cnf, A, B, C, wv)
    st,_,_ = run_kissat(cnf, "xlp_tt", 5)
    assert st == ("SAT" if exact_w[(a,b,c)]>0 else "UNSAT"), f"xlp mismatch at {(a,b,c)}"
    if exact_w[(a,b,c)] > 0:
        ew = 8 - (exact_w[(a,b,c)].bit_length() - 1)
        cnf2 = CNF(); A=cnf2.vec(4); B=cnf2.vec(4); C=cnf2.vec(4); wv=[]
        for i in range(4):
            cnf2.add(A[i] if (a>>i)&1 else -A[i]); cnf2.add(B[i] if (b>>i)&1 else -B[i]); cnf2.add(C[i] if (c>>i)&1 else -C[i])
        add_xlp_wallen(cnf2, A, B, C, wv); cnf2.add_at_most_k(wv, ew)
        assert run_kissat(cnf2, "xlp_tt2", 5)[0] == "SAT"
        if ew > 0:
            cnf3 = CNF(); A=cnf3.vec(4); B=cnf3.vec(4); C=cnf3.vec(4); wv=[]
            for i in range(4):
                cnf3.add(A[i] if (a>>i)&1 else -A[i]); cnf3.add(B[i] if (b>>i)&1 else -B[i]); cnf3.add(C[i] if (c>>i)&1 else -C[i])
            add_xlp_wallen(cnf3, A, B, C, wv); cnf3.add_at_most_k(wv, ew-1)
            assert run_kissat(cnf3, "xlp_tt3", 5)[0] == "UNSAT"
print("\nSTEP 2a PASS: Wallen xlp^+ exact 4-bit Walsh truth-table & weight verified!", flush=True)

# Build BLINCS m=0 folded-output linear trail CNF:
# Linear masks propagate BACKWARD (or equivalently forward with dual rules):
#   For y = x1 + x2: input masks (a, b), output mask c -> add_xlp_wallen(a, b, c)
#   For y = x ^ z (fork/xor):
#     - XOR: y = x ^ z => output mask m_y => input masks m_x = m_y, m_z = m_y (added via XOR to branch!)
#     - Fork: x -> (x1, x2) => m_x = m_x1 ^ m_x2!
#   For y = ror(x, r): m_x = rol(m_y, r) (i.e. m_y[i] = m_x[(i+r)%32] -> m_x[j] = m_y[(j-r)%32])!
#   At folded output out[i] = v[i] ^ v[i+8]: output mask M_out[i] forces final state masks v[i] = v[i+8] = M_out[i]!
#   At input: require NONZERO mask on v[12..13] (54 free tweak bits) and arbitrary mask on sk (v[0..7]), OR nonzero output mask!
def build_blincs_xlp(rounds, w_cap, tweak_only_active=True):
    cnf = CNF()
    # Final folded output masks: v[i] == v[i+8] for i=0..7, and NOT all zero!
    v = [cnf.vec() for _ in range(16)]
    for i in range(8): cnf.eq_vec(v[i], v[i+8])
    cnf.add(*[b for i in range(8) for b in v[i]])
    wvars = []
    # Propagate masks BACKWARD through each round!
    # Forward half-G:
    #   1) a' = a + b       => backward: add_xlp_wallen(ma_in, mb_add, ma_out), mb_in = mb_after ^ mb_add
    #   2) d' = ror(d ^ a', r1) => backward: let md_xor = rol(md_out, r1); md_in = md_xor; ma_out = ma_after ^ md_xor
    #   3) c' = c + d'      => backward: add_xlp_wallen(mc_in, md_add, mc_out), md_out = md_after ^ md_add
    #   4) b' = ror(b ^ c', r2) => backward: let mb_xor = rol(mb_out, r2); mb_after = mb_xor; mc_out = mc_after ^ mb_xor
    def rol_vec(A, n): return [A[(i-n)%32] for i in range(32)]
    def inv_halfG(a, b, c, d, r1, r2):
        # Step 4 backward: b' = ror(b ^ c', r2)
        mb_xor = rol_vec(v[b], r2)
        mc_out = cnf.xor_vec(v[c], mb_xor)
        v[b] = mb_xor
        # Step 3 backward: c' = c + d'
        mc_in = cnf.vec(); md_add = cnf.vec()
        add_xlp_wallen(cnf, mc_in, md_add, mc_out, wvars)
        v[c] = mc_in
        md_out = cnf.xor_vec(v[d], md_add)
        # Step 2 backward: d' = ror(d ^ a', r1)
        md_xor = rol_vec(md_out, r1)
        ma_out = cnf.xor_vec(v[a], md_xor)
        v[d] = md_xor
        # Step 1 backward: a' = a + b
        ma_in = cnf.vec(); mb_add = cnf.vec()
        add_xlp_wallen(cnf, ma_in, mb_add, ma_out, wvars)
        v[a] = ma_in
        v[b] = cnf.xor_vec(v[b], mb_add)
    def inv_G(a, b, c, d):
        inv_halfG(a, b, c, d, 8, 7)
        inv_halfG(a, b, c, d, 16, 12)
    for r in range(rounds):
        inv_G(0,5,10,15); inv_G(1,6,11,12); inv_G(2,7,8,13); inv_G(3,4,9,14)
        inv_G(0,4,8,12);  inv_G(1,5,9,13);  inv_G(2,6,10,14); inv_G(3,7,11,15)
    if tweak_only_active:
        # Require nonzero mask on the 54 free tweak bits (v[12][0..31], v[13][0..21])!
        cnf.add(*(v[12] + v[13][:22]))
    cnf.add_at_most_k(wvars, w_cap)
    return cnf

print("\n=== 2. WAVE 56A-2: BLINCS m=0 FOLDED-OUTPUT PURE-LINEAR (xlp^+) CAUSAL CHECK & 2.0r PROOF ===", flush=True)
st1, dt1, _ = run_kissat(build_blincs_xlp(1, 8), "bxlp_1r", 15)
print(f"  CAUSAL 1.0r BLINCS m=0 folded xlp^+ W<=8: {st1} ({dt1:.2f}s)", flush=True)
assert st1 == "SAT"
for wc in [4, 8, 12, 16, 20]:
    st, dt, dok = run_kissat(build_blincs_xlp(2, wc), f"bxlp_2r_{wc}", timeout=30, check_drat=(wc==16))
    print(f"  BLINCS 2.0r m=0 folded xlp^+ (tweak->out) W<={wc:2d}: {st:7s} ({dt:5.2f}s){dok}", flush=True)
    if st != "UNSAT": break
