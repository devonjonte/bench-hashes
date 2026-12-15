# Wave 145 (TICK 43): Two Exact Global Floors Pinned — `SHA3-256` `3r W = ∞` `hw(ΔB_4) = 3` (`SAT` vs `≤ 2 UNSAT`) & `BLAKE3` `G_5 × G_7` `hw = 1` (`255/256` `SAT` vs `0 UNSAT`), Plus `2^{128}-1` `4`-Word Unrestricted Non-MSB `BLAKE3-r3` Barrier!

- **Date:** `2026-12-15`
- **Phase:** `TICK 43` (full `256`-bit ordinary collisions, `hw = 0`, real fixed IV)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7726370095`

## Key Verified Results
1. **`SHA3-256-r6` (`wave145b` + `wave145b2`) — Exact Global `3`-Round `W = ∞` `hw(ΔB_4)` Floor Pinned to `EXACTLY 3`:**
   - Beside `hw(ΔB_4) <= 2 UNSAT [drat-trim 42.20 s]` (`1,280,800` states), found exact **`hw(ΔB_4) = 3` `SAT` witness** `[(1, 1, 0), (4, 1, 30), (4, 4, 24)]` (`78.74 s`, seed 3).
   - Complete `64`-branch `χ_3` analysis (`wave145b2`): unique `1/64` branch `dy = [18, 28, 28]` (`hw(ΔA_4) = 8`, `hw(ΔB_5) = 80`), **exact minimum `3`-round weight `W_3 + W_4 + W_5 = 6 + 156 + 117 = 279`** (`hw(ΔA_3) = 853`).
   - Also proved `hw(ΔA_4) <= 5` `l0 ∈ {23, 24}` `UNSAT` (`2.76 s`, `42.46 s`).
2. **`BLAKE3-r3` (`wave145c` + `wave145c2`) — Double Exact-Boundary Breakthrough:**
   - **Exact `47v63B` joint `G_5 × G_7` `2.0r` folded floor pinned to `EXACTLY hw = 1` (`255 / 256`!):** Beside `hw = 0 UNSAT [drat-trim 39.62 s]`, decoded & independently verified concrete **`hw = 1` witness** (`out[0,1,2,4,5,6,7] == 0`, only `out[3] = 0x00000004`, `53.22 s`, seed 4).
   - **First `4`-word `{m[9], m[11], m[13], m[15]}` (`2^{128} - 1 = 3.4 × 10^{38}` arbitrary diffs!) unrestricted non-MSB `HR = 6` (`--target folded --free-r0`) barrier:** **`W(R1+R2) <= 24 UNSAT [drat-trim 42.47 s]`**, plus ALL `4/4` `3`-word subsets `W <= 24 UNSAT [drat-trim]` (`{9,11,13}` & `{11,13,15}` `<= 32 UNSAT`).
3. **`SHA256-r39` (`wave145a`):** Discovered `Y_3 = 0x003000c0` (`16` Row-19 hits) is active on `K_31-NAF5` (`Y_1, Y_2, Y_4, Y_5` have `0` hits).
