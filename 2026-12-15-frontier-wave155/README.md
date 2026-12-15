# Wave 155 (TICK 48): `BLAKE3` & `BLAKE2s` All-`16`-Word (`2^{512}-1`) `W <= 12 [drat-trim]` (`+13` Receipts!) & `SHA3-256` `hw(ΔA_4) <= 5` `133B`-State `z_win = 9 [drat-trim]` + `12.5B`-State `(K, V)` Wall!

- **Date:** `2026-12-15`
- **Phase:** `TICK 48`
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7728843397`

## Key Verified Results
1. **`BLAKE3-r3` & `BLAKE2s-r3` (`wave155a2` + bonus free-start `wave155a`) — `13` New `drat-trim s VERIFIED` Receipts:**
   - **ALL-`16`-WORD (`2^{512} - 1` arbitrary diffs, `--free-r0`, real fixed-IV `256`-bit folded output):** BOTH `BLAKE3-r3` (`W <= 11 [110.30 s]`, `W <= 12 [237.20 s]`, `W <= 13 UNSAT 91.11 s`) AND `BLAKE2s-r3` (`W <= 11 [107.52 s]`, `W <= 12 [223.26 s]`) certified `UNSAT [drat-trim s VERIFIED]`!
   - **`R0_Diag8 {8..15}` (`2^{256}-1`):** `BLAKE3` `W <= 18 [225.91 s]`, `W <= 20 [275.38 s]`; `BLAKE2s` `W <= 18 [217.32 s]` (`drat-trim`)!
   - **`R0_Col8 {0..7}` (`2^{256}-1`):** `BLAKE3` `W <= 12 [115.45 s]`, `W <= 14 [193.33 s]` (`drat-trim`)!
   - **`{0,2,4,6}` (`2^{128}-1`):** `BLAKE3` `W <= 16` certified BOTH fixed-IV (`135.83 s`) AND **arbitrary `512`-bit free-start IV** (`110.18 s`, caught via `iv_mode` audit!); **`{1,3,5,7}`:** `W <= 12 [36.08 s]`, `W <= 16 [111.57 s]` (`drat-trim`)!
2. **`SHA3-256-r6` `hw(ΔA_4) = 5` `2`-Round `W = ∞` Wall (`wave155b`..`b4`):**
   - Exhaustively closed ALL `100%` of `(3+1+1)` (`1/2/3`-col = `4.06B` states, `0` KV survivors) joining `100%` of `c4_nz = 1` (`8.44B` states) = `12.50B` exhaustive `hw = 5` states with `0` survivors!
   - Proved ALL `hw(ΔA_4) <= 5` states within ANY `9` consecutive slices (`z_win = 9`, `133.0B` states!) **`UNSAT [drat-trim s VERIFIED]` in `12.71 s`** (`z_win = 8` in `6.28 s`), plus `0 / 100M` random `(2+1+1+1)` KV survivors & `0 / 200` `c4_nz = 5` KV survivors `SAT` (`200/200 UNSAT` in `0.11 s`!), vs causal `hw <= 6 ker(θ_4)` `SAT` in `27.20 s` (rediscovering `G5`).
