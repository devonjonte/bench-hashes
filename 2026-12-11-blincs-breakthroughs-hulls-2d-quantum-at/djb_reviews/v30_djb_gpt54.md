**Referee report on _BLINCS\_WHITEBOX.tex_ v3.0**  
**Verdict:** **MINOR REVISIONS**

This is a serious piece of work. It is far above the usual “we have a reduction, therefore everything is fine” standard, and also above the usual “quantum cost” paper that hides behind toy cost models and convenient asymptotics. The manuscript actually opens the box, finds a real design problem, fixes it, validates the fix, and then keeps going into exact low-round analysis, reversible implementations, and physically constrained 2D compilation.

I do **not** recommend rejection on “this belongs in a companion paper” grounds. Judged as a standalone white-box/security monograph, it contains several contributions that are scientifically valuable.

That said, it is also over-ambitious. Some claims are stronger than the evidence presented in the paper itself. Some sections are excellent science; some sections are still partly “research dossier” rather than fully distilled theorem-quality cryptography. My recommendation is **minor revisions**, not because the core results are weak, but because the paper needs tighter claim discipline and a few sharper caveats to meet top-tier standards cleanly.

---

## 1. Overall assessment

### What genuinely holds up
The strongest parts of the paper are:

1. **The 64-byte-XOF-to-32-byte-folded-output hardening story.**  
   This is the clearest and most important contribution. The manuscript identifies a specific white-box vulnerability in a plausible design choice, shows concrete attacks on the bad choice, and then shows that the adopted replacement removes the specific attack mechanism at zero verifier/R1CS cost. This is exactly the sort of result black-box reductions do not give you.

2. **The empirical PNB campaign with direct end-to-end bias measurement.**  
   Measuring `eps_joint` directly, instead of just multiplying heuristic bias factors and hoping for independence, is much better science than the standard ARX-attack literature.

3. **The DRAT-certified sub-block bounds and careful scope statements.**  
   The paper repeatedly distinguishes single-trail lower bounds from hull behavior. That distinction is often ignored elsewhere.

4. **The shell-by-shell AllSAT hull work, especially the real-cipher validation.**  
   Exact small-round spectra plus empirical confirmation is useful and nontrivial.

5. **The reversible-circuit work and 2D routing comparison against AES under one common framework.**  
   This is much more credible than quoting abstract T-counts or idealized depth.

6. **The explicit formalization boundaries.**  
   The paper is unusually honest about what is formalized, what is SAT-certified, what is only source-level, and what is not proved.

### Main limitations
The main problems are not “bad science”; they are mostly **scope creep** and **overstatement**:

- Some headlines in the abstract/conclusion go beyond what is actually demonstrated.
- Some “provable” claims are really narrow structural statements dressed up with broad names.
- Some quantum-cost conclusions are strong as **comparative results inside the chosen physical model**, but not as universal claims.
- Some low-round hull observations are being generalized too aggressively.

These are fixable.

---

## 2. Point-by-point evaluation

---

## 2.1. The \(N=2^{28}\) PNB replication, direct \(\varepsilon_{\mathrm{joint}}\) validation, and Proposition 2

### What is strong
This is one of the best parts of the paper.

The manuscript does something that many ARX papers avoid: it checks the full composed attack signal **directly**. In particular:

- It distinguishes \(\varepsilon_d\), \(\varepsilon_a\), and the actual end-to-end \(\varepsilon_{\mathrm{joint}}\).
- It explicitly says that the attack complexity claim for 3.0 rounds can be made **without** a multiplicative-independence assumption because \(\varepsilon_{\mathrm{joint}}\) is measured directly.
- It gives replication at scale \(N=2^{28}\), not just tiny pilot experiments.
- The 2.5-round numbers and the 3.0-round numbers are both informative.

This is much better than the usual “here is a trail, here is a heuristic composition, trust us”.

Also, the attack story is conceptually convincing: exposing both \(y\) and \(z\) gives the attacker exactly the kind of algebraic leverage that folded-only output removes.

### What needs tightening
There are still several things that should be clarified.

#### (a) Parameter selection versus held-out validation
The paper reports various thresholds and midpoint choices. It is not fully clear whether the final reported configurations were chosen on pilot data disjoint from the replication data.

This matters. If the same large dataset is used both to search parameters and to estimate final significance, then the huge sigma numbers are less informative than they look. The paper says “pre-registered Bonferroni thresholds” for some sweeps, which is good, but the PNB section should explicitly say:

- which parameters were fixed before the \(2^{28}\) runs,
- which were tuned,
- and whether the final \(\varepsilon_{\mathrm{joint}}\) estimates are from held-out runs.

This is not a fatal issue, but top-tier standards want the answer.

#### (b) Complexity accounting needs one more sentence
The paper quotes times like \(2^{203.7}\) for 3.0 rounds and \(\approx 2^{41}\) for 2.5 rounds. These numbers are plausible as attack-cost summaries, but the paper should say more explicitly what exact work unit is being counted there and what search strategy turns the measured bias into the stated key-recovery cost.

Right now the expert reader can reconstruct the intended logic, but the paper should make it explicit.

#### (c) Huge sigma is not the same as practical relevance
This paper knows that, but sometimes the rhetoric drifts. A \(24.57\sigma\) direct bias at \(2^{28}\) samples is real, yes. The important number is the bias itself and the implied attack cost, not the sigma. I would tone down the sigma rhetoric throughout.

### Proposition 2 / Proposition~\ref{thm:pnb_immune}
The proposition is mathematically correct and useful **within its stated scope**. The scope remark is important and mostly saves the claim.

The proposition proves a simple fiber-cardinality fact:

- folded output alone leaves at least \(2^{256}\) possible pre-fold states for 32-byte outputs,
- so there is no **unique deterministic** backward reconstruction from the observed folded output.

That is fine. It rules out the exact deterministic backward-inversion mechanism the authors are targeting.

But:

1. **The theorem is narrow.**  
   It does **not** show “PNB immunity” in any broad sense. It only rules out exact deterministic inversion from folded outputs alone.

2. **The name is too strong.**  
   Internally naming this `pnb_immune` is too aggressive. The remark says the right thing; the label does not.

3. **The proposition is elementary.**  
   That is not a criticism—elementary facts can be important—but the paper should resist dressing it up as more than a scoped structural obstruction.

### Bottom line on point 1
**Scientifically strong.**  
The 64-byte-XOF attack evidence is convincing, and the 32-byte folding hardening is justified. The direct \(\varepsilon_{\mathrm{joint}}\) validation is particularly valuable. The only required changes are claim tightening and a clearer separation of parameter search from final validation.

---

## 2.2. Single-trail full-7-round bounds, projected-AllSAT hulls, coherent interference, folded differentials, ghost trails, and Quantum ARX

This is the most novel section technically, and also the section where overclaim risk is highest.

### A. The DRAT-certified single-trail bounds
These are strong results, assuming the encodings are correct.

What I like:

- exact CNF-based bounds,
- DRAT certificates,
- explicit half-round conventions,
- explicit separation of \(b>0\) and \(m=0\),
- the sub-block additivity lemma stated clearly,
- the manuscript repeatedly saying **single-trail**.

The 7-round lower bounds
- \(W_{14}(b>0)\ge 77\),
- \(W_{14}(m=0)\ge 69\),
- \(D_{14,\mathrm{coll}}\ge 128\) for the zero-output folded collision case,
- \(D_{14}\ge 118\) in the general \(m=0\) case,

are useful and presented with decent honesty.

### Caveat: DRAT proves the encoding, not BLAKE3 directly
Of course, the actual trusted base here includes:

- the encoding generator,
- the interpretation of Lipmaa–Moriai and Wallén conditions,
- and the mapping from BLAKE3 round structure into CNF.

The paper partially addresses this via mechanized carry-soundness statements, but not full end-to-end encoding correctness. That is normal. I would simply ask the authors to say it more plainly: the certificates are excellent evidence, but the encoding generator remains part of the TCB.

### B. The multi-trail hull work
The shell-by-shell projected-AllSAT methodology looks careful and technically interesting. In particular:

- freezing projected variables to avoid BVE witness loss is exactly the sort of implementation detail that matters;
- exact 2-round spectra are publishable in their own right;
- combining AllSAT with Z3 carry audits and then real-cipher measurements is good methodology.

The most interesting claim here is the observed **constructive linear-hull interference**.

### Where I object: the explanation is too strong
The manuscript says, in effect, that because the rounds are keyless and there is no independent round-key XOR, “all trails in the hull share sign and interfere constructively”.

No. That conclusion does not follow from “no round keys”.

Absence of round keys may remove one possible source of sign randomization. It does **not** imply same-sign accumulation across all trails. Linear-trail signs in ARX are delicate and can absolutely vary for other reasons.

What the paper **does** show is:

- for the enumerated HR3 case, the exact measured correlation matches the coherent-sum prediction extremely well;
- for the HR4 case, the exact spectrum gives a coherent upper ceiling and a Parseval value.

That is already a strong result. The manuscript should present it as:

- **observed coherent accumulation for these enumerated hulls**, and
- a warning that random-sign RMS assumptions can be wrong.

That is justified. A general statement that keyless ARX hulls “interfere constructively rather than cancel” is too broad.

### C. Exact 146-trail 2-round spectrum
This is one of the nicest concrete outputs in the paper. Exact counts by shell up to 2 full rounds are valuable. The manuscript correctly frames the resulting clustering as “a few bits, not dozens of bits”. Good.

### D. Folded differential hulls
The claim of negligible 256-bit folded differential clustering—0.00 to 0.04 bits—for the measured hulls is credible and useful.

But again, the paper should not let readers confuse this with an unrestricted 7-round hull bound. It mostly avoids that already.

### E. 0xA ghost trails
The 80/80 Z3-proven impossible low-weight trails on the direct-wire \(\texttt{0xA}\) surface are strong negative evidence against the relaxed model. The additional empirical result \(0/2^{28}\) real collisions where millions would be expected if the model were realizable is also strong.

What this supports:
- the 3-input differential relaxation is conservative here,
- low-weight candidate trails on this surface can be pure artifacts of the relaxation.

What it does **not** support:
- broad conclusions about the full 7-round one-wayness of \(\texttt{0xA}\),
- or general claims about all higher-weight hulls.

The paper is mostly honest about this. Keep it that way.

### F. Quantum ARX section
The “Quantum ARX” subsection is useful, but should be read as exploratory quantitative analysis, not as theorem-level security.

#### Simon/RX
The empirical “noise by HR3” result is fine as a negative search result.

#### Q-DL
The argument “even with several bits of coherent hull loss, Q-DL is still above Grover in the chosen 2D model” is reasonable. The key phrase is **in the chosen 2D model**.

#### Quantum PNB
This is actually a nice consistency check: if the bad 64-byte XOF had survived, quantumized PNB would have become even more embarrassing. Good design lesson.

### Bottom line on point 2
**Strong section overall**, but the authors need to soften the explanation of coherent interference and keep an iron fence between:
- exact observed low-round hull phenomena,
- single-trail 7-round certified lower bounds,
- and speculative full-round hull behavior.

---

## 2.3. Verified reversible circuits and the 400-run 2D surface-code simulator

This is another strong part of the paper, and refreshingly less sloppy than most quantum-cost papers.

### What is genuinely good
1. **Bit-exact oracles, not abstract counts.**
2. **Same toolchain for BLAKE3f and AES.**
3. **Multiple adder families, including the unpleasant ancilla reality of CSA+CLA.**
4. **Clean uncompute accounting.**
5. **A 2D router with lattice-surgery constraints and factory co-scheduling.**
6. **A direct comparative result:** BLAKE3f active preimage oracles end up above 2-block AES-128 in 1-year AT-volume under the model.

That last point is important. The paper is not claiming “post-quantum security by slogan”; it is actually pricing concrete oracles.

### The best scientific contribution here
The best part is not the exact exponents. The best part is the **methodological correction**:

- abstract log-depth CLA wins on paper,
- but 2D routing congestion and ancilla area can destroy that win,
- so you need physical compilation, not just T-depth.

That is a publishable point independent of BLINCS.

### But: this is still a model, not reality
The manuscript is better than most, but it still has model dependence:

- chosen surface-code architecture,
- chosen factory designs,
- chosen router heuristic,
- finite layout search,
- fixed 1-year wall-clock cap,
- assumptions about cycle times,
- no demonstrated global optimality of layouts.

This does not make the results bad. It means the strong conclusion should be:

> under a detailed and internally consistent 2D lattice-surgery model, the BLAKE3f oracle rankings and AES comparison come out as reported.

That is strong enough. It is not a universal lower bound on all future quantum hardware.

### Specific caution: QRAM/BHT section
The QRAM modeling is enough to show “don’t count on BHT magically helping you in 2D”. Good.

But the phrase “2D BHT QRAM blowup” can easily be misread as a general theorem against QRAM-based collision search. It is not that. It is a cost-model result under a specific 2D spatial-latency model.

Again: good science, but keep the scope explicit.

### Functional verification versus formal verification
The paper says the circuits are “verified” by bit-exact simulation against KATs and clean ancilla restoration. Good. That is useful. But this is not the same as proof-assistant equivalence for the entire oracle family. The paper mostly says this correctly.

### Bottom line on point 3
**Strong contribution**, especially as a comparative physical-cost study and as a warning against T-depth fantasies. The paper should be a bit more disciplined in separating:
- exact costs under this model,
- comparative conclusions robust across tested layouts,
- and universal security claims.

---

## 2.4. Tree-PRF, QROM roadmap, 48-byte VK, threat-surface map, uniform-fault WOTS-MT, and formalization boundaries

This section is more mixed: some parts are solid architecture analysis, some are proof-roadmap material, and some are side investigations.

### Proposition 1 (Tree-PRF)
This is a reasonable decomposition statement. I like that it explicitly tracks:
- outer keyed compressions,
- continuation-key compressions,
- internal CV collision terms,
- and the role of fresh \(\mathsf{opt\_rand}\).

However, as presented here, it is still a **proof sketch** with significant trusted context. That is okay in a companion monograph, but the paper should avoid making it sound like a fully self-contained theorem/proof package living entirely inside this manuscript.

The proposition is useful. It is not, by itself, the finished QROM or even standard-model story.

### QROM roadmap
Appropriately labeled as a roadmap. Good.

I appreciate that the paper does **not** pretend that \(\SMUD\) in the QROM is settled for concrete ARX functions. That sort of honesty is rare and appreciated.

### 48-byte VK
The “no reduction-visible loss below the existing 128-bit bottleneck” argument is sensible. This is mostly architecture reasoning, not a deep theorem, and the paper should keep it at that level.

The use of salted-oracle preprocessing bounds is fine as an idealized defense-in-depth argument, but again: idealized oracle theorem, not concrete BLAKE3 theorem.

### Threat-surface map
Useful. I have no major objection to including it. It is clearly heuristic, not formal.

### Uniform-fault WOTS-MT
Interesting and probably worth publishing, but somewhat peripheral to the main white-box theme.

The narrowness of the model matters a lot:
- random transient faults,
- uniformly distributed digests,
- not attacker-chosen faulted states,
- not invasive side-channel/fault combinations.

The paper does say this. Good.

### Formalization boundaries
This is one of the manuscript’s better aspects.

The paper explicitly says:
- SAT/DRAT results are outside the proof assistant kernels,
- source-level verifier equivalence is not binary verification,
- Rust extraction / MIR / assembly gaps remain.

That is exactly the right tone.

I would, however, delete or downplay some of the marketing around theorem counts. “263 theorems” sounds impressive, but theorem counts are not a quality metric. What matters is which statements are proved and what remains outside the kernels.

### Bottom line on point 4
Good supporting material overall. The main fix needed is rhetorical: make sure the proof-roadmap material is described as roadmap/supporting decomposition, not as if the whole security story is proved inside this paper.

---

## 3. Remaining flaws, hidden assumptions, and overclaims

Here are the points I would want revised before publication.

### 1. Rename or soften “PNB immunity”
The proposition proves a structural obstruction to **deterministic backward inversion from folded outputs**. It does **not** prove immunity to all statistical or hybrid PNB-style attacks.

The current remark says this correctly. The theorem label/title should match that caution.

### 2. Soften the explanation of coherent linear-hull interference
Observed coherent accumulation for specific enumerated low-round hulls: yes.  
General principle that keyless ARX hulls share sign because there are no round keys: no.

This is the biggest overstatement in the paper.

### 3. Tighten the language around quantum-cost conclusions
Phrases like:
- “proved quantitatively why X is mandatory”
- “every active oracle is above AES-128”

should be explicitly scoped to:
- the tested reversible implementations,
- the tested 2D lattice-surgery model,
- the tested layouts/search space.

The comparative claim is strong enough without pretending to be architecture-universal.

### 4. Clarify parameter-selection hygiene for the PNB experiments
State whether final \(\varepsilon_{\mathrm{joint}}\) numbers come from held-out runs or not. If not, say so and moderate the significance rhetoric.

### 5. Be clearer about trusted bases for DRAT-derived statements
The paper already distinguishes DRAT checking from proof-assistant proofs. Add one sentence that the exactness of the CNF generator/encoding is part of the trusted computational pipeline.

### 6. Reduce “sigma inflation” throughout
Many reported sigma values are enormous because sample sizes are enormous. This is not wrong, but it clutters the paper and can look like marketing. The more important quantities are:
- measured bias,
- shell counts,
- exact weights,
- and attack cost.

### 7. Keep the abstract under control
The abstract tries to say too much. Several claims that are acceptable in the body become slightly too absolute in the abstract.

---

## 4. What I would accept as the final scientific message

If revised properly, the paper makes a compelling case for the following claims:

1. **Black-box-equivalent design choices inside BLAKE3 can have sharply different white-box security behavior inside a hash-based signature scheme.**

2. **For the rejected 64-byte root-output design, the authors found concrete low-round cryptanalytic weaknesses, including validated PNB-style attacks.**

3. **Restricting secret-generation outputs to the 32-byte folded half eliminates the specific deterministic backward-inversion mechanism, and the paper presents substantial empirical evidence that the bad low-round behavior disappears.**

4. **For full 7-round BLAKE3f, the paper gives certified single-trail lower bounds and some exact low-round multi-trail spectra, with careful distinction between the two.**

5. **In a detailed 2D surface-code model with verified reversible circuits, physically compiled BLAKE3f oracle costs are higher than the tested AES baseline for the relevant active BLINCS preimage surfaces, and abstract log-depth arguments are misleading.**

Those claims I am willing to endorse.

---

## 5. Recommendation

### **MINOR REVISIONS**

I do **not** think this should be rejected as “just a companion dossier”. There is real science here. In fact, several pieces are stronger than what is usually accepted in mainstream crypto when it comes to experimental validation and physical cost modeling.

I also do **not** think it deserves “strong accept” in its current form, because a few central claims are overstated and the paper sometimes blurs:
- structural impossibility results,
- low-round exact observations,
- and full security conclusions.

With modest revisions focused on claim discipline, this is a strong acceptance-level paper.

---

## 6. Suggested concrete revisions

1. **Retitle Proposition 2** to emphasize “no unique deterministic backward reconstruction from folded outputs alone”.
2. **Rewrite the coherent-hull explanation** to say “observed constructive interference in the enumerated hulls” rather than implying a general same-sign theorem for keyless ARX.
3. **Add a short paragraph in the PNB section** explaining parameter-search methodology and whether replication data were held out.
4. **Add one sentence in the DRAT sections** explicitly naming the encoding generator as part of the trusted pipeline.
5. **Scope all 2D quantum conclusions** as model-dependent comparative results.
6. **Trim sigma-heavy phrasing** in the abstract and conclusion.
7. **Possibly shorten the abstract** and move some of the more aggressive quantitative slogans into the body.

---

## Final verdict

**MINOR REVISIONS**

A rare paper that actually earns attention: it finds a real design bug, fixes it, validates the fix, and provides useful methodology on both ARX analysis and physical quantum cost. The remaining issues are mostly about saying exactly what has and has not been proved.
