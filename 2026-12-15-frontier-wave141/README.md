# Wave 141 (TICK 41): `100.000%` `1,280,800`-State `hw(ΔA_4) <= 2` Concrete-Pair `(K, V)` Wall on `SHA3-256-r6` & Complete All-`16/16` Unrestricted Non-MSB `BLAKE3-r3` Output-Hash Barriers!

- **Date:** `2026-12-15`
- **Phase:** `TICK 41` (full `256`-bit ordinary collisions, `hw = 0`, real fixed IV)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7724420109`

## Key Verified Results
1. **`SHA3-256-r6` (`wave141b3` + `wave141b4`) — Complete `100.0000%` `(K, V)` Concrete-Pair Obstruction Across ALL `hw(ΔA_4) <= 2` (`1,280,800` States, Kernel AND Non-Kernel!) & ALL `155` Single-Column `ΔA_4` Orbits:**
   - Pure `(K, V)` affine-hull propagation through `L_4 → χ_4 → L_5` kills:
     - **ALL `155 / 155` nonzero single-column `ΔA_4` orbits** (`hw ∈ {1, 2, 3, 4, 5}`, `9,920` states),
     - **ALL `25` `1`-bit (`1,600` states) + ALL `50` same-col `dz = 0` kernel (`3,200` states) + ALL `3,950` same-col `dz != 0` non-kernel (`252,000` states) + ALL `16,000` distinct-col non-kernel (`1,024,000` states) = `20,025 / 20,025` orbits = `1,280,800 / 1,280,800` (`C(1600,1) + C(1600,2)`) `hw(ΔA_4) <= 2` states (`100.0000%`, `0` survivors in `0.16 s`)!**
   - Random `3`-bit `ΔA_4` sample: `9,988 / 9,988` (`100.00%`) distinct 3-bit states also `(K, V)`-killed.
2. **`BLAKE3-r3` (`wave141c2` + `wave141c3`) — First Complete All-`16/16` Single-Word Unrestricted Non-MSB (`2^{32}-1` Arbitrary Diffs/Word!) Real `256`-Bit Output-Hash (`HR = 6`, `--free-r0`) Barrier Table:**
   - `R0_Diag my` (`m[9,11,13,15]`): `W(R1+R2) <= 64 UNSAT [drat-trim]` (`4/4`).
   - `R0_Diag mx` (`m[8,10,12,14]`): **`W(R1+R2) <= 40 UNSAT`** (`4/4`, `48.7–58.8 s`).
   - `R0_Col my` (`m[1,3,5,7]`): **`W(R1+R2) <= 32 UNSAT`** (`4/4`, `20.6–35.4 s`).
   - `R0_Col mx` (`m[0,2,4,6]`): **`W(R1+R2) <= 20 UNSAT`** (`4/4`, `10.7–23.1 s`; `m[2,4,6] <= 24 UNSAT`).
3. **`SHA256-r39` (`wave141a` + `wave141a4` + `wave141a5`) — `CORE_31-NAF5` Signed-Bit Bridge Diagnostics:**
   - Difference-only concrete `Steps 8..17` SAT (`>180` free Step-17 base bits) timed out at `90 s`; unconstrained signed-bit `{0,+,-}` `Steps 8..17` bridges to `K_31-NAF5` and `K_31-MAX` solved in `11.4–14.3 s` (`5` SAT paths, `act[9..15] = 214–223`), and all `4/4` dense signed paths failed concrete lifting in `0.03 s` due to uncoupled multi-step `Ch`/`Maj` base-bit contradictions.
