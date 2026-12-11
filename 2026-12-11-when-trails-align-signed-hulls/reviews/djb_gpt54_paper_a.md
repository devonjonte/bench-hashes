**Summary**

There is a real idea here: in fixed-sign settings, linear trails do not magically decorrelate, and local carry structure can force either coherence or cancellation. The reduced-round case studies are interesting. The local bit-level identities for addition, `Ch`, and `Maj` look fine.

But the paper, in its current form, oversells what is proved, oversells what is mechanized, and repeatedly blurs **partial-shell enumeration** into **exact full-hull statements**. That is fatal for CRYPTO/ToSC standards.

The biggest problem is not that the authors found something false. The biggest problem is that the manuscript systematically upgrades “we observed this on low shells / on selected endpoints / under local conditions” into “this is exact for the whole hull / mechanized / structurally general.” It often is not.

---

## 1. Mathematical soundness

### 1.1 Theorem 1: modular-addition sign formula

The stated formula is basically Wallén, and the local sign rule
\[
(-1)^{(\alpha_i\oplus\gamma_i)(\beta_i\oplus\gamma_i)}
\]
at an active carry bit is plausible and consistent with the Lean brute-force lemma.

So I do **not** see an obvious mathematical error in the **local** statement.

However:

- The proof in the paper is a **sketch**, not a full derivation of the \(n\)-bit theorem.
- It mixes the actual carry \(c_i\) and the backward mask recurrence \(u_i\) in a way that is understandable if one already knows Wallén, but not self-contained.
- The claim of mechanization is stronger than what the Lean file actually proves. More on that below.

So: likely correct as mathematics, but **not proved in the paper with the strength claimed**.

### 1.2 Proposition 1: SHA-256 `Ch`, `Maj`, and constant addition

The `Ch` and `Maj` formulas look correct.

The Lean file proves unnormalized Walsh sums:
- `sha256_ch_walsh_exact`
- `sha256_maj_walsh_exact`

These correspond to correlation \( \pm 1/2 \) or \(0\), so that part is fine.

The constant-addition identity
\[
\cor_{+K_r}(\alpha;\gamma)=\sum_{\beta}(-1)^{\langle \beta,K_r\rangle}\cor_+(\alpha,\beta;\gamma)
\]
also looks correct as Walsh inversion.

But again: the paper implies this proposition is kernel-checked; it is not. The Lean file contains no theorem for the constant-addition identity.

### 1.3 Theorem 2: LSB Carry-Fork Sign-Reversing Involution

There is a valid **local bit-0 sign-flip identity** here. If the only dependence on the intermediate mask bit \(\mu_0\) is through the two chained additions, with zero external bit-0 masks and active \(u_0=1\) in both additions, then indeed:
- both choices \(\mu_0\in\{0,1\}\) are locally valid,
- local weight is preserved,
- local sign flips.

That part is credible.

But the theorem as stated is much stronger:

> flipping bit 0 of the intermediate mask defines a fixed-point-free, weight-preserving, sign-reversing involution on the **entire trail space** across **all weights**.

That global statement needs much more than the local 1-bit identity. You need to prove:
1. the bit flip preserves **all other trail constraints** in the whole cipher,
2. no other operation sees that bit in a way that breaks the involution,
3. every trail in the full hull satisfies the active-carry premises,
4. the map is truly on the **entire** trail set, not just on observed low-weight shells.

The manuscript does not prove this for the concrete BLAKE3 endpoints. What it says is roughly: “we inspected the two minimum-weight trails; they differ only at this bit; therefore the whole hull cancels.” That is not a proof.

This is the central logical gap in the paper.

---

## 2. The Lean 4 mechanization is substantially weaker than the manuscript claims

This is the most serious correctness/presentation problem.

### 2.1 What Lean actually proves

The Lean file proves:
- brute-force 1-bit identities for active-carry modular addition,
- brute-force 1-bit `Ch` and `Maj` Walsh sums,
- a local two-addition bit-0 sign flip,
- a local balanced-majority identity,
- a trivial list-sum cancellation lemma.

That is all.

### 2.2 What the paper claims Lean proves

The paper repeatedly claims kernel-checked proofs of:
- the full Wallén-style \(n\)-bit theorem,
- the “positive-sign carry extension” theorem,
- the full sign-reversing involution on trail space,
- the zero-correlation consequence for the whole hull.

That is false as a description of the Lean file.

#### Concrete examples

- `wallen_signed_step_exact` is a **1-bit** brute-force identity, not the full \(n\)-bit theorem.
- `coherent_extension_positive` proves only that a single local sign factor is \(+1\) if \(a=g\) or \(b=g\). It is not a theorem about a whole carry-chain extension.
- `lsb_carry_fork_involution` proves only
  \[
  \texttt{chainedAddBit0Sign ... (!m)} = - \texttt{chainedAddBit0Sign ... m}.
  \]
  It does **not** formalize:
  - fixed-point-free involution on trail space,
  - preservation of all other bits,
  - preservation of trail validity in the full cipher,
  - preservation of total weight.
- `involution_hull_sum_zero` is especially problematic. The appendix says it proves:

  > Any sign-reversing involution on a finite trail list forces sum \(0\).

  No. It proves only that if you explicitly map each list element to `p.2 + (-p.2)`, then the sum is zero. The involution is not represented. The pairing is not derived. Weight preservation is not represented. This is a tautological cancellation lemma, not the claimed theorem.

This mismatch alone disqualifies the current presentation.

### 2.3 Even the theorem inventory is inaccurate

The appendix describes theorem statements that the Lean code does not contain. For example:

- Appendix: `lsb_carry_fork_involution` = “Bit-0 mask flip is fixed-point-free and weight-preserving.”
- Actual Lean theorem: only a sign identity on a Boolean parameter.

That is not a harmless simplification. It is a materially false statement about formal verification.

---

## 3. Experimental rigor: exactness vs truncation

This is the second major issue.

The paper often reports “Exact Signed” values for hulls where the table itself says only **“Exact Up To”** some shell, e.g. weight 32. That is not exact full-hull correlation unless you prove the omitted shells are zero or negligible.

### 3.1 BLAKE3/ChaCha HR=4 claims are not established as full-hull results

For the constructive HR=4 BLAKE3/ChaCha hulls:
- enumeration stops at weight 32,
- values such as \(2^{-45.71}\) are low-shell partial sums,
- real-cipher verification is “below \(2^{-28}\)” and therefore gives no confirmation.

So statements like:
- “amplify \(78.2\times\) above single-trail,”
- “\(26.7\times\) above Parseval,”
- “all 146 trails share sign \(+1\), yielding \(\cor^2=2^{-45.71}\),”

are only true for the enumerated shells. They are **not** established for the full hull.

For the exact-zero BLAKE3 endpoints, the situation is even worse: the all-weights claim depends on Theorem 2 being applicable to the full trail space, which the paper does not prove for those endpoints.

### 3.2 SHA-256 claims need explicit truncation accounting

For `SHA256_2s_Kflip`, the empirical agreement is encouraging. But the paper should call this:
- a partial-shell exact sum up to \(w\le 18\),
- empirically converged against measurement.

Not an exact full-hull value unless completeness is proved.

Similarly for `SHA256_4s_hull`, the paper says “two weight-2 trails cancel identically to zero on real SHA-256.” No. The measurement is \(0.7\sigma\) from zero. That means “consistent with zero,” not “identically zero.” Unless all higher shells are proved absent or cancelling, this is overclaimed.

### 3.3 Keccak1600 shows a nontrivial mismatch that is under-discussed

For `Keccak1600_2r_L0b0`:
- predicted: \(2^{-22.00}\),
- measured: \(2^{-21.43}\),
- significance: \(6.9\sigma\).

That is not “excellent agreement.” It strongly suggests omitted trails or some modeling gap. The paper should not bury this under a parenthetical rho-offset remark.

### 3.4 No rigorous omitted-shell bounds

If the authors want exact claims, they need one of:
1. full enumeration,
2. a proof that higher shells vanish,
3. a quantitative upper bound on omitted shells.

At present, many results have none of these.

---

## 4. Statistical and empirical claims

### 4.1 Endpoint-selection bias

The manuscript repeatedly presents a few blocked endpoints and then talks as if this reflects a primitive-wide phenomenon.

Examples:
- “half of the discovered BLAKE3 hulls cancel, half amplify,”
- “all four discovered ChaCha 2-round hulls amplify.”

“Discovered” is doing too much work here. These are selected case studies, not a representative sample. Unless there is a defined sampling protocol over endpoint space, prevalence claims should be removed.

### 4.2 SPECK statistics are underspecified

For the SPECK experiments:
- Is Pearson \(r\) computed on signed correlations, absolute correlations, or squared correlations?
- What are the confidence intervals?
- What exactly are “mean pred” and “mean real” averaging?

Also, the key-average Parseval identity is exact in the ideal model over uniform round keys. The experiment with 128 keys is a sanity check, not evidence of a new theorem. It should be presented that way.

### 4.3 The differential “ghost trail” evidence is overstated

This part is sloppy.

For `Fold128_Quad_HR2`:
- one predicted trail of weight 6,
- Z3 says UNSAT,
- expected \(4.2\times 10^6\) collisions in \(2^{28}\) trials,
- observed 0.

That is decisive.

For `Fold128_Quad_HR3`:
- 718-trail cluster with predicted probability \(2^{-28.83}\),
- expected count in \(2^{28}\) trials is only about \(0.56\),
- observed 0 is therefore **not evidence** against the prediction,
- only the top 80 trails are audited UNSAT, not all 718.

So the abstract’s phrasing:
> “718-trail Markov clusters … whose top 80/80 trails are Z3-proven globally impossible ghosts (0/2^28 real collisions against \(4.2\times 10^6\) expected)”

is misleading. The \(4.2\times 10^6\) expected figure belongs to the HR=2 case, not HR=3. As written, it conflates them.

This needs to be fixed very carefully.

---

## 5. Clarity and claim discipline

The paper says “explicit claim discipline” and then repeatedly violates it.

Examples of overstatement:
- “exact signed hulls” when many are truncated at low shells,
- “kernel-checked Lean proofs” when only local Boolean identities are mechanized,
- “proving \(\cor\equiv 0\) across all weights” from low-weight inspection plus a local lemma,
- “Keccak-f[1600] offsets eliminate single-slice 2-round multi-trail hulls” when the evidence presented is UNSAT only through weight 16 in a restricted search.

The presentation style is also too promotional for IACR standards. The work should state exactly what is proved, what is measured, what is conjectured, and what is merely suggested by low-shell data.

---

## 6. Novelty and related work

The local cancellation observation is interesting. The cross-family comparison is potentially interesting. But the positioning is incomplete.

Missing or underdeveloped connections include:
- zero-correlation linear cryptanalysis,
- prior work on exact/clustered linear hulls beyond random-sign heuristics,
- prior structural reasons for cancellations in ARX and non-ARX settings,
- a sharper comparison between “signed fixed-instance hull” and standard key-averaged linear hull results.

As written, the paper sometimes reads as if the authors discovered that key averaging and fixed-instance behavior differ. That is not new. The novelty would have to be:
1. the exact local involution condition,
2. the tooling,
3. convincing cross-primitive demonstrations with rigorous completeness/truncation control.

Right now only (1) partially survives scrutiny.

---

## Bottom line

There is a publishable core somewhere in here, but this submission is not there yet.

The local algebra is plausible and in part correct. The global claims are not proved with the strength claimed. The Lean verification is oversold. Several experimental conclusions are based on truncated shell sums without rigorous tail control. Some statistical statements are misleading.

That is not a “minor revision” problem.

# Verdict: **REJECT**

---

## Concrete fixes required for eventual acceptance

1. **Stop claiming that the Lean file proves the full paper theorems unless it actually does.**  
   Rewrite all mechanization claims to match the exact Lean statements, or strengthen the Lean development substantially.

2. **Formally distinguish local bit-level lemmas from global trail-space theorems.**  
   In particular, Theorem 2 must separately prove the existence of a global involution on the concrete cipher’s trail set.

3. **For each concrete exact-zero hull, prove that the theorem’s premises hold for the entire hull, not just the minimum trails.**  
   Low-weight inspection is not enough.

4. **Do not label truncated shell sums as “Exact Signed” full-hull correlations.**  
   Mark them as partial sums unless you provide completeness or a rigorous tail bound.

5. **Provide omitted-shell bounds or convergence analysis for every central numerical claim.**  
   Especially BLAKE3/ChaCha HR=4, SHA-256 Kflip, and Keccak.

6. **Fix the differential-ghost section.**  
   Separate HR=2 and HR=3 clearly. Do not use the HR=2 expected count to dramatize the HR=3 case. If you want to call the 718-trail cluster a ghost cluster, audit all 718 or prove a structural impossibility theorem.

7. **Clarify all statistics.**  
   Define exactly what Pearson \(r\) is computed on, give confidence intervals, and state whether reported powers of two refer to correlation or squared correlation.

8. **Remove or sharply qualify prevalence claims based on selected endpoints.**  
   “Discovered” endpoints are not a representative distribution.

9. **Discuss the Keccak1600 mismatch honestly.**  
   A \(6.9\sigma\) discrepancy needs explanation, not a footnote.

10. **Strengthen related-work positioning.**  
    Connect the exact-zero hull phenomenon to zero-correlation linear cryptanalysis and prior hull literature.

11. **Tone down the rhetoric and tighten theorem statements.**  
    Eliminate promotional language and separate proved facts from empirical observations.

12. **If the authors want to keep the formal-verification angle, extend Lean to the actual global statements.**  
    At minimum:
    - formalize the \(n\)-bit Wallén recurrence theorem,
    - formalize the global involution on a finite trail set,
    - formalize the cancellation conclusion from an involution, rather than hard-coding `p + (-p)`.

If these fixes are made, there may be a solid ToSC paper here. In the current form, the submission does not meet CRYPTO/ToSC standards for mathematical precision or evidentiary discipline.
