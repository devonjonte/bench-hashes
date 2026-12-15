# Wave 135 (TICK 38): `SHA256-r40` `L = 9` Tail Concrete Impossibility (`b ∈ {23..31}`), Unrestricted Non-MSB `BLAKE3-r3` `W ≤ 64`, & Two-Sided `SHA3-256-r6` `ΔA_4` Census

- **Date:** `2026-12-15`
- **Phase:** `TICK 38` (**full 256-bit ordinary collisions**, `hw = 0`, real fixed IV)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7721497404`

## Key Verified Results

1. **`SHA256-r40` — Concrete `L = 9` Tail Impossibility for Top `9` Single-Bit Reignitions `b ∈ {23..31}` (`wave135d, e`):**
   - For any `SHA256-r40` two-claw schedule with `q ≥ 13` quiet words ending at `t = 30` (`W[18..30] == 0`), exact FIPS 180-4 expansion locks `ΔW[34..39]` via 6 `s_1` recurrences (`ΔW[34..37] = Δs_1(W[32..35])`, `ΔW[38] = Δs_1(W[36]) + ΔW[31]`, `ΔW[39] = Δs_1(W[37]) + ΔW[32]`).
   - Coupling those 6 exact schedule recurrences to **completely general** `9`-step concrete `SHA-256` (`Steps 31..39`, `ΔS[30] = 0 → ΔS[39] = 0`, all intermediate `A[31..35], E[31..35]` completely free):
     - **Causal positive control (without the 6 schedule recurrences):** `SAT` in **`0.07 s`** (`ΔW[31] = 2^{31}`) and **`0.46 s`** (`ΔW[31] = 1`).
     - **With the 6 exact `SHA-256` schedule recurrences:** ALL `9 / 9` top single-bit reignitions **`b ∈ {23..31}` (`ΔW[31] = +2^b`) are CONCRETE-PAIR `UNSAT` in `3.99–13.24 s`** (`b=25`: `3.99 s`, `b=28`: `4.53 s`, `b=26`: `5.03 s`, `b=29`: `5.64 s`, `b=31`: `6.26 s`, `b=27`: `7.20 s`, `b=30`: `7.87 s`, `b=24`: `9.61 s`, `b=23`: `13.24 s`).
   - Also confirmed `s = 19, q = 12 (t_re = 32, L = 8)` and `s = 18, q = 13 (t_re = 33, L = 7)` are `UNSAT` in `0.29–0.36 s` (matching universal `L_min = 9`).
2. **`BLAKE3-r3` — First Unrestricted Non-MSB (`2^{32} - 1` Arbitrary Diffs/Word, NO `--msb-only`) Barriers on Real `3.0`-Round `256`-Bit Output Hash (`wave135c`):**
   - On `HR = 6 --target folded --free-r0` (arbitrary nonzero `32`-bit difference): **ALL `4 / 4` `R0_Diag my` single words satisfy `W(R1 + R2) ≤ 64 UNSAT`**: `m[15]` (`63.99 s`), `m[9]` (`66.99 s`), `m[13]` (`68.02 s`), `m[11]` (`74.26 s`).
3. **`SHA3-256-r6` — Exhaustive Two-Sided `ΔA_4` Census & Quantitative Anti-Chaining Pullback (`wave135b`):**
   - **Exhaustive `0.07 s` C census (`4,096,000+` states):** **`0 / 50`** `2`-bit, **`0 / 25`** `1`-col `4`-bit, and **`0 / 64,000`** `2`-col `4`-bit `ker(θ_4)` `ΔA_4` orbits reach `ΔA_6[0..3] = 0` in 2 rounds (`R_4 → R_5`) even at `W = ∞`.
   - **Exact Kissat (`18.03 s`):** For ANY `ΔA_4 ∈ ker(θ_4)`, ANY `ΔB_3`, and ANY `ΔA_5` (non-kernel allowed), `W_3 + W_4 + W_5 ≤ 12` is `UNSAT`.
   - **Exhaustive `8 × 531,441 = 4,251,528` `χ_3^{-1}(ΔA_4)` preimages of all `8` `6`-bit `RHO`-cycles:** `7 / 8` have `min_W5 = -1` (impossible); uniquely `cyc #7` hits `W_4 = 12, W_5 = 0`, yet **every single one of its `531,441` exact `χ_3^{-1}` preimages explodes under `L_3^{-1}` to `hw(ΔA_3) ≥ 394` bits** (`≥ 340` across all `8` cycles).
   - **All `30` simple `4`-col `8`-bit `RHO`-cycles at `ΔA_4`:** `13 / 30` hit `Row 0 valid`, and **`8 / 30` hit `W_4 = 16, W_5 = 0` (`ker45_w16`)**.
4. **`SHA256-r39` (`CORE_31` Causal Diagnosis, `wave135a`):**
   - Found `16 / 16` signed-bit `Steps 8..17` bridges to `K_31` (`act(8..13) = 123..188` in `8.5–20.8 s`); proved concrete `Steps 10..17` solves in `0.01 s`; causally showed even `K_P` (`b = 30`) times out monolithic concrete `Steps 8..17` SAT (`> 60 s`) while bit-level signed bridges fail concrete 2-bit `Ch/Maj` consistency at `t = 13` (`0.14 s UNSAT`), confirming `CORE_31` needs 2-bit-consistent path search.
