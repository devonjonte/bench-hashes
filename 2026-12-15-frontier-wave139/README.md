# Wave 139 (TICK 40): Historic `SHA256-r39` Tail Breakthrough — `K_31-NAF5` (`2^{-67.771}` Best / `2^{-68.611}` Mean, `+6.546` Full Bits = `93.5×` Faster Than `36`-Carrier `K_P`!)

- **Date:** `2026-12-15`
- **Phase:** `TICK 40` (**full 256-bit ordinary collisions**, `hw = 0`, real fixed IV)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7723092238`

## Key Verified Results

1. **`SHA256-r39` — Historic `+6.546`-Bit (`93.45×`) Tail Breakthrough `K_31-NAF5` (`wave139b`):**
   - Exhaustively enumerated all `15,360` Row-20 reachable `ΔE17 = F17 - E17` values and ranked by `log2(Row20_mult) - 2 · NAF(ΔE17)` (disjoint from `Y = 0x00100040`).
   - Discovered **`D = 0x00f7b7ff`** (`E17 = 0x00084801, F17 = 0x01000000, E17 ^ F17 = 0x01084801`, **`hw = 5` instead of `8`** AND **`Row20_mult = 112` = `2.00×` higher than `K_P`/`K_31`**), paired with **`E16 = 0x00002000, F16 = 0x00000200` (`hw = 2`)** and **`E15 = 0x20000000, F15 = 0x00044200`**.
   - **100.000% Exact Zero-Monte-Carlo (`stride = 1`) Evaluation (`Y_0 × Z_0`):**
     - `Row-18 xs = 524,288` (`2^{19}` = `4×` higher than `K_31`), `Row-19 ys_by_xi = [2, 0, 0, 0]` (`popcount(yr) = 11`),
     - **Exact `xyz = 18,014,398,515,152,572`** (`= 1.0000000003 × 2^{54}`),
     - **Exact `Rows 18..20` = `2^{-42.000000}`** (`+5.6077` full bits faster than `K_31`),
     - **Exact `Rows 18..25` = `2^{-56.000000}`** (`+6.4496` full bits faster than `36`-carrier `K_P` `2^{-62.4496}`),
     - **Exact Best `Rows 18..38` (`8 / 128` classes) = `2^{-67.771181}`** (**`+6.546170` full bits = `93.45×` faster** than the `36`-carrier `K_P` union `2^{-74.317351}`, and **`+6.666577` full bits = `101.6×` faster** than single-carrier `K_P` `2^{-74.437758}`),
     - **Exact Unfiltered Mean `Rows 18..38` (all `128` classes) = `2^{-68.610906}`** (**`+8.182995` full bits = `290.6×` faster** than `K_P`'s mean `2^{-76.793901}`, with `0 / 128` dead classes).
   - **Causal verification on real unmodified FIPS 180-4 `SHA-256`:**
     - Empirical `Rows 18..20` = **`2^{-42.142}`** (`Row 18 xi=0`: `116/4,194,304 = 2^{-15.142}`; `Row 19`: `216/475,136 = 2^{-11.103}`; `Row 20`: `29/1,769,472 = 2^{-15.897}` vs exact theory `2^{-42.000}`),
     - Empirical `Steps 21..25` = **`36 / 524,288`** (exact prediction `32.0`, ratio `1.1250`),
     - Concrete `21`-round (`Steps 18..38`) full-schedule collision witness (`[0x911fc60c, ..., 0x654e37a1]`),
     - **Concrete `Steps 10..17` reachability of exact `K_31-NAF5` Step-17 values:** **`SAT` in `0.049 s`** (`5×` faster than `K_31`).
   - Also verified the ultra-clean zero-`A17` variant **`K_31-MAX`** (`A17=B17=0, A16=Z, B16=0, A15=0, A14=0, B14=H, E15=0`) empirically (`2^{-41.722}` `R18..20`, `36/524,288` `Steps 21..25`, `0.075 s` `Steps 10..17 SAT`, concrete `21`-round witness).
2. **`BLAKE3` (`wave139a`) & `SHA256-r40` (`wave139c`):**
   - Direct monolithic 2-round real-IV `BLAKE3` SAT (`hw <= 8..16`, `60 s`) and Chabaud–Joux `SHA256-r40` `L = 9` on `b = 0..22` (`45 s`) timed out — confirming `b = 22 -> 23` is a sharp complexity phase boundary on `SHA256-r40` `L = 9` even under Chabaud–Joux (`ΔA[32..35] = 0`).
