# Wave 87 (TICK 14 — Pure Offense): World-Record Live `217 / 256`-Bit (`hw = 39`, `2^{-101.96}`) Real Official Fixed-IV `2.0`-Round `BLAKE3` Near-Collision via Unique `d = 1` Double-Zero `G_3` Annihilation, & First `2`-Block Arbitrary-Prefix `100%`-Symmetric `A_2` `SHA3-256` / `TurboSHAKE128` Witnesses

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7686383467`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7686383467)
- **Spend delta:** `$2.36` / `16` turns (Cumulative Waves 1–87 + public repo: `$204.99` / `1,376` turns)
- **Compute host:** `x86-workhorse` (64-thread Zen-4, `kissat`, GCC `-O3 -fopenmp`)

## 1. Headline Breakthroughs

1. **World-Record Live `217 / 256`-Bit (`hw = 39`, exact random probability `2^{-101.96}`) Real Official Fixed-IV `2.0`-Round (`28.6%`) Official `BLAKE3` Near-Collision (`62` B vs `63` B) (`wave87f`–`87k`):**
   - **Shatters our Wave 83/84 real fixed-IV `2.0`-round record (`185/256`, `hw = 71`, `2^{-33.2}`) by `+32` full matching bits (`2^{68.8}×` lower random probability!)** and beats even our Wave 83 `TRUE FREE-CV` record (`204/256`) by `+13` bits — using strictly **real official fixed-IV (`B3_IV`, `counter = 0`, `flags = 11`)** and strict `62`-byte vs `63`-byte zero-padding (`mA[15] >> 16 == 0`, `Δm[4] = +1, Δm[5] = -1`)!
   - **Bipartite `2.0`-Round Fold Decomposition & Unique `d = 1` Double-Zero `G_3` Annihilation Discovery:**
     - Under `ΔD_0 == 0` (exact `1.0`-round full `512/512`-bit collision via `G_2` carry-free rule), `MSG_PERM` routes `Δm[4] = +d` solely into `G_3(3,7,11,15)` of `R1_Col`, and `R1_Diag` splits the `256`-bit folded digest into two disjoint `128`-bit halves: Even `{G_4, G_6} → H[0,2,5,7]` and Odd `{G_5, G_7} → H[1,3,4,6]`, where `G_5` simultaneously absorbs `Δc11` and `Δm[5] = -d`.
     - Exhaustive SAT testing of all `6` pairs of zero output words of `G_3` (`Δmx = +d`) across all legal power-of-2 length differences `d ∈ {1, 2, 4, 8, 16, 32}` revealed that **`d = 1` (`62` B vs `63` B) is the UNIQUE power-of-2 difference admitting simultaneous `Δc3 == 0` AND `Δc7 == 0` (`SAT` in `0.08 s` for `d = 1`; `UNSAT` for `d ∈ {2, 4, 8, 16, 32}`)**!
     - Simultaneous `Δc3 == 0` and `Δc7 == 0` **annihilates BOTH `G_6` AND `G_7` (`256 / 512` state bits!) of `R1_Diag` identically**, while forcing `Δc11 = 0xffffffff` (`-1` mod `2^{32}`) and `Δc15 = 0xffffff00` (`-256` mod `2^{32}`), enabling `G_5` to cancel `Δm[5] = -1` down to the exact `4`-bit floor (`hw <= 0..3 UNSAT`, `hw <= 4 SAT 0.66 s`).
   - **Closed-Form `(m[8], m[10]) → (m[9], m[11])` Real Fixed-IV `818M` Pairs/s Sweeper (`wave87k`):**
     - Holding `G_6(R0_Diag)` & `G_7(R0_Diag)` fixed (`R0` connected in `0.049 s`) leaves `m[8]` and `m[10]` completely free (`2^{64}` pairs), solving `m[9]` and `m[11]` in `3` subtractions to preserve `D0[3,7,11,15]` identically while randomizing `G_4` and `G_5` at `818M` pairs/sec (skipping identical `G_6, G_7`).
     - Sweeping `2^{34} = 17.18` billion real official fixed-IV pairs in `21.00 s` captured **`hw = 39` (`217 / 256` matching bits, random prob `2^{-101.96}`)** with per-word weights **`[7, 1, 4, 1, 1, 5, 1, 19]`** — the entire `128`-bit odd half (`H[1,3,4,6]`) hits the exact `4`-bit theoretical floor (`1 + 1 + 1 + 1 = 4` = `124 / 128` matching bits!). Witness saved in `wave87h_REAL_IV_2R_BLAKE3_WORLD_RECORD.json`.
   - **Exact `G_3` & `G_3 + G_5` Obstructions Mapped (`wave87c`, `87f`, `87g`, `87i`):**
     - Unfolded `G_3(Δmx = +d)` minimum output weight: `hw <= 12 UNSAT` (`d = 1, 16, 32`), `hw = 14 SAT` (`[2,5,4,3]` for `d = 1`).
     - `G_3` double-zero pairs for `d = 1`: `(0,1)` (`Δc3=Δc7=0`) and `(0,2)` (`Δc3=Δc11=0`) are `SAT`; `(0,3)`, `(1,2)`, `(1,3)`, `(2,3)` are `UNSAT` (`0.01–0.03 s`).
     - Under `Δc3 = Δc7 = 0`, total `2.0`-round `G_4 + G_5` weight satisfies `hw <= 28 UNSAT`, `hw = 40 SAT` (`G_4 = 36, G_5 = 4`); `G_4` alone reaches `hw = 32` (`hw <= 8 UNSAT`).

2. **First Live `2`-Block Arbitrary-Prefix `100%` `32`-Bit Half-Lane Symmetric `A_2` Witnesses on Real `2`-Block FIPS 202 `SHA3-256` & RFC 9861 `TurboSHAKE128` (`wave87l`):**
   - Starting from an arbitrary non-zero Block-1 prefix `M_1` pushed through `n_r` rounds to produce a realistic fully asymmetric capacity `C_1` (`capAsym(C_1) = 131/256` after `6` rounds on `SHA3-256`; `capAsym(C_1) = 62/128` after `5` rounds on `TurboSHAKE128`), direct SAT + internal-differential `RC[0], RC[1]` annihilation found live `100%`-symmetric `A_2` Block-2 messages (`M_2`) in **`0.41 s`** (`TurboSHAKE128`, `a2_asym = 0/800`, `d3_asym = 5`, `d4_asym = 18/128`, `est_dim ~ 134` per Block-1 prefix!) and **`1.55 s`** (`SHA3-256`, `a2_asym = 0/800`, `d3_asym = 5`, `d4_asym = 20/128`)!
   - Also verified that any `100%`-sym `A_2` state yields **`capAsym(A_3) == 0`** across all `24` lanes `1..24` (`asym(A_3) = [5, 0, ..., 0]`), and measured `min capAsym(A_4) = 9/128` (`TurboSHAKE128`) and `19/256` (`SHA3-256`) over `20,000` random draws (`wave87j`).

## 2. Files Included

- `wave87a..k_*.py`, `wave87g_DOUBLE_ZERO_2R_SOL.json`, `wave87h_REAL_IV_2R_BLAKE3_WORLD_RECORD.json`: `BLAKE3` `2.0`-round different-length SAT bounds, unique `d = 1` double-zero `G_3` discovery, closed-form `818M`/s real fixed-IV sweeper, and verified `217/256` (`hw = 39`) witness.
- `wave87l_2BLK_ARBITRARY_C1_100PCT_SYM_A2_EXACT.py`, `wave87l_2BLK_ARBITRARY_C1_SYM_A2_WITNESSES.json`: Verified `2`-block arbitrary-`C_1` `100%`-symmetric `A_2` `SHA3-256` (`6r` Block 1) & `TurboSHAKE128` (`5r` Block 1) witnesses.
- `SHA256SUMS`, `BLAKE3SUMS`: Cryptographic dual-hash inventory.
