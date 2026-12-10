I’ll read the required local notes first, then audit the paper.

{"cmd":"cat /home/agent/FOUND-BETWEEN-THE-PAGES.md && printf '\\n--- WORK-STATE ---\\n' && cat /home/agent/WORK-STATE.md","timeout":200000}

{"cmd":"if [ -f /home/agent/blincs-paper/AGENTS.md ]; then cat /home/agent/blincs-paper/AGENTS.md; else find /home/agent -maxdepth 3 -name AGENTS.md | sed -n '1,20p'; fi","timeout":200000}

Below is a publication-bar review focused on correctness, soundness, and overclaim control.

## Anti-requirements compliance

**Pass, with two wording caveats.**

The draft appears to comply with the stated anti-requirements on:
- **zero legacy 0x5F–0x67 baggage**
- **zero deterministic signing mode**
- **zero zeroization MUST**
- **zero output-zeroing mandate**
- **zero out-of-scope monolithic full-scheme QROM proof**

Two caveats:
1. The paper occasionally drifts from **scheme unforgeability** into broader primitive-security rhetoric (“128-bit BLAKE3f exceeds NIST Category 1 AES-128”, “proving that 128-bit BLAKE3f requires ...”). That is not forbidden, but it needs sharper scoping and weaker wording.
2. “zero loss” for the 48 B VK is too strong unless the reduction formally shows the truncation is never the active bottleneck.

---

# MUST-FIX

## 1. Section 3.2 QROM composition is not sound as written
**Problem.**  
The claim

> “because the companion standard-model reduction uses zero rewinding and zero random-oracle programming, the identical standard-model inequality holds directly against quantum adversaries”

is **not valid in general**. Straight-line classical reductions do **not** automatically lift unchanged to QROM. You still need to specify:
- whether the adversary gets **quantum oracle access** only to BLAKE3f or also to signing-related interfaces,
- whether the reduction simulates all classical interfaces consistently in the presence of superposition hash queries,
- which assumptions are classical vs quantum,
- where the proof relies on lazy sampling, extractability, or classical transcripts.

**Why this is serious.**  
This is the paper’s main security-composition claim. As written, it overstates what the reduction proves.

**Exact fix.**
Replace the current opening of §3.2 by something like:

> “The standard-model reduction is straight-line and does not program or rewind the oracle. This eliminates the main technical obstacle that often forces compressed-oracle proofs. To obtain a QROM statement, we still assume the relevant single-call BLAKE3f interfaces satisfy the stated **quantum** PRF/preimage/second-preimage bounds under quantum query access. Under those assumptions, the classical game hops in the standard-model reduction remain syntactically unchanged, because the reduction itself never needs to program or measure the adversary’s oracle queries.”

Also explicitly state:
- adversary has **quantum access only to BLAKE3f / BLAKE3 idealized interfaces**, and
- signing/verification queries remain **classical**.

If you cannot prove that, downgrade the section to an **informal composition rationale**, not a theorem-level statement.

---

## 2. Item 2 of the “4-assumption QROM composition” has a false independence claim
**Problem.**  
This sentence is wrong:

> “... probability at most \(O((Q+1)^2/2^N)\) — completely independent of \(p\) and \(U\) because distinct \((P_u,t)\) separate targets into disjoint oracles!”

Distinct salts do **not** create disjoint oracles in the QROM. They create disjoint **domains/instances** of the same primitive, which still share the same quantum query budget. Multi-target quantum search bounds do not become independent of the number of targets by public salting alone.

**Why this is serious.**  
This removes the multi-target factor by assertion. That is a mathematical error.

**Exact fix.**
Replace with a conservative bound that keeps the target count explicit, e.g.

> “For \(p\) public salted targets, the success probability is bounded by the relevant multi-target quantum search bound, which scales at most quadratically in \(Q\) and at least linearly in the effective target count unless a stronger disjoint-instance theorem is cited and its conditions are verified.”

If you want a target-independent preprocessing claim, move it to the **non-uniform salted-oracle** discussion and cite exactly the theorem you are using, with its model and parameter mapping.

---

## 3. Item 3 (\(\mathsf{SMUD}\)) is conceptually wrong
**Problem.**  
The argument

> “Under an ideal random function \(f:\{0,1\}^N \to \{0,1\}^N\) evaluated on fresh secret uniform \(x\), distinguishing \(f(x)\) from uniform \(y\) requires finding a preimage of \(y\) or detecting the non-bijective image bias...”

is not correct. For a uniformly random function \(f\), **the marginal distribution of \(f(x)\) for uniform \(x\)** is exactly uniform on \(\{0,1\}^N\). There is no “image bias” distinguisher here at the one-sample level. So the stated reduction intuition is broken.

**Why this is serious.**  
This is not just loose wording; it misstates the baseline distribution and invokes the wrong hardness mechanism.

**Exact fix.**
Rewrite the item from scratch. Either:
- define \(\mathsf{SMUD}\) precisely as a **distinguishing game over the keyed compression family**, and state it as an **assumption** with no attempt to derive it from preimage hardness, or
- if you want an ideal-model statement, say simply:

> “In the ideal random-function model, \(f(x)\) for uniform secret \(x\) is exactly uniform, so the distinguishing advantage is 0. The nontrivial question is whether the concrete keyed compression family deviates detectably from this ideal under the exposed \((P,t,b,d)\) geometry.”

Delete the current “preimage or image bias” sentence.

---

## 4. Section 3.3 overclaims the 48-byte VK result
**Problem.**
The statement

> “with zero loss in multi-user SUF-CMA security”

is too strong from the text provided. A 16-byte root can be fine, but the argument given does not prove **zero loss**. In particular:
- the online term in the CDGS-style discussion explicitly contains a \(T/2^{128}\) term;
- the reduction bottleneck being elsewhere must be shown, not asserted;
- the paper mixes collision, preprocessing, and SUF-CMA bottleneck arguments.

**Why this is serious.**  
This is a headline architectural claim.

**Exact fix.**
Replace “zero loss” with:

> “no reduction-visible loss beyond the scheme’s existing 128-bit internal-node bottleneck, under the stated assumptions”

and then prove that carefully, or soften further to:

> “does not appear to lower the claimed security level below the scheme’s existing 128-bit bottlenecks.”

Also map the CDGS theorem precisely:
- what is the oracle,
- what is the salt,
- what is \(S\),
- what is \(T\),
- what object is being preprocessed.

---

## 5. Theorem 1 / Eq. (1) is under-specified and presently not publication-grade
**Problem.**
The theorem packages several nontrivial facts into one line:
- separation of “outer-key” and “continuation-CV” domains,
- BCK cascade application inside the BLAKE3 chunk tree,
- collision accounting over internal CVs,
- treatment of ROOT outputs vs internal outputs,
- multi-user composition.

As written, the proof sketch is too short to justify the exact form of
\[
\InSec^{\PRFmsg}_{U,q_s} \le \InSec^{\mu\text{-}\mathsf{PRF}_{\mathrm{outer}}} + 15\cdot \InSec^{\mu\text{-}\mathsf{PRF}_{\mathrm{cont}}} + \binom{\sigma_{\mathrm{int}}}{2}/2^{256}.
\]

Specific issues:
- the meaning of \(\mu\text{-}\mathsf{PRF}_{\mathrm{cont}}(\fB;Q_{\mathrm{blk}},Q_{\mathrm{blk}})\) is not defined cleanly;
- the factor **15** is asserted via union bound but the hybrid indexing is not given;
- “BCK96 prefix-freeness holds because BLAKE3 exposes only ROOT outputs ... disjoint by flags and byte length” is not enough: you need to show the exact encoded inputs form a prefix-free cascade domain in the sense required by the theorem you cite;
- the boundary between keyed outer compressions and CV-chaining compressions is not formalized.

**Why this is serious.**  
This is a proof claim, not an engineering summary.

**Exact fix.**
Either:
1. expand to a full lemma proof with precise domains, hybrids, and a formal encoding map, or
2. downgrade from theorem to **informal decomposition principle**.

At minimum:
- define the exact per-call domains for flags \(\{17,19,20,27,28\}\) and \(\{16,18,26\}\),
- specify whether continuation calls are keyed by secret \(\skprf\) or by prior CVs,
- prove the cascade theorem’s premises hold for the exact BLAKE3 encoding.

---

## 6. Internal parameter inconsistency: \(t<2^{58}\) vs \(t<2^{57}\)
**Problem.**
The paper repeatedly says the design uses a **57-bit address packed into a 64-bit counter with \(t<2^{58}\)**, but §5.4 says:

> “Placing 57-bit \(\addr\) in \(t<2^{57}\) ...”

This is inconsistent.

**Why this is serious.**  
This parameter propagates into slide counts, key-space arguments, and address geometry.

**Exact fix.**
Use one convention everywhere. Given the rest of the draft, it looks like the intended statement is:
- 57-bit address,
- represented as an integer satisfying \(t<2^{57}\), not \(2^{58}\).

If instead one high marker bit is reserved and the packed value satisfies \(t<2^{58}\), explain exactly why. Right now the draft uses both.

---

## 7. The slide-count “455 fixed bits” is inconsistent with the stated geometry
**Problem.**
The paper claims:

> “455 fixed state bits per key”  
> \(=256\) (key) \(+128\) (IV) \(+7\) (top bits of \(t_{\rm hi}\)) \(+32\) (\(b\)) \(+32\) (\(d\))

This arithmetic only matches if the counter effectively occupies **57 bits** of the 64-bit \(t\), leaving **7 fixed bits**. That conflicts with the repeated \(t<2^{58}\) formulation, which would leave **6** fixed bits.

**Why this is serious.**  
This directly affects the slide probability estimate.

**Exact fix.**
After fixing the \(t\)-range convention, recompute this line.  
- If \(t<2^{57}\): 7 fixed top bits is consistent, and 455 is arithmetically fine.  
- If \(t<2^{58}\): it should be 454, not 455.

---

## 8. Table 4 / Section 6 has impossible \(C_1\) byte lengths
**Problem.**
CRQC Table lists entries such as:

- “\(\mathrm{BLAKE3f}\) \(C_1\) (\(b=24\), 128 b)”

But throughout the paper \(C_1\) is defined as a **16-byte** call. There is no \(C_1\) with \(b=24\).

**Why this is serious.**  
This is a hard factual inconsistency in a central quantitative table.

**Exact fix.**
Correct the table. Either:
- those rows should say **\(b=16\)**, or
- they refer to a different call shape and are mislabeled.

Also recheck all derived adder counts for those rows.

---

## 9. Section 6 overstates estimates as proofs
**Problem.**
The abstract and §6 say things like:

> “proving that 128-bit BLAKE3f requires ...”

You do not prove that. You estimate cost under:
- a selected oracle construction,
- selected adder families,
- selected surface-code assumptions,
- no magic-state-factory accounting,
- a chosen parallel Grover model.

That is not a lower bound proof in the cryptographic sense.

**Why this is serious.**  
At CRYPTO/EUROCRYPT/S&P bar, “prove” here is an overclaim.

**Exact fix.**
Replace “proving” with:
- “estimating under the following oracle and fault-tolerant cost model,” or
- “deriving conservative cost estimates / lower-bound-style estimates within our chosen circuit family.”

Reserve “lower bound” only for statements you actually prove.

---

## 10. The surface-code resource methodology is under-justified
**Problem.**
The qubit counts are presented as hard lower bounds, but the derivation uses:
- \(d \ge 2\log_{10}(DW)-3\),
- \(2d^2\) physical qubits per logical qubit,
- **excluding** magic-state factories.

This is at best a rough extrapolation. Calling the final number a lower bound while omitting factory cost is backwards from what readers expect: omitting factories makes the estimate **understated**, but the distance formula itself is also heuristic and model-dependent.

**Why this is serious.**  
The paper makes strong comparative conclusions from these numbers.

**Exact fix.**
State explicitly:

> “These physical-qubit counts are optimistic order-of-magnitude estimates under a simplified surface-code model; they exclude factory overhead and should not be read as rigorous lower bounds.”

Then separate:
- logical \(T\)-count,
- logical qubits,
- wall-clock depth,
- illustrative physicalization model.

---

## 11. The AES-128 comparison is apples-to-oranges as written
**Problem.**
The paper concludes:

> “128-bit BLAKE3f exceeds NIST Category 1 AES-128 under MAXDEPTH”

from a table comparing one particular BLAKE3f inversion oracle against one AES key-search oracle implementation from JNRV20.

This is too strong unless you normalize:
- success criterion,
- number of solutions,
- oracle definition,
- physicalization model,
- inclusion/exclusion of overheads.

**Why this is serious.**  
This is a headline claim in the abstract and conclusion.

**Exact fix.**
Downgrade to:

> “Under our selected reversible-circuit cost model and the cited AES-128 oracle baseline, the estimated \(T\)-count/\(DW\)-cost of 128-bit BLAKE3f inversion is comparable to or above that AES-128 baseline.”

Do not claim categorical dominance without a more careful normalization section.

---

## 12. “TriFold is dominated” is too absolute
**Problem.**
The paper says:

> “Eliminate TriFold (strictly dominated)”

From the data shown, TriFold is dominated only with respect to the **measured reduced-round metrics and chosen system-cost objective**. That is not enough to establish strict dominance in the cryptographic-design sense.

**Why this is serious.**  
This is the main design recommendation.

**Exact fix.**
Change to:

> “TriFold is dominated by QuadFold under the present measured metrics and cost model.”

If you want “strictly dominated,” define the objective vector formally.

---

# SHOULD-FIX

## 13. The “matching stock b3sum --seek (64*t) bit-for-bit” claim needs qualification
This is surprisingly strong and easy to misread. It is only meaningful for a very specific keyed/XOF/root configuration. As written, it sounds broader than it is.

**Fix.**
Specify the exact interface, flags, and output-position conditions under which the match was tested.

---

## 14. The “retained H_MSG_FIN isolates parsed index bits of D from h1’s last half-round” claim is plausible but under-proved
The security value of the extra compression is stated as if established. What the experiments show is reduced reduced-round exposure, not a proof of meaningful end-to-end gain.

**Fix.**
Phrase as:
> “empirically recovers one half-round of reduced-round separation on our tested metrics”

instead of implying a proof-level security separation.

---

## 15. Section 5 empirical claims need confidence intervals / multiplicity hygiene
Examples:
- “50.2% SAT interpretation”
- “faint 6.83σ bias”
- “pure noise”
- “identical reduced-round reach”

These are too categorical without:
- explicit null distribution assumptions,
- confidence intervals,
- treatment of the one timeout,
- justification that “not detected” implies “noise.”

**Fix.**
Add confidence intervals and rewrite:
- “no significant deviation detected after Bonferroni correction”
instead of
- “pure noise”.

For the Xu/Z3 audit, report:
- \(502/1000\) with binomial CI,
- and remove the causal gloss “12 zero words starve carry-fixing DoF” unless separately supported.

---

## 16. The Xu/Z3 interpretation overreaches the data
“SAT 50.2%, UNSAT 49.8% on 1000 keys” is an observation. The explanation that this reflects message-word scarcity or carry-fixing starvation is conjectural.

**Fix.**
Label the explanation as a hypothesis:
> “consistent with, but not proving, reduced carry-fixing degrees of freedom.”

---

## 17. The Wallén linear explanation should be formalized or softened
The sentence

> “Because \(y_i=s_i\oplus s_{i+8}\) forces equal linear masks onto two different diagonals ...”

is intuition, not a proof. Readers will ask for the exact mask-propagation argument.

**Fix.**
Either give the one-round mask lemma, or say:
> “Our SAT encoding shows ...; intuitively, the final XOR fold couples masks across two state lanes.”

---

## 18. Table 3 “highest Round-0 differential weight” is rhetorically confusing
Higher weight means better resistance, but the sentence reads like a warning.

**Fix.**
Rewrite:
> “Among exposed call shapes, counter-only \(\PRFS\) is the steepest at Round 0 (\(w^*_{R0}=37\)).”

---

## 19. The catalog in §4 mixes proof failures, practical attacks, and hypothetical primitive collapse too loosely
The tiering is useful, but many rows move from “distinguisher exists” to “tier X” without precise game mapping. This is especially true for boomerang, integral, RX, and cube entries.

**Fix.**
Add one sentence before the table:
> “The table is an architectural impact heuristic, not a formal reduction.”

That will save you from overclaim.

---

## 20. “Universal \(w^*_{R0}\le 25\)” for BinFold should cite the exact quantified scope
As written it sounds global. It appears to mean “for the tested Round-0 differential CNF under the exposed BinFold geometry.”

**Fix.**
State the exact optimization problem whose optimum is 25.

---

## 21. The paper should separate “idealized BLAKE3f assumption” from “actual BLAKE3 keyed mode”
Sometimes the draft speaks as if \(\mathrm{BLAKE3f}\) is the primitive; elsewhere it relies on full BLAKE3 tree/keyed mode semantics.

**Fix.**
Introduce a notation split:
- compression primitive \(f_B\),
- keyed single-block family,
- full tree hash.

Then keep theorems pinned to the right layer.

---

## 22. The conclusion overstates what the white-box studies establish
“10 full half-rounds of undisturbed margin” is an internal metric, not a security margin in the usual sense.

**Fix.**
Rename to:
> “10 half-rounds beyond the strongest reduced-round effect detected by our current test suite.”

That is accurate and still strong.

---

# Bottom line

## Acceptability at publication bar: **not yet**
The draft has strong engineering content and interesting experiments, but it currently has several **publication-blocking correctness issues**:
- unsound QROM-lift wording,
- false multi-target independence claim,
- incorrect \(\mathsf{SMUD}\) ideal-model explanation,
- overclaim on 48 B VK “zero loss,”
- inconsistent counter bound and slide-bit count,
- impossible \(C_1\) byte lengths in the CRQC table,
- “proof” language for what are really modeled cost estimates.

## Minimal salvage path
If you want this paper to clear a EUROCRYPT/CRYPTO/S&P review:
1. **Demote §3.2 from theorem-like certainty to explicitly assumption-based composition.**
2. **Repair the multi-target and SMUD mathematics.**
3. **Fix the \(t\)-range / 455-bit / \(b=24\) inconsistencies.**
4. **Tone down CRQC claims from proof to model-based estimates.**
5. **Qualify the TriFold recommendation and the Xu/Z3 interpretation.**

If you want, I can next turn this into a **line-by-line patch list keyed to exact sentences** in the LaTeX.
