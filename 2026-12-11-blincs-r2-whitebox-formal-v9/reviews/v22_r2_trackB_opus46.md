# R2 Cold-Reader Editorial Review: BLINCS_WHITEBOX.tex v2.2

## Overall Impression
A technically dense white-box cryptanalysis paper that makes a compelling central argument: black-box reductions cannot distinguish internal design choices whose concrete ARX margins diverge. The paper delivers on this thesis with the 64-byte→32-byte XOF hardening story. However, it suffers from significant readability problems that undermine its impact.

---

## Readability: **D+**

**The abstract is 350+ words of unbroken technical detail.** A cold reader hits "Addition–Rotation–XOR (ARX)", "Probabilistic Neutral Bits (PNB)", "Rank-1 Constraint System (R1CS)", "Deletion Resolution Asymmetric Tautology (drat-trim)", domain codes `0x4`/`0x8`, and numerical results like `289.34σ` and `2^{177.12}` before understanding *what the system does*. The abstract reads like a compressed version of the conclusion rather than a motivation-first summary.

**Section 2 (Architecture)** dumps the full 12-domain register map before the reader has intuition for why these domains matter. Table 1 is essential reference material but is presented too early for comprehension.

**Acronym/notation overload:** I count 30+ acronyms/macros. Most are defined on first use, but the sheer density means a reader must constantly backtrack. `SM-TCR`, `SM-UD`, `SM-PRE`, `SM-oPRE`, `SM-DSPR`, `μ-ITSR`—these appear in clusters without sufficient English glosses. The distinction between `PRFS` and `PRFmsg` is easy to miss.

**Missing or late definitions:**
- "half-round" (HR) convention is described in §2 but the notation HR=0..13 is used heavily before that paragraph lands.
- "folded output" is the paper's most important concept but is introduced mid-paragraph in §2 rather than highlighted definitionally.
- `BinFold`, `TriFold`, `QuadFold` are used in the abstract before any definition.

---

## Precision of Scope Claims

### Section 5.5 (Remark on single-trail vs. multi-trail hulls): **B+**
Remark 1 is correctly scoped and honestly stated. The disclaimer that "single-trail bounds do not by themselves bound differential/linear hull clustering or key-dependent carry coupling" is appropriate. The forward reference to the empirical sweeps and Z3 harness as complementary evidence is good practice. **Minor concern:** the composed bounds $W_{14} \geq 77$ etc. appear in the main theorem-like display *before* the remark qualifying them, which could lead a skimmer to over-interpret. Moving the remark directly after the display (or integrating a one-line caveat inline) would be cleaner.

### Section 5.7 (Link-3 verifier model vs. compiled binary): **B**
The scope limitation is stated clearly: "BlincsVerifyImpl.lean verifies Lean's line-by-line algorithmic translation of lib.rs rather than the compiled machine binary." The acknowledgment that Charon/Aeneas extraction and Z3 assembly proofs are "substantive future engineering work" is honest. **However**, the §5.7 header says "Link-3 Verifier Equivalence" without immediately qualifying that this is source-level, not binary-level equivalence. A cold reader seeing "40 public theorems" and "bit-exact equivalence" in Table 4 could over-interpret the assurance level before reaching the qualifying paragraph.

### Appendix A (Dual-hashed DRAT table): **B+**
The dual SHA-256/BLAKE3 pinning is good reproducibility practice. The 12-hex prefix truncation is explained ("full 64-hex digests reside in the archive manifests"). The split between Study V8 (SHA-256 only) and Study V9 (dual-hashed) is clearly delineated. **Minor:** the table caption should state explicitly that the V8 entries lack BLAKE3 digests *by design* (archival, pre-V9), not by omission—currently inferrable but not stated.

---

## Motivating Narrative Strength: **C+**

The *finding* is genuinely interesting: a black-box-invisible design choice (64-byte vs 32-byte XOF read) opens a concrete 2.0-round distinguisher and 3.0-round PNB attack. But the narrative buries this under architecture before motivation. A restructuring where §1 opens with "we found a concrete attack on a candidate design, here's why black-box proofs missed it" before the full domain map would dramatically improve engagement. The current structure assumes the reader already cares about BLINCS specifically rather than earning that interest.

The 18-class taxonomy (§4, Table 2) is comprehensive but exhausting as a cold read. It functions better as an appendix or reference than as a main-body section preceding the actual cryptanalysis.

---

## Technical Concerns (non-exhaustive)

1. **Proposition 1 (Tree-PRF):** The proof sketch invokes BCK96 cascade but does not discuss whether BLAKE3's tree structure (not a Merkle-Damgård cascade) satisfies the prefix-freeness requirement uniformly. The claim "prefix-freeness enforced by ROOT flags" deserves one more sentence.

2. **§3.2 QROM sketch** is explicitly deferred ("deferred for full mechanization to the companion reduction manuscript") yet occupies a full subsection with enumerated bounds. Either trim to a forward reference or commit to the proof.

3. **PNB attack (§5.5):** The 5-key end-to-end verification ("3/5 keys ranked exact #1/16,384") is thin statistical evidence for a claimed attack. Acknowledged as illustrative, but could be misread as a proof of concept on only 5 trials.

4. **CRQC section (§6):** The "illustrative, optimistic surface-code estimate" caveat is good, but the physical qubit numbers still appear in a table that a policy reader might cite uncritically. Consider moving them to a clearly separated "illustrative" sub-table.

---

## Minor Issues
- Inconsistent VK/PK terminology (acknowledged in §2 but still creates friction)
- Table 1 footnote text overflows on some column widths
- Bibliography: self-citations [1],[2] to unrefereed GitHub PDFs—acceptable for a technical report, problematic for a refereed venue
- "crash-only software contract" (§7) is introduced without citation or definition

---

## Grades

| Category | Grade |
|---|---|
| Readability | D+ |
| Technical depth | A- |
| Scope precision | B |
| Narrative/motivation | C+ |
| Reproducibility | A- |
| **Overall** | **C+** |

## Verdict: **MINOR REVISIONS**

The technical contribution—demonstrating that black-box-invisible design choices have concrete white-box consequences, with machine-checked bounds—is solid and novel enough for acceptance. However, the paper requires: (1) a restructured abstract and introduction that lead with motivation before architecture; (2) tightened scope language in §5.7 headers/Table 4 regarding source-vs-binary verification; (3) consolidation of the 18-class taxonomy into an appendix or significantly compressed table; and (4) a notation/acronym rationalization pass. Without these, the paper's genuine contributions are inaccessible to its target audience on a cold read.
