# Editorial Report: BLINCS_NEXTGEN_WHITEBOX

---

## 1. Spec Synchronization Findings

**S1-A (Stale 0x67 term: "WOTS⁺" in §3.2).** Section 3.2 item 3 writes "r-step $\mathrm{WOTS}^+$ inversion stays $\le 3q/2^{120}$." S1 replaces WOTS+ with WOTS-MT CNS. Even as a defense-in-depth hypothetical, using the retired term without flagging it invites confusion. Rewrite as "r-step chain inversion (whether WOTS+ checksum or WOTS-MT constant-sum)" or simply "r-step WOTS-MT chain inversion."

**S1-B (Missing "3-call" terminology for H_msg).** The spec (cb7fa7a, comment #7594517085) names the kept design "3-call H_msg with H_MSG_FIN." The paper consistently calls the *alternative* "2-call H_msg" but never names the kept design "3-call." Table 5 row says "Keep H_MSG_FIN" with "+1 comp." Add "3-call" once at first definition (§2) so readers can match spec language.

**S1-C (No other stale leakage detected.)** VK = 48 B (P₃₂ ∥ root₁₆), QuadFold (4-ary, 560 Verify), 57-bit t < 2⁵⁷ inside the 2⁵⁸ seek envelope, WOTS-MT CNS with 0 B tables, indivisible 64 B seed, hedged signing with fail-closed abort, p99 = mean, single-threaded Crash-Only, ≥128-bit at 10⁹ / ≥64-bit at 10¹¹—all match the latest spec and #115 locks. No BinFold/64 B VK/WOTS+ checksum/context-string/deterministic-mode residue found elsewhere.

---

## 2. Scientific Accuracy Findings

**SA-1 (Slide pair count — correct).** Expected 1-round slide pairs = $2^{57} \cdot 2^{-455} = 2^{-398}$ (and $2^{58} \cdot 2^{-454} = 2^{-396}$ across full envelope). The constrained-bit count (199 public + 256 secret = 455) and resulting probability per address ($2^{-455}$) are consistent.

**SA-2 (Cuccaro "4-T elbows" — needs citation).** The 252 T-gate figure assumes measurement-based Toffoli uncomputation at 4 T per Toffoli (vs. standard 7-T decomposition yielding 441). This is valid (Gidney 2018's temporary-AND technique), but "4-T elbows" is nonstandard jargon. Either cite Gidney18 inline here or write "4 T-gates per Toffoli via measurement-based uncomputation [Gidney18]."

**SA-3 (Grover G-cost and wall-clock — spot-checked, consistent).** At MAXDEPTH = 2⁴⁰ with Gidney adder on C₁: r = ⌊2⁴⁰/4354⌋ ≈ 2²⁷·⁹¹, W = ⌈ln 2 · 2¹²⁸/(2·2²⁷·⁹¹+1)²⌉ ≈ 2⁶⁹·⁶⁵, G-cost = 2⁶⁹·⁶⁵ · 2²⁷·⁹¹ · 2¹⁵·⁹⁴ ≈ 2¹¹³·⁵. Serial wall-clock at MAXDEPTH = ∞ yields ~4.9 × 10¹⁰ years under the stated surface-code model, consistent with the age-of-universe comparison.

**SA-4 (QROM composition — structurally sound with one caveat).** The claim that the straight-line, zero-rewinding SM reduction "composes syntactically with quantum query bounds" is the paper's central QROM argument. The logic is sound for the PRF, SM-PRE, SM-oPRE, SM-TCR, and μ-ITSR terms (all either secret-key PRF distinguishing or public-salt search, covered by HRS16/Zhandry12). The explicit carve-out of SM-UD as a retained single-call assumption (item 3) is honest. However, the sentence "matching the history-free online lifting structure of [HRS16]" should state the specific theorem/lemma number being invoked, since HRS16 covers several distinct settings.

**SA-5 (Non-uniform bound).** $O(UST/2^{256})$ from CDGS18 applied with 256-bit per-user salt $P_u$: at $U = 10^{15}, S = T = 2^{80}$, the product $UST/2^{256} \approx 2^{49.8+80+80-256} = 2^{-46.2}$. Correct.

**SA-6 (Bonferroni threshold and DL statistics).** M = 37,632 tests at family-wise α = 0.01 gives $z_{\text{crit}} = \Phi^{-1}(1 - 0.01/(2 \cdot 37632)) \approx 5.56$. The reported 5.562 is consistent. The claimed "no significant deviation above $z_{\text{crit}}$ at HR ≥ 4" with max z = 3.84−4.27 is well below threshold.

### Verdict on Zooko's PRF_S question (b=0, m=0, t < 2⁵⁷)

**Recommend keeping b=0, m=0, t < 2⁵⁷ unchanged.** The evidence is unambiguous across five independent metrics:

1. **w\*\_R0 = 37** — the steepest Round-0 differential of any S1 call shape, +12 bits above C₁'s 25. Adding even one constant byte in m would introduce message-word asymmetry across rounds, moving the counter-only shape toward the C₁/BinFold regime and likely *lowering* this bound.
2. **Slide E = 2⁻³⁹⁸** — astronomically below any concern threshold; the identical-round structure R⁷ is a theoretical surface, not a practical vulnerability.
3. **RX ≥ 60 bits** mismatch from public constants alone, before the 256 secret key bits.
4. **No Bonferroni DL bias at HR = 3..14** (the faint 6.83σ at HR = 3 on Δt\_lo = 1 is below the corrected threshold and vanishes by HR = 4).
5. **CBDP saturates at HR = 2**, leaving 12 half-rounds undisturbed — the best margin of any call shape.

Injecting a constant byte or placing P in m would add complexity for zero demonstrated benefit: every metric already shows the counter-only shape as the *most resistant* call shape in the entire S1 suite. The security concern (identical R⁷) is fully addressed by the 455 constrained state bits and the resulting 2⁻³⁹⁸ slide expectation. No change warranted.

---

## 3. Clarity, Structure & Narrative Improvements

**C-1 (Abstract: too dense for entry).** At ~380 words the abstract packs every result, every study name, and every numerical bound into a single paragraph. A newcomer encounters "CBDP with drat-trim UNSAT certificates," "Sun–Wang–Wang bit-based division property," "1,000-key Z3 Xu et al. carry-coupling audits," and "CSA+CLA" before learning what problem the paper solves. **Action:** Cut the abstract to ≤220 words: one sentence on the design and its governing constraints, one on the white-box methodology, one headline result per major section (catastrophic catalog → Threadripper studies → CRQC → whole-system), and the main recommendation. Move study identifiers and exact numbers to the introduction.

**C-2 (§3 combines three unrelated topics).** Standard-model tree-PRF decomposition, 4-assumption QROM composition, and 48-byte VK security are distinct contributions sharing one section number. Each has its own theorem/proposition structure. **Action:** Split into §3 (Tree-PRF), §4 (QROM Composition), §5 (VK Security), renumbering downstream.

**C-3 (Table 2 — the catastrophic-failure catalog — is nearly unreadable at scriptsize in a longtable).** Impact-analysis cells run 4–6 lines of dense inline bold/italic markup. A systems engineer scanning for "which attacks matter" cannot extract the answer without reading every cell. **Action:** Add a one-page executive summary figure or ranked list (top 5 red-line classes by blast radius) *before* the full table. Consider moving the table to an appendix.

**C-4 (Jargon without introduction).** "CBDP" (first use: abstract), "half-round (HR)" (first real definition: mid-§2, after appearing in Table 1), "CNS unranking" (§1, §7), "4-T elbows" (§6), "wave-major layout" (mentioned in #115 context but absent from paper body despite being listed in scope). **Action:** Define each at first use or in a notation table.

**C-5 (Passive voice and nominalization clusters).** Examples: "Because BLAKE3's chaining-value feedforward $s_{8..15} \oplus h_{0..7}$ sits strictly in bytes 32..63 (which BLINCS discards everywhere), $h$ never XORs directly into $y_{0..7}$" — the subject chain (feedforward → sits → discards → XORs) requires three re-readings. "Mapping Coretti–Dodis–Guo–Steinberger's salted-oracle theorem directly onto BLINCS" begins §3.3's second bullet with a 40-word participial phrase before the main verb. **Action:** Lead with the claim, then cite the mechanism.

**C-6 (Repetition across §1 / §4 takeaways / §7 / §8).** The "+22.5% R1CS" and "+9.6% Sign" figures for BinFold vs. QuadFold appear verbatim in §1, §2 (Table 1 caption), §5 (decision matrix), §7, and §8. The H_MSG_FIN "+0.18%" cost appears four times. **Action:** State each fact definitively once (§5 decision matrix) and cross-reference elsewhere.

**C-7 (Banned-word and banned-term audit: CLEAN).** No instance of the t-r-u-s-t word, Signet, CompactSignet, Servil Software Factory, no-SIMD, Bonsai, BUFF, DEO, CEO, EO, NR, MBS, non-repudiation, exclusive ownership, or "deterministic signing mode" found.

---

## 4. Overall Editorial Assessment — Top 5 Highest-Leverage Changes

| Priority | Change | Impact |
|----------|--------|--------|
| **1** | **Halve the abstract; lead with the problem and the answer.** | The paper's single biggest accessibility barrier. Every reader hits the abstract first; a 380-word wall of acronyms and numbers loses the newcomer and annoys the expert. |
| **2** | **Fix the stale "WOTS⁺" in §3.2 and add "3-call" H_msg terminology.** | The only spec-synchronization errors found. Small fixes, high traceability cost if missed. |
| **3** | **Split §3 into three sections and add an executive-summary figure before the catastrophic-failure longtable.** | The two densest structural bottlenecks. §3 conflates three contributions; Table 2 buries critical findings in 18 rows of scriptsize prose. A ranked red-line summary and cleaner section boundaries let each of the three target readers find their entry point. |
| **4** | **Define CBDP, HR, CNS, and "4-T elbows" at first use; cite Gidney18 for the 4-T Toffoli.** | Removes the four worst jargon barriers. The ZK/systems engineer and the newcomer cryptographer each hit at least two of these. |
| **5** | **Deduplicate the +22.5% / +9.6% / +0.18% figures across sections.** | Cuts ~300 words of pure repetition and sharpens the narrative arc: build evidence (§5 studies) → synthesize decision (§5 matrix) → apply system cost (§7) → conclude (§8). Each section then earns its place. |

**Bottom line:** The scientific content is strong—numerical claims check out, the QROM composition argument is sound, the Threadripper evidence is well-structured, and the CRQC analysis is carefully scoped. The paper's main weakness is presentation density: an expert who already knows the design can follow it; anyone else faces a wall. The five changes above would bring it to publication grade.
