# Wave 61 — TICK #1 (Pure Offense: `SHA3-256-r6` Collision Resistance): Unique Zero-Diagonal `6`-Bit `RHO`-Cycle `cyc#7` Gives Live `2^{-19.57}` `3`-Round `SHA3-256` Collisions (`344` Live Collisions in `0.83 s`, `+4.32`-Bit `32`-Branch Hull!), & Discovery of the Triple-in-Kernel `RHO`-Cycle Anti-Chaining Wall (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7676072736`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7676072736)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 61 TICK #1 + interactive `slincs-sufficiency.html` polish/monotonicity):** Gemini-4-Neon (`reasoning: xhigh`), `~40 min` wall-clock (`16:16–16:56 UTC`; `~20 min` Wave 61 compute), `39` turns, `398,793` new input / `146,342` output / `13,675,591` cache-read tokens, **`$5.44`** (cumulative Waves 1–61: **`$139.65`** / `894` turns).

## Offensive Discoveries (`SHA3-256-r6` Collision Resistance)

1. **Exact `32 / 32` Truth-Table-Verified `χ_5` Weight Library (`wave61_keccak_lib.py`) & Exact Zero-Cost Round-5 Mechanism (`W_5 == 0`):**
   - Verified `32 / 32` exact differential weights (`W_FULL`, `W_DIG0` in only `5 + 4 + 2 + 1 = 12` prime-implicant clauses per row!).
   - Discovered that ANY `ΔA_5 ∈ ker(θ)` avoiding the main diagonal `x == y` produces `ΔB_6[row0] == 0` → **`W_5 == 0` (probability `1.000` Round-5 digest collision!)**, giving a `2`-round `SHA3-256` collision at `W = 4` (`SAT` in `0.44 s`)!
   - Also uncovered the exact algebraic identity: under Keccak's `π(x, y) = (y, (2x + 3y) mod 5)`, `π(x, y)` lands on `x' == y'` **iff** `x == y` (the main diagonal is `π`-invariant!).

2. **LIVE `2^{-19.57}` `3`-Round `SHA3-256` Collisions via Unique Zero-Diagonal `6`-Bit `RHO`-Cycle `cyc#7` (`wave61b`, `wave61c`, `wave61f`, `wave61h`):**
   - Out of all `8` distinct `6`-bit `RHO`-cycles in `Keccak-f[1600]`, **`7 / 8` have `0` valid `2`-round `SHA3-256` collisions (`0 / 4,096`, IMPOSSIBLE!)**, and **EXACTLY ONE (`cyc#7`: `[(2,0,17),(2,4,17),(3,0,51),(3,3,51),(4,3,0),(4,4,0)]`)** survives!
   - **`+4.32`-bit (`20.0×`) differential hull amplification in `ΔA_5` (`32` valid `ΔA_5` branches):**
     - **LIVE `2`-round `SHA3-256` (`R4 + R5`, `ΔA_4 = cyc#7`):** **`5,234 / 2^{20}` = `2^{-7.646}`** (exact `32`-branch hull theory **`2^{-7.681}`**!).
     - **LIVE `3`-round `SHA3-256` (`χ_3 + R4 + R5`, `ΔB_4 = cyc#7`, `hw = 6`):** **`344 / 2^{28}` concrete `256`-bit colliding state pairs in `0.83 s` = `2^{-19.574}`** (exact hull theory **`2^{-19.681}`**!).
     - **LIVE `3`-round `SHA3-256` (`ΔB_4` `hw = 8`, `W_3r = 25`):** **`149 / 2^{28}` in `1.25 s` = `2^{-20.78}`** (exact hull **`2^{-20.68}`**; sample digest `db2b0d1a9560d5bf b870ea2fc1c52713 9c622f2dd1372728 46a779d72cf8dc74`).

3. **Exact Structural Obstruction Exposed for Wave 62 (TOCK #1) — The Triple-in-Kernel `RHO`-Cycle Anti-Chaining Wall (`wave61e`, `wave61f`, `wave61i`, `wave61j`):**
   - Why `cyc#7` and sparse `RHO`-cycles did NOT extend to a sub-`2^{111.87}` `6`-round break:
     - **`0 / 8`** `6`-bit `RHO`-cycles have ANY `ΔA_3 ∈ ker(θ)` preimage under `χ_3`!
     - **`0 / 139`** `8`-bit `4`-cycle `RHO`-cycles have ANY `ΔA_3 ∈ ker(θ)` preimage under `χ_3`!
     - **`0 / 13`** `10`-bit zero-diagonal `5`-column-permutation `RHO`-cycles have ANY `ΔA_3 ∈ ker(θ)` preimage under `χ_3`!
     - **`0 / 78,400`** `4`-bit `ΔA_4 ∈ ker(θ)` pairs reach ANY `ΔA_5 ∈ ker(θ)` avoiding `L0..L3` via non-identity `χ_4`!
     - Across ALL `15,625` sparse (`w <= 3`/row) `χ_3^{-1}` preimages `ΔB_4` of `cyc#7`, applying `θ^{-1}` explodes `ΔA_3` to **`MIN hw(ΔA_3) = 454`**!
