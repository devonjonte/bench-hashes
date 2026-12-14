# Wave 133 (TICK 37): Multi-Carrier `K_31` (`2^{-73.366}` Best / `2^{-74.206}` Mean) & Exhaustive `64,000`-Orbit `2`-Column `4`-Bit `ker(θ)` `SHA3-256-r6` Census (Paused per Zooko)

- **Date:** `2026-12-14`
- **Phase:** `TICK 37` (**full 256-bit ordinary collisions**, `hw = 0`, real fixed IV; **marathon paused here per Zooko's request**)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7709390328`
- **Spend:** `$0.67` (`4` turns); cumulative Waves 1–133: **`$312.01`** (`2,209` turns)

## Key Findings

1. **`SHA256-r39` multi-carrier `K_31` (`b = 31`) exact zero-Monte-Carlo union (`wave133a`):**
   - Adding the pairwise-disjoint `E_20` bit-17 borrow carrier `Z_3 = 0x06060000` (`xyz = 13,194,138,775,641`, `R18..25 = 2^{-68.4150}`) to primary `K_31` `Y_0 × Z_0` (`xyz = 369,435,903,069,983`, `R18..25 = 2^{-61.6077}`) yields:
     - **Exact `Rows 18..25` union:** `2^{-61.5949}` (`+0.8548` bits faster than the `36`-carrier `K_P` union `2^{-62.4496}`).
     - **Exact `Rows 18..38` best `8/128` classes:** **`2^{-73.3660}`** (`+0.9513` full bits faster than the `36`-carrier `K_P` union `2^{-74.3174}`).
     - **Exact `Rows 18..38` unfiltered `128`-class mean:** **`2^{-74.2058}`** (`+2.5881` full bits = `6.01×` faster than `K_P`'s mean `2^{-76.7939}`).
2. **`SHA3-256-r6` exhaustive `64,000`-orbit `2`-column `4`-bit `ker(θ)` `ΔA_3` census (`wave133b, c`):**
   - Across **ALL `64,000` canonical `2`-column `4`-bit `ker(θ)` `ΔA_3` orbits** (`4,096,000` states under `64`-bit `z`-rotation, outside simple `RHO`-cycles): **`37,096 / 64,000` (`57.96%` = `2,374,144` concrete states)** are **pure concrete-pair `(K, V)` impossible** over all `2^{1600}` states and any round constants!
   - On `32 / 32` diverse `(K, V)`-surviving `2`-column `4`-bit `ker(θ)` states audited by Kissat (`wave133c`): **`32 / 32` (`100%`, `0` timeouts) are `UNSAT` even at `W = ∞`** (and `32 / 32` `W_3 + W_4 + W_5 ≤ 106 UNSAT`).
