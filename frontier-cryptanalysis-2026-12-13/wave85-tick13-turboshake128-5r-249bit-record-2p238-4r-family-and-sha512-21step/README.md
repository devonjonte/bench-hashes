# Wave 85 (TICK 13 — Offensive Strike): Live `249/256`-Bit `5`-Round `TurboSHAKE128` Record, `2^{238}` `O(1)` `4`-Round Collision Family (`+163`-Bit Leap), `139/139` `8`-Bit `RHO`-Cycle `5`-Round Obstruction, `531,441`-Preimage `ΔB_3` Optimizer, & Fresh `21`-Step `SHA-512` Collision

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7685373885`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7685373885)
- **Spend delta:** `$5.62` / `33` turns (Cumulative Waves 1–85 + public repo: `$199.74` / `1,319` turns)
- **Compute host:** `x86-workhorse` (64-thread Zen-4, `kissat`, GCC `-O3 -fopenmp`)

## 1. Headline Breakthroughs

1. **World-Record Live `249 / 256`-Bit (`hw = 7`, exact random probability `2^{-212.38}`) `5`-Round (`5/12`) `Keccak-p[1600, 5]` (`RC[0..4]`) `TurboSHAKE128`-Rate (`167` B, `pad = 0x9F`) Near-Collision (`wave85d`):**
   - Swept `2^{30} = 1,073,741,824` distinct pairs in **`22.14 s`** on 64 threads inside the `3`-round-locked `c6[4]` subspace (`dim_3r = 68`), capturing a live `167`-byte pair `(M1, M2)` with `hw(ΔA_2) = 6`, `hw(ΔA_3) = 6`, `hw(ΔD_4) = 1`, and **`hw(ΔD_5) = 7` (`249 / 256` matching bits; first 64 bits `b24f95e497527144` identical!)**, beating our Wave 73 `248/256` (`hw = 8`) record:
     - `H5(M1) = b24f95e4975271444d87f24cdaab0d31f5271fab6c946743db0d47c7fd1baa8e`
     - `H5(M2) = b24f95e4975271447d87f24cdaab0c31e5271fab6c946743db0d47eefd1baa8e`
     - `XOR5   = 0000000000000000300000000000010010000000000000000000002900000000`
   - Independently verified alongside both official KATs (`TurboSHAKE128("")[:8] = 1e415f1c5983aff2` on `RC[12..23]` and `SHA3-256("")[:8] = a7ffc6f8bf1ed766` on `RC[0..23]`); full 167-byte witness stored in `wave85d_TURBOSHAKE_5R_249BIT_RECORD_WINNER.json`.

2. **Massive `+163`-Bit Leap on `3`-Round-Locked `O(1)` `4`-Round Full `256/256`-Bit `TurboSHAKE128` Collisions (`2^{75} -> 2^{238}`!) (`wave85e`):**
   - Requiring `DDT[dx][dy] >= 4` (`hw(ΔB_0) == 2`, `EQS == 3` on all 320 rows -> `eq0 = 960` instead of `~1,142`) inside the Round-0 `Kissat` witness (`SAT` in **`0.06 s`**) lifted the `100%`-affine `B_1` subspace from `linB1_dim = 194` to **`376`**, the totally isotropic `R_2` subspace to **`len(iso) = 250`**, and the exact prob-`1.000000` `3`-round-locked `O(1)` `4`-round collision family dimension from **`75` (`2^{75}`) to `238` (`2^{238}` pairs — `2^{163}×` larger!)**, verified **`1,000 / 1,000`** live across all `238` basis vectors (`wave85e_DDT4_2P238_RESULTS.json`).
   - Also diagnosed the narrow-rate `R_0` linear-dependency wall for pure `DDT >= 4` (`eq0 = 960`) without concrete `M_1` encoding on `SHA3-256` (`min_inc = 36` over 5 seeds) and `SHA3-224` (`min_inc = 23` over 5 seeds).

3. **Exhaustive `9,109,504`-Branch `139 / 139` `8`-Bit `RHO`-Cycle `5`-Round Obstruction & Global Optimality of `c6[4]` (`wave85a1`–`a3`, `wave85c`):**
   - Exhaustively scanned all `50` `2`-bit `ker(θ)` `ΔA_3` (`800` `χ_3` branches: `0` zero-forbidden-slice `5r` collision trails; best `bad = 2` on `(3,1)+(3,4)`), all `4`-bit `ker(θ) -> ker(θ)` and exact `B5[0..3] == 0` MITM branches (`0` hits), all `8` `6`-bit `RHO`-cycles (`32` zero-forbidden-slice `5r` trails on `c6[5]`, `W(R3+R4) = 12, W_R4 = 0`), and all `139` `8`-bit `RHO`-cycles (`2,280` zero-forbidden-slice `5r` trails, min `W = 15` on `c8[74]`).
   - Locked at `ΔA_3 = L(cyc)`, scanned all `8` `6`-bit and all `139` `8`-bit `RHO`-cycles (`4.90 s`): **ZERO** hit `hw = 0` at `5` rounds; the exact `8`-bit minimum is **`hw = 7` (`249/256`, `c8[80]`, `W_R3 = 16`)**, proving **`c6[4]` (`min hw = 6`, `250/256`, `W_R3 = 12`) is the unique global optimum across all `147` `6`-bit and `8`-bit `RHO`-cycles**!

4. **Exhaustive `531,441`-Preimage `ΔB_3` Optimizer Shatters the `1,336`-Bit Free-Bit Barrier on `5`-Round `TurboSHAKE128` (`wave85a4`–`a12`):**
   - Searching all `9^6 = 531,441` `χ_2` preimages `ΔB_3` of `cyc[0]` in **`0.04 s`** of 64-core C discovered global-optimum `dxs = [6, 13, 14, 30, 16, 16]`, slashing active rows of `ΔA_2 = L^{-1}(ΔB_3)` from `320/320` down to **`162/320` (`158` zero rows!)** and `eq1` from `740..1,129` down to **`372`** (`tot = 390`).
   - On `TurboSHAKE128` (`1,336` free bits), `2`-round SAT trails to `dA2` achieved positive spare degree of freedom across all regimes: `+4` (`all_hw2`: `eq0=960+eq1=372=1,332`), `+13` (`hw0_or_hw2`), `+63` (`hw1_or_hw2`), and `+101` (`hw_le2`: `eq0=863+eq1=372=1,235`).
   - Causally verified `GF(2)` + `Q`-column elimination (`0 / 1,600` bit mismatches) reduced `pure_u` linear inconsistencies monotonically from `8..17` (`all_hw2`) down to **`bad = 1` out of `12` dependencies** (`seed = 13293` & `seed = 50738`, across `368` SAT solutions at `max_hw2 = 180`), pinpointing the exact `~12`-dependency `A_1`-constant-space obstruction blocking `bad == 0`.

5. **Disjoint-Seeded `5`-μs Banded Automaton (`S0Solver64`) `22`-Step `SHA-512` Push (`wave85b`):**
   - Fixed OpenMP `splitmix64` seeding to `100%`-disjoint `sm(sm(seed))`; evaluated **`25,493,698` unique roots** in `60 s` on 64 threads -> `57,860` `D1` (`129` parents) -> `178` `D2` (`7` parents, yielding a fresh live **`21`-step real fixed-IV full `512/512`-bit `SHA-512` collision** in **`5.98 s`**, `H21 = 4fc6b0f9bd852d9aa24568ff24e58c1e389a166ee8c56acc6088d480aa29a7a31c1a168b7d77af7960f12788d3fcb87eec853e4e7ecbd55849563cc5b26d975c`) -> `0` `D3` (confirming `SHA-512`'s `b ≈ 0.003`/step domino decay).

## 2. Files Included

- `wave85a1..a12_*.py`, `wave85a5_5R_TRAIL_UNDER_RATE_WINNER.json`, `wave85a6_5r_trails.json`: `5r` `TurboSHAKE128` / `SHA3-256` tail enumeration, `531,441`-preimage `ΔB_3` optimizer, `GF(2)` + `Q`-elimination solver, and 64-core parallel `bad == 0` hunter.
- `wave85b_SHA512_22STEP_DISJOINT_SMASH.cpp`: `100%`-disjoint-seeded 64-core `SHA-512` `S0Solver64` automaton.
- `wave85c_5R_250BIT_CYC5_AND_ZSHIFT_RESCUE.py`, `wave85c_best_{6,8}bit_cyc_5r.json`: Exhaustive `147`-cycle (`6`-bit & `8`-bit) `5r` min-weight census.
- `wave85d_LIVE_5R_250BIT_TURBOSHAKE_CYC4_RECORD.py`, `wave85d_TURBOSHAKE_5R_249BIT_RECORD_WINNER.json`: Live `249/256`-bit (`hw = 7`) `5`-round `TurboSHAKE128` near-collision solver & verified witness.
- `wave85e_DDT4_2P238_3RLOCK_TURBOSHAKE.py`, `wave85e_DDT4_2P238_RESULTS.json`: `DDT >= 4` `2^{238}` `3`-round-locked `O(1)` `4r` `TurboSHAKE128` collision family generator & `1,000/1,000` verifier.
- `SHA256SUMS`, `BLAKE3SUMS`: Cryptographic dual-hash inventory.
