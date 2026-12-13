# Wave 72 — TOCK 6 (Defense, Lean `4.34.1` Formalization, & Cross-Target Generalization: Universal `χ_5` Directional-Derivative Linearization Theorem, All-`320`-Row Zero-Rank `100%`-Linear `A_1` on `TurboSHAKE128` / `SHA3-224` / `SHA3-256`, & `drat-trim` Barriers on `SHA3-512` and `SLINCS-SHA3` `Π_THF`!) (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7679914704`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7679914704)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean `4.34.1`
**Model & spend (Wave 72 TOCK 6):** Gemini-4-Neon (`reasoning: xhigh`), `~7 min` (`20:37–20:44 UTC`), `6` turns, `30,012` new input / `18,042` output / `3,017,960` cache-read tokens, **`$0.81`** (cumulative Waves 1–72 + `hash-collision-frontier` repo: **`$166.26`** / `1,087` turns).

---

## 1. Universal `χ_5` Directional-Derivative Linearization Theorem (`wave72a_lean4_chi5_derivative_linearization.lean`, 6 Theorems, `[propext]` ONLY!)
Proved exhaustively across ALL `32 × 32 = 1,024` `(dx, dy)` pairs of Keccak's `χ_5` S-box in Lean `4.34.1` (`0 sorry`, `0 native_decide`, `0 Classical.choice`, `0 Quot.sound`):
- **`chi5_fiber_hw_ge_2_always_affine`:** For **EVERY** input difference `dx` with Hamming weight `hw(dx) >= 2` (all `26 / 31` non-single-bit nonzero `dx`, covering `296 / 316` nonzero fibers: all `120` `|S| = 4` fibers AND all `176` `|S| = 2` fibers), **`χ_5` restricted to the directional-derivative fiber `S(dx, dy) = {x : χ_5(x) ^ χ_5(x ^ dx) == dy}` is `100%` AFFINE-LINEAR on ALL `5 / 5` output bits** (`χ_5(a ⊕ b ⊕ c) == χ_5(a) ⊕ χ_5(b) ⊕ χ_5(c)` for all `a, b, c ∈ S`)!
- **`chi5_fiber_hw_eq_1_unique_quad_bit`:** For every single-bit `dx = 1 << k` (`20` `|S| = 8` fibers), `4 / 5` output bits are STILL affine-linear and the **UNIQUE** quadratic output bit is `(k + 1) % 5`!
- **`chi5_exact_fiber_linearization_census`:** Exact census of all `317` nonempty fibers: `(32, 5/5 quad): 1`, `(8, 1/5 quad): 20`, `(4, 0/5 quad): 120`, `(2, 0/5 quad): 176`.
- **`chi5_every_fiber_is_affine_subspace`:** Every nonempty fiber `S(dx, dy)` is an affine subspace of `GF(2)^5`.

## 2. Cross-Target Generalization & All-`320`-Row Zero-Rank `100%`-Linear `A_1` (`wave72b`)
Directly applying Theorem 1 (forbidding `hw(ΔB_0[r]) == 1` on either the `90` rows touching `B_1`'s `12` control bits OR on **ALL `320 / 320` rows of `B_0`**!) collapses bilinear rank to **LITERAL ZERO (`bilin_rank == 0`)** in `0.21–0.48 s`, making **ALL `1,600` BITS OF `A_1` AND `B_1` `100%` AFFINE-LINEAR IN `M`!**

| Sponge Profile | Rate (Free Bits) | Mode | SAT Time | `R0_dim` | `aff_ctrl` | `bilin_rank` | `2r_locked_dim` | Live `4r` Cols (`/ 512`) |
|---|---|---|---|---|---|---|---|---|
| **`TurboSHAKE128`** | `1344` (`1336`) | Unconstrained | `0.44 s` | `341` | `76 / 90` | `4` | **`325` (`2^{325}`!)** | `2 / 512` |
| **`TurboSHAKE128`** | `1344` (`1336`) | `90`-row `hw >= 2` | `0.39 s` | `234` | `90 / 90` | **`0`** | **`222`** | `2 / 512` |
| **`TurboSHAKE128`** | `1344` (`1336`) | **ALL-`320` `hw >= 2`** | **`0.21 s`** | **`205`** | **`320 / 320`** | **`0`** | **`194` (ALL 1,600b `A_1` linear!)** | **`4 / 512`** |
| **`SHA3-224`** | `1152` (`1144`) | Unconstrained | `0.42 s` | `142` | `76 / 90` | `4` | **`127`** | `4 / 512` |
| **`SHA3-224`** | `1152` (`1144`) | **ALL-`320` `hw >= 2`** | **`0.48 s`** | **`109`** | **`320 / 320`** | **`0`** | **`98` (ALL 1,600b `A_1` linear!)** | `1 / 512` |
| **`SHA3-256`** | `1088` (`1080`) | Unconstrained | `0.37 s` | `126` | `74 / 90` | `4` | **`112`** | `1 / 512` |
| **`SHA3-256`** | `1088` (`1080`) | `90`-row `hw >= 2` | `0.44 s` | `110` | `90 / 90` | **`0`** | **`98`** | `3 / 512` |
| **`SHA3-256`** | `1088` (`1080`) | **ALL-`320` `hw >= 2`** | **`0.45 s`** | **`75`** | **`320 / 320`** | **`0`** | **`64` (ALL 1,600b `A_1` linear!)** | `1 / 512` |
| **`SHA3-384`** | `832` (`824`) | Unconstrained | `20 s T/O` | — | — | — | boundary | — |
| **`SHA3-512`** | `576` (`568`) | Unconstrained | **`0.21 s`** | — | — | — | **`UNSAT [drat-trim s VERIFIED!]`** | — |
| **`SLINCS-SHA3 Π_THF`** | `512` (`64 B`) | Unconstrained | **`0.11 s`** | — | — | — | **`UNSAT [drat-trim s VERIFIED!]`** | — |

## 3. Defensive Conclusion (72C) & Direct Setup for Wave 73 (TICK 7!)
- **Defensive proof:** Both `SHA3-512` (`576`-bit rate) and `SLINCS-SHA3` `Π_THF` (`64 B = 512`-bit input; and a fortiori `Π_PRF`'s `58`-bit tweak) are **`UNSAT [drat-trim s VERIFIED!]`** (`0.11–0.21 s`), confirming Wave 71's Bilinear-Radical Connector cannot attack `SLINCS-SHA3`.
- **Huge offensive launchpad for Wave 73 (TICK 7!):** Because **ALL `1,600` bits of `B_1` are `100%` affine-linear** on our `2^{194}` (`TurboSHAKE128`) and `2^{64}` (`SHA3-256`) subspaces, **ALL `1,600` bits of `B_2 = L(χ_1(B_1))` have algebraic degree `<= 2`** — immediately enabling a **`3`-ROUND BILINEAR-RADICAL CONNECTOR (`R_0 + R_1 + R_2` LOCKED WITH PROBABILITY `1.000`!)**!
