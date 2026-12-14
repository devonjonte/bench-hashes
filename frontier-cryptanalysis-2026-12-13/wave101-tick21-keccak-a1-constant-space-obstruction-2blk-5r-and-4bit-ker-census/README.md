# Wave 101 (TICK 21 — Opening the Second Century!): Discovery of the `640`-Dimensional `A_1`-Constant-Space Obstruction in `2`-Block `5`-Round Keccak + Exhaustive `4`-Bit `ker(θ)` `5r` Floor Census!

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7690403032`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7690403032)
- **Spend delta:** `$2.30` / `13` turns (Cumulative Waves 1–101 + public repo: `$236.44` / `1,636` turns)

## 1. Headline Findings

1. **Discovery & Causal Proof of the `640`-Dimensional `A_1`-Constant-Space Obstruction (`wave101a`/`b`/`c`/`d`):**
   - Even with **ALL `1,600` bits of `S_2` completely free** (`2`-block arbitrary `C_1`, zero padding constraints!) and **exact nonlinear `χ_0`** (`wave101d`), EVERY tested `mh2`-restricted `DDT`-valid differential trail to `ΔA_2 = CYC0_A2` (`eq1 = 372`, `158` zero rows!) across `mh2 ∈ {150, 170, 180, 195, 220, 260, 320}` (`160+` SAT trails) is **proven concrete-pair `UNSAT` in `0.01` seconds** (`n_c_conds = 0` on pure `DDT == 4`, `hard_incons = 5..24`) — causally verified against our known-consistent `ts_4042_253` trail, where the EXACT SAME solver returns **`SAT` in `0.04 s`**!
   - **Root mathematical mechanism:** Every `DDT == 4` fiber of `χ_5` maps onto a `2`-dimensional affine subspace of `GF(2)^5`, fixing **exactly `3` independent linear output bits per row of `A_1 = χ_0(B_0)` (`960` fixed linear constants in `A_1`, leaving `A_1` in a `640`-dimensional subspace regardless of `C_1` or block count!)**. Because `CYC0_A2` forces `158/320` zero rows in `B_1 = L(A_1)`, `R_1`'s `372` fiber equations create `10–23` linear dependencies touching ONLY `A_1`'s `960` fixed constants — rendering `2`-block capacity `C_1` `100%` blind to those inconsistencies!
2. **Exhaustive `25/25` Single-Column `4`-Bit `ker(θ)` `ΔA_3` `5r` Floor (`wave101e` Part 1):**
   - Exact global optimum over all `25` single-column `4`-bit `ker(θ)` states is **`hw = 4` (`252 / 256` on `x = 3, omit y = 2`, `W_R4 = 12`)** — proving our `2`-bit `ker(θ)` `254 / 256` (`hw = 2`, `W_R4 = 4`) beats every single-column `4`-bit `ker(θ)` state!
3. **`589,824`-Branch `2`-Column `4`-Bit `ker(θ)` `ΔA_3` `hw ≤ 1` Obstruction (`wave101e` Part 2):**
   - Across all pairs from the top `8` `2`-bit `ker(θ)` columns × `64` relative `z`-shifts × `256` `χ_3` branches: **`0 / 589,824` hit `hw5 ≤ 1`**.
4. **`2`-Block `135`-Byte FIPS 202 `SHA3-256` `ΔA_3 = (4,0)+(4,2)` (`eq1 = 157`) Exact Boundary (`wave101e` Part 3 / `wave101f`/`g`):**
   - `16/16` SAT trails (`max_ddt2 = 42`) hit `n_c_conds = 73–86` and `HARD_INCONS` down to `1` (`sd = 0`).
