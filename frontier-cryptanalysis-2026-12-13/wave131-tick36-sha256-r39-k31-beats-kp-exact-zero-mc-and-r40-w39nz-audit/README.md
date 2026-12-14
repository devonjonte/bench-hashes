# Wave 131 (TICK 36): New `SHA256-r39` Carrier `K_31` (`b = 31`) Beats `K_P` (`b = 30`) by Exact `+1.058894` Bits Best-Class & `+2.575312` Bits Mean (`0/128` Dead Classes!) + `SHA256-r40` `ΔW[39] ≠ 0` Audit

- **Date:** `2026-12-14`
- **Phase:** `TICK 36` (**full 256-bit ordinary collisions**, `hw = 0`, real fixed IV, targeting live HashSmash `SHA256-r39` [`86.364074`b] and `SHA256-r40` [untouched])
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7708031265`
- **Spend:** `$4.08` (`32` turns); cumulative Waves 1–131: **`$309.57`** (`2,190` turns)

## Key Findings (Attack Class: Exact Zero-Monte-Carlo `SHA256-r39` Full-Collision Tail Analysis & `SHA256-r40` Schedule Obstruction)

1. **Exact zero-Monte-Carlo `SHA256-r39` carrier `K_31` (`b = 31`, `ΔW[26] = 2^{31}`, `ΔW[24] = +0x06020000`, `ΔW[12] = -0x00205000`, `Y = 0x00100040`, `Z = 0x06020000`, `dE17 = 0x00fac801` via `flip-b0` on `ROTL(K_P, 1)`):**
   - **Exact Row 28 across all `4` commutator bits `b ∈ {28..31}` (`wave131b`, over all `2^{32}` `W_26`):** `b = 28`: `69/1024` (`2^{-3.891476}`); `b = 29`: `35/512` (`2^{-3.870717}`); `b = 30` (`K_P`): `9/128` (`2^{-3.830075}`); **`b = 31` (`K_31`): `1/8` (`2^{-3.000000}`, `+0.830075` bits faster than `K_P`, zero carry at bit `31`!)**.
   - **Exact Rows 18..20 (`wave131j/k`, `64`-core exact integer count over all `2^{96}` `(E18, E19, E20)`):** `xs = 131,072` (`2^{-15}`), `xy = 8,589,934,592` (`2^{-31}`), `xyz = 369,435,903,069,983` → **`2^{-47.607683}`** (matches `K_P`'s `369,435,907,307,504 / 2^{96}` to `8` significant digits; `0 / 100,000` causal mismatches on real unmodified FIPS 180-4 `SHA-256` Steps 18+19!).
   - **Exact Rows 21..25 (`wave131d/i`):** **`1 / 16,384 = 2^{-14.000000}`** (`+1.000000` bit faster than `K_P`'s `2^{-15.000000}` because `ΔE[22] = 2^{31}` has zero carry into bit `32`! Live causal check on real `SHA-256`: `36 / 524,288` vs `32.00` expected).
   - **Exact Row 26 & Complete `128`-Class `σ_0(W_11)` Partition (`s0(0x14044aa8) = 0x400284c1`, `wave131c/i`):**
     - `8` classes: `75 / 32,768` (`2^{-8.771181}`) → **Full `Rows 18..38` = `27,707,692,730,248,725 / 2^{128} = 2^{-73.378864}` (`+1.058894` full bits faster than `K_P`'s `2^{-74.437758}` and `+0.938487` bits faster than Dariia Porechna's entire `36`-carrier `K_P` union `2^{-74.317351}`!)**.
     - `8` classes: `1 / 512` (`2^{-73.607683}`, `+0.830`b); `16` classes: `345 / 262,144` (`2^{-74.177230}`, `+0.261`b); `8` classes: `43 / 32,768` (`2^{-74.181418}`, `+0.256`b); `16` classes: `341 / 262,144` (`2^{-74.194055}`, `+0.244`b); `16` classes: `85 / 65,536` (`2^{-74.198292}`, `+0.239`b); `32` classes: `17 / 16,384` (`2^{-74.520220}`); `24` classes: `1 / 1,024` (`2^{-74.607683}`).
     - **ZERO dead classes (`128 / 128` alive vs `K_P`'s `72 / 128` dead!)**, **`72 / 128` (`56.25%`) classes beat `K_P`'s best `8 / 128` class**, and **exact mean over all `128` uniform `W_11` classes = `2^{-74.218589}`** (mean `Pr[R26] = 1,341 / 1,048,576`) vs `K_P`'s `2^{-76.793901}` (mean `25 / 32,768`) — **`+2.575312` full bits (`5.9600×`) higher unfiltered yield!**
     - **Live full-schedule real FIPS 180-4 `SHA-256` verification (`Steps 26..38`, `wave131i`):** `R26 = 1,163 / 524,288` (exact `1,200.0`, ratio `0.9692`), **full `38`-step collisions = `158 / 524,288` (exact `150.0`, ratio `1.0533`)**.
   - **Front bridge (`Steps 8..17`, `wave131k..o`):** Synthesized a valid signed-bit front bridge `Steps 8..17` into `K_31 flip-b0` (`act(8..13) = 138`, `13.61 s`), and solved `Steps 10..17` concretely (`0.24–0.65 s`); finding a fresh `Steps 8..17` concrete `CORE_31` (replacing `CORE_351` from `b = 30`) is an open high-leverage target for dedicated `SHA-256` local-search / backtracking solvers.
2. **`SHA256-r40` `ΔW[39] ≠ 0` (`ΔE[35] = -ΔW[39]`) `GF(2)` audit (`wave131a`):**
   - Relaxing `ΔW[39] == 0` STILL yields **`dim = 0`** across all `2`-claw `GF(2)` subspaces (`L4..L8, z18..30/19..30, z36..38`); appending Step `39` to `R = 39`'s `9`-word eigen-schedule forces `ΔW[39] = 0x81544680` (`9` bits) with `ΔW[27..38] = 0`.
