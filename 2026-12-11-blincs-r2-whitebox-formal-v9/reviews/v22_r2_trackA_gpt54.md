Verdict: ACCEPT  
Narrative strength grade: A-

R1 issues: all resolved.

What I checked
- BLINCS_WHITEBOX.tex v2.2 against BLINCS_SPEC.tex rev 2026-12-10-r2
- raw DRAT logs:
  - exp_v9_out.txt
  - exp_v9b_out.txt
  - exp_v9c_out.txt
- formal verification summary:
  - verify_formal_logs.txt

R1 discrepancy resolution status

1. 117-theorem count and scope matching verify_formal_logs.txt
- Resolved.
- Whitebox now consistently states:
  - 117 new theorems total
  - 77 white-box theorems
  - 40 Link-3 verifier theorems
- This matches the supplied log exactly:
  - BlincsWhitebox.lean: 46
  - blincs_whitebox.ml: 31
  - BlincsVerifyImpl.lean: 40
  - Total = 117
- The formal section and abstract are now in sync with the log.

2. Exact m=0 labeling on Table 7 / differential summaries
- Resolved.
- The text now repeatedly and explicitly scopes the differential bounds to the zero-message secret-generation case:
  - abstract: “m=0 zero-output collision differentials”
  - intro bullet: same
  - full-round section: “for m=0 (0x4/0x8)”
  - Remark “single-trail scope vs. multi-trail hulls and carry coupling” explicitly states that D14,coll and D14 apply specifically to the zero-message m=0 secret-generation domains 0x4/0x8.
- This closes the prior ambiguity.

3. Explicit archival labeling on Study V8 rows
- Resolved.
- Appendix table caption now clearly distinguishes:
  - top block = archival Study V8
  - bottom block = Study V9 with dual SHA-256/BLAKE3 pinning
- The V8 material is no longer presented as if it were new V9 evidence.

4. Single-trail scope remark
- Resolved.
- There is now an explicit scope remark:
  - bounds are for single-trail Wallén/Lipmaa–Moriai models
  - they do not by themselves cover hull clustering or key-dependent carry coupling
  - those are separately audited empirically and with Z3
- This is the right scientific caveat and materially improves rigor.

5. Honest Link-3 model-vs-binary scope
- Resolved.
- The formal section now explicitly says the Link-3 proof covers:
  - Lean’s line-by-line algorithmic translation of the Rust verifier
  - not the compiled machine binary
- It also states that Rust-MIR extraction / compiler / assembly closure is future work.
- That is the honest boundary R1 asked for.

Cross-checks against supplied logs

Formal logs
- Counts and artifact scopes match the whitebox narrative.
- Key theorem names cited in prose are present in the log:
  - r1_quad_xof_exposes_key_feedforward
  - r2_folded_output_unique_fiber
  - r2_folded_output_key_independent
  - subblock_superadditivity
  - msg_perm_mitm_no_3round_disjoint_split
  - study_v8_certified_7r_bounds
  - study_v9_certified_7r_bounds
- HOL summary also matches:
  - 31/31 white-box theorems
  - hyp=0
  - 3 standard axioms only

DRAT appendix hash prefixes
- The Study V9 table entries I spot-checked against the raw logs match exactly, including:
  - W_free_HR4_mAny @19
  - W_outFold_HR2_mAny @16
  - W_outFold_HR3_mAny @18
  - W_free_HR4_m0 @17
  - W_outFold_HR2_m0 @14
  - D_R0-R1_HR4_m0 @57
  - D_R0col1_HR3_m0 @50
  - D_free_HR4_m0 col @26
  - D_free_HR4_m0 diag @24
  - D_free_HR3_m0 diag @11
  - D_outZero256_HR2_m0 @15
  - QuadColl_HR3 @18
  - QuadColl_HR4 @20
- So the appendix is now evidence-synchronized with V9/V9B/V9C.

Spec sync
- Core scheme facts cited in WHITEBOX match BLINCS_SPEC:
  - 12 structured domains
  - 48-byte PK = P || root
  - 6,656-byte signature
  - 560 exact verify compressions for |M| ≤ 64
  - 3-call H_MSG with 0x2 H_MSG_FIN
  - 32-byte folded-only output everywhere
  - 0x4/0x8 secret generation on m=0
  - WOTS-MT parameters w=5, L=64, bucket counts (23,14,12,9,6), verifier sum 89
  - QuadFold16 = 5 calls, QuadFold64 = 21 calls
- The “491/560” and “492/560” call-shape counts are consistent with the spec’s exact verify decomposition.

Remaining issues
- I do not see any remaining material factual or spec-sync discrepancy in the revised whitebox text.
- There are still some statements that depend on external artifacts not supplied here in full binary/proof form, e.g. the exact Rust commit/LOC details and archive manifests beyond the excerpted logs, but within the provided evidence they are presented with appropriate scope and caveats.
- I also do not see any new overclaim introduced by the fixes.

Bottom line
- The whitebox revision fully fixes the R1 issues.
- It is now spec-synchronized, log-synchronized, and materially more honest about theorem scope, single-trail limits, and implementation-proof boundaries.

Final: ACCEPT, grade A-
