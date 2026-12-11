# Cold-Reader Editorial Review: BLINCS White-Box Cryptanalysis (v2.2)

## Overall Verdict: **MINOR REVISIONS** (Grade: **B+**)

---

## Strengths

1. **Thoroughness is genuinely impressive.** The 18-class taxonomy, five white-box campaigns, dual-kernel formalization, and CRQC costing are individually strong contributions packaged into a coherent narrative.

2. **Reproducibility commitment** (dual-hashed DRAT proofs, public archive, pinned commits) exceeds community norms.

3. **The central thesis is compelling and well-demonstrated:** black-box-equivalent choices diverge dramatically under white-box analysis (the 64-byte vs 32-byte XOF story is clean and convincing).

4. **Formal verification scope** (117 theorems, two independent kernels, Link-3 Rust equivalence) is state-of-the-art for a symmetric-primitive design paper.

---

## Major Concerns

### 1. Abstract is unreadable
The abstract is a single 350-word sentence-equivalent packed with parenthetical numbers, inline math, and forward references. A cold reader cannot extract the contribution in one pass. **Rewrite to ≤150 words of plain English followed by a bullet list of quantitative claims.**

### 2. Self-referential evaluation problem
This paper evaluates the security of a scheme designed by closely related authors (same organization, shared acknowledgments). While the technical content stands on its own, the framing sometimes reads as advocacy rather than analysis. Sentences like "confirms our central thesis in practice" belong in a design rationale, not an independent cryptanalysis. **Recommend explicit scope disclaimer in §1.**

### 3. Section 5.5 full-7-round bounds: proof structure needs tightening
- Lemma 2 ("Sub-Block Single-Trail Additivity") is stated for "independent-round weight additivity" but this assumption is **not formally justified** for BLAKE3's message schedule (which couples rounds via σ). The lemma is correct for single-trail weight decomposition, but the text conflates *single-trail* bounds with *security against all attacks*, noting multi-trail hulls are "audited separately" only parenthetically. This distinction deserves a displayed caveat, not a parenthetical.
- The gap between proven sub-block lower bounds (W₁₄ ≥ 77) and estimated true optima (W₁₄ ≳ 95) is acknowledged but the "estimated" figure has no supporting methodology.

### 4. Section 5.7 / Link-3 claims are aspirational in key places
- The paper states Charon/Aeneas extraction "remains a straightforward engineering bridge"—this is an **overclaim**. Rust-to-Lean extraction for real `no_std` code with bit manipulation is not straightforward. Flag this as future work without the minimizing qualifier.
- The 40 Link-3 theorems prove properties *about* the Rust algorithms in Lean's model of them, not about the compiled binary. The gap to actual executable equivalence should be stated.

### 5. QROM sketch (§3.2) is explicitly deferred
Labeling it an "assumption-based QROM composition sketch" is honest, but a reviewer expecting the title's "quantum cost modeling" to include a formal QROM proof will be disappointed. The sketch is too thin for a standalone contribution and too long for a remark. **Either promote to a full proof or demote to a half-page remark with explicit non-claim language.**

---

## Minor Issues

| Location | Issue |
|---|---|
| Throughout | **Undefined on first use:** "ARX" (never expanded), "PNB" (expanded only in §5.5 body, not at first mention in abstract), "CNS," "CBDP," "R1CS," "RBG," "KAT," "CLA," "CSA," "CV," "DoF" |
| Abstract | "DRAT" never defined (Deletion Resolution Asymmetric Tautology) |
| §1 ¶2 | "table-free bit-sliced fixed-type multinomial Winternitz one-time signatures" — 9 consecutive modifiers before the noun; unparse-able on first read |
| §2 | Transition from architecture description to Table 1 is abrupt; no lead-in sentence contextualizes the column semantics |
| §3.1 | Proposition 1 proof sketch cites BCK96 cascade hybrid but does not state which theorem or how prefix-freeness maps to BLAKE3's flag structure |
| §4 | "architectural impact heuristic" — the word "heuristic" is unusual for a taxonomy; clarify this is not a formal reduction |
| §5.5 | "$D_{14} \ge 118$ bits unrestricted" — "unrestricted" means non-zero output difference, but this is only clear from context |
| §5.5 | Diagonal-start cross-check gives 113 bits (< 128); the text does not comment on why this weaker partition doesn't undermine the 128-bit claim (answer: it's a cross-check, not the binding bound, but say so) |
| §6 Table 4 | "Duration (1 μs)" column header is ambiguous—means "assuming 1 μs cycles" but reads as "duration is 1 μs" |
| §7 ¶1 | Grafting-tree analysis: the closed-form $p_{\text{forge}}$ formula uses $n_4+n_3-6$ etc. without stating the constraint $\sum n_d = 64$ |
| §7 | "crash-only software contract" is jargon from distributed systems; will confuse a crypto audience |
| Appendix A | Table 5 shows only 12-character hex prefixes; full hashes should be in a machine-readable manifest (acknowledged via archive link, but the table's cryptographic value as printed is nil—collisions on 48-bit prefixes are trivial) |
| Bibliography | Ref [1] and [2] point to specific GitHub commit hashes—acceptable for a preprint but fragile for archival publication |

## Structural / Readability

- **Paper length (~16 pages dense):** borderline for a single-venue submission. The CRQC section (§6) and whole-system section (§7) could each be a separate short paper; combined, they dilute focus.
- **Narrative arc:** The paper oscillates between "here's what we broke" and "here's what we hardened," which is the right story, but the reader must track two specification revisions (r1 vs r2) throughout. A cleaner framing would be: §1 state the hardened design, §5 present attacks on the *rejected* design as motivation, §6–7 certify the *adopted* design.

## Precision of Specific Claims

- **"first sub-exhaustive ChaCha-style PNB key-recovery attacks on zero-message BLAKE3f"** — The qualifier "zero-message" is crucial (this is not an attack on BLAKE3 as deployed). Acceptable but should be even more prominent.
- **"provably reduces backward PNB and splice-and-cut MITM reach to 0 half-rounds everywhere"** — Proposition 1 proves this for the fold structure, but "everywhere" implicitly assumes no other output leak exists in the implementation. The formal claim is about the specification, not deployed code—state this.
- **"+23.1–29.5-bit single-fault grafting-tree advantage"** — Compelling but the comparison is WOTS-MT(w=5,L=64) vs WOTS+(w=16,L=35), which differ in multiple parameters simultaneously. Isolating the contribution of fixed-type multinomial structure vs parameter choice would strengthen the claim.

---

**Bottom line:** Strong technical content with a clear and useful central finding. The paper needs an accessible abstract rewrite, acronym hygiene, honest scoping of the QROM sketch and Link-3 gap, and a displayed caveat on single-trail vs multi-trail bounds in §5.5. With these addressed, the work merits acceptance at a top venue.
