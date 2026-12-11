# Review: "When Trails Align" (v1.1)

---

## 1. Mathematical Soundness

### Theorem 1 (Wallén, Lean-mechanized)
**Sound.** The MSB-downward carry-mask recurrence and the inductive proof are standard Wallén 2003. The Lean mechanization (`wallen_nbit_walsh_exact`) performs genuine structural induction on `masks`, with the base case trivial and the inductive step factoring out `f_rest`, applying `wallen_signed_step_exact` (a 32-case exhaustive check), and distributing correctly. I verified the exponent-shift algebra by hand: at an active carry bit ($u_i=1$), three of four $(p_i,q_i)$ pairs contribute $+1$ and only $(1,1)$ contributes $-1$. ✓

### Proposition 1 (Ch, Maj, constant-addition Walsh)
**Sound.** `sha256_ch_walsh_exact` and `sha256_maj_walsh_exact` are exhaustive 8-case `rfl` proofs; `const_add_walsh_bit` is a 2-case omega proof. All match the standard 1-bit identities. ✓

### Theorem 2 (Generalized LSB Carry-Fork Involution)
**Sound, with one notation nit.** I re-derived the exponent shift. Setting $p=\alpha_{c,0}\oplus\mu_0$, $q=\alpha_{d_1,0}\oplus\mu_0$:
- First-addition exponent change under $\mu_0\mapsto\mu_0\oplus1$: $(p\oplus1)(q\oplus1)\oplus pq = p\oplus q\oplus 1 = 1\oplus\alpha_{c,0}\oplus\alpha_{d_1,0}$.  
- Second-addition exponent change: $(\alpha_{d_2,0}\oplus\gamma_{c_2,0})$ (since only the first argument of the product flips).  
- Total shift: $1\oplus\alpha_{c,0}\oplus\alpha_{d_1,0}\oplus\alpha_{d_2,0}\oplus\gamma_{c_2,0}$. Equals 1 iff Eq. (3) holds. Independence from $\mathrm{tap}_0$ is immediate since $\mathrm{tap}_0$ appears only in the unflipped first argument of the second factor. ✓

The Lean theorem `generalized_lsb_carry_fork_iff` exhaustively decides all $2^6=64$ Boolean cases (6 inputs: $a_1,b_1,b_3,g_3,\mathrm{tap}_0,\mu$). Zero hidden assumptions. ✓

**Potential edge case:** The closure condition (2) in Theorem 2 is nontrivial—it must be verified per hull. The paper correctly offloads this to SAT/drat-trim and never claims the algebraic theorem alone establishes hull cancellation. ✓

### All 13 Lean 4 Proofs — Detailed Audit

| # | Theorem | Method | Axioms | Verdict |
|---|---------|--------|--------|---------|
| 1 | `wallen_signed_step_exact` | 32-case `rfl` | none | ✓ Sound |
| 2 | `wallen_nbit_walsh_exact` | Structural induction | `propext` | ✓ Sound |
| 3 | `wallen_mod2n_exact` | Corollary, `simp` | `propext` | ✓ Sound |
| 4 | `wallenBitSign_neg_iff` | 8-case `decide` | none | ✓ Sound |
| 5 | `coherent_extension_positive` | Case split + `contradiction` | none | ✓ Sound |
| 6 | `generalized_lsb_carry_fork_iff` | 64-case `decide` | none | ✓ Sound (the core iff) |
| 7 | `active_bit0_breaks_involution` | 64-case + `contradiction` | none | ✓ Sound |
| 8 | `carrySumBit1_eq_maj3` | 8-case `rfl` | none | ✓ Sound |
| 9 | `chained_carry_bit1_balanced` | `rfl` | none | ✓ Sound (but minor: a 1-bit balancedness fact, not deeply load-bearing) |
| 10 | `involution_hull_sum_zero` | Genuine bijection reindexing | `propext, choice, Quot` | ✓ Sound — see note below |
| 11 | `sha256_ch_walsh_exact` | 8-case `rfl` | none | ✓ Sound |
| 12 | `sha256_maj_walsh_exact` | 8-case `rfl` | none | ✓ Sound |
| 13 | `const_add_walsh_bit` | 2-case + `omega` | `propext, Quot.sound` | ✓ Sound |

**Note on `involution_hull_sum_zero`:** The weight-scaling uses Lean `Nat` subtraction ($w_{\max}-\text{wt}(t)$), which saturates at 0 when $\text{wt}(t)>w_{\max}$. This is **immaterial** to correctness: the proof shows $S=-S\Rightarrow S=0$ for *any* weight-dependent coefficient, so the zero-sum holds regardless. However, the theorem statement is only *cryptographically meaningful* (representing $\sum s(\Omega)\,2^{-\text{wt}(\Omega)}$) when $\text{wt}(t)\le w_{\max}$ for all $t\in\mathcal{S}$. The paper applies it only to bounded-weight shells, so this is fine in context—but the Lean statement should carry a hypothesis `∀ t ∈ trails, wt t ≤ w_max` for formal precision, or the paper should note this. **Minor fix needed.**

**No tautologies detected.** The key theorem `involution_hull_sum_zero` genuinely requires all five hypotheses (nodup, invol, closed, wt-preserving, sign-reversing). Dropping any one makes the conclusion false. The `map_invol_perm` helper is a genuine permutation proof via `perm_ext_iff_of_nodup`. ✓

---

## 2. Experimental Rigor

### Truncation honesty
**Excellent.** The paper rigorously separates three regimes (Table 1): (a) drat-trim all-weight proofs, (b) partial-shell sums with explicit $w_{\max}$, (c) silicon measurements. Constructive HR=4 hulls are explicitly labeled "partial ($w\ge34$ unenumerated)." This is the correct discipline. ✓

### drat-trim certificates
The involution-break discovery is methodologically interesting: drat-trim UNSAT through $w\le52$/$w\le56$ with SAT-witnessed breaks at $w\le56$/$w\le60$. This genuinely demonstrates why low-weight shell inspection is insufficient. For the all-weight exact zeros (SHA-256 4-step, Keccak-$p[400]$), blocking all found trails on unconstrained CNF + drat-trim UNSAT is the correct approach. ✓

### Statistical claims
- All $z_{\text{pred}}$ values are within $[-1.20,+3.4]\sigma$ across ~25 measurements. With this many tests, seeing one value near $3.4\sigma$ (SHA256_1s_hull, real FIPS $K_r$) is mildly surprising but not alarming—and $z_{\text{pred}}=3.4$ on a 9-trail hull with only $w\le8$ enumerated could reflect a tiny unenumerated shell tail.
- SPECK Pearson $r$ computations on 128 signed pairs are well-defined. ✓
- Ghost trail HR=2 falsification: $0/2^{28}$ vs.~$4.19\times10^6$ expected is decisive ($>50\sigma$). HR=3: empirically non-decisive ($0.56$ expected), but Z3 718/718 UNSAT resolves it formally. Correctly stated. ✓

### Quantitative discrepancy: the "253×" claim
The abstract and §6 claim FIPS constants swing the 2-step hull by "253× (7.94 b)." From Table 3: $|\text{cor}(K=0)|^2=2^{-6.53\times2}=2^{-13.06}$... no, $\text{cor}^2$: $|\text{cor}(K=0)|=0.10417\Rightarrow\text{cor}^2=0.01085\approx2^{-6.53}$; $|\text{cor}(\text{FIPS})|=0.00661\Rightarrow\text{cor}^2=4.37\times10^{-5}\approx2^{-14.48}$. Ratio of $\text{cor}^2$: $2^{14.48-6.53}=2^{7.95}\approx247$. Ratio of $|\text{cor}|$: $0.10417/0.00661\approx15.76$. Neither yields 253 exactly. The claim "253×" is imprecise—it appears to be the $\text{cor}^2$ ratio from exact (non-rounded) partial sums, but $2^{7.94}=245.5\neq253$. **Fix: either report the exact ratio or align the multiplier with the stated bits.**

### CaDiCaL freeze discipline
The mention of `solver.freeze(v)` preventing BVE from dropping witness variables (catching 4,437 violated clauses in unfrozen models) is valuable methodological detail. ✓

### "2^12 = 4,096 assignments" for χ
The text says the 95-clause CNF was "exhaustively verified over all $2^{12}=4{,}096$ assignments." A 5-bit χ LAT has $2^5\times2^5=1024$ mask pairs. The "12 variables" likely includes sign/weight auxiliary bits in the CNF. This should be clarified—state explicitly what the 12 variables are. **Minor fix.**

---

## 3. Claims vs. Evidence

| Claim | Evidence | Supported? |
|-------|----------|------------|
| Wallén formula correct for all $n$ | Lean inductive proof | ✓ Fully |
| Bit-0 iff involution law | Lean 64-case proof | ✓ Fully |
| Finite involution $\Rightarrow$ zero sum | Lean `List.Perm` proof | ✓ Fully |
| BLAKE3 ep0 cancels through $w\le52$ | drat-trim UNSAT | ✓ (trust drat-trim) |
| BLAKE3 ep0/ep1 NOT all-weight zero | Kissat SAT at $w\le56$/$w\le60$ | ✓ |
| SHA-256 4-step exact zero (all $w$) | drat-trim UNSAT (0.004s) | ✓ |
| Keccak-$p[400]$ exact zeros (all $w$) | drat-trim UNSAT | ✓ |
| SHA-256 253× K-swing | 625-trail partial sum + silicon | ≈ (see 253× issue) |
| 718/718 ghost trails UNSAT | Z3 bit-vector audit | ✓ |
| SPECK per-key correlation | 128-key silicon at $r>0.99$ | ✓ |
| No full-round threat | Explicit reduced-round scope | ✓ |
| ChaCha HR=4 constructive | Partial shell only ($w\le32$) | ✓ (honestly qualified) |

**No overclaims detected** beyond the 253× numerical imprecision.

---

## 4. Clarity, Novelty, and Related Work

### Clarity
The paper is well-structured with clean separation of primitive families and assurance levels. Tables are dense but complete. The statistical reporting ($z_0$ vs. $z_{\text{pred}}$) is exemplary.

### Novelty
The core observation—signed hulls $\neq$ Parseval on unkeyed/constant-keyed primitives—is explicitly classical (Nyberg 1994, Daemen-Rijmen 2007). The paper correctly positions its novelty as:
1. Mechanized Lean algebraic core (incremental but useful)
2. The specific involution iff-law + drat-trim break auditing (methodologically novel)
3. Cross-family quantitative study with truncation control (solid engineering contribution)
4. 718/718 ghost-trail audit (nice result)

This is a **strong methodology paper** but not a breakthrough in cryptanalytic technique. The novelty is sufficient for ToSC but would be borderline for CRYPTO main track.

### Related work gaps
- **Ankele-Kölbl (2018)** on SPECK linear hulls is missing.
- **Leurent (2016)** on ARX differential analysis should be cited.
- The connection to **Coutinho-Souza Neto [CS21]** could be expanded: do their ChaCha approximations correspond to specific shells in your framework?
- No comparison with **MILP-based** hull analysis tools (SunSipahi, etc.).

---

## 5. Minor Technical Issues

1. **Lean `Nat` subtraction in `involution_hull_sum_zero`**: Add hypothesis `∀ t ∈ trails, wt t ≤ w_max` or add a remark that the zero-sum holds for any coefficient function.

2. **Self-citation [BLINCSWB]**: This is a concurrent/companion report by the same author. If it's not independently peer-reviewed, the reliance on it (especially motivating §5.2) should be qualified.

3. **Reproducibility**: The paper references a `data` branch of a GitHub repo. For archival purposes, provide a DOI-bearing archive (e.g., Zenodo) with frozen hashes.

4. **Table 2 column "Unsigned"**: For the cancelling cases (ep0, ep1), "Unsigned" reports $2^{-45.71}$—this is $\sum|\text{cor}(\Omega)|$ through $w\le32$ only. Clarify that this unsigned value is also shell-truncated.

---

## Verdict

**MINOR REVISIONS**

The mathematical content is sound, the Lean proofs are genuine and correct, the experimental methodology is rigorous with commendable truncation honesty, and the drat-trim involution-break auditing is a valuable methodological contribution. The novelty is primarily in systematic verification methodology rather than new cryptanalytic attacks, which is appropriate for ToSC.

### Required Fixes for Publication

1. **Fix "253×" inconsistency**: $2^{7.94}\approx245.5$, not 253. Either report the exact $\text{cor}^2$ ratio from unrounded partial sums or correct the multiplier.
2. **Lean `involution_hull_sum_zero`**: Either add hypothesis `∀ t ∈ trails, wt t ≤ w_max` to the Lean statement or add an explicit remark in the paper explaining why `Nat` subtraction saturation is immaterial.
3. **Clarify "2^{12} = 4,096 assignments"**: State which 12 variables compose the χ CNF verification space.
4. **Add missing related work**: Ankele-Kölbl 2018 (SPECK hulls), Leurent 2016 (ARX differentials); expand comparison to Coutinho-Souza Neto ChaCha results.
5. **Qualify [BLINCSWB] citation**: Note explicitly if it is not independently peer-reviewed.
6. **Archival reproducibility**: Provide DOI-bearing frozen artifact (Zenodo or similar), not only a mutable GitHub branch.
7. **Table 2 "Unsigned" column**: Clarify that the unsigned Parseval values on ep0–ep3 are also shell-truncated through $w\le32$.
