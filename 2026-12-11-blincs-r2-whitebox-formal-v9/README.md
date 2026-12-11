# BLINCS-128 (`rev 2026-12-10-r2`) — Study V9 Full-7-Round Machine-Checked Bounds + Dual-Kernel Formal Verification & Link-3 Verifier Proofs

**Date:** 2026-12-11 (UTC)  
**Target specification:** `BLINCS-128` (`SLINCS-128[BLAKE3]`, `rev 2026-12-10-r2`, commit `e32ad0f` on `servil-software-factory/blincs-paper`)  
**Target Rust verifier (Link 3):** `servil-software-factory/blincs` PR #33 (`crates/blincs-verify/src/lib.rs` @ `874d74e`, `c68fbfd`, `c5af5e4`)  
**SAT/DRAT hardware:** `x86-workhorse` (64-thread AMD Threadripper 7975WX, `kissat` + `drat-trim`)  
**Formal proof kernels:** Lean 4.34.1 (zero `sorry`, zero `native_decide`, strictly standard axioms) and HOL Light 3.2.0 (`hyp = 0`, 3 standard axioms: `ETA`, `SELECT`, `INFINITY`)  
**Dual cryptographic pinning:** Every file in this archive and every SAT CNF / DRAT proof certificate is pinned with **both SHA-256 and BLAKE3** (`SHA256SUMS` and `BLAKE3SUMS`).

## 1. Study V9 (V9 + V9B + V9C) Full-7-Round Machine-Checked (`drat-trim`) Bounds

| Attack / Sub-Block Class | Certified Lower Bound (`drat-trim` UNSAT) | Exact / SAT Witness | Full-7-Round Composed Bound (Lemma 1) |
| --- | --- | --- | --- |
| Linear free (`b > 0`, `m = any`, `HR = 4`) | `W_free(HR=4, mAny) >= 20` (`b=19` UNSAT) | SAT at `36` | **`W_14(b>0) >= 3*20 + 17 = 77` (`cor^2 <= 2^-154 < 2^-128`)** |
| Linear folded output (`b > 0`, `m = any`, `HR = 2`) | `W_outFold(HR=2, mAny) >= 17` (`b=16` UNSAT) | — | (used in `14 = 4+4+4+2` above) |
| Linear folded output (`b > 0`, `m = any`, `HR = 3`) | `W_outFold(HR=3, mAny) >= 19` (`b=18` UNSAT) | — | — |
| Linear free (`0x4`/`0x8`, `m = 0`, `HR = 4`) | `W_free(HR=4, m=0) >= 18` (`b=17` UNSAT) | — | **`W_14(m=0) >= 3*18 + 15 = 69` (`cor^2 <= 2^-138 < 2^-128`)** |
| Linear folded output (`0x4`/`0x8`, `m = 0`, `HR = 2`) | `W_outFold(HR=2, m=0) >= 15` (`b=14` UNSAT) | — | (used in `14 = 4+4+4+2` above) |
| Diff `R0..R1` (`0x4`/`0x8`, `Δt != 0`, `HR = 0..3`) | `D_{R0-R1}(HR=0..3) >= 58` (`b=57` UNSAT) | — | **`D_{14,coll}(Δy=0) >= 58 + 27 + 27 + 16 = 128 b` (`p <= 2^-128`)** |
| Diff free (`m = 0`, `start = col`, `HR = 4`) | `D_free(HR=4, col) >= 27` (`b=26` UNSAT) | SAT at `44` | **`D_14(arbitrary Δy) >= 37 + 3*27 = 118 b` (`p <= 2^-118`)** |
| Diff zero folded output (`m = 0`, `Δy_{0..7}=0`, `HR = 2`) | **`D_outZero256(HR=2) = 16` EXACT** (`b=15` UNSAT) | `b=16` SAT (`0.2s`) | (used in `14 = 4+4+4+2` collision bound above) |
| Diff `R0+col1` (`0x4`/`0x8`, `HR = 0..2`) | `D_{R0+col1}(HR=0..2) >= 51` (`b=50` UNSAT) | — | `14 = 3+4+4+3` cross-check: `51 + 25 + 25 + 12 = 113 b` |
| Diff free (`m = 0`, `start = diag`, `HR = 4`) | `D_free(HR=4, diag) >= 25` (`b=24` UNSAT) | — | (used in diagonal-start cross-check) |
| Diff free (`m = 0`, both parities, `HR = 3`) | **`D_free(HR=3) = 12` EXACT** (`b=11` UNSAT) | `b=12` SAT (`0.5–0.9s`) | Certifies exact `lb3 = 12` cutting plane |
| Direct-wire `0xA WOTS_QUAD` collision (`HR = 3 / 4`) | `QuadColl_HR3 >= 19` (`b=18`), `QuadColl_HR4 >= 21` (`b=20`) | `HR=3` SAT at `32` | Up from `>= 13` in Study V8 (`+6` / `+8` bits) |

## 2. Dual-Kernel Formal Verification + Link-3 Implementation Proofs (`117` New Public Theorems)

1. **`BlincsWhitebox.lean` (Lean 4.34.1 — 46 public theorems, 0 `sorry`, std axioms only):**
   Exact 7-round `BLAKE3f` bitvector spec + bijectivity (`blake3Perm_left_inv`), 3 pure-`rfl` KATs (`BLAKE3("")`, `0x4 FORS_PRF`, `0x8 WOTS_PRF`), 12-domain register/flag disjointness, Proposition 2 folded-state PNB/MITM immunity (`r1_quad_xof_exposes_key_feedforward`, `r2_folded_output_unique_fiber`, `r2_folded_output_key_independent`, `r2_backward_pnb_hits_any_c`), Lemma 1 super-additivity + 4-fold column symmetry + cutting-plane soundness, exact 3-round `MSG_PERM` MITM reachability barrier across all 5 windows `(0,1,2)..(4,5,6)`, pure-kernel 32-bit Lipmaa–Moriai carry-feasibility soundness (`lipmaa_moriai_32bit_sound`), multi-user 256-bit seed isolation, CRQC adder counts, and `study_v8`/`study_v9_certified_7r_bounds`.
2. **`blincs_whitebox.ml` (HOL Light 3.2.0 — 31 theorems, `hyp = 0`, 3 std axioms only):**
   Independent second-kernel mechanization of every core white-box theorem above (`[HOL-WB-AUDIT] 31/31 theorems verified | hyp=0 | axioms=3`).
3. **`BlincsVerifyImpl.lean` (Lean 4.34.1 — 40 public + 12 private theorems, 0 `sorry`, std axioms only):**
   Link-3 implementation equivalence proofs for John Servil's `#![forbid(unsafe_code)]`, `#![no_std]` verifier `crates/blincs-verify/src/lib.rs @ 874d74e`:
   - Exact Newton-Raphson `odd_inv_u64` / `odd_inv_u32` across all `x in 1..63` (`exact_div_u64_sound`, `exact_div_u32_sound`).
   - Overflow-free mixed-width `wots_mt_unrank_masks` (`m <= 23` explicitly proved sufficient with `3.1x` `u64` headroom and `15.8x` `u32` headroom), `u64 -> u32` narrowing safety at `x = 26` (`c, r < 2^25 < 2^32`), and bit-exact equivalence to `BLINCS_SPEC.tex` Algorithm 1 (`runCnsMixed_eq_spec`).
   - Exact popcount (`specCnsLoop_popcount`), `(23, 14, 12, 9, 6)` multiset, `89` verifier hash steps, and active-bucket partition equivalence (`partitionByMask_spec`).
   - Parametric oracle bit-for-bit equivalence of ALL FOUR WOTS-MT schedules (`aarch64` balanced `[22,22,22,23]`, `x86_64` AVX-512 balanced `[32,32,16,9]`, `arm` low-stack 4x16 eager-lvl1, and forward-streaming `stream_wots_layer`) against `BLINCS_SPEC.tex` (`all_four_wots_verify_paths_identical`), plus `t_wots_chain` / `t_wots_quad` additive counter soundness, `ht_coords` bijection, verifier counter bounds, and FORS wide-vs-streaming equivalence (`forsWide_eq_forsStream`).
   - **Automated extraction (`Charon` + `Aeneas`) readiness assessment:** `crates/blincs-verify/src/lib.rs` (974 LOC, `#![forbid(unsafe_code)]`, `#![no_std]`, zero heap allocation, zero interior mutability, zero recursion, pure fixed-size arrays) sits squarely inside Aeneas's pure-functional extraction fragment. Local automation awaits installing `charon` (pinned nightly `rustc`) and building `aeneas` (OCaml/opam), after which the extracted Lean definitions can drop directly onto the theorems already proved in `BlincsVerifyImpl.lean`.

## Verification Commands

```sh
sha256sum -c SHA256SUMS
b3sum -c BLAKE3SUMS
lean BlincsWhitebox.lean
lean BlincsVerifyImpl.lean
echo '#use "blincs_whitebox.ml";;' | hol.sh
```
