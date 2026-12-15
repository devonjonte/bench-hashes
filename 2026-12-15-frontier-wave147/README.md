# Wave 147 (TICK 44): Complete `2.63B`-State `6`-Bit `ker(θ_4)` `ΔA_4` Classification (Exactly `3` Unique `2r` Gateways, All Exploding on `χ_3^{-1}`!) & First Completely Unrestricted All-`16`-Word (`2^{512}-1` Diffs!) `BLAKE3-r3` Output-Hash Barrier!

- **Date:** `2026-12-15`
- **Phase:** `TICK 44` (full `256`-bit ordinary collisions, `hw = 0`, real fixed IV)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7727039013`

## Key Verified Results
1. **`SHA3-256-r6` (`wave147b/b2/b3`) — Complete `2.63 BILLION`-State `6`-Bit `ker(θ_4)` `ΔA_4` Exhaustive Classification:**
   - `6`-bit `(4+2)` `ker(θ_4)` `ΔA_4` (`79,750` orbits = `5.10M` states): **`79,750 / 79,750` (`100.0000%`) `(K, V)`-killed (`0` survivors!)**.
   - `6`-bit `(2+2+2)` `3`-column `ker(θ_4)` `ΔA_4` (`40,960,000` orbits = `2,621,440,000` states): **`40,959,946 / 40,960,000` (`99.999868%`) `(K, V)`-killed in `0.535 s`**, **`51 / 54` remaining `W = ∞ UNSAT [drat-trim 0.24 s]`**, leaving **EXACTLY `3` UNIQUE `2`-ROUND `W = ∞ SAT` ORBITS IN ALL `2.63 BILLION` STATES:**
     - `G1` (new `5`-row `ΔB_4`, `1,1,0;1,3,0;2,0,48;2,4,48;3,1,53;3,4,53`): `W_4=11 + min W_5=2 = 13`, pullback **`hw(ΔA_3) <= 128 UNSAT`**!
     - `G2` (`cyc[0]`, `2,0,0;2,4,0;3,0,34;3,3,34;4,3,47;4,4,47`): `W_4=12 + min W_5=0 = 12`, pullback **`hw(ΔA_3) <= 256 UNSAT`**!
     - `G3` (new `6`-row `ΔB_4`, `2,0,0;2,4,0;3,1,12;3,3,12;4,1,47;4,4,47`): `W_4=12 + min W_5=8 = 20`, pullback **`hw(ΔA_3) <= 256 UNSAT`**!
2. **`BLAKE3-r3` (`wave147c`) — First Completely Unrestricted All-`16`-Word (`2^{512}-1` Diffs!) & Full `8`-Word `R0_Diag` (`2^{256}-1` Diffs!) `HR = 6` Real `256`-Bit Output-Hash (`--free-r0`) Barriers:**
   - **ALL `16 / 16` WORDS (`2^{512} - 1` arbitrary diffs — ZERO word restriction, ZERO MSB restriction!):** **`W(R1 + R2) <= 8 UNSAT` (`20.00 s`)!**
   - **FULL `8`-WORD `R0_Diag` `{8..15}` (`2^{256} - 1` arbitrary diffs):** **`W(R1 + R2) <= 16 UNSAT` (`29.09 s`)!**
   - **FULL `4`-WORD `R0_Diag mx` `{8,10,12,14}` (`2^{128} - 1` diffs):** **`W(R1 + R2) <= 24 UNSAT` (`54.48 s`)!**
   - **FULL `4`-WORD `R0_Col my` `{1,3,5,7}` (`2^{128} - 1` diffs):** **`W(R1 + R2) <= 16 UNSAT` (`30.56 s`)!**
   - **ALL `6 / 6` `2`-word pairs of `{8,10,12,14}`:** **`W <= 24 UNSAT` (`16.73–32.68 s`)!**
