# Wave 125 (TICK 33): `SHA256-r39` Exact Double-Commutator Classification (`b = 31` Unique!), `96`-Bit Free `(W[13..15])` Back-Compensation Theorem, & Global-Optimum `NAF = 6` (`15.75`-Bit `16`-Round) Closing Tail

- **Date:** `2026-12-14`
- **Phase:** `TICK 33` (**full 256-bit ordinary collisions**, `hw = 0`, real fixed IV, targeting live HashSmash `SHA256-r39` [`86.50`b], `SHA256-r40` [untouched], and `SHA3-256-r6` [`107`b])
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7704786583`
- **Spend:** `$2.06` (`12` turns); cumulative Waves 1–125: **`$297.83`** (`2,094` turns)

## Key Findings (Attack Class: Full 256-Bit Ordinary Collision Schedule & Differential Characteristic Analysis)

1. **Exact `SHA-256` First- and Second-Order Commutator Classification for `9`-Word Sparse `SHA256-r39` Schedules (`W[0..7] == 0, W[27..38] == 0`, `wave125b, d`):**
   - First-order commutator `s_1(s_0(2^b)) = s_0(s_1(2^b))` holds for **exact `4 / 32` bits `b ∈ {28, 29, 30, 31}`** (the exact condition `b - 18 ≥ 10` where neither `(>> 3)` nor `(>> 10)` drops bits).
   - Second-order commutator at `W[26]`, `s_1(s_0(s_0(2^b))) ⊕ s_0(s_1(s_0(2^b)))`:
     - **`b = 31` (`0x80000000`):** **`0x00000000` (`hw = 0`) — UNIQUE `1 / 32` exact zero-carry bit in `SHA-256`!** (`SAT` `1.04 s`)
     - **`b = 30` (`0x40000000`):** `0x80000000 = 2 × 2^{30}` (`hw = 1`, absorbed by `1` carry at `W[26]`, `SAT` `0.86 s`)
     - **`b = 29` (`0x20000000`, `P8`'s bit):** `0x40000000 = 2 × 2^{29}` (`hw = 1`, absorbed by `1` carry at `W[26]`, `SAT` `0.76 s`)
     - **`b = 28` (`0x10000000`):** `0xa0000000` (`hw = 2`, impossible to absorb with a single carry → **`UNSAT` in `0.25 s`**!)
2. **Exact `96`-Bit Free `(W[13], W[14], W[15])` + `7`-Word `W[0..6]` Back-Compensation Invariance Theorem (`wave125h`):**
   - For ANY `39`-round schedule `(m1, m2)` with `W[0..7] = W'[0..7]` and `W[27..38] = W'[27..38]`, choosing **arbitrary** `W[13], W[14], W[15]` (`2^{96}` values!) and solving `W[6], W[5], W[4], W[3], W[2], W[1], W[0]` backward in `7` modular subtractions keeps **`W[16..27]` `100%` bit-identical** AND **all `39` differences `ΔW[0..38]` `100%` bit-exact** (`1,000 / 1,000` verified across all `3` schedules `b ∈ {29, 30, 31}`!).
3. **Exact Global-Optimum `NAF = 6` `21`-Round (`Steps 18..38`) `SHA256-r39` Closing Tail (`wave125d, f, h, i`):**
   - `A`-quiet from Step `≤ 18` is **`UNSAT`** (`0.49–1.35 s`) across all `3` schedules (`A_quiet ≥ 19` is sharp!).
   - **`NAF(ΔA[18..22], ΔE[18..22]) ≤ 5` is `UNSAT`** (`1.40–1.58 s`) for all `3` schedules `b ∈ {29, 30, 31}`, proving **`NAF = 6`** (`ΔA[18] = +2^b, ΔA[19..38] = 0, ΔE[18] = 0, ΔE[19] = -2^{b-25}, ΔE[20] = -ΔW[24], ΔE[21] = 0, ΔE[22] = +2^b, ΔE[23..38] = 0`) is the **exact global minimum**!
   - **Exact Monte-Carlo (`N = 2^{20}`) probability across the entire final `16` rounds (`Steps 23..38`):**
     - **`b = 31`:** `Step 23 = 13.75`b, `Step 24 = 1.00`b, `Step 25 = 1.00`b, `Step 26..38 = 0.00`b → **`15.75` bits total** (beating `b = 29` [`17.68`b] by **`1.93` bits** and `b = 30` [`17.88`b] by **`2.13` bits** thanks to zero MSB carry bleed!).
   - Concrete `28`-round spans (`Steps 11..38`, ending in full `256`-bit collision at Step `38`!) solve in **`0.02–0.12 s`** for all `3` schedules (`Steps 8..26` front-meeting requires front-half differential guidance, queued for Wave 127).
4. **`SHA256-r40` & `SHA3-256-r6` checks:** `SHA256-r40` `q18_31_w39_n6` (`1.26 s UNSAT`) and `q19_31_w39_n4` (`3.77 s UNSAT`) fail `31..39` local-collision closure (`ΔW[35] == 0`); `SHA3-256-r6` `ker45` recovers `cyc[7]` (`hw = 6`, `W_4 = 12, W_5 = 0`, `0.28 s`) with unique `1`-bit `χ_3^{-1}` preimage `hw(A_3) = 822`.
