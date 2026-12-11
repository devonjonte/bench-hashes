Verdict: REJECT

Narrative grade: B-

Main reasons: the core Study V9 SAT/DRAT numbers are mostly supported, but the paper materially overstates formal-verification counts/scope, and at least one Table 7 hash row is mislabeled against the raw logs. There are also scope overstatements around the full-7-round differential bounds.

Concrete discrepancies

1. Section 5.7 / Table 5 theorem counts do not match verify_formal_logs.txt
- Paper claim: “117 new kernel-checked theorems … 77 dual-kernel white-box theorems plus 40 Link-3 equivalence proofs.”
- Raw verification log supports:
  - BlincsWhitebox.lean: 30 named theorems
  - BlincsVerifyImpl.lean: 10 named theorems
  - blincs_whitebox.ml: 31 HOL theorems
  - Total visible in supplied log: 71, not 117
- So both subtotals are wrong:
  - “77 dual-kernel white-box theorems” is not supported by the provided log; visible total is 61 across white-box artifacts (30 Lean + 31 HOL), and these are not obviously 61 distinct cross-kernel theorems one-to-one.
  - “40 Link-3 equivalence proofs” is not supported; the log shows 10 named BlincsVerifyImpl theorems.
- Table 5 is therefore not in exact agreement with verify_formal_logs.txt.

2. Section 5.7 scope overclaim about verifier formalization
- Paper says the 40 Link-3 proofs cover:
  - Newton–Raphson inverses
  - overflow-free CNS unranking
  - u64→u32 narrowing
  - 89-step popcount/partition
  - all 4 WOTS-MT schedules
  - FORS wide=stream
- The supplied log explicitly names only 10 theorems. Some of the narrative scope may be true as sublemmas inside those theorems, but the exact “40 public theorems” claim is unsupported by the formal log provided.

3. Table 7 bottom-block row mislabeled against Study V9 logs
- Table 7 row:
  - “D_free(HR=4,col)@26 (≥27)”
  - CNF SHA-256 7e0f05181208
  - CNF BLAKE3 f337b430144f
  - DRAT SHA-256 231a1e05407c
  - DRAT BLAKE3 91f7fb172934
- Raw log source:
  - exp_v9_out.txt: `D_free_HR4_m0_sym b=26 | UNSAT_VERIFIED | ...`
  - same hashes as above
- So the prefixes match a real job, but the table label omits the crucial `m=0` scope and rewrites `m0_sym` as generic “col”.
- This is not exact agreement with the raw logs as requested.

4. Full-7-round differential scope is overstated
- The raw Study V9 evidence supplied for the differential sub-blocks used in:
  - D_{14,coll} ≥ 128
  - D_14 ≥ 118
  comes from m=0 jobs:
  - D_R0col1_HR3_m0 @50
  - D_R0R1_HR4_m0 @57
  - D_free_HR4_m0_sym @26
  - D_free_HR4_m0_diag @24
  - D_outZero256_HR2_m0_sym @15
- Yet the abstract and several summary sentences present:
  - “D_{14,coll} ≥ 128 b”
  - “D_14 ≥ 118 b unrestricted”
  without consistently preserving the m=0 scope.
- Section 4.6 does introduce these as “(0x4/0x8, exact m=0)” bounds, but the abstract/intro/general summary wording is broader than the proved/logged scope.
- I would count this as a scope discrepancy, not a numerical one.

5. Table 7 “exact agreement of every SHA-256 and BLAKE3 prefix” cannot be met for the Study V8 block from the supplied evidence
- Top half of Table 7 gives Study V8 SHA-256 prefixes only.
- The provided raw files include V9/V9B/V9C logs, not V8 logs.
- Therefore those V8 entries are unverified from the supplied corpus.
- This is an auditability/documentation gap. If the paper promises exact backing from raw logs, the supplied evidence set here is insufficient for those rows.

6. Formal-tooling scope wording is inflated relative to the supplied log
- Paper says:
  - “Together with the 146 black-box reduction theorems … brings the corpus to 263 kernel-checked theorems”
- verify_formal_logs.txt only covers the white-box and verifier artifacts, not the reduction corpus.
- This broader total is not checkable from the supplied formal log and should not be presented as though established by it in this audit set.

What is correct / supported

A. Full-7-round SAT/DRAT numeric bounds
From the supplied Study V9 logs, these numeric thresholds are supported:

- W_14 ≥ 77
  - via W_free_HR4_mAny_sym @19 UNSAT
  - and W_outFold_HR2_mAny_sym @16 UNSAT
- W_14(m=0) ≥ 69
  - via W_free_HR4_m0_sym @17 UNSAT
  - and W_outFold_HR2_m0_sym @14 UNSAT
- D_{14,coll} ≥ 128
  - numerically supported from m=0 sub-block logs:
    - D_R0R1_HR4_m0 @57 UNSAT
    - D_free_HR4_m0_sym @26 UNSAT
    - D_outZero256_HR2_m0_sym @15 UNSAT
- D_14 ≥ 118
  - numerically supported from m=0 sub-block logs:
    - D_R0col1_HR3_m0 @50 UNSAT
    - D_free_HR4_m0_sym @26 UNSAT
- QuadColl_HR4 ≥ 21
  - supported by exp_v9c_out.txt:
    - QuadColl_HR4 b=20 UNSAT_VERIFIED

So the arithmetic is fine; the issue is scope labeling, especially for the differential claims.

B. Most Study V9 Table 7 bottom-block prefixes do match the raw logs
These match the supplied logs:
- W_free_HR4_mAny @19
- W_outFold_HR2_mAny @16
- W_outFold_HR3_mAny @18
- W_free_HR4_m0 @17
- W_outFold_HR2_m0 @14
- D_R0-R1 @57
- D_R0+col1 @50
- D_free_HR4_diag @24
- D_free_HR3_diag @11
- D_outZero256 @15
- QuadColl_HR3 @18
- QuadColl_HR4 @20

Only the D_free_HR4 @26 row is mislabeled in scope.

C. Spec sync is mostly good on the main cryptographic story
- The white-box paper consistently recognizes rev 2026-12-10-r2 hardenings:
  - 32-byte folded output only
  - retention of 0x2 H_MSG_FIN
  - 4-ary folding
  - 48-byte verifying key
  - 6,656-byte signatures
  - exact verify count 560
- These align with BLINCS_SPEC.tex.

Compliance / anti-requirements
- Literal “BUFF”: I did not find an occurrence of the literal string “BUFF” in BLINCS_WHITEBOX.tex.
- “No banned words”: I cannot fully certify this without the banned-word list. One possible issue is the archive path containing `breakthrough-v8`, which may violate a no-hype rule if “breakthrough” is banned.

Motivating narrative strength
- Grade: B-
- Strengths:
  - clear motivation for why white-box review matters despite black-box reductions
  - concrete design-choice comparisons
  - good systems/crypto integration
- Weaknesses:
  - overclaims around formal theorem counts undermine trust
  - some scope compression in the abstract is too aggressive
  - a few statements read more strongly than the provided logs justify

Required revisions before acceptance
1. Fix Section 5.7 / Table 5 counts to match verify_formal_logs.txt exactly, or supply the missing formal log proving 117 / 77 / 40.
2. Relabel Table 7 row `D_free(HR=4,col)@26` to reflect the raw job name/scope (`m=0`, and ideally the exact job label used in logs).
3. Tighten every summary statement of `D_{14,coll} ≥ 128` and `D_14 ≥ 118` to preserve the proved scope from the raw logs; as presented, “unrestricted” is too broad.
4. If Table 7 is meant to be fully auditable from raw logs, provide the Study V8 raw log backing for the top block, or mark those entries as archival/legacy and not part of the current raw-log evidence set.

Bottom line
- Cryptanalytic core: mostly solid.
- Hash-prefix table: almost solid, but not exact as printed.
- Formal-verification section: materially inaccurate as counted/specified.
- Final disposition: REJECT until those concrete documentation and scope errors are corrected.
