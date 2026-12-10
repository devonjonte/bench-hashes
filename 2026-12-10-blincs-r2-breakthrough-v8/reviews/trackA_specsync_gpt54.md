Decision: MAJOR REVISION

Summary:
The paper is ambitious, technically rich, and mostly well synchronized with the rev. 2026-12-10-r2 specification at the parameter/interface level. The central narrative is strong and, in broad outline, scientifically compelling: BLINCS/SLINCS is presented as a design with unusually strong black-box aspirations, yet white-box ARX analysis still changed concrete design choices in the spec. That is a good CRYPTO/EUROCRYPT story.

However, I see several blocking issues:
1. the manuscript repeatedly overstates the status and strength of black-box reductions relative to what the spec actually says;
2. some key theorem-level claims are plausible but under-justified at the current proof-sketch level, especially the QROM composition and some whole-system bounds;
3. the narrative occasionally overstates “substantial cryptanalytic weaknesses in BLINCS” when the concrete attacks are really on rejected / pre-hardening / black-box-equivalent alternatives and reduced-round phenomena, not breaks of the normative rev. r2 scheme.

If these are fixed, I would view the paper much more favorably.

---

## 1. Spec-sync audit

## 1.1 Parameters and mechanics: mostly synchronized

The following major spec facts are correctly reflected in the white-box paper:

- Scheme/revision:
  - Spec: “BLINCS-128 … revision 2026-12-10-r2”
  - Paper consistently cites rev. `2026-12-10-r2`.

- Key/signature sizes:
  - Spec: verifying key 48 B, signature 6,656 B.
  - Paper: “48-byte public verifying key” and “6,656 bytes” repeatedly.

- Core parameters:
  - Spec: FORS `16 × 2^11`, hypertree `[8,8,14]`, `H=30`, WOTS-MT `w=5, L=64, S=89`, buckets `(23,14,12,9,6)`, LE slices `(57,35,24,12)`.
  - Paper matches all of these.

- Domain structure:
  - Spec: 12 structured domains `0x1..0xC`, counters in `t[57:54]`, `2^54 <= t < 2^58`, raw `H_SALT`/`H_MSG` distinct.
  - Paper matches this structure throughout.

- Output invariant:
  - Spec: “reads strictly within the standard 32-byte folded output (never reading XOF bytes 32..63).”
  - Paper correctly centers this as the hardened invariant.

- Compression counts:
  - Spec: Verify for `|M|<=64` is exactly 560, pre-release `VerifyCore` +557, KeyGen 5,079,039, cached Sign 240,832.
  - Paper matches these exact figures.

- Cache configurations:
  - Spec: 512 KiB / 256 KiB / 16 KiB / 4 KiB, with counts 240,832 / 241,252 / 250,552 / 280,312.
  - Paper matches these.

- Message parsing:
  - Spec: 206 low bits of `X`, 16 eleven-bit FORS indices, 30-bit `J`.
  - Paper matches.

So on the “engineering synchronization” axis, the paper is generally careful.

## 1.2 Concrete sync issues

### Blocking / important

**B1. The paper overstates the status of the black-box reduction relative to the spec.**

White-box quote:
> “$\BLINCS$ starts from black-box security reductions stronger than any prior stateless hash-based signature scheme…”

and
> “Its companion generic reduction establishes strong existential unforgeability …”

and
> “a straight-line standard-model and QROM $\mathsf{SUF\text{-}CMA}$ proof…”

Spec quote:
> “Black-box reduction … Straight-line reduction to four single-block \tg{BLAKE3f} assumptions (companion analysis in preparation)”  
(Table  \ref{tab:sec}, informative)

This is not bit-exact synchronization of status. The spec says the companion security analysis is “in preparation”; the paper presents the reduction as an already-established result and, worse, as stronger than any prior stateless hash-based scheme.

**Why blocking:** the whole motivating narrative depends on this premise. If the reduction is not yet publicly established, the paper cannot use it as settled comparative fact.

**Fix:** systematically downgrade wording unless the full reduction is available and cited.
- Replace “starts from black-box security reductions stronger than any prior…” with:
  - “is designed to admit unusually strong black-box reductions, with a companion reduction manuscript in preparation”
  - or cite the full companion proof if available.
- Replace “establishes” by “targets / is intended to establish / is analyzed in a companion work”.

---

**B2. The paper sometimes says “all 14 domains,” which is inconsistent with the spec’s 12 structured domains + 2 raw keyed-hash families.**

Examples:
> “provably collapses backward PNB and splice-and-cut meet-in-the-middle reach to 0 half-rounds across all 14 domains”

> “every invocation of $\fB$ across all 14 domains outputs strictly…”

Spec:
> “BLINCS-128 partitions all internal hash evaluations into twelve disjoint structured single-block domains (\tg{0x1}--\tg{0xC}) … Arbitrary-length message hashing (\tgu{H_SALT} and \tgu{H_MSG}) uses standard BLAKE3 keyed hash mode…”

So the spec uses **12 structured domains** plus 2 raw keyed-hash call families, not “14 domains.”

**Why important:** this is exactly the sort of terminology slippage that Track A must catch; it weakens precision in a paper whose main contribution is spec-sensitive analysis.

**Fix:** replace “14 domains” with either:
- “all 12 structured domains and the 2 raw keyed-hash families”, or
- “all 14 call families”.

---

### Minor

**M1. Table \ref{tab:s1map} uses “$\mathsf{VK}$” where the spec uses `PK`.**
Not wrong, but for spec-sync exactness, use `PK` or explicitly define `VK = PK`.

**Fix:** “public verifying key `PK=(P || root)` (also denoted `VK`)”.

---

**M2. Some terminology drifts from spec naming.**
Examples:
- paper uses `root_16`, spec uses `root`
- paper uses `VK`, spec uses `PK`
- paper uses “14 domains” as above

Not fatal, but a consistent notation table aligned to the spec would help.

---

## 2. Mathematical / scientific soundness audit

I split this into claims that look sound/plausible and claims needing stronger proof or qualification.

## 2.1 Claims that appear mathematically sound or at least structurally credible

### Proposition 2 / folded-state immunity
Quote:
> “For any fixed key \(K\), message \(B\), counter \(t\), and observed output \(y\), … the pre-fold final-state fiber … has exact cardinality \(2^{512-8m}\ge 2^{256}\)… Consequently, zero backward quarter-rounds can be computed from \(y\) without guessing \(\ge 256\) unknown state bits.”

This is basically correct as stated for the mapping \((s_L,s_R)\mapsto (s_L\oplus s_R)[0:m)\): there are exactly \(8m\) linear constraints on 512 state bits, hence fiber size \(2^{512-8m}\). For \(m\in\{16,32\}\), that is \(2^{384}\) or \(2^{256}\).

Caveat: the second sentence should be read as an information-theoretic barrier to deterministic backward reconstruction from the folded output alone, not as a universal lower bound on every conceivable attack model. As written it is mostly okay, but I would still tighten the wording.

**Suggested tweak:** change “can be computed” to “can be uniquely reconstructed”.

---

### WOTS-MT exact verifier step count
The paper’s use of \(S=89\) and exact chain counts is synchronized and mathematically consistent with the spec.

---

### Full-7-round super-additive single-trail lower bounds
The style of argument
- prove lower bounds on segment weights via SAT/DRAT,
- then sum them over disjoint consecutive blocks for single trails,

is a standard and plausible way to derive **single-trail** lower bounds, provided the segment bounds are truly unconstrained at the interfaces. The manuscript does say:
> “under standard independent-round Markov trail additivity; multi-trail hulls and carry coupling are audited separately…”

That qualification is helpful.

Still, see B4 below: the derivation needs a more explicit lemma.

---

## 2.2 Blocking soundness issues

**B3. The QROM composition section is too hand-wavy for the strength of its claims.**

Quotes:
> “Consequently, the classical game-hop inequality enables a concise assumption-based QROM composition…”

> “the linear \(p\) amplification of unsalted multi-target search disappears, giving \(O((Q+1)^2 / 2^N)\) across \(p\) distinct salted targets.”

> “Summing these terms yields total quantum forging probability …”

This is currently a proof sketch with several nontrivial steps compressed away:
- how exactly the history-free lifting is instantiated for this multi-assumption, multi-user composition;
- whether the HRS16 cited results apply directly to each of the paper’s salted target games as stated;
- whether the “distinct public salted input domain” argument is enough in each case to eliminate linear-in-\(p\) amplification;
- how the explicit \(\SMUD\) term is defined and composed in the quantum setting.

**Why blocking:** these are central theorem-level claims, not side remarks. The paper leans on them to justify the “best-in-class black-box reduction” half of the narrative.

**Fix:** either
1. include a formal theorem with explicit assumptions and a complete reduction statement, or
2. sharply downgrade:
   - “we conjecture / sketch / outline an assumption-based QROM composition”
   - and move it to a clearly labeled heuristic section.

Right now it is in-between.

---

**B4. The full-7-round DRAT “super-additivity” bound needs a formal bridging lemma.**

Quote:
> “Decomposing all 14 half-rounds into disjoint consecutive sub-blocks … yields the first machine-checked full-7-round single-trail lower bounds…”

I believe the intended statement is about **single-trail** weight additivity across consecutive blocks. But the manuscript does not clearly state the needed lemma:
- what variables are free at segment boundaries,
- why the unconstrained minimum on each segment lower-bounds the corresponding restriction of any global trail,
- why final folded-output constraints are handled consistently in the last block.

This is probably fixable, but at present it is under-explained relative to the importance of the result.

**Fix:** add a short formal lemma:
- define a trail restricted to a half-round interval,
- state that total trail weight is the sum of interval weights,
- conclude that any 14-HR trail induces interval trails each above the certified minimum.

Without this, the result reads stronger than the proof shown.

---

**B5. The whole-system “PARENT-node eTCR bound” is underspecified and currently over-asserted.**

Quote:
> “all \(2^k-1\) internal non-root PARENT nodes of a \(2^k\)-chunk message share the same \((K_{\mathrm{msg}}, t=0, b=64, flags=0x14)\), yielding a tight multi-target second-preimage bound of \(2^{256-k}\) classical / \(2^{(256-k)/2}\) quantum”

This needs more care:
- “tight” is too strong without a formal reduction or matching attack;
- the target set is not just “\(2^k-1\) independent outputs” unless independence is argued;
- the role of parent-node structure, tree topology, and target distribution is not formalized.

The basic intuition is reasonable, but “tight” and the exact scaling should be proved or softened.

**Fix:** replace “yielding a tight … bound” with:
- “suggesting / supporting a multi-target scaling on the order of …”
unless a formal theorem is supplied.

---

**B6. The multi-user `sk_seed` constant-tweak bound also overstates precision.**

Quote:
> “With \(\BLINCS\)'s 256-bit \(\skseed\), multi-user brute-force recovery remains \(2^{209.19}\) classical / \(2^{104.59}\) quantum…”

This appears to be \(256 - 46.81\) and halving quantumly. That is a reasonable back-of-envelope occupancy-based estimate from the number of exposed raw chains under a hypothetical vulnerable 64-byte-XOF design. But it is not a theorem at the current exposition level.

**Fix:** call it an “exposure-adjusted brute-force baseline” or “order-of-magnitude multi-user search floor,” not a crisp security bound.

---

## 2.3 Minor soundness issues / clarification requests

**M3. Tree-PRF proposition should define all assumption games precisely.**
`PRF_outer`, `PRF_cont`, `sigma_int` are not standard names; define them cleanly.

**M4. WOTS fault-reuse formula needs the definition of \(n_0,\dots,n_4\) inline.**
The formula is plausible, but the text
> “with bucket counts \(n_0,\dots,n_4\)”
is ambiguous: counts of what exactly? Envelope digit frequencies should be explicitly stated.

**M5. Quantum resource section is careful overall, but “primitive-level” should be stressed even more.**
The section mostly does this correctly; still, some readers may misread the AES comparison as a scheme-level claim. One sentence up front saying “this is not a full signature-forgery cost model” would help.

---

## 3. Narrative integrity audit

This is the most important qualitative axis for this submission. The desired narrative is:

> BLINCS begins from unusually strong black-box security reductions, but white-box cryptanalysis still found meaningful concrete weaknesses in black-box-equivalent design choices, and those findings directly hardened the spec.

Overall verdict on narrative: compelling but currently overstated in places. The paper mostly tells the right story, but it needs tightening so it does not accidentally claim more than the evidence supports.

## 3.1 What works well

These parts are strong and consistent:

- The paper repeatedly emphasizes that the key white-box contribution is not “breaking the final scheme,” but distinguishing between black-box-equivalent implementation/design choices.
- The 64-byte-XOF vs 32-byte-folded-output story is excellent narrative material:
  - black-box proof sees them similarly,
  - white-box ARX analysis sees a dramatic difference,
  - spec hardens accordingly.
- The 3-call `H_MSG_FIN` point also supports the same narrative.
- The “narrative bridge” from reduced-round attacks and structural barriers to normative hardening is generally coherent.

## 3.2 Blocking narrative issue: overstatement of the black-box premise

As noted in B1, the manuscript repeatedly presents the black-box reduction as fully established and stronger than all prior stateless hash-based designs. That is not justified by the provided spec citation.

This is narrative-critical because it is the setup for the paper’s punchline. If the premise is overstated, the entire “even though X, still Y” arc weakens scientifically.

**Required fix:** either provide the companion reduction manuscript and comparative support, or soften to:
- “designed for unusually strong black-box reductions”
- “according to a companion analysis in preparation”
- “we use this as a motivating design goal rather than a settled comparative theorem”

## 3.3 Blocking narrative issue: “substantial cryptanalytic weaknesses in BLINCS” is too strong unless carefully scoped

Examples:
> “Opening the 7-round compression function exposed substantial concrete cryptanalytic weaknesses that we directly hardened out of the specification…”

and
> “white-box analysis still uncovered substantial cryptanalytic weaknesses…”

This wording is dangerous because, as presented, the actual concrete attacks are on:
- rejected 64-byte-XOF secret-generation alternatives,
- reduced-round phenomena,
- hypothetical full-round break taxonomies,
- structural margins/certifications.

I do **not** see evidence in the manuscript of a practical attack on the normative rev. r2 scheme. The strongest story is:
- white-box analysis found serious weaknesses in candidate / black-box-equivalent choices that were then removed from the normative spec.

That is still an excellent story. It need not be inflated into “BLINCS had substantial weaknesses” unless you mean “candidate BLINCS design variants.”

**Required fix:** carefully scope all such claims:
- “substantial weaknesses in pre-hardening / alternative BLINCS design choices”
- “substantial black-box-invisible weaknesses in candidate instantiations”
- not simply “in BLINCS” unless referring to earlier revisions.

## 3.4 Minor narrative dilution

**M6. Sections 3 and 6 drift from the central hardening narrative.**
The attack taxonomy and CRQC sections are useful, but they should each close with one sentence tying back to the central claim:
- taxonomy: which classes are actually ruled out by the hardened r2 choices?
- CRQC: this is post-hardening certification, not the core “weakness found and fixed” contribution.

**M7. “Stronger than any prior stateless hash-based construction” appears too often.**
Even if true in some narrow sense, repeating it without a public proof/citation risks sounding promotional.

---

## 4. Concrete issue list with quotes and fixes

## Blocking issues

### 1) Overstated reduction status vs spec
**White-box quote:**
> “$\BLINCS$ starts from black-box security reductions stronger than any prior stateless hash-based signature scheme…”

**Spec quote:**
> “Black-box reduction … (companion analysis in preparation)”

**Problem:** paper states as established what the spec presents as in preparation.

**Fix:** change to:
> “BLINCS is designed to admit unusually strong black-box reductions; a companion reduction analysis is in preparation.”

and remove unsupported “stronger than any prior” unless formally cited.

---

### 2) “14 domains” terminology is inaccurate
**White-box quote:**
> “across all 14 domains”

**Spec quote:**
> “twelve disjoint structured single-block domains (\tg{0x1}--\tg{0xC})” plus raw `H_SALT`, `H_MSG`.

**Problem:** imprecise spec-sync.

**Fix:** replace with:
> “across all 12 structured domains and the 2 raw keyed-hash call families”
or
> “across all 14 call families”.

---

### 3) QROM composition not proved at the level claimed
**White-box quote:**
> “the linear \(p\) amplification … disappears, giving \(O((Q+1)^2/2^N)\) across \(p\) distinct salted targets.”

**Problem:** strong claim, insufficient derivation.

**Fix:** either give a formal theorem/reduction or explicitly reframe as heuristic/assumption-based sketch.

---

### 4) Full-7-round super-additivity result needs an explicit lemma
**White-box quote:**
> “Decomposing all 14 half-rounds into disjoint consecutive sub-blocks … yields … full-7-round single-trail lower bounds…”

**Problem:** missing formal bridge from segment minima to 14-HR minimum.

**Fix:** add a short lemma proving interval-additivity for single-trail weights with unconstrained boundary states.

---

### 5) PARENT-node bound is over-asserted as “tight”
**White-box quote:**
> “yielding a tight multi-target second-preimage bound of \(2^{256-k}\) classical / \(2^{(256-k)/2}\) quantum”

**Problem:** “tight” not justified.

**Fix:** soften to:
> “supporting a multi-target scaling on the order of …”
unless a complete theorem is added.

---

### 6) The central narrative overstates weaknesses of the final scheme
**White-box quote:**
> “white-box analysis still uncovered substantial cryptanalytic weaknesses…”

**Problem:** the concrete weaknesses shown are in rejected / pre-hardening alternatives and reduced-round settings, not attacks on normative rev. r2.

**Fix:** rewrite throughout as:
> “substantial black-box-invisible weaknesses in candidate / pre-hardening design choices, directly hardened out of the final rev. r2 specification.”

---

## Minor issues

### 7) Notation drift from spec (`VK` vs `PK`, `root_16` vs `root`)
**Fix:** add one sentence defining equivalence and prefer spec names where practical.

### 8) WOTS fault formula needs a clearer definition of \(n_i\)
**Fix:** define \(n_i = |\{c : M_c = i\}|\) before the formula.

### 9) Tree-PRF proposition needs precise game definitions
**Fix:** define `PRF_outer`, `PRF_cont`, and `sigma_int` in a preliminaries paragraph.

### 10) CRQC section should reiterate “primitive-level oracle model” even more explicitly
**Fix:** add a warning sentence at the start and in the caption of Table 6.

### 11) Several comparative claims are too sweeping
Example:
> “stronger than any prior stateless hash-based construction”
**Fix:** qualify or support with a public comparison theorem/citation.

---

## 5. Recommendation

MAJOR REVISION

Why not reject?
- The paper has real technical substance.
- The spec synchronization is mostly very strong.
- The main scientific story is good and, with better scoping, important.
- The “black-box-equivalent but white-box-distinguishable design choice” theme is genuinely compelling.

Why not minor revision?
- The status/strength of the reduction is overstated relative to the spec.
- Several theorem-level claims need either proof strengthening or wording softening.
- The narrative currently overclaims “weaknesses in BLINCS” rather than “weaknesses in candidate alternatives hardened out before finalization.”

If revised carefully along the lines above, this could become a strong paper.
