# Track B Zero-Context Cold-Reader Editorial Review

## 1. Motivating Narrative

**The core thesis is strong and clear:** black-box reductions are blind to internal ARX structure; white-box analysis found real weaknesses; those were hardened. This lands well.

**However, the narrative suffers from severe front-loading and repetition.** The abstract alone is ~400 words of dense technical detail. The same 64-byte XOF finding (the "$289.34\sigma$" distinguisher, the "$2^{83.43}$" PNB attack, the "0% verification cost" fix) is stated **verbatim or near-verbatim at least 6 times**: abstract, intro bullet 1, §4 Class 3a, §5.4, §5.6, and §7 conclusion item 1. By the third repetition, the narrative impact is diluted rather than reinforced.

**Actionable:** Cut the abstract to ≤200 words (a venue like CRYPTO enforces this anyway). Move operational details to the body. State each key result **once** with full numbers, then back-reference.

**Consistency concern:** The weaknesses are called "substantial" throughout, which is appropriate for the 64-byte XOF issue. But the H_MSG_FIN finding (recovering "a full half-round" for +0.18% cost) and the TriFold dominance are design-optimization insights, not "substantial cryptanalytic weaknesses." Grouping all five items under one dramatic umbrella slightly oversells. Consider distinguishing "critical hardening" (item 1) from "design-trade-off validation" (items 2–4).

## 2. Insider Salience Bias & Self-Containedness

| Issue | Location |
|-------|----------|
| **"rev. `2026-12-10-r2`"** appears ~15 times with no explanation of what changed between revisions or what `r1` was. A cold reader has no context for version semantics. | Throughout |
| **"Ironwood proof backend"** — undefined. What is Ironwood? No citation. | §1, §5.6, §7 |
| **"CNS bit-slicing $(57,35,24,12)$"** — CNS (Combinatorial Number System) is defined once in §2 but the bit-slice tuple is never explained. | §5.4, §7 |
| **"crash-only contract"** — jargon from systems engineering, unexplained. | §7 |
| **"normative cache checks C1, C2, C3"** — references internal spec sections with no self-contained definition. | §7 |
| **"$\mathrm{cut}=4-v[c]$"** — the variable $v[c]$ and "cut" are introduced without definition. | §2 |
| **"Quad~15 at fixed $t_{\mathrm{lo}}[3:0]=\mathtt{0xF}$"** — assumes reader knows quad indexing. | §5.4 |
| **"VerifyCore"** — internal function name, not introduced. | §7 |

## 3. Structure, Clarity & Prose

- **Abstract is unparseable in one pass.** The single sentence beginning "First, we map..." runs ~90 words with nested parentheticals. Break it.
- **Table 1** is excellent but the caption is 4 lines of dense qualifications. Shorten; move conditions to footnotes.
- **Table 4 (catalog):** Very useful but the "Tier" column mixes multiple tiers per row (e.g., "T0/T1/T5") making scanning difficult. Consider splitting into separate baseline/escalation columns.
- **§5.4 mixes slide analysis with PNB.** The dual `\label{sec:study_slide}\label{sec:study_quadxof}` on one subsection confirms these should be split—slide/RX is a separate concern from the 64-byte XOF PNB attack.
- **Proposition 1 (Tree-PRF):** Well-stated but the proof sketch's last sentence ("recovering the identical bound with $U$ keys instead of $Q_s$") is confusing—identical to what?
- **§6 (CRQC):** The paragraph "Scoped primitive comparison..." buries the key FORS overrun result. Give it its own labeled paragraph.
- **Missing forward reference:** §2's "Section 5.4 quantifies the rejected 64-byte quad XOF alternative" should be §5.4, which it is—fine—but cold readers hitting "§5.4" in §2 don't yet know the section structure.

**Minor prose:**
- "kills backward PNB" — informal for a venue paper.
- "entering the ChaCha Probabilistic Neutral Bits key-recovery model" — PNB is a technique, not a "model."
- Dozens of parenthetical asides inside already-parenthetical enumerations make sentences hard to parse.

## Overall Verdict

**MINOR POLISH → borderline REVISE.** The technical content is impressive and the central thesis genuinely compelling. But the paper reads as an exhaustive internal technical report rather than a focused conference submission. The key action items:

1. **Halve the abstract; eliminate 4 of 6 redundant restatements of the main results.**
2. **Define all insider terms (Ironwood, CNS bit-slices, crash-only, VerifyCore, revision history) or remove them.**
3. **Split §5.4 into slide/RX and PNB subsections.**
4. **Tighten prose: break multi-clause sentences, reduce parenthetical nesting.**

With these changes: **READY**.
