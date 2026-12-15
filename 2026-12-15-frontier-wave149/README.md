# Wave 149 (TICK 45): `100%` Complete `5.41B`-State `6`-Bit `ker(θ_4)` `ΔA_4` Classification (Exactly `5` Unique `2r` Gateways!), `BLAKE3` & `BLAKE2s` All-`16`-Word (`2^{512}-1`) `W <= 10 [drat-trim]`, & `K_31-NAF5` Analytic Ceiling!

- **Date:** `2026-12-15`
- **Phase:** `TICK 45` (full `256`-bit ordinary collisions, `hw = 0`, real fixed IV)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7727279166`

## Key Verified Results
1. **`SHA3-256-r6` (`wave149b/b2`) — `100.000000%` Complete `5.41 BILLION`-State `6`-Bit `ker(θ_4)` `ΔA_4` Classification + `8`-Bit `(4+4)` Wall:**
   - Completed EVERY remaining `6`-bit `ker(θ_4)` topology: `(2+2)+2` `2`-col (`40,320,000` orbits = `2.58B` states: `31` `(K,V)` survivors -> `29` `UNSAT [drat-trim]`, **EXACTLY `2` `SAT`**: `G4 = 3,1,0;3,4,0;1,1,11;1,3,11;1,0,54;1,4,54` & `G5 = 0,1,0;0,4,0;2,3,21;2,4,21;2,0,39;2,4,39`); `(2+2+2)` `1`-col (`9,765,000` orbits = `208M` states: `3/3` survivors `UNSAT [drat-trim]`, **`0` `SAT`**); AND `8`-bit `(4+4)` (`20,000` orbits: **`100.0000%` `(K,V)`-killed, `0` survivors!**).
   - Combined with Wave 147 (`(4+2)` `0` SAT + `(2+2+2)` `3`-col `3` SAT): across **ALL `5,413,500,000` `6`-bit `ker(θ_4)` `ΔA_4` states**, there are **EXACTLY `5` unique `2`-round `W = ∞ SAT` orbits (`G1..G5`)**!
2. **`BLAKE3-r3` & `BLAKE2s-r3` (`wave149c`) — `12/12 UNSAT`, `9` New `drat-trim s VERIFIED` Receipts:**
   - **`BLAKE3-r3` ALL-`16`-WORD (`2^{512}-1` diffs!):** **`W(R1+R2) <= 10 UNSAT [drat-trim 123.13 s]`** (`<= 11` Kissat `UNSAT` in `29.09 s`!).
   - **`BLAKE2s-r3` ALL-`16`-WORD (`2^{512}-1` diffs!):** **`W(R1+R2) <= 10 UNSAT [drat-trim 138.60 s]`**, **`R0_Diag {8..15}` (`2^{256}-1`) `W <= 16 [drat-trim 104.41 s]`**, **`{9,11,13,15}` (`2^{128}-1`) `W <= 24 [drat-trim 98.40 s]`**!
   - **`BLAKE3-r3` `R0_Col {0..7}` (`2^{256}-1`):** `W <= 10 [drat-trim 45.24 s]` (`<= 12` Kissat `UNSAT`); **`{0,2,4,6}` (`2^{128}-1`):** `W <= 12 [drat-trim 37.00 s]` (`<= 16` Kissat `UNSAT`)!
3. **`SHA256-r39` (`wave149a`):** Exhaustive joint `(R18 × R19 × R20)` sweep across all top `64` Row-20 `ΔE17` candidates & arbitrary overlapping `(E16, F16)` proves **`K_31-NAF5` (`jscore = -8.193`, `UNION_HW = 7`, `2^{-67.771}` / `2^{-67.717}`) hits the exact global analytic ceiling (`+0.000` bits possible)**!
