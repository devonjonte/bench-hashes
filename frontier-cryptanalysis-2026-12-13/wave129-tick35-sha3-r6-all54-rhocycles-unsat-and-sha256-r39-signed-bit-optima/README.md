# Wave 129 (TICK 35): `SHA3-256-r6` All `54/54` Simple `6/8/10`-Bit `RHO`-Cycles Closed (`W ≤ 106 UNSAT`) & `SHA256-r39` Exact Signed-Bit Global Optima (`17` / `23`) + `29`-Round Concrete Full-Schedule Witness

- **Date:** `2026-12-14`
- **Phase:** `TICK 35` (**full 256-bit ordinary collisions**, `hw = 0`, real fixed IV, targeting live HashSmash `SHA3-256-r6` [`107`b] and `SHA256-r39` [`86.50`b])
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7706381978`
- **Spend:** `$2.18` (`18` turns); cumulative Waves 1–129: **`$304.21`** (`2,138` turns)

## Key Findings (Attack Class: Full 256-Bit Ordinary Collision Trail Bounds & Concrete Characteristic Synthesis)

1. **`SHA3-256-r6` exhaustive `6/8/10`-bit simple `RHO`-cycle audit (`wave129a` — `54 / 54`, `0` timeouts!):**
   - Enumerated all **`54`** canonical simple `RHO`-cycles in `Keccak-f[1600]`: `8` `6`-bit (`3`-col), `30` `8`-bit (`4`-col), and `16` `10`-bit (`5`-col).
   - **ALL `54 / 54` (`100%`, `0` timeouts) satisfy `W_3 + W_4 + W_5 ≤ 106 UNSAT`** for `R_3 → R_4 → R_5 → ΔA_6[0..3] == 0` (`6`-bit `8/8 UNSAT`, min `W=∞` seen `360`; `8`-bit `30/30 UNSAT`, min `409`; `10`-bit `16/16 UNSAT`, min `500`) — ruling out any `< 107`-bit `SHA3-256-r6` full ordinary collision trail through any simple `6/8/10`-bit `RHO`-cycle at `ΔA_3`.
   - **New `8`-bit concrete-pair impossibility:** `8`-bit `RHO`-cycle **`cyc8[17]`** (`((0,1,0), (0,3,0), (1,1,57), (1,3,57), (3,0,57), (3,3,57), (4,1,39), (4,2,39))`) is **concrete-pair `(K, V)` killed (`1` row-0 kill slice) across all `2^{1600}` states and any round constants** (extending our `6`-bit `cyc[0]`/`cyc[6]` impossibility to `hw(ΔA_3) = 8`!).
2. **`SHA256-r39` exact signed-bit `{0, +, -}` characteristic optimizer & concrete full-schedule lift (`wave129b..h`):**
   - Built an exact concrete-realizable signed-bit `{0, +, -}` SAT solver for `SHA-256` (`Steps 8..26` with `ΔA[4..7]=ΔE[4..7]=0`, `ΔA[23..26]=ΔE[23..26]=0`, `ΔW[0..7]=ΔW[27..38]=0` — complete `39`-round collision characteristics).
   - **Exact global online-tail optima pinned to the single bit:**
     - **`Steps 16..38` (`23` final rounds):** `act(A[16..26], E[16..26]) ≤ 16 UNSAT` (`8.99 s` `b=31`, `10.76 s` `b=29`) and **`== 17 SAT`** (`17.23 s` `b=31`, `27.75 s` `b=29`).
     - **`Steps 15..38` (`24` final rounds):** **`b = 31` `act(A[15..26], E[15..26]) ≤ 22 UNSAT` (`11.72 s`) and `== 23 SAT` (`27.38 s`; `s16=18, s17=12, s18=10`)** — while `b = 29` timed out at `≤ 40, 32, 26`.
   - **Concrete-pair lift separation (`b = 31` vs `b = 29`):** `b = 31`'s `18`-bit (`Steps 16..38`) and `25`-bit (`Steps 15..38`) signed-bit characteristics both lifted to concrete witnesses satisfying the **full `39`-round FIPS 180-4 `SHA-256` message schedule** (`2.67 s`, `3.11 s`) and extended backward to **`29` consecutive rounds (`Steps 10..38`, `3.10 s`)**, while `b = 29`'s `18`-bit characteristic was `UNSAT` (`0.81 s`). Closing the remaining `Steps 8..14` dense front into a live `39`-round SFS collision timed out at `50 s` (`wave129h`).
