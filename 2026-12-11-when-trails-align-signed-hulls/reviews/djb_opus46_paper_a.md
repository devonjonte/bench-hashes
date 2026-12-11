# Review: "When Trails Align: Exact Signed Linear Hulls..."

## Summary

The paper argues that unsigned/random-sign linear hull estimates and independent-round Markov differential estimates can be badly wrong on keyless ARX (BLAKE3, ChaCha), constant-added (SHA-256), quadratic (Keccak), and keyed (SPECK) primitives at reduced rounds. An involution theorem explains exact-zero cancellation in some hulls. Lean 4 proofs and experiments across five primitives are provided.

---

## 1. Mathematical Soundness

### Theorem 1 (Wallén Signed Step)
The formula in Eq. (1) is correct and well-known. The proof sketch (MSB-down carry-mask recurrence, 4-case evaluation at each active bit) is standard. The Lean theorem `wallen_signed_step_exact` correctly exhausts all 16 cases via `cases a <;> cases b <;> cases g <;> cases c <;> rfl`. **Sound.**

### Proposition 1 (Ch, Maj, constant-addition Walsh)
Standard identities. `sha256_ch_walsh_exact` and `sha256_maj_walsh_exact` exhaust 8 cases each. The constant-addition identity $\text{cor}_{+K}(\alpha;\gamma) = \sum_\beta (-1)^{\langle\beta,K\rangle}\text{cor}_+(\alpha,\beta;\gamma)$ is a direct Fourier expansion. **Sound.**

### Theorem 2 (LSB Carry-Fork Involution) — **CRITICAL ISSUES**

**The 1-bit sign calculation is correct.** I verified: for addition 1 ($c_1 = c+d_1$) with $\alpha_{c,0}=\alpha_{d_1,0}=0$ and intermediate mask $\mu_0$, Wallén gives $p=\mu_0, q=\mu_0$, sign $(-1)^{\mu_0^2}=(-1)^{\mu_0}$. For addition 2 ($c_2 = c_1+d_2$) with $\alpha_{d_2,0}=\gamma_{c_2,0}=0$, $p=\mu_0, q=0$, sign $(-1)^0=+1$. Product $(-1)^{\mu_0}$; flipping $\mu_0$ flips sign. ✓

**However, the Lean formalization has a devastating gap:**

```lean
theorem involution_hull_sum_zero {α : Type} (pairs : List (α × Int))
    (h_cancel : ∀ p ∈ pairs, p.2 + (-p.2) = 0) :
    (pairs.map (fun p => p.2 + (-p.2))).sum = 0
```

**This is a tautology.** The hypothesis literally states each summand equals zero ($x + (-x) = 0$), and the conclusion says their sum is zero. This formalizes *nothing* about involutions, trail spaces, weight-preservation, or sign-reversal. The actual theorem that needs proving — "given a fixed-point-free involution $\iota$ on trail set $\mathcal{H}$ such that $\text{wt}(\iota(\Omega))=\text{wt}(\Omega)$ and $s(\iota(\Omega))=-s(\Omega)$, conclude $\sum_\Omega s(\Omega)2^{-\text{wt}(\Omega)}=0$" — is entirely absent from the Lean code. The correct formalization would take a `Finset` of trails, a function $\iota$ on that set, proofs of involutivity/fixed-point-freeness/sign-reversal/weight-preservation, and derive the zero sum via pairing.

**Claiming "kernel-checked" and "zero sorry" for this theorem is misleading.** It is *technically* true that the Lean file compiles, but `involution_hull_sum_zero` contributes zero assurance about the mathematical content of Theorem 2. The paper lists this as one of "11 public theorems" and explicitly cites it as the mechanization of the full-hull corollary. This must be corrected.

**Unmechanized topological assumption.** Condition (2) of Theorem 2 — "no other bit-0 branch tapping $c_1$" — is a claim about the specific BLAKE3/ChaCha circuit topology (that after the addition, the rotation+XOR propagation doesn't create additional bit-0 constraints on $c_1$). This is plausible and likely correct for the specific quarter-round structure, but it is argued only informally. The Lean proofs cover only the isolated 1-bit algebraic kernel.

### Lean Proof Overall Assessment
- 10/11 theorems are legitimate exhaustive computations over small Boolean domains. They are correct but individually modest ($\le$16 cases each).
- 1/11 (`involution_hull_sum_zero`) is vacuous as discussed above.
- The paper claims "Theorem 2 mechanized in `ArxSignedHulls.lean`" but only the bit-level core is mechanized; the structural hull-level claim is not.

---

## 2. Experimental Rigor

### Truncation Error from Higher-Weight Shells

**For canceling hulls (ep0/ep1):** If the involution argument is correct at all weights (algebraically it should be, since bit-0 is weight-independent), then truncation at $w=32$ is irrelevant — the sum is exactly zero at every finite truncation. **Acceptable**, contingent on the involution being correct.

**For coherent hulls (ep2/ep3):** The claim is "$+146/{-}0$" through $w=32$, giving $\text{cor}^2 = 2^{-45.71}$. But shells $w \geq 34$ are not enumerated. The paper does not bound contributions from $w > 32$. If even a small fraction of higher-weight trails carry sign $-1$, the actual correlation shrinks. The paper cannot directly verify this ($2^{-45.71} \ll 2^{-28}$). The unsigned ceiling coincides with the signed sum only because all discovered trails are $+1$; this need not persist at higher weights. **This is an uncontrolled systematic error for the non-zero 2-round hulls.**

### Statistical Methodology

**HR=3 (1.5-round) verification:** $|\text{cor}| \approx 0.021$, $N=2^{28}$, $\sigma \approx 1/\sqrt{2^{28}} \approx 6.1\times10^{-5}$. The $341\sigma$ significance and $0.06$–$0.20\%$ match are legitimate. **Sound.**

**SHA-256 convergence:** Prediction shifts from $+7.81\times10^{-3}$ (58 trails, $w\leq13$) to $+6.66\times10^{-3}$ (289 trails, $w\leq18$), with real $+6.55\times10^{-3}$. The $1.6\%$ residual could be truncation at $w=18$. This is *acknowledged* but not *bounded*. For a CRYPTO paper, an explicit tail bound (even a Parseval-based one) is expected.

**SPECK 6-round:** Only 21 trails enumerated. Pearson $r=0.990$ across 128 keys is good but the gap from $r=0.999$ at 5 rounds (15 trails) to $r=0.990$ at 6 rounds suggests non-negligible truncation. The paper does not estimate how many trails exist at $w=10,11,...$ for 6-round SPECK.

**Keccak-$f$[1600]:** A single data point at $6.9\sigma$ is marginal evidence. The twin-trail UNSAT through weight 16 is interesting but doesn't preclude multi-trail hulls at higher weight.

### Endpoint Selection Bias

Four endpoints per cipher found by iterative blocking. The clean 2/2 bimodal split for BLAKE3 and 4/0 for ChaCha is presented as a structural finding but could be an artifact of examining only 4 endpoints. What fraction of *all* weight-26 2-round endpoints exhibit cancellation? The paper does not address this.

### Ghost Trails (§6.2)

The 80/80 Z3-UNSAT result for 3-input BLAKE3 collision hulls and 0/$2^{28}$ real collisions is convincing evidence of coupled-carry ghosts. However:
- Only top-80 trails were checked; the remaining 638/718 could include SAT trails.
- The claim "sound relaxations provide rigorous lower bounds on minimum trail weight, never upper bounds on real attack probability" (last sentence of §6.2) is imprecise — a sound model that over-counts trails gives an *upper* bound on the minimum single-trail weight (which is a lower bound on the probability of the best trail, not on the hull). The phrasing conflates trail weight bounds with hull probability bounds.

---

## 3. Unsupported or Overclaimed Statements

1. **"11 kernel-checked Lean 4.34.1 theorems"** — `involution_hull_sum_zero` is vacuous; claiming 11 substantive theorems is an overclaim. Should be "10 substantive + 1 trivial."

2. **"$78.2\times$ above single-trail"** for ep2/ep3 — relies on all-positive signs persisting at all higher shells, which is not verified.

3. **"Exact Zero"** for ep0/ep1 — algebraically justified by the involution argument but the full involution (topology + algebra) is not mechanized despite the paper repeatedly saying "mechanized as ... in ArxSignedHulls.lean."

4. **"$253\times$ round-constant swing"** — real measurement is $107.3\sigma$ for the FIPS case, which is strong. But the prediction-to-measurement gap is $1.6\%$ with an unbounded truncation tail. This is honest but should carry an explicit error estimate.

5. The abstract's "exact shell-by-shell projected-AllSAT enumerator (freezing projection variables to prevent witness loss)" conflates an engineering fix with a theoretical contribution.

---

## 4. Clarity, Novelty, and Related Work

### Novelty
The core observation — that signed correlations of keyless permutations are fixed constants, not random variables — is implicit in every textbook treatment of Walsh-Hadamard transforms and has been noted in various forms (e.g., Daemen-Rijmen 2007, Blondeau-Nyberg 2017). The specific contributions are:
- The involution theorem explaining exact-zero hulls (novel, though narrowly scoped)
- Systematic quantification across 5 primitives (useful but incremental)
- Ghost trail observation (practically relevant, but Z3-based carry auditing was anticipated by Xu et al. 2022 [XLJWM22])

### Missing Related Work
- Blondeau and Nyberg, "Links Between Truncated Differential and Multidimensional Linear Properties" (Eurocrypt 2014) — exact hull computations
- Ashur, Liu, Rijmen on signed linear approximations of ARX
- Keliher and Sui on linear hull clustering
- Beierle et al. 2020 is cited but their signed correlation analysis framework is not compared

### Writing
The paper is long on spectacle and short on discipline. The abstract alone is 450+ words with six layers of nested claims. Tables are over-decorated. The same numbers ($78.2\times$, $341.7\sigma$, $253\times$) appear 3–4 times each. A CRYPTO/ToSC paper should state each result once precisely.

---

## 5. Verdict

**MAJOR REVISIONS**

The paper identifies a real and practically relevant phenomenon (coherent trail interference in keyless primitives), provides mostly sound experimental evidence for reduced-round settings, and introduces a clean involution-based explanation for exact-zero hulls. However, the central Lean theorem is vacuous, the topological assumptions of Theorem 2 are unmechanized despite explicit claims of mechanization, higher-shell truncation is uncontrolled for non-zero hulls, and the novelty over existing signed-hull and coupled-carry literature is not clearly delineated.

---

## Numbered Fixes Required for Acceptance

1. **[CRITICAL] Replace `involution_hull_sum_zero` with a real formalization.** Define a trail type, an involution on a `Finset` of trails, prove it is fixed-point-free/weight-preserving/sign-reversing, and derive the zero-sum conclusion. Until this is done, remove all claims that Theorem 2's hull-level corollary is "mechanized" or "kernel-checked."

2. **[CRITICAL] Explicitly separate what is mechanized from what is argued informally.** The 1-bit sign kernel is mechanized; the topological claim ("no other bit-0 branch tapping $c_1$") and the global involution on the trail space are not. Create a clear table: "Claim X: mechanized in theorem Y" vs. "Claim X: argued in §Z, verified experimentally."

3. **[MAJOR] Bound the truncation tail for non-zero hulls.** For BLAKE3 ep2/ep3 and ChaCha HR=4, provide at minimum a Parseval-based bound on $\sum_{w>32} 2^{-w}$ and argue (or prove) that sign coherence persists. Without this, the "$78.2\times$" and "$30.5\times$" amplification claims carry an unquantified systematic error.

4. **[MAJOR] Bound the truncation tail for SHA-256 `Kflip`.** The 1.6% residual between prediction and measurement at $w\leq18$ needs an explicit tail bound. At minimum, estimate the number of trails at $w=19,20$ and their maximum possible signed contribution.

5. **[MAJOR] Address endpoint selection bias.** Either enumerate all optimal-weight 2-round endpoints (or a provably representative sample) and report the fraction exhibiting cancellation, or weaken claims about "bimodal phase transition" to "bimodal behavior observed on 4 sampled endpoints."

6. **[MODERATE] Fix the ghost-trail probability claim.** The sentence "sound automated relaxations therefore provide rigorous lower bounds on minimum trail weight, never upper bounds on real attack probability" is logically garbled. A sound relaxation that over-counts trails provides an *upper bound on hull probability*, not a lower bound. Rewrite precisely.

7. **[MODERATE] Engage substantively with prior work on signed linear hulls.** Cite and compare against Blondeau-Nyberg (2014), Ashur et al., and any other work computing exact (signed) linear hulls. Clarify what is known vs. new.

8. **[MODERATE] Check all 718 differential ghost trails against Z3, not just 80.** If compute permits, audit all; if not, state the limitation explicitly and provide an estimated SAT fraction.

9. **[MINOR] Compress the abstract to ≤250 words and eliminate redundant repetition of key numbers.** Each quantitative result should appear in exactly one location (abstract, body, or table) and be referenced elsewhere.

10. **[MINOR] Strengthen the Keccak-$f$[1600] evidence or downgrade claims.** A single $6.9\sigma$ data point and a "twin-trail UNSAT through weight 16" does not support strong claims about structural advantages of 64-bit lanes. Either find multi-trail hulls at higher weight or present this as a negative/open result.
