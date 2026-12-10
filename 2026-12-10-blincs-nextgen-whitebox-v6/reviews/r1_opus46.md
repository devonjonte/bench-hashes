# Adversarial Peer Review: Next-Generation BLINCS Companion Paper

## MUST-FIX (Mathematical/Factual/Soundness Defects)

### M1. Theorem 1 Tree-PRF: BCK96 cascade hybrid count is wrong
The bound claims cost "≤ 15 · InSec^{μ-PRF_cont}" by applying BCK96 across k=1..15 intra-chunk steps. BCK96 gives a hybrid over the *cascade length*, not a multiplicative factor of 15. For a cascade of length L, the BCK96 bound is L · ε where ε is single-step PRF advantage. But the bound applies this *per chunk* and then seemingly unions over chunks, yet the stated inequality has no Q_s or C_max multiplier on the cascade term—only Q_blk appears inside InSec. The second argument to InSec^{μ-PRF_cont}(f_B; Q_blk, Q_blk) is opaque: if Q_blk is the total number of continuation-CV compressions across all users and queries, the factor-15 is double-counting (the 15 steps are already inside Q_blk). If Q_blk counts *distinct prefix queries* at each cascade position, then the factor 15 is the hybrid steps, but the two arguments being identical (Q_blk, Q_blk) makes no sense for a multi-user PRF game (first arg = users, second = queries per user, or total queries?).

**Fix:** Clarify the PRF game interface. The natural BCK96 statement for a length-L cascade with q total queries gives advantage ≤ L · Adv^PRF(f; q). State whether the 15× is the hybrid steps or a loose union bound, and ensure Q_blk isn't counted twice.

### M2. QROM Composition §3.2: "identical standard-model inequality holds directly against quantum adversaries" is unsound
The paper claims that because each reduction B_i is a "straight-line black-box wrapper," the standard-model bound transfers verbatim to quantum adversaries. This is **false in general**. A straight-line classical reduction can be lifted to the QROM only if the reduction makes no measurement of the adversary's queries and the underlying game's oracles are implemented quantumly. The mere absence of rewinding is insufficient—the reduction must also not copy, measure, or branch on any quantum state. The paper provides zero formal argument that each B_i satisfies the recording-barrier conditions of [Zhandry12] or the "history-free" conditions needed for quantum lifting. This is the central security claim and it has a gap.

**Fix:** Either (a) state precisely which quantum-lifting theorem applies (e.g., Ambainis–Rosmanis–Unruh history-free reductions, or the specific "online" reduction framework of [HRS16]), verify each B_i satisfies its conditions, and cite it; or (b) demote the claim to a conjecture and flag the gap.

### M3. §3.2 Item 1: Multi-user PRF bound is stated incorrectly
"Adv^PRF_S + Adv^PRF_msg ≤ O(UQ²/2^256)" conflates two independent keyed families. Each has its own advantage term. For U users each with independent sk_seed and sk_prf, the correct multi-key Grover bound per family is O(UQ²/2^256) [HRS16 Thm 1], but summing two such terms gives O(2UQ²/2^256), and the constant matters for the "negligible until Q ≫ 2^100" claim (it doesn't change that conclusion, but the formula as written is sloppy for a publication venue).

**Fix:** Write the sum explicitly as two terms or state the per-family bound separately.

### M4. §3.2 Item 3: SM-UD QROM bound citation is wrong
The paper cites [HRS16] for "Adv^{SM-UD}_{U,p}(Q) ≤ O((Q+1)²/2^N)." HRS16 proves multi-target *preimage* and *second-preimage* bounds. It does not prove a UD (undetectability / indistinguishability) bound. UD is a distinguishing game (output vs. uniform), not a search game, and Grover lower bounds for search do not directly give distinguishing bounds. A quantum distinguisher with Q queries to a random function can distinguish it from a random permutation with advantage O(Q³/2^N) (or similar), but this is a different statement. The defense-in-depth parenthetical about "even if SM-UD broke completely" partially hedges this, but the main theorem-level claim is unsupported by the citation.

**Fix:** Either cite the correct QROM indistinguishability bound for UD (e.g., Zhandry's quantum PRF indistinguishability, or argue UD reduces to preimage search with a concrete reduction), or flag UD as not covered by the QROM composition and state that the standard-model reduction's UD term relies on classical hardness + the defense-in-depth ROM bound.

### M5. Slide audit §5.4: "455 fixed state bits" count is wrong
The paper counts: 256 (sk_seed) + 128 (IV_B3) + 7 (zero top bits of t_hi) + 32 (b=0) + 32 (d=27) = 455. But in a slide attack on R^7, the attacker seeks t, t' such that R(V⁰(t)) = V⁰(t'). The key bits sk_seed appear identically in both V⁰(t) and V⁰(t'), and IV_B3 appears identically in both—these are *constraints the slide equation must satisfy*, not independent random bits that "block" the slide. The correct analysis: V⁰ has 16 words; after one round R, the output must equal V⁰(t') which re-fixes h₀..h₇ = sk_seed, v₈..v₁₁ = IV, v₁₄ = b = 0, v₁₅ = d = 27. The slide constraint is 512 bits of equations (the full state must match), minus the degrees of freedom from choosing t and t' (2 × 57 = 114 bits). So the expected count is ~2^{114} · 2^{-512} = 2^{-398} per pair, or over (2^57)² pairs ≈ 2^{114-398} = 2^{-284}. The paper's "2^{-341}" (from (2^57)² · 2^{-455}) is numerically different and conceptually confused—the 455 is not a coherent quantity. The conclusion (no slide pairs) is likely still correct but the reasoning and the number are wrong.

**Fix:** Redo the slide analysis correctly: the constraint is that R maps a 512-bit state to another valid V⁰ state; count the degrees of freedom (the two counter values) vs. the total state constraints.

### M6. CRQC Table 6: Inconsistent b values
The table lists "BLAKE3f C₁ (b=24, 128 b)" in multiple rows, but §2 and Table 1 define C₁ as b=16. Where does b=24 come from? If this is a different call shape, it's undefined. If it's a typo for b=16, the adder counts are wrong (k=4 nonzero message words at b=16 gives 252 additions, not whatever b=24 implies).

**Fix:** Correct to b=16 throughout Table 6 for C₁, or explain what b=24 represents and add it to Table 1.

### M7. CRQC: Grover iteration count and parallelization formula
For N=128-bit search, optimal Grover uses r ≈ (π/4)·2^{64} ≈ 2^{63.65} iterations serially. With MAXDEPTH = 2^40, each oracle call costs TD_or T-depth, so serial depth per iteration = 2·TD_or (compute+uncompute). Total serial T-depth for r iterations = r · 2 · TD_or. Setting this ≤ 2^40 gives r ≤ 2^40/(2·TD_or). For Gidney with TD_or=4354≈2^{12.09}: r ≤ 2^40/2^{13.09} = 2^{26.91}. The table says r=2^{27.91} for b=16 Gidney—that's 2× too high, violating MAXDEPTH. 

Actually, with W parallel processors, total iterations split as r/W per processor, each running serially. Total T-depth = (r/W)·2·TD_or ≤ MAXDEPTH. So r = (π/4)·√(2^128/W) = (π/4)·2^{64}/√W. And depth = ((π/4)·2^{64}/√W)·2·TD_or/W... no. Zalka: with W processors, total Grover queries = (π/4)·2^{N/2}, each processor runs (π/4)·2^{N/2}/W iterations, serial depth per processor = ((π/4)·2^{N/2}/W)·2·TD_or ≤ MAXDEPTH. So W ≥ (π/4)·2^{N/2}·2·TD_or/MAXDEPTH.

For N=128, Gidney TD_or=4354: W ≥ (π/4)·2^{64}·8708/2^{40} = 2^{63.65}·2^{13.09}/2^{40} = 2^{36.74}. Then r per processor = 2^{63.65}/2^{36.74} = 2^{26.91}. Total G-cost = (π/4)·2^{64}·T_or (per oracle call T-count). For Gidney T_or=2^{15.94}: G = 2^{63.65}·2^{15.94} = 2^{79.59}... that doesn't match 2^{113.5}.

Hmm, G-cost should be total T-gates = W · (iterations per processor) · T_or_per_iteration = total_iterations · T_or. With W processors: total_iterations = (π/4)·2^{64}, T per iteration = 2·T_or (compute+uncompute) + phase. So G = (π/4)·2^{64}·(2·2^{15.94}+508) ≈ 2^{63.65}·2^{16.94} ≈ 2^{80.6}. This is nowhere near 2^{113.5}.

Wait—maybe they're counting G-cost as W · depth? That would be DW-cost, not G-cost. Or maybe G-cost = W · T_or? Let me re-read. The table says "G-cost counts total logical T-gates." If that means across all W processors over the entire computation: G = W · (r/W) · 2·T_or = r · 2·T_or = 2^{63.65} · 2^{16.94} ≈ 2^{80.6}. This is **dramatically** less than the claimed 2^{113.5}.

The claimed 2^{113.5} seems to come from counting G = W · r_per_proc · T_or_per_oracle, treating each processor's full execution as independent cost. But that double-counts—the Zalka parallelization theorem says total work (queries) is still (π/4)·2^{N/2}, just spread across W machines.

**Actually**, I think the error is different. Perhaps they're computing W from MAXDEPTH and then computing G = W · total_depth_per_proc · something. Let me try their numbers: for b=16 Gidney, they claim r=2^{27.91}, W=2^{69.65}, G=2^{113.5}.

G = W · r · T_or? = 2^{69.65} · 2^{27.91} · 2^{15.94} = 2^{113.5}. ✓ for their formula.
But total Grover iterations should be W · r = 2^{69.65} · 2^{27.91} = 2^{97.56}. For 128-bit search, optimal is (π/4)·2^{64} ≈ 2^{63.65}. So they're claiming 2^{97.56} iterations, which is 2^{33.9}× more than optimal!

**This is wrong.** With W parallel Grover processors, the standard result (Zalka) is that total queries = O(√(2^N · W)), not O(2^N). The parallel speedup is √W, so total queries = (π/4)·2^{64}·√W, not (π/4)·2^{64}·W.

Rechecking: with W processors, each doing r iterations, total queries = W·r, success probability ≈ sin²((2Wr+1)θ) where sin²θ = 1/2^N... no, that's for a single register. Parallel Grover is not simply W independent searches—there are different models.

In the **classical parallelism** model (W independent classical processors each running Grover), each needs (π/4)·2^{64} iterations, total queries = W·(π/4)·2^{64}, and time = (π/4)·2^{64}·TD_or per processor. Under MAXDEPTH, we need (π/4)·2^{64}·2·TD_or ≤ MAXDEPTH—but for TD_or=4354, this gives 2^{63.65}·2^{13.09} = 2^{76.74} ≫ 2^{40}. So a single Grover processor **already exceeds** MAXDEPTH=2^{40}.

Under MAXDEPTH, you can only run r ≤ MAXDEPTH/(2·TD_or) iterations per processor. Each processor's success probability ≈ r²/2^{128}. To get overall success ≥ 1/2, need W·r²/2^{128} ≈ 1, so W ≈ 2^{128}/r². With r = 2^{40}/(2·4354) = 2^{40}/2^{13.09} = 2^{26.91}: W = 2^{128}/2^{53.82} = 2^{74.18}. Total queries = W·r = 2^{74.18}·2^{26.91} = 2^{101.09}. G = W·r·2·T_or = 2^{101.09}·2^{16.94} = 2^{118.03}.

Hmm, that's closer to their numbers but not exactly matching. The key question is the Grover amplitude amplification success probability model under depth constraints.

Actually the correct formula for truncated Grover: each processor runs r iterations with success prob ≈ sin²((2r+1)θ) ≈ (2r+1)²/2^N for small θ. Need W copies to get one success: W ≈ 2^N/((2r+1)²). For r=2^{26.91}: W ≈ 2^{128}/(2^{27.91})² = 2^{128-55.82} = 2^{72.18}. Their W=2^{69.65} is lower—they might be using a different constant or Grover variant.

This whole section needs careful rederivation. I'll flag the core issue:

**Fix:** The Grover parallelization model and cost accounting need explicit derivation. State precisely: (1) the success probability model for r-iteration truncated Grover, (2) the relationship between W, r, MAXDEPTH and TD_or, (3) why total G-cost is W·r·T_or rather than the standard (π/4)·2^{N/2}·T_or. The current numbers appear to conflate "work to achieve success probability 1/2 under depth caps" with "total Grover queries," inflating costs by a factor related to the depth constraint.

### M8. CRQC: "exceeding NIST Category 1 AES-128" claim is misleading
The comparison is between attacking a 128-bit hash (preimage) and attacking AES-128 (key search). Both are 128-bit search problems. The paper claims BLAKE3f "exceeds" AES-128 because BLAKE3f's oracle is deeper (TD_or = 4354 vs 720). But deeper oracles also mean fewer iterations fit under MAXDEPTH, which means *more* parallel processors needed, which means higher total G-cost—this is an artifact of the depth constraint forcing more wasteful parallelism, not a sign of greater security. The *total number of oracle queries* is the same ((π/4)·2^{64}) for both. Under unlimited depth, both require identical query complexity. The paper's framing implies BLAKE3f is "harder to break" than AES-128, which is true only in the specific DW-cost metric under depth caps—not in terms of queries or fundamental hardness.

**Fix:** State clearly that the comparison is in the DW-cost metric under MAXDEPTH constraints only, and that query complexity is identical. The current framing ("exceeding NIST Category 1") overclaims.

### M9. Z3 Xu et al. 50.2% SAT interpretation
The paper reports 502/1000 SAT on C₁ and treats this as evidence that "12 zero words starve carry-fixing DoF." But 50.2% SAT vs 49.8% UNSAT on 1000 trials is statistically indistinguishable from a fair coin (z = 0.13, p = 0.90). The paper presents this as a meaningful finding about C₁'s resistance when it's consistent with random key-dependent behavior. The comparison to 999/1000 and 1000/1000 for wider calls is meaningful, but the C₁ interpretation is overclaimed.

**Fix:** Add a statistical test (e.g., binomial CI). State that the ~50% rate on C₁ is consistent with key-dependent carry coupling blocking roughly half of linearized trails, rather than implying structural resistance. The interesting finding is the contrast with wider calls, not the absolute C₁ percentage.

---

## SHOULD-FIX (Clarity/Caveat/Strengthening)

### S1. TriFold "dominated" claim is imprecise
The paper claims TriFold is "strictly dominated" by QuadFold because both show identical reduced-round reach. But domination requires TriFold to be worse on *at least one* metric and no better on any. TriFold has 4 zero words vs. QuadFold's 0—a potential advantage not captured by the four metrics in the table. The claim holds within the measured metrics but should be qualified.

**Fix:** State "dominated within the four measured cryptanalytic metrics" rather than "strictly dominated."

### S2. Wallén linear fold explanation is unclear
§5.3 states "Because y_i = s_i ⊕ s_{i+8} forces equal linear masks onto two different diagonals" without explaining the mechanism. The fold XOR creates a constraint that any linear trail through the output must have the same mask bit on both s_i and s_{i+8}, which belong to different columns/diagonals in the BLAKE3 state. This should be spelled out for the reader.

### S3. 455-bit count in slide audit
Even if the analysis were correct (see M5), the paper should distinguish between bits that are *fixed constants* (IV, b, d) versus *secret but unknown* (sk_seed) versus *variable* (t). These contribute differently to slide resistance.

### S4. Anti-requirement compliance check
The paper appears compliant on all five anti-requirements checked: no 0x5F-0x67 compatibility, no beyond-SUF-CMA claims (adaptive corruptions explicitly excluded), no deterministic signing mode, no zeroization MUST, no output-zeroing mandate. The self-verify failure paragraph in §7 explicitly states "no output-zeroing mandate." ✓

### S5. §3.2 Item 2: "completely independent of p and U"
This is correct for multi-target preimage with distinct salts but deserves a one-line reminder that it requires the targets to be in disjoint oracle domains—which the unique (P_u, t) pairs provide.

### S6. The abstract claims "proving that 128-bit BLAKE3f requires ≥ 2^{113.5}–2^{114.2} logical T-gates"
Given M7's issues with the cost accounting, this claim may be significantly inflated and should not appear in the abstract until the CRQC section is corrected.

---

## Summary

The paper has **6 MUST-FIX** issues that affect soundness or correctness: the Tree-PRF bound double-counting (M1), the unsound QROM lifting claim (M2), the wrong SM-UD citation (M4), the wrong slide-bit count (M5), the inconsistent b=24 in CRQC tables (M6), and most critically, the Grover cost accounting that likely inflates the headline CRQC numbers (M7) and the resulting overclaim vs. AES-128 (M8). M9 (Z3 interpretation) is a statistical overclaim. The white-box experimental work is solid but the theoretical framing has significant gaps. The anti-requirement compliance is clean.
