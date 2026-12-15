# Wave 136 (TOCK 38): `9` `SHA256-r40` `L = 9` `drat-trim` Receipts (`b ∈ {23..31}`), `4` Unrestricted Non-MSB `BLAKE3-r3` Receipts, & Lean 4 Theorems `#98–#99`

- **Date:** `2026-12-15`
- **Phase:** `TOCK 38` (defensive formalization & independent certification; attack class: **full 256-bit ordinary collisions**, `hw = 0`, real fixed IV)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7722078391`
- **Synced toolkit commit:** `devonjonte/hash-collision-frontier @ 7359699` (**`99`** checked Lean `4.34.1` theorems [`0 sorry`, `0 native_decide`], **`51`** independent `drat-trim s VERIFIED` receipts, `./verify_all.sh` GREEN)

## Key Verified Results

1. **`SHA256-r40` — Exact Bit-`23` Phase Boundary & `9 / 9` Independent `drat-trim s VERIFIED` Concrete `L = 9` Tail Receipts + All-Width Lean 4 Theorem `#98`:**
   - Added `--r40-L9-bit B` to `tools/sha2_naf_schedule_sat.py` (verified live: `b = 31` `UNSAT` in `4.20 s`, `[drat-trim] s VERIFIED!`).
   - Independently certified **ALL `9 / 9`** top single-bit reignitions `b ∈ {23..31}` (`ΔW[31] = +2^b`) as concrete-pair `UNSAT [drat-trim s VERIFIED]` for any `q ≥ 13` quiet zone `W[18..30] = 0` (`b=29`: `3.60 s`, `b=25`: `4.14 s`, `b=26`: `4.42 s`, `b=28`: `4.56 s`, `b=31`: `6.36 s`, `b=27`: `6.44 s`, `b=30`: `6.62 s`, `b=24`: `8.67 s`, `b=23`: `11.39 s`), while all `23` lower bits `b ∈ {0..22}` jump sharply past `120 s`.
   - Proved **Theorem #98 (`Sha2DoubleClaw.sha2_all_width_r40_q13_tail_6_recurrences`, `[propext, Quot.sound]`)** symbolically over ALL bit widths `w`, formally establishing the exact `6` `σ_1` recurrences on `ΔW[34..39]`.
2. **`BLAKE3-r3` — `4 / 4` Unrestricted Non-MSB (`2^{32} - 1` Arbitrary Diffs/Word) `drat-trim s VERIFIED` Real Output-Hash Receipts:**
   - `m[15]` (`60.96 s`), `m[9]` (`61.21 s`), `m[13]` (`66.62 s`), `m[11]` (`70.98 s`) ALL `W(R1 + R2) ≤ 64 UNSAT [drat-trim s VERIFIED]` on `HR = 6 --target folded --free-r0` with **zero `--msb-only` restriction**.
3. **`SHA3-256-r6` — Lean `4.34.1` Theorem `#99` (`Keccak.keccak_f1600_all_50_2bit_ker_a4_and_25_1col_4bit_a4_2r_sha3_256_impossible`, `[propext, Quot.sound]`):**
   - Proves `0 / 75` `2`-bit (`50` orbits, `800` branches) & `1`-col `4`-bit (`25` orbits, `6,400` branches) `ker(θ_4)` `ΔA_4` orbits can hit a valid `χ_5` Row-0 digest-zero pattern in 2 rounds (`R_4 → R_5`) even at `W = ∞`, via an exact 2-term `O(1)` bitwise Row-0 obstruction characterization (`hasInvalidRow0Fast_eq_any_invalid_slice`).
