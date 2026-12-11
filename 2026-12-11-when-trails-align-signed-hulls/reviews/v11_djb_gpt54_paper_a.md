**Verdict: MAJOR REVISIONS**

This is an interesting paper with real substance, but it is not yet at the standard I would accept for ToSC/FSE/CRYPTO. The core idea is plausible and in parts convincing. The presentation is ambitious. The mechanization is nontrivial in places. But several claims are sharper than the evidence currently shown, one theorem statement has an edge-case bug, the Lean artifact as provided is not obviously self-contained, and the experimental section still relies too much on trust in off-paper artifacts and heuristic truncation arguments.

Below is the detailed audit.

---

## 1. Mathematical soundness

## 1.1 Theorem 1: full signed Wallén modular-addition formula

### Bottom line
For \(n\ge 1\), the statement appears mathematically correct and consistent with the Lean recurrence. But the theorem as written has an **edge-case defect at \(n=0\)**, and the paper proof does **not fully prove the exact closed form it states**; it proves an unnormalized inductive recurrence and then skips the last derivation step.

### What is correct
- The 1-bit identity used in the proof matches the standard Walsh-step decomposition for modular addition.
- The local sign rule “only \((1,1)\) flips the sign at an active carry bit” is correct.
- The Lean theorem `wallen_nbit_walsh_exact` is a genuine induction over bitwidth, not a tautology.

### What is wrong / incomplete
1. **The statement says “for any \(n \ge 0\)”**, but then defines
   \[
   u_{n-1}=0,
   \]
   which is meaningless for \(n=0\).  
   So Theorem 1, as written, is ill-defined at \(n=0\).

2. The paper theorem states the **normalized correlation formula**
   \[
   \cor_+(\alpha,\beta;\gamma)
   = (-1)^{\sum_{i:u_i=1}(\alpha_i\oplus\gamma_i)(\beta_i\oplus\gamma_i)}2^{-\sum_i u_i},
   \]
   together with the “nonzero iff” condition.

   The Lean artifact proves instead the **unnormalized recursive Walsh sum**
   via `exactNBitWalsh` and `wallenNBitRec`. That is fine, but the manuscript proof then jumps directly from the 1-bit step to Eq. (1) without explicitly showing:
   - how the product of local factors becomes the exact sign exponent;
   - how the zero factors encode the “iff” condition;
   - how normalization by \(4^n\) yields \(2^{-\sum_i u_i}\).

   These steps are easy, but they still need to be written down.

### Required fix
State Theorem 1 either for \(n\ge 1\), or define the \(n=0\) case separately. Then explicitly bridge the Lean recurrence to the stated closed form.

---

## 1.2 Proposition 1: SHA-256 \(\mathrm{Ch}\), \(\mathrm{Maj}\), and constant addition

### Bottom line
The \(\mathrm{Ch}\) and \(\mathrm{Maj}\) formulas look correct. The constant-addition identity is also correct as a Walsh-inversion identity. But the mechanization only proves a **1-bit inversion lemma**, not the full 32-bit proposition as stated.

### What is sound
From the Lean:
- `sha256_ch_walsh_exact` proves the 1-bit unnormalized Walsh sum is
  \[
  \pm 4 \text{ if } \alpha_f\oplus\alpha_g=1,\quad 0 \text{ otherwise},
  \]
  which normalizes to the paper’s \(\pm \tfrac12\).
- `sha256_maj_walsh_exact` similarly yields the stated \(\pm \tfrac12\) formula for \(\mathrm{Maj}\).
- `const_add_walsh_bit` is a correct 1-bit Walsh inversion identity.

### What is overstated
The proposition states a 32-bit identity
\[
\cor_{+K_r}(\alpha;\gamma)
= \sum_{\beta\in\{0,1\}^{32}} (-1)^{\langle \beta,K_r\rangle}\cor_+(\alpha,\beta;\gamma).
\]
That identity is fine, but the Lean artifact does **not** prove it in 32 bits; it proves only the 1-bit inversion kernel. That is not false, but the manuscript should not blur the distinction.

### Required fix
Say clearly:
- Lean proves the 1-bit kernels exactly;
- the 32-bit constant-addition identity follows by standard \(n\)-bit Walsh inversion.

---

## 1.3 Theorem 2: generalized LSB carry-fork involution

### Bottom line
The **local parity law** is correct. The finite-sum cancellation theorem is also correct **provided the closure hypothesis really holds**. The problem is not the Boolean algebra. The problem is that the manuscript’s later SAT-audit narrative does not fully justify that closure premise for the concrete cipher instances.

### What is correct
For the two chained additions:
- first local sign exponent changes by \(1\oplus \alpha_{c,0}\oplus \alpha_{d_1,0}\),
- second local sign exponent changes by \(\alpha_{d_2,0}\oplus \gamma_{c_2,0}\),
- total change is
  \[
  1\oplus \alpha_{c,0}\oplus \alpha_{d_1,0}\oplus \alpha_{d_2,0}\oplus \gamma_{c_2,0}.
  \]
So sign reversal iff
\[
\alpha_{c,0}\oplus \alpha_{d_1,0}\oplus \alpha_{d_2,0}\oplus \gamma_{c_2,0}=0.
\]
This is exactly what `generalized_lsb_carry_fork_iff` proves by exhaustive 64-case analysis. No complaint there.

The finite cancellation argument via involution reindexing is also standard and correctly implemented in `involution_hull_sum_zero`.

### Hidden assumption
The theorem requires that the trail set \(\mathcal S\) is **closed under the bit-0 flip involution**. That is the real global condition. In the theorem statement this is visible as item 2. Good.

But in the experimental methodology, the global SAT audit is described as asserting the negation of:
- active bit-0 in both additions, and
- parity condition.

That is **not enough** to certify the theorem’s premises unless closure under the flip is separately proved structurally for the concrete instance.

For some cases closure is probably automatic because the rest of the network touching that bit is linear and the effective tap is fixed. But “probably automatic” is not a proof, and the paper currently treats the parity check as if it alone implies global cancellation. It does not.

### Required fix
For every claimed application of Theorem 2 to a concrete cipher endpoint, either:
1. prove the closure-under-flip premise as a separate structural lemma, or
2. encode that premise explicitly in the SAT-side certification argument.

Until then, the local iff-law is proved, but the global “therefore every trail through \(w\le 52\) cancels” claim is not fully justified by the stated method.

---

# 2. Audit of the 13 Lean proofs

I do **not** see fake proofs or hidden `sorry`s. The file is honest in that sense. But many of the 13 “theorems” are tiny truth-table checks, not theorem-sized contributions. That is fine; it just should be described honestly.

## 2.1 Nontrivial / meaningful Lean results
These are genuine:
1. `wallen_nbit_walsh_exact`  
   Real induction; meaningful.
2. `wallen_mod2n_exact`  
   Meaningful corollary.
3. `generalized_lsb_carry_fork_iff`  
   Small but exact and useful.
4. `involution_hull_sum_zero`  
   Genuine finite reindexing theorem.
5. `const_add_walsh_bit`  
   Small but real inversion lemma.

## 2.2 Essentially exhaustive truth-table lemmas
These are correct, but modest:
6. `wallen_signed_step_exact`
7. `wallenBitSign_neg_iff`
8. `coherent_extension_positive`
9. `active_bit0_breaks_involution`
10. `carrySumBit1_eq_maj3`
11. `chained_carry_bit1_balanced`
12. `sha256_ch_walsh_exact`
13. `sha256_maj_walsh_exact`

No problem with them being small. The problem is only presentation inflation.

## 2.3 Serious artifact issue: self-containment of the Lean file
As provided, the file has **no imports** but uses `omega`. Unless your build system injects the necessary modules, this file is not self-contained. In plain Lean 4, `omega` is not something I would trust to exist without an explicit import.

So either:
- this file does not compile as shown, or
- you omitted necessary import lines from the submitted artifact.

That matters.

### Required fix
Make the Lean file self-contained:
- add explicit imports,
- provide the exact Lean toolchain file / `lakefile`,
- and include the output of `#print axioms` in the archive or paper appendix.

---

# 3. Experimental rigor and claim discipline

This is the weakest part of the paper as submitted.

## 3.1 What the paper does well
The paper is better than average about distinguishing:
- all-weights exact zeros,
- exact results up to a weight cap,
- and partial-shell sums.

That is good. In particular:
- BLAKE3/ChaCha 2-round constructive cases are clearly labeled partial.
- SHA-256 4-step and Keccak-p[400] exact zeros are clearly marked as DRAT-certified.
- The differential section correctly distinguishes the decisive HR=2 empirical falsification from the HR=3 case where only Z3 settles the matter.

## 3.2 What is not yet rigorous enough

### A. The DRAT claims are not independently checkable from the submission
You repeatedly assert “verified by `drat-trim`”, but the submission includes:
- no CNF hashes,
- no DRAT proof hashes,
- no certificate sizes,
- no exact command lines,
- no instance definitions in the paper.

For a result whose main selling point is machine-checked exactness, that is too hand-wavy.

### B. The endpoint instances are opaque
Names like `BLAKE3_HR4_ep0`, `SHA256_2s_Kflip`, `Keccak400_2r_h0` are not scientific definitions. They are filenames.

A reader cannot reconstruct:
- the input/output masks,
- the reduced-round conventions,
- or the projection variables

from the manuscript. That is unacceptable for a standalone cryptanalysis paper.

### C. The SHA-256 tail bound is heuristic, not rigorous
This sentence is not honest enough:

> extrapolating that growth gives an unsigned omitted tail \(< 2.2\times 10^{-5} < 0.36\sigma\)

No. Extrapolation from observed shell growth is **not** an upper bound unless you prove it. It is a fit. A fit is not a proof.

The silicon agreement helps, but then say exactly that:
- empirically converged,
- consistent with measurement,
- not rigorously bounded by enumeration.

Do not present a heuristic extrapolation as a bound.

### D. The BLAKE3 involution-break claims still need closure justification
As above, the SAT check of parity/active-bit conditions is not the full theorem premise unless closure is separately established.

### E. Statistical reporting is incomplete in SPECK
The SPECK key-by-key correlations are interesting, but for 6 rounds some per-key correlations are close to or below per-key sampling noise. If you want to sell Pearson \(r=0.99030\) as strong evidence, show:
- the scatter plot,
- confidence intervals,
- and maybe attenuation from measurement noise.

As written, it is plausible, but under-documented.

---

# 4. Specific table/claim inconsistencies and overclaims

## 4.1 Abstract inconsistency
The abstract says:

> identical 146-trail spectra

But Table 1 has:
- `BLAKE3_HR4_ep0`: 146 trails
- `BLAKE3_HR4_ep1`: 144 trails
- `BLAKE3_HR4_ep2`: 144 trails
- `BLAKE3_HR4_ep3`: 146 trails

So “identical 146-trail spectra” is simply false.

## 4.2 The paper sometimes blurs “proved exact” and “observed converged”
Most of the time you are careful. But phrases like “converged partial sum” should be toned down unless there is a rigorous tail argument.

## 4.3 “13 Lean proofs” is technically true and rhetorically inflated
Several are tiny truth-table lemmas. Say “13 Lean theorems, including one full inductive theorem and several exact bit-level kernels” or similar. Do not imply 13 deep mechanized results.

## 4.4 “silicon”
This is not a hardware measurement paper. These are software Monte Carlo experiments on CPUs. Call them empirical measurements or Monte Carlo runs. “Silicon” is marketing language.

---

# 5. Clarity, novelty, and positioning

## 5.1 Clarity
The paper is readable, but too dense and too brand-heavy. The abstract is overloaded. Several object names are code identifiers rather than mathematical definitions. `HR` is used heavily and not cleanly introduced.

## 5.2 Novelty
The novelty is moderate, not dramatic.

What is new enough to matter:
- the concrete cross-family audit,
- the exact-vs-partial discipline,
- the paired SAT/Lean/Z3 methodology,
- the useful local LSB sign involution criterion.

What is **not** new:
- fixed-instance linear hulls can differ from key-averaged Parseval;
- constants matter;
- over-approximating ARX differential models can generate impossible trails.

So the paper’s best case is: **a careful audited case-study paper with a nice local sign criterion**, not a foundational breakthrough.

## 5.3 Related work
Reasonable, but could be better.
You should more clearly position:
- what exact hull work already exists,
- what is new here beyond “we checked five primitives”,
- and how your involution criterion compares to prior bit-level ARX sign analyses.

---

# 6. Overall recommendation

There is publishable material here. I do not think the core mathematics is bogus. I do think the submission is currently too eager to claim exactness and mechanized certainty without fully spelling out the missing links.

So: **MAJOR REVISIONS**.

---

# 7. Required fixes before publication

1. **Repair Theorem 1.**  
   Fix the \(n=0\) edge case, and explicitly derive the stated normalized closed form from the Lean-proved unnormalized recurrence.

2. **Make Theorem 2 applications rigorous.**  
   For every claimed involution-cancellation result, prove or certify the missing **closure-under-flip** premise, not just parity and active-bit conditions.

3. **Make the Lean artifact self-contained.**  
   Add explicit imports, toolchain/lakefile, and verify that `ArxSignedHulls.lean` compiles exactly as submitted.

4. **Stop calling heuristic extrapolations “bounds”.**  
   In particular, the SHA-256 tail estimate from quadratic shell growth must be labeled heuristic unless formally justified.

5. **Provide exact instance definitions.**  
   List the actual masks/endpoints for every named hull (`ep0`, `h0`, etc.) in the paper or artifact appendix.

6. **Provide DRAT/CNF audit metadata.**  
   For every exact-zero or exact-through-\(W\) claim, provide CNF hash, DRAT hash, proof size, and verification command line.

7. **Fix factual inconsistencies.**  
   E.g. the abstract’s “identical 146-trail spectra” is wrong.

8. **Tone down presentation inflation.**  
   Distinguish clearly between major mechanized theorems and tiny truth-table lemmas; replace “silicon” with standard empirical terminology.

9. **Strengthen statistical documentation for SPECK.**  
   Add scatter plots, confidence intervals, and a short discussion of sampling noise versus predicted per-key correlations.

10. **Improve self-contained exposition.**  
    Define `HR`, define reduced-round conventions precisely, and decouple the scientific paper from script names and repository labels.

If those are fixed, the paper could become a solid systems-and-cryptanalysis audit paper. In its current form, it is not yet there.
