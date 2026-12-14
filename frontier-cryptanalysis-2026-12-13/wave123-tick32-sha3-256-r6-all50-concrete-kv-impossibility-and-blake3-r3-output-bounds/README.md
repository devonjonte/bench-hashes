# Wave 123 (TICK 32): Concrete-Pair `(K, V)` Affine-Hull Impossibility of All `50/50` `2`-Bit `ker(θ)` & `cyc[0]`/`cyc[6]` `SHA3-256-r6` Collisions + `BLAKE3-r3` Real Output-Hash Bounds

- **Date:** `2026-12-14`
- **Phase:** `TICK 32` (**full 256-bit ordinary collisions**, `hw = 0`, real fixed IV, targeting live HashSmash `SHA3-256-r6` [`107`b] and `BLAKE3-r3` [untouched `~128`b])
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7702250482`
- **Spend:** `$2.33` (`19` turns); cumulative Waves 1–123: **`$292.35`** (`2,050` turns)

## Key Findings (Attack Class: Full 256-Bit Ordinary Collision Obstructions & Trail Search)

1. **Concrete-pair `(K, V)` affine-hull impossibility for `SHA3-256-r6` (`R_3 → R_4 → R_5 → ΔA_6[0..3] == 0`, NO differential independence assumption, over ALL `2^{1600}` states and ANY round constants `RC`!):**
   - **ALL `50 / 50` `2`-bit `ker(θ)` `ΔA_3` orbits (`3,200` states):** Every single orbit (`50/50`) has `1` to `8` Row-`0` slices of `ΔB_5` where the exact `(K, V)` affine hull (`K_B5(z) + span(V_B5(z))`) is completely disjoint from all `10` valid `χ_5` digest-zero patterns (`ΔA_6[0..3] == 0`) — proving **zero concrete `SHA3-256-r6` collisions exist** from any `2`-bit `ker(θ)` `ΔA_3`! Confirmed independently by `50/50` `W = ∞` Kissat `UNSAT` (`0` timeouts) and exhaustive `4^{12} = 16,777,216` C enumeration on miracle orbit `(3,1)+(3,4)` (`0` valid, `min_invalid_slices = 16`).
   - **`23 / 25` single-column `4`-bit `ker(θ)` `ΔA_3` orbits** are killed by pure `(K, V)` affine hull, and **ALL `25 / 25` (`1,600` states)** are `W = ∞ UNSAT` under Kissat (`0` timeouts).
   - **`cyc[0]` (unique `1`-block cap-free `SHA3-256` `6`-bit `RHO`-cycle!) and `cyc[6]`** are BOTH killed by pure `(K, V)` affine hull (`2` and `1` guaranteed-invalid Row-0 slices; `0.03 s` `W = ∞ UNSAT`!), and **ALL `8 / 8` `6`-bit `RHO`-cycles** satisfy `W_3 + W_4 + W_5 ≤ 106 UNSAT` (`0.09–0.15 s`; minimum unconstrained `W = ∞` weight on `cyc[1..5, 7]` is `360–445`).
   - **ALL `25 / 25` single-bit non-kernel `ΔA_3` orbits (`1,600` states, `W_3 = 22`):** `25/25` `ker(θ)` `ΔA_4` `W = ∞ UNSAT`, and `25/25` unconstrained `ΔA_4, ΔA_5` satisfy `W_3 + W_4 + W_5 ≤ 106 UNSAT` (`0` timeouts).
   - **GLL+20's `5`-round `10`-bit `ALPHA3_BITS`** (`ΔA_3` of the `32.9`b `sha3-256-r5` attack) is also `W = ∞ UNSAT` when extended by one round to `6` rounds (`0.03 s`).
   - **Positive `2`-round kernel ending trail (`wave123c`):** Found `ker45_w16` (`ΔA_4 ∈ ker(θ)` `hw = 8` → `ΔA_5 ∈ ker(θ)` `hw = 8`, off main diagonal, `W_4 = 16 + W_5 = 0 = 16` bits; `W ≤ 10 UNSAT`), and `a4_free_w8` (`hw(B_4) = 4`, `W_4 = 8, W_5 = 0`).
   - **Causal verification (`1,024/1,024` exact `DDT` + weight match; `6/6` `wave123f` `SAT` trails bit-for-bit verified).**
2. **`BLAKE3-r3` real `256`-bit output hash (`6` half-rounds, `--free-r0 --msb-only`, `wave123h`):**
   - **`12 / 16` single-word MSB differences** (`m[1], m[3], m[5], m[7], m[8..15]`) plus column-skipping pair `{8, 11}` all proved **`W(R1 + R2) ≤ 64 UNSAT`** (`0.93–10.40 s`) directly for the **real `256`-bit output hash** (extending Wave 64's `2.5r` `512`-bit full-state barrier to the `3.0r` output hash!).
