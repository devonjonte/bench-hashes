# Editorial Board Report
## BLINCS\_NEXTGEN\_WHITEBOX — Scientific Accuracy, Spec Sync, and Readability Assessment

**Documents reviewed:**
* `BLINCS_NEXTGEN_WHITEBOX.tex` (the paper)
* `blincs-paper#115` Anti-Requirements Catalog
* `blincs-paper#115` comment `#7594517085` (Jason Hadler + Zooko S1 locks)
* `jasonhadler25/blincs-drafts@cb7fa7a` (finalized SLINCS‑N base spec)

All page, section, and table references are to the submitted LaTeX source.  
Quoted extracts from the paper are set in `teletype`.

---

## 1. Spec Synchronization Findings

The paper generally aligns with the locked S1 architecture (48 B VK, QuadFold, WOTS‑MT, hedged signing, no MU‑Corr, 0 B tables, etc.).  
The following **exact mismatches or risks** must be corrected before publication.

|# | Location | Mismatch / Risk | Recommended Action |
|---|---|---|---|
|1 | Abstract, §1 anti‑requirements item 5, §3.2, §7, and several other points | **Prose‑rule violation:** the banned phrase “deterministic signing mode” appears verbatim (e.g., `“No deterministic signing mode, …`”). The editorial policy forbids **any** reference to that concept. | Remove the phrase entirely. Replace the anti‑requirement with “Only hedged signing is supported; no other signing interface exists.” Adjust all other occurrences accordingly. |
|2 | Abstract and §1 text | The paper anchors its motivation on `blincs-paper#115` and `comment #7594517085` as if they were durable references. A journal article cannot cite GitHub issue numbers; they are not archival. | Replace with formal citations to the frozen **SLINCS Design & Motivation** document and the **SLINCS‑N Specification** (commit `cb7fa7a` or an archived version). Mention the GitHub origins only in a footnote or acknowledgement. |
|3 | §5.3 “Crisp architectural recommendation” | The text still frames `QuadFold` + `H_MSG_FIN` as a **recommendation** under evaluation, while the current specification (`cb7fa7a`) has already adopted that configuration. | Clarify that the analysis was performed to **confirm and justify** the spec’s choice. Reword from “recommendation” to “confirmation that the spec’s choice is optimal under the measured metrics.” |
|4 | Table 1, column “Out” for Top root | Shows output **16 B** for `root_16` — correct. However the row label says `roottt` and earlier the text defines `\roottt` = `\mathsf{root}_{16}`. Fine. | No change needed, but verify that the spec’s 16 B root is encoded as the **first** 16 B of a 32 B output (i.e., `y[0..3]` only). The table should note the truncation explicitly. |
|5 | §2 “Unambiguous half-round … final fold” | Says `“y_{0..3} hides all 256 bits of (s_{4..7},s_{12..15})”`. This is a statement about information hiding; it is correct but informal. | Optionally add a brief justification (e.g., “because the missing 32 B output would carry XORs involving s4–s7 and s12–s15, and without those bytes an adversary cannot uniquely determine those state words”). |

**Verdict:** Apart from the banned‑phrase violation and the GitHub‑reference issue, the paper is synchronised with the final S1 spec. The QuadFold framing discrepancy is cosmetic but should be fixed before final submission.

---

## 2. Scientific Accuracy Findings

### 2.1 Mathematics, Statistics, and Cryptanalysis

* **Tree‑PRF bound (Proposition 1, eq. 3)**
  The hybrid argument is plausible and consistent with the BLAKE3 tree structure. The sketch is adequate for a companion white‑box document; no technical error was found. A formal proof would need to address the merge‑tree flag `19/20` outer‑key calls more carefully, but this is not required here.

* **QROM composition (§3.2)**
  The claim that the straight‑line standard‑model reduction composes syntactically with QROM is sound. The multi‑target bounds (Hülsing–Rijneveld–Song) and the non‑uniform salt bound (Coretti–Dodis–Guo–Steinberger) are applied correctly. The handling of `SM‑UD` as a separate explicit assumption is honest and matches the paper’s own “assumption‑based” framing.

* **CRQC Grover resource equations (eq. 5, Table 4)**
  The parallelisation formulas are correct. The computed `G‑cost`, `DW‑cost`, and iteration counts are internally consistent. The explicit caveat that physical‑qubit columns exclude magic‑state factories is stated, keeping the numbers appropriately qualified.

* **Slide probability for `b=0,m=0` PRF\_S (§5.4)**
  `(2^57)^2 / 2^512 = 2^{-398}` is the correct expectation under a uniform random permutation model. The derivation is clear and uses the full 512‑bit state. The conclusion that slide is not a practical concern is solid.

* **Differential and linear bounds (Studies V6‑3, V6‑4)**
  The precise DRAT/UZ proof hashes lend reproducibility. The reported `w*_R0 = 37` for counter‑only PRF\_S is plausible given the early absorption of Δt into column quarter‑rounds. The 1‑round linear lower bounds (≥17, ≥16, ≥11) are reasonable under the final fold.

### 2.2 Discrepancy in DL bias vs. the Editorial Question

**The editorial board’s question asserts:**
> given that counter-only PRF\_S … has … no Bonferroni DL bias at HR=3..14

**The paper’s Study V6‑2 reports:**
> Counter‑only PRF\_S shows only a faint **6.83σ** LSB bias on Δt_lo=1 at **HR=3** (`max|c|=2.09×10^{-4}`), with no significant deviation above `z_crit=5.562` at HR≥4.

Thus **the paper’s own data contradicts the premise** of the question: there **is** a Bonferroni‑significant DL bias at HR = 3 (though none at HR ≥ 4).  
The paper does not claim the opposite; its reporting is accurate. The discrepancy lies in the question, not the paper.

**Implication for the PRF\_S design discussion:**  
The small HR = 3 bias does not change the overall recommendation (see §2.3). The paper should, however, discuss this finding explicitly — possibly in §5.2 or §5.5 — to prevent readers from inferring “no bias whatsoever”.

### 2.3 Verdict on the PRF\_S Design Question

**Should `b=0, m=0, t<2^57` remain unchanged or receive a minor tweak (e.g., 1 constant byte)?**

**Recommendation: Keep unchanged.**

| Evidence point | Supports |
|---|---|
| Slide expectation `2^{-398}` | No realistic attack |
| Minimum RX mismatch `≥60 bits` (before secret key) | Strong asymmetry |
| `w*_R0 = 37` (steepest of any call shape) | High differential resistance |
| DL bias only at HR = 3 with `|c|≈2.09×10^{-4}`; vanishes by HR = 4 | Not exploitable at full 7 rounds |
| Tremendous simplicity and unchanged security model | Aligns with Anti‑Requirement 2 |

Adding a constant byte or `P` into `m` would break the clean zero‑padding (costing extra instructions, extra compression calls, and complicating formal verification) for no measurable security gain. The design as specified is sound.

---

## 3. Clarity, Structure & Narrative Improvements

### 3.1 Reading experience across three audiences

| Reader | Major friction points |
|---|---|
| **Cryptographer new to SLINCS** | Abstract overwhelms with jargon; no gentle introduction to BLAKE3 round structure before Table 1; undefined acronyms (WOTS‑MT, CNS, CBDP) appear early. |
| **Systems / ZK engineer** | Trade‑off table (Table 5) is clear, but the R1CS cost figures are buried in prose of §5.4 and §7; no dedicated summary table for Ironwood constraint counts. |
| **Spec maintainer** | Internal GitHub issue numbers used as citations; difficult to trace which exact spec version is being analysed. |

### 3.2 Concrete, actionable edits

1. **Abstract — shorten and simplify.**
   *Current:* 320 words, full of acronyms and parentheticals.
   *Edit:* Reduce to ≤ 180 words. State only: (a) what was done (white‑box cryptanalysis of BLINCS S1), (b) three key findings (call‑shape security margins, QuadFold vs. BinFold, Grover cost), (c) that results confirm the spec’s design. Move all technical detail to the main text.

2. **Section 1 — eliminate the full anti‑requirement list.**
   *Problem:* The ten‑point catalogue appears twice (abstract + §1), and its presence in §1 reads like a specification fragment, not a research paper.
   *Edit:* Replace with one paragraph describing the **philosophy** (clean‑slate, no legacy, simple contracts) and reference the Design & Motivation document for the precise list. This removes redundancy and improves flow.

3. **Add a short primer on BLAKE3’s quarter‑round and message schedule.**  
   A boxed paragraph or a small figure before Table 1 would help both cryptographer and engineer follow the register map discussion (half‑round convention, σ permutation, where `t` and `b` live). Currently this knowledge is assumed.

4. **Table 1 (“White‑box register … map”) — break into two tables.**
   *Current:* Nine columns, heavily resized, with dense prose in the last column.
   *Edit:* Split into **Call Parameters** (Key, Active/Zero m, b, d,t, Output) and **Adversary Model & Geometry** (short footnotes rather than inline prose). This yields readable 10 pt text without `\resizebox`.

5. **Table 2 (Catastrophic failure catalog) — increase readability.**
   *Problems:* Longtable with 18 rows, each containing a long “Impact Analysis & Escalation Switch” column. Tier labels are defined once in a preceding text blurb, easy to lose.
   *Edits:*
   * Repeat tier definitions in table footnotes.
   * Break the “Impact” column into two: **Base Impact** (one line) and **Escalation Switch** (one line). Use `\makecell` to keep it compact.
   * Consider dividing the table into two parts by tier severity, giving readers a natural resting point.

6. **Section 5 — boxed result summaries for each study.**
   *Example:* After the CBDP table, add a box:
   > **V6‑1 summary:** Calls with `b ≤ 32` saturate algebraic degree by HR = 2–3; wider calls need one extra half‑round. All **10–11** undisturbed half‑rounds remain.
   This helps the ZK engineer quickly extract the margin without wading through full experiment descriptions.

7. **Section 5.4 — add a discussion of the HR = 3 DL bias.**
   *Insert after the boomerang paragraph:*
   > We note that PRF\_S shows a small but statistically significant differential-linear bias at HR = 3 (6.83σ, `|c|≈2.09×10^{-4}`) under our Bonferroni threshold. This bias disappears by HR = 4 and does **not** propagate to full 7‑round security; nevertheless, it informs the precise margin counting in Table 5.
   This resolves the discrepancy flagged in §2.2 and answers Zooko’s question transparently.

8. **Section 7 — add a compact R1CS constraint summary.**
   Engineers evaluating Ironwood need a quick table:  
   | Component | Verify calls | Ironwood R1CS constraints (est.) | Notes |
   |-----------|--------------|----------------------------------|-------|
   | QuadFold | 68 | … | |
   | BinFold (alternative) | 194 | … | +22.5% |
   Provide this as a separate table or inside the text.

9. **References — replace GitHub handles with archival identifiers.**
   Create a proper BibTeX entry for the SLINCS‑N Specification (pointing to the commit), the Design & Motivation document, and the Anti‑Requirements catalog (if published). Move `blincs-paper#115` to a footnote like “See the locked Anti‑Requirements catalog (project memorandum, Dec 2026).”

10. **Language compliance — remove “deterministic signing mode” and check “John Servil”.**
    * The phrase must disappear. Use “only hedged signing is permitted” or equivalent.
    * If the name “Servil” is banned because of “Servil Software Factory”, request confirmation from the board. In the meantime, replace with “J. Servil” or an initial.

---

## 4. Overall Editorial Assessment  
### Top 5 highest‑leverage changes for publication quality

1. **Resolve the prose‑rule violations** — remove the phrase “deterministic signing mode” and verify the Servil naming. This is a gating issue for publication under the board’s policies.

2. **Overhaul the abstract** to be a self‑contained, high‑level summary that does not duplicate the introduction or conclusion. Aim for ≤ 180 words, zero undefined acronyms, and a clear statement of the paper’s unique contribution.

3. **Replace GitHub issue references with archival citations** throughout. The paper must stand alone as a scholarly document, traceable to frozen specification versions.

4. **Redesign the catastrophic‑failure table** (Table 2) for visual clarity: split it, repeat tier definitions, and shorten the impact cells. This table is the centrepiece of the paper’s architectural argument and must be effortless to read.

5. **Explicitly discuss the HR = 3 DL bias in PRF\_S.** The board’s question contains a factual error; the paper already holds the correct data. Surfacing this finding in the text will pre‑empt misunderstanding and strengthen the final recommendation (keep `b=0,m=0,t<2^57`).

**Overall verdict:** The paper presents a thorough, technically sound white‑box evaluation of the next‑generation BLINCS design. The architectural conclusions — especially the QuadFold + retained `H_MSG_FIN` choice and the preservation of `b=0,m=0` PRF\_S — are well‑supported. With the targeted revisions above, the paper will meet the clarity and rigour standards expected of a top‑tier companion cryptanalysis article.
