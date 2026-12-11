# Referee Report: "White-Box Cryptanalysis, Quantum Cost Modeling, and Whole-System Design Analysis of BLINCS"

**Venue:** CRYPTO / Journal of Cryptology
**Verdict:** MAJOR REVISIONS (borderline REJECT)

---

## Summary

The paper opens the ARX internals of 7-round BLAKE3 as instantiated inside a new stateless hash-based signature scheme called BLINCS (SLINCS-128[BLAKE3]). The central narrative: black-box reductions cannot distinguish design choices whose concrete margins differ, so white-box analysis is needed. The main results are (1) showing that reading 64 bytes (unfolded) from BLAKE3's root output enables PNB attacks through 3 rounds while 32-byte folded output does not, (2) SAT-certified sub-block single-trail weight bounds claimed to exceed 128-bit security over all 7 rounds, (3) reversible-circuit Grover cost estimates, (4) WOTS-MT fault hardening claims, and (5) a dual-kernel Lean 4 / HOL Light formalization. The engineering effort is substantial. However, the paper has serious analytical gaps, unstated assumptions elevated to theorems, and presentation choices that conflate marketing with science.

---

## 1. The 64-byte vs. 32-byte Fold / PNB Analysis (§5.5)

**What is actually shown.** The PNB attack on the *rejected* 64-byte XOF candidate is the paper's headline. The 2.5-round attack ($\text{Time}=2^{83.43}$) is verified end-to-end on 5 keys. The 3.0-round attack ($\text{Time}=2^{177.12}$) is not verified end-to-end—only the joint backward correlation $\varepsilon_a = 0.00355$ at $7.27\sigma$ is measured. At $7.27\sigma$ on $N=2^{22}$ samples, this is a marginal measurement; repeating at $N=2^{28}$ would be trivial on the claimed hardware and would substantially strengthen or refute the claim. The paper does not explain why this was not done.

**The bit-independence problem.** The paper correctly notes it measures "exact simultaneous joint backward correlation" rather than assuming bit independence, which is good. However, the complexity estimate $\text{Time} = 2^{m_{\text{sig}}} / \varepsilon_a^2$ assumes the standard Aumasson et al. PNB framework where the forward distinguisher $\varepsilon_d$ and backward correlation $\varepsilon_a$ compose multiplicatively. The paper does not verify this composition for BLAKE3f—it simply imports the ChaCha formula. For BLAKE3, where the feedforward structure differs fundamentally (XOR vs. modular addition in ChaCha), this deserves explicit justification or at minimum an acknowledgment that the complexity formula is heuristic.

**Proposition 2 (PNB immunity of folded output).** The proposition states that the fiber $\mathcal{F}(y)$ has cardinality $2^{512-8m} \geq 2^{256}$ and therefore "no backward quarter-round can be uniquely reconstructed." This is *trivially true as stated*—it is a counting argument about the XOR fold—but the claimed consequence ("0 backward half-rounds") overstates what is proven. PNB attacks do not require *unique* reconstruction; they require only that enough bits of the pre-fold state are *statistically correlated* with the output under the key distribution. What Proposition 2 actually rules out is *deterministic* backward inversion. It does not rule out statistical backward correlations through the fold if any linear or differential structure leaks through the XOR. The paper conflates "fiber size $2^{256}$" with "zero statistical backward information," which is not the same thing.

Concretely: for folded output $y_i = s_i \oplus s_{i+8}$, an attacker who guesses $s_{i+8}$ (or some bits thereof) can invert backward. The proposition's force depends entirely on the claim that $s_{i+8}$ is uniformly unknown. But on secret-key domains 0x4/0x8 where $h = \text{sk}_{\text{seed}}$, a key-recovery attacker is *trying to learn* $h$—and $s_{8..15}$ after 7 rounds depends on $h$ in a structured way. The proposition only says the *output alone* doesn't pin down $s_R$; it does not address whether partial key guesses reduce the fiber. This is a crucial distinction the paper elides.

---

## 2. Lemma 1: Sub-Block Super-Additivity

This is the backbone of the full-7-round claims. The lemma says: partition the 14 half-rounds into consecutive blocks; a valid trail's total weight is at least the sum of sub-block minima.

**What it actually proves.** For a *single* trail under independent-round weight additivity (Wallén linear or Lipmaa-Moriai differential), the additive decomposition is trivially correct—it is just the triangle inequality applied to a partition. The lemma is stated as if it is a deep result but it is essentially a tautology for single-trail weights.

**What it does NOT prove.** The paper acknowledges (Remark 1) that single-trail bounds do not bound:

- **Differential/linear hulls:** Multiple trails with the same input/output masks can constructively interfere. For ARX ciphers, hull effects are known to be significant (see e.g., Beierle-Leander-Todo, the paper's own reference [BLT20]). The claim "$\text{cor}^2 \leq 2^{-154}$" is a *single-trail* bound, not a hull bound. The paper's $N=2^{30}$ sweeps showing "no significant deviation at HR≥4/5" are consistent with $2^{-154}$ but cannot distinguish $2^{-130}$ from noise—$2^{30}$ samples detect bias only down to roughly $2^{-15}$. This is a 100+ bit gap between what the experiments test and what the trail bound claims.

- **Key-dependent carry coupling:** The 1,000-key Z3 audit is for *1-round* zero-carry trails only. Extending carry coupling analysis to 7 rounds is computationally infeasible with current tools, and the paper does not claim otherwise, but the top-line claim "$W_{14} \geq 77$" is then presented without adequate caveat in the abstract and conclusion. A reader could easily misunderstand this as a 154-bit *security bound* rather than a single-trail lower bound.

- **Clustering and related-key effects:** BLAKE3's message schedule $\sigma$ couples rounds, potentially creating trail clusters that share sub-block optima. The additive partition assumes the sub-blocks are "decoupled" at their boundaries, but the intermediate state at the partition point is constrained to be non-zero (since each half-round is a bijection). The minimum-weight sub-block trail may use a boundary state that is incompatible with the minimum-weight trail in the adjacent sub-block. This means the true 7-round minimum *could* be lower than the sum of sub-block minima if the boundary constraints propagate poorly—except that the sub-block bounds are *unconstrained* at boundaries, so the bound is valid but potentially very loose. The paper should quantify this looseness: the first satisfiable 4-HR trail appears at weight 36 (linear) vs. the bound of 20, suggesting the sub-block decomposition loses roughly 44% of the weight per block.

**The differential collision bound $D_{14,\text{coll}} \geq 128$ bits.** This is specifically for the $m=0$ domain (0x4/0x8) with $\Delta y_{0..7} = 0$. The partition used is $2+4+4+4$ half-rounds, giving $37 + 2 \times 27 + 37... $wait, the paper gives $58 + 2 \times 27 + 16 = 128$. Let me check: $D_{R0-R1}(4) + 2D_{\text{free}}(4) + D_{\text{outZero256}}(2) = 58 + 54 + 16 = 128$. This is *exactly* 128 bits—not "past" 128 bits. And for arbitrary non-zero $\Delta y$: $D_{14} \geq 118$ bits, which is *below* 128 bits. The abstract's claim of "surpass 128-bit resistance" is misleading for the differential case; only the $\Delta y = 0$ collision case hits exactly 128, and the general case is 10 bits short.

---

## 3. MSG_PERM MITM Barriers and 0xA Collision Resistance

**MSG_PERM connectivity.** The paper claims every 3-round window connects all 16 message words into one component and that this is mechanically proved. This is a property of the permutation $\sigma$, not of BLAKE3f itself. The MITM barrier argument needs to show that an attacker cannot split the state at some intermediate round into independently solvable halves. The permutation connectivity is necessary but not sufficient; the actual MITM cost depends on the state-splitting possibilities *given the ARX structure*, not just the message schedule graph.

**0xA collision-differential at HR=4: $\geq 21$ bits.** This means the minimum weight collision differential through 2 full rounds of BLAKE3 on the QuadFold call shape (all 512 message bits active) is only 21 bits. At $2^{21}$, this is a *very low* barrier—only 7 half-rounds of margin remain, and the full-round extension of this bound is not provided. The paper's sub-block decomposition cannot help here because the 0xA call has $b=64$ (all message words active), so the Round-0 cliff is at weight 1. The paper does not provide a full-7-round collision bound on 0xA; this is a significant omission given that 0xA is a direct WOTS forgery surface (the "direct-wire $v[c]=0$" case).

---

## 4. The 18-Class Taxonomy (§4)

This is architecturally useful but analytically vacuous. The taxonomy is a heuristic ("not a formal reduction" as the paper admits), yet it occupies substantial real estate and is used to drive design decisions. Many tier assignments rest on vague escalation conditions. For example, Class 5 (boomerang) is T0 because "chosen-input quartets neither break uniform-input SM-UD nor invert fixed targets"—but this is a *property of current boomerang techniques*, not a proven structural immunity. The distinction between T0 and T1 for Class 7 rests on whether a differential distinguisher translates to uniform-input bias, which is exactly the open question that white-box analysis should answer rather than assume away.

---

## 5. Tree-PRF Reduction (Proposition 1) and QROM Sketch (§3.2)

**Proposition 1.** The BCK cascade hybrid for multi-chunk messages is standard. However, the bound includes the term $\binom{\sigma_{\text{int}}}{2}/2^{256}$ for internal CV collisions but does not account for the structural property that BLAKE3's tree hashing produces *identical* compression parameters $(K, t=0, b=64, \text{flags}=0x14)$ across all internal PARENT nodes of a balanced tree (as the paper itself notes in §7). This means the multi-target second-preimage surface on PARENT nodes is not captured by the collision term alone—it requires an explicit multi-target preimage term scaling as $\sigma_{\text{int}}/2^{256}$ (single-target) or worse if the attacker can target any of $2^k - 1$ PARENT nodes simultaneously. The paper acknowledges this in §7 but not in Proposition 1.

**QROM sketch.** This is explicitly deferred ("deferred for full mechanization") and is therefore not a result of this paper. The sketch cites HRS16 for unique-tweak confinement but does not verify that BLINCS's tweak structure satisfies HRS16's requirements (specifically, that the per-target public tweak $(P_u, t)$ is *injective* across targets, which requires that no two reduction targets share the same $(P_u, t)$—true by construction for different users but needing argument within a single user's tree).

**SM-UD as an explicit assumption.** The paper retains SM-UD as an assumption because $(1-2^{-N})^{2^N} \approx 1/e$ of outputs lack preimages. This is an honest observation, but the QROM status of SM-UD for ARX constructions is completely open. The paper's 64-key empirical sweep (§5.2) showing no $5\sigma$ deviation past HR=2 on $2^{24}$ samples cannot meaningfully constrain a bias of order $2^{-128}$.

---

## 6. 48-Byte Verifying Key (§3.3)

The argument that 16-byte $\text{root}_{16}$ creates no bottleneck below the existing 128-bit internal-node width is correct *given* that the scheme's security is already limited to 128 bits by the internal tree. The CDGS18 preprocessing bound is cited correctly. However, the paper does not address whether the 16-byte root enables *offline enumeration* of valid-looking public keys (there are only $2^{128}$ possible roots for a given $P$), which could matter for certificate-based systems where public-key validity is checked.

---

## 7. CRQC / Grover Cost Modeling (§6)

**Reversible-circuit counting.** The paper counts 32-bit modular additions per BLAKE3f call correctly ($224 + 7k$ for $k$ nonzero message words). The four adder constructions are cited appropriately.

**Critical issue: the "CSA+CLA optimistic bound."** The paper's lowest-cost estimate fuses 3-operand additions into carry-save + CLA, claiming this cuts the sequential addition chain. However:

1. The carry-save layer produces *two* 32-bit words (sum + carry), and the subsequent CLA must propagate the carry chain of the *result*—the CSA does not eliminate the CLA's depth, it only reduces the number of sequential CLAs. The paper's TD_or = 1,386 (vs. 3,486 for Gidney ripple) is plausible but the paper provides no reversible circuit or even pseudocode for this construction. This is a hand-waved estimate presented alongside rigorous Gidney/Cuccaro numbers.

2. The paper's comparison to AES-128 uses Jaques et al.'s "shallow GF($2^8$) S-box" at TD=720, but that construction has been criticized for underestimating routing overhead. The comparison "$\text{BLAKE3f}$ comparable to or above AES-128" is therefore comparing two optimistic estimates and drawing a conclusion that could go either way with realistic routing.

**Missing: quantum collision attacks.** The paper models only Grover preimage search. For 128-bit internal nodes, the BHT quantum collision algorithm achieves $O(2^{128/3}) \approx 2^{42.7}$ query complexity (with $2^{42.7}$ qubits of quantum memory). Under MAXDEPTH constraints and with realistic memory costs, the picture changes, but the paper does not analyze this at all. For the 128-bit tree nodes, quantum collision finding is potentially more relevant than preimage finding, especially since the paper's own §4 identifies collision-based forgery paths (Class 2).

**Missing: multi-target quantum search.** With $U = 10^{15}$ users and $2^{30}$ leaves per user, there are $\sim 2^{80}$ independent 128-bit targets. Under Grover multi-target search, this reduces the query complexity to $O(2^{(128-80)/2}) = O(2^{24})$—trivially breakable. The paper's quantum FORS analysis partially addresses this but only for FORS cover density, not for tree-node multi-target preimage. The §7 "constant-tweak key-search floor" analysis gives $2^{104.59}$ quantum for 256-bit sk_seed, but does not address multi-target preimage on 128-bit nodes.

---

## 8. WOTS-MT Fault Hardening

The fault-hardening comparison against FIPS 205 WOTS+ is well-executed within its model (uniform random fault pairs). The +23–29.5 bit improvement is convincing for single transient faults producing exactly 2 signatures per leaf.

**However:** The model assumes the fault produces *uniformly random* second digests. A targeted fault (e.g., one that forces specific chain values to 0 or maximizes envelope overlap) could be much worse. The paper's extreme-pair test ($\texttt{0x00}^{16}$ vs. $\texttt{0xFF}^{16}$) partially addresses this but is not a worst-case analysis over all possible fault models. For FIPS 205, the worst case is well-understood ($w=16$ chains, single digit flip $14 \to 15$ gives almost-free forgery); for WOTS-MT with $w=5$ and fixed-type constraints, the worst case is less obvious and deserves analysis beyond random sampling.

---

## 9. Formal Verification (§5.7)

**What is proven.** The 117 theorems cover: quarter-round bijectivity, domain disjointness, Proposition 2 (fiber cardinality), Lemma 1 (trail additivity), $\sigma$-connectivity, three KAT vectors, and the Rust verifier algorithmic equivalence (40 theorems).

**What is NOT proven.** 

1. The SAT/DRAT bounds are *not* inside the proof assistant. The formal proofs verify structural properties (bijectivity, connectivity, fiber sizes); the actual numeric bounds ($W_{\text{free}}(4) \geq 20$, etc.) come from external SAT solvers checked by drat-trim. The paper's dual-hashing of DRAT proofs is good engineering practice but is not formal verification in the proof-assistant sense.

2. The Link-3 Rust proofs verify "Lean's line-by-line algorithmic translation of lib.rs rather than the compiled machine binary." The paper acknowledges this gap honestly, but it means the formal verification does not cover: (a) the BLAKE3 compression function implementation (`blake3-servil-core`), (b) compiler correctness (rustc), (c) constant-time execution, (d) memory safety of any unsafe code in dependencies. For a paper targeting "whole-system design analysis," these are significant gaps.

3. No formal connection between the SAT-encoded Wallén/Lipmaa-Moriai models and the actual BLAKE3 round function. The SAT encoding could have bugs; the paper trusts it by construction and by KAT checking, which is reasonable engineering but not formal verification.

---

## 10. Presentation and Scope Concerns

- The paper is simultaneously a design rationale, cryptanalysis paper, quantum cost model, formal verification report, and system engineering document. This breadth comes at the cost of depth: none of the five topics receives the treatment expected at CRYPTO. The PNB analysis is the strongest contribution but attacks a *rejected* design variant, making it a cautionary tale rather than a novel cryptanalytic result.

- The paper repeatedly emphasizes "black-box reductions can't see this"—but this is a truism for *any* instantiated scheme. Every AES-based or SHA-based protocol faces the same gap. The novelty claim needs to be more specific about what is learned about BLAKE3 that was not previously known.

- The paper is written by a member of the design team ("this white-box audit was performed alongside the specification team"). This is transparently disclosed but raises the question: who is the intended external audience? A CRYPTO paper should present results that advance the community's understanding, not primarily validate a specific product.

- At 25+ dense pages, the paper exceeds reasonable length for a conference submission and would need significant trimming.

---

## Ranked List of Most Important Flaws

1. **Single-trail bounds presented as security bounds.** The headline claims ($W_{14} \geq 77$, $\text{cor}^2 \leq 2^{-154}$) are single-trail lower bounds, not hull/clustering bounds. The 100+ bit gap between what experiments can test ($\sim 2^{-15}$ bias) and what the trail bounds claim ($2^{-154}$) is unbridged. This is the paper's most serious analytical gap.

2. **Proposition 2 overclaims.** "0 backward half-rounds" of PNB reach is proven only for deterministic inversion, not statistical correlation through the fold. The proposition should be stated precisely as a fiber-cardinality bound with an explicit caveat.

3. **Missing full-7-round bound on 0xA QuadFold collision differential.** The direct WOTS forgery surface (all 512 message bits active, $v[c]=0$) has only a 2-round collision bound ($\geq 21$ bits at HR=4). No 7-round bound is provided.

4. **No quantum collision analysis.** BHT collision finding on 128-bit nodes is potentially the dominant quantum threat and is completely unanalyzed under MAXDEPTH.

5. **Multi-target quantum preimage on 128-bit nodes unaddressed.** With $\sim 2^{80}$ targets across the user/leaf space, Grover multi-target preimage could be devastating.

6. **CSA+CLA reversible circuit is hand-waved.** No circuit, no pseudocode, no formal gate count—just a claimed T-depth used in the headline comparison against AES-128.

7. **QROM sketch is not a result.** It is explicitly deferred to a companion paper and cannot be evaluated here.

8. **The principal "attack" is on a rejected design variant.** The PNB result on 64-byte XOF is interesting but its impact is entirely historical—it validates a design decision already made. No new attack on the *deployed* (r2) design is presented.

9. **Formal verification does not cover the actual crypto implementation** (blake3-servil-core), only the WOTS/FORS scheduling logic in the verifier wrapper.

10. **Scope and presentation.** The paper tries to be five papers at once and succeeds at none with the depth expected at CRYPTO.

---

## Verdict: MAJOR REVISIONS

The paper documents substantial and careful engineering work. The PNB analysis of the 64-byte XOF variant is a genuine (if historically resolved) cryptanalytic contribution. The SAT-based sub-block bounds, while limited to single trails, represent useful concrete analysis of BLAKE3's round function. However, the gap between single-trail bounds and actual security, the overclaiming in Proposition 2, the missing quantum collision/multi-target analysis, the unsubstantiated CSA+CLA circuit, and the unfocused scope prevent acceptance at a top venue in the current form.

**To reach acceptance,** the paper should: (a) clearly separate single-trail bounds from security claims throughout, including the abstract; (b) strengthen Proposition 2 to precisely state what is and is not ruled out; (c) provide a full-7-round collision bound on 0xA or explain why one cannot be obtained; (d) analyze BHT quantum collisions and multi-target preimage under MAXDEPTH; (e) either provide a concrete CSA+CLA reversible circuit or remove the optimistic bound from headline comparisons; and (f) focus the submission on 2–3 of its 5 topics at appropriate depth, deferring the rest to companion papers.
