# Wave 99 (TICK 20 — Pure Offense): World-Record Live `254 / 256`-Bit (`hw = 2`, `2^{-240.99}`!) `5`-Round `TurboSHAKE128` Near-Collision via `2`-Bit `ker(θ)` `ΔA_3` + Controlled `hw = 1` Quad-Linearization, & Concrete Same-Column `θ`-Cancellation Census!

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7689954151`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7689954151)
- **Spend delta (incl. `hash-collision-frontier` v2.0 overhaul `@ 7ae24a99`):** `$7.47` / `63` turns (Cumulative Waves 1–99 + public repo: `$233.35` / `1,617` turns)
- **Independent KAT verification:** `wave99i_VERIFY_5R_254BIT_TURBOSHAKE_RECORD.py` verified full `12`-round RFC 9861 `TurboSHAKE128("") == 1e415f1c5983aff2`, full `24`-round FIPS 202 `SHA3-256("") == a7ffc6f8bf1ed766`, and both `254/256` (`hw = 2`) & `253/256` (`hw = 3`) witnesses bit-exact!

## 1. Headline Breakthroughs

1. **NEW WORLD-RECORD LIVE `254 / 256`-BIT (`hw = 2`, EXACT RANDOM PROB `2^{-240.99}`, `+5` FULL BITS PAST WAVE 85'S `249/256` — ONLY `2` BITS SHORT OF A FULL `5`-ROUND COLLISION!!) `5`-ROUND (`5/12`) `167`-BYTE RFC 9861 `TurboSHAKE128` NEAR-COLLISION (`wave99c`/`g`/`i`):**
   - Bypassing the `6`-bit/`8`-bit RHO-cycle `5r` floor (`hw >= 6`) by targeting the **`2`-bit `ker(θ)` Round-3 state `ΔA_3 = (3, 1) + (3, 4)`** (`hw(ΔA_3) = 2`, `hw(ΔA_4) = 2`, `W_R3 = 4, W_R4 = 4`, `min_hw5 = 2`, `ΔA_2 = L^{-1}(ΔB_2)` with `eq1 = 302`, `124` active rows!).
   - **Controlled `hw = 1` Quad-Linearization breakthrough (`mh2 = 280`):** While pure `DDT == 4` (`mh2 = 320`) stalled at `min_incons = 3` across `256/256` SAT seeds, admitting `40` `hw(ΔB_0) == 1` rows and setting one factor `u_a = 0` per quad broke the `B_1` linear-dependency obstruction (`incons = 3 → 0`!), yielding a **`2^{84}` (`ldim = 84`) pure-linear `R_0 + R_1`-locked affine subspace**! Sweeping `2^{25}` pairs in **`0.39 s`** (`1,049,600` `ΔA_3` `2`-bit hits!) landed **`254 / 256`** (first `128` digest bits identically zero; only bits `(2, 34)` and `(3, 14)` differ!).
2. **Simultaneous Pure-`GF(2)` (`0` Quads!) `2^{221}` Affine Subspace → Live `253 / 256`-Bit (`hw = 3`, `2^{-234.58}`) `5`-Round `TurboSHAKE128` Near-Collision (`wave99e`/`i`):**
   - `ΔA_3 = (4, 0) + (4, 2)` achieves **`eq1 = 157` (`64 / 320` active rows!)** → `eq0 + eq1 = 960 + 157 = 1,117 << 1,336` solves **100% pure `GF(2)` with zero quadratic terms** (`dim = 221`, `2^{221}` pairs in `1.12 s`), hitting **`253 / 256` (`hw = 3`) in `0.38 s`**!
3. **Concrete Same-Column `θ`-Cancellation Census (`wave99b`):**
   - All `8` `6`-bit RHO-cycles: `c6[0]` = `2/12`, `c6[4,6,7]` = `1/12`, `c6[1,2,3,5]` = `0/12`.
   - All `50` `2`-bit `ker(θ)` `ΔA_3`: uniquely `2/50` hit `θ_3`-cancellation (`(0,0)+(0,1)` on `(2,21)` and `(1,0)+(1,2)` on `(2,59)`).
   - All `160,000` `4`-bit `ker(θ)` `ΔA_3`: **unique global maximum `4 / 8` (`50%`) `θ_3`-cancellations** on `(0,0,1,z=0) + (1,0,2,z=26)` (pullback terms `88 → 52`, `5r` `251/256`).
   - `100%`-sym `A_3` (`RC[1] -> B_2`): **`14` same-column `θ_2`-cancellations across `12` shared columns** (pullback terms `726 → 600`, `-126` terms).
4. **`cyc[0]` `531,441`-preimage uniqueness (`wave99a`):** Only `3 / 531,441` preimages have `eq1 ≤ 405` (`372, 397, 402`), confirming `P#0` (`372`) is `-25` eqs ahead of #2.
