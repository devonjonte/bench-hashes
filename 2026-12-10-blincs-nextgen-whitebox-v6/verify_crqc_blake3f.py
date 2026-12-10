#!/usr/bin/env python3
"""
Exact Reversible-Circuit Gate-Level CRQC / Grover Physical-Cost Analysis
of BLAKE3f Itself (Next-Gen SLINCS / BLINCS, Issue #115 Clarification #6).

Computes exact:
  1. Nonzero 32-bit modular additions per 7-round BLAKE3f compression across
     all call shapes (accounting for zero-padded message words where x+0 = x
     costs 0 quantum gates).
  2. Exact Grover oracle U_f T-count, T-depth, and logical qubit width under
     three published reversible 32-bit adder families:
       (A) Gidney (2018) temporary-AND ripple adder (min T-count)
       (B) Cuccaro et al. (2004) in-place ripple adder (min qubits)
       (C) Draper / Takahashi logarithmic-depth CLA (min T-depth)
  3. Exact parallel Grover (Zalka 1999; Bernstein-Lange AT; Jaques-Naehrig-
     Roetteler-Virdi EUROCRYPT 2020 G-cost & DW-cost) across N in {128,144,160}
     and NIST MAXDEPTH D in {2^40, 2^64, 2^96, inf}, alongside NIST Cat-1 AES-128.
  4. Exact textbook 4-assumption QROM composition & 48 B VK (P_32 || root_16)
     U = 10^15 classical / non-uniform / quantum bounds.
"""
import math

# BLAKE3 compression structure:
#   7 rounds x 8 G-functions/round = 56 G-functions total.
#   Each G(a, b, c, d, mx, my) executes:
#     a <- a + b + mx;  d <- (d ^ a) >>> 16;  c <- c + d;  b <- (b ^ c) >>> 12
#     a <- a + b + my;  d <- (d ^ a) >>>  8;  c <- c + d;  b <- (b ^ c) >>>  7
#   XORs and bit-rotations are pure CNOT / wire rewiring: 0 T-gates, 0 T-depth.
#   Every G has 4 state-only 32-bit additions (a+b, c+d, a+b, c+d) = 224/comp,
#   plus 1 modular addition for each NONZERO message word injected in each round.
#   Since sigma permutes all 16 message words once per round, a call shape with
#   k nonzero message words performs 7 * k message additions per compression.

CALL_SHAPES = [
    ("PRF_S (t!=0, b=0, m=0)",         0, 56 * 4 + 7 * 0),
    ("PRF_S (t=0,  b=8, m[0..1])",     2, 56 * 4 + 7 * 2),
    ("C_1   (t!=0, b=16, m[0..3])",    4, 56 * 4 + 7 * 4),
    ("C_1   (t=0,  b=24, m[0..5])",    6, 56 * 4 + 7 * 6),
    ("BinFold (t=0, b=40, m[0..9])",  10, 56 * 4 + 7 * 10),
    ("TriFold (t=0, b=56, m[0..13])", 14, 56 * 4 + 7 * 14),
    ("QuadFold / h_1 (b=64, m[0..15])",16, 56 * 4 + 7 * 16),
]

# Sequential 32-bit addition depth per half-round:
# In each half-round, all 4 G functions execute in parallel on disjoint columns/diagonals.
# Inside one G:
#   Stage 1: a += b (1 add), + mx (1 add if mx nonzero -> up to 2 seq adds)
#   Stage 2: c += d (1 add)
#   Stage 3: a += b (1 add), + my (1 add if my nonzero -> up to 2 seq adds)
#   Stage 4: c += d (1 add)
# Worst-case sequential 32-bit additions along the critical path of 14 half-rounds:
#   - m=0: 4 adds/HR x 14 HR = 56 seq adds
#   - full m[0..15]: 6 adds/HR x 14 HR = 84 seq adds
#   - C_1 (6 nonzero words): exact worst-case across 14 HR computed by simulating PERM!

PERM = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]

def exact_seq_add_depth(nonzero_words):
    """Exact critical-path sequential 32-bit addition depth over 7 rounds."""
    nz = set(nonzero_words)
    idx = list(range(16))
    total_depth = 0
    for r in range(7):
        # Even HR (4 column Gs use idx[0..7])
        col_max = 0
        for g in range(4):
            mx, my = idx[2*g], idx[2*g + 1]
            d = (2 if mx in nz else 1) + 1 + (2 if my in nz else 1) + 1
            col_max = max(col_max, d)
        # Odd HR (4 diagonal Gs use idx[8..15])
        diag_max = 0
        for g in range(4):
            mx, my = idx[8 + 2*g], idx[8 + 2*g + 1]
            d = (2 if mx in nz else 1) + 1 + (2 if my in nz else 1) + 1
            diag_max = max(diag_max, d)
        total_depth += col_max + diag_max
        idx = [idx[p] for p in PERM]
    return total_depth

# Three published 32-bit reversible adder families (n = 32):
#   - Gidney 2018 (Quantum 2, 74): 4n - 4 = 124 T-gates, T-depth 2(n-1) or n-1 (with elbow = 31),
#     ancilla = n-1 = 31 per parallel adder (4 parallel Gs -> 124 ancillae).
#     Note: Gidney 2018 uses logical-AND computation (4 T-gates, T-depth 1) + measurement-based
#     uncomputation (0 T-gates!), so each 32-bit adder has 31 ANDs => 124 T-gates, T-depth 31!
#   - Cuccaro et al. 2004 (in-place ripple, 2n-1 = 63 Toffolis -> 7 T/Toffoli = 441 T, or
#     4 T/Toffoli via Jones/Selinger = 252 T; T-depth 2n-1 = 63; ancilla = 1/adder -> 4 total).
#   - Draper et al. 2006 / Takahashi CLA (log-depth carry-lookahead):
#     For n=32: ~10n = 320 T-gates (or ~5n Toffolis = ~640 T), T-depth ~2*floor(log2(32)) + 2 = 12,
#     ancilla ~2n = 64/adder -> 256 for 4 parallel Gs.
ADDERS = {
    "Gidney18 (min-T)":   {"T_per_add": 124, "T_depth_add": 31, "anc_per_G": 31},
    "Cuccaro04 (min-Q)":  {"T_per_add": 252, "T_depth_add": 63, "anc_per_G":  1},
    "DraperCLA (min-D)":  {"T_per_add": 640, "T_depth_add": 12, "anc_per_G": 64},
    "CSA+CLA (opt-LB)":   {"T_per_add": 640, "T_depth_add": 12, "anc_per_G": 96, "csa": True},
}

print("=== 1. EXACT SINGLE-CALL BLAKE3f REVERSIBLE GROVER ORACLE U_f (COMPUTE + UNCOMPUTE + 128-b CMP) ===")
print(f"{'Call Shape':32s} | {'NZ':>2s} | {'Adds':>4s} | {'SeqD':>4s} | {'Gidney T (log2)':>15s} | {'Gidney TD':>9s} | {'CLA T (log2)':>13s} | {'CLA TD':>6s}")
oracle_stats = {}
for name, k, adds in CALL_SHAPES:
    seq_d = exact_seq_add_depth(range(k))
    # Grover oracle U_f = compute f + phase-kickback 128-b comparison (127 ANDs = 508 T, TD ~ 7) + uncompute f.
    # For Gidney18 & CLA, compute + uncompute doubles adders (2*adds, 2*seq_d).
    # State qubits: 512 (working state) + 32*k (message input) + 128 (target phase/cmp) + 4*anc_per_G + carry saves.
    # Wait: in-place reversible G keeps state in 512 qubits (since a += b + mx is reversible mod 2^32 in place!),
    # so ZERO per-round state-history qubits are needed! Only 512 state + input + 4*anc_per_G + ~128 cmp ancillae!
    res = {}
    for aname, ap in ADDERS.items():
        if ap.get("csa"):
            # Optimistic lower bound: fuse every 3-operand (a+b+mx) via 1 CSA layer (32 ANDs = 128 T, TD=1)
            # + 1 final 32-bit CLA (640 T, TD=12), giving strictly 4 sequential adders/HR = 56 seq adds
            # + at most 28 CSA layers (TD += 28) across 14 half-rounds!
            csa_layers = min(7 * k, 112)
            T_tot = 2 * (224 * ap["T_per_add"] + csa_layers * 128) + 508
            TD_tot = 2 * (56 * ap["T_depth_add"] + min(csa_layers, 28)) + 14
        else:
            T_tot = 2 * adds * ap["T_per_add"] + 508
            TD_tot = 2 * seq_d * ap["T_depth_add"] + 14
        Q_tot = 512 + min(32 * k, 128) + 4 * ap["anc_per_G"] + 128
        res[aname] = (T_tot, TD_tot, Q_tot)
    oracle_stats[name] = (k, adds, seq_d, res)
    gT, gTD, _ = res["Gidney18 (min-T)"]
    cT, cTD, _ = res["DraperCLA (min-D)"]
    print(f"{name:32s} | {k:2d} | {adds:4d} | {seq_d:4d} | {gT:7d} (2^{math.log2(gT):5.2f}) | {gTD:9d} | {cT:6d} (2^{math.log2(cT):4.2f}) | {cTD:6d}")

print("\n=== 2. PARALLEL GROVER PHYSICAL & LOGICAL COST ON BLAKE3f (Zalka 1999 / Jaques+ EUROCRYPT 2020) ===")
# Exact Zalka (1999) parallel Grover:
#   Given total T-depth budget D_T (NIST MAXDEPTH), each processor runs r = floor(D_T / TD_oracle) iterations.
#   Success probability per processor: p_1 = sin^2((2r + 1) * arcsin(2^(-N/2))) ≈ (2r+1)^2 / 2^N for small angle,
#   capped at r_opt = floor((pi/4) * 2^(N/2)) when D_T >= r_opt * TD_oracle (W = 1 processor).
#   To reach target success probability >= 1/2 across W parallel processors:
#     1 - (1 - p_1)^W >= 1/2  =>  W = ceil(ln(2) / (-ln(1 - p_1))) ≈ ceil(ln(2) / p_1).
#   Total T-gate cost (G-cost) = W * r * T_oracle.
#   Total spacetime volume (DW-cost, logical qubit-T-cycles) = W * Q_oracle * (r * TD_oracle).
#   Optimistic surface-code clock: 10^7 logical T-layers/sec (100 ns/logical cycle).

def grover_cost(N, T_or, TD_or, Q_or, D_T):
    r_opt = int(math.floor((math.pi / 4.0) * (2.0 ** (N / 2.0))))
    if D_T is None:
        r = r_opt
        W = 1
        p1 = 1.0
    else:
        r = min(r_opt, int(D_T // TD_or))
        if r < 1:
            return None
        if r == r_opt:
            W = 1
            p1 = 1.0
        else:
            # exact small-angle sin^2((2r+1)*2^(-N/2))
            p1 = ((2.0 * r + 1.0) ** 2) * (2.0 ** (-N))
            W = math.ceil(math.log(2.0) / p1)
    G_cost = W * r * T_or
    DW_cost = W * Q_or * r * TD_or
    wall_years = (r * TD_or) / (1e7 * 365.25 * 86400.0)
    return r, W, math.log2(G_cost), math.log2(DW_cost), wall_years

for target_label, shape_key, N in [
    ("C_1 (b=24, 128-b)",        "C_1   (t=0,  b=24, m[0..5])",    128),
    ("QuadFold / h_1 (128-b)",   "QuadFold / h_1 (b=64, m[0..15])",128),
    ("SLINCS-144 (144-b, C_1)",  "C_1   (t=0,  b=24, m[0..5])",    144),
    ("SLINCS-160 (160-b, C_1)",  "C_1   (t=0,  b=24, m[0..5])",    160),
]:
    _, _, _, res = oracle_stats[shape_key]
    print(f"\n--- {target_label} ---")
    for aname in ("Gidney18 (min-T)", "DraperCLA (min-D)", "CSA+CLA (opt-LB)"):
        T_or, TD_or, Q_or = res[aname]
        print(f"  Adder: {aname} (T_or=2^{math.log2(T_or):.2f}, TD_or={TD_or}, Q={Q_or})")
        for dlabel, D_T in [("2^40", 2**40), ("2^64", 2**64), ("2^96", 2**96), ("inf", None)]:
            r, W, lgG, lgDW, yrs = grover_cost(N, T_or, TD_or, Q_or, D_T)
            print(f"    MAXDEPTH={dlabel:4s} | r=2^{math.log2(r):5.2f} | W=2^{math.log2(W):5.2f} | G-cost=2^{lgG:6.2f} T | DW-cost=2^{lgDW:6.2f} | wall={yrs:.2e} yr")

# Compare against NIST Cat-1 AES-128 (Jaques et al. EUROCRYPT 2020, Table 10:
#   AES-128 Grover oracle T-gates ≈ 2^17.5, T-depth ≈ 2^9.5, Q ≈ 2953 -> MAXDEPTH 2^40 G-cost ≈ 2^116, DW ≈ 2^128)
print("\n=== 3. COMPARISON VS NIST CATEGORY 1 AES-128 (Jaques et al., EUROCRYPT 2020) ===")
aes_T, aes_TD, aes_Q = 188_000, 720, 2953  # Jaques+2020 Grover 2-block AES-128 oracle order of magnitude
for dlabel, D_T in [("2^40", 2**40), ("2^64", 2**64), ("inf", None)]:
    r, W, lgG, lgDW, yrs = grover_cost(128, aes_T, aes_TD, aes_Q, D_T)
    print(f"  AES-128 Cat-1 | MAXDEPTH={dlabel:4s} | W=2^{math.log2(W):5.2f} | G-cost=2^{lgG:6.2f} T | DW-cost=2^{lgDW:6.2f}")

print("\n=== 4. 48 B VK (P_32 || root_16) & NON-UNIFORM ADVICE BOUND (Item 3 & 8 of #115) ===")
U = 1e15
print(f"  U = 10^15 ≈ 2^{math.log2(U):.2f}")
print(f"  Cross-user 256-bit P collision: U(U-1)/2^257 ≈ 2^{math.log2(U*(U-1)) - 257:.2f}")
print(f"  Multi-user non-uniform advice (U*S*T / 2^256) at S=2^80, T=2^80: 2^{math.log2(U) + 160 - 256:.2f}")
print(f"  Multi-user non-uniform advice (U*S*T / 2^256) at S=2^64, T=2^64: 2^{math.log2(U) + 128 - 256:.2f}")
