Round-2 Track A audit result: the Round-1 blocking issues are cleanly resolved.

Checklist against the 6 blockers
1. Companion black-box reduction status
Resolved.
- Spec: Section 5.1 says “companion security analysis in preparation” and Table 7 labels the black-box reduction likewise.
- Whitebox: repeatedly scopes this as a companion/generic analysis “in preparation” and uses “targets”, “sketch”, “deferred”, rather than claiming a finished theorem.

No remaining overclaim detected.

2. Exact terminology on domains / raw call families / PK-VK alignment
Resolved.
- Spec now uses the exact formulation: “twelve structured domains” plus raw H_SALT and H_MSG, including the sharper phrasing in the formal-verification summary.
- Whitebox uses the requested wording: “all 12 structured counter-tweak domains and both raw keyed-hash call families”.
- PK/VK naming is aligned enough: the spec is centered on PK, while the whitebox explicitly states PK = (P || root) and says VK is used only when distinguishing roles.

No blocking mismatch remains.

3. Honest QROM composition sketch scoping
Resolved.
- Whitebox Section 3.2 is plainly labeled an “assumption-based QROM composition sketch”.
- It explicitly says full mechanization is deferred to the companion reduction manuscript.
- The prose avoids implying a completed tight QROM proof.

This is now properly scoped.

4. Formal Sub-Block Single-Trail Additivity Lemma
Resolved.
- Whitebox Section 5.6 introduces Lemma 2 (“Sub-Block Single-Trail Additivity”).
- It explicitly bridges segment-wise DRAT-certified bounds to full-14-half-round / 7-round bounds.
- The subsequent full-round inequalities are derived directly from that lemma.

This addresses the prior gap.

5. Calibrated scaling language for PARENT-node eTCR and multi-user sk_seed
Resolved.
- Whitebox Section 7 now presents these as “scaling boundaries”, “motivating” factors, and “on the order of” estimates.
- The PARENT-node discussion is framed as a formal-proof boundary term, not as a practical break claim.
- The multi-user sk_seed discussion is similarly calibrated as an exposure-adjusted search floor motivating 256-bit seed width.

The rhetoric is appropriately measured.

6. Narrative scoping between candidate/pre-hardening choices and normative r2
Resolved.
- The manuscript now clearly distinguishes hardened normative rev. r2 from rejected/reference/candidate alternatives.
- Terms like “earlier candidate (r1)”, “rejected 64-byte quad XOF alternative”, and “reference alternatives evaluated” keep the historical narrative sharp without blurring what is normative now.
- The spec itself stays normative and avoids importing the pre-hardening narrative into normative text.

No blocking narrative ambiguity remains.

Remaining issues
No blocking issues remain.

Non-blocking editorial note:
- The whitebox manuscript still mixes PK and VK notation in a controlled way. This is explained and not confusing, so it is not a revision blocker. If desired, authors could standardize one notation for polish only.

Final verdict
ACCEPT
