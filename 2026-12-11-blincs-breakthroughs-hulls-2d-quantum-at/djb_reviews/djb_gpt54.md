**Referee report on “White-Box Cryptanalysis, Quantum Cost Modeling, and Whole-System Design Analysis of BLINCS”**

**Verdict: REJECT**

This paper has one potentially interesting idea buried inside it—namely, that exposing the upper 32 bytes of the keyed BLAKE3 root block in certain zero-message secret-generation domains creates concrete reduced-round structure that disappears if one restricts to the folded lower half. Unfortunately, the manuscript goes far beyond what it actually establishes. It repeatedly upgrades limited reduced-round, single-trail, heuristic, or source-level statements into broad security conclusions (“immunity”, “past 128-bit security”, “closed structurally”, “certified”) that are not supported at CRYPTO/JoC standards.

The manuscript is also trying to be too many papers at once: reduced-round ARX cryptanalysis, scheme design audit, standard-model reduction, QROM lifting, multi-user preprocessing analysis, reversible-circuit cost modeling, fault attack analysis, embedded-systems engineering, and formal verification. In several of these areas, the treatment is not rigorous enough, and the paper’s tone does not match its actual evidentiary basis.

Below I explain the main problems in detail.

---

## 1. Summary of the main technical issue

The central technical overreach is this:

- The paper proves or measures some **specific reduced-round phenomena**.
- It then packages these as **scheme-level structural immunity**, **full-round security margin**, **QROM composition**, and **whole-system certification**.

That leap is not justified.

The strongest example is Proposition `pnb_immune`: the proposition shows only that folded output leaves a large preimage fiber for the final internal state. This is not a proof of “0 backward half-rounds” for PNB, splice-and-cut, MITM, or any other statistical/backward attack. PNB attacks do **not** require unique reconstruction of the entire pre-fold state. They work with partial guesses, biases, conditionings, and distributions. A cardinality argument on the fiber is nowhere near enough.

The same pattern occurs again in the full-round section: the paper proves lower bounds on **single-trail** weights in a particular model, then concludes “full-7-round security past 128 bits”. This is also not justified. Hull effects, clustering, carry coupling, and non-Markov behavior are exactly where ARX analyses fail if one stops at isolated-trail weights.

---

## 2. What is actually valuable here

To be fair, there are real strengths:

1. **The 64-byte-vs-32-byte keyed-output issue is interesting.**  
   The observation that the upper half exposes \(z_i=s_{i+8}\oplus h_i\), and that in zero-message secret-derivation domains this interacts badly with feedforward, is worth attention.

2. **The authors clearly invested real effort in tooling.**  
   SAT encodings, empirical sweeps, and proof scripts are useful engineering artifacts.

3. **The paper repeatedly emphasizes concrete call shapes.**  
   That is good. Many symmetric-security papers stay too abstract.

If the paper were narrowly recast as:

- a concrete analysis of keyed BLAKE3 call shapes used in a hash-based signature design,
- a warning against reading the upper XOF half in certain domains,
- some careful reduced-round evidence,

then I would be much more positive.

But that is not the current paper.

---

## 3. Major technical criticisms

## 3.1 The 64-byte vs 32-byte fold/PBN story is overstated

The reduced-round evidence against the rejected 64-byte design may well be real and interesting. But the positive side—the claim that the 32-byte-folded design is “universally immune” to backward PNB/MITM—is not established.

### Problem A: Proposition `pnb_immune` proves much less than claimed

The proposition says that observing
\[
y=(s_L\oplus s_R)[0:m)
\]
leaves a fiber of size \(2^{512-8m}\), hence one cannot uniquely reconstruct a pre-fold state without guessing at least 256 bits, and therefore backward PNB/MITM reach is “0 half-rounds”.

This is wrong as a security conclusion.

A large fiber does **not** imply:

- no useful backward propagation of constraints,
- no partial-state reconstruction,
- no guessed-subspace filtering,
- no statistical distinguisher conditioned on output bits,
- no splice-and-cut MITM with guessed middle states,
- no backward-neutral-bit effect.

All it implies is non-uniqueness of the full pre-fold state.

That is not the same thing.

You need an attack model and a formal impossibility result in that model. What you currently have is a cardinality fact. For PNB specifically, this is far too weak. PNB attacks do not demand deterministic inversion of the last half-round.

### Problem B: “0 backward half-rounds” is not a meaningful proven invariant here

Even if one accepts the proposition literally, the phrase “0 backward half-rounds” is marketing language masquerading as theorem language. One can still propagate equations or probability distributions backward through the final XOR relation; what disappears is only unique state recovery. Those are very different claims.

### Problem C: the positive evidence against the hardened variant is only shallow

For the hardened 32-byte variant, the paper reports:

- some DL/boomerang noise by HR=4/5,
- the lack of strong reduced-round signals in certain tests,
- the final-state fiber argument.

This is not a proof that future PNB-style or MITM attacks are impossible. At best it says the particular attacks tried did not extend.

The paper should say that.

---

## 3.2 The full-round “past 128-bit” claim is not supported

This is the most serious cryptanalytic overclaim.

The paper’s full-round section proves lower bounds on **single-trail** Wallén-style linear weights and Lipmaa–Moriai XOR-differential weights for sub-blocks, then adds them using Lemma 1. The paper itself later admits the limitation to single trails. But the abstract, introduction, conclusion, and wording throughout repeatedly treat these as if they establish meaningful full-round security margins.

They do not.

### Problem A: single-trail lower bounds do not bound hulls

For ARX ciphers/functions, the difference between:

- best single trail, and
- total hull correlation / total differential probability

can be enormous.

This is especially true when there are many combinatorially related trails. The paper’s statements such as

> “full-7-round single-trail bounds surpass 128-bit resistance”

and

> “\(W_{14}\ge 77\), \(\mathrm{cor}^2\le 2^{-154}\)”

invite the reader to hear “at least 128-bit security”. That is not what is proved.

You need a hull analysis or a theorem that the hull contribution is negligible. There is nothing like that here.

### Problem B: independent-round weight additivity is a model assumption, not reality

Lemma 1 is mathematically fine **inside the chosen trail model**: if you define a trail weight as a sum of local weights, then restrictions to subintervals add. No problem.

But the paper then uses this as a concrete security conclusion for BLAKE3f. That requires the local-weight model to meaningfully reflect the actual correlation/probability of the full-round behavior. In ARX, carries create dependence across rounds and across bit conditions. The paper is aware of this, but the “audits” do not solve it.

### Problem C: the “1,000-key Z3 carry-coupling audit” is nowhere near enough

Testing 1,000 random keys for satisfiability of selected zero-carry linearized 1-round trails does not validate full-round additive weight claims.

This is a tiny, highly selective experiment:
- only specific MSB trails,
- only 1 round,
- only 1000 keys,
- only satisfiability/unsatisfiability of the linearized model,
- no relation to total hull behavior.

This does not bridge the gap between a trail model and actual full-round correlations.

### Problem D: the empirical sweeps cannot see what the paper is claiming to certify

The largest empirical DL sweep is \(N=2^{30}\) pairs. That means the detection threshold is on the order of \(1/\sqrt{N}\), i.e. around \(2^{-15}\) up to constants. This is many, many orders of magnitude away from the claimed “\(2^{-77}\) correlation” or “\(2^{-118}\) differential probability” region.

So the paper’s empirical tests do not test the regime in which the claimed security margin lives.

### Problem E: one of the headline differential numbers is below 128 anyway

The paper repeatedly says “past 128 bits”, but for arbitrary nonzero \(\Delta y\) it reports
\[
D_{14} \ge 118 \text{ bits}.
\]
Even as a single-trail statement, that is not 128.

The paper is picking the best-looking number from a restricted case (\(m=0\), zero-output collision differential) and promoting it far too broadly.

---

## 3.3 The MITM barriers are weak and oversold

The `MSG_PERM` discussion is another example of overstating a weak structural observation.

The paper proves, roughly, that:
- the schedule consists of two 8-cycles,
- message words do not repeat slots across 7 rounds,
- every 3-round window connects all 16 message words in a dependency graph.

This is not a serious barrier against MITM, splice-and-cut, or rebound-style attacks.

MITM attacks do not require:
- slot repetition,
- disconnected dependency graphs,
- or complete separability of message words.

They exploit partial-state decompositions, neutral spaces, internal matching conditions, and probabilistic joins. A graph-connectivity statement over message-word dependencies is much too coarse to rule these out.

The manuscript should say:
- “we prove no trivial decomposition of the specific form X”  
not
- “this structurally blocks MITM”.

Right now the language is much stronger than the result.

---

## 3.4 The direct-wire `0xA` analysis does not justify the claims being made

The “direct-wire” surface is actually one of the more interesting scheme-level concerns: if some WOTS-MT chains are unhashed, then adversarially chosen signature words feed directly into a 64-byte fold compression against a 128-bit target. Fine.

But the paper’s response is not enough.

### Problem A: collision-differential lower bounds at HR=3/4 are not a preimage argument

The paper cites:
- \(\ge 19\) bits at HR=3,
- \(\ge 21\) bits at HR=4

for local collision-differential weights under \(\Delta y=0\).

This does not establish resistance of the 7-round, 512-to-128 map to preimage, second-preimage, or target-collision attacks.

A 21-bit local differential barrier after 4 half-rounds is simply not close to what one would want to claim as “closing” this surface.

### Problem B: the relevant attack target is not “low-weight collision differential”

The adversary here wants to hit an honest target node or produce an equivalent path/root. That is a target-preimage / second-preimage style problem, not merely a random local-collision problem. Your bounds are about a very specific narrow attack class.

### Problem C: the paper’s own taxonomy says this surface is a direct T4 forgery path

Exactly. Then why is the evidence here so weak? If the direct-wire surface is that important, it deserves either:
- a formal reduction to the underlying assumption used by the scheme, or
- a much more focused and honest statement that only some narrow local attacks were tested.

---

## 3.5 The 18-class taxonomy is not publication-quality cryptography

Table 2 is mostly a security-marketing taxonomy. It is not a theorem, not a reduction, and not a compelling scientific contribution.

Problems include:

- the classes are not cleanly defined,
- the tier assignments are often heuristic,
- the escalation conditions are informal,
- some entries mix “reduction falsified” with “scheme broken” without precise attack models,
- several claims are debatable.

Examples:

1. **Class 2 keyed chosen-pair CR = “T0/T2”**.  
   The paper says chosen-pair CR attacks are irrelevant because the reduction is CR-free. But scheme-level collision attacks can still matter if they interact with honest targets, tree nodes, chain substitutions, or parsing structure. “CR-free reduction” does not automatically mean “scheme immune to collisions”.

2. **Class 5 boomerang = T0**.  
   “No direct reduction break” is not the same as “structurally immune”. Chosen-input boomerangs on public keyed domains may well have compositional consequences in multi-target settings.

3. **Class 16 slide/invariant-subspace = T2/T3**.  
   The argument boils down to “expected number of slide pairs under a random permutation is tiny”. That is not a proof that structure-specific slides do not exist.

4. **Class 18 quantum = T2/T4**.  
   Again, this ignores multi-target and collision variants except by brief mention.

This taxonomy should be dropped or drastically toned down. At present it reads as a long advertisement for the design rather than a rigorous cryptographic analysis.

---

## 3.6 “11 clear half-rounds” is not a security metric

Table 5 introduces “Clear HR” as \(14 - \max(\text{detected HR})\). This is not a standard or meaningful security measure. Distinguishers/differentials/cubes/boomerangs are incomparable. Subtracting their reduced-round reach from the total number of half-rounds and presenting the result as a margin is numerology.

This is especially misleading in a paper that repeatedly criticizes hand-wavy security claims.

---

## 4. Reduction/QROM/verifying-key/FORS issues

## 4.1 Proposition 1 (Tree-PRF) is a sketch, not a theorem

The “proof sketch” of the tree-PRF bound is not adequate for a paper that repeatedly advertises formal rigor.

Specific issues:

1. **The assumptions are not cleanly formalized.**  
   \(\InSec^{\mu\text{-}\mathsf{PRF}_{\mathrm{outer}}}\) and \(\InSec^{\mu\text{-}\mathsf{PRF}_{\mathrm{cont}}}\) are introduced ad hoc. The exact oracles, key spaces, and adversarial interfaces are not spelled out precisely enough.

2. **The BCK-style hybrid is hand-waved.**  
   BLAKE3 tree hashing is not a textbook serial cascade under a single independent key. Internal chaining values are derived values, not independent random keys. If you want to reduce “continuation keyed by internal CVs” to PRF security of \(\fB\), you need a careful game hop sequence. The sketch does not provide one.

3. **The birthday term \(\binom{\sigma_{\mathrm{int}}}{2}/2^{256}\) is unmotivated.**  
   Are the internal CVs really being treated as independent uniform points after the prior hybrids? If so, say exactly how. If not, this term is not justified.

4. **The repeated-\(\mathsf{opt\_rand}\) discussion is sloppy.**  
   The sketch says that even if \(\mathsf{opt\_rand}\) silently repeats, “\(K_{\mathrm{salt}}\) remains secret and pseudorandom” and one gets an analogous bound under static user keys. That is a much harder multi-query setting and absolutely not an “analogous” bound without major extra work. It also undercuts later engineering claims about silent-RNG repetition resilience.

This section is not ready.

---

## 4.2 The QROM section is not a proof and not a convincing proof sketch

The QROM composition subsection is substantially weaker than the rhetoric around it.

### Problem A: “straight-line and stateless” is not enough

The manuscript says that because the classical reduction is straight-line and stateless across hash calls, “standard online lifting” maps it into a QROM term.

This is far too glib. QROM lifting is delicate. The issues are not only rewinding and reprogramming; one also needs a careful statement of what the reduction does to quantum queries, how challenges are embedded, how measurement is avoided, and how the multi-user/multi-function composition works.

This section does not provide that.

### Problem B: the cited terms are not actually derived for this scheme

The big-O terms
\[
O((Q+1)^2/2^N),\quad O((Q+1)^2p_{\mathrm{FORS}}),\quad O(UQ^2/2^{256})
\]
are presented as if they naturally combine into a forging bound. They do not, unless one proves:
- a decomposition of the forging event into these games,
- exact constants,
- exact interfaces,
- no double counting or missing terms.

The paper does not do this.

### Problem C: the treatment of \(\SMUD\) is incomplete

The paper says it retains \(\SMUD\) as an explicit assumption in the QROM sketch. Fine. But then the claimed “QROM composition” is incomplete by the paper’s own admission. It should not be advertised as a system-level QROM certification.

### Problem D: multi-target quantum search is underdeveloped

Given \(U=10^{15}\) users and many exposed public targets, multi-target quantum search effects are central. The manuscript mentions some of them in words but does not integrate them cleanly into the QROM or circuit-cost story.

---

## 4.3 The 48-byte verifying-key argument is not rigorous enough

This part is more plausible than some others, but still not convincing as written.

### Problem A: the CDGS salted-oracle theorem is being used very loosely

The manuscript claims a bound \(O(UST/2^{256}+T/2^{128})\) “under Coretti--Dodis--Guo--Steinberger’s salted-oracle theorem”. But the scheme’s use of \(P_u\) is not obviously the theorem’s model. \(P_u\) is not simply a salt appended to an otherwise random oracle query; it is used as a public chaining/key input across many structured compression calls.

You need an exact mapping from scheme calls to the theorem’s interface.

### Problem B: “no reduction-visible loss” is not a meaningful standard

The fact that the reduction already bottlenecks at 128-bit nodes does not mean the 16-byte top root needs no further argument. It just means widening the root alone cannot increase the final bound. That is not the same as proving the 48-byte VK choice is harmless under preprocessing or multi-target attacks.

### Problem C: the numerical example is not reassuring

At \(U=10^{15}\), \(S=T=2^{80}\), the paper highlights \(UST/2^{256}\approx 2^{-46.2}\). But there is also the \(T/2^{128}=2^{-48}\) term, same ballpark. Those are not “defeating rainbow-table precomputation” in any meaningful theorem-ready sense without constants and exact modeling.

---

## 4.4 The FORS overrun claims need a much more honest attack model

The paper repeatedly markets “graceful degradation”:
- \(2^{-133.05}\) at budget,
- \(2^{-69.65}\) after \(100\times\) overrun.

This is not obviously the right security metric, and even if it is, the presentation is too optimistic.

### Questions the paper does not resolve:
1. Is the occupancy calculation the right model for the best classical multi-target attack?
2. What memory is required?
3. What batching or precomputation can be shared across users?
4. What is the chosen-message capability?
5. What is the actual cost to search over messages and salts?
6. What happens when combining occupancy with structural weaknesses of \(H_{\mathrm{msg}}\) or with public \(P\)-keyed nodes?

Also, 69.65 bits multi-user security after overrun is not “gradual degradation” in any reassuring sense. It is a catastrophic drop relative to the 128-bit target. The paper eventually admits that 100x overrun is unsafe against CRQC; I would go further and say the manuscript should stop marketing this as a feature.

---

## 5. Quantum cost modeling problems

This section has some value as an internal engineering estimate, but not as a cryptographic result at the level claimed.

## 5.1 The modeling omits dominant real costs

The paper does mention that the surface-code estimate excludes magic-state factories. Good. But then the table still presents physical qubit counts and durations with absurd precision.

What is missing or drastically simplified:

- factory footprint,
- routing and communication,
- layout constraints,
- measurement latency,
- classical feed-forward,
- memory bandwidth,
- long-range interconnect,
- QRAM-like assumptions for multi-target/collision attacks,
- architecture dependence of adder decomposition.

These omissions are not small details. They dominate the realism gap.

## 5.2 The comparison to AES-128 is too strong

The manuscript says BLAKE3f inversion is “comparable to or above AES-128” under this model. That is perhaps true in a very narrow logical-oracle sense with these chosen adders and this chosen depth cap. But the paper presents it as if this is a robust, system-level quantum security comparison. It is not.

At minimum, this needs much stronger caveating:
- same abstract target size does not imply same attack surface,
- the chosen oracle decomposition is only one among many,
- width/depth tradeoffs are architecture-specific,
- the omitted overheads are huge.

## 5.3 Multi-target, batch, and collision quantum attacks are not integrated

This is one of the paper’s recurring blind spots. For a signature scheme with many public targets and many users, the relevant quantum attack is often not single-target preimage of one primitive call.

Missing or underdeveloped:

- multi-target Grover speedups across many public nodes/users,
- quantum collision attacks where collisions matter,
- BHT-style attacks and their memory assumptions,
- claw-finding variants,
- time-memory-depth tradeoffs.

The paper occasionally mentions these, but the final security narrative still revolves around single-target primitive inversion tables.

## 5.4 The “2.4 years” column is mostly an artifact of fixing MAXDEPTH

The fixed-duration entries at \(\mathsf{MAXDEPTH}=2^{40}\) are not informative. They mainly reflect the chosen depth cap. This contributes to the false impression of physical concreteness.

---

## 6. WOTS-MT fault hardening and engineering claims

## 6.1 The WOTS-MT fault-hardening result is narrow and oversold

The paper analyzes a very specific transient fault model: one leaf signs \(r\ge 2\) digests, and then computes the exact probability that a new digest lies below the coordinatewise max envelope.

That is a legitimate calculation. But the paper then sells this as broad “automatic fault hardening” over FIPS 205 WOTS+.

That is too broad.

### Limitations:
- It is one fault model, not fault resistance in general.
- It does not cover targeted glitching of chain computation, cache/state rollback, skipped checks, or selective corruption.
- The comparison to FIPS 205 WOTS+ is parameter-sensitive and not obviously apples-to-apples at the scheme level.
- Average-case random-pair numbers are much less relevant than attacker-influenced or worst-case faults.

There is a useful observation here, but it needs to be framed honestly.

## 6.2 The multi-chunk `PARENT`-node scaling discussion is heuristic

The statement that repeated \((K_{\mathrm{msg}},t=0,b=64,\mathrm{flags}=0x14)\) internal parent nodes support a multi-target second-preimage scaling of roughly \(2^{256-k}\) classical / \(2^{(256-k)/2}\) quantum is not derived rigorously. It reads like a rule of thumb, not a theorem. That is fine if presented as such, but not as part of a “certification”.

## 6.3 The side-channel, cache-integrity, and crash-only claims are not substantiated

The paper says:
- constant-time secret operations,
- cache-path integrity checks,
- crash-only contract,
- ARX masking or key isolation where side channels are in scope.

These are engineering desiderata, not analyzed results.

Missing:
- actual side-channel measurements,
- fault-injection experiments,
- compiler-level constant-time verification,
- rollback/freshness analysis for cached subtrees,
- storage threat model,
- microarchitectural leakage discussion.

Also, the paper’s wording around RNG issues is sloppy. “Fail-closed RNG abort” does not address **silent repetition**. If the RNG repeats without reporting failure, abort logic is irrelevant. The paper sometimes seems to understand this, and sometimes claims resilience anyway.

---

## 7. Formalization: what is proved, and what is not

The formalization is the part most likely to impress non-specialists, so it needs especially careful interpretation.

## 7.1 The formalization proves theorems in the chosen model; it does not validate the security narrative

Dual-kernel formalization is nice. But it only proves what was formalized.

In particular, it does **not** rescue:
- the overstrong interpretation of Proposition `pnb_immune`,
- the leap from single-trail weights to “128-bit security”,
- the heuristic taxonomy,
- the QROM sketch.

Mechanizing a weak theorem does not make it strong.

## 7.2 The Link-3 verifier result is source-level/manual, not implementation-level

The manuscript does eventually admit this, but the abstract/introduction framing is too grand.

What is apparently proved:
- a Lean model of a line-by-line translation of a Rust verifier source file
- agrees with a high-level verifier specification under abstract compression oracles.

What is **not** proved:
- correctness of the actual compiled binary,
- correctness of the hash implementation (`blake3-servil-core` is explicitly outside the proof),
- correctness of the compiler,
- absence of side channels,
- constant-time behavior,
- memory-access leakage properties,
- integration with serialization/I/O code,
- signer correctness.

This is a useful source-level equivalence proof, not “whole-system formal verification”.

## 7.3 “0 sorry”, “dual SHA-256 and BLAKE3 pinned”, etc. are not scientific results

These are reproducibility/process notes, not cryptographic contributions. The manuscript leans too heavily on them rhetorically.

---

## 8. Additional technical comments

### 8.1 The paper’s self-description as “standard-model and QROM security reduction without collision resistance” needs more caution
The reduction surface may avoid explicit CR assumptions, but that does not mean collisions are irrelevant to actual scheme security. In complex structured hash-based constructions, collision-like phenomena can re-enter through target matching, subtree substitution, or occupancy amplification.

### 8.2 The “known-key \(\SMUD\)” assumption is not made compelling
The empirical 64-key sweep at \(2^{24}\) samples per key says very little about the absence of subtle biases. Again, the detectable regime is far from cryptographic security levels.

### 8.3 The paper often confuses “no attack found in tested family” with “structurally closed”
This is visible in multiple sections and needs systematic repair.

### 8.4 The manuscript relies heavily on companion documents
For a top-tier submission, the key theorem statements and proof ideas needed for evaluation must be in the paper itself. Here, too much is delegated to companion documents or archives.

---

## 9. What I would require for a future version

If the authors want a serious chance at publication, the paper needs a major reduction in scope and a major increase in rigor.

### Minimum changes:
1. **Remove or drastically weaken the “immunity/certification” language.**
2. **Replace Proposition `pnb_immune` with a precise, modest statement** about non-unique pre-fold state recovery, and stop claiming this proves PNB/MITM immunity.
3. **State clearly that the full-round bounds are single-trail-only** and do not imply hull bounds or 128-bit security.
4. **Delete “Clear HR”** and similar invented metrics.
5. **Shrink or remove the 18-class taxonomy** unless it is turned into actual theorems or precise attack reductions.
6. **Either provide a real QROM proof or remove the QROM-security narrative.**
7. **Tighten the Tree-PRF proof** with exact games and exact assumptions.
8. **Separate the formal-verification claims from the cryptographic claims.**
9. **Tone down the quantum section** to “illustrative logical-resource estimates under a specific reversible model”, not system-level security conclusions.

### The paper that might be publishable:
A narrower paper focused on:
- the upper-half-output hazard in keyed BLAKE3 secret-derivation domains,
- careful reduced-round evidence,
- a concrete design rule for safe keyed-output extraction,
could be worthwhile.

The current paper is not.

---

## 10. Ranked list of the most important flaws

1. **The folded-state “PNB/MITM immunity” proposition does not prove what the paper claims.**  
   Large preimage fibers do not imply no backward statistical attacks.

2. **The full-round “past 128-bit security” claim is unsupported.**  
   Single-trail lower bounds under additive-weight models do not bound hulls, clustering, or true ARX behavior.

3. **The QROM section is not a proof and not an adequate proof sketch.**  
   “Straight-line and stateless” is not enough; the composition is hand-wavy.

4. **The Tree-PRF reduction is under-specified and not rigorous enough.**  
   The treatment of internal chaining values and repeated \(\mathsf{opt\_rand}\) is especially weak.

5. **The quantum-resource section has serious realism gaps and false precision.**  
   Missing factories/communication/multi-target effects undermine the security narrative.

6. **The direct-wire `0xA` argument is too weak for the importance assigned to it.**  
   Low-round collision-differential barriers are not target-preimage security.

7. **The 18-class taxonomy is mostly non-rigorous security marketing.**

8. **The formalization is oversold.**  
   It proves source/model statements, not implementation-level or scheme-level security.

9. **The paper is too broad and diffuse.**  
   Too many topics, not enough depth where rigor is actually needed.

---

## 11. Final recommendation

**REJECT**

There is interesting material here, especially the warning about upper-half keyed BLAKE3 output in these secret-generation domains. But the paper, as submitted, repeatedly draws conclusions much stronger than the evidence supports. For a CRYPTO or Journal of Cryptology paper, the standards for claims about “immunity”, “full-round security margin”, “QROM composition”, and “whole-system certification” are much higher than what is delivered here. The manuscript needs a complete rethink of scope and claim discipline before it is publishable.
