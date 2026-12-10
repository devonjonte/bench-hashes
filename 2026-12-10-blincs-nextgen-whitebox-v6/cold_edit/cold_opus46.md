## 1. INSIDER SALIENCE BIAS / LEAKED DRAFTING HISTORY

**Title:**
- "Next-Generation" — meaningless to an outsider. Next-generation relative to what? No prior generation is published.
- The title is 4 lines long and reads like a commit message.

**Throughout (pervasive):**
- **"S1"** / **"working architecture S1"** — an internal codename for a design iteration. Appears ~40 times. No reader knows what "S1" means or why it's called that.
- **"V6-1" through "V6-5"** — internal study numbering (why "V6"?). "Study V6-2", "Exp V6-A/B/C" — these are lab-notebook labels leaked verbatim.
- **`blincs-paper#115`** / **`#115`** — a GitHub issue number. Appears at least 5 times ("Item 7", "Item 3", "Item 8", "Items 3 & 8"). Meaningless to any external reader.
- **"Anti-requirement #10"**, **"anti-requirement #5"** — numbered items from an unpublished internal catalog.
- **"Zooko's locked spec conventions"** (§7) — names an individual's editorial authority as a design justification.
- **"Non-Requirements and Anti-Requirements Catalog"** / **"locked Non-Requirements"** — references an unpublished internal document repeatedly, as if the reader has it.
- **"`devonjonte/bench-hashes`"** / **"`x86-workhorse`"** / **"`exp_v6_sweeps.c`"** — internal repo paths, server hostnames, filenames.
- **"Companion to the SLINCS Design & Motivation (Anti-Requirements Catalog, Issue #115)"** in the author line — the subtitle references an unpublished document by issue number.
- **"we reviewed... and decline any change"** (§5.4) — committee-minutes prose. A paper argues; it doesn't minute a committee decision.
- **"retained H_MSG_FIN"** — "retained" implies a drafting history where dropping it was considered. An outsider doesn't know it was ever at risk. Same for "kept" in the table.
- **"KEEP!"** in Table 5 — lab-notebook annotation.
- **"ready to fold in once the final S1 spec lands"** (§8) — reveals the paper is ahead of a spec that doesn't exist yet.
- **"hash-smash" with submission hash `fc71154c`** [37] — appears to reference an unpublished/internal benchmark.
- **"Ironwood 64-bit packed R1CS"** — "Ironwood" appears ~8 times with zero definition. Is it hardware? A proof system? A product? A codename?

## 2. STRUCTURAL, CLARITY & NARRATIVE FLAWS

**No problem statement or motivation for a cold reader.** §1 opens with "The clean-slate next-generation SLINCS/BLINCS documentation suite cleanly separates..." — this is project management, not a research introduction. A cryptographer picking this up has no idea what BLINCS *is*, what problem it solves, or why they should care, until deep into the paper.

**Undefined core terms on first use:**
- BLINCS, SLINCS — never defined (acronyms? what do they stand for?).
- WOTS-MT, FORS, CNS — used freely without introduction.
- "Ironwood" — no definition anywhere.
- "Cortex-M33 cutoffs" — cutoffs of what?
- "QuadFold", "BinFold", "TriFold" — appear to be novel but are introduced only by example in a table.

**The abstract is impenetrable.** It is a single 250-word paragraph packed with ~30 undefined symbols, internal labels (S1, V6, H_MSG_FIN), and conclusions that require the full paper to parse. No outsider survives it.

**Buried punchline.** The paper's actual contributions — 5 concrete findings listed in §8 — should be in the introduction. Instead, the introduction is a document-architecture description.

**Table overload.** Tables 1, 2, 3, 4, 5 are dense, tiny-font, full-width, and demand context from unpublished documents. Table 2 (the catalog) is a 2-page longtable with ~18 rows of dense abbreviations and internal tier codes (T0–T5) that the reader must memorize from a tiny legend.

**§5 subsection numbering vs. study numbering mismatch.** §5.1 = "Study V6-1", §5.2 = "Study V6-2", §5.3 = "Studies V6-3 & V6-4", §5.4 = "Study V6-5". Why are there 5 studies in 4 subsections? Why "V6"?

**Prose style problems:**
- Sentences routinely exceed 60 words with nested parentheticals.
- Excessive parenthetical data dumps inline, e.g., "($\max|c|=2.09\times 10^{-4}$)" buried mid-sentence.
- "Design verdict on PRF_S: We reviewed adding... and decline any change" — reads as meeting minutes.
- The roadmap paragraph in §1 lists sections by number *and* content, duplicating the table of contents.

**§3.2 "Assumption-Based Textbook QROM Composition (#115 Item 7)"** — the section title contains a GitHub issue reference.

**The "catastrophic failure" framing (§4)** is unusual and potentially confusing. It's really a "what-if" security analysis under hypothetical primitive breaks, but "catastrophic failure stress test" sounds like the authors found failures.

## 3. CONCRETE REWRITE PLAN

### Purge/rename insider artifacts:

| Artifact | Action |
|---|---|
| "Next-Generation" (title, ~20 uses) | Delete. Just name the scheme. |
| "S1" (~40 uses) | Replace with a self-contained name or just describe the parameter set. |
| "V6-1" through "V6-5", "Exp V6-A/B/C" | Rename to "Study 1–5", "Experiment A–C" or descriptive names. |
| `blincs-paper#115`, `#115`, "Item 3/7/8" | Remove all GitHub issue references. Cite the companion document by title if published; otherwise delete. |
| "Anti-requirement #5/#10", "locked Non-Requirements" | Either publish the catalog and cite it, or restate the relevant constraints inline without the internal numbering system. |
| "Zooko's locked spec conventions" | Delete the name; state the convention. |
| `devonjonte/bench-hashes`, `x86-workhorse`, `exp_v6_sweeps.c` | Move to a "Reproducibility" appendix or supplementary material link; remove server hostnames entirely. |
| "retained"/"kept" (H_MSG_FIN) | Rewrite as "included" or just describe the design without implying a deletion was considered. |
| "KEEP!" in Table 5 | Delete. |
| "Ironwood" | Define on first use or remove if it cannot be cited. |
| "hash-smash" [37] with commit hash | Cite properly or remove if unpublished. |
| "ready to fold in once the final S1 spec lands" | Rewrite as future work without revealing the spec doesn't exist. |
| Subtitle referencing "Issue #115" | Delete entirely. |
| "we reviewed and decline" | Rewrite as an argument for the chosen design. |

### Highest-impact structural rewrites:

1. **Write a real introduction.** Para 1: what is BLINCS (a hash-based signature scheme instantiating X with BLAKE3). Para 2: why it matters (post-quantum, BLAKE3 performance, embedded/ZK targets). Para 3: what this paper contributes (the 5 findings from current §8, up front). Para 4: how the paper is organized.

2. **Write a real abstract.** Three sentences of context, three sentences of contributions, one sentence of headline numbers. Kill all undefined symbols.

3. **Define every term on first use.** BLINCS, SLINCS, WOTS-MT, FORS, CNS, Ironwood, QuadFold/BinFold/TriFold, half-round convention — all need plain-language definitions before first use.

4. **Split or simplify Table 2 (catalog).** The 18-row longtable is unreadable. Extract the 3 red-line classes into a focused table; relegate the 15 immune/non-forging classes to an appendix.

5. **Restructure §5 around questions, not lab-notebook studies.** Instead of "Study V6-1: CBDP...", write "§5.1: Does QuadFold weaken division-property bounds?" Lead with the question and finding; put methodology second.

6. **Move the decision matrix (Table 5) and verdicts to a dedicated "Design Decisions" section** rather than burying them in §5.4 alongside a slide-attack audit.

7. **Trim §1's scope-boundary paragraph** (currently 200+ words of anti-requirements). Most of these constraints belong in a design-rationale section, not the introduction.
