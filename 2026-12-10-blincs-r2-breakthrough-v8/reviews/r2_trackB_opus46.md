**VERDICT: MINOR POLISH**

## (1) Motivating Narrative

The central narrative comes through clearly and consistently. It appears in the abstract, the "Why strong black-box security architectures are not enough" paragraph, the §5.5 synthesis, and the conclusion—each time sharpened appropriately for context. It is **not diluted or contradicted**. However, it is slightly **over-repeated**: the near-identical italicized sentence appears verbatim in §1 and §8, and paraphrased versions appear in the abstract and §5.5. One instance could be trimmed (e.g., the conclusion could reference rather than re-state).

## (2) Self-Containedness for Cold Reader

| Term | Defined? | Issue |
|------|----------|-------|
| rev. 2026-12-10-r2 | ✅ Footnote in §1 + abstract | Clear |
| Ironwood | ⚠️ Parenthetical in §1 only: "a zero-knowledge proof backend verifying short digests in 64-bit packed words" | Adequate but borderline—no citation |
| CNS bit-slices | ✅ §2 explains CNS unranking and widths (57,35,24,12) | OK |
| cut=4−v[c] | ✅ §2 explains signing/verification steps | OK |
| Quad 15 | ⚠️ Introduced in §5.5 without prior definition; "chains 60..63, counter nibble" is enough context but the significance of "Quad 15" as a term isn't set up | Minor |
| VerifyCore | ⚠️ Mentioned once in §7 parenthetically with no prior introduction | Needs 1 sentence of definition |
| C1–C3 (cache checks) | ⚠️ Introduced in §7 as "three self-contained integrity checks" with labels but very compressed | Borderline OK |
| crash-only | ⚠️ Brief parenthetical definition in §7 | Adequate |
| DW-cost | ✅ Defined in Eq. (2) | OK |
| "end-to-end verified" | Not used as a term in the paper | N/A (non-issue) |

## (3) Structure & Prose

- **Abstract**: Dense but punchy. Could lose ~2 lines for a top venue; the parenthetical numbers make it read like a results table rather than a narrative hook.
- **§5.4/§5.5 split**: Clean. §5.4 is the slide/RX analysis; §5.5 is the PNB/64-byte XOF study. No bleed.
- **Prose quality**: Publication-ready with minor exceptions: a few sentences exceed 60 words; some table captions are paragraph-length; the abstract's final sentence is 95+ words.
- **Minor issues**: (i) "Quad 15" and "VerifyCore" need brief cold-reader definitions; (ii) Ironwood deserves a citation or URL; (iii) one duplicated narrative sentence between §1 and §8 should be pruned.
