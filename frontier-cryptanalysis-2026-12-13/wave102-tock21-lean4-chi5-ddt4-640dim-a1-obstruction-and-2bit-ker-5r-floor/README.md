# Wave 102 (TOCK 21 — Defensive Lean `4.34.1` Formalization): `χ_5` `DDT == 4` Exact `3`-Constant-Output-Equation Theorem (`640`-Dim `A_1` Obstruction) + Exhaustive `800`-Branch `2`-Bit `ker(θ)` Exact `5r` Floor `hw ≥ 2`!

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7690707527`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7690707527)
- **Public repo commit:** [`devonjonte/hash-collision-frontier @ 838a88cb`](https://github.com/devonjonte/hash-collision-frontier/commit/838a88cb3cb511cc5eacdb819e05a40f7db9facf) (`git-bolt` BLAKE3 `57430a2726c5739497c304e5545e525c1d64b0299c075040e5de0c9bf69ffc71`)
- **Spend delta:** `$1.61` / `10` turns (Cumulative Waves 1–102 + public repo: `$238.04` / `1,646` turns)

## Formalized Theorems (`69` Total Checked Theorems across `5` Target-Aligned Modules, `0 sorry`, `0 native_decide`, ZERO `Classical.choice`!)

1. **`Wave72Chi5Linearization.chi5_ddt4_image_has_3_constant_output_eqs`** (`proofs/Chi5DerivativeLinearization.lean`, depends ONLY on `[propext]`!):
   - Proves exhaustively across ALL `120 / 120` `DDT == 4` fibers `S(dx, dy)` of `χ_5` that the annihilator of constant linear output functionals on `{χ_5(x) : x ∈ S}` has exact size **`8 = 2^3`** — i.e., **EXACTLY `3` independent linear output bits of `A_1 = χ_5(B_0)` are locked to constants on every `DDT == 4` row** (`320 × 3 = 960` fixed constants, restricting `A_1` to a `640`-dimensional subspace of `GF(2)^{1600}` regardless of `2`-block capacity `C_1` or padding!).
2. **`HashFrontier.Keccak.keccak_f1600_2bit_ker_5r_exact_floor_2`** (`proofs/Keccak.lean`, ZERO `Classical.choice`!):
   - Proves exhaustively across **ALL `50` `2`-bit `ker(θ)` `ΔA_3` states × ALL `16` valid `χ_3` outputs (`800` branches)** that **EVERY branch produces `≥ 2` differing digest bits at Round 5 (`minDigWeight5r ≥ 2`)** — formally certifying that our Wave 99/100 `254 / 256` (`hw = 2`, `2^{-240.99}`) `5`-round `TurboSHAKE128` world record hits the **exact global theoretical floor** of all `2`-bit `ker(θ)` trails!
3. **Full `./verify_all.sh` GREEN:** All `5` Lean `4.34.1` modules (`69` checked theorems), `5` Python KAT/solver self-tests, both C sweeper compilation paths, and all `3` JSON datasets pass cleanly.
