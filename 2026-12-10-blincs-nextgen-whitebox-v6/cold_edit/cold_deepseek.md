**From: Editor-in-Chief, *Journal of Cryptology***
**Regarding: Manuscript “Next-Generation BLINCS (SLINCS-128[BLAKE3f,BLAKE3])…”**
**Decision: Reject in present form — major rewrite required.**

This manuscript reads not as a self-contained scientific publication but as an internal project memorandum intended for a handful of readers who have followed every private draft, GitHub comment, and design meeting of a specific lab.  A reader who holds **only** this paper—as every journal reviewer and subscriber would—is repeatedly locked out by unexplained insider language, references to inaccessible companion documents, and a narrative that assumes intimate familiarity with the authors’ internal decision history.  The cryptographic content may be substantial, but in its current state the manuscript fails the most basic requirement of a scholarly article: it cannot be understood and evaluated by its audience.

I have read every word, and below I identify the leaks, structural breakdowns, and exact phrases that must be repaired.  At the end I provide a concrete, ordered rewrite plan that, if executed, would transform the work into a publishable paper.

---

## 1. INSIDER SALIENCE BIAS / LEAKED DRAFTING HISTORY

The manuscript is saturated with artifacts that only make sense to someone who has followed the project’s internal discussions.  Selected examples (this list is illustrative, not exhaustive):

| Exact quote / location | Why it reveals insider drafting |
|---|---|
| **Title:** “Next-Generation BLINCS” | Implies a prior, unpublished generation.  The journal reader does not know what “BLINCS” is, let alone what makes this one “next-generation.” |
| **Subtitle / small text below author:** “Companion to the *SLINCS Design & Motivation* (Anti-Requirements Catalog, Issue~#115), *SLINCS-N Specification*, and *SLINCS-N Falsifiable Security Reductions*” | Direct references to internal issue-tracking numbers (`#115`), an unpublished “catalog,” and other manuscripts the reader cannot obtain.  A paper must stand alone; it cannot be a “companion” to three invisible documents. |
| **Abstract:** “working architecture S1” | “S1” is an internal code name with no meaning outside the group. |
| **Abstract:** “designed clean-slate under the locked Non-Requirements and Anti-Requirements Catalog” | The “Catalog” is never defined, nor is its status (“locked,” “non-requirements”) explained. |
| **Abstract:** “retaining H\_MSG\_FIN” | “Retaining” presupposes a baseline that the reader has never seen.  Why would it not be retained? |
| **Section 1 heading:** “Introduction and Next-Generation Document Architecture” | Again “Next-Generation”; the entire “document architecture” is an internal concern about how the group organises its memos. |
| **§1:** “The clean-slate next-generation SLINCS/BLINCS documentation suite cleanly separates primitive-agnostic protocol architecture from primitive-specific cryptanalysis and low-level engineering (blincs-paper#115)” | Cites an issue number as if it were a known reference.  The phrase “clean-slate next-generation … documentation suite” is an internal project-management description, not a scientific contribution. |
| **§1:** “next-generation BLINCS enforces ten locked anti-requirements (*SLINCS Design & Motivation*, project memorandum blincs-paper#115): zero legacy compatibility (0x5F–0x67)…” | The reader has no idea what `0x5F–0x67` are (BLAKE3 flags? internal byte values?), nor what a “locked anti-requirement” is.  This paragraph is an unedited copy-paste from a design wiki. |
| **§2 title:** “Next-Generation S1 Call Interface and BLAKE3 Register Map” | “S1” used as a proper noun.  “Next-Generation” again. |
| **§2:** “In the next-generation S1 working design…” | “Working design” signals a work-in-progress, not a completed, evaluated construction. |
| **§2:** “…only QuadFold and 3-call H\_msg (retaining H\_MSG\_FIN) belong to the current S1 working architecture; BinFold, TriFold, and 2-call H\_msg appear in Table 1 and §5 strictly as measured alternatives.” | This is a design-log entry: the team considered A, B, C, chose A, and records the others “as measured alternatives.”  A published paper should present the final construction; alternatives are relevant only when they illuminate *why* the final choice was made, and the text should not require the reader to reconstruct the team’s deliberation timeline. |
| **§3.2 heading:** “Assumption-Based Textbook QROM Composition (#115 Item~7)” | “#115 Item~7” is an internal work item. |
| **§3.3 heading:** “48-Byte Verifying Key … (#115 Items~3 & 8)” | Same. |
| **§4:** “Catastrophic BLAKE3 Failures on Next-Generation BLINCS” | “Next-Generation.” |
| **§4:** “…what breaks in S1…” | “S1.” |
| **§4 table caption & body:** “T0 … T5”, “catalog”, “executive red-line summary” | The whole table is a heuristic engineering triage expressed in internal shorthand.  The tier definitions (T0–T5) are given, but they are heavily overloaded and described in terms that assume the reader already knows the scheme’s security goals (e.g., “breaks honest-signer SUF-CMA”).  The phrase “red line” is a managerial idiom, not a cryptologic term. |
| **§5 title:** “Automated Threadripper White-Box Studies on Next-Generation S1” | “Threadripper” (a specific CPU) is irrelevant to the science; “S1”; “Next-Generation.” |
| **§5 subsections:** “Study V6-1 …”, “Study V6-2 …”, “Studies V6-3 & V6-4 …”, “Study V6-5 …” | These are versioned internal study labels (`V6-1` through `V6-5`).  The reader has no frame of reference for “V6.” |
| **§5.1:** “Study V6-1: Bit-Based Division Property (CBDP) Max-Degree Bounds and 32-Bit Cubes” | Even the contents mix raw tool hashes (e.g., `cf9b17acaec0`, `drat-trim` output digests) with scientific claims — internal validation artifacts that belong in an appendix or a data repository. |
| **§5.3/5.4:** “Design verdict on PRFS: We reviewed adding a non-zero constant byte (b=1) or mixing P into m (b=32) to break R⁷ symmetry and **decline any change**…” | This is a meeting decision reported verbatim.  A paper should *argue* that the chosen parameters are secure; it should not recount a “review” and “decline.” |
| **§5.5:** “Reject TriFold under the measured metrics and cost model” | Again a design-committee verdict, not a scientific conclusion. |
| **§6:** “…across all call shapes …, all three SLINCS levels … and a reversible-circuit methodology…” | The “call shapes” table is an internal cross-reference. |
| **§7:** “Aligned strictly with blincs-paper#115 and Zooko’s locked spec conventions” | Combines an issue number with a named individual’s conventions; meaningless to an external reader. |
| **§7:** “$0$\,B ROM tables and $0$\,B \texttt{.data}” — referred to as “our unified 8‑lane … verifier” | Implementation details that are out of scope unless accompanied by a full description. |
| **Conclusion:** “What remains open (ready to fold in once the final S1 spec lands)” | Explicitly states the paper is a draft waiting for a future specification. |
| **Acknowledgments:** “Thanks to … Zooko” (and other first names) | A personal note, not a standard acknowledgment. |

**Every one of these must be expunged** if the manuscript is to be read as a completed, anonymous-submission-ready scientific paper.

---

## 2. STRUCTURAL, CLARITY, AND NARRATIVE FLAWS

Beyond the insider language, the manuscript suffers from severe structural problems that make it impenetrable to a first-time reader.

### 2.1 The scheme is never properly described.
The paper spends pages on call‑interface tables, register maps, and cryptanalytic studies of individual compression‑function invocations without ever giving the reader a clear, high‑level picture of what SLINCS‑128 is: how keys are generated, what a signature contains, and how verification works.  The concrete parameters (tree height, number of leaves, WOTS chain lengths, etc.) are scattered or missing entirely.  A reader who has not already read the “companion specification” is completely lost.

### 2.2 The narrative is a design‑log, not a scientific argument.
The text is organised around internal decisions: “we considered X, we measured Y, we reviewed Z and declined any change.”  A paper should present a completed design, explain *why* each component was chosen (based on security and performance evidence), and leave the history of rejected alternatives to footnotes or a brief “Design choices” section.  The constant framing of “retained,” “kept,” “active S1 scope,” “measured alternatives” forces the reader to reconstruct the group’s internal timeline.

### 2.3 The scope is vastly too broad and uneven.
The manuscript attempts to simultaneously:
- Give a standard‑model reduction (actually only a decomposition + composition, relying on an external proof),
- Produce an 18‑class catastrophic‑failure catalog,
- Report five separate automated cryptanalytic studies (division property, differential‑linear sweeps, fixed‑key SM‑UD, boomerangs, DRAT differential bounds, slide attacks, rotational‑XOR audits),
- Perform a detailed gate‑level quantum resource estimation,
- Discuss Ironwood R1CS constraints, Cortex‑M33 stack footprints, and signing‑time engineering.

Each of these would typically be a paper on its own, or at least a substantial appendix.  As a result, the treatment is shallow in places and overwhelmingly dense in others.  The sections do not form a coherent arc; they feel like concatenated internal reports.

### 2.4 Tables are overcrowded and assume deep internal knowledge.
Table 1 (“White‑box register, flag, zero‑padding, and adversary‑control map”) has 12 rows and 6 columns, with compact abbreviations (`PRFS`, `PRFmsg`, `H_MSG_KEY`, `C1`, etc.), a column on “Adversary Control, Exposure & White‑Box Geometry” that mixes cryptanalytic terminology with design notes (“Astestatic ??” – actually `saves 126 Verify calls (−22.5% R1CS) vs. BinFold`), and numeric counts (`492/560 Verify calls`) that are never explained.  The table is unreadable without the rest of the paper having already introduced every term and concept—but they are not.

Table 2 (the 18‑class failure catalog) spans more than a page in tiny text and uses a custom T0–T5 thyroid that the reader must constantly map back to the definitions.  The impact analysis column mixes conditional escalations (e.g., “Switch: chosen‑pair → honest target (T4)”, “Switch: stuck opt‑rand + skprf recovery → ~2⁴⁸ selective forgery, T4”) that assume the reader already understands the signature scheme’s message‑randomness structure and the exact threat model.

### 2.5 The QROM and standard‑model security argument is not self‑contained.
The paper’s central security claim rests on a “straight‑line standard‑model reduction” from a companion paper that is not included.  The text says “the companion SLINCS standard‑model SUF‑CMA reduction is straight‑line, history‑free, and uses zero rewinding…” — but the reader has no way to verify that claim.  At a minimum, the paper must include a precise statement of the reduction theorem and its assumptions, even if the proof is referenced.  Without it, the “4‑assumption QROM composition” in §3.2 floats without foundation.

### 2.6 Raw tool output and cryptographic hashes clog the main text.
Sentences like “kissat+drat‑trim proves exact w*_{R0}=37 (UNSAT at 36, drat=fe65d686a085; SAT at 37 in 0.5 s…)” bury the reader in tool‑specific incantations and opaque hash values.  These are validation artifacts; they belong in an appendix or an external repository, not in the logical flow of the paper.

### 2.7 The conclusions are a status report, not a summary of scientific contributions.
“What remains open (ready to fold in once the final S1 spec lands)” and “Exact side‑by‑side 2‑ary vs. 4‑ary pricing in Ironwood’s Lean 64‑bit R1CS model and full synchronization with the finalized next‑generation SLINCS/BLINCS parameter table” describe future internal engineering tasks.  A paper’s conclusion should restate the established results and their significance.

---

## 3. CONCRETE REWRITE PLAN

This is not a request for minor polishing.  The manuscript must be fundamentally restructured and rewritten with a new reader contract: **every sentence must be understandable to a first‑time cryptosystem designer who has never seen the authors’ GitHub repositories, design wikis, or private memos.**

### Step 1: Purge every leaked insider artifact.

The following must be removed or completely transformed:

| Artifact to remove / rename | Replacement or handling |
|---|---|
| “BLINCS”, “SLINCS” used without definition | Define the family once: “SLINCS is a stateless hash‑based signature scheme.  We instantiate it with the BLAKE3 hash functions, yielding SLINCS‑128‑B3.” |
| “Next‑Generation” everywhere | Delete.  The paper presents *a* scheme, not a sequel. |
| “S1” | Replace with a neutral scheme identifier, e.g., “SLINCS‑128‑B3” or simply “our construction.” |
| “Non‑Requirements and Anti‑Requirements Catalog”, “blincs‑paper#115”, “Issue #115”, “project memorandum”, “locked anti‑requirements” | Remove entirely.  Design requirements that are necessary to understand the paper should be stated as explicit design goals in §1 (e.g., “We aim for a verifying key of at most 48 bytes, stateless signing, and no reliance on ROM‑based lookup tables.”).  The history of how those goals were codified is irrelevant. |
| “Companion to the SLINCS Design & Motivation …” subtitle | Delete.  If the paper depends on a specification, include a concise self‑contained description of the scheme in §2, with a citation to the specification (once it is publicly available). |
| Study labels “V6‑1” … “V6‑5” | Replace with descriptive section names: “Algebraic Degree Evaluation,” “Differential‑Linear Sweeps,” “Fixed‑Key SM‑UD Analysis,” “Differential Bounds via SAT,” “Slide‑Attack and Rotational‑XOR Analysis.” |
| “Threadripper” in section title | Delete; the CPU model is irrelevant.  Mention the experimental setup once, if needed, in a “Experimental setup” paragraph. |
| “retaining,” “kept,” “we reviewed … and decline any change,” “reject TriFold” | Rewrite as positive design choices: “The construction uses a 3‑compression hash‑message step because we find that removing the finalisation compression would lose one half‑round of security margin against several attack families (§5.4).” |
| “Zooko’s locked spec conventions” | Delete.  If a specific convention is important, describe it technically (e.g., “the specification mandates a single 64‑byte undivided key seed”). |
| “final S1 spec lands” | State only what is now established. |
| All occurrences of “#115”, “blincs‑paper#115” | Delete; if a public reference exists, cite it by author/title like any other paper. |

### Step 2: Build a crystal‑clear self‑contained introduction.

The new §1 must answer, for a reader who knows only general cryptography:

- What is a hash‑based signature, and what problem does SLINCS solve?
- What are the key design goals (small verifying key, efficient verification, quantum resistance)?
- Why BLAKE3 was chosen.
- A one‑paragraph summary of the scheme’s structure (tree of WOTS key‑pairs, FORS as a few‑time scheme, how hypertree layers work).
- A road‑map of the paper that uses standard section names.

### Step 3: Add a full scheme description.

A new §2 (or §3, depending on structure) must present the scheme completely:

- Parameter sets (maybe one family, with concrete numbers for N=128).
- Key generation, signing, verification algorithms in pseudocode or clear mathematics.
- Notation table that defines `PRFS`, `PRFmsg`, `H_msg`, the Merkle tree arities, `QuadFold`, etc., *before* they are used.
- How BLAKE3 is instantiated: the domain separation via `t`, `b`, `d` flags; the exact mapping of address bits to the BLAKE3 counter.

Without this, none of the later analysis can be followed.

### Step 4: Restructure the analysis as a single coherent security evaluation.

The current grab‑bag of studies should be reorganised into a few logical parts:

- **§3: Security Model and Assumptions.** State the reduction assumptions (SM‑TCR, SM‑UD, etc.) and give the theorem that bounds SUF‑CMA advantage, including the pruning of the proof to the needed QROM composition.  This section *must* be self‑contained; if the full proof appears elsewhere, summarize the main steps and give a precise theorem statement.
- **§4: Cryptanalysis of the BLAKE3‑based Components.** Combine the current §5 studies into one flowing narrative: start with the overall differential properties of the BLAKE3 round function under the specific input constraints (zero‑padding, counter‑only, etc.), then present the division‑property results, differential‑linear bounds, and slide‑attack analysis in a unified way.  Remove tool hashes and “drat=…” lines; keep only the conclusions (e.g., “the best differential trail found for the PRFS compression has weight 37”).  The experimental setup can be described briefly in an “Experimental setup” paragraph.
- **§5: Catastrophic Failure Analysis.** The 18‑class catalog can stay, but it must be reframed as a structured analysis of what happens if the hash function breaks in various ways—*explain* the tier system, show how it is derived from the reduction’s assumption set, and give a concise table (perhaps split across pages with a clear legend).  Avoid internal escalation language; instead, use conditionals like “If an attacker can find … then the scheme’s unforgeability degrades to …”.
- **§6: Quantum Resource Estimation.** The current §6 is largely self‑contained; remove references to “S1 call shapes” and just instantiate the analysis for the relevant parameter sets.  Tighten the comparison with AES.
- **§7: Implementation and Performance.** Present the Ironwood R1CS and Cortex‑M33 results as concrete evidence that the design choices are not merely academic.  State the achieved metrics without the “locked spec conventions” framing.

### Step 5: Rewrite every design‑choice discussion as a *post hoc* justification.

Instead of “We reviewed alternative X and declined any change,” write:

> “A natural question is whether … could be modified to ….  Our analysis shows that the current construction already achieves … (Table Y), and the proposed modification would … without measurable benefit.”

The reader should feel they are being shown evidence, not listening to a committee meeting.

### Step 6: Redesign the tables.

- Table 1: Reduce to a simplified table showing the purpose, key, message layout, and output length of each compression‑function call type.  Move the adversarial‑control commentary to the text.  Explain abbreviations.
- Table 2: Provide a clear legend at the top; possible split into “breaks that lead to forgery” and “breaks that do not.”  Use bullet categories rather than a single unwieldy column.
- Tables in §5 (current Studies): Convert to standard “best differential weight / degree after R rounds” tables with clear captions.

### Step 7: Polish the prose and remove metadiscourse.

- Eliminate “executive red‑line summary,” “sharpest architectural takeaways,” “design verdict.”
- Write in standard scientific present tense: “We find that …” rather than “We reviewed … and decline any change.”
- Ensure every acronym is expanded at first use and every symbol defined.

---

## Summary of required actions

1. **Purge** all references to internal issue numbers, project memoranda, “locked catalogs,” companion documents that are not publicly available, internal study labels (“V6‑*”), and informal code names (“S1”).
2. **Add** a complete, self‑contained description of the scheme.
3. **Re‑frame** the entire paper as a presentation of a finished construction and its security analysis, removing all traces of in‑progress design debates.
4. **Restructure** the cryptanalysis and quantum sections into a logical flow, moving tool‑specific artifacts to an appendix or data repository.
5. **Rewrite** the abstract and conclusion to reflect a standalone scientific contribution.
6. **Make every table and figure understandable in isolation** by simplifying and adding proper legends.

If the authors are willing to undertake this thorough revision, the resulting paper could present a compelling new hash‑based signature design.  In its current form, however, it is unpublishable in any peer‑reviewed venue.  I strongly recommend a complete rewrite from the ground up, with the firm rule that **the manuscript must be fully intelligible to a reader who holds only this document and the cited public literature.**
