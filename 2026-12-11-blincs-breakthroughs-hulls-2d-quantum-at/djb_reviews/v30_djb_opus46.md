---

## Referee Report: BLINCS_WHITEBOX.tex v3.0

**Reviewer: Daniel J. Bernstein**
**Venue standard: Journal of Cryptology / CRYPTO / EUROCRYPT (companion cryptanalysis monograph)**

---

### Overall Assessment

This is a serious, unusually thorough companion security monograph that does several things genuinely well and a few things that need tightening. It is not a conventional attack paper or a conventional proof paper; it is a white-box design-validation dossier. Judged on those terms, it contains real science—the PNB replication campaign, the coherent hull interference discovery, the 2D surface-code routing results, and the ghost-trail Z3 audits are all independently valuable contributions—but it also contains rhetorical overclaims, scope ambiguities, and a few hidden assumptions that need to be nailed down before publication at a top venue.

**Verdict: MINOR REVISIONS** (conditional on the specific fixes below; the core technical content holds up under scrutiny and several results are genuinely novel).

---

### 1. PNB Replication and Proposition 2 (Deterministic Backward-Inversion Impossibility)

**What holds up well:**

The $N = 2^{28}$ PNB campaign is the strongest part of the paper. Measuring $\varepsilon_a$, $\varepsilon_d$, and the direct end-to-end $\varepsilon_{\mathrm{joint}}$ simultaneously on the same sample set, without invoking the multiplicative-independence heuristic, is methodologically correct and something the ChaCha cryptanalysis community has been sloppy about for years. The fact that the ratio $\varepsilon_{\mathrm{joint}} / (\varepsilon_d \varepsilon_a)$ is reported explicitly (0.9838 at th=0.70, 1.4014 at th=0.50) rather than hand-waved is good practice. The 3/5 and 5/5 key-ranking demo on 2.5 rounds is convincing. The dual-lane entanglement barrier at HR=7 is a clean structural observation.

**Issues:**

(a) **Proposition 2 is correctly scoped but the paper oversells it elsewhere.** The proposition itself is a trivial fiber-cardinality statement: if you observe $m$ bytes of $s_L \oplus s_R$, the fiber has $2^{512-8m}$ elements. This is correct. The Remark correctly notes it doesn't rule out statistical backward correlations. But the abstract says "provably eliminates unique deterministic backward state reconstruction," which is fine, and then the introduction and conclusion repeatedly pair this with phrases like "immunizes BLINCS" which is stronger than what was proved. The paper needs to be disciplined: Proposition 2 kills *exact deterministic PNB inversion*. It does not kill *all* backward-correlation attacks. The $N = 2^{30}$ folded DL sweeps provide empirical evidence against the latter, but that's evidence, not proof.

(b) **The $\text{Time} = 2^{203.7}$ figure deserves more scrutiny.** This comes from the th=0.70 setting with $n_{\text{PNB}} = 76$ and $m_{\text{sig}} = 180$, giving $\text{Time} \approx 2^{256-76} \cdot (\varepsilon_{\mathrm{joint}})^{-2} \approx 2^{180} \cdot 2^{19.35} \cdot C_{\text{data}}$. The paper should state the full complexity expression explicitly (data complexity, time complexity, success probability) rather than leaving readers to reconstruct it. What is the data requirement? If it's $\varepsilon_{\mathrm{joint}}^{-2} \approx 2^{19.35}$ samples of the 64-byte XOF, that's about $6 \times 10^5$ observed complete blocks—achievable under the exposure model claimed (247,361 complete blocks over $10^9$ signatures). But this should be stated as a table row, not buried in prose.

(c) **The 2.5-round $\text{Time} \approx 2^{41}$ claim** at $m_{\text{sig}} = 22$, $\varepsilon_{\mathrm{joint}} = 0.00147$ needs the same treatment. With $n_{\text{PNB}} = 234$, the key-guess space is $2^{256-234} = 2^{22}$, and the distinguishing cost per guess is $\varepsilon_{\mathrm{joint}}^{-2} \approx 2^{19.08}$, giving $\approx 2^{41}$. Fine. But state it.

**Recommendation:** Keep all PNB results; add an explicit complexity-expression table; tighten Proposition 2 language outside the proposition statement itself.

---

### 2. Single-Trail Bounds, Multi-Trail Hulls, and Ghost Trails

**What holds up well:**

(a) The drat-trim pipeline is correctly structured. Using Lipmaa–Moriai for differentials and Wallén for linear masks with certified UNSAT proofs is the right methodology. The dual SHA-256/BLAKE3 pinning of proof artifacts is a nice reproducibility touch.

(b) **Lemma 1 (sub-block additivity)** is correct but trivial—it's just saying that restricting a valid trail to a sub-block gives a valid trail, and weights add. This is standard and I have no objection, but calling it a "lemma" with a proof is generous. It's an observation.

(c) **The shell-by-shell projected-AllSAT hull enumeration is the most scientifically interesting new contribution.** The 146-trail exact 2-round spectrum, the coherent interference measurement ($2^{-11.18}$ vs $2^{-11.17}$ predicted), and the discovery that keyless ARX rounds produce same-sign trail interference are genuinely novel observations that the symmetric cryptanalysis community should pay attention to, independent of BLINCS. This is good science.

(d) **The 80/80 Z3-proven ghost trails on 0xA** are valuable. Demonstrating that the Markov-assumption 718-trail cluster at HR=3 is entirely composed of carry-coupled impossibilities, confirmed with $0/2^{28}$ real collisions against an expected $4.2 \times 10^6$, is a clean result. This directly validates the concern from Xu et al. 2022 about Markov assumption misuse in ARX ciphers.

**Issues:**

(a) **The $+6.29$ bit coherent ceiling on 2 rounds does not automatically extend to 7 rounds.** The paper says "2-round linear-hull clustering is bounded to a few bits (not 20–30 bits)" which is true for 2 rounds, but then the conclusion uses a "$-5$ bit hypothetical full-round coherent hull loss" figure in the Q-DL analysis. Where does 5 bits come from? If the 2-round coherent ceiling is +6.29 bits, and you have 3.5 such blocks in 7 rounds, the naive multiplicative bound would be much worse. The paper should either (i) prove a tighter 7-round hull bound, (ii) explicitly state that the -5 bit figure is a *conjecture* based on extrapolation, or (iii) drop the Q-DL claim that relies on it.

(b) **The linear hull coherent-interference result applies specifically to the keyless ($m=0$) setting.** When a key is present, the sign structure of trail correlations can change per key. The paper acknowledges this implicitly but should state explicitly: "coherent constructive interference is a property of the unkeyed permutation; keyed instances may exhibit partial cancellation." Without this caveat, the finding is misleadingly general.

(c) **The differential collision bound $D_{14,\mathrm{coll}} \geq 128$ bits is exactly at the security target.** The paper is honest about this ("reaches *exactly* 128 bits on the zero-output collision subcase") but it means there is *zero* margin on this specific bound for the $m=0$ collision case. And $D_{14} \geq 118$ bits for general $\Delta y$ is 10 bits below target. The paper should state clearly whether BLINCS's security *relies* on these differential bounds being tight or whether the CR-free reduction makes them defense-in-depth. From context it's the latter, but say so explicitly.

**Recommendation:** Clarify the 7-round hull extrapolation, add keyed-vs-unkeyed caveat on coherent interference, and state explicitly which bounds are defense-in-depth vs. reduction-critical.

---

### 3. Reversible Circuits and 2D Surface-Code AT-Volume

**What holds up well:**

(a) This is the most careful 2D surface-code costing I have seen for a hash-based signature paper. Building and verifying all 16 BLAKE3f oracle variants plus the AES-128 oracle at the gate level, then routing them on a physical 2D grid with actual factory co-scheduling, is exactly the kind of work I have been asking the community to do since my SHARCS 2009 paper. The methodology is correct.

(b) **The 2D CLA routing collapse ($3.7\times$–$5.6\times$)** is a genuinely important finding for quantum architecture. Log-depth carry-lookahead adders look great on paper but their non-local wire structure gets murdered by 2D planar routing. The fact that 1-ancilla Cuccaro ripple-carry *ties* Draper CLA in true 2D AT-volume is a result the quantum computing community needs to internalize. This should be published independently.

(c) **The CNS collision result ($2^{75.15}$ q-s)** quantitatively justifying the CR-free design is clean and important. I note with approval that you price this in physical qubit-seconds rather than abstract query counts.

**Issues:**

(a) **The error model is a single physical error rate $p$.** Real superconducting devices have different rates for idling, single-qubit gates, two-qubit gates, measurement, and reset. Using a uniform $p = 10^{-3}$ is standard but optimistic for some operations and pessimistic for others. State this assumption explicitly.

(b) **The 400-run Monte Carlo over layouts/parameters is good but the paper doesn't report confidence intervals on the Pareto-optimal AT volumes.** Are these the best single runs? Averages? If layout quality depends on simulated annealing randomness, the minimum over 400 runs is biased downward. Report the distribution, not just the optimum.

(c) **The $+1.80$–$1.90$ bit $\sigma$ wire-crossing defense is an interesting metric but conflates the message permutation's cryptographic contribution with its routing cost.** BLAKE3's $\sigma$ provides diffusion *because* it's non-local; the 2D routing cost is the *price* of that diffusion. Calling it a "defense" in bits of AT-volume is a category error. The correct framing is: "$\sigma$ imposes a 2D routing cost of $+1.80$–$1.90$ bits on the attacker's oracle, which the defender gets for free in classical software." Reframe.

(d) **The comparison with AES-128 is fair and correctly done** (both ciphers get identical optimization treatment), but I note that the 2-block AES-128 comparison is the right one for NIST Category 1, and all BLAKE3f surfaces exceed it. This is a solid result. However, the paper should acknowledge that AES-128 Grover oracles have been studied by many groups and your verified implementation may differ from other published circuits. A brief comparison with Jaques et al.'s reported numbers would strengthen this.

**Recommendation:** Add error-model assumptions, report confidence intervals on AT-volumes, reframe the $\sigma$ wire-crossing metric, and compare AES-128 circuit parameters against published literature.

---

### 4. Tree-PRF, QROM Roadmap, 48-Byte VK, Threat Surface Map, WOTS-MT, Formal Verification

**Tree-PRF (Proposition 1):** The BCK-cascade decomposition is standard and correct. The only subtlety is the transition to the "static-key multi-query tree-PRF setting" under RNG failure, which is properly flagged. Fine.

**QROM Roadmap (§2.2):** This is explicitly a *roadmap*, not a proof, and is appropriately labeled as such. The four term families are correctly identified. I note that SM-UD's QROM status is explicitly flagged as open, which is honest. The $O((Q+1)^2/2^N)$ scaling for tweaked targets under HRS16 is correct. No objection.

**48-byte VK (§2.3):** The argument that 16-byte $\text{root}_{16}$ doesn't weaken below the 128-bit internal bottleneck is correct. The CDGS18 non-uniform bound is correctly applied. Fine.

**18-class threat map:** This is useful engineering documentation. It is explicitly labeled as "an architectural impact heuristic across all 18 classes (not a formal reduction)." I appreciate this honesty. A few entries could be tightened:
- Class 16 (slide): The slide expectation $2^{-424}$ is computed under a random-permutation heuristic. For identical rounds ($R^7$), the actual slide probability depends on the structure of BLAKE3's quarter-round, not a random permutation. The number is fine as a rough estimate but state the assumption.
- Class 18 lumps too many quantum attacks together. Simon periodicity, BHT, Grover, and Q-DL have fundamentally different oracle models. Split or add a sentence clarifying.

**Uniform-fault WOTS-MT:** The $+23.1$–$29.5$ bit improvement over WOTS+ under uniform-random faults is a clean combinatorial result. The closed-form expression is correct. I note the explicit scope limitation: "targeted laser fault injection... falls outside this random-digest model." Good.

**Formal verification (§5.6):** The dual-kernel approach (Lean 4 + HOL Light) with zero sorry/native_decide is commendable. The 117 theorems are properly scoped: they certify structural invariants and algorithmic equivalence, not compiled-binary correctness. The explicit acknowledgment that Charon/Aeneas extraction is future work is honest. The Link-3 verifier equivalence proofs (Newton-Raphson, CNS unranking, overflow bounds) are genuinely useful for deployment confidence.

**Issue:** The paper claims "263 kernel-checked theorems across two independent proof checkers" by adding the 146 from the companion paper. This is fine for a total count but the reader should understand that the two kernels do not check exactly the same 263 theorems—there is overlap (77 white-box theorems checked in both kernels) and there are theorems checked in only one kernel. State the overlap structure precisely.

---

### 5. General Issues

**(a) The paper is too long and too dense.** At ~20 pages of dense technical content plus tables, it pushes the limits of readability. The abstract alone is 400+ words of numerical results. Consider moving some numerical details to an appendix.

**(b) Rhetorical overclaiming in framing.** The repeated assertion that "black-box reductions cannot distinguish" design choices is true but tautological—that's what "black-box" means. The interesting claim is that *specific* white-box analyses *did* distinguish them and *did* drive concrete hardenings. Lead with the results, not the philosophy.

**(c) The paper conflates "defense-in-depth" bounds with "reduction-critical" bounds without always being clear which is which.** For instance: the full-7-round single-trail linear bound $W_{14} \geq 69$ on $m=0$ gives $\text{cor}^2 \leq 2^{-138}$, which is well above the 128-bit target. But is BLINCS's security *formally* dependent on this bound, or does the black-box reduction already handle it? If the latter, then this is defense-in-depth and should be labeled as such consistently.

**(d) The dual SHA-256 + BLAKE3 pinning of proof artifacts is good practice but slightly absurd for a paper about BLAKE3 security—you're using BLAKE3 to authenticate claims about BLAKE3's security.** This is acknowledged implicitly but deserves a one-line remark.

**(e) The $100\times$ FORS overrun cliff at $10^{11}$ signatures is correctly identified as a post-quantum risk**, but the paper doesn't discuss whether the $10^9$ budget is enforceable in practice. Stateless schemes exist precisely because state management is hard; enforcing a signing budget *is* state management. This operational tension deserves a sentence.

---

### Summary of Strengths (Genuinely Strong Science)

1. **Direct end-to-end $\varepsilon_{\mathrm{joint}}$ PNB validation** without multiplicative-independence assumption: methodologically superior to standard ChaCha PNB literature.
2. **Coherent constructive linear-hull interference** in keyless ARX rounds: novel phenomenon, exact measurement matching prediction to 0.45%, publishable independently.
3. **80/80 Z3-proven ghost trails** with $0/2^{28}$ real-cipher confirmation: direct experimental validation of Markov-assumption failure in ARX.
4. **2D CLA routing collapse**: the most important quantum architecture finding in the paper, independently valuable.
5. **Physical 2D AT-volume comparison** BLAKE3f vs AES-128: the right way to do quantum cost analysis.
6. **Dual-kernel formal verification** with zero sorry and explicit scope boundaries.

### Remaining Flaws, Hidden Assumptions, and Overclaims

1. Proposition 2 oversold outside its statement; "immunizes" language too strong for a fiber-cardinality theorem.
2. The $-5$ bit hypothetical hull loss in Q-DL analysis is unjustified extrapolation from 2-round data.
3. Confidence intervals missing on 2D AT-volume Pareto optima.
4. Uniform physical error rate assumption unstated.
5. $D_{14} \geq 118$ bits (10 bits below target) for general $\Delta y$ on $m=0$: explicitly state this is defense-in-depth, not reduction-critical.
6. Coherent interference finding needs explicit keyed-vs-unkeyed scope caveat.
7. $\sigma$ wire-crossing "defense" metric is a category conflation; reframe.
8. Signing-budget enforceability tension with stateless design unaddressed.
9. Abstract and introduction are overloaded with numbers; needs editorial discipline.

---

**Verdict: MINOR REVISIONS.** The core technical work is sound, several results are novel and independently publishable, and the overall methodology (build it, verify it, measure it, prove it) is exemplary. Fix the overclaims, add the missing caveats and confidence intervals, and tighten the exposition.
